# AutoMedic AI - Local Testing Guide

This guide explains how to test AutoMedic AI locally without requiring external services.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start Testing](#quick-start-testing)
3. [Component Testing](#component-testing)
4. [End-to-End Testing](#end-to-end-testing)
5. [Using Example Incidents](#using-example-incidents)
6. [Mock Testing](#mock-testing)
7. [Debugging](#debugging)
8. [Troubleshooting](#troubleshooting)

## Prerequisites

### 1. Install Dependencies

```bash
# Install all dependencies
pip install -r requirements.txt

# Or install in development mode
pip install -e .
```

### 2. Verify Installation

```bash
# Run the setup test
python test_setup.py
```

This will verify:
- ✅ All modules import correctly
- ✅ Core models work
- ✅ Basic functionality is intact

## Quick Start Testing

### Test All Components

Run all component tests in sequence:

```bash
# Test 1: Setup and imports
python test_setup.py

# Test 2: Context builder
python test_context_builder.py

# Test 3: Hypothesis generation
python test_hypothesis.py

# Test 4: Reproducer
python test_reproducer.py

# Test 5: Fix synthesis
python test_fix_synthesis.py

# Test 6: Verification
python test_verification.py

# Test 7: Risk scoring
python test_risk_scoring.py

# Test 8: PR creation (requires GitPython)
python test_pr_creation.py

# Test 9: Explainability
python test_explainability.py

# Test 10: Deployment
python test_deployment.py

# Test 11: Learning
python test_learning.py
```

### Run All Tests at Once

Create a simple test runner:

```bash
# Create test_runner.py (see below)
python test_runner.py
```

## Component Testing

### 1. Test Core Models

```python
# test_models.py
from automedic.core.incident import IncidentEnvelope, Severity
from automedic.core.policy import RepoPolicy

# Test incident creation
incident = IncidentEnvelope(
    incident_id="test-001",
    environment="local",
    service="test-service",
    severity=Severity.MEDIUM,
    stacktrace="Traceback...",
)

assert incident.incident_id == "test-001"
print("✅ Incident model works")
```

### 2. Test Context Builder

```python
# test_context_local.py
from automedic.context.stacktrace import StackTraceParser
from examples.example_incidents import NULL_POINTER_INCIDENT

parser = StackTraceParser()
result = parser.parse(NULL_POINTER_INCIDENT.stacktrace)

assert result.origin_frame is not None
print(f"✅ Stack trace parsed: {result.origin_frame}")
```

### 3. Test Hypothesis Generation

```python
# test_hypothesis_local.py
from automedic.reasoning.hypothesis import HypothesisGenerator
from automedic.core.incident import ContextPack
from examples.example_incidents import NULL_POINTER_INCIDENT

generator = HypothesisGenerator()
context = ContextPack()

hypotheses = generator.generate(
    incident=NULL_POINTER_INCIDENT,
    context_pack=context,
)

assert len(hypotheses.hypotheses) > 0
print(f"✅ Generated {len(hypotheses.hypotheses)} hypotheses")
```

### 4. Test Fix Synthesis

```python
# test_fix_local.py
from automedic.fix.synthesizer import FixSynthesizer
from automedic.core.incident import Hypothesis, PatchSet
from examples.example_incidents import NULL_POINTER_INCIDENT

synthesizer = FixSynthesizer()
hypothesis = Hypothesis(
    id="hyp-1",
    description="Null pointer exception",
    confidence=0.85,
    expected_reproduction="Test fails",
    minimal_test="pytest tests/test_fix.py",
    candidate_fix_pattern="Add null check",
    cost=5,
)

patches = synthesizer.synthesize_fix(
    incident=NULL_POINTER_INCIDENT,
    hypothesis=hypothesis,
    file_path="src/processor.py",
)

assert len(patches.patches) > 0
print(f"✅ Generated {len(patches.patches)} patches")
```

## End-to-End Testing

### Simple End-to-End Test

```python
# test_e2e_local.py
import asyncio
from automedic.core.workflow import WorkflowOrchestrator
from automedic.core.policy import RepoPolicy, Runbook, ServiceMap
from examples.example_incidents import NULL_POINTER_INCIDENT

async def test_e2e():
    # Create policy (use local file path or mock)
    policy = RepoPolicy(
        repo_url="file:///tmp/test_repo",  # Local path
        service_name="test-service",
        environment="local",
        max_severity_auto_fix="medium",
    )
    
    runbook = Runbook()
    service_map = ServiceMap()
    
    # Create orchestrator
    orchestrator = WorkflowOrchestrator(policy, runbook, service_map)
    
    # Set incident
    orchestrator.context.incident = NULL_POINTER_INCIDENT
    
    # Run workflow (will stop at steps requiring external services)
    try:
        await orchestrator.execute()
        print(f"✅ Workflow completed: {orchestrator.context.current_state}")
    except Exception as e:
        print(f"⚠️  Workflow stopped (expected): {e}")
        print(f"   State: {orchestrator.context.current_state}")

# Run
asyncio.run(test_e2e())
```

## Using Example Incidents

### Test with Pre-defined Incidents

```python
# test_examples.py
from examples.example_incidents import ALL_EXAMPLES
from automedic.triage.classifier import IncidentClassifier

classifier = IncidentClassifier()

for incident in ALL_EXAMPLES:
    category = classifier.classify(incident)
    print(f"Incident {incident.incident_id}: {category.value}")
    print(f"  Service: {incident.service}")
    print(f"  Severity: {incident.severity.value}")
    print()
```

### Process Single Incident

```python
# test_single_incident.py
from automedic.core.workflow import WorkflowOrchestrator
from automedic.core.policy import RepoPolicy, Runbook, ServiceMap
from examples.example_incidents import NULL_POINTER_INCIDENT

# Setup
policy = RepoPolicy(
    repo_url="file:///tmp/test_repo",
    service_name="api-service",
    environment="local",
)

orchestrator = WorkflowOrchestrator(policy, Runbook(), ServiceMap())
orchestrator.context.incident = NULL_POINTER_INCIDENT

# Process up to triage (no external dependencies)
await orchestrator._preflight()
await orchestrator._event_intake()
await orchestrator._triage()

print(f"✅ Triage complete: {orchestrator.context.triage_report.category.value}")
```

## Mock Testing

### Mock External Services

```python
# test_with_mocks.py
from unittest.mock import Mock, patch
from automedic.intake.sentry import SentryIntake

# Mock Sentry SDK
with patch('automedic.intake.sentry.sentry_sdk') as mock_sentry:
    mock_sentry.configure_mock(**{
        'init.return_value': None,
        'capture_exception.return_value': 'mock-event-id',
    })
    
    intake = SentryIntake(dsn="mock-dsn")
    # Test intake functionality
    print("✅ Sentry intake mocked successfully")
```

### Mock Git Operations

```python
# test_git_mock.py
from unittest.mock import Mock, patch
from automedic.context.repo import RepositoryManager

# Mock GitPython
with patch('automedic.context.repo.Repo') as mock_repo:
    mock_repo_instance = Mock()
    mock_repo.clone_from.return_value = mock_repo_instance
    mock_repo_instance.git.checkout.return_value = None
    
    manager = RepositoryManager("https://github.com/test/repo")
    # Test repository operations
    print("✅ Git operations mocked successfully")
```

## Debugging

### Enable Debug Logging

```python
# test_debug.py
import logging

# Enable debug logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Now run your tests
from automedic.core.workflow import WorkflowOrchestrator
# ... your test code
```

### Inspect Workflow State

```python
# test_inspect_state.py
from automedic.core.workflow import WorkflowOrchestrator

orchestrator = WorkflowOrchestrator(...)

# After running workflow steps
print(f"Current state: {orchestrator.context.current_state}")
print(f"Incident: {orchestrator.context.incident.incident_id if orchestrator.context.incident else None}")
print(f"Triage: {orchestrator.context.triage_report.category.value if orchestrator.context.triage_report else None}")
print(f"Hypotheses: {len(orchestrator.context.hypothesis_set.hypotheses) if orchestrator.context.hypothesis_set else 0}")
print(f"Patches: {len(orchestrator.context.patch_set.patches) if orchestrator.context.patch_set else 0}")
```

### Save Workflow Context

```python
# test_save_context.py
import json
from automedic.core.workflow import WorkflowOrchestrator

orchestrator = WorkflowOrchestrator(...)
await orchestrator.execute()

# Save context to file
context_dict = orchestrator.context.model_dump()
with open("workflow_context.json", "w") as f:
    json.dump(context_dict, f, indent=2, default=str)

print("✅ Context saved to workflow_context.json")
```

## Troubleshooting

### Issue: Import Errors

**Solution**: Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: GitPython Not Available

**Solution**: Install GitPython or skip Git-related tests:
```bash
pip install GitPython
# Or tests will skip Git-related functionality
```

### Issue: MoviePy Not Available

**Solution**: Install MoviePy or video generation will use script fallback:
```bash
pip install moviepy
# Or video generation will create text scripts instead
```

### Issue: Tests Failing

**Solution**: Run tests individually to identify the failing component:
```bash
python test_setup.py
python test_context_builder.py
# ... etc
```

### Issue: Workflow Stops Early

**Solution**: This is expected if external services aren't configured. Workflow will stop at steps requiring:
- Git repository access
- LLM API keys
- Observability platform access

Use mocks or configure test credentials.

## Test Runner Script

Create `test_runner.py`:

```python
#!/usr/bin/env python
"""Run all tests in sequence"""
import sys
import subprocess

TESTS = [
    "test_setup.py",
    "test_context_builder.py",
    "test_hypothesis.py",
    "test_reproducer.py",
    "test_fix_synthesis.py",
    "test_verification.py",
    "test_risk_scoring.py",
    "test_pr_creation.py",
    "test_explainability.py",
    "test_deployment.py",
    "test_learning.py",
]

def run_tests():
    results = []
    for test in TESTS:
        print(f"\n{'='*60}")
        print(f"Running {test}")
        print('='*60)
        try:
            result = subprocess.run(
                [sys.executable, test],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print(f"✅ {test} PASSED")
                results.append((test, True))
            else:
                print(f"❌ {test} FAILED")
                print(result.stdout)
                print(result.stderr)
                results.append((test, False))
        except Exception as e:
            print(f"❌ {test} ERROR: {e}")
            results.append((test, False))
    
    # Summary
    print(f"\n{'='*60}")
    print("Test Summary")
    print('='*60)
    passed = sum(1 for _, success in results if success)
    total = len(results)
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("✅ All tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(run_tests())
```

Run with:
```bash
python test_runner.py
```

## Quick Test Checklist

- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Setup test passes (`python test_setup.py`)
- [ ] All component tests pass
- [ ] Example incidents load correctly
- [ ] Can create workflow orchestrator
- [ ] Can process incident through triage
- [ ] Knowledge base can store records

## Next Steps

1. **Start with Component Tests**: Test individual components first
2. **Use Example Incidents**: Test with pre-defined incidents
3. **Mock External Services**: Use mocks for services you don't have access to
4. **Gradually Integrate**: Add real integrations one at a time
5. **Review Test Output**: Check logs and artifacts for issues

## Additional Resources

- **Example Configurations**: `config/example_staging.yaml`
- **Example Incidents**: `examples/example_incidents.py`
- **Usage Guide**: `examples/usage_guide.md`
- **Test Scenarios**: `examples/test_scenarios.md`
