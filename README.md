# core-skeleton

An empty, generic Python skeleton for a modular core. Interfaces describe where
implementations can go; they do not perform useful work.

## Layout

- `src/core/policy`: approval decisions
- `src/core/tasks`: queued work
- `src/core/agents`: worker registration and routing
- `src/core/memory`: notes
- `src/core/library`: filed items
- `src/core/ingestor`: input normalization
- `src/core/connectors`: extensions
- `src/core/audit`: event recording
- `config.example.toml`: placeholder settings

## Tests

From the repository root, run `python -m unittest discover -s tests -v`.
The tests require only the Python standard library and import every module.

This is a skeleton, not production software. It has no persistence, service
integration, or enforcement. Implement and review each interface before use.

Licensed under Apache-2.0. The license permits commercial use. No trademark
rights are granted.
