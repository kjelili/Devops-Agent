# AutoMedic AI - Examples and Test Scenarios

This directory contains example configurations, test scenarios, and usage guides for AutoMedic AI.

## Contents

### Configuration Files

- **`../config/example_production.yaml`**: Production configuration template
  - Conservative safety settings
  - Human review required
  - Auto-deploy disabled
  
- **`../config/example_staging.yaml`**: Staging configuration template
  - More permissive settings
  - Auto-merge enabled
  - Auto-deploy enabled

### Example Code

- **`example_incidents.py`**: Pre-defined incident examples
  - Null pointer exceptions
  - Missing environment variables
  - Schema mismatches
  - And more...

### Documentation

- **`usage_guide.md`**: Comprehensive usage guide
  - Quick start
  - Configuration guide
  - Running modes
  - Best practices
  - Troubleshooting

- **`test_scenarios.md`**: Detailed test scenarios
  - 10 comprehensive test scenarios
  - Expected behaviors
  - Validation criteria
  - Success metrics

## Quick Start

1. **Copy configuration**:
   ```bash
   cp config/example_staging.yaml config/my_config.yaml
   ```

2. **Set environment variables**:
   ```bash
   export GITHUB_TOKEN="your_token"
   export OPENAI_API_KEY="your_key"
   ```

3. **Run with example incident**:
   ```python
   from examples.example_incidents import NULL_POINTER_INCIDENT
   from automedic.core.workflow import WorkflowOrchestrator
   
   orchestrator = WorkflowOrchestrator(...)
   orchestrator.context.incident = NULL_POINTER_INCIDENT
   await orchestrator.execute()
   ```

## Test Scenarios

See `test_scenarios.md` for detailed test scenarios including:

1. Null Pointer Exception
2. Missing Environment Variable
3. Schema Mismatch
4. Denylisted Path (Safety Gate)
5. High Risk Fix
6. Canary Deployment
7. Canary Rollback
8. Knowledge Base Learning
9. Multiple Hypotheses
10. Explainability Output

## Usage Examples

### Example 1: Process Incident from Sentry

```python
from automedic.intake.sentry import SentryIntake
from automedic.core.workflow import WorkflowOrchestrator

# Initialize intake
sentry = SentryIntake(dsn="your_sentry_dsn")

# Get incident
incident = sentry.fetch_incident(incident_id="12345")

# Process
orchestrator = WorkflowOrchestrator(...)
orchestrator.context.incident = incident
await orchestrator.execute()
```

### Example 2: Custom Configuration

```python
from automedic.core.policy import RepoPolicy

# Create custom policy
policy = RepoPolicy(
    repo_url="https://github.com/myorg/repo",
    service_name="my-service",
    environment="production",
    max_severity_auto_fix="low",
    risk_threshold_auto_merge=15.0,
    allow_auto_deploy=False,
)
```

### Example 3: Lookup Similar Incidents

```python
from automedic.learning.orchestrator import LearningOrchestrator

# Initialize
learning = LearningOrchestrator()

# Lookup similar incidents
similar = learning.lookup_similar_incidents(
    incident=current_incident,
    hypothesis=current_hypothesis,
)

# Use past fixes
if similar:
    past_fix = similar[0].playbook_entry["fix"]
    print(f"Similar fix applied: {past_fix['description']}")
```

## Best Practices

1. **Start with Observe Mode**: Begin in read-only mode to understand behavior
2. **Use Staging First**: Test in staging before production
3. **Review Denylists**: Ensure sensitive areas are protected
4. **Monitor Knowledge Base**: Review stored patterns regularly
5. **Gradual Automation**: Move from observe → suggest → auto-merge gradually

## Troubleshooting

See `usage_guide.md` for detailed troubleshooting steps.

Common issues:
- Agent not detecting incidents → Check observability integrations
- Fixes not being applied → Check safety settings
- PRs not being created → Check Git configuration
- Deployment failing → Check deployment settings

## Next Steps

1. Review example configurations
2. Test with staging environment
3. Run test scenarios
4. Customize for your environment
5. Enable automation gradually
