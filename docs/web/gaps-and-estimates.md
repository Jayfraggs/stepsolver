# Web Keypad & Calculator Gap List (W02–W10, Parallel to Mobile M02–M10)

> **Baseline:** Pre-split V1 web app restored onto `web-runtime` from `3938dcd~1` on top of V2 engine (`fade3ad`).
> **Size legend:** S ≤ ½ day · M ≈ 1–2 days · L ≥ 3 days.

## 1. V1 -> V2 Web Contract Gaps (Must Address Before/During W02 & W06)

| Item | Current V1 state on `web-runtime` | Gap vs. V2 engine & keypad contract | Impact / Mitigation |
|---|---|---|---|
| `pyproject.toml` web deps | `fastapi`, `pydantic`, `uvicorn`, `httpx2` stripped on `main` | `tests/test_web.py` and `tests/test_editor_contract.py` fail collection (`ModuleNotFoundError`) | Restore `web` optional extra on `web-runtime` only (never merge to `main`) |
| `src/stepsolver/web.py` `SolveResponse` | `extra="forbid"`, V1 fields only | V2 `SolvePayload` adds `schema_version`, `reason_code`, `explanation_completeness`, `matrix_data`, `scenes`, and `status="numeric"` | Update Pydantic response models to V2 schemas (`docs/schemas/`) and ignore unknown fields client-side |
| `/api/capabilities` & `/api/preview` | Only `/api/solve` exists in `web.py` and `browser.py` | Keypad gating (W02) and live preview (W06) require capabilities and preview endpoints | Add `/api/capabilities` and `/api/preview` in `web.py` + `preview_mathjson_json` / `capabilities_json` in `browser.py` |
| Multi-row problems | `system` key calls `setValue(\begin{cases}...\end{cases}, replaceAll)` | Multi-row editor (`rows[]`) + `function_def` scoping | Support multi-row list UI in web editor and adapt to `List` / `problem_from_rows` |
| `tests/test_engine_only_split.py` | Inherited from `main`; fails if `web.py`/`browser.py` exist in `src/stepsolver/` | Intended for `main` only | Exclude or adjust on `web-runtime` while preserving engine-only guarantee on `main` |

## 2. Web Keypad & UI Gaps (Parallel to Mobile `M02`–`M10`)

| Part | Scope & Gap | Size | Risks & Shortening Notes |
|---|---|---|---|
| **W02** Key registry & capability gating | Shared TS/ESM `KeyDef` registry for all 4 pages, `FeatureId` list (`trig_reciprocal` incl.), `fetchCapabilities()` + IDB/localStorage cache, stub key state | **M** | Sync `KeyDef` ids and `FeatureId` map 1:1 with `mobile-client` M02 |
| **W03** Web 4-page keypad UI | Upgrade `.math-toolbar` into 4-page Photomath-style keypad (`Basic`, `Functions`, `Trig`, `Calculus`), long-press/right-click/alt-popover, hold-repeat for backspace/arrows, responsive mobile-web (`375px`) + tablet (`768px`) + desktop (`1024px+`), light/dark CSS tokens | **M–L** | Existing `style.css` theme tokens and `pointerdown`/`click` insertion guards shorten setup; audit contrast on `#e93242` / `#6f737a` (`>=4.5:1`) |
| **W04** Multi-row editor bridge | Wrap `#expression-field` with multi-row management, `#mobile-keyboard-proxy` / `mathVirtualKeyboard` suppression on touch viewports while keeping desktop hardware keyboard working | **M** | Can reuse MathLive `0.110.0` + Compute Engine `0.58.0` already bundled in `vendor.mjs` |
| **W05** Templates & MathJSON spike | Run shared MathJSON head spike across all ~40 keypad templates against `compute-engine@0.58.0`; build/share `mathjsonAdapter` reshaping logic + golden conformance tests | **S–M** | Shortened because `frontend/editor-contract.test.mjs` and `ComputeEngine` already run under `node --test` |
| **W06** Live preview & solve flow | 250 ms trailing debounce, `AbortController`, sequence numbers, LRU cache, status state machine (`idle..unknown_status`), `alternative_latex` toggle, `origin` badge | **M** | Supports both FastAPI `runtime.mjs` and Pyodide `browser-runtime.mjs` |
| **W07** Steps, completeness & history | Upgrade `app.js` step renderer with `ruleCopy` fallback, progressive reveal / show-all, method picker, `explanation_completeness` banner, `IndexedDB` offline history + search/pin/delete | **M** | Existing `createStep` / `createNotes` / `explanation_parts` rendering already works and can be extended |
| **W08** Performance & offline | Bundle size check (`vendor.mjs` ~1.95 MB), debounce & render frame timing, service worker / offline history resilience | **S–M** | MathLive + KaTeX fonts already bundled locally (zero CDN for server mode) |
| **W09** Accessibility & locale | ARIA labels/roles (`aria-disabled`, `aria-live` page changes), keyboard navigation (`Tab`/arrows), MathLive spoken text, WCAG `4.5:1` contrast, `prefers-reduced-motion`, locale decimal display -> `.` insertion | **M** | Baked into W02–W07; audit existing `style.css` muted/accent colors |
| **W10** Testing, QA & CI | Extend `node --test` + `pytest` web suite + Playwright headless browser E2E across `375px`–`1440px` and light/dark themes; update `.github/workflows/pages.yml` (`branches: [web-runtime]`) | **M** | `.github/workflows/pages.yml` currently triggers on `main` and must point to `web-runtime` |
