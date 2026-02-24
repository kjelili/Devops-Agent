# Quick Local Testing Guide

## 🚀 Fastest Way to Test

### 1. Run All Tests
```bash
python test_runner.py
```

This runs all 11 component tests and shows a summary.

### 2. Test Individual Components
```bash
# Test setup and imports
python test_setup.py

# Test a specific component
python test_context_builder.py
python test_hypothesis.py
python test_fix_synthesis.py
# ... etc
```

### 3. Test with Example Incidents
```python
# Quick test script
from examples.example_incidents import NULL_POINTER_INCIDENT
from automedic.triage.classifier import IncidentClassifier

classifier = IncidentClassifier()
category = classifier.classify(NULL_POINTER_INCIDENT)
print(f"Incident classified as: {category.value}")
```

## 📋 Test Checklist

- [ ] Run `python test_runner.py` - All tests should pass
- [ ] Test with example incidents - Load and classify
- [ ] Check knowledge base - Should be created after learning tests
- [ ] Review test output - No errors or warnings

## 🔧 Common Test Commands

```bash
# Verify installation
python test_setup.py

# Test core workflow (up to triage)
python -c "
from automedic.core.workflow import WorkflowOrchestrator
from automedic.core.policy import RepoPolicy, Runbook, ServiceMap
from examples.example_incidents import NULL_POINTER_INCIDENT

policy = RepoPolicy(
    repo_url='file:///tmp/test',
    service_name='test',
    environment='local'
)
orchestrator = WorkflowOrchestrator(policy, Runbook(), ServiceMap())
orchestrator.context.incident = NULL_POINTER_INCIDENT
print('✅ Workflow orchestrator created')
"

# Test knowledge base
python -c "
from automedic.learning.knowledge_base import KnowledgeBase
kb = KnowledgeBase()
print('✅ Knowledge base initialized')
"
```

## 📚 More Information

- **Full Testing Guide**: See `TESTING_GUIDE.md`
- **Example Incidents**: See `examples/example_incidents.py`
- **Usage Guide**: See `examples/usage_guide.md`
