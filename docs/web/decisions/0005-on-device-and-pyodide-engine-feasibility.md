# ADR 0005 — On-Device / In-Browser Pyodide Engine vs Calc-Service Feasibility (Web)

- **Status:** Accepted (Spike Decision — No Production Code Changes)
- **Date:** 2026-12-02

## Context

`web-runtime` runs StepSolver through two runtime transports defined in ADR 0004:
1. **Default Server Transport (`runtime.mjs` -> FastAPI `/api/*`):** Native CPython engine hosted locally or behind `calc-service`.
2. **Static Pages Worker (`browser-runtime.mjs` + `browser-worker.mjs` -> `stepsolver.browser`):** Client-side Pyodide WebAssembly (`v0.27.7`) inside a dedicated Web Worker, used on GitHub Pages.

W12 evaluates the empirical footprint, latency, SymPy compatibility, runtime hygiene, and maintenance trade-offs of keeping the server transport as default versus moving entirely to client-side Pyodide WASM execution.

## Measured Host Engine Baseline (Linux x86_64 VM, Python 3.12)

All measurements below were collected directly on the repository codebase without modifying production code:

- **Package & dependency footprint:**
  - Core `stepsolver` Python package (excluding `web_assets/`): **1.86 MB uncompressed / 0.41 MB zipped** (`0` native `.so` extensions).
  - `sympy 1.14.0`: **25.60 MB installed / 5.91 MB zipped** (`0` native `.so` extensions).
  - `mpmath 1.3.0`: **1.86 MB installed / 0.50 MB zipped** (`0` native `.so` extensions).
  - Combined pure-Python core (`stepsolver` + `sympy` + `mpmath`): **29.32 MB installed / ~6.82 MB zipped** (`0` compiled extensions).
  - Optional web server dependencies (`pydantic` 1.90 MB + compiled `pydantic_core` 5.15 MB + `fastapi` 0.78 MB): **not** imported by `src/stepsolver/browser.py` (`capabilities_json`, `preview_mathjson_json`, `solve_mathjson_json`). Note: `frontend/browser-worker.mjs` currently still calls `pyodide.loadPackage("pydantic")` during worker boot even though `stepsolver.browser` requires no Pydantic runtime dependency.
- **Startup, warm execution & RSS memory (`stepsolver.browser` on host CPython 3.12):**
  - Cold `import stepsolver.browser` (incl. SymPy initialization): **915.73 ms** cold filesystem cache / **406.59 ms** warm OS page cache (**57.80 MB** RSS after import).
  - All 54 Appendix B golden cases (`frontend/fixtures/golden_cases.json`) parsed through `@cortex-js/compute-engine` + `adaptRowsToMathJson` -> `preview_mathjson_json`:
    - `p50` warm preview latency: **2.94 ms**
    - `p95` warm preview latency: **121.20 ms**
    - Max warm preview latency: **181.43 ms**
    - Peak process RSS: **60.61 MB**
  - Representative 10-case `solve_mathjson_json` average: **8.66 ms** (max **21.82 ms**).
- **Concurrency & isolation audit (`src/stepsolver/`):**
  - Static search confirms **`0` usages** of `threading`, `signal`, `multiprocessing`, `ThreadPool`, or `ProcessPool` inside core `src/stepsolver/`.
  - `src/stepsolver/isolated_runner.py` already provides a spawn-safe, single-request, zero-global-state `stdin`/`stdout` JSON worker boundary (`parse_isolated_request` / `solve_isolated`).

## Trade-offs: Server FastAPI (`runtime.mjs`) vs Browser Pyodide (`browser-worker.mjs`)

| Dimension | Local/Server FastAPI (Default) | Browser Pyodide Web Worker (`v0.27.7`) |
| --- | --- | --- |
| **Cold start** | Immediate HTTP readiness (~407–920 ms server import once) | Multi-second WASM + SymPy wheel fetch/compile (`RUNTIME_STEPS` 1–6; unmeasured on real mobile Safari/Chrome in this VM) |
| **Warm preview latency** | **2.94 ms p50** / 121.2 ms p95 over local loopback | Expect ~3x–8x native slower under WASM interpreter overhead (not benchmarked live in headless Chromium on this offline VM) |
| **Memory & lifecycle** | Process-isolated server + bounded workers (`isolated_runner`) | Single WASM linear heap inside browser tab; subject to tab eviction / OOM on constrained devices |
| **Offline capability** | Requires reachable server (`OfflineSolveQueue` + `IndexedDB` cover offline edits/cached solutions) | Full offline solve once browser cache + Service Worker / cached wheels are warmed |
| **Engine updates** | Instant backend deploy (`stepsolver` version bump) | Cache-busted wheel URL (`__STEPSOLVER_WHEEL_VERSION__`) + CDN Pyodide version pinning |

## Engine Pack Requests (For Future Pyodide / Worker Hardening)

1. **Lazy SymPy submodule imports:** Keep `stepsolver.browser` import latency well below `400 ms` on native hosts so WASM cold start stays tolerable (`currently ~407–916 ms` host).
2. **Drop unused Pydantic load in static worker:** `stepsolver.browser` does not import `pydantic`; removing `pyodide.loadPackage("pydantic")` in a future optimization change would shed native/WASM wheel startup overhead (~7 MB uncompressed).
3. **Preserve no-threads / no-signals contract:** Keep core derivation modules free of `threading`/`signal`/`multiprocessing` so Web Workers and WASM sandboxes remain deterministic.
4. **Worker recycling & memory caps:** Reuse `stepsolver.isolated` limits inside long-lived Web Workers or recycle worker instances after N heavy symbolic solves to prevent unbounded WASM heap growth.

## Decision & Go/No-Go

- **Decision:** Keep **Server / FastAPI (`runtime.mjs`) as the default Web transport** (`GO` for keeping dual-runtime static Pages support as secondary; **`NO-GO`** for replacing the default server architecture with mandatory client-side WASM).
- **Production code changes in W12:** None. Any follow-up (such as removing the unused `pydantic` load in `browser-worker.mjs`) is deferred behind an explicit owner decision.
