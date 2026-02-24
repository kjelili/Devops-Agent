"""
Sentry integration for event intake
"""
from typing import Optional, Dict, Any
from datetime import datetime

try:
    import sentry_sdk
    from sentry_sdk import Hub
    SENTRY_AVAILABLE = True
except ImportError:
    SENTRY_AVAILABLE = False

from automedic.core.incident import IncidentEnvelope, Severity
from automedic.intake.base import IntakeAdapter


class SentryIntake(IntakeAdapter):
    """Sentry event intake adapter"""
    
    def __init__(self, dsn: Optional[str] = None, organization: Optional[str] = None):
        self.dsn = dsn
        self.organization = organization
        if dsn and SENTRY_AVAILABLE:
            sentry_sdk.init(dsn=dsn)
    
    async def fetch_incident(self, incident_id: str) -> Optional[IncidentEnvelope]:
        """Fetch incident from Sentry"""
        # TODO: Implement Sentry API integration
        # This would use Sentry's API to fetch event details
        return None
    
    async def normalize_event(self, raw_event: Dict[str, Any]) -> IncidentEnvelope:
        """Normalize Sentry event to IncidentEnvelope"""
        # Extract stacktrace
        stacktrace = ""
        if "exception" in raw_event:
            exceptions = raw_event["exception"].get("values", [])
            if exceptions:
                stacktrace = exceptions[0].get("stacktrace", {}).get("frames", [])
                stacktrace = "\n".join([
                    f"{frame.get('filename', '')}:{frame.get('lineno', '')} in {frame.get('function', '')}"
                    for frame in reversed(stacktrace)
                ])
        
        # Extract severity
        severity_map = {
            "fatal": Severity.CRITICAL,
            "error": Severity.HIGH,
            "warning": Severity.MEDIUM,
            "info": Severity.LOW,
        }
        level = raw_event.get("level", "error").lower()
        severity = severity_map.get(level, Severity.MEDIUM)
        
        # Extract context
        request_context = raw_event.get("request", {})
        release_version = raw_event.get("release")
        commit_sha = raw_event.get("commit")
        
        return IncidentEnvelope(
            incident_id=raw_event.get("eventID", ""),
            timestamp=datetime.fromisoformat(raw_event.get("timestamp", datetime.utcnow().isoformat())),
            environment=raw_event.get("environment", "production"),
            service=raw_event.get("tags", {}).get("service", "unknown"),
            severity=severity,
            stacktrace=stacktrace,
            logs=raw_event.get("message", ""),
            request_context=request_context,
            release_version=release_version,
            commit_sha=commit_sha,
            correlation_ids=[raw_event.get("eventID", "")],
        )
