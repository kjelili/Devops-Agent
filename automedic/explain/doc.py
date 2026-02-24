"""
Documentation generation for explainability
"""
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

from automedic.core.incident import (
    IncidentEnvelope,
    TriageReport,
    ContextPack,
    Hypothesis,
    Patch,
    VerificationReport,
    ReproResult,
)
from automedic.core.risk import RiskAssessment

logger = logging.getLogger(__name__)


class DocumentationGenerator:
    """
    Generates 1-page incident brief with diff highlights and causal chain
    """
    
    def generate_incident_brief(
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
        Generate a 1-page incident brief markdown document
        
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
            Markdown document as string
        """
        sections = []
        
        # Header
        sections.append(f"# Incident Brief: {incident.incident_id}")
        sections.append("")
        sections.append(f"**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
        sections.append("")
        sections.append("---")
        sections.append("")
        
        # Executive Summary
        sections.append("## Executive Summary")
        sections.append("")
        sections.append(f"**Service:** {incident.service} | **Environment:** {incident.environment} | **Severity:** {incident.severity.value}")
        sections.append("")
        sections.append(f"**Category:** {triage_report.category.value} | **Confidence:** {triage_report.confidence:.1%}")
        sections.append("")
        sections.append(f"**Root Cause:** {hypothesis.description}")
        sections.append("")
        sections.append(f"**Fix Applied:** {patch.description}")
        sections.append("")
        sections.append("---")
        sections.append("")
        
        # Causal Chain
        sections.append("## Causal Chain")
        sections.append("")
        sections.append("```")
        sections.append("1. Initial Trigger")
        if incident.release_version:
            sections.append(f"   └─ Release: {incident.release_version}")
        if incident.commit_sha:
            sections.append(f"   └─ Commit: {incident.commit_sha[:8]}")
        sections.append("")
        sections.append("2. Error Manifestation")
        sections.append(f"   └─ {self._extract_error_type(incident.stacktrace)}")
        sections.append(f"   └─ Location: {self._extract_error_location(incident.stacktrace)}")
        sections.append("")
        sections.append("3. Root Cause")
        sections.append(f"   └─ {hypothesis.description}")
        sections.append(f"   └─ Confidence: {hypothesis.confidence:.1%}")
        sections.append("")
        sections.append("4. Fix Applied")
        sections.append(f"   └─ File: {patch.file_path}")
        sections.append(f"   └─ {patch.description}")
        sections.append(f"   └─ Risk Score: {risk_assessment.risk_score:.1f}/100")
        sections.append("")
        sections.append("5. Verification")
        sections.append(f"   └─ Tests: {'✅ PASSED' if verification_report.passed else '❌ FAILED'}")
        if verification_report.coverage_delta is not None:
            delta_sign = "+" if verification_report.coverage_delta >= 0 else ""
            sections.append(f"   └─ Coverage: {delta_sign}{verification_report.coverage_delta:.2%}")
        sections.append("```")
        sections.append("")
        sections.append("---")
        sections.append("")
        
        # Diff Highlights
        sections.append("## Diff Highlights")
        sections.append("")
        sections.append(f"**File:** `{patch.file_path}`")
        sections.append("")
        sections.append("```diff")
        # Show key parts of the diff (first 30 lines)
        diff_lines = patch.diff.split("\n")[:30]
        sections.append("\n".join(diff_lines))
        if len(patch.diff.split("\n")) > 30:
            sections.append("... (truncated)")
        sections.append("```")
        sections.append("")
        
        # Key Changes Summary
        sections.append("### Key Changes")
        sections.append("")
        changes = self._extract_key_changes(patch.diff)
        for i, change in enumerate(changes, 1):
            sections.append(f"{i}. {change}")
        sections.append("")
        sections.append("---")
        sections.append("")
        
        # Reproduction
        sections.append("## Reproduction")
        sections.append("")
        if repro_result.reproduced:
            sections.append("✅ **Issue was successfully reproduced**")
            sections.append("")
            if repro_result.failing_test:
                sections.append(f"**Test:** `{repro_result.failing_test}`")
                sections.append("")
            if repro_result.error_message:
                sections.append("**Error:**")
                sections.append("```")
                sections.append(repro_result.error_message[:200])
                if len(repro_result.error_message) > 200:
                    sections.append("... (truncated)")
                sections.append("```")
                sections.append("")
        else:
            sections.append("⚠️ **Issue could not be reproduced in test environment**")
            sections.append("")
        sections.append("---")
        sections.append("")
        
        # Safety & Verification
        sections.append("## Safety & Verification")
        sections.append("")
        sections.append(f"**Risk Score:** {risk_assessment.risk_score:.1f}/100")
        sections.append(f"**Recommended Action:** {risk_assessment.recommended_action.value}")
        sections.append("")
        sections.append("**Verification Results:**")
        if verification_report.test_matrix:
            for test_name, passed in verification_report.test_matrix.items():
                status = "✅" if passed else "❌"
                sections.append(f"- {status} {test_name}")
        sections.append("")
        if verification_report.warnings:
            sections.append("**Warnings:**")
            for warning in verification_report.warnings[:5]:  # Limit to 5 warnings
                sections.append(f"- ⚠️ {warning}")
            sections.append("")
        sections.append("---")
        sections.append("")
        
        # Stack Trace (Truncated)
        if incident.stacktrace:
            sections.append("## Stack Trace")
            sections.append("")
            sections.append("```")
            stack_lines = incident.stacktrace.split("\n")[:15]
            sections.append("\n".join(stack_lines))
            if len(incident.stacktrace.split("\n")) > 15:
                sections.append("... (truncated)")
            sections.append("```")
            sections.append("")
            sections.append("---")
            sections.append("")
        
        # Next Steps
        sections.append("## Next Steps")
        sections.append("")
        sections.append("1. **Review PR** - Examine the proposed fix and verify correctness")
        sections.append("2. **Monitor** - Watch for similar errors in production")
        sections.append("3. **Learn** - Update runbooks if this pattern recurs")
        sections.append("")
        if risk_assessment.recommended_action.value == "auto_merge_low_risk":
            sections.append("⚠️ **Note:** This fix is marked for auto-merge due to low risk score.")
        sections.append("")
        sections.append("---")
        sections.append("")
        sections.append("*This brief was auto-generated by AutoMedic AI*")
        
        return "\n".join(sections)
    
    def _extract_error_type(self, stacktrace: str) -> str:
        """Extract error type from stack trace"""
        if not stacktrace:
            return "Unknown error"
        
        lines = stacktrace.split("\n")
        for line in lines:
            if "Error:" in line or "Exception:" in line:
                return line.strip()
            if "Traceback" in line:
                continue
            if line.strip() and not line.startswith(" ") and not line.startswith("\t"):
                return line.strip()
        
        return "Unknown error"
    
    def _extract_error_location(self, stacktrace: str) -> str:
        """Extract error location from stack trace"""
        if not stacktrace:
            return "Unknown location"
        
        lines = stacktrace.split("\n")
        for i, line in enumerate(lines):
            if "File" in line and ("line" in line.lower() or "/" in line or "\\" in line):
                # Extract file path and line number
                parts = line.split('"')
                if len(parts) >= 2:
                    file_path = parts[1]
                    # Try to extract line number
                    if "line" in line.lower():
                        try:
                            line_num = line.split("line")[-1].strip().split()[0]
                            return f"{file_path}:{line_num}"
                        except:
                            return file_path
                    return file_path
        
        return "Unknown location"
    
    def _extract_key_changes(self, diff: str) -> List[str]:
        """Extract key changes from diff"""
        changes = []
        lines = diff.split("\n")
        
        current_hunk = None
        added_lines = []
        removed_lines = []
        
        for line in lines:
            if line.startswith("@@"):
                # Save previous hunk
                if current_hunk and (added_lines or removed_lines):
                    if added_lines:
                        changes.append(f"Added: {len(added_lines)} line(s)")
                    if removed_lines:
                        changes.append(f"Removed: {len(removed_lines)} line(s)")
                current_hunk = line
                added_lines = []
                removed_lines = []
            elif line.startswith("+") and not line.startswith("+++"):
                added_lines.append(line[1:].strip())
            elif line.startswith("-") and not line.startswith("---"):
                removed_lines.append(line[1:].strip())
        
        # Save last hunk
        if added_lines or removed_lines:
            if added_lines:
                changes.append(f"Added: {len(added_lines)} line(s)")
            if removed_lines:
                changes.append(f"Removed: {len(removed_lines)} line(s)")
        
        # If no specific changes found, provide summary
        if not changes:
            total_added = len([l for l in lines if l.startswith("+") and not l.startswith("+++")])
            total_removed = len([l for l in lines if l.startswith("-") and not l.startswith("---")])
            if total_added > 0:
                changes.append(f"Added: {total_added} line(s)")
            if total_removed > 0:
                changes.append(f"Removed: {total_removed} line(s)")
        
        return changes[:5]  # Limit to 5 key changes
