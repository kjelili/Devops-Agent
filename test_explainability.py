"""
Test Explainability Output Generation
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
from automedic.core.risk import RiskScorer, RiskAssessment, RecommendedAction
from automedic.explain.doc import DocumentationGenerator
from automedic.explain.video import VideoGenerator
from automedic.explain.orchestrator import ExplainabilityOrchestrator
from automedic.core.policy import RepoPolicy

try:
    from moviepy.editor import VideoFileClip
    MOVIEPY_AVAILABLE = True
except ImportError:
    MOVIEPY_AVAILABLE = False
    print("⚠️  MoviePy not available - video generation tests will be limited")


def test_documentation_generation():
    """Test documentation generation"""
    print("\n🧪 Testing Documentation Generator")
    
    generator = DocumentationGenerator()
    
    # Create test data
    incident = IncidentEnvelope(
        incident_id="test-123",
        environment="prod",
        service="api",
        severity=Severity.MEDIUM,
        stacktrace="""Traceback (most recent call last):
  File "src/processor.py", line 42, in process
    return data.value
AttributeError: 'NoneType' object has no attribute 'value'
""",
        release_version="v1.2.3",
        commit_sha="abc123def456",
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
        description="Null pointer exception in data processing - missing null check",
        confidence=0.85,
        expected_reproduction="Test should fail with null pointer",
        minimal_test="pytest tests/test_fix.py::test_null_pointer",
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
        warnings=["Minor: unused import"],
    )
    
    risk_assessment = RiskAssessment(
        risk_score=8.5,
        recommended_action=RecommendedAction.AUTO_MERGE_LOW_RISK,
        factors={},
        reasoning="Low risk score allows auto-merge",
    )
    
    # Generate documentation
    doc = generator.generate_incident_brief(
        incident=incident,
        triage_report=triage_report,
        context_pack=context_pack,
        hypothesis=hypothesis,
        patch=patch,
        repro_result=repro_result,
        verification_report=verification_report,
        risk_assessment=risk_assessment,
    )
    
    # Verify documentation structure
    assert "## Executive Summary" in doc
    assert "## Causal Chain" in doc
    assert "## Diff Highlights" in doc
    assert "## Reproduction" in doc
    assert "## Safety & Verification" in doc
    assert "test-123" in doc
    assert "Add null check" in doc
    assert "8.5" in doc
    assert "auto_merge_low_risk" in doc
    
    print("✅ Documentation generation successful")
    print(f"   Document length: {len(doc)} characters")
    print(f"   Sections: {doc.count('##')} main sections")
    
    # Save to file for inspection
    temp_file = Path(tempfile.gettempdir()) / "test_incident_brief.md"
    with open(temp_file, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"   Saved to: {temp_file}")


def test_video_generation():
    """Test video generation"""
    print("\n🧪 Testing Video Generator")
    
    temp_dir = tempfile.mkdtemp(prefix="automedic_video_test_")
    try:
        generator = VideoGenerator(output_dir=Path(temp_dir))
        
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
            diff="--- a/src/processor.py\n+++ b/src/processor.py\n@@ -1,2 +1,3 @@\n def process(data):\n+    if data is None:\n+        return None\n     return data.value\n",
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
            recommended_action=RecommendedAction.AUTO_MERGE_LOW_RISK,
            factors={},
            reasoning="Low risk",
        )
        
        # Generate video (or script if MoviePy not available)
        video_path = generator.generate_video(
            incident=incident,
            triage_report=triage_report,
            context_pack=context_pack,
            hypothesis=hypothesis,
            patch=patch,
            repro_result=repro_result,
            verification_report=verification_report,
            risk_assessment=risk_assessment,
        )
        
        if video_path:
            video_file = Path(video_path)
            if video_file.exists():
                print(f"✅ Video generation successful: {video_path}")
                print(f"   File size: {video_file.stat().st_size} bytes")
            else:
                print(f"✅ Video script generated: {video_path}")
        else:
            print("⚠️  Video generation returned None (expected if MoviePy not available)")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_explainability_orchestrator():
    """Test explainability orchestrator end-to-end"""
    print("\n🧪 Testing Explainability Orchestrator")
    
    temp_dir = tempfile.mkdtemp(prefix="automedic_explain_test_")
    try:
        orchestrator = ExplainabilityOrchestrator(output_dir=Path(temp_dir))
        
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
            diff="--- a/src/processor.py\n+++ b/src/processor.py\n@@ -1,2 +1,3 @@\n def process(data):\n+    if data is None:\n+        return None\n     return data.value\n",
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
            recommended_action=RecommendedAction.AUTO_MERGE_LOW_RISK,
            factors={},
            reasoning="Low risk",
        )
        
        # Generate artifacts
        artifacts = orchestrator.generate_explainability_artifacts(
            incident=incident,
            triage_report=triage_report,
            context_pack=context_pack,
            hypothesis=hypothesis,
            patch=patch,
            repro_result=repro_result,
            verification_report=verification_report,
            risk_assessment=risk_assessment,
        )
        
        # Verify artifacts
        assert "documentation" in artifacts
        assert "video" in artifacts
        
        if "path" in artifacts["documentation"]:
            doc_path = Path(artifacts["documentation"]["path"])
            assert doc_path.exists(), "Documentation file should exist"
            print(f"✅ Documentation artifact: {doc_path}")
            print(f"   Size: {artifacts['documentation'].get('size', 0)} bytes")
        
        if "path" in artifacts["video"]:
            video_path = artifacts["video"]["path"]
            print(f"✅ Video artifact: {video_path}")
            print(f"   Type: {artifacts['video'].get('type', 'unknown')}")
        
        print("✅ Explainability orchestrator end-to-end test successful")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Explainability Output Generation")
    print("=" * 60)
    
    if not MOVIEPY_AVAILABLE:
        print("\n⚠️  MoviePy not available - video generation will use script fallback")
        print("   Install with: pip install moviepy")
    
    try:
        test_documentation_generation()
        test_video_generation()
        test_explainability_orchestrator()
        
        print("\n" + "=" * 60)
        print("✅ All explainability tests passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
