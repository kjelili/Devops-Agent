"""
Learning Orchestrator
"""
from typing import Optional
from pathlib import Path
import logging

from automedic.core.incident import (
    IncidentEnvelope,
    TriageReport,
    Hypothesis,
    Patch,
    ReproResult,
    IncidentKnowledgeRecord,
)
from automedic.learning.knowledge_base import KnowledgeBase

logger = logging.getLogger(__name__)


class LearningOrchestrator:
    """
    Orchestrates post-incident learning and knowledge storage
    """
    
    def __init__(self, storage_path: Optional[Path] = None):
        self.knowledge_base = KnowledgeBase(storage_path=storage_path)
    
    def store_incident_knowledge(
        self,
        incident: IncidentEnvelope,
        triage_report: TriageReport,
        hypothesis: Hypothesis,
        patch: Patch,
        repro_result: ReproResult,
    ) -> IncidentKnowledgeRecord:
        """
        Store knowledge from an incident
        
        Args:
            incident: Incident envelope
            triage_report: Triage analysis
            hypothesis: Root cause hypothesis
            patch: Applied patch
            repro_result: Reproduction test results
            
        Returns:
            IncidentKnowledgeRecord
        """
        logger.info(f"Storing knowledge for incident {incident.incident_id}")
        
        # Store knowledge in knowledge base
        knowledge_record = self.knowledge_base.store_knowledge(
            incident=incident,
            triage_report=triage_report,
            hypothesis=hypothesis,
            patch=patch,
            repro_result=repro_result,
        )
        
        logger.info(
            f"Knowledge stored: fingerprint={knowledge_record.fingerprint}, "
            f"pattern={knowledge_record.patch_pattern}"
        )
        
        return knowledge_record
    
    def lookup_similar_incidents(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
    ) -> list[IncidentKnowledgeRecord]:
        """
        Look up similar past incidents
        
        Args:
            incident: Current incident
            hypothesis: Current hypothesis
            
        Returns:
            List of similar incident records
        """
        fingerprint = self.knowledge_base.create_fingerprint(incident, hypothesis)
        similar = self.knowledge_base.lookup_similar_incidents(fingerprint)
        
        return similar
    
    def lookup_by_pattern(
        self,
        patch_pattern: str,
    ) -> list[IncidentKnowledgeRecord]:
        """
        Look up incidents by patch pattern
        
        Args:
            patch_pattern: Patch pattern to search for
            
        Returns:
            List of incident records with matching pattern
        """
        return self.knowledge_base.lookup_by_pattern(patch_pattern)
