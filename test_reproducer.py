"""
Test script for Reproducer Builder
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
)
from automedic.core.policy import RepoPolicy
from automedic.reproducer.builder import ReproducerBuilder


def test_reproducer_builder():
    """Test reproducer builder"""
    print("Testing ReproducerBuilder...")
    
    # Create temporary directory
    temp_dir = Path(tempfile.mkdtemp())
    
    # Create a simple test repo structure
    (temp_dir / "src").mkdir()
    (temp_dir / "tests").mkdir()
    
    # Create a simple Python file
    test_file = temp_dir / "src" / "main.py"
    test_file.write_text("""
def process_user(user):
    return user['profile']
""")
    
    # Create test builder
    builder = ReproducerBuilder(temp_dir, test_dir="tests")
    
    # Create test incident
    incident = IncidentEnvelope(
        incident_id="test-123",
        environment="production",
        service="test-service",
        severity=Severity.MEDIUM,
        stacktrace="""
Traceback (most recent call last):
  File "src/main.py", line 2, in process_user
    return user['profile']
KeyError: 'profile'
""",
    )
    
    # Create test hypothesis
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
    
    # Generate test
    test_path = builder.generate_test(incident, hypothesis, context_pack)
    print(f"[OK] Generated test at {test_path}")
    
    # Check if test file exists
    full_test_path = temp_dir / test_path
    if full_test_path.exists():
        print("[OK] Test file created successfully")
        
        # Read and verify test content
        test_content = full_test_path.read_text()
        if "test_reproduce_h2" in test_content:
            print("[OK] Test content looks correct")
        else:
            print("[WARNING] Test content may be incomplete")
    else:
        print("[ERROR] Test file was not created")
        return False
    
    # Cleanup
    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)
    
    print("\n[SUCCESS] ReproducerBuilder tests passed!")
    return True


if __name__ == "__main__":
    print("=" * 50)
    print("Reproducer Builder Tests")
    print("=" * 50)
    
    all_passed = True
    all_passed &= test_reproducer_builder()
    
    print("\n" + "=" * 50)
    if all_passed:
        print("[SUCCESS] All tests passed!")
        sys.exit(0)
    else:
        print("[ERROR] Some tests failed.")
        sys.exit(1)
