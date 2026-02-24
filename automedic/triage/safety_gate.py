"""
Safety gate rules and validation
"""
from typing import List
from automedic.core.incident import IncidentEnvelope, TriageReport, IncidentCategory, Severity
from automedic.core.policy import RepoPolicy
from automedic.triage.classifier import IncidentClassifier


class SafetyGate:
    """Safety gate for determining if auto-fix is allowed"""
    
    def __init__(self, policy: RepoPolicy):
        self.policy = policy
        self.classifier = IncidentClassifier()
    
    def evaluate(self, incident: IncidentEnvelope) -> TriageReport:
        """
        Evaluate if an incident can be auto-fixed
        
        Returns:
            TriageReport with allowed_mode and reasoning
        """
        # Classify the incident
        category, confidence = self.classifier.classify(incident)
        patterns = self.classifier.detect_common_patterns(incident)
        
        # Check severity threshold
        severity_allowed = self._check_severity(incident.severity)
        
        # Check if it's a safe category
        category_allowed = category in [
            IncidentCategory.REGRESSION,
            IncidentCategory.CONFIG,
            IncidentCategory.DEPENDENCY,
            IncidentCategory.DATA_CONTRACT,
        ]
        
        # Check for risky patterns
        risky_patterns = ["timing_issue", "race_condition"]
        has_risky_pattern = any(p in risky_patterns for p in patterns)
        
        # Calculate risk score
        risk_score = self._calculate_risk_score(incident, category, patterns)
        
        # Determine allowed mode
        if not severity_allowed or not category_allowed or has_risky_pattern:
            allowed_mode = "escalate"
        elif risk_score > self.policy.risk_threshold_pr:
            allowed_mode = "suggest"  # Create draft PR only
        elif risk_score > self.policy.risk_threshold_auto_merge:
            allowed_mode = "pr_review"  # Create PR for review
        else:
            allowed_mode = "auto_merge"  # Low risk, can auto-merge
        
        reasoning = self._generate_reasoning(
            severity_allowed, category_allowed, has_risky_pattern, risk_score, patterns
        )
        
        return TriageReport(
            category=category,
            confidence=confidence,
            allowed_mode=allowed_mode,
            risk_score=risk_score,
            reasoning=reasoning,
        )
    
    def _check_severity(self, severity: Severity) -> bool:
        """Check if severity is within allowed threshold"""
        severity_order = {
            Severity.LOW: 1,
            Severity.MEDIUM: 2,
            Severity.HIGH: 3,
            Severity.CRITICAL: 4,
        }
        
        max_severity_order = severity_order.get(
            Severity(self.policy.max_severity_auto_fix), 2
        )
        return severity_order[severity] <= max_severity_order
    
    def _calculate_risk_score(
        self, incident: IncidentEnvelope, category: IncidentCategory, patterns: List[str]
    ) -> float:
        """Calculate risk score (0-100)"""
        score = 0.0
        
        # Base score from severity
        severity_scores = {
            Severity.LOW: 10,
            Severity.MEDIUM: 30,
            Severity.HIGH: 60,
            Severity.CRITICAL: 90,
        }
        score += severity_scores.get(incident.severity, 50)
        
        # Adjust for category
        category_risk = {
            IncidentCategory.REGRESSION: 0,
            IncidentCategory.CONFIG: -10,
            IncidentCategory.DEPENDENCY: 10,
            IncidentCategory.DATA_CONTRACT: 20,
            IncidentCategory.INFRA: 30,
            IncidentCategory.UNKNOWN: 40,
        }
        score += category_risk.get(category, 0)
        
        # Adjust for patterns
        if "timing_issue" in patterns:
            score += 30
        if "http_error" in patterns:
            score += 10
        
        return min(100.0, max(0.0, score))
    
    def _generate_reasoning(
        self,
        severity_allowed: bool,
        category_allowed: bool,
        has_risky_pattern: bool,
        risk_score: float,
        patterns: List[str],
    ) -> str:
        """Generate human-readable reasoning"""
        reasons = []
        
        if not severity_allowed:
            reasons.append("Severity exceeds auto-fix threshold")
        if not category_allowed:
            reasons.append("Category not suitable for auto-fix")
        if has_risky_pattern:
            reasons.append("Contains risky patterns (timing/race conditions)")
        if risk_score > 50:
            reasons.append(f"High risk score: {risk_score:.1f}")
        
        if not reasons:
            reasons.append("All safety checks passed")
        
        if patterns:
            reasons.append(f"Detected patterns: {', '.join(patterns)}")
        
        return "; ".join(reasons)
