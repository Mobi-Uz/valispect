# Valispect

> **Structural Schema Validation, Drift Detection, and Contract Auditing for Python Data Structures.**

Valispect is a lightweight, zero-dependency Python 3.12 tool designed to infer schemas, detect data drift, and enforce invariants across dictionary data models, execution payloads, and configuration trees.

## Features

- **Schema Inference**: Automatically generate structural contracts from sample Python objects.
- **Drift Detection**: Compare payload snapshots against reference schemas or historical instances to pinpoint added, removed, or mutated types.
- **Structural Invariants**: Validate nested data structures against strict type, range, pattern, and presence assertions.
- **Pure Standard Library**: Zero external dependencies required.

## Quick Start

```python
from valispect import Schema, detect_drift, validate

# 1. Infer a schema
sample = {"id": 101, "name": "Alice", "tags": ["admin", "user"], "active": True}
schema = Schema.infer(sample)

# 2. Detect schema drift
incoming = {"id": 102, "name": "Bob", "tags": [123], "role": "editor"}
drift = detect_drift(schema, incoming)

if drift.has_drift():
    print(drift.summary())

# 3. Validate invariants
errors = validate(incoming, schema)
```

## Running Tests

Execute the unit tests using standard Python unittest:

```bash
python -m unittest discover -v
```
