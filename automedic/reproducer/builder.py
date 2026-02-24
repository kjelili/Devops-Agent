"""
Test generation for reproduction
"""
import os
from pathlib import Path
from typing import Optional, Dict, Any
import logging

from automedic.core.incident import IncidentEnvelope, Hypothesis, ContextPack
from automedic.context.stacktrace import StackFrame

logger = logging.getLogger(__name__)


class ReproducerBuilder:
    """Builds reproduction tests based on hypotheses"""
    
    def __init__(self, repo_path: Path, test_dir: str = "tests"):
        self.repo_path = Path(repo_path)
        self.test_dir = Path(repo_path) / test_dir
        self.test_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_test(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> str:
        """
        Generate a reproduction test based on hypothesis
        
        Args:
            incident: Incident envelope
            hypothesis: Hypothesis to test
            context_pack: Context pack with code information
            
        Returns:
            Path to generated test file
        """
        logger.info(f"Generating test for hypothesis {hypothesis.id}")
        
        # Determine test type based on hypothesis
        test_type = self._determine_test_type(hypothesis, context_pack)
        
        # Generate test content
        if test_type == "unit":
            test_content = self._generate_unit_test(incident, hypothesis, context_pack)
        elif test_type == "integration":
            test_content = self._generate_integration_test(incident, hypothesis, context_pack)
        elif test_type == "replay":
            test_content = self._generate_replay_test(incident, hypothesis, context_pack)
        else:
            test_content = self._generate_unit_test(incident, hypothesis, context_pack)
        
        # Write test file
        test_filename = f"test_incident_{incident.incident_id}_{hypothesis.id.lower()}.py"
        test_path = self.test_dir / test_filename
        
        with open(test_path, "w", encoding="utf-8") as f:
            f.write(test_content)
        
        logger.info(f"Generated test at {test_path}")
        return str(test_path.relative_to(self.repo_path))
    
    def _determine_test_type(
        self, hypothesis: Hypothesis, context_pack: ContextPack
    ) -> str:
        """Determine the best test type for the hypothesis"""
        # H1 (Regression) - unit test is fastest
        if hypothesis.id == "H1":
            return "unit"
        
        # H2 (Null Input) - unit test
        if hypothesis.id == "H2":
            return "unit"
        
        # H3 (Contract) - may need integration test
        if hypothesis.id == "H3":
            return "integration"
        
        # H4 (Dependency) - unit test with mocked dependencies
        if hypothesis.id == "H4":
            return "unit"
        
        # H5 (Config) - unit test
        if hypothesis.id == "H5":
            return "unit"
        
        # Default to unit test
        return "unit"
    
    def _generate_unit_test(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> str:
        """Generate a unit test"""
        # Extract relevant file and function from context
        test_target = self._extract_test_target(context_pack)
        
        test_content = f'''"""
Reproduction test for incident {incident.incident_id}
Hypothesis: {hypothesis.id} - {hypothesis.description}
Generated automatically by AutoMedic AI
"""

import pytest
import sys
from pathlib import Path

# Add source to path
sys.path.insert(0, str(Path(__file__).parent.parent))

{self._generate_imports(context_pack)}

class TestIncident{incident.incident_id.replace("-", "_")}:
    """Test for incident {incident.incident_id}"""
    
    def test_reproduce_{hypothesis.id.lower()}(self):
        """
        {hypothesis.description}
        
        Expected: {hypothesis.expected_reproduction}
        """
        # Setup based on hypothesis
{self._generate_test_setup(hypothesis, context_pack)}
        
        # Execute code that should trigger the error
{self._generate_test_execution(hypothesis, context_pack, test_target)}
        
        # Verify error occurs (test should fail)
        # This test is expected to fail, proving the bug exists
        with pytest.raises(Exception) as exc_info:
            # The actual call that triggers the error
{self._generate_error_trigger(hypothesis, context_pack, test_target)}
        
        # Verify it's the expected error
        error_msg = str(exc_info.value).lower()
        assert any(keyword in error_msg for keyword in {self._extract_error_keywords(incident)})
'''
        return test_content
    
    def _generate_integration_test(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> str:
        """Generate an integration test"""
        test_content = f'''"""
Integration test for incident {incident.incident_id}
Hypothesis: {hypothesis.id} - {hypothesis.description}
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

{self._generate_imports(context_pack)}

class TestIncident{incident.incident_id.replace("-", "_")}Integration:
    """Integration test for incident {incident.incident_id}"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test environment"""
        # Setup containers/services if needed
        pass
    
    def test_reproduce_{hypothesis.id.lower()}(self):
        """{hypothesis.description}"""
{self._generate_test_setup(hypothesis, context_pack, indent=8)}
        
        # Integration test execution
{self._generate_test_execution(hypothesis, context_pack, indent=8)}
'''
        return test_content
    
    def _generate_replay_test(
        self,
        incident: IncidentEnvelope,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
    ) -> str:
        """Generate a replay test using captured payload"""
        runtime_snapshot = context_pack.runtime_snapshot or {}
        request_context = runtime_snapshot.get("request_context", {})
        
        test_content = f'''"""
Replay test for incident {incident.incident_id}
Replays the original request that caused the error
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

{self._generate_imports(context_pack)}

class TestIncident{incident.incident_id.replace("-", "_")}Replay:
    """Replay test for incident {incident.incident_id}"""
    
    def test_replay_original_request(self):
        """Replay the original request that caused the error"""
        # Original request context (redacted)
        request_data = {self._format_request_context(request_context)}
        
        # Replay the request
        # This should reproduce the original error
        with pytest.raises(Exception):
            # Replay logic here
            pass
'''
        return test_content
    
    def _extract_test_target(self, context_pack: ContextPack) -> Optional[Dict[str, str]]:
        """Extract the target file and function to test"""
        if not context_pack.files:
            return None
        
        # Get first file and symbol
        file_path = context_pack.files[0]
        symbol = context_pack.symbols[0] if context_pack.symbols else None
        
        if symbol and "::" in symbol:
            file_part, func_part = symbol.split("::", 1)
            return {
                "file": file_path,
                "function": func_part,
            }
        
        return {"file": file_path, "function": None}
    
    def _generate_imports(self, context_pack: ContextPack) -> str:
        """Generate import statements"""
        imports = []
        
        # Add standard imports
        imports.append("import pytest")
        
        # Try to extract imports from files
        for file_path in context_pack.files[:3]:
            if file_path.endswith(".py"):
                # Extract module path
                module_path = file_path.replace("/", ".").replace(".py", "")
                imports.append(f"from {module_path} import *  # Auto-generated")
                break
        
        return "\n".join(imports)
    
    def _generate_test_setup(
        self, hypothesis: Hypothesis, context_pack: ContextPack, indent: int = 8
    ) -> str:
        """Generate test setup code"""
        indent_str = " " * indent
        
        setup_code = []
        
        if hypothesis.id == "H2":  # Null input
            setup_code.append(f"{indent_str}# Setup: Prepare null/empty inputs")
            setup_code.append(f"{indent_str}null_input = None")
            setup_code.append(f"{indent_str}empty_dict = {{}}")
        
        elif hypothesis.id == "H5":  # Config missing
            setup_code.append(f"{indent_str}# Setup: Remove required config")
            setup_code.append(f"{indent_str}import os")
            setup_code.append(f"{indent_str}original_env = os.environ.get('REQUIRED_VAR', None)")
            setup_code.append(f"{indent_str}if 'REQUIRED_VAR' in os.environ:")
            setup_code.append(f"{indent_str}    del os.environ['REQUIRED_VAR']")
        
        elif hypothesis.id == "H1":  # Regression
            setup_code.append(f"{indent_str}# Setup: Use code from recent changes")
            setup_code.append(f"{indent_str}# This should trigger the regression")
        
        if not setup_code:
            setup_code.append(f"{indent_str}# Setup based on hypothesis {hypothesis.id}")
        
        return "\n".join(setup_code)
    
    def _generate_test_execution(
        self,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
        test_target: Optional[Dict[str, str]] = None,
        indent: int = 8,
    ) -> str:
        """Generate test execution code"""
        indent_str = " " * indent
        
        if test_target and test_target.get("function"):
            func_name = test_target["function"]
            return f"{indent_str}# Execute: {func_name}()\n{indent_str}result = {func_name}()"
        
        return f"{indent_str}# Execute code that triggers the error"
    
    def _generate_error_trigger(
        self,
        hypothesis: Hypothesis,
        context_pack: ContextPack,
        test_target: Optional[Dict[str, str]] = None,
        indent: int = 12,
    ) -> str:
        """Generate code that triggers the error"""
        indent_str = " " * indent
        
        if test_target and test_target.get("function"):
            func_name = test_target["function"]
            
            if hypothesis.id == "H2":  # Null input
                return f"{indent_str}{func_name}(None)"
            elif hypothesis.id == "H5":  # Config
                return f"{indent_str}{func_name}()"
            else:
                return f"{indent_str}{func_name}()"
        
        return f"{indent_str}# Call that triggers error"
    
    def _extract_error_keywords(self, incident: IncidentEnvelope) -> list:
        """Extract keywords from error message"""
        stacktrace_lower = incident.stacktrace.lower()
        keywords = []
        
        error_types = [
            "keyerror", "attributeerror", "typeerror", "valueerror",
            "importerror", "modulenotfounderror", "indexerror",
        ]
        
        for error_type in error_types:
            if error_type in stacktrace_lower:
                keywords.append(error_type)
        
        # Add common error words
        if "none" in stacktrace_lower:
            keywords.append("none")
        if "null" in stacktrace_lower:
            keywords.append("null")
        
        return keywords if keywords else ["exception", "error"]
    
    def _format_request_context(self, request_context: Dict[str, Any]) -> str:
        """Format request context for test"""
        # Redact sensitive data
        safe_context = {}
        for key, value in request_context.items():
            if any(sensitive in key.lower() for sensitive in ["password", "token", "secret", "key"]):
                safe_context[key] = "[REDACTED]"
            else:
                safe_context[key] = value
        
        import json
        return json.dumps(safe_context, indent=2)
