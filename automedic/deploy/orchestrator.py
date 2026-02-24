"""
Deployment Orchestrator
"""
from typing import Optional, Dict, Any
from datetime import datetime
import logging
import time

from automedic.core.incident import IncidentEnvelope, DeploymentResult
from automedic.core.risk import RiskAssessment, RecommendedAction
from automedic.deploy.canary import CanaryDeployer
from automedic.deploy.rollback import RollbackManager

logger = logging.getLogger(__name__)


class DeploymentOrchestrator:
    """
    Orchestrates the deployment path: merge PR, trigger CI, deploy canary, monitor, promote/rollback
    """
    
    def __init__(
        self,
        monitoring_duration_minutes: int = 15,
        error_rate_threshold: float = 0.01,
    ):
        self.canary_deployer = CanaryDeployer(
            monitoring_duration_minutes=monitoring_duration_minutes,
            error_rate_threshold=error_rate_threshold,
        )
        self.rollback_manager = RollbackManager()
    
    def execute_deployment_path(
        self,
        incident: IncidentEnvelope,
        pr_info: Dict[str, Any],
        risk_assessment: RiskAssessment,
        commit_sha: str,
    ) -> DeploymentResult:
        """
        Execute the full deployment path if auto-merge is enabled
        
        Args:
            incident: Incident envelope
            pr_info: PR information from PR creation step
            risk_assessment: Risk assessment
            commit_sha: Commit SHA of the fix
            
        Returns:
            DeploymentResult with deployment outcome
        """
        # Only proceed if action is auto-merge
        if risk_assessment.recommended_action != RecommendedAction.AUTO_MERGE_LOW_RISK:
            logger.info(
                f"Skipping deployment path - action is {risk_assessment.recommended_action.value}, "
                f"not auto-merge"
            )
            return DeploymentResult(
                success=False,
                error_message=f"Deployment skipped - action is {risk_assessment.recommended_action.value}",
            )
        
        logger.info(f"Starting deployment path for incident {incident.incident_id}")
        
        try:
            # Step 1: Merge PR (if not already merged)
            merge_result = self._merge_pr(pr_info)
            if not merge_result.get("success"):
                return DeploymentResult(
                    success=False,
                    error_message=f"PR merge failed: {merge_result.get('error')}",
                )
            
            # Step 2: Trigger CI
            ci_result = self._trigger_ci(commit_sha, incident.service)
            if not ci_result.get("success"):
                return DeploymentResult(
                    success=False,
                    error_message=f"CI trigger failed: {ci_result.get('error')}",
                )
            
            # Step 3: Deploy canary
            canary_info = self.canary_deployer.deploy_canary(
                service=incident.service,
                version=commit_sha,
                environment=incident.environment,
            )
            
            # Step 4: Monitor canary
            monitoring_result = self.canary_deployer.monitor_canary(
                canary_url=canary_info["canary_url"],
                service=incident.service,
            )
            
            # Step 5: Promote or rollback based on monitoring
            if monitoring_result["meets_threshold"] and monitoring_result["has_sufficient_data"]:
                # Promote canary
                promotion_info = self.canary_deployer.promote_canary(
                    canary_url=canary_info["canary_url"],
                    service=incident.service,
                    version=commit_sha,
                )
                
                return DeploymentResult(
                    success=True,
                    canary_url=canary_info["canary_url"],
                    rollback_required=False,
                )
            else:
                # Rollback canary
                rollback_info = self.canary_deployer.rollback_canary(
                    canary_url=canary_info["canary_url"],
                    service=incident.service,
                    previous_version=self.rollback_manager._get_previous_version(
                        incident.service, commit_sha
                    ),
                )
                
                # Verify rollback
                verification = self.rollback_manager.verify_rollback(
                    service=incident.service,
                    version=rollback_info["previous_version"],
                    environment=incident.environment,
                )
                
                return DeploymentResult(
                    success=False,
                    canary_url=canary_info["canary_url"],
                    rollback_required=True,
                    error_message=f"Canary failed monitoring - error rate {monitoring_result['error_rate']:.4f} exceeds threshold",
                )
        
        except Exception as e:
            logger.error(f"Deployment path failed: {e}", exc_info=True)
            return DeploymentResult(
                success=False,
                error_message=str(e),
            )
    
    def _merge_pr(self, pr_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge the PR
        
        Args:
            pr_info: PR information
            
        Returns:
            Dictionary with merge result
        """
        logger.info(f"Merging PR branch {pr_info.get('branch')}")
        
        # In production, this would:
        # 1. Use GitHub/GitLab API to merge PR
        # 2. Wait for merge to complete
        # 3. Verify merge success
        
        # Simulate merge
        merge_result = {
            "success": True,
            "merged_at": datetime.utcnow().isoformat(),
            "branch": pr_info.get("branch"),
            "commit": pr_info.get("commit"),
        }
        
        logger.info(f"PR merged successfully: {pr_info.get('branch')}")
        return merge_result
    
    def _trigger_ci(self, commit_sha: str, service: str) -> Dict[str, Any]:
        """
        Trigger CI pipeline
        
        Args:
            commit_sha: Commit SHA
            service: Service name
            
        Returns:
            Dictionary with CI result
        """
        logger.info(f"Triggering CI for commit {commit_sha[:8]} on {service}")
        
        # In production, this would:
        # 1. Trigger CI pipeline (GitHub Actions, GitLab CI, CircleCI, etc.)
        # 2. Wait for CI to complete
        # 3. Verify CI passed
        
        # Simulate CI trigger
        ci_result = {
            "success": True,
            "pipeline_id": f"ci-{commit_sha[:8]}",
            "triggered_at": datetime.utcnow().isoformat(),
            "status": "passed",
        }
        
        logger.info(f"CI triggered and passed: {ci_result['pipeline_id']}")
        return ci_result
