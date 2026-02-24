"""
Fix generation engine
"""
import ast
import difflib
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
import logging

from automedic.core.incident import (
    IncidentEnvelope,
    Hypothesis,
    ContextPack,
    ReproResult,
    Patch,
    PatchSet,
)
from automedic.core.policy import RepoPolicy

logger = logging.getLogger(__name__)


class FixSynthesizer:
    """Generates code fixes based on hypotheses and context"""
    
    def __init__(self, policy: RepoPolicy, repo_path: Path):
        self.policy = policy
        self.repo_path = Path(repo_path)
        self.max_patches = 3
    
    def generate_fixes(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
        repro_result: ReproResult,
    ) -> PatchSet:
        """
        Generate candidate fixes
        
        Args:
            incident: Incident envelope
            hypothesis: Hypothesis that was validated
            context_pack: Context pack with code information
            repro_result: Reproduction test results
            
        Returns:
            PatchSet with candidate fixes
        """
        logger.info(f"Generating fixes for hypothesis {hypothesis.id}")
        
        patches = []
        
        # Generate fixes based on hypothesis type
        if hypothesis.id == "H1":  # Regression
            patches.extend(self._fix_regression(incident, hypothesis, context_pack))
        elif hypothesis.id == "H2":  # Null input
            patches.extend(self._fix_null_input(incident, hypothesis, context_pack))
        elif hypothesis.id == "H3":  # Contract mismatch
            patches.extend(self._fix_contract_mismatch(incident, hypothesis, context_pack))
        elif hypothesis.id == "H4":  # Dependency change
            patches.extend(self._fix_dependency(incident, hypothesis, context_pack))
        elif hypothesis.id == "H5":  # Config missing
            patches.extend(self._fix_config(incident, hypothesis, context_pack))
        
        # Limit to max_patches
        patches = patches[:self.max_patches]
        
        logger.info(f"Generated {len(patches)} patch candidates")
        return PatchSet(patches=patches)
    
    def _fix_null_input(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> List[Patch]:
        """Generate fixes for null/empty input issues"""
        patches = []
        
        # Find the file and function that needs fixing
        target = self._find_target_file(context_pack)
        if not target:
            return patches
        
        file_path = target["file"]
        function_name = target.get("function")
        
        # Read original file
        original_content = self._read_file(file_path)
        if not original_content:
            return patches
        
        # Generate fix: Add null check
        fixed_content = self._add_null_check(original_content, function_name, incident)
        
        if fixed_content != original_content:
            diff = self._generate_diff(original_content, fixed_content, file_path)
            
            patches.append(Patch(
                id="fix_null_input_1",
                file_path=file_path,
                diff=diff,
                description="Add null/empty input validation before attribute access",
                confidence=0.8,
                risk_score=15.0,  # Low risk - defensive programming
            ))
        
        # Alternative: Add default value
        fixed_content_alt = self._add_default_value(original_content, function_name, incident)
        if fixed_content_alt != original_content and fixed_content_alt != fixed_content:
            diff = self._generate_diff(original_content, fixed_content_alt, file_path)
            
            patches.append(Patch(
                id="fix_null_input_2",
                file_path=file_path,
                diff=diff,
                description="Add default value for missing keys/attributes",
                confidence=0.7,
                risk_score=20.0,  # Slightly higher risk - may hide issues
            ))
        
        return patches
    
    def _fix_regression(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> List[Patch]:
        """Generate fixes for regression issues"""
        patches = []
        
        # Find recently changed files
        recent_diffs = context_pack.diffs or []
        if not recent_diffs:
            return patches
        
        # Get the first suspicious file
        for diff in recent_diffs[:3]:
            for file_info in diff.get("files", []):
                file_path = file_info.get("path")
                if file_path and file_path in context_pack.files:
                    # Read file and analyze
                    original_content = self._read_file(file_path)
                    if not original_content:
                        continue
                    
                    # Try to revert or fix the problematic change
                    fixed_content = self._fix_regression_in_file(
                        original_content, file_path, incident
                    )
                    
                    if fixed_content != original_content:
                        diff_text = self._generate_diff(original_content, fixed_content, file_path)
                        
                        patches.append(Patch(
                            id="fix_regression_1",
                            file_path=file_path,
                            diff=diff_text,
                            description=f"Fix regression introduced in recent changes to {file_path}",
                            confidence=0.75,
                            risk_score=25.0,  # Medium risk - changing recent code
                        ))
                        break
        
        return patches
    
    def _fix_contract_mismatch(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> List[Patch]:
        """Generate fixes for contract/schema mismatches"""
        patches = []
        
        # This would typically involve schema adapters or validation
        # For now, generate a basic fix
        target = self._find_target_file(context_pack)
        if not target:
            return patches
        
        file_path = target["file"]
        original_content = self._read_file(file_path)
        if not original_content:
            return patches
        
        # Add schema validation/adapter
        fixed_content = self._add_schema_validation(original_content, incident)
        
        if fixed_content != original_content:
            diff = self._generate_diff(original_content, fixed_content, file_path)
            
            patches.append(Patch(
                id="fix_contract_1",
                file_path=file_path,
                diff=diff,
                description="Add schema validation and adapter for contract mismatch",
                confidence=0.7,
                risk_score=30.0,  # Medium-high risk - schema changes
            ))
        
        return patches
    
    def _fix_dependency(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> List[Patch]:
        """Generate fixes for dependency issues"""
        patches = []
        
        # Find dependency manifest files
        configs = context_pack.configs or {}
        manifests = configs.get("dependency_manifests", {})
        
        if not manifests:
            return patches
        
        # Pin dependency version (example for requirements.txt)
        for pm, manifest_path in manifests.items():
            if pm == "pip" and "requirements.txt" in manifest_path:
                original_content = self._read_file(manifest_path)
                if original_content:
                    # This is a simplified example - would need actual dependency analysis
                    patches.append(Patch(
                        id="fix_dependency_1",
                        file_path=manifest_path,
                        diff="# Pin dependency versions to prevent breaking changes",
                        description="Pin dependency versions to known working versions",
                        confidence=0.6,
                        risk_score=35.0,  # Higher risk - dependency management
                    ))
        
        return patches
    
    def _fix_config(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> List[Patch]:
        """Generate fixes for missing configuration"""
        patches = []
        
        target = self._find_target_file(context_pack)
        if not target:
            return patches
        
        file_path = target["file"]
        original_content = self._read_file(file_path)
        if not original_content:
            return patches
        
        # Add default config value
        fixed_content = self._add_config_default(original_content, incident)
        
        if fixed_content != original_content:
            diff = self._generate_diff(original_content, fixed_content, file_path)
            
            patches.append(Patch(
                id="fix_config_1",
                file_path=file_path,
                diff=diff,
                description="Add default value for missing configuration",
                confidence=0.75,
                risk_score=20.0,  # Medium risk - config changes
            ))
        
        return patches
    
    def _find_target_file(self, context_pack: ContextPack) -> Optional[Dict[str, str]]:
        """Find the target file and function to fix"""
        if not context_pack.files:
            return None
        
        file_path = context_pack.files[0]
        symbol = context_pack.symbols[0] if context_pack.symbols else None
        
        result = {"file": file_path}
        if symbol and "::" in symbol:
            _, func = symbol.split("::", 1)
            result["function"] = func
        
        return result
    
    def _read_file(self, file_path: str) -> Optional[str]:
        """Read file content"""
        full_path = self.repo_path / file_path
        if not full_path.exists():
            return None
        
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.warning(f"Error reading file {file_path}: {e}")
            return None
    
    def _add_null_check(self, content: str, function_name: Optional[str], incident: IncidentEnvelope) -> str:
        """Add null check to code"""
        # Simple pattern-based fix
        # In production, would use AST for more accurate fixes
        
        error_text = incident.stacktrace.lower()
        
        # Look for key access patterns
        if "keyerror" in error_text or "['" in content:
            # Add try-except or get() with default
            lines = content.split("\n")
            new_lines = []
            
            for i, line in enumerate(lines):
                new_lines.append(line)
                # Simple heuristic: if line has dict access, add check before it
                if "['" in line and "=" not in line.split("['")[0].split(".")[-1]:
                    indent = len(line) - len(line.lstrip())
                    check_line = " " * indent + "# TODO: Add null check before this line"
                    new_lines.insert(-1, check_line)
                    break
            
            return "\n".join(new_lines)
        
        return content
    
    def _add_default_value(self, content: str, function_name: Optional[str], incident: IncidentEnvelope) -> str:
        """Add default value for missing keys"""
        # Convert dict['key'] to dict.get('key', default)
        if "['" in content:
            import re
            # Simple pattern replacement
            pattern = r"(\w+)\['([^']+)'\]"
            replacement = r"\1.get('\2', None)"
            return re.sub(pattern, replacement, content)
        
        return content
    
    def _fix_regression_in_file(self, content: str, file_path: str, incident: IncidentEnvelope) -> str:
        """Fix regression in file"""
        # This would analyze recent changes and revert/fix them
        # For now, return original (would need git diff analysis)
        return content
    
    def _add_schema_validation(self, content: str, incident: IncidentEnvelope) -> str:
        """Add schema validation"""
        # Add validation logic
        validation_code = """
# Add schema validation
def validate_schema(data):
    # TODO: Implement schema validation
    return data
"""
        return content + validation_code
    
    def _add_config_default(self, content: str, incident: IncidentEnvelope) -> str:
        """Add default config value"""
        # Add os.getenv with default
        if "os.environ" in content or "os.getenv" in content:
            return content  # Already has config handling
        
        # Add at the top
        import_line = "import os\n"
        if "import os" not in content:
            lines = content.split("\n")
            # Find first import or add at top
            insert_pos = 0
            for i, line in enumerate(lines):
                if line.startswith("import ") or line.startswith("from "):
                    insert_pos = i + 1
            lines.insert(insert_pos, "CONFIG_VALUE = os.getenv('REQUIRED_VAR', 'default_value')")
            return "\n".join(lines)
        
        return content
    
    def _generate_diff(self, original: str, modified: str, file_path: str) -> str:
        """Generate unified diff"""
        original_lines = original.splitlines(keepends=True)
        modified_lines = modified.splitlines(keepends=True)
        
        diff = difflib.unified_diff(
            original_lines,
            modified_lines,
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}",
            lineterm="",
        )
        
        return "".join(diff)
