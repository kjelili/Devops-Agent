"""
PR Creation Orchestrator
"""
from pathlib import Path
from typing import Optional, Dict, Any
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
from automedic.core.policy import RepoPolicy
from automedic.core.risk import RiskAssessment
from automedic.pr.creator import PRCreator

logger = logging.getLogger(__name__)


class PROrchestrator:
    """
    Orchestrates PR creation workflow
    """
    
    def __init__(self, policy: RepoPolicy, repo_path: Path):
        self.policy = policy
        self.repo_path = Path(repo_path)
        self.creator = PRCreator(policy, repo_path)
    
    def create_pr(
        self,
        incident: IncidentEnvelope,
        triage_report: TriageReport,
        context_pack: ContextPack,
        hypothesis: Hypothesis,
        patch: Patch,
        repro_result: ReproResult,
        verification_report: VerificationReport,
        risk_assessment: RiskAssessment,
    ) -> Dict[str, Any]:
        """
        Create a complete PR with branch, commits, and PR body
        
        Args:
            incident: Incident envelope
            triage_report: Triage analysis
            context_pack: Context information
            hypothesis: Root cause hypothesis
            patch: Patch to apply
            repro_result: Reproduction test results
            verification_report: Verification results
            risk_assessment: Risk assessment
            
        Returns:
            Dictionary with PR information (branch, commit, body, reviewers)
        """
        logger.info(f"Creating PR for incident {incident.incident_id}")
        
        # Generate slug for branch name
        slug = self._generate_slug_from_hypothesis(hypothesis)
        
        # Create branch
        branch_name = self.creator.create_branch(
            incident_id=incident.incident_id,
            slug=slug,
        )
        
        # Apply patch
        if not self.creator.apply_patch(patch):
            raise RuntimeError(f"Failed to apply patch {patch.id}")
        
        # Generate incident notes
        incident_notes = self._generate_incident_notes(
            incident, triage_report, hypothesis, patch, risk_assessment
        )
        
        # Commit changes
        commit_sha = self.creator.commit_changes(
            patch=patch,
            repro_result=repro_result,
            incident_notes=incident_notes,
        )
        
        if not commit_sha:
            raise RuntimeError("Failed to create commit")
        
        # Generate PR body
        pr_body = self.creator.generate_pr_body(
            incident=incident,
            triage_report=triage_report,
            context_pack=context_pack,
            hypothesis=hypothesis,
            patch=patch,
            repro_result=repro_result,
            verification_report=verification_report,
            risk_assessment=risk_assessment,
        )
        
        # Get reviewers
        reviewers = self.creator.get_reviewers(patch, context_pack)
        
        # Determine PR title
        pr_title = self._generate_pr_title(incident, patch)
        
        return {
            "branch": branch_name,
            "commit": commit_sha,
            "title": pr_title,
            "body": pr_body,
            "reviewers": reviewers,
            "draft": risk_assessment.recommended_action == "draft_pr_escalate",
        }
    
    def _generate_slug_from_hypothesis(self, hypothesis: Hypothesis) -> str:
        """Generate a slug from hypothesis description"""
        # Extract key words from hypothesis description
        words = hypothesis.description.lower().split()[:3]
        slug = "-".join([w.strip(".,!?") for w in words if w.isalnum()])
        return slug[:30]  # Limit length
    
    def _generate_incident_notes(
        self,
        incident: IncidentEnvelope,
        triage_report: TriageReport,
        hypothesis: Hypothesis,
        patch: Patch,
        risk_assessment: RiskAssessment,
    ) -> str:
        """Generate markdown notes for the incident"""
        notes = []
        notes.append(f"# Incident {incident.incident_id}")
        notes.append(f"")
        notes.append(f"**Timestamp:** {incident.timestamp.isoformat()}")
        notes.append(f"**Service:** {incident.service}")
        notes.append(f"**Environment:** {incident.environment}")
        notes.append(f"**Severity:** {incident.severity.value}")
        notes.append(f"")
        notes.append(f"## Triage")
        notes.append(f"- **Category:** {triage_report.category.value}")
        notes.append(f"- **Confidence:** {triage_report.confidence:.1%}")
        notes.append(f"- **Risk Score:** {triage_report.risk_score:.1f}/100")
        notes.append(f"")
        notes.append(f"## Root Cause Hypothesis")
        notes.append(hypothesis.description)
        notes.append(f"")
        notes.append(f"## Fix")
        notes.append(f"- **Patch ID:** {patch.id}")
        notes.append(f"- **File:** {patch.file_path}")
        notes.append(f"- **Description:** {patch.description}")
        notes.append(f"")
        notes.append(f"## Risk Assessment")
        notes.append(f"- **Risk Score:** {risk_assessment.risk_score:.1f}/100")
        notes.append(f"- **Action:** {risk_assessment.recommended_action}")
        notes.append(f"")
        notes.append(risk_assessment.reasoning)
        
        return "\n".join(notes)
    
    def _generate_pr_title(self, incident: IncidentEnvelope, patch: Patch) -> str:
        """Generate PR title"""
        # Extract short description from patch
        title = patch.description.split(".")[0]
        if len(title) > 60:
            title = title[:57] + "..."
        return f"Auto-fix: {title} (Incident {incident.incident_id[:8]})"
