"""
CloudWatch integration for event intake
"""
from typing import Optional, Dict, Any
from datetime import datetime

try:
    import boto3
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

from automedic.core.incident import IncidentEnvelope, Severity
from automedic.intake.base import IntakeAdapter


class CloudWatchIntake(IntakeAdapter):
    """CloudWatch event intake adapter"""
    
    def __init__(self, region: str = "us-east-1", log_group: Optional[str] = None):
        self.region = region
        self.log_group = log_group
        if BOTO3_AVAILABLE:
            self.client = boto3.client("logs", region_name=region)
        else:
            self.client = None
    
    async def fetch_incident(self, incident_id: str) -> Optional[IncidentEnvelope]:
        """Fetch incident from CloudWatch"""
        # TODO: Implement CloudWatch log retrieval
        return None
    
    async def normalize_event(self, raw_event: Dict[str, Any]) -> IncidentEnvelope:
        """Normalize CloudWatch event to IncidentEnvelope"""
        # Extract log message
        message = raw_event.get("message", "")
        stacktrace = message  # CloudWatch logs may contain stacktraces
        
        # Extract severity from log level
        log_level = raw_event.get("log_level", "ERROR").upper()
        severity_map = {
            "ERROR": Severity.HIGH,
            "WARN": Severity.MEDIUM,
            "INFO": Severity.LOW,
            "DEBUG": Severity.LOW,
        }
        severity = severity_map.get(log_level, Severity.MEDIUM)
        
        # Extract metadata
        log_stream = raw_event.get("logStream", "")
        service = log_stream.split("/")[0] if "/" in log_stream else "unknown"
        
        return IncidentEnvelope(
            incident_id=raw_event.get("eventId", ""),
            timestamp=datetime.fromtimestamp(raw_event.get("timestamp", datetime.utcnow().timestamp()) / 1000),
            environment=raw_event.get("environment", "production"),
            service=service,
            severity=severity,
            stacktrace=stacktrace,
            logs=message,
            request_context=raw_event.get("extractedFields", {}),
            correlation_ids=[raw_event.get("eventId", "")],
        )
