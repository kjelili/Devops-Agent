"""
Explainability Orchestrator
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
from automedic.core.risk import RiskAssessment
from automedic.explain.doc import DocumentationGenerator
from automedic.explain.video import VideoGenerator

logger = logging.getLogger(__name__)


class ExplainabilityOrchestrator:
    """
    Orchestrates explainability output generation (documentation + video)
    """
    
    def __init__(self, output_dir: Optional[Path] = None):
        self.output_dir = Path(output_dir) if output_dir else Path("artifacts/explain")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.doc_generator = DocumentationGenerator()
        self.video_generator = VideoGenerator(output_dir=self.output_dir)
    
    def generate_explainability_artifacts(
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
        Generate all explainability artifacts
        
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
            Dictionary with artifact paths and metadata
        """
        logger.info(f"Generating explainability artifacts for incident {incident.incident_id}")
        
        artifacts = {}
        
        # Generate documentation
        try:
            doc_content = self.doc_generator.generate_incident_brief(
                incident=incident,
                triage_report=triage_report,
                context_pack=context_pack,
                hypothesis=hypothesis,
                patch=patch,
                repro_result=repro_result,
                verification_report=verification_report,
                risk_assessment=risk_assessment,
            )
            
            # Save documentation
            doc_filename = f"incident_{incident.incident_id}_brief.md"
            doc_path = self.output_dir / doc_filename
            
            with open(doc_path, "w", encoding="utf-8") as f:
                f.write(doc_content)
            
            artifacts["documentation"] = {
                "path": str(doc_path),
                "type": "markdown",
                "size": len(doc_content),
            }
            
            logger.info(f"Generated documentation: {doc_path}")
            
        except Exception as e:
            logger.error(f"Failed to generate documentation: {e}", exc_info=True)
            artifacts["documentation"] = {"error": str(e)}
        
        # Generate video
        try:
            video_path = self.video_generator.generate_video(
                incident=incident,
                triage_report=triage_report,
                context_pack=context_pack,
                hypothesis=hypothesis,
                patch=patch,
                repro_result=repro_result,
                verification_report=verification_report,
                risk_assessment=risk_assessment,
            )
            
            if video_path:
                video_file = Path(video_path)
                artifacts["video"] = {
                    "path": str(video_path),
                    "type": "mp4" if video_path.endswith(".mp4") else "script",
                    "size": video_file.stat().st_size if video_file.exists() else 0,
                }
                logger.info(f"Generated video: {video_path}")
            else:
                artifacts["video"] = {"error": "Video generation failed"}
                
        except Exception as e:
            logger.error(f"Failed to generate video: {e}", exc_info=True)
            artifacts["video"] = {"error": str(e)}
        
        return artifacts
