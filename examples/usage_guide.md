# AutoMedic AI - Usage Guide

This guide demonstrates how to use AutoMedic AI in different scenarios.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Configuration](#configuration)
3. [Running the Agent](#running-the-agent)
4. [Example Scenarios](#example-scenarios)
5. [Monitoring and Debugging](#monitoring-and-debugging)
6. [Best Practices](#best-practices)

## Quick Start

### 1. Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .
```

### 2. Configuration

Copy the example configuration and customize it:

```bash
cp config/example_production.yaml config/my_config.yaml
# Edit config/my_config.yaml with your settings
```

### 3. Set Environment Variables

```bash
export GITHUB_TOKEN="your_github_token"
export OPENAI_API_KEY="your_openai_key"
export SENTRY_DSN="your_sentry_dsn"
```

### 4. Run the Agent

```bash
# Using CLI
python -m automedic.cli --config config/my_config.yaml

# Or programmatically
from automedic.core.workflow import WorkflowOrchestrator
from automedic.core.policy import RepoPolicy, Runbook, ServiceMap

# Initialize
policy = RepoPolicy.from_yaml("config/my_config.yaml")
runbook = Runbook()
service_map = ServiceMap()

# Create orchestrator
orchestrator = WorkflowOrchestrator(policy, runbook, service_map)

# Run workflow
await orchestrator.execute()
```

## Configuration

### Production Configuration

Use `config/example_production.yaml` as a template:

- **Safety**: More restrictive (low severity only, smaller changes)
- **Mode**: `suggest` (human review required)
- **Auto-deploy**: Disabled
- **Risk Thresholds**: Lower (15.0 for auto-merge)

### Staging Configuration

Use `config/example_staging.yaml` as a template:

- **Safety**: More permissive (medium severity, larger changes)
- **Mode**: `auto-merge` (automatic for low-risk fixes)
- **Auto-deploy**: Enabled
- **Risk Thresholds**: Higher (25.0 for auto-merge)

## Running the Agent

### Mode 1: Observe (Read-Only)

The agent analyzes incidents and generates suggestions but doesn't create PRs:

```yaml
workflow:
  mode: "observe"
```

### Mode 2: Suggest (Human Review)

The agent creates draft PRs for human review:

```yaml
workflow:
  mode: "suggest"
```

### Mode 3: Auto-Merge (Low Risk Only)

The agent automatically merges and deploys low-risk fixes:

```yaml
workflow:
  mode: "auto-merge"
deployment:
  allow_auto_deploy: true
```

### Mode 4: Emergency (High Risk)

For critical incidents requiring immediate action:

```yaml
workflow:
  mode: "emergency"
```

## Example Scenarios

### Scenario 1: Null Pointer Exception

**Incident**: `AttributeError: 'NoneType' object has no attribute 'value'`

**Expected Fix**:
```python
# Before
def process(data):
    return data.value

# After
def process(data):
    if data is None:
        return None
    return data.value
```

**Workflow**:
1. Incident detected from Sentry
2. Triage: Classified as regression, low risk
3. Context: Code slice extracted from `processor.py`
4. Hypothesis: Null pointer exception - missing null check
5. Reproducer: Test generated and executed
6. Fix: Null check added
7. Verification: Tests pass
8. PR: Created with explanation
9. Deploy: Canary deployment (if auto-deploy enabled)

### Scenario 2: Missing Environment Variable

**Incident**: `KeyError: 'API_KEY'`

**Expected Fix**:
```python
# Before
api_key = os.environ['API_KEY']

# After
api_key = os.environ.get('API_KEY', default_api_key)
```

### Scenario 3: Schema Mismatch

**Incident**: `TypeError: Object of type datetime is not JSON serializable`

**Expected Fix**:
```python
# Before
return json.dumps(data)

# After
def json_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")

return json.dumps(data, default=json_serializer)
```

## Monitoring and Debugging

### View Knowledge Base

```bash
# Knowledge base is stored in knowledge_base/
ls knowledge_base/records/
ls knowledge_base/playbooks/
ls knowledge_base/patterns/
```

### Check Workflow State

```python
from automedic.core.workflow import WorkflowOrchestrator

orchestrator = WorkflowOrchestrator(...)
await orchestrator.execute()

# Check state
print(orchestrator.context.current_state)
print(orchestrator.context.error)
```

### View Artifacts

```bash
# Explainability artifacts
ls artifacts/explain/

# Incident briefs
cat artifacts/explain/incident_*.md
```

## Best Practices

### 1. Start Conservative

- Begin with `observe` mode
- Review all suggestions
- Gradually move to `suggest` mode
- Only enable `auto-merge` after confidence is built

### 2. Configure Denylists

Always denylist sensitive areas:

```yaml
safety:
  denylist_paths:
    - "auth"
    - "payment"
    - "security"
```

### 3. Set Appropriate Risk Thresholds

- **Production**: Low thresholds (15.0 for auto-merge)
- **Staging**: Higher thresholds (25.0 for auto-merge)
- **Development**: Highest thresholds (30.0 for auto-merge)

### 4. Monitor Knowledge Base

Regularly review stored patterns:

```bash
# View patterns
cat knowledge_base/patterns/null_check.json

# View playbooks
cat knowledge_base/playbooks/inc-001_playbook.json
```

### 5. Use Canary Deployments

Always enable canary deployments for auto-merge:

```yaml
deployment:
  canary_enabled: true
  canary_duration: 900  # 15 minutes
```

### 6. Review PRs

Even in auto-merge mode, review PRs:

- Check the explanation
- Review the diff
- Verify test coverage
- Monitor canary metrics

## Troubleshooting

### Issue: Agent not detecting incidents

**Solution**: Check observability integrations:
```yaml
observability:
  sentry:
    enabled: true
    dsn: "${SENTRY_DSN}"
```

### Issue: Fixes not being applied

**Solution**: Check safety settings:
```yaml
safety:
  max_severity_auto_fix: "medium"  # May be too restrictive
```

### Issue: PRs not being created

**Solution**: Check Git configuration:
```yaml
git:
  token: "${GITHUB_TOKEN}"  # Must be set
```

### Issue: Deployment failing

**Solution**: Check deployment settings:
```yaml
deployment:
  allow_auto_deploy: true  # Must be enabled
  canary_enabled: true
```

## Next Steps

1. Review example configurations
2. Test with staging environment
3. Monitor knowledge base growth
4. Gradually enable more automation
5. Review and refine denylists
