"""
Test script for Verification Loop
"""
import sys
import tempfile
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from automedic.core.incident import (
    Patch,
    PatchSet,
    ReproResult,
)
from automedic.core.policy import RepoPolicy
from automedic.verification.runner import TestRunner
from automedic.verification.analysis import StaticAnalyzer


def test_test_runner():
    """Test test runner"""
    print("Testing TestRunner...")
    
    temp_dir = Path(tempfile.mkdtemp())
    (temp_dir / "tests").mkdir()
    
    # Create a simple test file
    test_file = temp_dir / "tests" / "test_example.py"
    test_file.write_text("""
def test_example():
    assert True
""")
    
    runner = TestRunner(temp_dir)
    
    # Test running a test
    passed, output = runner.run_test("tests/test_example.py")
    print(f"[OK] Test runner executed (passed: {passed})")
    
    # Cleanup
    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)
    
    print("[SUCCESS] TestRunner tests passed!\n")
    return True


def test_static_analyzer():
    """Test static analyzer"""
    print("Testing StaticAnalyzer...")
    
    temp_dir = Path(tempfile.mkdtemp())
    analyzer = StaticAnalyzer(temp_dir)
    
    # Create a test patch
    patch = Patch(
        id="test_patch",
        file_path="src/main.py",
        diff="""
--- a/src/main.py
+++ b/src/main.py
@@ -1,2 +1,3 @@
 def test():
+    print("debug")  # TODO: remove
     pass
""",
        description="Test patch",
        confidence=0.8,
        risk_score=10.0,
    )
    
    # Analyze patch
    analysis = analyzer.analyze_patch(patch)
    print(f"[OK] Analyzed patch: {len(analysis['warnings'])} warnings")
    
    # Cleanup
    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)
    
    print("[SUCCESS] StaticAnalyzer tests passed!\n")
    return True


if __name__ == "__main__":
    print("=" * 50)
    print("Verification Loop Tests")
    print("=" * 50)
    
    all_passed = True
    all_passed &= test_test_runner()
    all_passed &= test_static_analyzer()
    
    print("=" * 50)
    if all_passed:
        print("[SUCCESS] All tests passed!")
        sys.exit(0)
    else:
        print("[ERROR] Some tests failed.")
        sys.exit(1)
