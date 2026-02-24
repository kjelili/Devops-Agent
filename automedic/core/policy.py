"""
Safety policies and guardrails
"""
from typing import List, Set, Optional
from pydantic import BaseModel, Field, model_validator
from pathlib import Path


class RepoPolicy(BaseModel):
    """Repository policy configuration"""
    repo_url: str
    service_name: str
    environment: str
    
    # Safety settings
    max_severity_auto_fix: str = Field(default="medium", description="Max severity for auto-fix")
    denylist_paths: Optional[List[str]] = Field(default=None, description="Paths that cannot be auto-fixed")
    denylist_patterns: List[str] = Field(default_factory=list, description="Patterns to deny")
    max_loc_change: int = Field(default=100, description="Max lines of code change")
    max_files_change: int = Field(default=5, description="Max files to change")
    
    # Test settings
    test_command: str = Field(default="pytest", description="Test command to run")
    test_timeout: int = Field(default=300, description="Test timeout in seconds")
    
    # Deployment settings
    deployment_topology: str = Field(default="docker-compose", description="Deployment type")
    canary_enabled: bool = Field(default=False, description="Enable canary deployments")
    allow_auto_deploy: bool = Field(default=False, description="Allow automatic deployment after auto-merge")
    
    # Git settings
    base_branch: str = Field(default="main", description="Base branch for PRs")
    branch_prefix: str = Field(default="autofix", description="Prefix for auto-fix branches")
    
    # Risk thresholds
    risk_threshold_auto_merge: float = Field(default=20.0, description="Max risk score for auto-merge")
    risk_threshold_pr: float = Field(default=50.0, description="Max risk score for PR creation")
    
    @model_validator(mode='after')
    def set_default_denylist(self):
        """Set default denylist if not provided"""
        if self.denylist_paths is None:
            self.denylist_paths = self.get_default_denylist()
        return self
    
    def is_path_allowed(self, file_path: str) -> bool:
        """Check if a file path is allowed for auto-fixing"""
        path = Path(file_path)
        
        # Check denylist paths
        for denied in self.denylist_paths:
            if denied in str(path):
                return False
        
        # Check denylist patterns
        for pattern in self.denylist_patterns:
            if pattern in str(path):
                return False
        
        return True
    
    def get_default_denylist(self) -> List[str]:
        """Get default denylist for sensitive modules"""
        return [
            "auth",
            "authentication",
            "authorization",
            "payment",
            "billing",
            "crypto",
            "encryption",
            "security",
            "acl",
            "permission",
        ]


class Runbook(BaseModel):
    """Runbook configuration"""
    name: str
    description: str
    steps: List[str] = Field(default_factory=list)
    rollback_steps: List[str] = Field(default_factory=list)


class ServiceMap(BaseModel):
    """Service mapping configuration"""
    services: dict = Field(default_factory=dict, description="Service configurations")
    dependencies: dict = Field(default_factory=dict, description="Service dependencies")
