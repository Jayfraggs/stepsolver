# Web Release Checklist — Viewport/Browser Matrix & Budgets (W10)

- **Branch:** `web-runtime` (never merged to `main`)
- **Single pre-merge gate:** `bash scripts/web_premerge.sh` (runs `frontend` premerge + `poetry check` + `ruff` + `mypy` + `pyright` + `ty` + `pytest` + `git diff --check`)

## 1. Browser & Viewport Matrix

| Profile | Viewport / Class | Input Mode | Status | Owner | Notes |
|---|---|---|---|---|---|
| Desktop Chrome/Chromium | `1280x800` | Mouse + physical keyboard | Asset/FastAPI/DOM E2E + headless Chromium QA check | Web QA | Full 4-page keypad, MathLive editor, live preview, steps |
| Narrow Desktop / Split Screen | `768x900` | Mouse + keyboard | Responsive 5-col keypad CSS verified | Web QA | Stackable step transformation vertical layout verified |
| Mobile Web Portrait | `375x812` | Touch proxy (`#mobile-keyboard-proxy`) | Touch >= 48px targets + compact CSS verified | Web QA | Supports `left` / `right` docked handedness layouts |
| RTL & Screen Reader Web | `1280x800` (`ar` RTL + NVDA/VoiceOver) | Keyboard (`Tab` + `ArrowLeft/Right`) | Automated DOM & contrast WCAG `>= 4.5:1` passing; live SR pass tracked (`W09-A11Y-03`) | Web QA | Math boxes strictly `dir="ltr"` cleanly |

## 2. Performance & Bundle Budgets Table

| Budget Check | Budget Target | Measured (Current Build) | Enforcement | Status |
|---|---|---|---|---|
| `src/stepsolver/web_assets/vendor.mjs` | `<= 2,200,000` bytes | `1,948,014` bytes | `npm run perf:check --prefix frontend` | PASS in CI |
| `src/stepsolver/web_assets/keypad.mjs` | `<= 150,000` bytes | `149,839` bytes | `npm run perf:check --prefix frontend` | PASS in CI |
| `src/stepsolver/web_assets/app.js` | `<= 60,000` bytes | `45,174` bytes | `npm run perf:check --prefix frontend` | PASS in CI |
| `src/stepsolver/web_assets/style.css` | `<= 40,000` bytes | `33,354` bytes | `npm run perf:check --prefix frontend` | PASS in CI |
| Key press -> preview schedule | `< 100` ms | `PerfMonitor` budget `PERFORMANCE_BUDGETS.keypressToEditorMs` | `perf-offline.test.mjs` + live `app.js` telemetry | PASS |
| Live preview debounce | `<= 250` ms trailing | `PreviewController({ debounceMs: 250 })` | `preview-flow.test.mjs` + `e2e-calculator.test.mjs` | PASS |
| Full Node + FastAPI E2E checks | `0` network calls | Runs completely offline in Linux CI | `scripts/web_premerge.sh` | PASS |
