# AutoMedic AI - Test Scenarios

This document describes test scenarios for validating AutoMedic AI functionality.

## Test Scenario 1: Null Pointer Exception

### Setup
- **Service**: `api-service`
- **Environment**: `staging`
- **Severity**: `medium`

### Incident
```
AttributeError: 'NoneType' object has no attribute 'value'
File: /app/api/processor.py, line 42
```

### Expected Behavior
1. ✅ Incident detected and normalized
2. ✅ Triage: Classified as regression, confidence > 0.7
3. ✅ Context: Code slice extracted from `processor.py`
4. ✅ Hypothesis: Null pointer exception - missing null check
5. ✅ Reproducer: Test generated and executed successfully
6. ✅ Fix: Null check added to function
7. ✅ Verification: All tests pass
8. ✅ Risk Score: < 20 (low risk)
9. ✅ PR: Created with comprehensive description
10. ✅ Learning: Knowledge stored with pattern `null_check`

### Validation
```python
# Check fix
assert "if data is None:" in patch.diff
assert "return None" in patch.diff

# Check risk
assert risk_score < 20.0
assert recommended_action == "auto_merge_low_risk"

# Check knowledge
assert knowledge_record.patch_pattern == "null_check"
```

---

## Test Scenario 2: Missing Environment Variable

### Setup
- **Service**: `api-service`
- **Environment**: `production`
- **Severity**: `low`

### Incident
```
KeyError: 'API_KEY'
File: /app/api/config.py, line 15
```

### Expected Behavior
1. ✅ Incident detected
2. ✅ Triage: Classified as config issue
3. ✅ Hypothesis: Missing environment variable
4. ✅ Fix: Default value or error handling added
5. ✅ Risk Score: < 15 (very low risk for production)
6. ✅ PR: Created as draft (production mode)

### Validation
```python
# Check fix
assert "os.environ.get" in patch.diff or "default" in patch.diff

# Check risk
assert risk_score < 15.0

# Check mode
assert workflow_mode == "suggest"  # Production mode
```

---

## Test Scenario 3: Schema Mismatch

### Setup
- **Service**: `api-service`
- **Environment**: `staging`
- **Severity**: `medium`

### Incident
```
TypeError: Object of type datetime is not JSON serializable
File: /app/api/serializer.py, line 28
```

### Expected Behavior
1. ✅ Incident detected
2. ✅ Triage: Classified as data contract issue
3. ✅ Hypothesis: Datetime serialization issue
4. ✅ Fix: Custom JSON serializer added
5. ✅ Verification: Tests pass
6. ✅ PR: Created and auto-merged (staging)

### Validation
```python
# Check fix
assert "json_serializer" in patch.diff or "default=" in patch.diff

# Check deployment
assert deployment_result.success == True
```

---

## Test Scenario 4: Denylisted Path

### Setup
- **Service**: `api-service`
- **Environment**: `staging`
- **Severity**: `medium`
- **File**: `auth/login.py` (denylisted)

### Incident
```
AttributeError: 'NoneType' object has no attribute 'value'
File: /app/auth/login.py, line 25
```

### Expected Behavior
1. ✅ Incident detected
2. ✅ Triage: Classified correctly
3. ✅ Safety Gate: **BLOCKED** - Path is denylisted
4. ✅ Workflow: Escalated to human
5. ❌ No fix generated
6. ❌ No PR created

### Validation
```python
# Check safety gate
assert triage_report.allowed_mode == "escalate"
assert not policy.is_path_allowed("auth/login.py")

# Check workflow
assert workflow_state == "escalated"
assert patch_set is None
```

---

## Test Scenario 5: High Risk Fix

### Setup
- **Service**: `api-service`
- **Environment**: `production`
- **Severity**: `high`
- **Files Changed**: 10 files (exceeds limit)

### Incident
```
Multiple errors across multiple files
```

### Expected Behavior
1. ✅ Incident detected
2. ✅ Triage: Classified correctly
3. ✅ Fix: Generated but high risk
4. ✅ Risk Score: > 50 (high risk)
5. ✅ PR: Created as draft
6. ❌ No auto-merge
7. ❌ No auto-deploy

### Validation
```python
# Check risk
assert risk_score > 50.0
assert recommended_action == "draft_pr_escalate"

# Check PR
assert pr_info["draft"] == True

# Check deployment
assert deployment_result is None or not deployment_result.success
```

---

## Test Scenario 6: Canary Deployment

### Setup
- **Service**: `api-service`
- **Environment**: `staging`
- **Auto-deploy**: Enabled
- **Canary**: Enabled

### Incident
```
Low-risk null pointer exception
```

### Expected Behavior
1. ✅ Fix generated and verified
2. ✅ PR created and merged
3. ✅ CI triggered
4. ✅ Canary deployed
5. ✅ Monitoring: Error rate < 1%
6. ✅ Promotion: Canary promoted to full deployment

### Validation
```python
# Check deployment
assert deployment_result.success == True
assert deployment_result.canary_url is not None
assert deployment_result.rollback_required == False
```

---

## Test Scenario 7: Canary Rollback

### Setup
- **Service**: `api-service`
- **Environment**: `staging`
- **Auto-deploy**: Enabled
- **Canary**: Enabled
- **Simulated**: High error rate (> 1%)

### Incident
```
Low-risk fix but causes new errors
```

### Expected Behavior
1. ✅ Fix generated and verified
2. ✅ PR created and merged
3. ✅ Canary deployed
4. ✅ Monitoring: Error rate > 1%
5. ✅ Rollback: Canary rolled back automatically
6. ✅ Verification: Rollback verified

### Validation
```python
# Check deployment
assert deployment_result.success == False
assert deployment_result.rollback_required == True
assert "error rate" in deployment_result.error_message.lower()
```

---

## Test Scenario 8: Knowledge Base Learning

### Setup
- **Service**: `api-service`
- **Environment**: `staging`
- **Learning**: Enabled

### Incident
```
Null pointer exception (same pattern as Scenario 1)
```

### Expected Behavior
1. ✅ Fix generated and applied
2. ✅ Knowledge stored:
   - Fingerprint created
   - Pattern extracted: `null_check`
   - Playbook entry created
3. ✅ Lookup: Similar incident found from Scenario 1

### Validation
```python
# Check knowledge storage
assert knowledge_record.fingerprint is not None
assert knowledge_record.patch_pattern == "null_check"
assert len(knowledge_record.tests_added) > 0

# Check lookup
similar = knowledge_base.lookup_similar_incidents(fingerprint)
assert len(similar) > 0
```

---

## Test Scenario 9: Multiple Hypotheses

### Setup
- **Service**: `api-service`
- **Environment**: `staging`
- **Max Hypotheses**: 5

### Incident
```
Ambiguous error with multiple possible causes
```

### Expected Behavior
1. ✅ Multiple hypotheses generated (2-5)
2. ✅ Hypotheses ranked by confidence
3. ✅ Best hypothesis selected
4. ✅ Fix generated based on best hypothesis

### Validation
```python
# Check hypotheses
assert len(hypothesis_set.hypotheses) >= 2
assert len(hypothesis_set.hypotheses) <= 5

# Check ranking
best = hypothesis_set.get_best()
assert best.confidence >= max(h.confidence for h in hypothesis_set.hypotheses)
```

---

## Test Scenario 10: Explainability Output

### Setup
- **Service**: `api-service`
- **Environment**: `staging`
- **Video Explanation**: Enabled

### Incident
```
Any valid incident
```

### Expected Behavior
1. ✅ Documentation generated:
   - Incident brief created
   - Causal chain included
   - Diff highlights included
2. ✅ Video/script generated:
   - Narration script created
   - Video segments created (if MoviePy available)

### Validation
```python
# Check artifacts
assert "documentation" in explain_artifacts
assert explain_artifacts["documentation"]["type"] == "markdown"
assert Path(explain_artifacts["documentation"]["path"]).exists()

assert "video" in explain_artifacts
```

---

## Running Test Scenarios

### Using Test Scripts

```bash
# Run all component tests
python test_setup.py
python test_context_builder.py
python test_hypothesis.py
python test_reproducer.py
python test_fix_synthesis.py
python test_verification.py
python test_risk_scoring.py
python test_pr_creation.py
python test_explainability.py
python test_deployment.py
python test_learning.py
```

### Using Example Incidents

```python
from examples.example_incidents import NULL_POINTER_INCIDENT
from automedic.core.workflow import WorkflowOrchestrator

# Initialize orchestrator
orchestrator = WorkflowOrchestrator(...)

# Process incident
orchestrator.context.incident = NULL_POINTER_INCIDENT
await orchestrator.execute()
```

---

## Success Criteria

For each test scenario:
- ✅ All workflow steps complete successfully
- ✅ No errors or exceptions
- ✅ Expected outputs generated
- ✅ Safety gates respected
- ✅ Risk scores calculated correctly
- ✅ Knowledge stored (if learning enabled)
