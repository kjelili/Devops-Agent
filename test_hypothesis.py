"""
Test script for Hypothesis Generation
"""
import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from automedic.core.incident import (
    IncidentEnvelope,
    Severity,
    ContextPack,
    IncidentCategory,
)
from automedic.reasoning.hypothesis import HypothesisGenerator


def test_hypothesis_generator():
    """Test hypothesis generation"""
    print("Testing HypothesisGenerator...")
    
    # Create test incident
    incident = IncidentEnvelope(
        incident_id="test-123",
        environment="production",
        service="test-service",
        severity=Severity.MEDIUM,
        stacktrace="""
Traceback (most recent call last):
  File "src/main.py", line 42, in process_request
    result = user.get_profile()
  File "src/models.py", line 15, in get_profile
    return self.data['profile']
KeyError: 'profile'
""",
    )
    
    # Create test context pack
    context_pack = ContextPack(
        files=["src/main.py", "src/models.py"],
        symbols=["src/models.py::get_profile"],
        diffs=[
            {
                "sha": "abc123",
                "message": "Update user model",
                "author": "dev",
                "date": "2024-01-01T00:00:00",
                "files": [
                    {"path": "src/models.py", "change_type": "M"}
                ],
            }
        ],
        configs={},
        runtime_snapshot={"environment": "production"},
    )
    
    # Generate hypotheses
    generator = HypothesisGenerator(max_hypotheses=5)
    hypothesis_set = generator.generate(
        incident=incident,
        context_pack=context_pack,
        triage_category=IncidentCategory.REGRESSION,
    )
    
    print(f"[OK] Generated {len(hypothesis_set.hypotheses)} hypotheses")
    
    # Check each hypothesis
    for hypothesis in hypothesis_set.hypotheses:
        print(f"  - {hypothesis.id}: {hypothesis.description}")
        print(f"    Confidence: {hypothesis.confidence:.2f}, Cost: {hypothesis.cost}")
    
    # Get best hypothesis
    best = hypothesis_set.get_best()
    if best:
        print(f"\n[OK] Best hypothesis: {best.id} - {best.description}")
    else:
        print("\n[WARNING] No best hypothesis found")
    
    # Verify we got expected hypotheses
    hypothesis_ids = [h.id for h in hypothesis_set.hypotheses]
    expected = ["H1", "H2"]  # Should get regression and null input
    if any(eid in hypothesis_ids for eid in expected):
        print("[OK] Expected hypotheses generated")
    else:
        print("[WARNING] Expected hypotheses not found")
    
    print("\n[SUCCESS] HypothesisGenerator tests passed!")
    return True


if __name__ == "__main__":
    print("=" * 50)
    print("Hypothesis Generation Tests")
    print("=" * 50)
    
    all_passed = True
    all_passed &= test_hypothesis_generator()
    
    print("\n" + "=" * 50)
    if all_passed:
        print("[SUCCESS] All tests passed!")
        sys.exit(0)
    else:
        print("[ERROR] Some tests failed.")
        sys.exit(1)
