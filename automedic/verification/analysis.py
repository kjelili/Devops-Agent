"""
Static analysis for verification
"""
import ast
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class StaticAnalyzer:
    """Performs static analysis on code"""
    
    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)
    
    def analyze_patch(self, patch: "Patch") -> Dict[str, Any]:
        """
        Analyze a patch for potential issues
        
        Args:
            patch: Patch to analyze
            
        Returns:
            Dictionary with analysis results
        """
        analysis = {
            "warnings": [],
            "errors": [],
            "complexity_change": 0,
            "security_issues": [],
        }
        
        # Parse diff to understand changes
        diff_lines = patch.diff.split("\n")
        added_lines = [l for l in diff_lines if l.startswith("+") and not l.startswith("+++")]
        removed_lines = [l for l in diff_lines if l.startswith("-") and not l.startswith("---")]
        
        # Check for common issues
        for line in added_lines:
            line_content = line[1:].strip()  # Remove '+'
            
            # Check for TODO/FIXME
            if "TODO" in line_content or "FIXME" in line_content:
                analysis["warnings"].append(f"Contains TODO/FIXME: {line_content[:50]}")
            
            # Check for print statements (debugging code)
            if line_content.strip().startswith("print("):
                analysis["warnings"].append("Contains print statement (debugging code)")
            
            # Check for commented code
            if line_content.strip().startswith("#") and len(line_content) > 10:
                # Might be commented code
                pass
        
        # Calculate complexity change (simplified)
        analysis["complexity_change"] = len(added_lines) - len(removed_lines)
        
        # Check for security issues
        security_patterns = [
            (r"eval\(", "Use of eval() - security risk"),
            (r"exec\(", "Use of exec() - security risk"),
            (r"__import__\(", "Dynamic import - potential security risk"),
            (r"subprocess\.call\([^)]*shell\s*=\s*True", "Shell injection risk"),
        ]
        
        for pattern, message in security_patterns:
            if re.search(pattern, patch.diff, re.IGNORECASE):
                analysis["security_issues"].append(message)
        
        return analysis
    
    def check_coverage_delta(
        self, file_path: str, original_content: str, modified_content: str
    ) -> Optional[float]:
        """
        Estimate coverage delta (simplified)
        
        Args:
            file_path: Path to file
            original_content: Original file content
            modified_content: Modified file content
            
        Returns:
            Estimated coverage change or None
        """
        # This is a simplified version
        # In production, would run actual coverage tools
        
        # Count function definitions
        original_funcs = len(re.findall(r"^\s*def\s+\w+", original_content, re.MULTILINE))
        modified_funcs = len(re.findall(r"^\s*def\s+\w+", modified_content, re.MULTILINE))
        
        # If more functions, coverage might increase
        if modified_funcs > original_funcs:
            return 0.1  # Small positive delta
        elif modified_funcs < original_funcs:
            return -0.05  # Small negative delta
        
        return 0.0
    
    def validate_syntax(self, file_path: str, content: str) -> Tuple[bool, Optional[str]]:
        """
        Validate Python syntax
        
        Args:
            file_path: Path to file
            content: File content
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not file_path.endswith(".py"):
            return True, None
        
        try:
            ast.parse(content, filename=file_path)
            return True, None
        except SyntaxError as e:
            return False, f"Syntax error: {e.msg} at line {e.lineno}"
