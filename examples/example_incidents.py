"""
Example Incident Scenarios for Testing AutoMedic AI

These examples demonstrate different types of incidents that AutoMedic AI can handle.
"""

from datetime import datetime
from automedic.core.incident import IncidentEnvelope, Severity


# Example 1: Null Pointer Exception
NULL_POINTER_INCIDENT = IncidentEnvelope(
    incident_id="inc-001",
    timestamp=datetime.utcnow(),
    environment="production",
    service="api-service",
    severity=Severity.MEDIUM,
    stacktrace="""Traceback (most recent call last):
  File "/app/api/processor.py", line 42, in process_data
    return data.value
AttributeError: 'NoneType' object has no attribute 'value'
""",
    logs="Error processing user request: data is None",
    release_version="v1.2.3",
    commit_sha="abc123def456",
    correlation_ids=["req-123", "trace-456"],
)


# Example 2: Missing Environment Variable
MISSING_ENV_INCIDENT = IncidentEnvelope(
    incident_id="inc-002",
    timestamp=datetime.utcnow(),
    environment="production",
    service="api-service",
    severity=Severity.LOW,
    stacktrace="""Traceback (most recent call last):
  File "/app/api/config.py", line 15, in get_config
    return os.environ['API_KEY']
KeyError: 'API_KEY'
""",
    logs="Configuration error: API_KEY not found in environment",
    release_version="v1.2.3",
    commit_sha="abc123def456",
)


# Example 3: Schema Mismatch
SCHEMA_MISMATCH_INCIDENT = IncidentEnvelope(
    incident_id="inc-003",
    timestamp=datetime.utcnow(),
    environment="production",
    service="api-service",
    severity=Severity.MEDIUM,
    stacktrace="""Traceback (most recent call last):
  File "/app/api/serializer.py", line 28, in serialize
    return json.dumps(data)
TypeError: Object of type datetime is not JSON serializable
""",
    logs="Serialization error: datetime object not serializable",
    release_version="v1.2.3",
    commit_sha="abc123def456",
)


# Example 4: Missing Key in Dictionary
MISSING_KEY_INCIDENT = IncidentEnvelope(
    incident_id="inc-004",
    timestamp=datetime.utcnow(),
    environment="production",
    service="api-service",
    severity=Severity.LOW,
    stacktrace="""Traceback (most recent call last):
  File "/app/api/parser.py", line 35, in parse_request
    user_id = request['user_id']
KeyError: 'user_id'
""",
    logs="Request parsing error: missing user_id field",
    release_version="v1.2.3",
    commit_sha="abc123def456",
)


# Example 5: Division by Zero
DIVISION_BY_ZERO_INCIDENT = IncidentEnvelope(
    incident_id="inc-005",
    timestamp=datetime.utcnow(),
    environment="production",
    service="api-service",
    severity=Severity.MEDIUM,
    stacktrace="""Traceback (most recent call last):
  File "/app/api/calculator.py", line 18, in calculate_rate
    return total / count
ZeroDivisionError: division by zero
""",
    logs="Calculation error: count is zero",
    release_version="v1.2.3",
    commit_sha="abc123def456",
)


# Example 6: Timeout Error
TIMEOUT_INCIDENT = IncidentEnvelope(
    incident_id="inc-006",
    timestamp=datetime.utcnow(),
    environment="production",
    service="api-service",
    severity=Severity.HIGH,
    stacktrace="""Traceback (most recent call last):
  File "/app/api/external_api.py", line 45, in call_external_service
    response = requests.get(url, timeout=5)
requests.exceptions.Timeout: Request timed out after 5 seconds
""",
    logs="External API call timed out after 5 seconds",
    release_version="v1.2.3",
    commit_sha="abc123def456",
)


# Example 7: Empty List Access
EMPTY_LIST_INCIDENT = IncidentEnvelope(
    incident_id="inc-007",
    timestamp=datetime.utcnow(),
    environment="production",
    service="api-service",
    severity=Severity.LOW,
    stacktrace="""Traceback (most recent call last):
  File "/app/api/processor.py", line 52, in get_first_item
    return items[0]
IndexError: list index out of range
""",
    logs="Processing error: items list is empty",
    release_version="v1.2.3",
    commit_sha="abc123def456",
)


# Example 8: Type Mismatch
TYPE_MISMATCH_INCIDENT = IncidentEnvelope(
    incident_id="inc-008",
    timestamp=datetime.utcnow(),
    environment="production",
    service="api-service",
    severity=Severity.MEDIUM,
    stacktrace="""Traceback (most recent call last):
  File "/app/api/validator.py", line 25, in validate_age
    if age > 18:
TypeError: '>' not supported between instances of 'str' and 'int'
""",
    logs="Validation error: age is string instead of integer",
    release_version="v1.2.3",
    commit_sha="abc123def456",
)


# All examples
ALL_EXAMPLES = [
    NULL_POINTER_INCIDENT,
    MISSING_ENV_INCIDENT,
    SCHEMA_MISMATCH_INCIDENT,
    MISSING_KEY_INCIDENT,
    DIVISION_BY_ZERO_INCIDENT,
    TIMEOUT_INCIDENT,
    EMPTY_LIST_INCIDENT,
    TYPE_MISMATCH_INCIDENT,
]
