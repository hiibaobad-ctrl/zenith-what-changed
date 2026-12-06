# Zenith Scientific Evaluation

## E043 — SQLite RETURNING Compatibility

Status: VALIDATED
Protocol: RETROSPECTIVE_RECONSTRUCTION
Pre-registered: No

### Objective

Evaluate RETURNING compatibility across SQLite versions,
ordinary tables and FTS5 virtual tables.

### Experimental design

- Runtime versions: 3.34.1, 3.35.0, 3.45.1
- Table types: ordinary, virtual_fts5
- Operations: INSERT, UPDATE, DELETE
- Total cases: 18

### Results

- Supported operations: 8
- Rejected operations: 10
- Invariants passed: 18
- Invariants failed: 0

### Reproducibility

See:
- protocols/e043_protocol.json
- e043_historical_comparison.py
- e043_freeze.py
- results/e043_historical_comparison.json
- results/e043_freeze_record.json
- runtimes/runtime_manifest.json

Runtime binaries are not committed.
Their download locations and SHA-256 fingerprints
are preserved in the runtime manifest.

### Limitations

This experiment establishes behavior only for the
tested SQLite versions, table types and operations.

It does not establish factual correctness or
scientific superiority of Zenith's reasoning system.

The protocol is a retrospective reconstruction,
not a preregistered protocol.
