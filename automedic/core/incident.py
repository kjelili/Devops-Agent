"""
Incident models and envelope definitions
"""
from datetime import datetime
from typing import Optional, Dict, List, Any
from enum import Enum
from pydantic import BaseModel, Field


class Severity(str, Enum):
    """Incident severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentCategory(str, Enum):
    """Types of incidents"""
    REGRESSION = "regression"
    CONFIG = "config"
    DEPENDENCY = "dependency"
    DATA_CONTRACT = "data_contract"
    INFRA = "infra"
    UNKNOWN = "unknown"


class IncidentEnvelope(BaseModel):
    """
    Normalized incident envelope containing all relevant information
    """
    incident_id: str = Field(..., description="Unique incident identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    environment: str = Field(..., description="Environment name (prod, staging, etc.)")
    service: str = Field(..., description="Service name")
    severity: Severity = Field(..., description="Incident severity")
    stacktrace: str = Field(..., description="Full stack trace")
    logs: Optional[str] = Field(None, description="Additional log context")
    request_context: Optional[Dict[str, Any]] = Field(None, description="Request context")
    release_version: Optional[str] = Field(None, description="Release version")
    commit_sha: Optional[str] = Field(None, description="Git commit SHA")
    correlation_ids: Optional[List[str]] = Field(None, description="Correlation IDs")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class TriageReport(BaseModel):
    """Triage analysis results"""
    category: IncidentCategory
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0-1")
    allowed_mode: str = Field(..., description="Allowed operation mode")
    risk_score: float = Field(..., ge=0.0, le=100.0, description="Risk score 0-100")
    reasoning: Optional[str] = Field(None, description="Reasoning for triage decision")


class ContextPack(BaseModel):
    """Context pack for reasoning and testing"""
    files: List[str] = Field(default_factory=list, description="Relevant file paths")
    symbols: List[str] = Field(default_factory=list, description="Relevant symbols")
    diffs: List[Dict[str, Any]] = Field(default_factory=list, description="Recent diffs")
    configs: Dict[str, Any] = Field(default_factory=dict, description="Configuration data")
    runtime_snapshot: Optional[Dict[str, Any]] = Field(None, description="Runtime snapshot")


class Hypothesis(BaseModel):
    """A hypothesis about the root cause"""
    id: str
    description: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    expected_reproduction: str
    minimal_test: str
    candidate_fix_pattern: str
    cost: int = Field(..., description="Estimated cost to validate")


class HypothesisSet(BaseModel):
    """Set of hypotheses ranked by confidence and cost"""
    hypotheses: List[Hypothesis] = Field(default_factory=list)
    
    def get_best(self) -> Optional[Hypothesis]:
        """Get the best hypothesis (highest confidence, lowest cost)"""
        if not self.hypotheses:
            return None
        return max(self.hypotheses, key=lambda h: h.confidence / (h.cost + 1))


class ReproResult(BaseModel):
    """Reproduction test results"""
    reproduced: bool
    failing_test: Optional[str] = Field(None, description="Path to failing test")
    logs: Optional[str] = Field(None, description="Test execution logs")
    error_message: Optional[str] = Field(None, description="Error message if reproduced")


class Patch(BaseModel):
    """A code patch candidate"""
    id: str
    file_path: str
    diff: str
    description: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    risk_score: float = Field(..., ge=0.0, le=100.0)


class PatchSet(BaseModel):
    """Set of patch candidates"""
    patches: List[Patch] = Field(default_factory=list)
    
    def get_safest(self) -> Optional[Patch]:
        """Get the safest patch (lowest risk, highest confidence)"""
        if not self.patches:
            return None
        return min(self.patches, key=lambda p: (p.risk_score, -p.confidence))


class VerificationReport(BaseModel):
    """Verification test results"""
    passed: bool
    test_matrix: Dict[str, bool] = Field(default_factory=dict)
    coverage_delta: Optional[float] = Field(None, description="Coverage change")
    warnings: List[str] = Field(default_factory=list)


class DeploymentResult(BaseModel):
    """Deployment operation results"""
    success: bool
    canary_url: Optional[str] = None
    rollback_required: bool = False
    error_message: Optional[str] = None


class IncidentKnowledgeRecord(BaseModel):
    """Knowledge record for post-incident learning"""
    incident_id: str = Field(..., description="Incident identifier")
    fingerprint: str = Field(..., description="Incident fingerprint (hash of key characteristics)")
    root_cause_label: str = Field(..., description="Root cause category/label")
    patch_pattern: str = Field(..., description="Pattern of the patch applied")
    tests_added: List[str] = Field(default_factory=list, description="Test files/paths added")
    playbook_entry: Dict[str, Any] = Field(default_factory=dict, description="Playbook entry for future incidents")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
