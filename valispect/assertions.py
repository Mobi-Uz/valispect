"""Validation execution and custom error handling for Valispect."""

from typing import Any, Dict, List
from .drift import detect_drift
from .schema import Schema


class ValidationError(Exception):
    """Raised when data fails validation against a Schema."""

    def __init__(self, message: str, errors: List[str]) -> None:
        super().__init__(message)
        self.errors = errors


def validate(data: Dict[str, Any], schema: Schema) -> List[str]:
    """Validates data against a schema, returning a list of validation error messages."""
    report = detect_drift(schema, data)
    return [d.message for d in report.drifts]


def assert_valid(data: Dict[str, Any], schema: Schema) -> None:
    """Enforces that data matches schema, raising ValidationError if drift occurs."""
    errors = validate(data, schema)
    if errors:
        msg = f"Data validation failed with {len(errors)} error(s):\n" + "\n".join(
            f" - {err}" for err in errors
        )
        raise ValidationError(msg, errors)
