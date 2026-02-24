"""
Risk scoring and release strategy determination
"""
from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel

from automedic.core.incident import (
    Patch,
    VerificationReport,
    TriageReport,
    Hypothesis,
    ReproResult,
)
from automedic.core.policy import RepoPolicy


class RecommendedAction(str, Enum):
    """Recommended action based on risk assessment"""
    DRAFT_PR = "draft_pr"  # Create draft PR only
    PR_REVIEW = "pr_review"  # Create PR for review
    AUTO_MERGE_LOW_RISK = "auto_merge_low_risk"  # Can auto-merge


class RiskAssessment(BaseModel):
    """Risk assessment results"""
    risk_score: float  # 0-100
    recommended_action: RecommendedAction
    factors: Dict[str, float] = {}  # Individual factor scores
    reasoning: str = ""


class RiskScorer:
    """Calculates risk scores and determines release strategy"""
    
    def __init__(self, policy: RepoPolicy):
        self.policy = policy
    
    def assess_risk(
        self,
        patch: Patch,
        verification_report: VerificationReport,
        triage_report: Optional[TriageReport] = None,
        hypothesis: Optional[Hypothesis] = None,
        repro_result: Optional[ReproResult] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> RiskAssessment:
        """
        Assess risk and determine recommended action
        
        Args:
            patch: Patch to assess
            verification_report: Verification results
            triage_report: Triage report (if available)
            hypothesis: Hypothesis used (if available)
            repro_result: Reproduction result (if available)
            context: Additional context (files changed, history, etc.)
            
        Returns:
            RiskAssessment with score and recommended action
        """
        factors = {}
        total_score = 0.0
        
        # Factor 1: Patch risk score (from fix synthesis)
        patch_risk = patch.risk_score
        factors["patch_risk"] = patch_risk
        total_score += patch_risk * 0.3  # 30% weight
        
        # Factor 2: Change size (LOC and files)
        change_size_score = self._calculate_change_size_score(patch)
        factors["change_size"] = change_size_score
        total_score += change_size_score * 0.15  # 15% weight
        
        # Factor 3: Proximity to sensitive modules
        proximity_score = self._calculate_proximity_score(patch)
        factors["proximity_to_sensitive"] = proximity_score
        total_score += proximity_score * 0.2  # 20% weight
        
        # Factor 4: Reproducer strength
        reproducer_score = self._calculate_reproducer_score(repro_result)
        factors["reproducer_strength"] = reproducer_score
        total_score += reproducer_score * 0.1  # 10% weight (inverse - stronger = lower risk)
        
        # Factor 5: Test coverage signal
        coverage_score = self._calculate_coverage_score(verification_report)
        factors["test_coverage"] = coverage_score
        total_score += coverage_score * 0.1  # 10% weight (inverse - better coverage = lower risk)
        
        # Factor 6: Verification results
        verification_score = self._calculate_verification_score(verification_report)
        factors["verification_quality"] = verification_score
        total_score += verification_score * 0.15  # 15% weight (inverse - better verification = lower risk)
        
        # Factor 7: Confidence scores
        confidence_score = self._calculate_confidence_score(triage_report, hypothesis)
        factors["confidence"] = confidence_score
        total_score += confidence_score * 0.1  # 10% weight (inverse - higher confidence = lower risk)
        
        # Factor 8: Blast radius (if context provided)
        if context:
            blast_radius_score = self._calculate_blast_radius_score(patch, context)
            factors["blast_radius"] = blast_radius_score
            total_score += blast_radius_score * 0.1  # 10% weight
        
        # Normalize to 0-100
        risk_score = min(100.0, max(0.0, total_score))
        
        # Determine recommended action
        recommended_action = self._determine_action(risk_score, verification_report)
        
        # Generate reasoning
        reasoning = self._generate_reasoning(risk_score, factors, recommended_action)
        
        return RiskAssessment(
            risk_score=risk_score,
            recommended_action=recommended_action,
            factors=factors,
            reasoning=reasoning,
        )
    
    def _calculate_change_size_score(self, patch: Patch) -> float:
        """Calculate risk score based on change size"""
        # Count lines in diff
        diff_lines = patch.diff.split("\n")
        changed_lines = [l for l in diff_lines if l.startswith("+") or l.startswith("-")]
        loc_change = len([l for l in changed_lines if not l.startswith("+++") and not l.startswith("---")])
        
        # Score based on LOC change
        if loc_change <= 10:
            return 5.0  # Very small change
        elif loc_change <= 50:
            return 15.0  # Small change
        elif loc_change <= self.policy.max_loc_change:
            return 30.0  # Medium change
        else:
            return 50.0  # Large change (exceeds policy)
    
    def _calculate_proximity_score(self, patch: Patch) -> float:
        """Calculate risk score based on proximity to sensitive modules"""
        file_path = patch.file_path.lower()
        
        # Check distance to sensitive paths
        sensitive_paths = self.policy.denylist_paths
        
        min_distance = float('inf')
        for sensitive in sensitive_paths:
            if sensitive.lower() in file_path:
                # Direct match - high risk
                return 50.0
            # Calculate path distance (simplified)
            path_parts = file_path.split("/")
            sensitive_parts = sensitive.lower().split("/")
            
            # Check if in same directory tree
            if any(part in path_parts for part in sensitive_parts):
                distance = len(path_parts) - len(sensitive_parts)
                min_distance = min(min_distance, distance)
        
        # Score based on distance
        if min_distance == 0:
            return 50.0
        elif min_distance == 1:
            return 30.0
        elif min_distance == 2:
            return 15.0
        else:
            return 5.0
    
    def _calculate_reproducer_score(self, repro_result: Optional[ReproResult]) -> float:
        """Calculate risk score based on reproducer strength (inverse)"""
        if not repro_result or not repro_result.reproduced:
            return 40.0  # High risk - couldn't reproduce
        
        # Check test type (unit = stronger, integration = weaker)
        test_path = repro_result.failing_test or ""
        
        if "test_" in test_path and "integration" not in test_path.lower():
            return 5.0  # Unit test - strong reproducer
        elif "integration" in test_path.lower():
            return 15.0  # Integration test - medium strength
        else:
            return 25.0  # Unknown test type
    
    def _calculate_coverage_score(self, verification_report: VerificationReport) -> float:
        """Calculate risk score based on test coverage (inverse)"""
        if verification_report.coverage_delta is None:
            return 20.0  # Unknown coverage
        
        # Positive coverage delta = lower risk
        if verification_report.coverage_delta > 0:
            return 5.0  # Coverage increased
        elif verification_report.coverage_delta == 0:
            return 15.0  # Coverage maintained
        else:
            return 30.0  # Coverage decreased
    
    def _calculate_verification_score(self, verification_report: VerificationReport) -> float:
        """Calculate risk score based on verification quality (inverse)"""
        if not verification_report.passed:
            return 50.0  # High risk - verification failed
        
        test_matrix = verification_report.test_matrix
        
        # Count passed tests
        passed_tests = sum(1 for v in test_matrix.values() if v)
        total_tests = len(test_matrix)
        
        if total_tests == 0:
            return 30.0  # No tests run
        
        pass_rate = passed_tests / total_tests
        
        # Score inversely - higher pass rate = lower risk
        return (1.0 - pass_rate) * 50.0
    
    def _calculate_confidence_score(
        self,
        triage_report: Optional[TriageReport],
        hypothesis: Optional[Hypothesis],
    ) -> float:
        """Calculate risk score based on confidence (inverse)"""
        confidence_scores = []
        
        if triage_report:
            confidence_scores.append(triage_report.confidence)
        
        if hypothesis:
            confidence_scores.append(hypothesis.confidence)
        
        if not confidence_scores:
            return 30.0  # Unknown confidence
        
        avg_confidence = sum(confidence_scores) / len(confidence_scores)
        
        # Score inversely - higher confidence = lower risk
        return (1.0 - avg_confidence) * 50.0
    
    def _calculate_blast_radius_score(
        self, patch: Patch, context: Dict[str, Any]
    ) -> float:
        """Calculate risk score based on blast radius"""
        file_path = patch.file_path
        
        # Check if it's a shared library vs leaf module
        if "lib" in file_path.lower() or "common" in file_path.lower() or "shared" in file_path.lower():
            return 40.0  # High risk - shared code
        elif "util" in file_path.lower() or "helper" in file_path.lower():
            return 25.0  # Medium risk - utility code
        else:
            return 10.0  # Low risk - leaf module
    
    def _determine_action(
        self, risk_score: float, verification_report: VerificationReport
    ) -> RecommendedAction:
        """Determine recommended action based on risk score"""
        # Must pass verification
        if not verification_report.passed:
            return RecommendedAction.DRAFT_PR
        
        # Check against policy thresholds
        if risk_score <= self.policy.risk_threshold_auto_merge:
            return RecommendedAction.AUTO_MERGE_LOW_RISK
        elif risk_score <= self.policy.risk_threshold_pr:
            return RecommendedAction.PR_REVIEW
        else:
            return RecommendedAction.DRAFT_PR
    
    def _generate_reasoning(
        self,
        risk_score: float,
        factors: Dict[str, float],
        action: RecommendedAction,
    ) -> str:
        """Generate human-readable reasoning"""
        reasons = []
        
        # Top contributing factors
        sorted_factors = sorted(factors.items(), key=lambda x: x[1], reverse=True)
        top_factors = sorted_factors[:3]
        
        reasons.append(f"Risk score: {risk_score:.1f}/100")
        reasons.append(f"Top factors: {', '.join([f'{k}({v:.1f})' for k, v in top_factors])}")
        
        if action == RecommendedAction.AUTO_MERGE_LOW_RISK:
            reasons.append("Low risk - safe for auto-merge")
        elif action == RecommendedAction.PR_REVIEW:
            reasons.append("Medium risk - requires review")
        else:
            reasons.append("High risk - draft PR only")
        
        return "; ".join(reasons)
