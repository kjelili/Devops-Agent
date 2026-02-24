"""
Test PR Creation and Automation
"""
import sys
import os
import tempfile
import shutil
from pathlib import Path

# Configure encoding for Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime
from automedic.core.incident import (
    IncidentEnvelope,
    Severity,
    IncidentCategory,
    TriageReport,
    ContextPack,
    Hypothesis,
    HypothesisSet,
    Patch,
    PatchSet,
    VerificationReport,
    ReproResult,
)
from automedic.core.policy import RepoPolicy
from automedic.core.risk import RiskScorer, RiskAssessment, RecommendedAction
from automedic.pr.creator import PRCreator
from automedic.pr.orchestrator import PROrchestrator

try:
    from git import Repo
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False
    print("⚠️  GitPython not available - skipping Git-related tests")


def test_pr_creator_branch_creation():
    """Test branch creation"""
    if not GIT_AVAILABLE:
        print("⏭️  Skipping branch creation test (GitPython not available)")
        return
    
    print("\n🧪 Testing PR Creator - Branch Creation")
    
    # Create a temporary git repository
    temp_dir = tempfile.mkdtemp(prefix="automedic_test_")
    try:
        repo_path = Path(temp_dir) / "test_repo"
        repo_path.mkdir()
        
        # Initialize git repo
        repo = Repo.init(repo_path)
        
        # Create initial file and commit
        (repo_path / "README.md").write_text("# Test Repo\n")
        repo.index.add(["README.md"])
        repo.index.commit("Initial commit")
        
        # Create main branch
        repo.git.checkout("-b", "main")
        
        # Create policy
        policy = RepoPolicy(
            repo_url="file://" + str(repo_path),
            base_branch="main",
            branch_prefix="autofix",
        )
        
        # Create PR creator
        creator = PRCreator(policy, repo_path)
        
        # Create branch
        branch_name = creator.create_branch("test-incident-123", "test-fix")
        
        assert branch_name == "autofix/incident-test-incident-123-test-fix"
        assert repo.active_branch.name == branch_name
        print("✅ Branch creation successful")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_pr_creator_patch_application():
    """Test patch application"""
    if not GIT_AVAILABLE:
        print("⏭️  Skipping patch application test (GitPython not available)")
        return
    
    print("\n🧪 Testing PR Creator - Patch Application")
    
    temp_dir = tempfile.mkdtemp(prefix="automedic_test_")
    try:
        repo_path = Path(temp_dir) / "test_repo"
        repo_path.mkdir()
        
        # Initialize git repo
        repo = Repo.init(repo_path)
        
        # Create initial file
        test_file = repo_path / "test.py"
        test_file.write_text("def hello():\n    return 'world'\n")
        
        repo.index.add(["test.py"])
        repo.index.commit("Initial commit")
        repo.git.checkout("-b", "main")
        
        # Create policy
        policy = RepoPolicy(
            repo_url="file://" + str(repo_path),
            base_branch="main",
        )
        
        # Create PR creator
        creator = PRCreator(policy, repo_path)
        
        # Create patch
        patch = Patch(
            id="patch-1",
            file_path="test.py",
            diff="""--- a/test.py
+++ b/test.py
@@ -1,2 +1,2 @@
 def hello():
-    return 'world'
+    return 'hello world'
""",
            description="Update hello function",
            confidence=0.9,
            risk_score=5.0,
        )
        
        # Apply patch
        result = creator.apply_patch(patch)
        assert result, "Patch application should succeed"
        
        # Verify patch was applied
        content = test_file.read_text()
        assert "return 'hello world'" in content
        print("✅ Patch application successful")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_pr_creator_commit():
    """Test commit creation"""
    if not GIT_AVAILABLE:
        print("⏭️  Skipping commit test (GitPython not available)")
        return
    
    print("\n🧪 Testing PR Creator - Commit Creation")
    
    temp_dir = tempfile.mkdtemp(prefix="automedic_test_")
    try:
        repo_path = Path(temp_dir) / "test_repo"
        repo_path.mkdir()
        
        # Initialize git repo
        repo = Repo.init(repo_path)
        
        # Create initial file
        test_file = repo_path / "test.py"
        test_file.write_text("def hello():\n    return 'world'\n")
        
        repo.index.add(["test.py"])
        repo.index.commit("Initial commit")
        repo.git.checkout("-b", "main")
        
        # Create policy
        policy = RepoPolicy(
            repo_url="file://" + str(repo_path),
            base_branch="main",
        )
        
        # Create PR creator
        creator = PRCreator(policy, repo_path)
        
        # Create branch
        creator.create_branch("test-incident-123")
        
        # Create patch
        patch = Patch(
            id="patch-1",
            file_path="test.py",
            diff="""--- a/test.py
+++ b/test.py
@@ -1,2 +1,2 @@
 def hello():
-    return 'world'
+    return 'hello world'
""",
            description="Update hello function",
            confidence=0.9,
            risk_score=5.0,
        )
        
        # Apply patch
        creator.apply_patch(patch)
        
        # Commit
        commit_sha = creator.commit_changes(patch)
        
        assert commit_sha is not None
        assert len(commit_sha) == 40  # Full SHA
        print(f"✅ Commit creation successful: {commit_sha[:8]}")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_pr_body_generation():
    """Test PR body generation"""
    if not GIT_AVAILABLE:
        print("⏭️  Skipping PR body generation test (GitPython not available)")
        return
    
    print("\n🧪 Testing PR Creator - PR Body Generation")
    
    temp_dir = tempfile.mkdtemp(prefix="automedic_test_")
    try:
        repo_path = Path(temp_dir) / "test_repo"
        repo_path.mkdir()
        
        # Initialize git repo
        repo = Repo.init(repo_path)
        (repo_path / "README.md").write_text("# Test\n")
        repo.index.add(["README.md"])
        repo.index.commit("Initial commit")
        repo.git.checkout("-b", "main")
        
        # Create policy
        policy = RepoPolicy(repo_url="file://" + str(repo_path))
        
        # Create PR creator
        creator = PRCreator(policy, repo_path)
        
        # Create test data
        incident = IncidentEnvelope(
            incident_id="test-123",
            environment="prod",
            service="api",
            severity=Severity.MEDIUM,
            stacktrace="Traceback (most recent call last):\n  File 'test.py', line 1\n    error",
        )
        
        triage_report = TriageReport(
            category=IncidentCategory.REGRESSION,
            confidence=0.8,
            allowed_mode="auto_fix",
            risk_score=15.0,
        )
        
        context_pack = ContextPack()
        
        hypothesis = Hypothesis(
            id="hyp-1",
            description="Null pointer exception in data processing",
            confidence=0.85,
            expected_reproduction="Test should fail with null pointer",
            minimal_test="pytest tests/test_fix.py::test_null_pointer",
            candidate_fix_pattern="Add null check",
            cost=5,
        )
        
        patch = Patch(
            id="patch-1",
            file_path="src/processor.py",
            diff="--- a/src/processor.py\n+++ b/src/processor.py\n@@ -1,2 +1,3 @@\n def process(data):\n+    if data is None:\n+        return None\n     return data.value\n",
            description="Add null check to prevent null pointer exception",
            confidence=0.9,
            risk_score=8.5,
        )
        
        repro_result = ReproResult(
            reproduced=True,
            failing_test="tests/test_fix.py",
            error_message="AttributeError: 'NoneType' object has no attribute 'value'",
        )
        
        verification_report = VerificationReport(
            passed=True,
            test_matrix={"unit": True, "integration": True},
            coverage_delta=0.02,
        )
        
        risk_assessment = RiskAssessment(
            risk_score=8.5,
            recommended_action=RecommendedAction(action="auto_merge_low_risk", reasoning="Low risk"),
            factors={},
            reasoning="Low risk score allows auto-merge",
        )
        
        # Generate PR body
        pr_body = creator.generate_pr_body(
            incident=incident,
            triage_report=triage_report,
            context_pack=context_pack,
            hypothesis=hypothesis,
            patch=patch,
            repro_result=repro_result,
            verification_report=verification_report,
            risk_assessment=risk_assessment,
        )
        
        # Verify PR body contains expected sections
        assert "## Summary" in pr_body
        assert "## How to Reproduce" in pr_body
        assert "## Root Cause" in pr_body
        assert "## Fix Explanation" in pr_body
        assert "## Verification Results" in pr_body
        assert "## Risk Assessment" in pr_body
        assert "test-123" in pr_body
        assert "Add null check" in pr_body
        assert "8.5/100" in pr_body
        
        print("✅ PR body generation successful")
        print(f"   Body length: {len(pr_body)} characters")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_pr_orchestrator():
    """Test PR orchestrator end-to-end"""
    if not GIT_AVAILABLE:
        print("⏭️  Skipping PR orchestrator test (GitPython not available)")
        return
    
    print("\n🧪 Testing PR Orchestrator - End-to-End")
    
    temp_dir = tempfile.mkdtemp(prefix="automedic_test_")
    try:
        repo_path = Path(temp_dir) / "test_repo"
        repo_path.mkdir()
        
        # Initialize git repo
        repo = Repo.init(repo_path)
        
        # Create initial file
        test_file = repo_path / "src" / "processor.py"
        test_file.parent.mkdir()
        test_file.write_text("def process(data):\n    return data.value\n")
        
        repo.index.add(["src/processor.py"])
        repo.index.commit("Initial commit")
        repo.git.checkout("-b", "main")
        
        # Create policy
        policy = RepoPolicy(
            repo_url="file://" + str(repo_path),
            base_branch="main",
        )
        
        # Create test data
        incident = IncidentEnvelope(
            incident_id="test-123",
            environment="prod",
            service="api",
            severity=Severity.MEDIUM,
            stacktrace="Traceback...",
        )
        
        triage_report = TriageReport(
            category=IncidentCategory.REGRESSION,
            confidence=0.8,
            allowed_mode="auto_fix",
            risk_score=15.0,
        )
        
        context_pack = ContextPack()
        
        hypothesis = Hypothesis(
            id="hyp-1",
            description="Null pointer exception",
            confidence=0.85,
            expected_reproduction="Test fails",
            minimal_test="pytest tests/test_fix.py",
            candidate_fix_pattern="Add null check",
            cost=5,
        )
        
        patch = Patch(
            id="patch-1",
            file_path="src/processor.py",
            diff="""--- a/src/processor.py
+++ b/src/processor.py
@@ -1,2 +1,3 @@
 def process(data):
+    if data is None:
+        return None
     return data.value
""",
            description="Add null check",
            confidence=0.9,
            risk_score=8.5,
        )
        
        repro_result = ReproResult(
            reproduced=True,
            failing_test="tests/test_fix.py",
        )
        
        verification_report = VerificationReport(
            passed=True,
            test_matrix={"unit": True},
        )
        
        risk_assessment = RiskAssessment(
            risk_score=8.5,
            recommended_action=RecommendedAction(action="auto_merge_low_risk", reasoning="Low risk"),
            factors={},
            reasoning="Low risk",
        )
        
        # Create PR orchestrator
        pr_orchestrator = PROrchestrator(policy, repo_path)
        
        # Create PR
        pr_info = pr_orchestrator.create_pr(
            incident=incident,
            triage_report=triage_report,
            context_pack=context_pack,
            hypothesis=hypothesis,
            patch=patch,
            repro_result=repro_result,
            verification_report=verification_report,
            risk_assessment=risk_assessment,
        )
        
        # Verify PR info
        assert "branch" in pr_info
        assert "commit" in pr_info
        assert "title" in pr_info
        assert "body" in pr_info
        assert "reviewers" in pr_info
        assert "draft" in pr_info
        
        assert pr_info["branch"].startswith("autofix/incident-test-123")
        assert len(pr_info["commit"]) == 40
        assert "Auto-fix:" in pr_info["title"]
        assert len(pr_info["body"]) > 500  # Should be substantial
        assert isinstance(pr_info["reviewers"], list)
        assert pr_info["draft"] == False  # Low risk should not be draft
        
        print("✅ PR orchestrator end-to-end test successful")
        print(f"   Branch: {pr_info['branch']}")
        print(f"   Commit: {pr_info['commit'][:8]}")
        print(f"   Title: {pr_info['title']}")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing PR Creation & Automation")
    print("=" * 60)
    
    if not GIT_AVAILABLE:
        print("\n⚠️  GitPython not available - some tests will be skipped")
        print("   Install with: pip install GitPython")
    
    try:
        test_pr_creator_branch_creation()
        test_pr_creator_patch_application()
        test_pr_creator_commit()
        test_pr_body_generation()
        test_pr_orchestrator()
        
        print("\n" + "=" * 60)
        print("✅ All PR creation tests passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
