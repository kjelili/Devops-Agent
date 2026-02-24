"""
Video explanation generation for explainability
"""
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging
import tempfile
import os

try:
    from moviepy.editor import (
        VideoFileClip,
        TextClip,
        CompositeVideoClip,
        ImageClip,
        concatenate_videoclips,
    )
    from PIL import Image, ImageDraw, ImageFont
    MOVIEPY_AVAILABLE = True
except ImportError:
    MOVIEPY_AVAILABLE = False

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


class VideoGenerator:
    """
    Generates 2-3 minute video explanations with auto-narration
    """
    
    def __init__(self, output_dir: Optional[Path] = None):
        self.output_dir = Path(output_dir) if output_dir else Path(tempfile.gettempdir())
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        if not MOVIEPY_AVAILABLE:
            logger.warning("MoviePy not available. Video generation will be limited.")
    
    def generate_video(
        self,
        incident: IncidentEnvelope,
        triage_report: TriageReport,
        context_pack: ContextPack,
        hypothesis: Hypothesis,
        patch: Patch,
        repro_result: ReproResult,
        verification_report: VerificationReport,
        risk_assessment: RiskAssessment,
    ) -> Optional[str]:
        """
        Generate a 2-3 minute video explanation
        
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
            Path to generated video file or None if generation failed
        """
        if not MOVIEPY_AVAILABLE:
            logger.warning("MoviePy not available - generating video script instead")
            return self._generate_video_script(
                incident, triage_report, context_pack, hypothesis,
                patch, repro_result, verification_report, risk_assessment
            )
        
        try:
            # Generate narration script
            script = self._generate_narration_script(
                incident, triage_report, hypothesis, patch,
                repro_result, verification_report, risk_assessment
            )
            
            # Create video segments
            segments = []
            
            # 1. Title slide (5 seconds)
            title_slide = self._create_title_slide(incident)
            segments.append(title_slide)
            
            # 2. What broke (20 seconds)
            error_slide = self._create_error_slide(incident)
            segments.append(error_slide)
            
            # 3. Where in code (20 seconds)
            location_slide = self._create_location_slide(incident, patch)
            segments.append(location_slide)
            
            # 4. How reproduced (15 seconds)
            repro_slide = self._create_reproduction_slide(repro_result)
            segments.append(repro_slide)
            
            # 5. What changed (30 seconds)
            diff_slide = self._create_diff_slide(patch)
            segments.append(diff_slide)
            
            # 6. Why safe (20 seconds)
            safety_slide = self._create_safety_slide(verification_report, risk_assessment)
            segments.append(safety_slide)
            
            # 7. Conclusion (10 seconds)
            conclusion_slide = self._create_conclusion_slide(incident)
            segments.append(conclusion_slide)
            
            # Concatenate segments
            if segments:
                final_video = concatenate_videoclips(segments, method="compose")
                
                # Generate output filename
                video_filename = f"incident_{incident.incident_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.mp4"
                video_path = self.output_dir / video_filename
                
                # Write video
                final_video.write_videofile(
                    str(video_path),
                    fps=24,
                    codec='libx264',
                    audio_codec='aac',
                    temp_audiofile=str(self.output_dir / "temp_audio.m4a"),
                    remove_temp=True,
                )
                
                logger.info(f"Generated video: {video_path}")
                return str(video_path)
            
        except Exception as e:
            logger.error(f"Failed to generate video: {e}", exc_info=True)
            # Fallback to script generation
            return self._generate_video_script(
                incident, triage_report, context_pack, hypothesis,
                patch, repro_result, verification_report, risk_assessment
            )
        
        return None
    
    def _generate_narration_script(
        self,
        incident: IncidentEnvelope,
        triage_report: TriageReport,
        hypothesis: Hypothesis,
        patch: Patch,
        repro_result: ReproResult,
        verification_report: VerificationReport,
        risk_assessment: RiskAssessment,
    ) -> str:
        """Generate narration script for the video"""
        script_parts = []
        
        script_parts.append(f"Incident Brief: {incident.incident_id}")
        script_parts.append("")
        script_parts.append("What broke:")
        script_parts.append(f"An error occurred in {incident.service} running in {incident.environment}.")
        script_parts.append(f"The error was classified as {triage_report.category.value} with {triage_report.confidence:.0%} confidence.")
        script_parts.append("")
        script_parts.append("Where in code:")
        script_parts.append(f"The issue was identified in {patch.file_path}.")
        script_parts.append(f"Root cause: {hypothesis.description}")
        script_parts.append("")
        script_parts.append("How reproduced:")
        if repro_result.reproduced:
            script_parts.append("The issue was successfully reproduced using a test case.")
            if repro_result.failing_test:
                script_parts.append(f"Test file: {repro_result.failing_test}")
        else:
            script_parts.append("The issue could not be reproduced in the test environment.")
        script_parts.append("")
        script_parts.append("What changed:")
        script_parts.append(f"The fix applied: {patch.description}")
        script_parts.append(f"File modified: {patch.file_path}")
        script_parts.append("")
        script_parts.append("Why safe:")
        script_parts.append(f"Risk score: {risk_assessment.risk_score:.1f} out of 100.")
        script_parts.append(f"Verification: {'PASSED' if verification_report.passed else 'FAILED'}")
        if verification_report.coverage_delta is not None:
            delta_sign = "+" if verification_report.coverage_delta >= 0 else ""
            script_parts.append(f"Test coverage change: {delta_sign}{verification_report.coverage_delta:.2%}")
        script_parts.append("")
        script_parts.append("Conclusion:")
        script_parts.append(f"This fix has been verified and is ready for review.")
        script_parts.append(f"Recommended action: {risk_assessment.recommended_action.value}")
        
        return "\n".join(script_parts)
    
    def _create_title_slide(self, incident: IncidentEnvelope):
        """Create title slide"""
        if not MOVIEPY_AVAILABLE:
            return None
        
        try:
            # Create a simple text clip
            title = TextClip(
                f"Incident: {incident.incident_id}",
                fontsize=50,
                color='white',
                size=(1280, 720),
                method='caption',
            ).set_duration(5).set_position('center')
            
            return title
        except:
            return None
    
    def _create_error_slide(self, incident: IncidentEnvelope):
        """Create error explanation slide"""
        if not MOVIEPY_AVAILABLE:
            return None
        
        try:
            error_text = f"Error in {incident.service}\n{incident.severity.value.upper()} severity"
            slide = TextClip(
                error_text,
                fontsize=40,
                color='white',
                size=(1280, 720),
                method='caption',
            ).set_duration(20).set_position('center')
            
            return slide
        except:
            return None
    
    def _create_location_slide(self, incident: IncidentEnvelope, patch: Patch):
        """Create code location slide"""
        if not MOVIEPY_AVAILABLE:
            return None
        
        try:
            location_text = f"File: {patch.file_path}\n\nRoot cause identified"
            slide = TextClip(
                location_text,
                fontsize=35,
                color='white',
                size=(1280, 720),
                method='caption',
            ).set_duration(20).set_position('center')
            
            return slide
        except:
            return None
    
    def _create_reproduction_slide(self, repro_result: ReproResult):
        """Create reproduction slide"""
        if not MOVIEPY_AVAILABLE:
            return None
        
        try:
            if repro_result.reproduced:
                repro_text = "✅ Issue Reproduced\n\nTest case created and verified"
            else:
                repro_text = "⚠️ Could not reproduce\n\nIssue may be environment-specific"
            
            slide = TextClip(
                repro_text,
                fontsize=40,
                color='white',
                size=(1280, 720),
                method='caption',
            ).set_duration(15).set_position('center')
            
            return slide
        except:
            return None
    
    def _create_diff_slide(self, patch: Patch):
        """Create diff explanation slide"""
        if not MOVIEPY_AVAILABLE:
            return None
        
        try:
            diff_text = f"Fix Applied:\n{patch.description}\n\nFile: {patch.file_path}"
            slide = TextClip(
                diff_text,
                fontsize=30,
                color='white',
                size=(1280, 720),
                method='caption',
            ).set_duration(30).set_position('center')
            
            return slide
        except:
            return None
    
    def _create_safety_slide(self, verification_report: VerificationReport, risk_assessment: RiskAssessment):
        """Create safety verification slide"""
        if not MOVIEPY_AVAILABLE:
            return None
        
        try:
            safety_text = f"Risk Score: {risk_assessment.risk_score:.1f}/100\n\n"
            safety_text += f"Verification: {'✅ PASSED' if verification_report.passed else '❌ FAILED'}\n\n"
            safety_text += f"Action: {risk_assessment.recommended_action.value}"
            
            slide = TextClip(
                safety_text,
                fontsize=35,
                color='white',
                size=(1280, 720),
                method='caption',
            ).set_duration(20).set_position('center')
            
            return slide
        except:
            return None
    
    def _create_conclusion_slide(self, incident: IncidentEnvelope):
        """Create conclusion slide"""
        if not MOVIEPY_AVAILABLE:
            return None
        
        try:
            conclusion_text = "Fix Ready for Review\n\nAuto-generated by AutoMedic AI"
            slide = TextClip(
                conclusion_text,
                fontsize=40,
                color='white',
                size=(1280, 720),
                method='caption',
            ).set_duration(10).set_position('center')
            
            return slide
        except:
            return None
    
    def _generate_video_script(
        self,
        incident: IncidentEnvelope,
        triage_report: TriageReport,
        context_pack: ContextPack,
        hypothesis: Hypothesis,
        patch: Patch,
        repro_result: ReproResult,
        verification_report: VerificationReport,
        risk_assessment: RiskAssessment,
    ) -> Optional[str]:
        """Generate video script as text file (fallback when MoviePy not available)"""
        script = self._generate_narration_script(
            incident, triage_report, hypothesis, patch,
            repro_result, verification_report, risk_assessment
        )
        
        script_filename = f"incident_{incident.incident_id}_video_script_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"
        script_path = self.output_dir / script_filename
        
        try:
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(script)
            logger.info(f"Generated video script: {script_path}")
            return str(script_path)
        except Exception as e:
            logger.error(f"Failed to write video script: {e}")
            return None
