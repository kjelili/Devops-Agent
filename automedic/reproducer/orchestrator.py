"""
Reproducer orchestrator - Coordinates test generation and execution
"""
from pathlib import Path
from typing import Optional
import logging

from automedic.core.incident import IncidentEnvelope, Hypothesis, ContextPack, ReproResult
from automedic.core.policy import RepoPolicy
from automedic.reproducer.builder import ReproducerBuilder
from automedic.reproducer.sandbox import SandboxExecutor

logger = logging.getLogger(__name__)


class ReproducerOrchestrator:
    """Orchestrates the complete reproduction process"""
    
    def __init__(self, policy: RepoPolicy, repo_path: Path):
        self.policy = policy
        self.repo_path = Path(repo_path)
        self.builder = ReproducerBuilder(repo_path, test_dir="tests")
        self.sandbox = SandboxExecutor(repo_path, timeout=policy.test_timeout)
    
    async def reproduce(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> ReproResult:
        """
        Generate and execute reproduction test
        
        Args:
            incident: Incident envelope
            hypothesis: Hypothesis to test
            context_pack: Context pack
            
        Returns:
            ReproResult with reproduction status
        """
        logger.info(f"Reproducing incident {incident.incident_id} with hypothesis {hypothesis.id}")
        
        try:
            # Step 1: Generate test
            test_path = self.builder.generate_test(incident, hypothesis, context_pack)
            logger.info(f"Generated test at {test_path}")
            
            # Step 2: Execute test in sandbox
            reproduced, output, error_message = self.sandbox.execute_test(
                test_path, test_command=self.policy.test_command
            )
            
            if reproduced:
                logger.info("Bug successfully reproduced!")
                return ReproResult(
                    reproduced=True,
                    failing_test=test_path,
                    logs=output,
                    error_message=error_message,
                )
            else:
                logger.warning("Bug could not be reproduced")
                return ReproResult(
                    reproduced=False,
                    failing_test=test_path,
                    logs=output,
                    error_message=error_message or "Test passed but expected to fail",
                )
        
        except Exception as e:
            logger.error(f"Error during reproduction: {e}", exc_info=True)
            return ReproResult(
                reproduced=False,
                logs=str(e),
                error_message=str(e),
            )
    
    def cleanup(self):
        """Clean up resources"""
        self.sandbox.cleanup()
