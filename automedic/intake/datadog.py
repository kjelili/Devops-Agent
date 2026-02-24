"""
Datadog integration for event intake
"""
from typing import Optional, Dict, Any
from datetime import datetime

from automedic.core.incident import IncidentEnvelope, Severity
from automedic.intake.base import IntakeAdapter


class DatadogIntake(IntakeAdapter):
    """Datadog event intake adapter"""
    
    def __init__(self, api_key: Optional[str] = None, app_key: Optional[str] = None):
        self.api_key = api_key
        self.app_key = app_key
        # TODO: Initialize Datadog API client
    
    async def fetch_incident(self, incident_id: str) -> Optional[IncidentEnvelope]:
        """Fetch incident from Datadog"""
        # TODO: Implement Datadog API integration
        return None
    
    async def normalize_event(self, raw_event: Dict[str, Any]) -> IncidentEnvelope:
        """Normalize Datadog event to IncidentEnvelope"""
        # Extract stacktrace from error logs
        stacktrace = raw_event.get("text", "")
        
        # Extract severity
        severity_map = {
            "error": Severity.HIGH,
            "warning": Severity.MEDIUM,
            "info": Severity.LOW,
        }
        alert_type = raw_event.get("alert_type", "error").lower()
        severity = severity_map.get(alert_type, Severity.MEDIUM)
        
        # Extract tags
        tags = raw_event.get("tags", [])
        service = "unknown"
        environment = "production"
        for tag in tags:
            if tag.startswith("service:"):
                service = tag.split(":")[1]
            elif tag.startswith("env:"):
                environment = tag.split(":")[1]
        
        return IncidentEnvelope(
            incident_id=str(raw_event.get("id", "")),
            timestamp=datetime.fromtimestamp(raw_event.get("date_happened", datetime.utcnow().timestamp())),
            environment=environment,
            service=service,
            severity=severity,
            stacktrace=stacktrace,
            logs=raw_event.get("text", ""),
            request_context=raw_event.get("host", {}),
            release_version=raw_event.get("source_type_name"),
            correlation_ids=[str(raw_event.get("id", ""))],
        )
