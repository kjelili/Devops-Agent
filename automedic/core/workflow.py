"""
Main workflow orchestrator - State machine implementation
"""
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime
import logging
from pydantic import BaseModel, Field

from automedic.core.incident import (
    IncidentEnvelope,
    TriageReport,
    ContextPack,
    HypothesisSet,
    ReproResult,
    PatchSet,
    VerificationReport,
    DeploymentResult,
)
from automedic.core.policy import RepoPolicy, Runbook, ServiceMap

logger = logging.getLogger(__name__)


class WorkflowState(str, Enum):
    """Workflow state machine states"""
    PREFLIGHT = "preflight"
    EVENT_INTAKE = "event_intake"
    TRIAGE = "triage"
    CONTEXT_BUILD = "context_build"
    HYPOTHESIS = "hypothesis"
    REPRODUCE = "reproduce"
    FIX_SYNTHESIS = "fix_synthesis"
    VERIFICATION = "verification"
    RISK_SCORING = "risk_scoring"
    PR_CREATION = "pr_creation"
    EXPLAIN = "explain"
    DEPLOY = "deploy"
    LEARNING = "learning"
    COMPLETED = "completed"
    ESCALATED = "escalated"
    FAILED = "failed"


class WorkflowContext(BaseModel):
    """Workflow execution context"""
    incident: Optional[IncidentEnvelope] = None
    policy: Optional[RepoPolicy] = None
    runbook: Optional[Runbook] = None
    service_map: Optional[ServiceMap] = None
    triage_report: Optional[TriageReport] = None
    context_pack: Optional[ContextPack] = None
    hypothesis_set: Optional[HypothesisSet] = None
    repro_result: Optional[ReproResult] = None
    patch_set: Optional[PatchSet] = None
    verification_report: Optional[VerificationReport] = None
    risk_score: Optional[float] = None
    recommended_action: Optional[str] = None
    pr_info: Optional[Dict[str, Any]] = None
    pr_url: Optional[str] = None
    explain_artifacts: Optional[Dict[str, str]] = None
    deployment_result: Optional[DeploymentResult] = None
    
    # State tracking
    current_state: WorkflowState = WorkflowState.PREFLIGHT
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    
    class Config:
        use_enum_values = True


class WorkflowOrchestrator:
    """
    Main workflow orchestrator implementing the state machine
    """
    
    def __init__(self, policy: RepoPolicy, runbook: Runbook, service_map: ServiceMap):
        self.policy = policy
        self.runbook = runbook
        self.service_map = service_map
        self.context = WorkflowContext(
            policy=policy,
            runbook=runbook,
            service_map=service_map
        )
    
    async def execute(self) -> WorkflowContext:
        """Execute the complete workflow"""
        try:
            # State machine execution
            while self.context.current_state != WorkflowState.COMPLETED:
                logger.info(f"Executing state: {self.context.current_state}")
                
                if self.context.current_state == WorkflowState.PREFLIGHT:
                    await self._preflight()
                elif self.context.current_state == WorkflowState.EVENT_INTAKE:
                    await self._event_intake()
                elif self.context.current_state == WorkflowState.TRIAGE:
                    await self._triage()
                elif self.context.current_state == WorkflowState.CONTEXT_BUILD:
                    await self._context_build()
                elif self.context.current_state == WorkflowState.HYPOTHESIS:
                    await self._hypothesis()
                elif self.context.current_state == WorkflowState.REPRODUCE:
                    await self._reproduce()
                elif self.context.current_state == WorkflowState.FIX_SYNTHESIS:
                    await self._fix_synthesis()
                elif self.context.current_state == WorkflowState.VERIFICATION:
                    await self._verification()
                elif self.context.current_state == WorkflowState.RISK_SCORING:
                    await self._risk_scoring()
                elif self.context.current_state == WorkflowState.PR_CREATION:
                    await self._pr_creation()
                elif self.context.current_state == WorkflowState.EXPLAIN:
                    await self._explain()
                elif self.context.current_state == WorkflowState.DEPLOY:
                    await self._deploy()
                elif self.context.current_state == WorkflowState.LEARNING:
                    await self._learning()
                else:
                    break
            
            self.context.completed_at = datetime.utcnow()
            return self.context
            
        except Exception as e:
            logger.error(f"Workflow failed: {e}", exc_info=True)
            self.context.current_state = WorkflowState.FAILED
            self.context.error = str(e)
            self.context.completed_at = datetime.utcnow()
            return self.context
    
    async def _preflight(self):
        """Step 0: Preflight checks"""
        # TODO: Implement preflight validation
        logger.info("Running preflight checks...")
        # For now, always pass
        self.context.current_state = WorkflowState.EVENT_INTAKE
    
    async def _event_intake(self):
        """Step 1: Event intake"""
        # TODO: Implement event intake
        logger.info("Processing event intake...")
        # This should be set before workflow starts
        if not self.context.incident:
            raise ValueError("Incident not set in context")
        self.context.current_state = WorkflowState.TRIAGE
    
    async def _triage(self):
        """Step 2: Triage and safety gate"""
        # TODO: Implement triage
        logger.info("Running triage...")
        self.context.current_state = WorkflowState.CONTEXT_BUILD
    
    async def _context_build(self):
        """Step 3: Context building"""
        from automedic.context.builder import ContextBuilder
        
        logger.info("Building context...")
        
        if not self.context.incident:
            raise ValueError("Incident not set in context")
        
        builder = ContextBuilder(self.policy)
        try:
            context_pack = await builder.build(self.context.incident)
            self.context.context_pack = context_pack
            logger.info(f"Context built: {len(context_pack.files)} files, {len(context_pack.symbols)} symbols")
        finally:
            builder.cleanup()
        
        self.context.current_state = WorkflowState.HYPOTHESIS
    
    async def _hypothesis(self):
        """Step 4: Hypothesis generation"""
        from automedic.reasoning.hypothesis import HypothesisGenerator
        
        logger.info("Generating hypotheses...")
        
        if not self.context.incident or not self.context.context_pack:
            raise ValueError("Incident and context pack required for hypothesis generation")
        
        if not self.context.triage_report:
            raise ValueError("Triage report required for hypothesis generation")
        
        generator = HypothesisGenerator(max_hypotheses=5)
        hypothesis_set = generator.generate(
            incident=self.context.incident,
            context_pack=self.context.context_pack,
            triage_category=self.context.triage_report.category,
        )
        
        self.context.hypothesis_set = hypothesis_set
        
        best_hypothesis = hypothesis_set.get_best()
        if best_hypothesis:
            logger.info(f"Best hypothesis: {best_hypothesis.id} - {best_hypothesis.description} "
                       f"(confidence: {best_hypothesis.confidence:.2f})")
        else:
            logger.warning("No hypotheses generated")
        
        self.context.current_state = WorkflowState.REPRODUCE
    
    async def _reproduce(self):
        """Step 5: Reproducer building"""
        from automedic.reproducer.orchestrator import ReproducerOrchestrator
        from automedic.context.repo import RepositoryManager
        
        logger.info("Building reproducer...")
        
        if not self.context.incident or not self.context.hypothesis_set:
            raise ValueError("Incident and hypothesis set required for reproduction")
        
        # Get best hypothesis
        best_hypothesis = self.context.hypothesis_set.get_best()
        if not best_hypothesis:
            logger.warning("No hypothesis available for reproduction")
            self.context.current_state = WorkflowState.ESCALATED
            return
        
        # Get repository path from context builder
        # For now, we'll need to reconstruct it or store it
        # This is a limitation - we should store repo_path in context
        repo_manager = RepositoryManager(self.policy.repo_url)
        try:
            repo_path = repo_manager.checkout(
                commit_sha=self.context.incident.commit_sha,
                branch=self.policy.base_branch if not self.context.incident.commit_sha else None,
            )
            
            # Create reproducer orchestrator
            reproducer = ReproducerOrchestrator(self.policy, repo_path)
            
            try:
                # Attempt reproduction
                if not self.context.context_pack:
                    logger.error("Context pack not available for reproduction")
                    self.context.current_state = WorkflowState.ESCALATED
                    return
                
                repro_result = await reproducer.reproduce(
                    incident=self.context.incident,
                    hypothesis=best_hypothesis,
                    context_pack=self.context.context_pack,
                )
                
                self.context.repro_result = repro_result
                
                if repro_result.reproduced:
                    logger.info("Bug successfully reproduced - proceeding to fix synthesis")
                    self.context.current_state = WorkflowState.FIX_SYNTHESIS
                else:
                    logger.warning("Bug could not be reproduced - escalating")
                    self.context.current_state = WorkflowState.ESCALATED
            finally:
                reproducer.cleanup()
        finally:
            repo_manager.cleanup()
    
    async def _fix_synthesis(self):
        """Step 6: Fix synthesis"""
        from automedic.fix.orchestrator import FixOrchestrator
        from automedic.context.repo import RepositoryManager
        
        logger.info("Synthesizing fixes...")
        
        if not self.context.incident or not self.context.hypothesis_set or not self.context.repro_result:
            raise ValueError("Incident, hypothesis set, and repro result required for fix synthesis")
        
        if not self.context.repro_result.reproduced:
            logger.warning("Bug not reproduced - skipping fix synthesis")
            self.context.current_state = WorkflowState.ESCALATED
            return
        
        # Get best hypothesis
        best_hypothesis = self.context.hypothesis_set.get_best()
        if not best_hypothesis:
            logger.warning("No hypothesis available for fix synthesis")
            self.context.current_state = WorkflowState.ESCALATED
            return
        
        # Get repository path
        repo_manager = RepositoryManager(self.policy.repo_url)
        try:
            repo_path = repo_manager.checkout(
                commit_sha=self.context.incident.commit_sha,
                branch=self.policy.base_branch if not self.context.incident.commit_sha else None,
            )
            
            # Create fix orchestrator
            fix_orchestrator = FixOrchestrator(self.policy, repo_path)
            
            # Generate and validate fixes
            patch_set = fix_orchestrator.generate_and_validate(
                incident=self.context.incident,
                hypothesis=best_hypothesis,
                context_pack=self.context.context_pack or ContextPack(),
                repro_result=self.context.repro_result,
            )
            
            self.context.patch_set = patch_set
            
            if patch_set.patches:
                best_patch = patch_set.get_safest()
                if best_patch:
                    logger.info(f"Generated {len(patch_set.patches)} patches. Best: {best_patch.id} "
                               f"(risk: {best_patch.risk_score:.1f}, confidence: {best_patch.confidence:.2f})")
                self.context.current_state = WorkflowState.VERIFICATION
            else:
                logger.warning("No valid patches generated - escalating")
                self.context.current_state = WorkflowState.ESCALATED
        
        finally:
            repo_manager.cleanup()
    
    async def _verification(self):
        """Step 7: Verification"""
        from automedic.verification.orchestrator import VerificationOrchestrator
        from automedic.context.repo import RepositoryManager
        
        logger.info("Running verification...")
        
        if not self.context.patch_set or not self.context.repro_result:
            raise ValueError("Patch set and repro result required for verification")
        
        if not self.context.patch_set.patches:
            logger.warning("No patches to verify - escalating")
            self.context.current_state = WorkflowState.ESCALATED
            return
        
        # Get repository path
        repo_manager = RepositoryManager(self.policy.repo_url)
        try:
            repo_path = repo_manager.checkout(
                commit_sha=self.context.incident.commit_sha if self.context.incident else None,
                branch=self.policy.base_branch,
            )
            
            # Create verification orchestrator
            verifier = VerificationOrchestrator(self.policy, repo_path)
            
            # Verify patches
            verification_report = verifier.verify_patches(
                patch_set=self.context.patch_set,
                repro_result=self.context.repro_result,
                test_path=self.context.repro_result.failing_test,
                max_attempts=3,
            )
            
            if verification_report and verification_report.passed:
                self.context.verification_report = verification_report
                logger.info("Verification passed - proceeding to risk scoring")
                self.context.current_state = WorkflowState.RISK_SCORING
            else:
                logger.warning("Verification failed - escalating")
                if verification_report:
                    self.context.verification_report = verification_report
                self.context.current_state = WorkflowState.ESCALATED
        
        finally:
            repo_manager.cleanup()
    
    async def _risk_scoring(self):
        """Step 8: Risk scoring"""
        from automedic.core.risk import RiskScorer
        
        logger.info("Calculating risk score...")
        
        if not self.context.patch_set or not self.context.verification_report:
            raise ValueError("Patch set and verification report required for risk scoring")
        
        # Get the patch that passed verification
        best_patch = self.context.patch_set.get_safest()
        if not best_patch:
            logger.warning("No patch available for risk scoring")
            self.context.current_state = WorkflowState.ESCALATED
            return
        
        # Create risk scorer
        risk_scorer = RiskScorer(self.policy)
        
        # Assess risk
        risk_assessment = risk_scorer.assess_risk(
            patch=best_patch,
            verification_report=self.context.verification_report,
            triage_report=self.context.triage_report,
            hypothesis=self.context.hypothesis_set.get_best() if self.context.hypothesis_set else None,
            repro_result=self.context.repro_result,
            context={
                "files_changed": len(self.context.context_pack.files) if self.context.context_pack else 0,
            },
        )
        
        self.context.risk_score = risk_assessment.risk_score
        self.context.recommended_action = risk_assessment.recommended_action.value
        
        logger.info(
            f"Risk score: {risk_assessment.risk_score:.1f}/100, "
            f"Action: {risk_assessment.recommended_action.value}"
        )
        logger.info(f"Reasoning: {risk_assessment.reasoning}")
        
        self.context.current_state = WorkflowState.PR_CREATION
    
    async def _pr_creation(self):
        """Step 9: PR creation"""
        from automedic.pr.orchestrator import PROrchestrator
        from automedic.context.repo import RepositoryManager
        
        logger.info("Creating pull request...")
        
        if not self.context.patch_set or not self.context.verification_report:
            raise ValueError("Patch set and verification report required for PR creation")
        
        if not self.context.incident:
            raise ValueError("Incident required for PR creation")
        
        # Get the best patch
        best_patch = self.context.patch_set.get_safest()
        if not best_patch:
            logger.warning("No patch available for PR creation - escalating")
            self.context.current_state = WorkflowState.ESCALATED
            return
        
        # Get repository path
        repo_manager = RepositoryManager(self.policy.repo_url)
        try:
            repo_path = repo_manager.checkout(
                commit_sha=self.context.incident.commit_sha if self.context.incident else None,
                branch=self.policy.base_branch,
            )
            
            # Create PR orchestrator
            pr_orchestrator = PROrchestrator(self.policy, repo_path)
            
            # Get required context
            if not self.context.triage_report:
                raise ValueError("Triage report required for PR creation")
            if not self.context.context_pack:
                raise ValueError("Context pack required for PR creation")
            if not self.context.hypothesis_set:
                raise ValueError("Hypothesis set required for PR creation")
            if not self.context.repro_result:
                raise ValueError("Repro result required for PR creation")
            
            best_hypothesis = self.context.hypothesis_set.get_best()
            if not best_hypothesis:
                raise ValueError("No hypothesis available for PR creation")
            
            # Get risk assessment (should be set in previous step)
            from automedic.core.risk import RiskScorer, RiskAssessment
            risk_scorer = RiskScorer(self.policy)
            risk_assessment = risk_scorer.assess_risk(
                patch=best_patch,
                verification_report=self.context.verification_report,
                triage_report=self.context.triage_report,
                hypothesis=best_hypothesis,
                repro_result=self.context.repro_result,
                context={
                    "files_changed": len(self.context.context_pack.files),
                },
            )
            
            # Create PR
            pr_info = pr_orchestrator.create_pr(
                incident=self.context.incident,
                triage_report=self.context.triage_report,
                context_pack=self.context.context_pack,
                hypothesis=best_hypothesis,
                patch=best_patch,
                repro_result=self.context.repro_result,
                verification_report=self.context.verification_report,
                risk_assessment=risk_assessment,
            )
            
            # Store PR information in context
            self.context.pr_info = pr_info
            
            logger.info(
                f"Created PR branch: {pr_info['branch']}, "
                f"commit: {pr_info['commit'][:8]}, "
                f"reviewers: {', '.join(pr_info['reviewers']) if pr_info['reviewers'] else 'none'}"
            )
            
            self.context.current_state = WorkflowState.EXPLAIN
            
        except Exception as e:
            logger.error(f"Failed to create PR: {e}", exc_info=True)
            self.context.current_state = WorkflowState.ESCALATED
        finally:
            # Note: We don't cleanup repo_manager here because the PR branch needs to persist
            # In production, this would be handled by pushing to remote
            pass
    
    async def _explain(self):
        """Step 10: Explainability"""
        from automedic.explain.orchestrator import ExplainabilityOrchestrator
        
        logger.info("Generating explainability artifacts...")
        
        if not self.context.patch_set or not self.context.verification_report:
            raise ValueError("Patch set and verification report required for explainability")
        
        if not self.context.incident:
            raise ValueError("Incident required for explainability")
        
        # Get the best patch
        best_patch = self.context.patch_set.get_safest()
        if not best_patch:
            logger.warning("No patch available for explainability - skipping")
            self.context.current_state = WorkflowState.DEPLOY
            return
        
        # Get required context
        if not self.context.triage_report:
            raise ValueError("Triage report required for explainability")
        if not self.context.context_pack:
            raise ValueError("Context pack required for explainability")
        if not self.context.hypothesis_set:
            raise ValueError("Hypothesis set required for explainability")
        if not self.context.repro_result:
            raise ValueError("Repro result required for explainability")
        
        best_hypothesis = self.context.hypothesis_set.get_best()
        if not best_hypothesis:
            raise ValueError("No hypothesis available for explainability")
        
        # Get risk assessment (should be set in previous step)
        from automedic.core.risk import RiskScorer
        risk_scorer = RiskScorer(self.policy)
        risk_assessment = risk_scorer.assess_risk(
            patch=best_patch,
            verification_report=self.context.verification_report,
            triage_report=self.context.triage_report,
            hypothesis=best_hypothesis,
            repro_result=self.context.repro_result,
            context={
                "files_changed": len(self.context.context_pack.files),
            },
        )
        
        try:
            # Create explainability orchestrator
            explain_orchestrator = ExplainabilityOrchestrator()
            
            # Generate artifacts
            artifacts = explain_orchestrator.generate_explainability_artifacts(
                incident=self.context.incident,
                triage_report=self.context.triage_report,
                context_pack=self.context.context_pack,
                hypothesis=best_hypothesis,
                patch=best_patch,
                repro_result=self.context.repro_result,
                verification_report=self.context.verification_report,
                risk_assessment=risk_assessment,
            )
            
            # Store artifacts in context
            self.context.explain_artifacts = artifacts
            
            logger.info(
                f"Generated explainability artifacts: "
                f"doc={artifacts.get('documentation', {}).get('path', 'N/A')}, "
                f"video={artifacts.get('video', {}).get('path', 'N/A')}"
            )
            
            self.context.current_state = WorkflowState.DEPLOY
            
        except Exception as e:
            logger.error(f"Failed to generate explainability artifacts: {e}", exc_info=True)
            # Don't fail the workflow if explainability fails
            self.context.explain_artifacts = {"error": str(e)}
            self.context.current_state = WorkflowState.DEPLOY
    
    async def _deploy(self):
        """Step 11: Optional deployment"""
        from automedic.deploy.orchestrator import DeploymentOrchestrator
        
        logger.info("Handling deployment...")
        
        # Deployment is optional - only proceed if:
        # 1. Risk assessment recommends auto-merge
        # 2. PR was created successfully
        # 3. Policy allows auto-deployment
        
        if not self.context.pr_info:
            logger.info("No PR info available - skipping deployment")
            self.context.current_state = WorkflowState.LEARNING
            return
        
        # Get risk assessment (should be set in risk scoring step)
        if not hasattr(self.context, 'risk_score') or self.context.risk_score is None:
            logger.info("No risk assessment available - skipping deployment")
            self.context.current_state = WorkflowState.LEARNING
            return
        
        # Check if policy allows auto-deployment
        if not self.policy.allow_auto_deploy:
            logger.info("Auto-deployment disabled in policy - skipping deployment")
            self.context.current_state = WorkflowState.LEARNING
            return
        
        # Reconstruct risk assessment for deployment orchestrator
        from automedic.core.risk import RiskScorer, RecommendedAction
        
        # Determine recommended action from stored risk score
        if self.context.risk_score <= self.policy.risk_threshold_auto_merge:
            recommended_action = RecommendedAction.AUTO_MERGE_LOW_RISK
        elif self.context.risk_score <= self.policy.risk_threshold_pr:
            recommended_action = RecommendedAction.PR_REVIEW
        else:
            recommended_action = RecommendedAction.DRAFT_PR
        
        # Only proceed if action is auto-merge
        if recommended_action != RecommendedAction.AUTO_MERGE_LOW_RISK:
            logger.info(f"Deployment skipped - recommended action is {recommended_action.value}")
            self.context.current_state = WorkflowState.LEARNING
            return
        
        try:
            # Get required context
            if not self.context.incident:
                raise ValueError("Incident required for deployment")
            
            # Get commit SHA from PR info
            commit_sha = self.context.pr_info.get("commit")
            if not commit_sha:
                raise ValueError("Commit SHA required for deployment")
            
            # Create risk assessment object
            risk_scorer = RiskScorer(self.policy)
            if not self.context.patch_set:
                raise ValueError("Patch set required for deployment")
            
            best_patch = self.context.patch_set.get_safest()
            if not best_patch:
                raise ValueError("No patch available for deployment")
            
            risk_assessment = risk_scorer.assess_risk(
                patch=best_patch,
                verification_report=self.context.verification_report,
                triage_report=self.context.triage_report,
                hypothesis=self.context.hypothesis_set.get_best() if self.context.hypothesis_set else None,
                repro_result=self.context.repro_result,
                context={
                    "files_changed": len(self.context.context_pack.files) if self.context.context_pack else 0,
                },
            )
            
            # Create deployment orchestrator
            deploy_orchestrator = DeploymentOrchestrator(
                monitoring_duration_minutes=15,  # Could come from policy
                error_rate_threshold=0.01,  # Could come from policy
            )
            
            # Execute deployment path
            deployment_result = deploy_orchestrator.execute_deployment_path(
                incident=self.context.incident,
                pr_info=self.context.pr_info,
                risk_assessment=risk_assessment,
                commit_sha=commit_sha,
            )
            
            # Store deployment result
            self.context.deployment_result = deployment_result
            
            if deployment_result.success:
                logger.info(f"Deployment successful: {deployment_result.canary_url}")
            else:
                logger.warning(
                    f"Deployment failed: {deployment_result.error_message}. "
                    f"Rollback required: {deployment_result.rollback_required}"
                )
            
            self.context.current_state = WorkflowState.LEARNING
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}", exc_info=True)
            # Don't fail the workflow - deployment is optional
            self.context.deployment_result = DeploymentResult(
                success=False,
                error_message=str(e),
            )
            self.context.current_state = WorkflowState.LEARNING
    
    async def _learning(self):
        """Step 12: Post-incident learning"""
        from automedic.learning.orchestrator import LearningOrchestrator
        
        logger.info("Storing incident knowledge...")
        
        # Learning is always attempted if we have the required context
        if not self.context.incident:
            logger.info("No incident available - skipping learning")
            self.context.current_state = WorkflowState.COMPLETED
            return
        
        if not self.context.patch_set:
            logger.info("No patch set available - skipping learning")
            self.context.current_state = WorkflowState.COMPLETED
            return
        
        # Get required context
        if not self.context.triage_report:
            logger.info("No triage report available - skipping learning")
            self.context.current_state = WorkflowState.COMPLETED
            return
        
        if not self.context.hypothesis_set:
            logger.info("No hypothesis set available - skipping learning")
            self.context.current_state = WorkflowState.COMPLETED
            return
        
        if not self.context.repro_result:
            logger.info("No repro result available - skipping learning")
            self.context.current_state = WorkflowState.COMPLETED
            return
        
        best_hypothesis = self.context.hypothesis_set.get_best()
        if not best_hypothesis:
            logger.info("No hypothesis available - skipping learning")
            self.context.current_state = WorkflowState.COMPLETED
            return
        
        best_patch = self.context.patch_set.get_safest()
        if not best_patch:
            logger.info("No patch available - skipping learning")
            self.context.current_state = WorkflowState.COMPLETED
            return
        
        try:
            # Create learning orchestrator
            learning_orchestrator = LearningOrchestrator()
            
            # Store knowledge
            knowledge_record = learning_orchestrator.store_incident_knowledge(
                incident=self.context.incident,
                triage_report=self.context.triage_report,
                hypothesis=best_hypothesis,
                patch=best_patch,
                repro_result=self.context.repro_result,
            )
            
            # Store knowledge record in context (for potential future use)
            # Note: We don't have a field for this yet, but could add it if needed
            
            logger.info(
                f"Knowledge stored: fingerprint={knowledge_record.fingerprint}, "
                f"pattern={knowledge_record.patch_pattern}"
            )
            
            self.context.current_state = WorkflowState.COMPLETED
            
        except Exception as e:
            logger.error(f"Failed to store knowledge: {e}", exc_info=True)
            # Don't fail the workflow - learning is non-critical
            self.context.current_state = WorkflowState.COMPLETED
