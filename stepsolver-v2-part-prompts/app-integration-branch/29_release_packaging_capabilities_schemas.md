# Part 29 — Release, `capabilities()` and JSON Schema export (work list B1, B2, B3)

**Branch:** `app-integration` only (see `00_BRANCH_SETUP.md`).

**Goal:** the app can pin a tag, discover which features work, and generate types from exported schemas.
**Depends on:** 01, 02. **Reference:** `reference/stepsolver_engine_work_list.md` §5 B1–B3, Appendix A.

## B1 — Release and packaging
- Version bumped (e.g. `0.2.0`); `stepsolver.__version__` read via `importlib.metadata` (single source of truth).
- `stepsolver.SCHEMA_VERSION` (int, starts at 1), exported in `__all__`. Bump **only** on breaking shape changes;
  additive optional fields need only a changelog line.
- `CHANGELOG.md` with a "Contract changes" heading per release.
- `pip install "stepsolver @ git+https://github.com/Jayfraggs/stepsolver.git@<tag>"` works in a clean venv on
  Python 3.12/3.13/3.14 **without** web extras; `py.typed` shipped; LICENSE and THIRD_PARTY_NOTICES retained.
  Add a CI job that does exactly this install and imports the package.

## B2 — `capabilities()`
- Returns a frozen dataclass/dict: `schema_version`, `engine_version`, `limits` (from `DEFAULT_ISOLATED_LIMITS`
  plus new `max_rows`, suggested 8; keys `request_bytes`, `expression_characters`, `ast_nodes`, `ast_depth`,
  `symbols`, `matrix_rows`, `matrix_columns`, `steps`, ...), and `features` with **exactly** the FeatureIds of
  Appendix A plus `trig_reciprocal` (D1).
- Flags live in a **checked-in table**, not computed at runtime. All start `false` (M1).
- CI test: every FeatureId present; **every true flag has all its golden cases passing**; every false flag has
  at least one golden case (stubs stay tested); optional strict mode flags a stale false that now passes.

## B3 — JSON Schema export
- `scripts/export_schemas.py` (dev-only `pydantic` via `TypeAdapter(...).json_schema()`; verify it copes with
  `slots`/`kw_only` dataclasses; pydantic is **not** a runtime dependency) writes deterministic files in
  `schema/`: `solve_payload`, `preview_payload`, `capabilities`, `request`, and the error payload (after Part 31).
  Sorted keys, trailing newline.
- CI regenerates and runs `git diff --exit-code schema/`.
- Every payload produced by the golden run validates against its schema (`jsonschema` in tests).
- Field docs in the schema: what `SolvePayload.source` means, and when `result_latex` is null.

## Tests / acceptance
Install-from-git CI job green on 3 Python versions; capability-honesty test in place (initially all false);
schemas committed and drift-checked; `docs/releasing.md` explains tagging and the contract-change policy.
