"""
Hypothesis generation - Multi-hypothesis root cause analysis
"""
import re
from typing import List, Optional, Dict, Any
import logging

from automedic.core.incident import (
    IncidentEnvelope,
    ContextPack,
    Hypothesis,
    HypothesisSet,
    IncidentCategory,
)
from automedic.context.stacktrace import StackFrame

logger = logging.getLogger(__name__)


class HypothesisGenerator:
    """Generates multiple hypotheses about root causes"""
    
    def __init__(self, max_hypotheses: int = 5):
        self.max_hypotheses = max_hypotheses
    
    def generate(
        self,
        incident: IncidentEnvelope,
        context_pack: ContextPack,
        triage_category: Optional[IncidentCategory] = None,
    ) -> HypothesisSet:
        """
        Generate hypotheses about the root cause
        
        Args:
            incident: Incident envelope
            context_pack: Context pack with code and diffs
            triage_category: Category from triage (if available)
            
        Returns:
            HypothesisSet with ranked hypotheses
        """
        logger.info("Generating hypotheses...")
        
        hypotheses = []
        
        # H1: Regression introduced by recent diff
        h1 = self._hypothesis_regression(incident, context_pack)
        if h1:
            hypotheses.append(h1)
        
        # H2: Null/empty input not handled
        h2 = self._hypothesis_null_input(incident, context_pack)
        if h2:
            hypotheses.append(h2)
        
        # H3: Contract mismatch (API/DB)
        h3 = self._hypothesis_contract_mismatch(incident, context_pack)
        if h3:
            hypotheses.append(h3)
        
        # H4: Dependency behavior change
        h4 = self._hypothesis_dependency_change(incident, context_pack)
        if h4:
            hypotheses.append(h4)
        
        # H5: Config missing/mis-scoped
        h5 = self._hypothesis_config_missing(incident, context_pack)
        if h5:
            hypotheses.append(h5)
        
        # Rank hypotheses by confidence and cost
        hypotheses.sort(key=lambda h: h.confidence / (h.cost + 1), reverse=True)
        
        # Limit to max_hypotheses
        hypotheses = hypotheses[:self.max_hypotheses]
        
        logger.info(f"Generated {len(hypotheses)} hypotheses")
        return HypothesisSet(hypotheses=hypotheses)
    
    def _hypothesis_regression(
        self, incident: IncidentEnvelope, context_pack: ContextPack
    ) -> Optional[Hypothesis]:
        """H1: Regression introduced by recent diff"""
        # Check if any files in stack trace were recently changed
        stacktrace_lower = incident.stacktrace.lower()
        recent_diffs = context_pack.diffs or []
        
        suspicious_files = []
        for diff in recent_diffs[:5]:  # Check last 5 commits
            for file_info in diff.get("files", []):
                file_path = file_info.get("path", "")
                # Check if this file appears in stack trace or symbols
                if any(file_path in f for f in context_pack.files):
                    suspicious_files.append({
                        "file": file_path,
                        "commit": diff.get("sha", ""),
                        "message": diff.get("message", ""),
                    })
        
        if not suspicious_files:
            return None
        
        # Calculate confidence based on how recent and relevant
        confidence = min(0.9, 0.5 + (len(suspicious_files) * 0.1))
        
        # Build description
        file_list = ", ".join([f["file"] for f in suspicious_files[:3]])
        description = f"Regression likely introduced by recent changes in: {file_list}"
        
        # Expected reproduction
        expected_reproduction = (
            f"Error occurs when executing code path that was modified in recent commits. "
            f"Check commits: {', '.join([f['commit'][:8] for f in suspicious_files[:3]])}"
        )
        
        # Minimal test
        test_file = suspicious_files[0]["file"]
        minimal_test = (
            f"# Test regression in {test_file}\n"
            f"# Checkout commit before recent changes\n"
            f"# Verify error doesn't occur\n"
            f"# Checkout commit with changes\n"
            f"# Verify error reproduces"
        )
        
        # Fix pattern
        candidate_fix = (
            f"Review recent changes in {file_list}. "
            f"Revert or fix the changes that introduced the regression."
        )
        
        return Hypothesis(
            id="H1",
            description=description,
            confidence=confidence,
            expected_reproduction=expected_reproduction,
            minimal_test=minimal_test,
            candidate_fix_pattern=candidate_fix,
            cost=20,  # Medium cost - need to checkout different commits
        )
    
    def _hypothesis_null_input(
        self, incident: IncidentEnvelope, context_pack: ContextPack
    ) -> Optional[Hypothesis]:
        """H2: Null/empty input not handled"""
        # Check stack trace for null/None/empty patterns
        stacktrace_lower = incident.stacktrace.lower()
        error_text = f"{incident.stacktrace} {incident.logs or ''}".lower()
        
        null_patterns = [
            "none", "null", "undefined", "nil",
            "keyerror", "attributeerror", "typeerror",
            "cannot read property", "is not defined",
        ]
        
        has_null_pattern = any(pattern in error_text for pattern in null_patterns)
        
        if not has_null_pattern:
            return None
        
        # Check if code has null checks
        confidence = 0.7
        for file_path in context_pack.files[:3]:  # Check first few files
            # This would require reading file content - simplified for now
            pass
        
        description = "Null or empty input not properly handled, causing attribute/key access errors"
        
        expected_reproduction = (
            "Error occurs when input data is None, null, undefined, or missing expected keys. "
            "Reproduce by calling the function with None/null/empty values."
        )
        
        minimal_test = (
            "# Test null input handling\n"
            "def test_null_input():\n"
            "    result = function_under_test(None)\n"
            "    # Should handle None gracefully\n"
        )
        
        candidate_fix = (
            "Add null/empty checks before accessing attributes or keys. "
            "Use optional chaining or provide default values."
        )
        
        return Hypothesis(
            id="H2",
            description=description,
            confidence=confidence,
            expected_reproduction=expected_reproduction,
            minimal_test=minimal_test,
            candidate_fix_pattern=candidate_fix,
            cost=10,  # Low cost - simple test
        )
    
    def _hypothesis_contract_mismatch(
        self, incident: IncidentEnvelope, context_pack: ContextPack
    ) -> Optional[Hypothesis]:
        """H3: Contract mismatch (API/DB)"""
        error_text = f"{incident.stacktrace} {incident.logs or ''}".lower()
        
        contract_patterns = [
            "schema", "validation", "type mismatch", "contract",
            "expected", "got", "mismatch", "invalid",
            "sql", "database", "migration",
        ]
        
        has_contract_pattern = any(pattern in error_text for pattern in contract_patterns)
        
        if not has_contract_pattern:
            return None
        
        confidence = 0.65
        
        description = "Contract mismatch between API/DB schema and actual data structure"
        
        expected_reproduction = (
            "Error occurs when data structure doesn't match expected schema. "
            "Check API contracts, database schemas, or data transformation layers."
        )
        
        minimal_test = (
            "# Test contract validation\n"
            "def test_schema_mismatch():\n"
            "    invalid_data = {...}  # Data that doesn't match schema\n"
            "    result = validate_or_process(invalid_data)\n"
            "    # Should handle schema mismatch"
        )
        
        candidate_fix = (
            "Update schema definitions or add adapters to handle data transformation. "
            "Ensure API contracts match actual data structures."
        )
        
        return Hypothesis(
            id="H3",
            description=description,
            confidence=confidence,
            expected_reproduction=expected_reproduction,
            minimal_test=minimal_test,
            candidate_fix_pattern=candidate_fix,
            cost=25,  # Medium-high cost - may need DB/API setup
        )
    
    def _hypothesis_dependency_change(
        self, incident: IncidentEnvelope, context_pack: ContextPack
    ) -> Optional[Hypothesis]:
        """H4: Dependency behavior change"""
        # Check if dependency manifests were recently changed
        configs = context_pack.configs or {}
        dependency_manifests = configs.get("dependency_manifests", {})
        
        # Check recent diffs for dependency changes
        recent_diffs = context_pack.diffs or []
        dependency_changed = False
        
        manifest_files = ["package.json", "requirements.txt", "go.mod", "pom.xml", "Cargo.toml"]
        for diff in recent_diffs[:3]:
            for file_info in diff.get("files", []):
                if any(manifest in file_info.get("path", "") for manifest in manifest_files):
                    dependency_changed = True
                    break
        
        if not dependency_changed and not dependency_manifests:
            return None
        
        confidence = 0.6
        
        description = "Dependency version change may have introduced breaking behavior"
        
        expected_reproduction = (
            "Error occurs after dependency update. "
            "Check dependency versions and changelogs for breaking changes."
        )
        
        minimal_test = (
            "# Test with old dependency version\n"
            "# Install previous version of dependency\n"
            "# Verify error doesn't occur\n"
            "# Install new version\n"
            "# Verify error reproduces"
        )
        
        candidate_fix = (
            "Pin dependency to previous working version or update code to match "
            "new dependency API/behavior. Check dependency changelog for breaking changes."
        )
        
        return Hypothesis(
            id="H4",
            description=description,
            confidence=confidence,
            expected_reproduction=expected_reproduction,
            minimal_test=minimal_test,
            candidate_fix_pattern=candidate_fix,
            cost=30,  # Higher cost - need to manage dependency versions
        )
    
    def _hypothesis_config_missing(
        self, incident: IncidentEnvelope, context_pack: ContextPack
    ) -> Optional[Hypothesis]:
        """H5: Config missing/mis-scoped"""
        error_text = f"{incident.stacktrace} {incident.logs or ''}".lower()
        
        config_patterns = [
            "environment variable", "env var", "config", "configuration",
            "not found", "missing", "undefined", "not set",
        ]
        
        has_config_pattern = any(pattern in error_text for pattern in config_patterns)
        
        # Check runtime snapshot for env vars
        runtime_snapshot = context_pack.runtime_snapshot or {}
        has_env_info = "env" in str(runtime_snapshot).lower()
        
        if not has_config_pattern and not has_env_info:
            return None
        
        confidence = 0.75 if has_config_pattern else 0.5
        
        description = "Missing or mis-scoped configuration (environment variable, config file, etc.)"
        
        expected_reproduction = (
            "Error occurs when required configuration is missing or has wrong value. "
            "Check environment variables, config files, or feature flags."
        )
        
        minimal_test = (
            "# Test missing config\n"
            "def test_missing_config():\n"
            "    # Unset required environment variable\n"
            "    os.environ.pop('REQUIRED_VAR', None)\n"
            "    result = function_under_test()\n"
            "    # Should handle missing config gracefully"
        )
        
        candidate_fix = (
            "Add default values for configuration or add validation to fail fast with "
            "clear error messages. Ensure config is properly scoped to environment."
        )
        
        return Hypothesis(
            id="H5",
            description=description,
            confidence=confidence,
            expected_reproduction=expected_reproduction,
            minimal_test=minimal_test,
            candidate_fix_pattern=candidate_fix,
            cost=5,  # Very low cost - just check config
        )
