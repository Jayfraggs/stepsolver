# App-integration addendum to the shared context (paste after the main context, `app-integration` branch only)

## Integration context (the engine's first consumer; full detail in `reference/stepsolver_engine_work_list.md`)
The first consumer is a React Native study app: a MathLive editor produces **MathJSON** (one expression per row),
a FastAPI calc-service imports this package **as a library** inside a pool of long-lived worker processes, and
the app persists engine steps on-device. The engine infers the operation from the problem. Consequences:
- The public surface is JSON-in/JSON-out (`solve_json`, `preview_json`, `capabilities`, `verify_candidate`,
  `warmup`) and must **never raise**. Every payload has an exported JSON Schema and golden tests.
- Wire statuses are the existing ones (`exact`, `unsolved`, `undefined`, `divergent`, ... confirm in
  `presentation.py`). **Only `unsolved` (valid input the engine cannot do) may trigger the app's LLM fallback.**
  Invalid input -> `error.code = invalid_input`; limit violations -> `limit_exceeded`; timeouts belong to the
  worker pool. None of those may ever be reported as `unsolved`.
- A keypad key is enabled iff `capabilities().features[<FeatureId>]` is true, and a flag may be true only when
  all its golden cases pass in CI. Never flip a flag on belief.
- Additive payload fields are fine. Removing, renaming, retyping or changing the meaning of a field bumps
  `SCHEMA_VERSION` and needs a changelog "Contract changes" entry.
- The engine is not thread-safe (one request at a time per process). No `signal.alarm`. Entry points must be
  picklable and spawn-safe (`__main__` guard).
- Step `rule` ids are a public contract: stable, documented, never silently renamed.
- Decisions D1-D10 are in `00_DECISIONS.md`: apply the recommended default unless the owner overrides, and
  record it in `docs/decisions/`.

## Definition of done for any new feature (so the app's keys light up automatically)
1. FeatureId exists in the shared list (`reference/...` Appendix A); tell the owner if a new id is needed.
2. Canonical MathJSON and its inference rule are in `docs/mathjson-contract.md`.
3. Golden cases exist (with `mathjson_rows`, expectation computed independently of the engine, correct `compare`
   mode, `expect_status`).
4. Steps have stable `rule` ids, `explanation_parts` (text vs latex), before/after LaTeX, notes/constraints.
5. A verification path exists (Part 32) with wrong-candidate tests.
6. Limits are considered (`validate_query`), `reason_code`s defined, no exception escapes `solve_json`.
7. The capability flag flips only when every golden case for the feature passes in CI.
8. Schemas re-exported; `SCHEMA_VERSION` bumped only on a breaking shape change; changelog updated.
9. Tag a release (the app pins by git tag).
10. If a keypad key/template is needed, say so in the report.

