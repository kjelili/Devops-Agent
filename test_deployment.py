"""
Test Deployment Path
"""
import sys
import os

# Configure encoding for Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime
from automedic.core.incident import (
    IncidentEnvelope,
    Severity,
    DeploymentResult,
)
from automedic.core.risk import RiskAssessment, RecommendedAction
from automedic.deploy.canary import CanaryDeployer
from automedic.deploy.rollback import RollbackManager
from automedic.deploy.orchestrator import DeploymentOrchestrator


def test_canary_deployer():
    """Test canary deployment"""
    print("\n🧪 Testing Canary Deployer")
    
    deployer = CanaryDeployer(
        monitoring_duration_minutes=5,  # Short for testing
        error_rate_threshold=0.01,
        min_requests=100,
    )
    
    # Test deployment
    canary_info = deployer.deploy_canary(
        service="api",
        version="abc123def456",
        environment="staging",
    )
    
    assert "canary_url" in canary_info
    assert "service" in canary_info
    assert "version" in canary_info
    assert canary_info["service"] == "api"
    assert canary_info["version"] == "abc123def456"
    
    print(f"✅ Canary deployment successful: {canary_info['canary_url']}")
    
    # Test monitoring
    monitoring_result = deployer.monitor_canary(
        canary_url=canary_info["canary_url"],
        service="api",
        duration_minutes=1,  # Short for testing
    )
    
    assert "error_rate" in monitoring_result
    assert "meets_threshold" in monitoring_result
    assert "has_sufficient_data" in monitoring_result
    
    print(f"✅ Monitoring complete: error_rate={monitoring_result['error_rate']:.4f}")
    
    # Test promotion (if threshold met)
    if monitoring_result["meets_threshold"]:
        promotion_info = deployer.promote_canary(
            canary_url=canary_info["canary_url"],
            service="api",
            version="abc123def456",
        )
        assert promotion_info["status"] == "promoted"
        print("✅ Canary promotion successful")
    else:
        # Test rollback
        rollback_info = deployer.rollback_canary(
            canary_url=canary_info["canary_url"],
            service="api",
            previous_version="prev-abc123",
        )
        assert rollback_info["status"] == "rolled_back"
        print("✅ Canary rollback successful")


def test_rollback_manager():
    """Test rollback manager"""
    print("\n🧪 Testing Rollback Manager")
    
    manager = RollbackManager()
    
    # Test rollback
    rollback_info = manager.rollback_deployment(
        service="api",
        current_version="abc123def456",
        target_version="prev-abc123",
        environment="production",
    )
    
    assert rollback_info["service"] == "api"
    assert rollback_info["from_version"] == "abc123def456"
    assert rollback_info["to_version"] == "prev-abc123"
    assert rollback_info["status"] == "rolled_back"
    
    print("✅ Rollback successful")
    
    # Test verification
    verification = manager.verify_rollback(
        service="api",
        version="prev-abc123",
        environment="production",
    )
    
    assert verification["status"] == "healthy"
    assert verification["health_checks_passed"] == True
    
    print("✅ Rollback verification successful")


def test_deployment_orchestrator():
    """Test deployment orchestrator end-to-end"""
    print("\n🧪 Testing Deployment Orchestrator")
    
    orchestrator = DeploymentOrchestrator(
        monitoring_duration_minutes=1,  # Short for testing
        error_rate_threshold=0.01,
    )
    
    # Create test data
    incident = IncidentEnvelope(
        incident_id="test-123",
        environment="staging",
        service="api",
        severity=Severity.MEDIUM,
        stacktrace="Traceback...",
    )
    
    pr_info = {
        "branch": "autofix/incident-test-123-fix",
        "commit": "abc123def456789",
        "title": "Auto-fix: Test fix",
        "body": "PR body",
        "reviewers": [],
        "draft": False,
    }
    
    risk_assessment = RiskAssessment(
        risk_score=8.5,
        recommended_action=RecommendedAction.AUTO_MERGE_LOW_RISK,
        factors={},
        reasoning="Low risk",
    )
    
    # Execute deployment path
    result = orchestrator.execute_deployment_path(
        incident=incident,
        pr_info=pr_info,
        risk_assessment=risk_assessment,
        commit_sha="abc123def456789",
    )
    
    # Verify result
    assert isinstance(result, DeploymentResult)
    assert result.canary_url is not None or result.error_message is not None
    
    if result.success:
        print(f"✅ Deployment successful: {result.canary_url}")
        assert result.rollback_required == False
    else:
        print(f"⚠️  Deployment failed: {result.error_message}")
        if result.rollback_required:
            print("   Rollback was required")
    
    # Test with non-auto-merge action
    risk_assessment_pr = RiskAssessment(
        risk_score=35.0,
        recommended_action=RecommendedAction.PR_REVIEW,
        factors={},
        reasoning="Moderate risk",
    )
    
    result_skipped = orchestrator.execute_deployment_path(
        incident=incident,
        pr_info=pr_info,
        risk_assessment=risk_assessment_pr,
        commit_sha="abc123def456789",
    )
    
    assert result_skipped.success == False
    assert "skipped" in result_skipped.error_message.lower()
    print("✅ Deployment correctly skipped for non-auto-merge action")


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Deployment Path")
    print("=" * 60)
    
    try:
        test_canary_deployer()
        test_rollback_manager()
        test_deployment_orchestrator()
        
        print("\n" + "=" * 60)
        print("✅ All deployment tests passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
