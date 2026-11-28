"""Comprehensive tests for Valispect module."""

import unittest
from valispect import (
    Field,
    Schema,
    detect_drift,
    validate,
    assert_valid,
    ValidationError,
)


class TestValispectInference(unittest.TestCase):
    def test_infer_simple_schema(self):
        sample = {
            "name": "Valispect",
            "version_code": 1,
            "active": True,
            "score": 98.5,
        }
        schema = Schema.infer(sample)
        self.assertIn("name", schema.fields)
        self.assertIn("version_code", schema.fields)
        self.assertEqual(schema.fields["name"].expected_type, str)
        self.assertEqual(schema.fields["version_code"].expected_type, int)
        self.assertEqual(schema.fields["score"].expected_type, float)

    def test_infer_nested_schema(self):
        sample = {
            "user": {
                "id": 42,
                "email": "user@example.com",
            },
            "tags": ["python", "validation"],
        }
        schema = Schema.infer(sample)
        self.assertIsNotNone(schema.fields["user"].nested_schema)
        user_schema = schema.fields["user"].nested_schema
        assert user_schema is not None
        self.assertEqual(user_schema.fields["id"].expected_type, int)
        self.assertIsNotNone(schema.fields["tags"].item_schema)
        tags_item = schema.fields["tags"].item_schema
        assert tags_item is not None
        self.assertEqual(tags_item.expected_type, str)


class TestValispectDrift(unittest.TestCase):
    def setUp(self):
        self.schema = Schema.infer(
            {
                "id": 10,
                "name": "Widget",
                "settings": {"enabled": True},
                "items": [1, 2, 3],
            }
        )

    def test_no_drift(self):
        payload = {
            "id": 11,
            "name": "Gadget",
            "settings": {"enabled": False},
            "items": [4, 5],
        }
        report = detect_drift(self.schema, payload)
        self.assertFalse(report.has_drift())
        self.assertEqual(len(report.drifts), 0)

    def test_missing_and_extra_keys(self):
        payload = {
            "id": 12,
            "settings": {"enabled": True},
            "extra_field": "surprise",
        }
        report = detect_drift(self.schema, payload)
        self.assertTrue(report.has_drift())
        drift_types = [d.drift_type for d in report.drifts]
        self.assertIn("missing_key", drift_types)
        self.assertIn("unexpected_key", drift_types)

    def test_type_mismatch(self):
        payload = {
            "id": "not-an-int",
            "name": "Widget",
            "settings": {"enabled": True},
            "items": ["string_item"],
        }
        report = detect_drift(self.schema, payload)
        self.assertTrue(report.has_drift())
        self.assertIn("type_mismatch", [d.drift_type for d in report.drifts])

    def test_null_violation(self):
        payload = {
            "id": None,
            "name": "Widget",
            "settings": {"enabled": True},
            "items": [1],
        }
        report = detect_drift(self.schema, payload)
        self.assertTrue(report.has_drift())
        self.assertIn("null_violation", [d.drift_type for d in report.drifts])


class TestValispectValidation(unittest.TestCase):
    def test_validate_and_assert(self):
        schema = Schema(
            {
                "host": Field(str, required=True),
                "port": Field(int, required=True),
            }
        )

        valid_config = {"host": "localhost", "port": 8080}
        invalid_config = {"host": "localhost", "port": "8080"}

        errors = validate(valid_config, schema)
        self.assertEqual(len(errors), 0)

        errors_invalid = validate(invalid_config, schema)
        self.assertEqual(len(errors_invalid), 1)

        assert_valid(valid_config, schema)
        with self.assertRaises(ValidationError):
            assert_valid(invalid_config, schema)

    def test_schema_to_dict(self):
        schema = Schema.infer({"key": "val"})
        d = schema.to_dict()
        self.assertIn("key", d)
        self.assertEqual(d["key"]["type"], "str")


if __name__ == "__main__":
    unittest.main()
