# Overlay for Part 03 — `app-integration` branch only

- `PreviewPayload` also carries `result_ascii` (Part 31, B12); `preview_json()` is the worker-safe wrapper.
- `result_kind` (`scalar | solution_set | relation | matrix | sequence | none`) is added by Part 31.
- Measure p50/p95 on the **golden set** (Part 33), record both in the changelog, and only thread `with_steps=False` if
  p95 exceeds **300 ms warm**.
- `preview.result_latex == solve.result_latex` must hold for **every golden case**.
- Invalid or incomplete input returns structured `invalid_input` through `preview_json`; nothing raises.
- Limits apply through `validate_query` (Part 31).
