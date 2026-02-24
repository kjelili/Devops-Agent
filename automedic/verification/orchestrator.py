"""
Verification orchestrator - Coordinates all verification steps
"""
import shutil
from pathlib import Path
from typing import Optional, List
import logging

from automedic.core.incident import (
    Patch,
    PatchSet,
    ReproResult,
    VerificationReport,
)
from automedic.core.policy import RepoPolicy
from automedic.verification.runner import TestRunner
from automedic.verification.analysis import StaticAnalyzer

logger = logging.getLogger(__name__)


class VerificationOrchestrator:
    """Orchestrates verification of patches"""
    
    def __init__(self, policy: RepoPolicy, repo_path: Path):
        self.policy = policy
        self.repo_path = Path(repo_path)
        self.test_runner = TestRunner(repo_path, timeout=policy.test_timeout)
        self.analyzer = StaticAnalyzer(repo_path)
        self.work_dir: Optional[Path] = None
    
    def verify_patch(
        self,
        patch: Patch,
        repro_result: ReproResult,
        test_path: Optional[str] = None,
    ) -> VerificationReport:
        """
        Verify a patch fixes the issue and doesn't introduce regressions
        
        Args:
            patch: Patch to verify
            repro_result: Original reproduction result
            test_path: Path to reproduction test
            
        Returns:
            VerificationReport with results
        """
        logger.info(f"Verifying patch {patch.id}")
        
        # Create working copy
        self.work_dir = self._create_work_copy()
        
        try:
            # Apply patch
            patch_applied = self._apply_patch(patch, self.work_dir)
            if not patch_applied:
                return VerificationReport(
                    passed=False,
                    test_matrix={"patch_application": False},
                    warnings=["Failed to apply patch"],
                )
            
            test_matrix = {"patch_application": True}
            warnings = []
            
            # Step 1: Minimal verification - run failing test
            if test_path or repro_result.failing_test:
                test_file = test_path or repro_result.failing_test
                if test_file:
                    test_passed, test_output = self.test_runner.run_test(
                        test_file, test_command=self.policy.test_command
                    )
                    test_matrix["reproduction_test"] = test_passed
                    
                    if not test_passed:
                        logger.warning("Reproduction test still fails after patch")
                        warnings.append("Reproduction test did not pass")
            
            # Step 2: Run linter/static analysis
            linter_passed, linter_output = self.test_runner.run_linter(
                [patch.file_path], linter="ruff"
            )
            test_matrix["linter"] = linter_passed
            
            if not linter_passed:
                warnings.append(f"Linter issues: {linter_output[:200]}")
            
            # Step 3: Static analysis
            analysis = self.analyzer.analyze_patch(patch)
            if analysis["errors"]:
                test_matrix["static_analysis"] = False
                warnings.extend(analysis["errors"])
            else:
                test_matrix["static_analysis"] = True
            
            if analysis["warnings"]:
                warnings.extend(analysis["warnings"])
            
            if analysis["security_issues"]:
                warnings.extend(analysis["security_issues"])
            
            # Step 4: Targeted regression tests
            # Run tests in the same directory/module as the changed file
            file_dir = Path(patch.file_path).parent
            if file_dir != Path("."):
                # Try to find test directory
                test_dir = self._find_test_directory(file_dir)
                if test_dir:
                    regress_passed, regress_output, regress_results = (
                        self.test_runner.run_tests_in_directory(
                            test_dir, test_command=self.policy.test_command
                        )
                    )
                    test_matrix["regression_tests"] = regress_passed
                    test_matrix.update(regress_results)
                    
                    if not regress_passed:
                        warnings.append("Some regression tests failed")
            
            # Determine overall pass/fail
            # Must pass: patch application, reproduction test, linter, static analysis
            critical_tests = [
                test_matrix.get("patch_application", False),
                test_matrix.get("reproduction_test", True),  # Default True if no test
                test_matrix.get("linter", True),  # Default True if linter not available
                test_matrix.get("static_analysis", True),
            ]
            
            all_passed = all(critical_tests)
            
            # Calculate coverage delta (simplified)
            coverage_delta = None
            if patch.file_path:
                original_content = self._read_file(self.repo_path / patch.file_path)
                modified_content = self._read_file(self.work_dir / patch.file_path)
                if original_content and modified_content:
                    coverage_delta = self.analyzer.check_coverage_delta(
                        patch.file_path, original_content, modified_content
                    )
            
            return VerificationReport(
                passed=all_passed,
                test_matrix=test_matrix,
                coverage_delta=coverage_delta,
                warnings=warnings,
            )
        
        finally:
            self._cleanup_work_copy()
    
    def verify_patches(
        self,
        patch_set: PatchSet,
        repro_result: ReproResult,
        test_path: Optional[str] = None,
        max_attempts: int = 3,
    ) -> Optional[VerificationReport]:
        """
        Verify patches in order, return first passing one
        
        Args:
            patch_set: Set of patches to verify
            repro_result: Reproduction result
            test_path: Path to test
            max_attempts: Maximum number of patches to try
            
        Returns:
            VerificationReport for first passing patch, or None
        """
        patches_to_try = patch_set.patches[:max_attempts]
        
        for patch in patches_to_try:
            logger.info(f"Verifying patch {patch.id} (attempt {patches_to_try.index(patch) + 1}/{len(patches_to_try)})")
            
            report = self.verify_patch(patch, repro_result, test_path)
            
            if report.passed:
                logger.info(f"Patch {patch.id} passed verification!")
                return report
            else:
                logger.warning(f"Patch {patch.id} failed verification: {report.warnings}")
        
        logger.error("All patches failed verification")
        return None
    
    def _create_work_copy(self) -> Path:
        """Create a working copy of the repository"""
        import tempfile
        work_dir = Path(tempfile.mkdtemp(prefix="automedic_verify_"))
        
        # Copy repository
        if self.repo_path.exists():
            shutil.copytree(self.repo_path, work_dir, dirs_exist_ok=True)
        
        return work_dir
    
    def _apply_patch(self, patch: Patch, work_dir: Path) -> bool:
        """Apply patch to working copy"""
        try:
            # Parse unified diff and apply
            # This is simplified - in production would use patch command or proper diff library
            file_path = work_dir / patch.file_path
            
            if not file_path.exists():
                logger.error(f"File {patch.file_path} not found in working copy")
                return False
            
            # Read original content
            with open(file_path, "r", encoding="utf-8") as f:
                original_content = f.read()
            
            # Apply diff (simplified - would use proper patch library)
            modified_content = self._apply_unified_diff(original_content, patch.diff)
            
            # Write modified content
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(modified_content)
            
            logger.info(f"Applied patch to {patch.file_path}")
            return True
        
        except Exception as e:
            logger.error(f"Error applying patch: {e}")
            return False
    
    def _apply_unified_diff(self, original: str, diff: str) -> str:
        """Apply unified diff to content"""
        # Parse unified diff
        lines = original.splitlines(keepends=True)
        diff_lines = diff.splitlines()
        
        # Find hunk start
        hunk_start = None
        for i, line in enumerate(diff_lines):
            if line.startswith("@@"):
                # Parse hunk header: @@ -start,count +start,count @@
                # Extract line numbers
                parts = line.split()
                if len(parts) >= 3:
                    old_range = parts[1]  # e.g., "-5,3"
                    new_range = parts[2]  # e.g., "+5,4"
                    
                    # Extract start line (1-indexed, convert to 0-indexed)
                    old_start = int(old_range.split(",")[0].lstrip("-")) - 1
                    hunk_start = i
                    break
        
        if hunk_start is None:
            logger.warning("Could not parse diff hunk, returning original")
            return original
        
        # Apply changes
        result_lines = lines.copy()
        current_line = old_start
        i = hunk_start + 1
        
        while i < len(diff_lines):
            line = diff_lines[i]
            
            if line.startswith("@@"):
                # New hunk, would need to handle multiple hunks
                break
            elif line.startswith(" "):
                # Context line, skip
                current_line += 1
            elif line.startswith("-"):
                # Remove line
                if 0 <= current_line < len(result_lines):
                    result_lines.pop(current_line)
                # Don't increment current_line
            elif line.startswith("+"):
                # Add line
                new_line = line[1:] + "\n" if not line[1:].endswith("\n") else line[1:]
                result_lines.insert(current_line, new_line)
                current_line += 1
            elif line.startswith("\\"):
                # No newline at end of file
                pass
            else:
                # End of hunk
                break
            
            i += 1
        
        return "".join(result_lines)
    
    def _find_test_directory(self, file_dir: Path) -> Optional[str]:
        """Find test directory for a file"""
        # Common test directory patterns
        test_patterns = ["tests", "test", "__tests__", "spec"]
        
        for pattern in test_patterns:
            test_dir = self.work_dir / pattern
            if test_dir.exists():
                return pattern
        
        # Check if file_dir has a corresponding test dir
        for pattern in test_patterns:
            test_dir = self.work_dir / pattern / file_dir
            if test_dir.exists():
                return str(Path(pattern) / file_dir)
        
        return None
    
    def _read_file(self, file_path: Path) -> Optional[str]:
        """Read file content"""
        if not file_path.exists():
            return None
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.warning(f"Error reading file {file_path}: {e}")
            return None
    
    def _cleanup_work_copy(self):
        """Clean up working copy"""
        if self.work_dir and self.work_dir.exists():
            try:
                shutil.rmtree(self.work_dir, ignore_errors=True)
                logger.info(f"Cleaned up work copy at {self.work_dir}")
            except Exception as e:
                logger.warning(f"Error cleaning up work copy: {e}")
