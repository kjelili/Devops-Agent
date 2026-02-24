"""
Guardrails for fix validation
"""
import re
from typing import List, Optional, Tuple
import logging

from automedic.core.incident import Patch
from automedic.core.policy import RepoPolicy

logger = logging.getLogger(__name__)


class GuardrailChecker:
    """Validates patches against safety guardrails"""
    
    def __init__(self, policy: RepoPolicy):
        self.policy = policy
    
    def validate_patch(self, patch: Patch) -> Tuple[bool, Optional[str]]:
        """
        Validate a patch against guardrails
        
        Args:
            patch: Patch to validate
            
        Returns:
            Tuple of (is_valid, rejection_reason)
        """
        # Check 1: Denylisted paths
        if not self.policy.is_path_allowed(patch.file_path):
            return False, f"File path {patch.file_path} is in denylist"
        
        # Check 2: Broad refactor detection
        if self._is_broad_refactor(patch):
            return False, "Patch introduces broad refactoring"
        
        # Check 3: New dependencies
        if self._adds_new_dependencies(patch):
            return False, "Patch adds new dependencies"
        
        # Check 4: Security checks
        if self._weakens_security(patch):
            return False, "Patch weakens security checks"
        
        # Check 5: Public API changes
        if self._changes_public_api(patch):
            return False, "Patch changes public API unexpectedly"
        
        # Check 6: Change size limits
        if self._exceeds_size_limits(patch):
            return False, f"Patch exceeds size limits (max {self.policy.max_loc_change} LOC)"
        
        return True, None
    
    def _is_broad_refactor(self, patch: Patch) -> bool:
        """Check if patch introduces broad refactoring"""
        diff = patch.diff.lower()
        
        # Heuristics for broad refactoring
        refactor_indicators = [
            "refactor",
            "rename",
            "restructure",
            "reorganize",
            "rewrite",
        ]
        
        # Count changed lines
        diff_lines = patch.diff.split("\n")
        changed_lines = [l for l in diff_lines if l.startswith("+") or l.startswith("-")]
        
        # If many changes or refactor keywords, likely a refactor
        if len(changed_lines) > self.policy.max_loc_change * 2:
            return True
        
        if any(indicator in diff for indicator in refactor_indicators):
            return True
        
        return False
    
    def _adds_new_dependencies(self, patch: Patch) -> bool:
        """Check if patch adds new dependencies"""
        diff = patch.diff.lower()
        
        # Check for import statements
        new_imports = []
        for line in patch.diff.split("\n"):
            if line.startswith("+") and ("import " in line or "from " in line):
                # Extract import name
                if "import " in line:
                    parts = line.split("import ", 1)
                    if len(parts) > 1:
                        import_name = parts[1].split()[0].split(".")[0]
                        new_imports.append(import_name)
        
        # Check if imports are standard library
        stdlib_modules = {
            "os", "sys", "json", "re", "datetime", "pathlib",
            "typing", "collections", "itertools", "functools",
            "contextlib", "dataclasses", "enum", "logging",
        }
        
        # If new imports are not stdlib, might be new dependency
        external_imports = [imp for imp in new_imports if imp not in stdlib_modules]
        
        # Allow some common patterns
        allowed_patterns = ["pytest", "unittest"]  # Testing frameworks
        
        for imp in external_imports:
            if not any(pattern in imp for pattern in allowed_patterns):
                logger.warning(f"Patch may add new dependency: {imp}")
                # Don't reject, but log warning
                # In production, would check against allowed dependencies list
        
        return False  # Don't auto-reject, but log
    
    def _weakens_security(self, patch: Patch) -> bool:
        """Check if patch weakens security"""
        diff = patch.diff.lower()
        
        # Security weakening patterns
        dangerous_patterns = [
            r"password\s*=",  # Hardcoded passwords
            r"secret\s*=",  # Hardcoded secrets
            r"disable.*auth",  # Disabling auth
            r"skip.*validation",  # Skipping validation
            r"bypass.*security",  # Bypassing security
            r"unsafe",  # Unsafe operations
            r"eval\(",  # Code injection risk
            r"exec\(",  # Code execution risk
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, diff, re.IGNORECASE):
                return True
        
        # Check for removal of security checks
        removed_security = [
            "authentication",
            "authorization",
            "permission",
            "access control",
            "validate",
            "sanitize",
        ]
        
        for sec_term in removed_security:
            # If removing lines with security terms
            pattern = rf"-\s*.*{re.escape(sec_term)}"
            if re.search(pattern, diff, re.IGNORECASE):
                return True
        
        return False
    
    def _changes_public_api(self, patch: Patch) -> bool:
        """Check if patch changes public API unexpectedly"""
        diff = patch.diff
        
        # Check for function signature changes
        # Look for def/class changes
        api_changes = []
        
        for line in diff.split("\n"):
            if line.startswith("-") and ("def " in line or "class " in line):
                # Removing a public function/class
                if not line.strip().startswith("def _") and not line.strip().startswith("class _"):
                    api_changes.append("removed")
            
            if line.startswith("+") and ("def " in line or "class " in line):
                # Adding/changing function signature
                if "(" in line and ")" in line:
                    # Check if parameters changed
                    api_changes.append("modified")
        
        # If significant API changes, reject
        if len(api_changes) > 2:
            return True
        
        return False
    
    def _exceeds_size_limits(self, patch: Patch) -> bool:
        """Check if patch exceeds size limits"""
        diff_lines = patch.diff.split("\n")
        changed_lines = [l for l in diff_lines if l.startswith("+") or l.startswith("-")]
        
        # Count actual code changes (not just context)
        code_changes = [l for l in changed_lines if not l.startswith("+++") and not l.startswith("---")]
        
        if len(code_changes) > self.policy.max_loc_change:
            return True
        
        return False
    
    def filter_patches(self, patches: List[Patch]) -> List[Patch]:
        """
        Filter patches through guardrails
        
        Args:
            patches: List of patches to filter
            
        Returns:
            List of valid patches
        """
        valid_patches = []
        
        for patch in patches:
            is_valid, reason = self.validate_patch(patch)
            if is_valid:
                valid_patches.append(patch)
            else:
                logger.warning(f"Patch {patch.id} rejected: {reason}")
        
        return valid_patches
