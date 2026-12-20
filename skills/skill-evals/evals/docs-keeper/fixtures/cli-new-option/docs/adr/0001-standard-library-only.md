# 1. Standard library only

Status: accepted (2026-11-18)

## Context
The tool runs on locked-down machines where installing packages is not allowed.

## Decision
Use only the Python standard library.

## Consequences
CSV parsing uses the `csv` module; no pandas.
