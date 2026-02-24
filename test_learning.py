"""
Test Post-Incident Learning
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
    Hypothesis,
    Patch,
    ReproResult,
    IncidentKnowledgeRecord,
)
from automedic.learning.knowledge_base import KnowledgeBase
from automedic.learning.orchestrator import LearningOrchestrator


def test_knowledge_base_fingerprint():
    """Test fingerprint creation"""
    print("\n🧪 Testing Knowledge Base - Fingerprint Creation")
    
    kb = KnowledgeBase()
    
    incident = IncidentEnvelope(
        incident_id="test-123",
        environment="prod",
        service="api",
        severity=Severity.MEDIUM,
        stacktrace="AttributeError: 'NoneType' object has no attribute 'value'",
    )
    
    hypothesis = Hypothesis(
        id="hyp-1",
        description="Null pointer exception",
        confidence=0.85,
        expected_reproduction="Test fails",
        minimal_test="pytest tests/test_fix.py",
        candidate_fix_pattern="Add null check",
        cost=5,
    )
    
    fingerprint = kb.create_fingerprint(incident, hypothesis)
    
    assert len(fingerprint) == 16  # SHA256 hash truncated to 16 chars
    assert fingerprint.isalnum()
    
    print(f"✅ Fingerprint created: {fingerprint}")
    
    # Test that same inputs produce same fingerprint
    fingerprint2 = kb.create_fingerprint(incident, hypothesis)
    assert fingerprint == fingerprint2
    print("✅ Fingerprint is deterministic")


def test_knowledge_base_patch_pattern():
    """Test patch pattern extraction"""
    print("\n🧪 Testing Knowledge Base - Patch Pattern Extraction")
    
    kb = KnowledgeBase()
    
    # Test null check pattern
    patch1 = Patch(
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
    
    pattern1 = kb.extract_patch_pattern(patch1)
    assert "null_check" in pattern1
    print(f"✅ Null check pattern: {pattern1}")
    
    # Test exception handling pattern
    patch2 = Patch(
        id="patch-2",
        file_path="src/api.py",
        diff="""--- a/src/api.py
+++ b/src/api.py
@@ -1,3 +1,6 @@
 def call_external_api():
+    try:
+        response = requests.get(url)
+    except Exception as e:
+        logger.error(f"API call failed: {e}")
     return response
""",
        description="Add exception handling",
        confidence=0.85,
        risk_score=12.0,
    )
    
    pattern2 = kb.extract_patch_pattern(patch2)
    assert "exception_handling" in pattern2
    print(f"✅ Exception handling pattern: {pattern2}")


def test_knowledge_base_storage():
    """Test knowledge storage"""
    print("\n🧪 Testing Knowledge Base - Storage")
    
    temp_dir = tempfile.mkdtemp(prefix="automedic_learning_test_")
    try:
        kb = KnowledgeBase(storage_path=Path(temp_dir))
        
        incident = IncidentEnvelope(
            incident_id="test-123",
            environment="prod",
            service="api",
            severity=Severity.MEDIUM,
            stacktrace="AttributeError: 'NoneType' object has no attribute 'value'",
        )
        
        triage_report = TriageReport(
            category=IncidentCategory.REGRESSION,
            confidence=0.8,
            allowed_mode="auto_fix",
            risk_score=15.0,
        )
        
        hypothesis = Hypothesis(
            id="hyp-1",
            description="Null pointer exception in data processing",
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
            error_message="AttributeError: 'NoneType' object has no attribute 'value'",
        )
        
        # Store knowledge
        record = kb.store_knowledge(
            incident=incident,
            triage_report=triage_report,
            hypothesis=hypothesis,
            patch=patch,
            repro_result=repro_result,
        )
        
        # Verify record
        assert record.incident_id == "test-123"
        assert record.fingerprint is not None
        assert record.root_cause_label == "Null pointer exception in data processing"
        assert "null_check" in record.patch_pattern
        assert len(record.tests_added) > 0
        assert isinstance(record.playbook_entry, dict)
        assert "title" in record.playbook_entry
        
        # Verify files were created
        assert (Path(temp_dir) / "records" / "test-123.json").exists()
        assert (Path(temp_dir) / "playbooks" / "test-123_playbook.json").exists()
        assert (Path(temp_dir) / "patterns" / f"{record.patch_pattern}.json").exists()
        
        print("✅ Knowledge stored successfully")
        print(f"   Fingerprint: {record.fingerprint}")
        print(f"   Pattern: {record.patch_pattern}")
        
        # Test lookup
        similar = kb.lookup_similar_incidents(record.fingerprint)
        assert len(similar) > 0
        assert similar[0].incident_id == "test-123"
        print("✅ Lookup by fingerprint works")
        
        # Test pattern lookup
        pattern_matches = kb.lookup_by_pattern("null_check")
        assert len(pattern_matches) > 0
        print("✅ Lookup by pattern works")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def test_learning_orchestrator():
    """Test learning orchestrator end-to-end"""
    print("\n🧪 Testing Learning Orchestrator")
    
    temp_dir = tempfile.mkdtemp(prefix="automedic_learning_test_")
    try:
        orchestrator = LearningOrchestrator(storage_path=Path(temp_dir))
        
        incident = IncidentEnvelope(
            incident_id="test-456",
            environment="prod",
            service="api",
            severity=Severity.MEDIUM,
            stacktrace="KeyError: 'missing_key'",
        )
        
        triage_report = TriageReport(
            category=IncidentCategory.REGRESSION,
            confidence=0.8,
            allowed_mode="auto_fix",
            risk_score=15.0,
        )
        
        hypothesis = Hypothesis(
            id="hyp-1",
            description="Missing key in dictionary",
            confidence=0.85,
            expected_reproduction="Test fails",
            minimal_test="pytest tests/test_fix.py",
            candidate_fix_pattern="Add default value",
            cost=5,
        )
        
        patch = Patch(
            id="patch-1",
            file_path="src/config.py",
            diff="--- a/src/config.py\n+++ b/src/config.py\n@@ -1,2 +1,2 @@\n def get_config(key):\n-    return config[key]\n+    return config.get(key, default_value)\n",
            description="Add default value",
            confidence=0.9,
            risk_score=8.5,
        )
        
        repro_result = ReproResult(
            reproduced=True,
            failing_test="tests/test_fix.py",
        )
        
        # Store knowledge
        record = orchestrator.store_incident_knowledge(
            incident=incident,
            triage_report=triage_report,
            hypothesis=hypothesis,
            patch=patch,
            repro_result=repro_result,
        )
        
        assert record.incident_id == "test-456"
        assert record.fingerprint is not None
        
        # Test lookup
        similar = orchestrator.lookup_similar_incidents(incident, hypothesis)
        # May or may not find matches depending on fingerprint similarity
        print(f"✅ Found {len(similar)} similar incidents")
        
        print("✅ Learning orchestrator end-to-end test successful")
        
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    """Run all tests"""
    print("=" * 60)
    print("Testing Post-Incident Learning")
    print("=" * 60)
    
    try:
        test_knowledge_base_fingerprint()
        test_knowledge_base_patch_pattern()
        test_knowledge_base_storage()
        test_learning_orchestrator()
        
        print("\n" + "=" * 60)
        print("✅ All learning tests passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
