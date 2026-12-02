# M12 Spike Report — On-Device Python Engine Feasibility (Mobile)

- **Branch:** `mobile-client` (never merged to `main`)
- **Date:** 2026-12-02
- **Scope:** Empirical engine baseline from this repository + architectural comparison across **Chaquopy (Android)**, **Python-for-Android (`p4a`)**, and **Pyodide inside a React Native WebView**. No production code changed.

## 1. Empirical Engine Baseline (Measured on Repository Host VM, Python 3.12)

Because `chaquopy`, `p4a`, `buildozer`, and a physical mobile device / Android AVD (`adb devices` empty) are not present on this Linux VM, device-specific APK/IPA deltas and ARM64 frame/thermal numbers are not fabricated. Instead, the pure engine metrics below were measured directly on the repository:

| Metric | Measured Value | Notes |
| --- | --- | --- |
| Core `stepsolver` Python size (excl. `web_assets/`) | **1.86 MB raw / 0.41 MB zipped** | `0` compiled `.so` extensions |
| `sympy 1.14.0` installed size | **25.60 MB raw / 5.91 MB zipped** | `0` compiled `.so` extensions |
| `mpmath 1.3.0` installed size | **1.86 MB raw / 0.50 MB zipped** | `0` compiled `.so` extensions |
| Combined core pure-Python bundle | **29.32 MB raw / ~6.82 MB zipped** | Excludes server-only `fastapi`, `pydantic` (`1.90 MB`), `pydantic_core` (`5.15 MB`) |
| Cold `import stepsolver.browser` | **915.73 ms** cold OS cache / **406.59 ms** warm cache | Dominated by SymPy import graph |
| Host RSS after import | **57.80 MB** | Linux x86_64 CPython 3.12 process |
| 54-case golden warm `preview_mathjson_json` | **p50 = 2.94 ms**, **p95 = 121.20 ms**, **max = 181.43 ms** | Run across all 54 `golden_cases.json` inputs via `@cortex-js/compute-engine` + adapter |
| 10-case representative warm `solve_mathjson_json` | **avg = 8.66 ms**, **max = 21.82 ms** | Includes full step derivation + LaTeX formatting |
| Peak host RSS across benchmark | **60.61 MB** | Single-process sequential run |
| Threads / signals / subprocesses in `src/stepsolver/` | **0** | Static search across `src/stepsolver/` finds zero `threading`, `signal`, `multiprocessing` imports |

## 2. Runtime Comparison Matrix

| Dimension | Chaquopy (Android only) | Python-for-Android (`p4a`) | Pyodide in React Native WebView |
| --- | --- | --- | --- |
| **Platform coverage** | Android only (leaves iOS without an engine or requires separate iOS PythonKit/Swift build) | Android only; Kivy/JNI toolchain assumptions fight React Native CLI builds | Cross-platform (Android Chromium WebView + iOS `WKWebView`) |
| **App size delta** | Large: CPython stdlib + per-ABI `.so` (~15–25 MB per ABI, or ~35–50 MB universal) + ~7 MB zipped `stepsolver`+`sympy`+`mpmath` (~25–30 MB unpacked) | Similar or larger (`libpython3.so` + recipe libs per ABI + pure Python packages) | Uncompressed WASM runtime + SymPy wheels bundled locally (or first-run download); zero per-ABI native builds, ~20–35+ MB bundle impact if offline-bundled |
| **Cold start** | JVM init + Python VM init + ~407–916 ms (host baseline) or slower on mid-tier ARM CPUs (>1.5–3 s before first solve) | Native JNI bootstrap + CPython init + SymPy import (>1.5–3 s expected on mid-tier ARM) | Slowest cold start: WebView spin-up + Pyodide WASM instantiation + `micropip` unpack + SymPy import (`RUNTIME_STEPS` 1–6; multi-second first boot) |
| **Warm preview latency (54 golden)** | Native CPython C speed on ARM64; `p50` likely single-digit ms, tail `p95` well under interactive debounce if prewarmed | Comparable to Chaquopy on same CPython runtime | WASM interpreter/JIT overhead vs native CPython; risk of `p95` exceeding 250 ms live-preview debounce on lower-end Android WebViews (unmeasured on device here) |
| **Peak memory** | ~60 MB Python baseline on top of React Native + Hermes + MathLive WebView (~150–250+ MB total app RSS) | Similar to Chaquopy; manual JNI memory lifecycle management | High pressure inside WebView process (host WASM linear heap + JS engine + DOM + MathLive); heightened risk of iOS `WKContentView` Jetsam kills |
| **SymPy compatibility** | Full pure-Python `sympy 1.14.0` + `mpmath` works cleanly (core has `0` `.so` files; omit `pydantic_core` Rust wheel) | Works for pure Python, though recipe/cross-compile maintenance overhead is high | Proven compatibility with pure-Python `sympy==1.14.0` (already exercised by `web-runtime`'s `browser-worker.mjs`) |
| **Background-kill behaviour** | OS process kill drops Python state cleanly; cold restart (~several seconds) required when user returns; mitigated by SQLite history + `OfflineSolveQueue` | Prone to subtle JNI/native state corruption unless cleanly torn down on background | WebView / `WKContentView` frequently reclaimed in background on iOS & low-RAM Android; requires health ping + silent WebView recreation |
| **Battery** | Moderate: CPU bursts during heavy SymPy CAS trees; idle standby minimal | Similar CPU burst profile | Highest CPU/watt per solve due to WASM execution + JS bridge serialization overhead |
| **Build complexity** | Medium-High: Gradle Chaquopy plugin, commercial/license review for proprietary builds, NDK/ABI filter rules, iOS parity gap | Very High: custom p4a toolchain, recipe debugging, NDK version churn inside React Native Gradle builds | Medium: reuses pure JS/WASM assets inside WebView, but complicates offline bundling, CSP/file-URI asset loading, and worker orchestration alongside MathLive |
| **Update path for engine tags** | Full Google Play binary update or signed zip download (risky with Play Store executable policies) | Full Play Store APK/AAB release per engine tag | Potentially OTA-capable for pure `.whl`/bundle assets if policy-compliant, vs zero-release instant deploys on `calc-service` |

## 3. Offline Benefits vs Maintenance Cost

- **Offline benefits gained by on-device engine:** Full symbolic `preview` and step-by-step `solve` when completely offline (airplane mode, underground transit, rural classrooms). Notice, however, that mobile already delivers **offline problem entry/editing** (`assets/editor/vendor.js` bundled MathLive), **offline saved solution browsing** (`SqliteHistoryStore`), and **automatic queued flush on reconnect** (`OfflineSolveQueue` from M08).
- **Maintenance cost incurred:** Dual runtime QA matrix (server + mobile Python/WASM), SymPy cold-start optimization, Android/iOS low-memory eviction recovery, binary size bloat (+20–45 MB APK/bundle budget pressure vs current `139,171 B` mobile SDK + `1.95 MB` MathLive vendor target), and diverging update cadences between engine tags and mobile app store reviews.

## 4. Requests for the Engine Pack (Prerequisites Before Any On-Device Embed)

If an owner decision later prioritizes full offline CAS solving on mobile, the StepSolver engine package should guarantee:
1. **Strict import-time budget (`<= 350 ms` x86_64 host):** Split or lazy-load heavy derivation modules and SymPy subsystems (`sympy.integrals`, `sympy.solvers.ode`, plotting) on demand so `stepsolver.browser` cold import drops from `407–916 ms` to `< 350 ms`.
2. **Preserve no-threads / no-signals invariant:** Keep the current `0` usage of `threading`, `signal`, and `multiprocessing` enforced via an engine CI check.
3. **Spawn-safe, Pydantic-free entry points:** Keep `stepsolver.browser` and `stepsolver.isolated_runner` (`solve_isolated`) strictly dependent on `sympy` + `mpmath` + Python stdlib only — never importing `pydantic` or `fastapi`.
4. **Bounded memory & worker recycling hooks:** Expose explicit cache-clear / memory-recycle hooks (`sympy.core.cache.clear_cache()`) plus `IsolatedLimits` enforcement per call so long-lived mobile workers can reclaim memory without leaking across solves.
