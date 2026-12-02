# ADR 0004 — Local Asset Bundling, Dual Runtime, Persistence, and Web Test Tooling

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

`web-runtime` supports both a local FastAPI server (`runtime.mjs`) and a static GitHub Pages Pyodide worker (`browser-runtime.mjs`), and currently lacks live preview caching, offline solution history, and end-to-end browser keypad tests.

## Decision

- **Local MathLive bundling:** Keep `mathlive@0.110.0` + `@cortex-js/compute-engine@0.58.0` + KaTeX `.woff2` fonts bundled locally via `frontend/build.mjs` (`vendor.mjs` + `fonts/`), requiring zero external CDN for editor/keypad rendering in server mode. (Pyodide Pages mode continues to load Pyodide in its Web Worker.)
- **Persistence & history:** Use `IndexedDB` (with safe fallback when storage is restricted) for solved problem history, steps, `result_latex`, `origin`, `schema_version`, and cached capabilities; keep `localStorage["stepsolver-theme"]` for theme state and `sessionStorage`/IDB for last keypad page.
- **Test tooling:**
  - `node --test frontend/*.test.mjs` for registry, gating, adapter, MathLive/Compute Engine conformance, and rendering tests.
  - `pytest` (`tests/test_web.py`, `tests/test_web_entry.py`, `tests/test_editor_contract.py`) for FastAPI endpoints and browser JSON boundary.
  - Playwright (headless Chromium) in later web QA parts for keypad clicks/touch taps, live preview debounce, theme contrast, and responsive viewport checks (`375px`–`1440px`).

## Consequences

- Preserves both FastAPI and GitHub Pages deployment targets while giving the Web UI full parity with mobile's live preview, offline history, and automated conformance gates.
