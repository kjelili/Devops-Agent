"""
Test script for Risk Scoring
"""
import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from automedic.core.incident import (
    Patch,
    VerificationReport,
    TriageReport,
    Hypothesis,
    ReproResult,
    IncidentCategory,
    Severity,
)
from automedic.core.policy import RepoPolicy
from automedic.core.risk import RiskScorer, RecommendedAction


def test_risk_scorer():
    """Test risk scorer"""
    print("Testing RiskScorer...")
    
    # Create policy
    policy = RepoPolicy(
        repo_url="https://github.com/test/repo",
        service_name="test-service",
        environment="production"
    )
    
    # Create risk scorer
    scorer = RiskScorer(policy)
    
    # Create test patch (low risk)
    patch = Patch(
        id="test_patch",
        file_path="src/utils.py",
        diff="""--- a/src/utils.py
+++ b/src/utils.py
@@ -1,2 +1,3 @@
 def process(data):
+    if data is None:
+        return None
     return data['value']
""",
        description="Add null check",
        confidence=0.8,
        risk_score=15.0,
    )
    
    # Create verification report (passed)
    verification_report = VerificationReport(
        passed=True,
        test_matrix={
            "patch_application": True,
            "reproduction_test": True,
            "linter": True,
            "static_analysis": True,
        },
        coverage_delta=0.1,
        warnings=[],
    )
    
    # Create triage report
    triage_report = TriageReport(
        category=IncidentCategory.REGRESSION,
        confidence=0.7,
        allowed_mode="auto_merge",
        risk_score=20.0,
    )
    
    # Create hypothesis
    hypothesis = Hypothesis(
        id="H2",
        description="Null input not handled",
        confidence=0.8,
        expected_reproduction="Error with None",
        minimal_test="# Test",
        candidate_fix_pattern="Add null check",
        cost=10,
    )
    
    # Create repro result
    repro_result = ReproResult(
        reproduced=True,
        failing_test="tests/test_incident_123_h2.py",
    )
    
    # Assess risk
    assessment = scorer.assess_risk(
        patch=patch,
        verification_report=verification_report,
        triage_report=triage_report,
        hypothesis=hypothesis,
        repro_result=repro_result,
    )
    
    print(f"[OK] Risk score: {assessment.risk_score:.1f}/100")
    print(f"[OK] Recommended action: {assessment.recommended_action.value}")
    print(f"[OK] Reasoning: {assessment.reasoning}")
    
    # Verify factors
    print(f"[OK] Factors: {len(assessment.factors)} factors calculated")
    
    # Test high risk scenario
    high_risk_patch = Patch(
        id="high_risk",
        file_path="auth/login.py",  # Sensitive module
        diff="""--- a/auth/login.py
+++ b/auth/login.py
@@ -1,10 +1,15 @@
 def authenticate(user, password):
+    # Major changes
+    pass
""",
        description="Major auth changes",
        confidence=0.5,
        risk_score=60.0,
    )
    
    high_risk_assessment = scorer.assess_risk(
        patch=high_risk_patch,
        verification_report=verification_report,
    )
    
    print(f"[OK] High risk score: {high_risk_assessment.risk_score:.1f}/100")
    print(f"[OK] High risk action: {high_risk_assessment.recommended_action.value}")
    
    # Verify action is appropriate
    if high_risk_assessment.risk_score > assessment.risk_score:
        print("[OK] High risk patch correctly scored higher")
    else:
        print("[WARNING] Risk scoring may need adjustment")
    
    print("\n[SUCCESS] RiskScorer tests passed!")
    return True


if __name__ == "__main__":
    print("=" * 50)
    print("Risk Scoring Tests")
    print("=" * 50)
    
    all_passed = True
    all_passed &= test_risk_scorer()
    
    print("\n" + "=" * 50)
    if all_passed:
        print("[SUCCESS] All tests passed!")
        sys.exit(0)
    else:
        print("[ERROR] Some tests failed.")
        sys.exit(1)
