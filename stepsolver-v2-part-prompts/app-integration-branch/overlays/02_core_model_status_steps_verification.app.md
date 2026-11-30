# Overlay for Part 02 — `app-integration` branch only

Apply on top of `main-branch/02_core_model_status_steps_verification.md`.

- **The wire statuses and `reason_code` are the contract with the app.** Only `status: "unsolved"` may trigger the
  app's LLM fallback. Invalid input -> `error.code = invalid_input`; limit violations -> `limit_exceeded`; neither (nor
  a timeout) may ever be reported as `unsolved`.
- **Timeouts belong to the app's worker pool** (`error.code = timeout`). In app mode do not set `time_budget_ms`, never
  rely on in-engine wall-clock timeouts, and never use `signal.alarm`.
- **`options.angle_mode` accepts only `"rad"` in v1** (D6): any other value is `invalid_input`. Degrees enter only through
  the `°`/DMS markers converted at parse time (Part 06 overlay).
- Every mapping-table row in Part 02 has a test, and `solve_json`/`preview_json` must never raise (Part 31).
- `docs/rule-ids.md` is a public contract: step `rule` ids are stable and renamed only with a changelog entry.
