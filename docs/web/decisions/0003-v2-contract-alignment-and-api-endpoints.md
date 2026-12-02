# ADR 0003 — V2 Contract Alignment and Web API Endpoints

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

Restored `src/stepsolver/web.py` targets V1 `SolveResponse` with `extra="forbid"` and only exposes `POST /api/solve`. Meanwhile `main` now produces V2 `SolvePayload` (`schema_version=1`, `status` including `"numeric"`, `reason_code`, `explanation_completeness`, `matrix_data`, `scenes`) and `PreviewPayload` (`docs/schemas/preview.schema.json`). The keypad also requires capability flags and live preview.

## Decision

- Restore the `web` optional dependency group (`fastapi`, `pydantic`, `uvicorn`) in `pyproject.toml` on `web-runtime` only (starting in the next part, never merged to `main`).
- Update `web.py` and `browser.py` on `web-runtime` to align with `docs/schemas/{solve,preview,error}.schema.json` and expose:
  - `GET /api/capabilities` (provisional feature map aligned with Appendix A + `trig_reciprocal`, synced with `mobile-client`)
  - `POST /api/preview` (calls `Solver().preview(...)` / `preview_mathjson_json(...)`)
  - `POST /api/solve` (passes V2 `SolvePayload` fields cleanly)
- Update `web_assets/app.js` consumer logic to match mobile rules: ignore unknown fields, render unknown `status` like `unsolved`, render unknown `step.rule` as `"Next step"`, and support `"numeric"` status + `alternative_latex`.

## Consequences

- Keeps `web-runtime` and `mobile-client` on the same engine JSON contracts and capability model.
