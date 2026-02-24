"""
Context builder - Main orchestrator for building context packs
"""
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
import logging

from automedic.core.incident import IncidentEnvelope, ContextPack
from automedic.core.policy import RepoPolicy
from automedic.context.repo import RepositoryManager
from automedic.context.stacktrace import StackTraceParser, StackFrame
from automedic.context.code_slice import CodeSliceExtractor

logger = logging.getLogger(__name__)


class ContextBuilder:
    """Builds context packs for incident analysis"""
    
    def __init__(self, policy: RepoPolicy):
        self.policy = policy
        self.repo_manager: Optional[RepositoryManager] = None
        self.stack_parser = StackTraceParser()
        self.code_extractor: Optional[CodeSliceExtractor] = None
    
    async def build(self, incident: IncidentEnvelope) -> ContextPack:
        """
        Build complete context pack for an incident
        
        Args:
            incident: Incident envelope
            
        Returns:
            ContextPack with all relevant information
        """
        logger.info(f"Building context for incident {incident.incident_id}")
        
        # Step 1: Checkout repository
        repo_path = await self._checkout_repo(incident)
        
        # Step 2: Parse stack trace
        frames = self._parse_stacktrace(incident, repo_path)
        
        # Step 3: Extract code slices
        files, symbols = self._extract_code_slices(frames, repo_path)
        
        # Step 4: Get recent diffs
        diffs = self._get_recent_diffs()
        
        # Step 5: Get configuration
        configs = self._get_configurations(repo_path)
        
        # Step 6: Build runtime snapshot
        runtime_snapshot = self._build_runtime_snapshot(incident)
        
        return ContextPack(
            files=files,
            symbols=symbols,
            diffs=diffs,
            configs=configs,
            runtime_snapshot=runtime_snapshot,
        )
    
    async def _checkout_repo(self, incident: IncidentEnvelope) -> Path:
        """Checkout repository at the incident commit"""
        self.repo_manager = RepositoryManager(self.policy.repo_url)
        
        # Use commit_sha from incident, or default branch
        commit_sha = incident.commit_sha
        branch = self.policy.base_branch if not commit_sha else None
        
        repo_path = self.repo_manager.checkout(commit_sha=commit_sha, branch=branch)
        self.code_extractor = CodeSliceExtractor(repo_path)
        
        logger.info(f"Repository checked out to {repo_path}")
        return repo_path
    
    def _parse_stacktrace(
        self, incident: IncidentEnvelope, repo_path: Path
    ) -> List[StackFrame]:
        """Parse and analyze stack trace"""
        frames = self.stack_parser.parse(incident.stacktrace)
        
        # Find origin frame
        origin_frame = self.stack_parser.find_origin_frame(frames, repo_path)
        if origin_frame:
            logger.info(f"Origin frame: {origin_frame.file_path}:{origin_frame.line_number}")
        
        return frames
    
    def _extract_code_slices(
        self, frames: List[StackFrame], repo_path: Path
    ) -> Tuple[List[str], List[str]]:
        """Extract code slices from stack frames"""
        files = []
        symbols = []
        
        for frame in frames:
            if not frame.file_path or not frame.line_number:
                continue
            
            # Normalize file path
            file_path = frame.file_path
            if Path(file_path).is_absolute():
                try:
                    file_path = str(Path(file_path).relative_to(repo_path))
                except ValueError:
                    # File not in repo, skip
                    continue
            
            if file_path not in files:
                files.append(file_path)
            
            # Extract function/class
            func_info = self.code_extractor.extract_function(file_path, frame.line_number)
            if func_info:
                symbol_name = f"{file_path}::{func_info['name']}"
                if symbol_name not in symbols:
                    symbols.append(symbol_name)
                
                # Add dependencies
                for dep in func_info.get("dependencies", []):
                    dep_symbol = f"{file_path}::{dep}"
                    if dep_symbol not in symbols:
                        symbols.append(dep_symbol)
        
        return files, symbols
    
    def _get_recent_diffs(self) -> List[Dict[str, Any]]:
        """Get recent commit diffs"""
        if not self.repo_manager:
            return []
        
        try:
            return self.repo_manager.get_recent_diffs(num_commits=20)
        except Exception as e:
            logger.warning(f"Error getting recent diffs: {e}")
            return []
    
    def _get_configurations(self, repo_path: Path) -> dict[str, Any]:
        """Get configuration information"""
        if not self.repo_manager:
            return {}
        
        configs = {}
        
        # Get dependency manifests
        manifests = self.repo_manager.get_dependency_manifests()
        configs["dependency_manifests"] = {
            pm: str(path.relative_to(repo_path))
            for pm, path in manifests.items()
        }
        
        # Get config templates
        templates = self.repo_manager.get_config_templates()
        configs["config_templates"] = [
            str(t.relative_to(repo_path)) for t in templates[:10]  # Limit to 10
        ]
        
        # Get CODEOWNERS
        codeowners = self.repo_manager.get_codeowners()
        configs["codeowners"] = codeowners
        
        return configs
    
    def _build_runtime_snapshot(self, incident: IncidentEnvelope) -> dict[str, Any]:
        """Build runtime snapshot from incident"""
        snapshot = {
            "environment": incident.environment,
            "service": incident.service,
            "release_version": incident.release_version,
            "timestamp": incident.timestamp.isoformat(),
        }
        
        # Add request context (redacted)
        if incident.request_context:
            snapshot["request_context"] = self._redact_sensitive_data(
                incident.request_context
            )
        
        # Add correlation IDs
        if incident.correlation_ids:
            snapshot["correlation_ids"] = incident.correlation_ids
        
        return snapshot
    
    def _redact_sensitive_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Redact sensitive data from request context"""
        sensitive_keys = [
            "password", "token", "secret", "key", "authorization",
            "auth", "credential", "api_key", "apikey",
        ]
        
        redacted = {}
        for key, value in data.items():
            key_lower = key.lower()
            if any(sensitive in key_lower for sensitive in sensitive_keys):
                redacted[key] = "[REDACTED]"
            elif isinstance(value, dict):
                redacted[key] = self._redact_sensitive_data(value)
            else:
                redacted[key] = value
        
        return redacted
    
    def cleanup(self):
        """Clean up resources"""
        if self.repo_manager:
            self.repo_manager.cleanup()
