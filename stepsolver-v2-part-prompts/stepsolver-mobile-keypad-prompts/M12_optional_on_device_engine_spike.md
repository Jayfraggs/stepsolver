# M12 — Optional: on-device engine feasibility spike

**Goal:** decide, with evidence, whether to run the engine on the phone instead of (or beside) the calc-service. Server stays the
default; do not integrate anything without an owner decision. **Depends on:** M01.

- Evaluate: Chaquopy on Android, Python-for-Android, and Pyodide inside a WebView.
- Measure for each: app size delta, cold start, warm preview latency on the golden set, peak memory, SymPy compatibility,
  background-kill behaviour, battery, build complexity, update path for engine tags.
- Report offline benefits vs maintenance cost, and list what the engine would need (import-time budget, no threads or signals,
  spawn-safe entry points, memory recycling) as requests for the engine pack.
- Deliver an ADR with a recommendation and a go/no-go.

## Acceptance
`docs/mobile/decisions/` contains the spike report and ADR; no production code changes.
