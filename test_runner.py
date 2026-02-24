#!/usr/bin/env python
"""
Test Runner - Run all AutoMedic AI tests in sequence
"""
import sys
import subprocess
import os

# Configure encoding for Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

TESTS = [
    "test_setup.py",
    "test_context_builder.py",
    "test_hypothesis.py",
    "test_reproducer.py",
    "test_fix_synthesis.py",
    "test_verification.py",
    "test_risk_scoring.py",
    "test_pr_creation.py",
    "test_explainability.py",
    "test_deployment.py",
    "test_learning.py",
]


def run_test(test_file):
    """Run a single test file"""
    if not os.path.exists(test_file):
        print(f"⚠️  {test_file} not found - skipping")
        return None
    
    try:
        result = subprocess.run(
            [sys.executable, test_file],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',  # Replace encoding errors instead of failing
            timeout=300,  # 5 minute timeout per test
        )
        return {
            "file": test_file,
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
        }
    except subprocess.TimeoutExpired:
        return {
            "file": test_file,
            "success": False,
            "stdout": "",
            "stderr": "Test timed out after 5 minutes",
            "returncode": -1,
        }
    except Exception as e:
        return {
            "file": test_file,
            "success": False,
            "stdout": "",
            "stderr": str(e),
            "returncode": -1,
        }


def main():
    """Run all tests and print summary"""
    print("=" * 70)
    print("AutoMedic AI - Test Runner")
    print("=" * 70)
    print()
    
    results = []
    
    for test in TESTS:
        print(f"Running {test}...")
        print("-" * 70)
        
        result = run_test(test)
        
        if result is None:
            continue
        
        if result["success"]:
            print(f"✅ {test} PASSED")
            # Print last few lines of output
            if result["stdout"]:
                lines = result["stdout"].split("\n")
                if len(lines) > 5:
                    print("\n".join(lines[-5:]))
        else:
            print(f"❌ {test} FAILED (exit code: {result['returncode']})")
            if result["stderr"]:
                print("STDERR:")
                print(result["stderr"][:500])  # First 500 chars
            if result["stdout"]:
                # Show last 20 lines
                lines = result["stdout"].split("\n")
                if len(lines) > 20:
                    print("\n".join(lines[-20:]))
                else:
                    print(result["stdout"])
        
        results.append(result)
        print()
    
    # Summary
    print("=" * 70)
    print("Test Summary")
    print("=" * 70)
    
    passed = sum(1 for r in results if r and r["success"])
    failed = sum(1 for r in results if r and not r["success"])
    skipped = len(TESTS) - len(results)
    total = len(TESTS)
    
    print(f"Total Tests: {total}")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    if skipped > 0:
        print(f"⏭️  Skipped: {skipped}")
    
    print()
    
    if failed > 0:
        print("Failed Tests:")
        for r in results:
            if r and not r["success"]:
                print(f"  - {r['file']}")
        print()
    
    if passed == total:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed. Review output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
