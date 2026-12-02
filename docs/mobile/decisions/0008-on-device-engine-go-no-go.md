# ADR 0008 — On-Device Engine Integration Decision (Go / No-Go)

- **Status:** Accepted (`NO-GO` for Mobile v1; Server Remains Default)
- **Date:** 2026-12-02
- **Evidence:** [`on-device-engine-spike.md`](./on-device-engine-spike.md)

## Context

`M12` evaluated whether to embed and execute the StepSolver Python + SymPy engine directly on mobile devices (via Chaquopy on Android, Python-for-Android `p4a`, or Pyodide inside a React Native WebView) instead of or alongside the remote FastAPI `calc-service` proxy ([ADR 0007](./0007-proxy-endpoints-and-capabilities.md)).

## Decision

- **Recommendation: `NO-GO` for shipping an on-device Python/WASM solver in Mobile v1.**
- **`calc-service` remains the sole default solve & live-preview execution backend.**
- **Do not integrate Chaquopy, Python-for-Android, or Pyodide into `clients/mobile/` without an explicit owner decision revisiting this ADR.**

## Rationale

1. **App footprint & memory budget impact:** Bundling `sympy 1.14.0` (`25.60 MB` raw / `5.91 MB` zipped) + `stepsolver` (`1.86 MB` raw / `0.41 MB` zipped) + `mpmath` (`1.86 MB` raw / `0.50 MB` zipped) plus a Python or Pyodide WASM runtime adds an estimated `~20–45 MB` unpacked footprint and pushes mobile peak RSS well beyond the `~60 MB` host Python baseline alongside React Native and MathLive WebView.
2. **Cold start & cross-platform parity:** Host CPython `import stepsolver.browser` alone measures `406.59–915.73 ms`; Chaquopy and `p4a` omit iOS completely while Pyodide adds multi-second WebView WASM initialization and higher battery/thermal cost under sustained preview keystrokes.
3. **Existing offline resilience covers primary workflows:** Mobile already provides offline MathLive editing ([ADR 0003](./0003-offline-mathlive-bundling.md)), local SQLite step/history persistence ([ADR 0004](./0004-persistence-for-steps-and-history.md)), and `OfflineSolveQueue` automatic flush on reconnect (`M08`), limiting offline pain to users needing instant new symbolic derivations with zero connectivity.

## Revisit Criteria (Future Conditional `GO`)

If offline symbolic solving becomes a P0 product requirement, revisit **Pyodide in an isolated WebView Worker** (cross-platform Android + iOS, reusing `stepsolver.browser` with `pydantic` stripped) **only after** the engine pack satisfies the four requirements in Section 4 of the spike report (`< 350 ms` lazy import budget, enforced zero-thread/signal lint gate, Pydantic-free core entry points, and SymPy cache recycling) and physical ARM64/iOS Jetsam testing validates battery and memory behavior.
