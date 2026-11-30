# M06 — Live preview and solve flow

**Goal:** a fast, calm live preview while typing and a clean solve request path. **Depends on:** M04, M05.

## Client
- Service client generated from the engine JSON Schemas (preview, solve, capabilities, request, error). Use the existing proxy
  API; if it is undocumented, define it in M01 and record it.
- Trailing debounce about 250 ms; cancel the in-flight request with `AbortController` on new input; sequence numbers so stale
  responses are dropped; never preview empty or incomplete rows (placeholders present or `incomplete`): show nothing rather than an error.
- Wrap the engine payload untouched in the app envelope; use `origin` ("engine" | "llm") for the source. Ignore unknown fields; an
  unknown `status` is shown like `unsolved` without escalation.
- LRU cache of preview results keyed by canonical rows + options (retyping after backspace costs no request).

## States (state machine, tested)
`idle | typing | loading` (spinner only after about 150 ms, no flicker) `| result | unsolved | invalid_input | limit_exceeded |
timeout | offline | unknown_status`. `invalid_input` is subtle while typing (no red flashes); `limit_exceeded` explains the expression is
too large; `timeout` offers retry; `offline` disables preview and keeps history usable.

## Result card
Render `result_latex`; tap to switch between exact and `alternative_latex` (decimal) when present; show `reason` for `unsolved`;
the "AI" origin is labelled as such and shows a verified badge **only** when the proxy says it was verified (never inferred
client-side). Show Solution is enabled whenever the status allows steps.

## Mock service
A local mock (MSW or similar) seeded from the golden cases so the UI can be developed and tested without the real service.
Options: the angle mode is fixed to radians (no UI); expose a real/complex domain toggle only if the product asks.

## Tests
State-machine tests, debounce/cancel/stale tests, cache tests, tolerance tests (unknown field/status/rule), mock-driven e2e.

## Acceptance
Typing `12+7\cdot3` shows `33` live; every status renders sensibly; no stale result ever overwrites a newer one.
