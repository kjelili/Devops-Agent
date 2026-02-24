"""
Deployment automation module
"""
from automedic.deploy.canary import CanaryDeployer
from automedic.deploy.rollback import RollbackManager
from automedic.deploy.orchestrator import DeploymentOrchestrator

__all__ = [
    "CanaryDeployer",
    "RollbackManager",
    "DeploymentOrchestrator",
]
