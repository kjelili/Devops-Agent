# AutoMedic AI - Self-Healing DevOps Agent

An autonomous DevOps agent that detects, diagnoses, fixes, tests, and explains low-to-medium risk production issues without human intervention.

## Overview

AutoMedic AI is a production-grade platform that acts as a force multiplier for engineering teams by automatically handling trivial but frequent production issues like:
- Null pointer exceptions
- Schema mismatches
- Missing environment variables
- Breaking dependency updates
- Configuration drift

## Architecture

The system is built as a state machine with the following components:

1. **Signal Intake Layer** - Connects to error logs (Sentry, Datadog, CloudWatch)
2. **Root Cause Intelligence Engine** - Multi-stage reasoning for diagnosis
3. **Reproduction & Validation Layer** - Ephemeral sandbox testing
4. **Fix Generation Engine** - Guardrails and minimal diff patches
5. **Verification Loop** - Test suite and static analysis
6. **Pull Request Automation** - Auto-generated PRs with explanations
7. **AI Video Explanation** - Auto-narrated walkthroughs
8. **Human-in-the-Loop Modes** - Observe, Suggest, Auto-Merge, Emergency

## Project Structure

```
.
├── automedic/
│   ├── __init__.py
│   ├── core/
│   │   ├── workflow.py          # Main state machine orchestrator
│   │   ├── incident.py          # Incident envelope and models
│   │   └── policy.py            # Safety policies and guardrails
│   ├── intake/
│   │   ├── sentry.py            # Sentry integration
│   │   ├── datadog.py           # Datadog integration
│   │   └── cloudwatch.py        # CloudWatch integration
│   ├── triage/
│   │   ├── classifier.py        # Incident classification
│   │   └── safety_gate.py       # Safety gate rules
│   ├── context/
│   │   ├── repo.py              # Repository operations
│   │   ├── stacktrace.py        # Stack trace analysis
│   │   └── code_slice.py        # Code slice extraction
│   ├── reasoning/
│   │   ├── hypothesis.py        # Hypothesis generation
│   │   └── root_cause.py        # Root cause analysis
│   ├── reproducer/
│   │   ├── builder.py           # Test generation
│   │   └── sandbox.py           # Sandbox execution
│   ├── fix/
│   │   ├── synthesizer.py       # Fix generation
│   │   └── patches.py           # Patch management
│   ├── verification/
│   │   ├── runner.py            # Test execution
│   │   └── analysis.py          # Static analysis
│   ├── pr/
│   │   ├── generator.py         # PR creation
│   │   └── routing.py           # Reviewer routing
│   ├── explain/
│   │   ├── doc.py               # Documentation generation
│   │   └── video.py             # Video explanation
│   ├── deploy/
│   │   ├── canary.py            # Canary deployment
│   │   └── rollback.py          # Rollback logic
│   └── learning/
│       └── knowledge_base.py    # Post-incident learning
├── config/
│   └── default.yaml             # Default configuration
├── tests/
│   └── ...                      # Test suite
├── requirements.txt
├── setup.py
└── README.md
```

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Copy `config/default.yaml` and customize for your environment.

## Usage

```bash
python -m automedic.cli --config config/production.yaml
```

## Testing Locally

### Quick Test
```bash
# Run all tests
python test_runner.py

# Test individual components
python test_setup.py
python test_context_builder.py
# ... etc
```

### Using Example Incidents
```python
from examples.example_incidents import NULL_POINTER_INCIDENT
from automedic.triage.classifier import IncidentClassifier

classifier = IncidentClassifier()
category = classifier.classify(NULL_POINTER_INCIDENT)
```

See `TESTING_GUIDE.md` for comprehensive testing instructions.

## Safety Features

- Read-only by default
- Write access requires scoped tokens
- Immutable audit trail
- Policy-based constraints
- Denylist for sensitive modules (auth, payments, security)

## License

MIT
