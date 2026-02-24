"""
Code slice extraction
"""
import ast
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Set
import logging

logger = logging.getLogger(__name__)


class CodeSliceExtractor:
    """Extracts relevant code slices for analysis"""
    
    def __init__(self, repo_path: Path):
        self.repo_path = repo_path
    
    def extract_slice(
        self,
        file_path: str,
        line_number: int,
        context_lines: int = 10,
    ) -> Dict[str, Any]:
        """
        Extract code slice around a specific line
        
        Args:
            file_path: Path to file (relative to repo)
            line_number: Line number of interest
            context_lines: Number of lines of context before/after
            
        Returns:
            Dictionary with code slice information
        """
        full_path = self.repo_path / file_path
        if not full_path.exists():
            return {}
        
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except Exception as e:
            logger.warning(f"Error reading file {file_path}: {e}")
            return {}
        
        # Extract context around line
        start_line = max(0, line_number - context_lines - 1)
        end_line = min(len(lines), line_number + context_lines)
        
        slice_lines = lines[start_line:end_line]
        slice_code = "".join(slice_lines)
        
        return {
            "file_path": file_path,
            "line_number": line_number,
            "start_line": start_line + 1,  # 1-indexed
            "end_line": end_line,
            "code": slice_code,
            "lines": slice_lines,
        }
    
    def extract_function(self, file_path: str, line_number: int) -> Optional[Dict[str, Any]]:
        """
        Extract the function containing a specific line
        
        Args:
            file_path: Path to file
            line_number: Line number within function
            
        Returns:
            Function information or None
        """
        full_path = self.repo_path / file_path
        if not full_path.exists():
            return None
        
        # Try to parse as Python AST
        if file_path.endswith(".py"):
            return self._extract_python_function(full_path, line_number)
        
        # Fallback to line-based extraction
        return self._extract_function_by_lines(full_path, line_number)
    
    def _extract_python_function(self, file_path: Path, line_number: int) -> Optional[Dict[str, Any]]:
        """Extract Python function using AST"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                tree = ast.parse(content, filename=str(file_path))
        except Exception as e:
            logger.warning(f"Error parsing Python file {file_path}: {e}")
            return None
        
        # Find function containing the line
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.lineno <= line_number <= (node.end_lineno or node.lineno):
                    # Found the function
                    with open(file_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                    
                    func_start = node.lineno - 1
                    func_end = (node.end_lineno or len(lines)) - 1
                    func_code = "".join(lines[func_start:func_end + 1])
                    
                    # Extract dependencies (calls, attributes)
                    dependencies = self._extract_python_dependencies(node)
                    
                    return {
                        "name": node.name,
                        "file_path": str(file_path.relative_to(self.repo_path)),
                        "start_line": node.lineno,
                        "end_line": node.end_lineno or node.lineno,
                        "code": func_code,
                        "dependencies": dependencies,
                        "is_async": isinstance(node, ast.AsyncFunctionDef),
                    }
        
        return None
    
    def _extract_python_dependencies(self, node: ast.AST) -> List[str]:
        """Extract function dependencies from AST"""
        dependencies = []
        
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                if isinstance(child.func, ast.Name):
                    dependencies.append(child.func.id)
                elif isinstance(child.func, ast.Attribute):
                    dependencies.append(child.func.attr)
            elif isinstance(child, ast.Attribute):
                dependencies.append(child.attr)
        
        return list(set(dependencies))  # Remove duplicates
    
    def _extract_function_by_lines(self, file_path: Path, line_number: int) -> Optional[Dict[str, Any]]:
        """Fallback: extract function by analyzing lines"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except Exception as e:
            logger.warning(f"Error reading file {file_path}: {e}")
            return None
        
        # Find function start (look for function definition patterns)
        start_line = line_number - 1
        for i in range(line_number - 1, -1, -1):
            line = lines[i].strip()
            # Common function definition patterns
            if any(pattern in line for pattern in ["def ", "function ", "func ", "fn ", "public ", "private "]):
                start_line = i
                break
        
        # Find function end (look for closing brace or next function)
        end_line = len(lines) - 1
        brace_count = 0
        for i in range(start_line, len(lines)):
            line = lines[i]
            brace_count += line.count("{") - line.count("}")
            if brace_count == 0 and i > start_line:
                # Check if next function starts
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if any(pattern in next_line for pattern in ["def ", "function ", "func ", "fn ", "public ", "private "]):
                        end_line = i
                        break
                else:
                    end_line = i
                    break
        
        func_code = "".join(lines[start_line:end_line + 1])
        
        # Try to extract function name
        func_name = "unknown"
        first_line = lines[start_line].strip()
        for pattern in ["def ", "function ", "func ", "fn "]:
            if pattern in first_line:
                parts = first_line.split(pattern, 1)
                if len(parts) > 1:
                    func_name = parts[1].split("(")[0].strip()
                    break
        
        return {
            "name": func_name,
            "file_path": str(file_path.relative_to(self.repo_path)),
            "start_line": start_line + 1,
            "end_line": end_line + 1,
            "code": func_code,
            "dependencies": [],  # Can't extract without parsing
        }
    
    def find_nearby_tests(self, file_path: str) -> List[str]:
        """
        Find test files related to a source file
        
        Args:
            file_path: Path to source file
            
        Returns:
            List of test file paths
        """
        test_files = []
        file_stem = Path(file_path).stem
        
        # Common test file patterns
        test_patterns = [
            f"test_{file_stem}.py",
            f"{file_stem}_test.py",
            f"test_{file_stem}.js",
            f"{file_stem}.test.js",
            f"Test{file_stem.capitalize()}.java",
            f"{file_stem}Test.java",
        ]
        
        # Search in common test directories
        test_dirs = ["tests", "test", "__tests__", "spec", "tests/unit", "tests/integration"]
        
        for test_dir in test_dirs:
            test_dir_path = self.repo_path / test_dir
            if test_dir_path.exists():
                for pattern in test_patterns:
                    test_file = test_dir_path / pattern
                    if test_file.exists():
                        test_files.append(str(test_file.relative_to(self.repo_path)))
        
        return test_files
    
    def extract_imports(self, file_path: str) -> List[str]:
        """
        Extract imports from a file
        
        Args:
            file_path: Path to file
            
        Returns:
            List of imported modules/symbols
        """
        full_path = self.repo_path / file_path
        if not full_path.exists():
            return []
        
        if file_path.endswith(".py"):
            return self._extract_python_imports(full_path)
        
        # For other languages, use simple regex
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                content = f.read()
        except:
            return []
        
        imports = []
        # Common import patterns
        import_patterns = [
            r'import\s+([^\s;]+)',
            r'from\s+([^\s]+)\s+import',
            r'require\(["\']([^"\']+)["\']\)',
            r'import\s+.*\s+from\s+["\']([^"\']+)["\']',
        ]
        
        for pattern in import_patterns:
            matches = re.findall(pattern, content)
            imports.extend(matches)
        
        return list(set(imports))
    
    def _extract_python_imports(self, file_path: Path) -> List[str]:
        """Extract Python imports using AST"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=str(file_path))
        except:
            return []
        
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.append(node.module)
        
        return imports
