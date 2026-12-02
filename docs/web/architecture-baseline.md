# Web Client Architecture Baseline (M01)

> **Branch:** `web-runtime` (branched from engine-only `main` at `fade3ad`, with pre-split web runtime restored from `3938dcd~1`)
> **Policy:** Never merge `web-runtime` back into `main`. Engine remains strictly isolated on `main`.
> **Rule:** M01 is discovery, baseline measurement, and decisions only — no refactoring or feature work here.

## 1. Current Web Codebase Map (Restored V1 Baseline + V2 Engine)

| Layer | Existing Files on `web-runtime` | Current State & Notes |
|---|---|---|
| ASGI / FastAPI Server | `src/stepsolver/web.py`, `src/stepsolver/web_entry.py` | Serves `/` (`index.html`), `/static/*` (`web_assets/`), and `POST /api/solve` (`SolveRequest{latex, math_json}` -> `SolveResponse`). **V1 contract:** `SolveResponse` sets `extra="forbid"` and lacks V2 fields (`schema_version`, `reason_code`, `explanation_completeness`, `matrix_data`, `scenes`) as well as `/api/preview` and `/api/capabilities`. `fastapi`/`pydantic`/`uvicorn` are not in V2 `pyproject.toml`. |
| Pyodide Worker Boundary | `src/stepsolver/browser.py`, `frontend/browser-runtime.mjs`, `frontend/browser-worker.mjs` | `solve_mathjson_json(source)` wraps `Solver().solve(query_from_mathjson(...))` for GitHub Pages Pyodide worker mode. Lacks `preview_mathjson_json` and `capabilities_json`. |
| Web Shell & Editor | `src/stepsolver/web_assets/index.html`, `src/stepsolver/web_assets/app.js` | Single-page shell with `#solve-form`, `#expression-field` (`<math-field math-virtual-keyboard-policy="manual" smart-fence>`), `#mobile-keyboard-proxy` (`<textarea>`), `#math-keyboard-button`, `.math-toolbar`, `#result-section`, `#steps`, `#ascii-panel`, `#solver-progress`. |
| Existing Keypad Prototype | `index.html` (`.math-toolbar`), `app.js` (`insertSymbolTemplate`) | 20 `.symbol-key` buttons across 3 groups (`Structure`: 8 keys incl. `system`; `Functions`: 6 keys; `Calculus`: 6 keys). Inserts MathLive `#0`/`#?` templates on `pointerdown`/`click`. `system` key replaces entire field with `\begin{cases}...\end{cases}` instead of multi-row problem rows. No 4-page switcher, no digits/basic arithmetic pad, no capability gating, no long-press alternates. |
| Theme & Styling | `src/stepsolver/web_assets/style.css` (1,030 lines) | CSS custom properties (`--background`, `--toolbar`, `--ink`, `--muted`, `--line`, `--accent`, `--success`, `--error`) for light/dark themes persisted in `localStorage["stepsolver-theme"]`. |
| Editor Bundle & Fonts | `frontend/build.mjs`, `frontend/build-pages.mjs`, `frontend/vendor-entry.mjs`, `src/stepsolver/web_assets/vendor.mjs`, `fonts/*.woff2` | `esbuild` bundles `mathlive@0.110.0` + `@cortex-js/compute-engine@0.58.0` into local `vendor.mjs` (`1.95 MB`) + 20 KaTeX `.woff2` fonts (`MathfieldElement.fontsDirectory` local, `soundsDirectory = null`). |
| Tests & CI | `frontend/*.test.mjs`, `frontend/fixtures/editor-cases.json`, `tests/test_web.py`, `tests/test_web_entry.py`, `tests/test_editor_contract.py`, `.github/workflows/pages.yml` | 26 Node tests pass offline against `@cortex-js/compute-engine` + `mathlive`. Python web tests require `fastapi`/`pydantic`/`httpx` deps currently absent from `pyproject.toml`. |
| Engine & Schemas (from `main`) | `src/stepsolver/`, `docs/schemas/*.schema.json` | V2 engine (`SCHEMA_VERSION = 1`), `preview()`, `solve()`, `graph()`, JSON Schemas (`solve`, `preview`, `error`, `graph_scene`, `visual_scene`, `function_analysis`, `practice`). |

## 2. How Later Parts Should Extend (Not Replace) Existing Web Code

- **Extend `.math-toolbar` -> 4-page Photomath-style keypad:** Replace the static 20-button `.math-toolbar` inside `#solve-form` with the registry-driven 4-page keypad (`Page A Basic`, `Page B Functions`, `Page C Trig`, `Page D Calculus`), reusing the existing `pointerdown`/`click` anti-double-insert pattern and MathLive `#0`/`#?`/`#@` insertion helpers.
- **Keep & adapt MathLive + Compute Engine:** Retain the bundled `mathlive@0.110.0` + `compute-engine@0.58.0` + local KaTeX `.woff2` pipeline (`frontend/build.mjs`), theme tokens (`style.css`), cancellation/step rendering (`explanation_parts`, `createStep`, `createNotes`), and dual runtime (`runtime.mjs` + `browser-runtime.mjs`).
- **Tame `#math-keyboard-button` & `#mobile-keyboard-proxy`:** Keep physical keyboard support on desktop browsers, while ensuring on mobile/touch web viewports the built-in 4-page keypad drives `#expression-field` without summoning the OS keyboard or MathLive's built-in virtual keyboard by default.

## 3. Current vs. Target Web Architecture

```mermaid
flowchart LR
    subgraph WebUI["Web Frontend (src/stepsolver/web_assets/)"]
        Keypad["4-Page Capability-Gated Keypad\n(Upgrades .math-toolbar in W02-W03)"]
        Editor["MathLive <math-field> + Multi-Row Bridge\n(MathLive 0.110 + Compute Engine 0.58)"]
        Adapter["MathJSON Reshaping Adapter\n(Shared spec with mobile M05)"]
        Preview["Live Preview (250ms debounce)\n+ Solve + History (IndexedDB)"]
        Keypad --> Editor --> Adapter --> Preview
    end

    subgraph Runtimes["Dual Execution Runtimes"]
        FastAPI["FastAPI Backend (web.py)\n/api/capabilities, /api/preview, /api/solve"]
        Pyodide["GitHub Pages Pyodide Worker\n(browser-runtime.mjs -> browser.py)"]
    end

    subgraph Engine["StepSolver V2 Engine (from main)"]
        API["stepsolver.api (solve / preview / mathjson)"]
        Schemas["docs/schemas/*.schema.json"]
    end

    Preview -->|"HTTP JSON"| FastAPI --> API
    Preview -.->|"Pages mode"| Pyodide --> API
    Schemas -.->|"Type alignment / validation"| Preview
```

## 4. Environment & Toolchain Versions

| Component | Version / Status | Source |
|---|---|---|
| Node.js / npm | `v22.23.5` / `12.2.2` | `node -v`, `npm -v` |
| `mathlive` | `0.110.0` | `frontend/package.json` |
| `@cortex-js/compute-engine` | `0.58.0` | `frontend/package.json` |
| `esbuild` | `0.25.9` | `frontend/package.json` |
| Python / SymPy | `3.12.16` / `1.14.0` | `poetry env info`, `poetry.lock` |
| `fastapi` / `pydantic` / `uvicorn` | Not installed in V2 Poetry venv (`pyproject.toml` stripped them on `main`) | `pytest tests/test_web.py` |
| Local Web Bundle Size | `vendor.mjs` = `1,948,014 B`; `app.js` = `24,718 B`; `style.css` = `22,637 B`; `index.html` = `11,008 B` | `git ls-tree` |
