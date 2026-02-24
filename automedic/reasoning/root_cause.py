"""
Root cause analysis helpers
"""
from typing import List, Dict, Any, Optional
import logging

from automedic.core.incident import IncidentEnvelope, ContextPack

logger = logging.getLogger(__name__)


class RootCauseAnalyzer:
    """Helper methods for root cause analysis"""
    
    @staticmethod
    def analyze_error_pattern(incident: IncidentEnvelope) -> Dict[str, Any]:
        """
        Analyze error patterns from incident
        
        Returns:
            Dictionary with error pattern analysis
        """
        stacktrace = incident.stacktrace.lower()
        logs = (incident.logs or "").lower()
        combined = f"{stacktrace} {logs}"
        
        patterns = {
            "has_null_reference": any(p in combined for p in ["none", "null", "undefined", "nil"]),
            "has_key_error": "keyerror" in combined or "key" in combined and "not found" in combined,
            "has_type_error": "typeerror" in combined or "type mismatch" in combined,
            "has_attribute_error": "attributeerror" in combined or "cannot read property" in combined,
            "has_import_error": "importerror" in combined or "modulenotfound" in combined,
            "has_config_error": any(p in combined for p in ["env", "config", "environment variable"]),
            "has_network_error": any(p in combined for p in ["connection", "timeout", "network"]),
            "has_permission_error": "permission" in combined or "access denied" in combined,
        }
        
        return patterns
    
    @staticmethod
    def find_recent_changes_in_files(
        context_pack: ContextPack, file_paths: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Find recent changes that affect specific files
        
        Args:
            context_pack: Context pack with diffs
            file_paths: List of file paths to check
            
        Returns:
            List of relevant diffs
        """
        relevant_diffs = []
        recent_diffs = context_pack.diffs or []
        
        for diff in recent_diffs:
            for file_info in diff.get("files", []):
                changed_file = file_info.get("path", "")
                if any(changed_file.endswith(fp) or fp in changed_file for fp in file_paths):
                    relevant_diffs.append({
                        "diff": diff,
                        "file": changed_file,
                        "change_type": file_info.get("change_type", "unknown"),
                    })
                    break
        
        return relevant_diffs
    
    @staticmethod
    def estimate_complexity(context_pack: ContextPack) -> Dict[str, Any]:
        """
        Estimate complexity of the issue
        
        Returns:
            Dictionary with complexity metrics
        """
        return {
            "num_files_involved": len(context_pack.files),
            "num_symbols_involved": len(context_pack.symbols),
            "num_recent_diffs": len(context_pack.diffs or []),
            "has_runtime_context": context_pack.runtime_snapshot is not None,
            "complexity_score": (
                len(context_pack.files) * 2 +
                len(context_pack.symbols) * 1 +
                len(context_pack.diffs or []) * 0.5
            ),
        }
