# Storage

This directory contains the minimal persistence layer for the auditable final answer chain.

## Files

- `schema.py`: SQLite schema statements and expected MVP table set.
- `repository.py`: small repository metadata contract.
- `sqlite.py`: `SQLiteRunRepository` implementation for saving and loading run bundles.

## Boundary

Storage persists only the final audit chain: run metadata, evidence items, answer output, claims,
citations, warnings, and optional debug artifacts. It intentionally avoids separate tables for
provider calls, draft answers, evaluations, or intermediate timeline objects until those shapes need
to be queried independently.
