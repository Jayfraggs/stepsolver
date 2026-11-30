# Part 28 — Public API consolidation, CLI, embedding, release checklist (do last)

**Goal:** tidy and document the final public surface after Parts 29–34 define the contract pieces.
**Depends on:** 29–34 and whichever topic parts are done.

## Public API
`solve`, `explain`, `preview`, `analyze_function`, `graph`, `convert`, `verify_candidate`, `parse`,
`format_ascii/latex`, `capabilities`, `warmup`, plus the JSON entry points `solve_json`/`preview_json`. All take
`SolveOptions`; results are typed immutable objects with `to_payload()`. `__all__` is explicit and tested.
The JSON contract itself (schemas, `SCHEMA_VERSION`, request/response shapes, errors) is defined in Parts 29–31;
this part only checks it is complete and documented.

## CLI
`stepsolver solve|explain|preview|analyze|graph|convert|bench`, flags `--result-only`, `--domain`, `--variable`,
`--precision`, `--json`, `--svg`. Exit codes map to statuses/errors.

## Embedding
Pure Python + SymPy; lazy imports; documented import-time and cold-start budget; no global mutable state beyond
caches with a clear-hook; not thread-safe (documented); spawn-safe/picklable entry points. `docs/embedding.md`
covers worker pools, warmup, memory recycling, and use from another process.

## Security and limits
No `eval`; MathJSON and ASCII both pass `validate_query`; per-request limits from `capabilities().limits`; fuzz the
parser, the MathJSON reader and the payload encoder.

## Web branch policy
UI adapters (Pyodide, FastAPI demo) live only in the `web-runtime` branch and consume the JSON contract. A test on
`main` fails if `src/` imports a web framework.

## Release checklist
Version, `CHANGELOG.md` "Contract changes", licence/notices check, provenance review, capability matrix review,
schemas re-exported and drift-checked, golden suite green, benchmark report attached, git tag created.

## Acceptance
Another developer can integrate from the README and `docs/` alone.
