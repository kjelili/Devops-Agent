"""
Base intake interface
"""
from abc import ABC, abstractmethod
from typing import Optional
from automedic.core.incident import IncidentEnvelope


class IntakeAdapter(ABC):
    """Base class for intake adapters"""
    
    @abstractmethod
    async def fetch_incident(self, incident_id: str) -> Optional[IncidentEnvelope]:
        """Fetch an incident by ID"""
        pass
    
    @abstractmethod
    async def normalize_event(self, raw_event: dict) -> IncidentEnvelope:
        """Normalize a raw event into an IncidentEnvelope"""
        pass
