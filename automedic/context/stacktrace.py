"""
Stack trace analysis and mapping
"""
import re
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class StackFrame:
    """Represents a single stack frame"""
    
    def __init__(
        self,
        file_path: Optional[str] = None,
        line_number: Optional[int] = None,
        function_name: Optional[str] = None,
        code: Optional[str] = None,
    ):
        self.file_path = file_path
        self.line_number = line_number
        self.function_name = function_name
        self.code = code
    
    def __repr__(self):
        return f"StackFrame({self.file_path}:{self.line_number} in {self.function_name})"


class StackTraceParser:
    """Parses and analyzes stack traces"""
    
    # Common stack trace patterns
    PYTHON_PATTERN = re.compile(
        r'File\s+"([^"]+)",\s+line\s+(\d+),\s+in\s+(\w+)'
    )
    JAVASCRIPT_PATTERN = re.compile(
        r'at\s+(?:([^\s]+)\s+\()?([^:]+):(\d+):(\d+)'
    )
    JAVA_PATTERN = re.compile(
        r'at\s+([\w.$]+)\(([^:]+):(\d+)\)'
    )
    GO_PATTERN = re.compile(
        r'([^:]+):(\d+)\s+(?:0x[0-9a-f]+\s+)?([\w.]+)'
    )
    
    def parse(self, stacktrace: str, language: Optional[str] = None) -> List[StackFrame]:
        """
        Parse stack trace into frames
        
        Args:
            stacktrace: Raw stack trace string
            language: Programming language hint (python, javascript, java, go)
            
        Returns:
            List of StackFrame objects
        """
        frames = []
        
        # Auto-detect language if not provided
        if not language:
            language = self._detect_language(stacktrace)
        
        # Parse based on language
        if language == "python":
            frames = self._parse_python(stacktrace)
        elif language in ["javascript", "typescript", "node"]:
            frames = self._parse_javascript(stacktrace)
        elif language == "java":
            frames = self._parse_java(stacktrace)
        elif language == "go":
            frames = self._parse_go(stacktrace)
        else:
            # Try all patterns
            frames = self._parse_python(stacktrace)
            if not frames:
                frames = self._parse_javascript(stacktrace)
            if not frames:
                frames = self._parse_java(stacktrace)
            if not frames:
                frames = self._parse_go(stacktrace)
        
        return frames
    
    def _detect_language(self, stacktrace: str) -> str:
        """Detect programming language from stack trace"""
        if "File \"" in stacktrace or "Traceback" in stacktrace:
            return "python"
        elif "at " in stacktrace and (".js:" in stacktrace or ".ts:" in stacktrace):
            return "javascript"
        elif "at " in stacktrace and ".java:" in stacktrace:
            return "java"
        elif re.search(r'\.go:\d+', stacktrace):
            return "go"
        return "unknown"
    
    def _parse_python(self, stacktrace: str) -> List[StackFrame]:
        """Parse Python stack trace"""
        frames = []
        for match in self.PYTHON_PATTERN.finditer(stacktrace):
            file_path = match.group(1)
            line_number = int(match.group(2))
            function_name = match.group(3)
            frames.append(StackFrame(
                file_path=file_path,
                line_number=line_number,
                function_name=function_name,
            ))
        return frames
    
    def _parse_javascript(self, stacktrace: str) -> List[StackFrame]:
        """Parse JavaScript/TypeScript stack trace"""
        frames = []
        for match in self.JAVASCRIPT_PATTERN.finditer(stacktrace):
            function_name = match.group(1)
            file_path = match.group(2)
            line_number = int(match.group(3)) if match.group(3) else None
            frames.append(StackFrame(
                file_path=file_path,
                line_number=line_number,
                function_name=function_name,
            ))
        return frames
    
    def _parse_java(self, stacktrace: str) -> List[StackFrame]:
        """Parse Java stack trace"""
        frames = []
        for match in self.JAVA_PATTERN.finditer(stacktrace):
            function_name = match.group(1)
            file_path = match.group(2)
            line_number = int(match.group(3))
            frames.append(StackFrame(
                file_path=file_path,
                line_number=line_number,
                function_name=function_name,
            ))
        return frames
    
    def _parse_go(self, stacktrace: str) -> List[StackFrame]:
        """Parse Go stack trace"""
        frames = []
        for match in self.GO_PATTERN.finditer(stacktrace):
            file_path = match.group(1)
            line_number = int(match.group(2))
            function_name = match.group(3)
            frames.append(StackFrame(
                file_path=file_path,
                line_number=line_number,
                function_name=function_name,
            ))
        return frames
    
    def find_origin_frame(self, frames: List[StackFrame], repo_path: Optional[Path] = None) -> Optional[StackFrame]:
        """
        Find the origin frame (first application frame, not library/framework)
        
        Args:
            frames: List of stack frames
            repo_path: Repository root path for filtering
            
        Returns:
            Origin frame or None
        """
        # Common library/framework paths to skip
        skip_patterns = [
            "/lib/", "/site-packages/", "/node_modules/",
            "/vendor/", "/.venv/", "/venv/",
            "stdlib", "built-in", "<builtin>",
        ]
        
        for frame in frames:
            if not frame.file_path:
                continue
            
            # Skip library frames
            if any(pattern in frame.file_path for pattern in skip_patterns):
                continue
            
            # If repo_path provided, check if frame is in repo
            if repo_path:
                try:
                    frame_path = Path(frame.file_path)
                    if frame_path.is_absolute() and repo_path in frame_path.parents:
                        return frame
                    elif not frame_path.is_absolute():
                        # Relative path, assume it's in repo
                        return frame
                except:
                    pass
            else:
                # No repo path, return first non-library frame
                return frame
        
        # Fallback to first frame
        return frames[0] if frames else None
    
    def find_suspicious_diffs(
        self, frames: List[StackFrame], recent_diffs: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Find frames that overlap with recently changed files
        
        Args:
            frames: List of stack frames
            recent_diffs: List of recent commit diffs
            
        Returns:
            List of suspicious overlaps
        """
        suspicious = []
        
        # Build set of recently changed files
        changed_files = set()
        for diff in recent_diffs:
            for file_info in diff.get("files", []):
                changed_files.add(file_info["path"])
        
        # Check each frame
        for frame in frames:
            if not frame.file_path:
                continue
            
            # Normalize path for comparison
            frame_path = Path(frame.file_path).as_posix()
            
            # Check if frame file was recently changed
            for changed_file in changed_files:
                if frame_path.endswith(changed_file) or changed_file in frame_path:
                    suspicious.append({
                        "frame": frame,
                        "changed_file": changed_file,
                        "recent_commits": [
                            d["sha"] for d in recent_diffs
                            if any(f["path"] == changed_file for f in d.get("files", []))
                        ],
                    })
        
        return suspicious
