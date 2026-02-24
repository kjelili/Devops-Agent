"""
Incident classification logic
"""
import re
from typing import List, Tuple
from automedic.core.incident import IncidentEnvelope, IncidentCategory, Severity


class IncidentClassifier:
    """Classifies incidents by type and patterns"""
    
    # Pattern definitions for common issues
    PATTERNS = {
        IncidentCategory.REGRESSION: [
            r"AttributeError",
            r"TypeError",
            r"KeyError",
            r"IndexError",
        ],
        IncidentCategory.CONFIG: [
            r"environment variable.*not found",
            r"config.*missing",
            r"configuration.*error",
            r"env.*undefined",
        ],
        IncidentCategory.DEPENDENCY: [
            r"ModuleNotFoundError",
            r"ImportError",
            r"dependency.*not found",
            r"version.*mismatch",
        ],
        IncidentCategory.DATA_CONTRACT: [
            r"schema.*mismatch",
            r"validation.*error",
            r"type.*mismatch",
            r"contract.*violation",
        ],
        IncidentCategory.INFRA: [
            r"connection.*refused",
            r"timeout",
            r"network.*error",
            r"service.*unavailable",
        ],
    }
    
    def classify(self, incident: IncidentEnvelope) -> Tuple[IncidentCategory, float]:
        """
        Classify an incident and return category with confidence
        
        Returns:
            Tuple of (category, confidence_score)
        """
        text = f"{incident.stacktrace} {incident.logs or ''}".lower()
        
        scores = {}
        for category, patterns in self.PATTERNS.items():
            score = 0.0
            matches = 0
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    matches += 1
                    score += 1.0 / len(patterns)
            scores[category] = score
        
        # Find best match
        if scores:
            best_category = max(scores.items(), key=lambda x: x[1])
            if best_category[1] > 0.1:  # Minimum confidence threshold
                return best_category[0], best_category[1]
        
        return IncidentCategory.UNKNOWN, 0.5
    
    def detect_common_patterns(self, incident: IncidentEnvelope) -> List[str]:
        """Detect common failure patterns"""
        text = f"{incident.stacktrace} {incident.logs or ''}"
        patterns = []
        
        if re.search(r"null|None.*dereference|NullPointerException", text, re.IGNORECASE):
            patterns.append("null_dereference")
        
        if re.search(r"KeyError|key.*not found", text, re.IGNORECASE):
            patterns.append("missing_key")
        
        if re.search(r"4\d{2}|5\d{2}", text):
            patterns.append("http_error")
        
        if re.search(r"migration|schema.*mismatch", text, re.IGNORECASE):
            patterns.append("db_migration")
        
        if re.search(r"env.*var|environment.*variable", text, re.IGNORECASE):
            patterns.append("missing_env_var")
        
        if re.search(r"timeout|race.*condition|deadlock", text, re.IGNORECASE):
            patterns.append("timing_issue")
        
        return patterns
