"""
PR Creation and Automation
"""
import re
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

try:
    from git import Repo, Commit
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False

from automedic.core.incident import (
    IncidentEnvelope,
    TriageReport,
    ContextPack,
    Hypothesis,
    Patch,
    VerificationReport,
    ReproResult,
)
from automedic.core.policy import RepoPolicy
from automedic.core.risk import RiskAssessment

logger = logging.getLogger(__name__)


class PRCreator:
    """
    Creates pull requests with patches, tests, and documentation
    """
    
    def __init__(self, policy: RepoPolicy, repo_path: Path):
        self.policy = policy
        self.repo_path = Path(repo_path)
        
        if not GIT_AVAILABLE:
            raise RuntimeError("GitPython is required for PR creation")
        
        if not (self.repo_path / ".git").exists():
            raise ValueError(f"Not a git repository: {self.repo_path}")
        
        self.repo = Repo(self.repo_path)
    
    def create_branch(self, incident_id: str, slug: Optional[str] = None) -> str:
        """
        Create a branch for the fix
        
        Args:
            incident_id: Incident identifier
            slug: Short description slug (auto-generated if not provided)
            
        Returns:
            Branch name
        """
        if not slug:
            slug = self._generate_slug(incident_id)
        
        branch_name = f"{self.policy.branch_prefix}/incident-{incident_id}-{slug}"
        
        # Ensure we're on the base branch
        try:
            self.repo.git.checkout(self.policy.base_branch)
        except:
            # Try master if main doesn't exist
            try:
                self.repo.git.checkout("master")
            except:
                pass
        
        # Create and checkout new branch
        if branch_name in [b.name for b in self.repo.branches]:
            logger.warning(f"Branch {branch_name} already exists, checking it out")
            self.repo.git.checkout(branch_name)
        else:
            self.repo.git.checkout("-b", branch_name)
            logger.info(f"Created branch: {branch_name}")
        
        return branch_name
    
    def apply_patch(self, patch: Patch) -> bool:
        """
        Apply a patch to the working directory
        
        Args:
            patch: Patch to apply
            
        Returns:
            True if patch was applied successfully
        """
        file_path = self.repo_path / patch.file_path
        
        if not file_path.exists():
            logger.warning(f"File {patch.file_path} does not exist, creating it")
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.touch()
        
        # Read current content
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except:
            content = ""
        
        # Apply diff (simple line-by-line for now)
        # In production, use a proper diff library like unidiff
        try:
            new_content = self._apply_diff(content, patch.diff)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            logger.info(f"Applied patch to {patch.file_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to apply patch: {e}")
            return False
    
    def commit_changes(
        self,
        patch: Patch,
        repro_result: Optional[ReproResult] = None,
        incident_notes: Optional[str] = None,
    ) -> Optional[str]:
        """
        Commit changes including fix, test, and notes
        
        Args:
            patch: Applied patch
            repro_result: Reproduction test result
            incident_notes: Additional notes
            
        Returns:
            Commit SHA or None if failed
        """
        # Stage the patch file
        self.repo.git.add(patch.file_path)
        
        # Stage the reproducer test if it exists
        if repro_result and repro_result.failing_test:
            test_path = Path(repro_result.failing_test)
            if test_path.exists():
                self.repo.git.add(str(test_path))
        
        # Create incident notes file
        if incident_notes:
            notes_path = self.repo_path / f"incident_{patch.id.split('-')[0]}.md"
            with open(notes_path, "w", encoding="utf-8") as f:
                f.write(incident_notes)
            self.repo.git.add(str(notes_path))
        
        # Check if there are any changes to commit
        if not self.repo.is_dirty() and not self.repo.untracked_files:
            logger.warning("No changes to commit")
            return None
        
        # Create commit
        commit_message = self._generate_commit_message(patch, repro_result)
        try:
            commit = self.repo.index.commit(commit_message)
            logger.info(f"Created commit: {commit.hexsha[:8]}")
            return commit.hexsha
        except Exception as e:
            logger.error(f"Failed to create commit: {e}")
            return None
    
    def generate_pr_body(
        self,
        incident: IncidentEnvelope,
        triage_report: TriageReport,
        context_pack: ContextPack,
        hypothesis: Hypothesis,
        patch: Patch,
        repro_result: ReproResult,
        verification_report: VerificationReport,
        risk_assessment: RiskAssessment,
    ) -> str:
        """
        Generate comprehensive PR body
        
        Args:
            incident: Incident envelope
            triage_report: Triage analysis
            context_pack: Context information
            hypothesis: Root cause hypothesis
            patch: Applied patch
            repro_result: Reproduction test results
            verification_report: Verification results
            risk_assessment: Risk assessment
            
        Returns:
            PR body markdown
        """
        body_parts = []
        
        # Summary
        body_parts.append("## Summary")
        body_parts.append(f"Auto-fix for incident **{incident.incident_id}** ({incident.severity.value})")
        body_parts.append(f"")
        body_parts.append(f"**Service:** {incident.service}")
        body_parts.append(f"**Environment:** {incident.environment}")
        body_parts.append(f"**Category:** {triage_report.category.value}")
        body_parts.append(f"")
        
        # How to reproduce
        body_parts.append("## How to Reproduce")
        if repro_result.failing_test:
            body_parts.append(f"Run the reproduction test:")
            body_parts.append(f"```bash")
            body_parts.append(f"pytest {repro_result.failing_test}")
            body_parts.append(f"```")
        else:
            body_parts.append(f"```bash")
            body_parts.append(hypothesis.minimal_test)
            body_parts.append(f"```")
        body_parts.append(f"")
        
        # Root cause
        body_parts.append("## Root Cause")
        body_parts.append(hypothesis.description)
        body_parts.append(f"")
        body_parts.append(f"**Confidence:** {hypothesis.confidence:.1%}")
        body_parts.append(f"")
        
        # Stack trace mapping
        if incident.stacktrace:
            body_parts.append("### Stack Trace")
            body_parts.append(f"```")
            # Truncate long stack traces
            stack_lines = incident.stacktrace.split("\n")[:20]
            body_parts.append("\n".join(stack_lines))
            if len(incident.stacktrace.split("\n")) > 20:
                body_parts.append("... (truncated)")
            body_parts.append(f"```")
            body_parts.append(f"")
        
        # Fix explanation
        body_parts.append("## Fix Explanation")
        body_parts.append(patch.description)
        body_parts.append(f"")
        body_parts.append(f"**File:** `{patch.file_path}`")
        body_parts.append(f"**Confidence:** {patch.confidence:.1%}")
        body_parts.append(f"")
        
        # Verification results
        body_parts.append("## Verification Results")
        body_parts.append(f"**Status:** {'✅ PASSED' if verification_report.passed else '❌ FAILED'}")
        body_parts.append(f"")
        if verification_report.test_matrix:
            body_parts.append("**Test Matrix:**")
            for test_name, passed in verification_report.test_matrix.items():
                status = "✅" if passed else "❌"
                body_parts.append(f"- {status} {test_name}")
            body_parts.append(f"")
        if verification_report.coverage_delta is not None:
            delta_sign = "+" if verification_report.coverage_delta >= 0 else ""
            body_parts.append(f"**Coverage Change:** {delta_sign}{verification_report.coverage_delta:.2%}")
            body_parts.append(f"")
        if verification_report.warnings:
            body_parts.append("**Warnings:**")
            for warning in verification_report.warnings:
                body_parts.append(f"- ⚠️ {warning}")
            body_parts.append(f"")
        
        # Risk score
        body_parts.append("## Risk Assessment")
        body_parts.append(f"**Risk Score:** {risk_assessment.risk_score:.1f}/100")
        body_parts.append(f"**Recommended Action:** `{risk_assessment.recommended_action}`")
        body_parts.append(f"")
        body_parts.append(risk_assessment.reasoning)
        body_parts.append(f"")
        
        # Rollback notes
        body_parts.append("## Rollback Notes")
        body_parts.append(f"If this fix causes issues, revert commit `{patch.id}` and redeploy.")
        body_parts.append(f"")
        
        # Suggested monitors
        body_parts.append("## Suggested Monitors")
        body_parts.append(f"Consider adding alerts for:")
        body_parts.append(f"- Similar error patterns in `{incident.service}`")
        body_parts.append(f"- Performance degradation in affected endpoints")
        body_parts.append(f"")
        
        # Auto-generated notice
        body_parts.append("---")
        body_parts.append(f"*This PR was auto-generated by AutoMedic AI*")
        body_parts.append(f"*Incident ID: {incident.incident_id}*")
        body_parts.append(f"*Generated: {datetime.utcnow().isoformat()}*")
        
        return "\n".join(body_parts)
    
    def get_reviewers(
        self,
        patch: Patch,
        context_pack: ContextPack,
    ) -> List[str]:
        """
        Determine reviewers based on CODEOWNERS and context
        
        Args:
            patch: Applied patch
            context_pack: Context information
            
        Returns:
            List of reviewer usernames/emails
        """
        reviewers = []
        
        # Get CODEOWNERS
        from automedic.context.repo import RepositoryManager
        repo_manager = RepositoryManager("", work_dir=str(self.repo_path.parent))
        repo_manager.repo = self.repo
        repo_manager.checkout_path = self.repo_path
        
        codeowners = repo_manager.get_codeowners()
        
        # Find matching owners for the patched file
        for pattern, owners in codeowners.items():
            if self._matches_pattern(patch.file_path, pattern):
                reviewers.extend(owners)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_reviewers = []
        for reviewer in reviewers:
            if reviewer not in seen:
                seen.add(reviewer)
                unique_reviewers.append(reviewer)
        
        # If no CODEOWNERS match, use default from policy if available
        if not unique_reviewers and hasattr(self.policy, 'default_reviewers'):
            unique_reviewers = self.policy.default_reviewers or []
        
        return unique_reviewers
    
    def _generate_slug(self, incident_id: str) -> str:
        """Generate a short slug from incident ID"""
        # Use first 8 chars of incident ID
        return incident_id[:8].lower()
    
    def _apply_diff(self, content: str, diff: str) -> str:
        """
        Apply a unified diff to content (simplified implementation)
        
        Note: This is a simplified implementation. In production, use a proper
        diff library like unidiff or python-patch.
        """
        lines = content.splitlines(keepends=True)
        diff_lines = diff.splitlines()
        
        # Parse diff to get line numbers and changes
        # This is a simplified parser - production should use a proper library
        current_line = 0
        new_lines = lines.copy()
        
        i = 0
        while i < len(diff_lines):
            line = diff_lines[i]
            
            # Skip header lines
            if line.startswith("---") or line.startswith("+++"):
                i += 1
                continue
            
            # Parse hunk header: @@ -start,count +start,count @@
            if line.startswith("@@"):
                match = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
                if match:
                    old_start = int(match.group(1)) - 1  # Convert to 0-based
                    old_count = int(match.group(2)) if match.group(2) else 1
                    new_start = int(match.group(3)) - 1
                    new_count = int(match.group(4)) if match.group(4) else 1
                    
                    # Remove old lines
                    if old_count > 0:
                        del new_lines[old_start:old_start + old_count]
                    
                    # Insert new lines
                    i += 1
                    new_content_lines = []
                    while i < len(diff_lines) and not diff_lines[i].startswith("@@"):
                        if diff_lines[i].startswith("+"):
                            new_content_lines.append(diff_lines[i][1:])
                        elif diff_lines[i].startswith("-"):
                            pass  # Already removed
                        i += 1
                    
                    # Insert new lines
                    for j, new_line in enumerate(new_content_lines):
                        new_lines.insert(old_start + j, new_line)
                    
                    current_line = old_start + len(new_content_lines)
                else:
                    i += 1
            else:
                i += 1
        
        return "".join(new_lines)
    
    def _generate_commit_message(
        self,
        patch: Patch,
        repro_result: Optional[ReproResult] = None,
    ) -> str:
        """Generate commit message"""
        parts = [f"fix: {patch.description}"]
        parts.append(f"")
        parts.append(f"Auto-fix for patch {patch.id}")
        if repro_result and repro_result.failing_test:
            parts.append(f"")
            parts.append(f"Test: {repro_result.failing_test}")
        return "\n".join(parts)
    
    def _matches_pattern(self, file_path: str, pattern: str) -> bool:
        """
        Check if file path matches CODEOWNERS pattern
        
        Simplified pattern matching - supports:
        - Exact paths
        - Wildcards (*)
        - Directory patterns (ends with /)
        """
        # Convert pattern to regex
        regex_pattern = pattern.replace("*", ".*").replace("/", r"\/")
        if pattern.endswith("/"):
            regex_pattern = regex_pattern + ".*"
        else:
            regex_pattern = regex_pattern + "$"
        
        try:
            return bool(re.match(regex_pattern, file_path))
        except:
            return False
