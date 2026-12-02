# Mobile Keypad & Calculator Gap List (M02–M12)

> **Baseline:** Engine exists on `main`; `clients/mobile/` and service tier are greenfield.
> **Size legend:** S ≤ ½ day · M ≈ 1–2 days · L ≥ 3 days.

## 1. Engine / Contract Gaps (Upstream `app-integration` dependency)

| Item | Current state on `main` | Gap vs. mobile pack | Impact / Mitigation |
|---|---|---|---|
| `capabilities()` + `capabilities.schema.json` | Not present in `src/stepsolver/` or `docs/schemas/` | Required by `M02` for runtime key gating | Use provisional `capabilities.schema.json` + Appendix A `FeatureId` table (incl. `trig_reciprocal`) + MSW fixture until engine ships it |
| `request.schema.json` + `problem_from_rows()` | `mathjson.query_from_mathjson` handles single-expression MathJSON only | Required by `M05`/`M06` for multi-row systems & `function_def` rows | Mock multi-row requests in MSW; file conformance issues after `M05` spike |
| `docs/mathjson-contract.md` + `golden_cases.json` (`mathjson_rows`) | Not present on `main` | Required by `M05` conformance suite and `M07` `ruleCopy` coverage | Seed fixtures from `reference/stepsolver_engine_work_list.md` Appendix B |
| `PreviewPayload.result_ascii` & `result_kind` | `PreviewPayload` has `result_latex`, `alternative_latex`, `reason`, `reason_code`, `schema_version` | Additive optional fields expected by contract | Tolerant consumer ignores missing optional fields cleanly |

## 2. Mobile Client Gaps (`M02`–`M12`)

| Part | Scope & Gap | Size | Risks & Shortening Notes |
|---|---|---|---|
| **M02** Key registry & capability gating | Scaffold `clients/mobile/` TS project + schema codegen + `KeyDef` registry for all 4 pages + `useCapabilities` + SQLite/KV cache + dev flag overrides | **M** | Cannot be shortened (foundation for both UI and `M05` spike). Share the pure-TS `KeyDef` schema/registry design with `web-runtime` |
| **M03** Native keypad UI | 4-page grid (Basic/Functions/Trig/Calculus), responsive phone portrait/landscape + tablet, Reanimated show/hide, long-press popovers, hold-repeat, vector/font math glyphs, light/dark | **L** | High interaction & layout risk (`<50 ms` feedback, no focus steal). Keep key glyph components memoized; share layout/token structure with `web-runtime` |
| **M04** Editor bridge (MathLive WebView) | Local `esbuild` bundle of `mathlive@0.110.0` + `compute-engine@0.58.0` + KaTeX fonts; single reused WebView; multi-row editor; Versioned JSON bridge (`v=1`) with ack/queue/crash recovery | **M–L** | Can reuse `esbuild` bundle setup from pre-split `frontend/build.mjs` (`3938dcd~1`). Must verify IME suppression on real Android device |
| **M05** Templates & MathJSON spike | Headless `tools/mathjson-spike` across all ~40 templates + `mathjsonAdapter.ts` reshaping + golden conformance tests | **M** | Depends on `M02` + `M04`; unblocks `app-integration` Part 30 Pass 2. Conformance fixture suite can be shared with `web-runtime` |
| **M06** Live preview & solve flow | Generated API client, 250 ms debounce, `AbortController`, sequence numbers, LRU cache, 10-state machine, result card (`exact`/`alternative_latex`), MSW mock | **M** | Must ensure incomplete/placeholder rows never fire preview requests |
| **M07** Show Solution, steps, history | `ruleCopy` map, `explanation_parts` renderer, progressive reveal / show-all, 64-step virtualized list, method picker, SQLite history + migrations, share/copy | **M–L** | Risk: copy-coverage script needs representative rule IDs from engine golden cases |
| **M08** Performance & offline | Cold/warm profiling on low/mid Android hardware, WebView prewarm, memoization audit, offline banner & queue behavior | **M** | **Blocked in remote VM** for real-device timings (`adb devices` empty); requires physical Android device or CI device farm |
| **M09** Accessibility & locale | TalkBack/VoiceOver labels, MathLive spoken text bridge, dp scaling, `4.5:1` contrast, reduced motion, haptics, left-handed toggle, locale decimal display -> `.` insertion, LTR math in RTL UIs | **M** (cross-cutting) | Baked into `M02`–`M07`; manual TalkBack pass required on physical Android device |
| **M10** Testing, QA & CI | Schema/capability drift tests, RNTL snapshots, Maestro E2E flows, CI workflow | **M** (starts `M02`) | Maestro flows cannot execute on headless VM without Android emulator image |
| **M11** *(Optional)* Graph viewer | Interactive viewer for `GraphScene` (`src/stepsolver/graph.py` already exists on `main`!) | **M** | Shortened vs original estimate because `GraphScene` + `docs/schemas/graph_scene.schema.json` already exist on `main` |
| **M12** *(Optional)* On-device engine spike | Evaluate Pyodide / Chaquopy / WASM feasibility vs latency/APK size | **S** | Pure research spike after `M01` |
