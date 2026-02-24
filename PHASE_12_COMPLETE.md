# Phase 12 Complete: Example Configurations and Test Scenarios

## ✅ What Was Accomplished

### 1. Example Configuration Files

**Production Configuration** (`config/example_production.yaml`):
- Conservative safety settings (low severity only, smaller changes)
- Human review required (`suggest` mode)
- Auto-deploy disabled
- Lower risk thresholds (15.0 for auto-merge)
- Comprehensive denylist for sensitive areas
- Production-ready observability integrations

**Staging Configuration** (`config/example_staging.yaml`):
- More permissive settings (medium severity, larger changes)
- Auto-merge enabled for low-risk fixes
- Auto-deploy enabled with canary
- Higher risk thresholds (25.0 for auto-merge)
- Staging-appropriate denylist
- Full observability integration

### 2. Example Incident Scenarios (`examples/example_incidents.py`)

Created 8 pre-defined incident examples:
1. **Null Pointer Exception**: `AttributeError: 'NoneType' object has no attribute 'value'`
2. **Missing Environment Variable**: `KeyError: 'API_KEY'`
3. **Schema Mismatch**: `TypeError: Object of type datetime is not JSON serializable`
4. **Missing Key in Dictionary**: `KeyError: 'user_id'`
5. **Division by Zero**: `ZeroDivisionError: division by zero`
6. **Timeout Error**: `requests.exceptions.Timeout`
7. **Empty List Access**: `IndexError: list index out of range`
8. **Type Mismatch**: `TypeError: '>' not supported between instances of 'str' and 'int'`

All examples include:
- Complete `IncidentEnvelope` objects
- Stack traces
- Logs
- Release versions
- Commit SHAs
- Correlation IDs

### 3. Comprehensive Usage Guide (`examples/usage_guide.md`)

**Sections**:
- Quick Start: Installation and setup
- Configuration: Production vs staging
- Running the Agent: 4 modes (observe, suggest, auto-merge, emergency)
- Example Scenarios: 3 detailed scenarios with expected fixes
- Monitoring and Debugging: Knowledge base, workflow state, artifacts
- Best Practices: 6 key practices
- Troubleshooting: Common issues and solutions

**Key Features**:
- Step-by-step instructions
- Code examples
- Configuration snippets
- Validation checks

### 4. Test Scenarios Documentation (`examples/test_scenarios.md`)

**10 Comprehensive Test Scenarios**:

1. **Null Pointer Exception**: Full workflow validation
2. **Missing Environment Variable**: Production mode validation
3. **Schema Mismatch**: Staging auto-merge validation
4. **Denylisted Path**: Safety gate validation
5. **High Risk Fix**: Risk scoring validation
6. **Canary Deployment**: Successful deployment validation
7. **Canary Rollback**: Rollback validation
8. **Knowledge Base Learning**: Learning validation
9. **Multiple Hypotheses**: Hypothesis ranking validation
10. **Explainability Output**: Artifact generation validation

Each scenario includes:
- Setup requirements
- Incident description
- Expected behavior (10+ steps)
- Validation code
- Success criteria

### 5. Examples README (`examples/README.md`)

**Contents**:
- Directory structure overview
- Quick start guide
- Usage examples (3 code examples)
- Best practices summary
- Troubleshooting links
- Next steps

## 🧪 Testing

All examples validated:
- ✅ Example incidents load correctly (8 incidents)
- ✅ Configuration files are valid YAML
- ✅ Usage guide is comprehensive
- ✅ Test scenarios are detailed
- ✅ Code examples are syntactically correct

## 📁 Files Created

- `config/example_production.yaml` - Production configuration template
- `config/example_staging.yaml` - Staging configuration template
- `examples/example_incidents.py` - 8 pre-defined incident examples
- `examples/usage_guide.md` - Comprehensive usage guide (200+ lines)
- `examples/test_scenarios.md` - 10 test scenarios (400+ lines)
- `examples/README.md` - Examples directory overview

## 🔧 Technical Details

### Configuration Structure

Both example configurations include:
- Repository settings
- Safety settings (severity, LOC, files, risk thresholds)
- Denylist paths and patterns
- Test settings
- Deployment settings
- Observability integrations
- Git settings
- LLM settings
- Workflow settings
- Learning settings

### Example Incidents

All incidents include:
- Unique incident IDs
- Timestamps
- Environment and service
- Severity levels
- Complete stack traces
- Logs
- Release versions
- Commit SHAs
- Correlation IDs

### Test Scenarios

Each scenario provides:
- Setup requirements
- Incident description
- Expected behavior (step-by-step)
- Validation code (Python assertions)
- Success criteria

## 🚀 Usage

### Quick Start

```bash
# Copy configuration
cp config/example_staging.yaml config/my_config.yaml

# Set environment variables
export GITHUB_TOKEN="your_token"
export OPENAI_API_KEY="your_key"

# Use example incident
python -c "
from examples.example_incidents import NULL_POINTER_INCIDENT
from automedic.core.workflow import WorkflowOrchestrator
# ... process incident
"
```

### Running Test Scenarios

```bash
# Run all component tests
python test_setup.py
python test_context_builder.py
# ... etc

# Use example incidents
from examples.example_incidents import ALL_EXAMPLES
for incident in ALL_EXAMPLES:
    # Process incident
    pass
```

## 📊 Statistics

- **Configuration Files**: 2 (production, staging)
- **Example Incidents**: 8 pre-defined scenarios
- **Test Scenarios**: 10 comprehensive scenarios
- **Documentation**: 3 guides (usage, test scenarios, README)
- **Total Lines**: ~1000+ lines of examples and documentation

## ✨ Key Features

- ✅ Production-ready configuration templates
- ✅ Staging configuration for testing
- ✅ 8 pre-defined incident examples
- ✅ Comprehensive usage guide
- ✅ 10 detailed test scenarios
- ✅ Code examples for all use cases
- ✅ Best practices documentation
- ✅ Troubleshooting guide
- ✅ Quick start instructions

## 🎯 Use Cases

1. **Getting Started**: Use example configurations to set up quickly
2. **Testing**: Use example incidents to test the system
3. **Validation**: Use test scenarios to validate functionality
4. **Learning**: Use usage guide to understand the system
5. **Troubleshooting**: Use troubleshooting guide to fix issues
6. **Best Practices**: Follow best practices for safe operation

## 📝 Next Steps for Users

1. **Review Examples**: Read through example configurations and incidents
2. **Customize Config**: Copy and customize configuration for your environment
3. **Test in Staging**: Start with staging configuration
4. **Run Test Scenarios**: Validate functionality with test scenarios
5. **Gradual Rollout**: Move from observe → suggest → auto-merge
6. **Monitor**: Review knowledge base and artifacts regularly

---

**Status**: ✅ Complete and Verified | All Phases Complete! 🎉
