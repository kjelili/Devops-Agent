"""
Test script for Fix Synthesis
"""
import sys
import tempfile
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from automedic.core.incident import (
    IncidentEnvelope,
    Severity,
    ContextPack,
    Hypothesis,
    ReproResult,
)
from automedic.core.policy import RepoPolicy
from automedic.fix.synthesizer import FixSynthesizer
from automedic.fix.guardrails import GuardrailChecker


def test_fix_synthesizer():
    """Test fix synthesizer"""
    print("Testing FixSynthesizer...")
    
    # Create temporary directory
    temp_dir = Path(tempfile.mkdtemp())
    (temp_dir / "src").mkdir()
    
    # Create a test file with a bug
    test_file = temp_dir / "src" / "main.py"
    test_file.write_text("""
def process_user(user):
    return user['profile']
""")
    
    # Create policy
    policy = RepoPolicy(
        repo_url="https://github.com/test/repo",
        service_name="test-service",
        environment="production"
    )
    
    # Create synthesizer
    synthesizer = FixSynthesizer(policy, temp_dir)
    
    # Create test incident
    incident = IncidentEnvelope(
        incident_id="test-123",
        environment="production",
        service="test-service",
        severity=Severity.MEDIUM,
        stacktrace="KeyError: 'profile'",
    )
    
    # Create hypothesis
    hypothesis = Hypothesis(
        id="H2",
        description="Null or empty input not properly handled",
        confidence=0.7,
        expected_reproduction="Error occurs with None/null/empty values",
        minimal_test="# Test null input",
        candidate_fix_pattern="Add null checks",
        cost=10,
    )
    
    # Create context pack
    context_pack = ContextPack(
        files=["src/main.py"],
        symbols=["src/main.py::process_user"],
        diffs=[],
        configs={},
    )
    
    # Create repro result
    repro_result = ReproResult(
        reproduced=True,
        failing_test="tests/test_incident_test-123_h2.py",
    )
    
    # Generate fixes
    patch_set = synthesizer.generate_fixes(
        incident=incident,
        hypothesis=hypothesis,
        context_pack=context_pack,
        repro_result=repro_result,
    )
    
    print(f"[OK] Generated {len(patch_set.patches)} patch candidates")
    
    for patch in patch_set.patches:
        print(f"  - {patch.id}: {patch.description}")
        print(f"    Risk: {patch.risk_score:.1f}, Confidence: {patch.confidence:.2f}")
        print(f"    File: {patch.file_path}")
    
    # Test guardrails
    guardrails = GuardrailChecker(policy)
    valid_patches = guardrails.filter_patches(patch_set.patches)
    print(f"[OK] {len(valid_patches)} patches passed guardrails")
    
    # Cleanup
    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)
    
    print("\n[SUCCESS] FixSynthesizer tests passed!")
    return True


if __name__ == "__main__":
    print("=" * 50)
    print("Fix Synthesis Tests")
    print("=" * 50)
    
    all_passed = True
    all_passed &= test_fix_synthesizer()
    
    print("\n" + "=" * 50)
    if all_passed:
        print("[SUCCESS] All tests passed!")
        sys.exit(0)
    else:
        print("[ERROR] Some tests failed.")
        sys.exit(1)
