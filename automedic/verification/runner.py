"""
Test execution runner for verification
"""
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

from automedic.core.incident import Patch, ReproResult

logger = logging.getLogger(__name__)


class TestRunner:
    """Runs tests for verification"""
    
    def __init__(self, repo_path: Path, timeout: int = 300):
        self.repo_path = Path(repo_path)
        self.timeout = timeout
    
    def run_test(self, test_path: str, test_command: str = "pytest") -> Tuple[bool, str]:
        """
        Run a specific test
        
        Args:
            test_path: Path to test file
            test_command: Command to run tests
            
        Returns:
            Tuple of (passed, output)
        """
        logger.info(f"Running test {test_path}")
        
        full_test_path = self.repo_path / test_path
        if not full_test_path.exists():
            return False, f"Test file {test_path} not found"
        
        # Build command
        if test_command == "pytest":
            cmd = ["python", "-m", "pytest", str(full_test_path), "-v", "--tb=short"]
        elif test_command == "unittest":
            cmd = ["python", "-m", "unittest", str(full_test_path)]
        else:
            cmd = test_command.split() + [str(full_test_path)]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            
            output = result.stdout + result.stderr
            passed = result.returncode == 0
            
            return passed, output
        
        except subprocess.TimeoutExpired:
            return False, f"Test execution timed out after {self.timeout} seconds"
        except Exception as e:
            return False, str(e)
    
    def run_tests_in_directory(
        self, test_dir: str, test_command: str = "pytest"
    ) -> Tuple[bool, str, Dict[str, bool]]:
        """
        Run all tests in a directory
        
        Args:
            test_dir: Directory containing tests
            test_command: Command to run tests
            
        Returns:
            Tuple of (all_passed, output, test_results)
        """
        logger.info(f"Running tests in {test_dir}")
        
        test_dir_path = self.repo_path / test_dir
        if not test_dir_path.exists():
            return False, f"Test directory {test_dir} not found", {}
        
        # Build command
        if test_command == "pytest":
            cmd = ["python", "-m", "pytest", str(test_dir_path), "-v", "--tb=short"]
        else:
            cmd = test_command.split() + [str(test_dir_path)]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=self.timeout * 2,  # More time for multiple tests
            )
            
            output = result.stdout + result.stderr
            passed = result.returncode == 0
            
            # Parse test results (simplified)
            test_results = self._parse_test_results(output)
            
            return passed, output, test_results
        
        except subprocess.TimeoutExpired:
            return False, f"Test execution timed out", {}
        except Exception as e:
            return False, str(e), {}
    
    def _parse_test_results(self, output: str) -> Dict[str, bool]:
        """Parse test results from output"""
        results = {}
        
        # Simple parsing for pytest output
        lines = output.split("\n")
        for line in lines:
            if "PASSED" in line or "passed" in line:
                # Extract test name
                parts = line.split()
                for part in parts:
                    if "::" in part or "test_" in part:
                        results[part] = True
            elif "FAILED" in line or "failed" in line:
                parts = line.split()
                for part in parts:
                    if "::" in part or "test_" in part:
                        results[part] = False
        
        return results
    
    def run_linter(self, file_paths: List[str], linter: str = "ruff") -> Tuple[bool, str]:
        """
        Run linter on files
        
        Args:
            file_paths: List of file paths to lint
            linter: Linter to use (ruff, pylint, flake8, etc.)
            
        Returns:
            Tuple of (passed, output)
        """
        logger.info(f"Running linter {linter} on {len(file_paths)} files")
        
        if not file_paths:
            return True, "No files to lint"
        
        # Build command based on linter
        if linter == "ruff":
            cmd = ["python", "-m", "ruff", "check"] + file_paths
        elif linter == "pylint":
            cmd = ["python", "-m", "pylint"] + file_paths
        elif linter == "flake8":
            cmd = ["python", "-m", "flake8"] + file_paths
        else:
            return True, f"Linter {linter} not supported"
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=60,
            )
            
            output = result.stdout + result.stderr
            # Linter passes if exit code is 0
            passed = result.returncode == 0
            
            return passed, output
        
        except FileNotFoundError:
            logger.warning(f"Linter {linter} not found, skipping")
            return True, f"Linter {linter} not installed"
        except Exception as e:
            return False, str(e)
