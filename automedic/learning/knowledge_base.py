"""
Knowledge base for post-incident learning
"""
import hashlib
import json
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

from automedic.core.incident import (
    IncidentEnvelope,
    TriageReport,
    Hypothesis,
    Patch,
    ReproResult,
    IncidentKnowledgeRecord,
)

logger = logging.getLogger(__name__)


class KnowledgeBase:
    """
    Stores and retrieves incident knowledge for continuous improvement
    """
    
    def __init__(self, storage_path: Optional[Path] = None):
        """
        Initialize knowledge base
        
        Args:
            storage_path: Path to store knowledge base files (default: ./knowledge_base)
        """
        self.storage_path = Path(storage_path) if storage_path else Path("knowledge_base")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.storage_path / "records").mkdir(exist_ok=True)
        (self.storage_path / "playbooks").mkdir(exist_ok=True)
        (self.storage_path / "patterns").mkdir(exist_ok=True)
    
    def create_fingerprint(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
    ) -> str:
        """
        Create a fingerprint for the incident based on key characteristics
        
        Args:
            incident: Incident envelope
            hypothesis: Root cause hypothesis
            
        Returns:
            Fingerprint hash string
        """
        # Create fingerprint from key characteristics
        fingerprint_data = {
            "service": incident.service,
            "error_type": self._extract_error_type(incident.stacktrace),
            "error_location": self._extract_error_location(incident.stacktrace),
            "root_cause": hypothesis.description,
            "category": hypothesis.candidate_fix_pattern,
        }
        
        # Create hash
        fingerprint_str = json.dumps(fingerprint_data, sort_keys=True)
        fingerprint_hash = hashlib.sha256(fingerprint_str.encode()).hexdigest()[:16]
        
        return fingerprint_hash
    
    def extract_patch_pattern(self, patch: Patch) -> str:
        """
        Extract pattern from patch for future matching
        
        Args:
            patch: Applied patch
            
        Returns:
            Pattern string describing the patch type
        """
        # Analyze patch to extract pattern
        diff = patch.diff.lower()
        
        patterns = []
        
        # Check for common patterns
        if "if" in diff and "none" in diff:
            patterns.append("null_check")
        if "try:" in diff and "except" in diff:
            patterns.append("exception_handling")
        if "return" in diff and "default" in diff:
            patterns.append("default_return")
        if "len(" in diff or "is_empty" in diff:
            patterns.append("empty_check")
        if "timeout" in diff or "retry" in diff:
            patterns.append("timeout_retry")
        if "log" in diff or "logger" in diff:
            patterns.append("logging")
        
        # If no specific pattern, use generic
        if not patterns:
            patterns.append("generic_fix")
        
        return "_".join(patterns)
    
    def create_playbook_entry(
        self,
        incident: IncidentEnvelope,
        triage_report: TriageReport,
        hypothesis: Hypothesis,
        patch: Patch,
        repro_result: ReproResult,
    ) -> Dict[str, Any]:
        """
        Create a playbook entry for future incidents
        
        Args:
            incident: Incident envelope
            triage_report: Triage analysis
            hypothesis: Root cause hypothesis
            patch: Applied patch
            repro_result: Reproduction test results
            
        Returns:
            Playbook entry dictionary
        """
        playbook = {
            "title": f"Auto-fix: {hypothesis.description}",
            "category": triage_report.category.value,
            "severity": incident.severity.value,
            "service": incident.service,
            "root_cause": hypothesis.description,
            "symptoms": {
                "error_type": self._extract_error_type(incident.stacktrace),
                "error_location": self._extract_error_location(incident.stacktrace),
                "stack_trace_pattern": self._extract_stack_trace_pattern(incident.stacktrace),
            },
            "fix": {
                "pattern": self.extract_patch_pattern(patch),
                "file": patch.file_path,
                "description": patch.description,
                "confidence": patch.confidence,
            },
            "reproduction": {
                "test_path": repro_result.failing_test,
                "reproduced": repro_result.reproduced,
                "error_message": repro_result.error_message,
            },
            "prevention": {
                "tests_added": [repro_result.failing_test] if repro_result.failing_test else [],
                "monitoring_suggestions": [
                    f"Monitor error rate in {incident.service}",
                    f"Watch for {self._extract_error_type(incident.stacktrace)} errors",
                ],
            },
            "created_at": datetime.utcnow().isoformat(),
        }
        
        return playbook
    
    def store_knowledge(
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
        
        # Create fingerprint
        fingerprint = self.create_fingerprint(incident, hypothesis)
        
        # Extract patch pattern
        patch_pattern = self.extract_patch_pattern(patch)
        
        # Get tests added
        tests_added = [repro_result.failing_test] if repro_result.failing_test else []
        
        # Create playbook entry
        playbook_entry = self.create_playbook_entry(
            incident, triage_report, hypothesis, patch, repro_result
        )
        
        # Create knowledge record
        knowledge_record = IncidentKnowledgeRecord(
            incident_id=incident.incident_id,
            fingerprint=fingerprint,
            root_cause_label=hypothesis.description,
            patch_pattern=patch_pattern,
            tests_added=tests_added,
            playbook_entry=playbook_entry,
            metadata={
                "service": incident.service,
                "environment": incident.environment,
                "severity": incident.severity.value,
                "category": triage_report.category.value,
                "confidence": hypothesis.confidence,
            },
        )
        
        # Save to file
        self._save_record(knowledge_record)
        self._save_playbook(knowledge_record)
        self._save_pattern(knowledge_record)
        
        logger.info(f"Knowledge stored: fingerprint={fingerprint}, pattern={patch_pattern}")
        
        return knowledge_record
    
    def lookup_similar_incidents(
        self,
        fingerprint: str,
        threshold: float = 0.8,
    ) -> List[IncidentKnowledgeRecord]:
        """
        Look up similar incidents by fingerprint
        
        Args:
            fingerprint: Incident fingerprint
            threshold: Similarity threshold (0-1)
            
        Returns:
            List of similar incident records
        """
        # Load all records
        records = self._load_all_records()
        
        # Find similar fingerprints (exact match for now, could use fuzzy matching)
        similar = [r for r in records if r.fingerprint == fingerprint]
        
        return similar
    
    def lookup_by_pattern(
        self,
        patch_pattern: str,
    ) -> List[IncidentKnowledgeRecord]:
        """
        Look up incidents by patch pattern
        
        Args:
            patch_pattern: Patch pattern to search for
            
        Returns:
            List of incident records with matching pattern
        """
        # Load all records
        records = self._load_all_records()
        
        # Find matching patterns
        matching = [r for r in records if patch_pattern in r.patch_pattern or r.patch_pattern in patch_pattern]
        
        return matching
    
    def _save_record(self, record: IncidentKnowledgeRecord):
        """Save knowledge record to file"""
        record_file = self.storage_path / "records" / f"{record.incident_id}.json"
        with open(record_file, "w", encoding="utf-8") as f:
            f.write(record.model_dump_json(indent=2))
    
    def _save_playbook(self, record: IncidentKnowledgeRecord):
        """Save playbook entry to file"""
        playbook_file = self.storage_path / "playbooks" / f"{record.incident_id}_playbook.json"
        with open(playbook_file, "w", encoding="utf-8") as f:
            json.dump(record.playbook_entry, f, indent=2)
    
    def _save_pattern(self, record: IncidentKnowledgeRecord):
        """Save pattern mapping to file"""
        pattern_file = self.storage_path / "patterns" / f"{record.patch_pattern}.json"
        
        # Load existing patterns or create new
        if pattern_file.exists():
            with open(pattern_file, "r", encoding="utf-8") as f:
                patterns = json.load(f)
        else:
            patterns = {"pattern": record.patch_pattern, "incidents": []}
        
        # Add this incident
        patterns["incidents"].append({
            "incident_id": record.incident_id,
            "fingerprint": record.fingerprint,
            "root_cause": record.root_cause_label,
            "created_at": record.created_at.isoformat(),
        })
        
        # Save
        with open(pattern_file, "w", encoding="utf-8") as f:
            json.dump(patterns, f, indent=2)
    
    def _load_all_records(self) -> List[IncidentKnowledgeRecord]:
        """Load all knowledge records"""
        records = []
        records_dir = self.storage_path / "records"
        
        if not records_dir.exists():
            return records
        
        for record_file in records_dir.glob("*.json"):
            try:
                with open(record_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    records.append(IncidentKnowledgeRecord(**data))
            except Exception as e:
                logger.warning(f"Failed to load record {record_file}: {e}")
        
        return records
    
    def _extract_error_type(self, stacktrace: str) -> str:
        """Extract error type from stack trace"""
        if not stacktrace:
            return "unknown"
        
        lines = stacktrace.split("\n")
        for line in lines:
            if "Error:" in line or "Exception:" in line:
                return line.strip()
            if line.strip() and not line.startswith(" ") and not line.startswith("\t") and "Traceback" not in line:
                return line.strip()
        
        return "unknown"
    
    def _extract_error_location(self, stacktrace: str) -> str:
        """Extract error location from stack trace"""
        if not stacktrace:
            return "unknown"
        
        lines = stacktrace.split("\n")
        for i, line in enumerate(lines):
            if "File" in line and ("line" in line.lower() or "/" in line or "\\" in line):
                parts = line.split('"')
                if len(parts) >= 2:
                    return parts[1]
        
        return "unknown"
    
    def _extract_stack_trace_pattern(self, stacktrace: str) -> str:
        """Extract pattern from stack trace for matching"""
        if not stacktrace:
            return ""
        
        # Extract key frames (first 3 non-empty lines)
        lines = [l.strip() for l in stacktrace.split("\n") if l.strip() and "Traceback" not in l]
        pattern_lines = lines[:3]
        
        return "\n".join(pattern_lines)
