# ADR 0001 — Web Branch Isolation and Shared Keypad Specification

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

`main` is strictly engine-only (`tests/test_engine_only_split.py`). The user requires the Photomath-style keypad to be built simultaneously on both Android/mobile (`mobile-client`) and Web (`web-runtime`), with neither keypad branch merged into `main`.

## Decision

- Keep all Web runtime, FastAPI adapter, Pyodide worker, frontend assets, and web keypad code exclusively on `web-runtime` (never merged to `main`).
- Mirror the mobile keypad specification (`KeyDef` IDs, 4 pages `Basic | Functions | Trig | Calculus`, `FeatureId` capability gating, MathLive LaTeX insert templates, stub behavior, and accessibility semantics) between `mobile-client` and `web-runtime` so both surfaces expose identical mathematical capabilities.

## Consequences

- `main` remains pure Python + SymPy with zero web framework or asset pollution.
- Any engine updates can be merged from `main -> web-runtime`, while web code never flows upstream to `main`.
