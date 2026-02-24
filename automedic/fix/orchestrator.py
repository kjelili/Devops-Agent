"""
Fix synthesis orchestrator
"""
from pathlib import Path
from typing import Optional
import logging

from automedic.core.incident import (
    IncidentEnvelope,
    Hypothesis,
    ContextPack,
    ReproResult,
    PatchSet,
)
from automedic.core.policy import RepoPolicy
from automedic.fix.synthesizer import FixSynthesizer
from automedic.fix.guardrails import GuardrailChecker

logger = logging.getLogger(__name__)


class FixOrchestrator:
    """Orchestrates fix generation and validation"""
    
    def __init__(self, policy: RepoPolicy, repo_path: Path):
        self.policy = policy
        self.repo_path = Path(repo_path)
        self.synthesizer = FixSynthesizer(policy, repo_path)
        self.guardrails = GuardrailChecker(policy)
    
    def generate_and_validate(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
        repro_result: ReproResult,
    ) -> PatchSet:
        """
        Generate fixes and validate through guardrails
        
        Args:
            incident: Incident envelope
            hypothesis: Validated hypothesis
            context_pack: Context pack
            repro_result: Reproduction results
            
        Returns:
            PatchSet with validated patches
        """
        logger.info("Generating and validating fixes...")
        
        # Generate candidate fixes
        patch_set = self.synthesizer.generate_fixes(
            incident=incident,
            hypothesis=hypothesis,
            context_pack=context_pack,
            repro_result=repro_result,
        )
        
        # Apply guardrails
        valid_patches = self.guardrails.filter_patches(patch_set.patches)
        
        # Update patch set with filtered patches
        patch_set.patches = valid_patches
        
        logger.info(f"Generated {len(valid_patches)} valid patches (filtered from {len(patch_set.patches) + len(valid_patches) - len(valid_patches)})")
        
        return patch_set
