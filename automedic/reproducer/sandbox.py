"""
Sandbox execution environment
"""
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import logging
import os

logger = logging.getLogger(__name__)


class SandboxExecutor:
    """Executes tests in an isolated sandbox environment"""
    
    def __init__(self, repo_path: Path, timeout: int = 300):
        self.repo_path = Path(repo_path)
        self.timeout = timeout
        self.work_dir: Optional[Path] = None
    
    def execute_test(
        self, test_path: str, test_command: str = "pytest"
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Execute a test in sandbox
        
        Args:
            test_path: Path to test file
            test_command: Command to run tests (pytest, unittest, etc.)
            
        Returns:
            Tuple of (success, output, error_message)
        """
        logger.info(f"Executing test {test_path} in sandbox")
        
        # Create temporary work directory
        self.work_dir = Path(tempfile.mkdtemp(prefix="automedic_sandbox_"))
        
        try:
            # Copy repository to sandbox (or use symlink for efficiency)
            sandbox_repo = self.work_dir / "repo"
            if self.repo_path.exists():
                shutil.copytree(self.repo_path, sandbox_repo, dirs_exist_ok=True)
            else:
                logger.warning(f"Repository path {self.repo_path} does not exist")
                return False, "", "Repository path does not exist"
            
            # Change to repo directory
            os.chdir(sandbox_repo)
            
            # Determine test command
            full_test_path = sandbox_repo / test_path
            if not full_test_path.exists():
                logger.error(f"Test file {full_test_path} does not exist")
                return False, "", f"Test file {test_path} not found"
            
            # Run test
            if test_command == "pytest":
                cmd = ["python", "-m", "pytest", str(full_test_path), "-v", "--tb=short"]
            elif test_command == "unittest":
                cmd = ["python", "-m", "unittest", str(full_test_path)]
            else:
                # Custom command
                cmd = test_command.split() + [str(full_test_path)]
            
            logger.info(f"Running command: {' '.join(cmd)}")
            
            try:
                result = subprocess.run(
                    cmd,
                    cwd=sandbox_repo,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                )
                
                output = result.stdout + result.stderr
                
                # Test passes if exit code is 0, but we want it to FAIL (reproduce the bug)
                # So success = test failed (reproduced the bug)
                if result.returncode != 0:
                    # Test failed - this is good! It means we reproduced the bug
                    logger.info("Test failed as expected - bug reproduced!")
                    return True, output, None
                else:
                    # Test passed - bug not reproduced
                    logger.warning("Test passed - bug not reproduced")
                    return False, output, "Test passed but expected to fail (bug not reproduced)"
            
            except subprocess.TimeoutExpired:
                logger.error(f"Test execution timed out after {self.timeout} seconds")
                return False, "", f"Test execution timed out after {self.timeout} seconds"
            
            except Exception as e:
                logger.error(f"Error executing test: {e}")
                return False, "", str(e)
        
        finally:
            # Cleanup
            self.cleanup()
    
    def execute_with_docker(
        self, test_path: str, docker_image: str = "python:3.11"
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Execute test in Docker container (more isolated)
        
        Args:
            test_path: Path to test file
            docker_image: Docker image to use
            
        Returns:
            Tuple of (success, output, error_message)
        """
        logger.info(f"Executing test {test_path} in Docker container")
        
        # Check if Docker is available
        try:
            subprocess.run(["docker", "--version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("Docker not available, falling back to local execution")
            return self.execute_test(test_path)
        
        # Create temporary work directory
        self.work_dir = Path(tempfile.mkdtemp(prefix="automedic_docker_"))
        
        try:
            # Copy repository
            sandbox_repo = self.work_dir / "repo"
            if self.repo_path.exists():
                shutil.copytree(self.repo_path, sandbox_repo, dirs_exist_ok=True)
            else:
                return False, "", "Repository path does not exist"
            
            # Create Dockerfile
            dockerfile_content = f"""
FROM {docker_image}
WORKDIR /app
COPY . /app
RUN pip install pytest || true
CMD ["python", "-m", "pytest", "{test_path}", "-v"]
"""
            
            dockerfile_path = sandbox_repo / "Dockerfile.test"
            with open(dockerfile_path, "w") as f:
                f.write(dockerfile_content)
            
            # Build and run
            container_name = f"automedic_test_{os.getpid()}"
            
            try:
                # Build image
                build_cmd = [
                    "docker", "build",
                    "-f", str(dockerfile_path),
                    "-t", container_name,
                    str(sandbox_repo),
                ]
                
                build_result = subprocess.run(
                    build_cmd,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                )
                
                if build_result.returncode != 0:
                    return False, build_result.stderr, "Docker build failed"
                
                # Run container
                run_cmd = [
                    "docker", "run",
                    "--rm",
                    "--name", container_name,
                    container_name,
                ]
                
                run_result = subprocess.run(
                    run_cmd,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                )
                
                output = run_result.stdout + run_result.stderr
                
                # Cleanup image
                subprocess.run(
                    ["docker", "rmi", container_name],
                    capture_output=True,
                    stderr=subprocess.DEVNULL,
                )
                
                # Success = test failed (reproduced bug)
                return run_result.returncode != 0, output, None
            
            except subprocess.TimeoutExpired:
                return False, "", "Docker execution timed out"
            except Exception as e:
                return False, "", str(e)
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up sandbox environment"""
        if self.work_dir and self.work_dir.exists():
            try:
                shutil.rmtree(self.work_dir, ignore_errors=True)
                logger.info(f"Cleaned up sandbox at {self.work_dir}")
            except Exception as e:
                logger.warning(f"Error cleaning up sandbox: {e}")
