# ADR 0007 — Proxy Endpoints and Capabilities Contract

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

The mobile client never talks to the StepSolver engine directly; it talks to a Fastify proxy sitting in front of a FastAPI `calc-service`. Those proxy endpoints are not yet documented in this repo, and `M02`/`M06` depend on stable endpoint shapes.

## Decision

Define the provisional v1 proxy HTTP contract (to be mirrored by local MSW mocks in `M06` and reconciled with the Fastify proxy when deployed):

1. `GET /v1/capabilities`
   - Returns `{ schema_version: number, engine_version: string, limits: { max_rows, request_bytes, expression_characters, ast_nodes, ast_depth, symbols, matrix_rows, matrix_columns, steps }, features: Record<string, boolean> }`.
2. `POST /v1/preview`
   - Request: `{ rows: MathJsonNode[], options?: { domain?: "real" | "complex", variable?: string, angle_mode?: "rad" } }`.
   - Response: `{ origin: "engine", payload: PreviewPayload }` (engine `PreviewPayload` untouched inside the envelope) or structured `{ schema_version, ok: false, error: { code: "invalid_input" | "limit_exceeded" | "timeout" | "internal_error", message, detail? } }`.
3. `POST /v1/solve`
   - Request: `{ rows: MathJsonNode[], options?: { domain?: "real" | "complex", variable?: string, angle_mode?: "rad" }, method?: string }`.
   - Response: `{ origin: "engine" | "llm", verified?: boolean, payload: SolvePayload }` (engine payload untouched; `llm` origin allowed **only** when the engine returned `status: "unsolved"` and never for invalid input, limits, or timeouts; `verified` comes strictly from the proxy/engine verification check).

- Unknown JSON fields are ignored; unknown `status` renders like `unsolved` without escalation; unknown `step.rule` renders as `"Next step"`.

## Consequences

- Unblocks `M02` (`useCapabilities`) and `M06` (live preview & solve flow) immediately with zero ambiguity.
- Keeps the engine payload strictly untouched inside the app envelope (`origin` vs `payload.source`).
