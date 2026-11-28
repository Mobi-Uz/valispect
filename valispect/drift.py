"""Drift detection module for identifying changes in schema structures."""

from typing import Any, Dict, List, Optional
from .schema import Schema


class SchemaDrift:
    """Encapsulates a single detected schema discrepancy."""

    def __init__(
        self,
        path: str,
        drift_type: str,
        expected: Optional[str] = None,
        actual: Optional[str] = None,
        message: str = "",
    ) -> None:
        self.path = path
        self.drift_type = drift_type
        self.expected = expected
        self.actual = actual
        self.message = message

    def __repr__(self) -> str:
        return f"SchemaDrift(path='{self.path}', type='{self.drift_type}', message='{self.message}')"


class DriftReport:
    """Contains the complete results of a schema drift comparison."""

    def __init__(self) -> None:
        self.drifts: List[SchemaDrift] = []

    def add(self, drift: SchemaDrift) -> None:
        self.drifts.append(drift)

    def has_drift(self) -> bool:
        return len(self.drifts) > 0

    def summary(self) -> str:
        if not self.drifts:
            return "No schema drift detected."
        lines = [f"Schema Drift Detected ({len(self.drifts)} issues):"]
        for d in self.drifts:
            lines.append(f"  - [{d.drift_type}] path '{d.path}': {d.message}")
        return "\n".join(lines)


def detect_drift(
    schema: Schema, data: Dict[str, Any], path_prefix: str = ""
) -> DriftReport:
    """Compares a dictionary structure against a target Schema to identify structural drift."""
    report = DriftReport()

    if not isinstance(data, dict):
        report.add(
            SchemaDrift(
                path=path_prefix or "$",
                drift_type="type_mismatch",
                expected="dict",
                actual=type(data).__name__,
                message=f"Expected dict at root, got {type(data).__name__}",
            )
        )
        return report

    schema_keys = set(schema.fields.keys())
    data_keys = set(data.keys())

    for key in schema_keys - data_keys:
        field = schema.fields[key]
        if field.required:
            full_path = f"{path_prefix}.{key}" if path_prefix else key
            report.add(
                SchemaDrift(
                    path=full_path,
                    drift_type="missing_key",
                    expected="present",
                    actual="absent",
                    message=f"Required key '{key}' is missing.",
                )
            )

    for key in data_keys - schema_keys:
        full_path = f"{path_prefix}.{key}" if path_prefix else key
        report.add(
            SchemaDrift(
                path=full_path,
                drift_type="unexpected_key",
                expected="absent",
                actual=type(data[key]).__name__,
                message=f"Unexpected key '{key}' detected.",
            )
        )

    for key in schema_keys & data_keys:
        field = schema.fields[key]
        value = data[key]
        full_path = f"{path_prefix}.{key}" if path_prefix else key

        if value is None:
            if not field.nullable:
                report.add(
                    SchemaDrift(
                        path=full_path,
                        drift_type="null_violation",
                        expected="non-null",
                        actual="None",
                        message=f"Field '{key}' is not nullable but received None.",
                    )
                )
            continue

        exp_types = field.expected_type
        if exp_types is not object:
            if not isinstance(value, exp_types):
                exp_str = (
                    ", ".join([t.__name__ for t in exp_types])
                    if isinstance(exp_types, tuple)
                    else exp_types.__name__
                )
                report.add(
                    SchemaDrift(
                        path=full_path,
                        drift_type="type_mismatch",
                        expected=exp_str,
                        actual=type(value).__name__,
                        message=f"Field '{key}' expected {exp_str}, got {type(value).__name__}.",
                    )
                )
                continue

        if field.nested_schema and isinstance(value, dict):
            sub_report = detect_drift(field.nested_schema, value, path_prefix=full_path)
            for d in sub_report.drifts:
                report.add(d)

        if field.item_schema and isinstance(value, (list, tuple, set)):
            item_exp = field.item_schema.expected_type
            for idx, item in enumerate(value):
                item_path = f"{full_path}[{idx}]"
                if item is None:
                    if not field.item_schema.nullable:
                        report.add(
                            SchemaDrift(
                                path=item_path,
                                drift_type="null_violation",
                                expected="non-null",
                                actual="None",
                                message=f"Item at {item_path} is not nullable but received None.",
                            )
                        )
                elif item_exp is not object and not isinstance(item, item_exp):
                    item_exp_str = (
                        ", ".join([t.__name__ for t in item_exp])
                        if isinstance(item_exp, tuple)
                        else item_exp.__name__
                    )
                    report.add(
                        SchemaDrift(
                            path=item_path,
                            drift_type="type_mismatch",
                            expected=item_exp_str,
                            actual=type(item).__name__,
                            message=f"Item at {item_path} expected {item_exp_str}, got {type(item).__name__}.",
                        )
                    )

    return report
