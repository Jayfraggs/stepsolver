# Part 28 — Public API, CLI, embedding and release checklist (do last)

**Goal:** a stable, documented, engine-only public surface.
**Depends on:** all topic parts you have built.

## Public API
`solve`, `explain`, `preview`, `analyze_function`, `graph`, `convert`, `practice`, `hint`, `check_step`, `parse`,
`format_ascii/latex`; all take `SolveOptions`; results are typed immutable objects with `to_payload()`.
`__all__` is explicit and tested.

## JSON payloads (`schema_version`)
Versioned payloads covered by golden-file tests: solve payload (status, result view, domain, restrictions, steps,
alternatives, completeness), function-analysis payload, graph-scene payload, scene descriptors, practice payload,
error payload with stable codes. Breaking changes bump the version and need a migration note. No SymPy types or
NaN/Infinity in payloads (use explicit tagged values). Ship JSON Schemas for them.

## CLI
`<pkg> solve|explain|preview|analyze|graph|convert|practice|bench`, flags `--result-only`, `--domain`, `--angle`,
`--precision`, `--time-budget`, `--json`, `--svg`. Exit codes map to statuses/errors.

## Embedding
Pure Python + SymPy; lazy imports; documented import-time budget; no global mutable state beyond caches with a
clear hook; not thread-safe (documented); deterministic output. `docs/embedding.md` covers use from another process
and from an embedded Python runtime.

## Security and limits
No `eval`; input length/nesting limits; per-request work caps; optional isolation runner; fuzz the parser and the
payload encoder.

## Web branch policy
UI/Pyodide adapter work lives only in the `web-runtime` branch and consumes the JSON payloads. A test on `main` fails
if `src/` imports a web or HTTP framework.

## Release checklist
Version, changelog, licence/notices check, provenance review, capability matrix review, benchmark report attached,
gate green.

## Acceptance
Another developer can use the engine from the README alone; payload tests prove stability.
