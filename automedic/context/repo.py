"""
Repository operations and checkout
"""
import os
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging

try:
    from git import Repo, Commit
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False

logger = logging.getLogger(__name__)


class RepositoryManager:
    """Manages repository checkout and operations"""
    
    def __init__(self, repo_url: str, work_dir: Optional[str] = None):
        self.repo_url = repo_url
        self.work_dir = work_dir or tempfile.mkdtemp(prefix="automedic_")
        self.repo: Optional[Repo] = None
        self.checkout_path: Optional[Path] = None
        
        if not GIT_AVAILABLE:
            logger.warning("GitPython not available. Repository operations will be limited.")
    
    def checkout(self, commit_sha: Optional[str] = None, branch: Optional[str] = None) -> Path:
        """
        Checkout repository at specific commit or branch
        
        Args:
            commit_sha: Specific commit SHA to checkout
            branch: Branch name to checkout (defaults to main/master)
            
        Returns:
            Path to checked out repository
        """
        if not GIT_AVAILABLE:
            raise RuntimeError("GitPython is required for repository operations")
        
        checkout_dir = Path(self.work_dir) / "repo"
        checkout_dir.mkdir(parents=True, exist_ok=True)
        
        # Clone or update repository
        if checkout_dir.exists() and (checkout_dir / ".git").exists():
            logger.info(f"Updating existing repository at {checkout_dir}")
            self.repo = Repo(checkout_dir)
            self.repo.remote().pull()
        else:
            logger.info(f"Cloning repository {self.repo_url} to {checkout_dir}")
            self.repo = Repo.clone_from(self.repo_url, checkout_dir)
        
        # Checkout specific commit or branch
        if commit_sha:
            logger.info(f"Checking out commit {commit_sha}")
            self.repo.git.checkout(commit_sha)
        elif branch:
            logger.info(f"Checking out branch {branch}")
            self.repo.git.checkout(branch)
        else:
            # Default to main or master
            try:
                self.repo.git.checkout("main")
            except:
                self.repo.git.checkout("master")
        
        self.checkout_path = checkout_dir
        return checkout_dir
    
    def get_recent_diffs(self, num_commits: int = 20) -> List[Dict[str, Any]]:
        """
        Get recent commit diffs
        
        Args:
            num_commits: Number of recent commits to analyze
            
        Returns:
            List of diff information
        """
        if not self.repo:
            raise RuntimeError("Repository not checked out")
        
        diffs = []
        commits = list(self.repo.iter_commits(max_count=num_commits))
        
        for commit in commits:
            diff_info = {
                "sha": commit.hexsha,
                "message": commit.message.strip(),
                "author": commit.author.name,
                "date": commit.committed_datetime.isoformat(),
                "files": [],
            }
            
            # Get changed files
            if commit.parents:
                parent = commit.parents[0]
                diff = parent.diff(commit)
                for item in diff:
                    diff_info["files"].append({
                        "path": item.a_path if item.a_path else item.b_path,
                        "change_type": item.change_type,  # A, M, D, R, etc.
                    })
            
            diffs.append(diff_info)
        
        return diffs
    
    def get_codeowners(self) -> Dict[str, List[str]]:
        """
        Parse CODEOWNERS file if it exists
        
        Returns:
            Dictionary mapping file patterns to owners
        """
        if not self.checkout_path:
            return {}
        
        codeowners_path = self.checkout_path / "CODEOWNERS"
        if not codeowners_path.exists():
            # Try common locations
            for path in [".github/CODEOWNERS", "docs/CODEOWNERS", ".gitlab/CODEOWNERS"]:
                alt_path = self.checkout_path / path
                if alt_path.exists():
                    codeowners_path = alt_path
                    break
        
        if not codeowners_path.exists():
            return {}
        
        owners_map = {}
        with open(codeowners_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    pattern = parts[0]
                    owners = parts[1:]
                    owners_map[pattern] = owners
        
        return owners_map
    
    def get_dependency_manifests(self) -> Dict[str, Path]:
        """
        Find dependency manifest files
        
        Returns:
            Dictionary mapping manifest type to file path
        """
        if not self.checkout_path:
            return {}
        
        manifests = {}
        manifest_patterns = {
            "package.json": "npm",
            "package-lock.json": "npm",
            "requirements.txt": "pip",
            "Pipfile": "pipenv",
            "poetry.lock": "poetry",
            "go.mod": "go",
            "Cargo.toml": "rust",
            "pom.xml": "maven",
            "build.gradle": "gradle",
            "Gemfile": "ruby",
            "composer.json": "php",
        }
        
        for filename, package_manager in manifest_patterns.items():
            file_path = self.checkout_path / filename
            if file_path.exists():
                manifests[package_manager] = file_path
        
        return manifests
    
    def get_config_templates(self) -> List[Path]:
        """
        Find configuration template files
        
        Returns:
            List of config template file paths
        """
        if not self.checkout_path:
            return []
        
        config_files = []
        config_patterns = [
            "*.yaml", "*.yml", "*.json",
            "*.env.example", "*.env.template",
            "config/*.yaml", "config/*.yml",
            "helm/**/*.yaml", "k8s/**/*.yaml",
        ]
        
        for pattern in config_patterns:
            if "**" in pattern:
                # Recursive pattern
                base, rest = pattern.split("**", 1)
                for path in self.checkout_path.rglob(rest.lstrip("/")):
                    if path.is_file():
                        config_files.append(path)
            else:
                # Simple pattern
                for path in self.checkout_path.glob(pattern):
                    if path.is_file():
                        config_files.append(path)
        
        return list(set(config_files))  # Remove duplicates
    
    def get_file_content(self, file_path: str) -> Optional[str]:
        """
        Get content of a file from the repository
        
        Args:
            file_path: Relative path to file
            
        Returns:
            File content or None if not found
        """
        if not self.checkout_path:
            return None
        
        full_path = self.checkout_path / file_path
        if not full_path.exists() or not full_path.is_file():
            return None
        
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.warning(f"Error reading file {file_path}: {e}")
            return None
    
    def cleanup(self):
        """Clean up temporary repository"""
        import shutil
        if self.work_dir and Path(self.work_dir).exists():
            shutil.rmtree(self.work_dir, ignore_errors=True)
            logger.info(f"Cleaned up repository at {self.work_dir}")
