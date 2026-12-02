# Web Accessibility & Locale Checklist (W09)

- **Branch:** `web-runtime`
- **Target Standard:** WCAG 2.1 AA (`>= 4.5:1` contrast, keyboard & screen-reader operability, reduced motion, font scaling, RTL/locale safety)

## 1. Golden "Basic" Screen-Reader Walkthrough (NVDA / VoiceOver / Orca)

| # | Flow step | Expected Screen Reader & Keyboard Behavior | Status |
|---|---|---|---|
| 1 | Focus page & keypad tabs | `#locale-select`, `#handedness-select`, `#reduced-motion-toggle`, `#haptics-toggle` reachable via `Tab`; `role="tablist"` announced as Keypad pages | Automated DOM tests passing; manual SR QA in W10 |
| 2 | Enter `x^2 - 4 = 0` via keypad | Keys expose spoken labels (`two`, `exponent`, `minus`, `four`, `equals`, `zero`); ArrowLeft/ArrowRight moves between page tabs; page change announces via `aria-live="polite"` | Automated DOM tests passing |
| 3 | Disabled stub key check | Disabled/stub keys expose `aria-disabled="true"` and `<label>, not available yet` (localized when non-English) | Automated test over all `KEYPAD_REGISTRY` keys passing |
| 4 | Live Preview readout | `.live-preview-viewport` exposes spoken math `aria-label` via `getMathFieldSpokenText()` (`x squared minus 4 equals 0`) | Automated unit test + wired in `app.js` |
| 5 | Solve & read steps | `#result-latex` viewport exposes spoken answer; each `.step-transformation` has `role="group"`, `dir="ltr"`, and spoken `From ... to ...` label | Automated + served HTML/JS checks passing |
| 6 | Decimal locale (`fr` / `de` / `es`) | Decimal key displays `,` visually and formats UI/speech numbers with `,`, while editor insertion & submission payload ALWAYS emit canonical `.` | Automated test passing |
| 7 | RTL locale (`ar`) | `document.documentElement.dir = "rtl"` flips UI chrome while `#editor-rows`, `#math-keypad`, `.math-viewport`, and `.step-transformation` stay `dir="ltr"` | Automated + served asset checks passing |

## 2. Logged Accessibility Findings & Ownership

| ID | Finding | Resolution | Owner | Status |
|---|---|---|---|---|
| `W09-A11Y-01` | Dark theme `--accent` (`#e03e4e`) on dark `#141518` had `4.32:1` contrast (`< 4.5:1`) | Separated `--accent: #ff6b78` (`6.63:1` dark ink accent) and `--accent-button: #c91f32` (`5.64:1` white-on-red fill); verified via `WEB_THEME_CONTRAST_PAIRS` test | Web client | Resolved |
| `W09-A11Y-02` | MathLive WebSpeech runtime not bundled offline in browser headless tests | Added deterministic `latexToSpokenText` + `getMathFieldSpokenText` fallback in `frontend/src/a11y/spokenMath.ts` | Web client | Resolved |
| `W09-A11Y-03` | Live NVDA / VoiceOver / TalkBack Web-mobile browser pass | Scheduled for W10 Playwright + manual assistive-tech verification | QA / Web client | Open (`W10`) |
