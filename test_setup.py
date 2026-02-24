"""
Simple test script to verify AutoMedic AI setup
"""
import sys

def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")
    
    try:
        import automedic
        print("[OK] automedic package imported")
        
        from automedic.core import incident, policy, workflow
        print("[OK] Core modules imported")
        
        # Intake modules may have optional dependencies
        try:
            from automedic.intake import sentry, datadog, cloudwatch
            print("[OK] Intake modules imported")
        except ImportError:
            print("[WARNING] Some intake modules have missing dependencies (optional)")
        
        from automedic.triage import classifier, safety_gate
        print("[OK] Triage modules imported")
        
        print("\n[SUCCESS] All imports successful!")
        return True
    except ImportError as e:
        print(f"[WARNING] Import error (dependencies may not be installed): {e}")
        # Try to import core modules only
        try:
            from automedic.core import incident, policy, workflow
            from automedic.triage import classifier, safety_gate
            print("[OK] Core modules imported successfully")
            print("[NOTE] Some optional dependencies are missing - this is OK for basic setup")
            return True
        except ImportError as e2:
            print(f"[ERROR] Core import error: {e2}")
            return False

def test_models():
    """Test that models work correctly"""
    print("\nTesting models...")
    
    try:
        from automedic.core.incident import IncidentEnvelope, Severity
        from automedic.core.policy import RepoPolicy
        
        # Test IncidentEnvelope
        incident = IncidentEnvelope(
            incident_id="test-123",
            environment="production",
            service="test-service",
            severity=Severity.MEDIUM,
            stacktrace="Test stacktrace"
        )
        print("[OK] IncidentEnvelope created")
        
        # Test RepoPolicy
        policy = RepoPolicy(
            repo_url="https://github.com/test/repo",
            service_name="test-service",
            environment="production"
        )
        print("[OK] RepoPolicy created")
        
        # Test path checking
        assert policy.is_path_allowed("src/main.py"), "Should allow non-denylisted paths"
        assert not policy.is_path_allowed("auth/login.py"), "Should deny auth paths"
        print("[OK] Path checking works")
        
        print("\n[SUCCESS] All model tests passed!")
        return True
    except Exception as e:
        print(f"[ERROR] Model test error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_classifier():
    """Test incident classifier"""
    print("\nTesting classifier...")
    
    try:
        from automedic.core.incident import IncidentEnvelope, Severity
        from automedic.triage.classifier import IncidentClassifier
        
        classifier = IncidentClassifier()
        
        # Test regression detection
        incident = IncidentEnvelope(
            incident_id="test-1",
            environment="production",
            service="test",
            severity=Severity.MEDIUM,
            stacktrace="AttributeError: 'NoneType' object has no attribute 'value'"
        )
        
        category, confidence = classifier.classify(incident)
        print(f"[OK] Classified as: {category} (confidence: {confidence:.2f})")
        
        patterns = classifier.detect_common_patterns(incident)
        print(f"[OK] Detected patterns: {patterns}")
        
        print("\n[SUCCESS] Classifier tests passed!")
        return True
    except Exception as e:
        print(f"[ERROR] Classifier test error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("AutoMedic AI Setup Verification")
    print("=" * 50)
    
    all_passed = True
    all_passed &= test_imports()
    all_passed &= test_models()
    all_passed &= test_classifier()
    
    print("\n" + "=" * 50)
    if all_passed:
        print("[SUCCESS] All tests passed! Setup is correct.")
        sys.exit(0)
    else:
        print("[ERROR] Some tests failed. Please check the errors above.")
        sys.exit(1)
