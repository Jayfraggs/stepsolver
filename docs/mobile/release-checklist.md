# Mobile Release Checklist — Device Matrix & Budgets (M10)

- **Branch:** `mobile-client` (never merged to `main`)
- **Single pre-merge gate:** `npm run premerge --prefix clients/mobile` (`contracts:check && golden:check && rulecopy:check && perf:check && typecheck && lint && test`)

## 1. Device Matrix

| Profile | Viewport / Class | OS Target | Status | Owner | Notes |
|---|---|---|---|---|---|
| Low-end Android Phone | `320x640`–`360x780` (`<= 4 GB RAM`) | Android 11+ | Layout/Unit verified; physical hardware **blocked on VM** (`adb devices` empty) | Mobile QA | Execute `.maestro/calculator_e2e.yaml` & TalkBack flow on device runner before release |
| Mid-range Android Phone | `375x812`–`412x915` (`6–8 GB RAM`) | Android 13+ | Layout/Snapshots/E2E simulation verified; hardware profiling queued | Mobile QA | Measure cold/warm open & 64-step `FlatList` scroll FPS |
| Android Tablet | `1024x768` (`>= 600dp` min side) | Android 13+ | Two-column keypad split verified in Jest | Mobile QA | Confirm split tray ergonomics & docked one-handed alignment |
| iOS Phone (if shipped) | `390x844` | iOS 16+ | Shared RN TypeScript verified; Xcode/VoiceOver physical sign-off optional | iOS / Mobile QA | Verify VoiceOver MathLive WebView focus & speech announcement |

## 2. Performance & Bundle Budgets Table

| Budget Check | Budget Target | Measured (Current Build) | Enforcement | Status |
|---|---|---|---|---|
| `assets/editor/vendor.js` | `<= 2,200,000` bytes | `1,948,054` bytes | `npm run perf:check` (`check-perf-budgets.mjs`) | PASS in CI |
| `assets/editor/bridge-runtime.js` | `<= 25,000` bytes | `7,835` bytes | `npm run perf:check` | PASS in CI |
| Mobile SDK minified bundle | `<= 500,000` bytes | `124,555` bytes | `npm run perf:check` | PASS in CI |
| SDK bundle build time | `<= 5,000` ms | `60` ms | `npm run perf:check` | PASS in CI |
| Keypress visual feedback | `< 50` ms | Host `PerfMonitor` threshold enforced | `PerfMonitor` (`perfOffline.test.ts`) + Device QA | Host PASS / Device queued |
| Keypad page switch | `< 100` ms | Host `PerfMonitor` threshold enforced | `PerfMonitor` + Device QA | Host PASS / Device queued |
| Key press -> editor updated | `< 100` ms | Host `PerfMonitor` threshold enforced | `PerfMonitor` + Device QA | Host PASS / Device queued |
| Live preview debounce | `<= 250` ms trailing | `PreviewController({ debounceMs: 250 })` verified | `previewStateMachine.test.ts` + `e2eCalculatorFlow.test.tsx` | PASS |
| Warm calculator panel open | `< 500` ms | Queued for attached Android device (`adb`) | Device profiler | Blocked on VM (`adb devices` empty) |
| Scrolling 64 steps | `60 fps` (`<= 16.6 ms`/frame) | `FlatList` (`initialNumToRender={12}`, `windowSize={7}`) verified in Jest | `stepsHistory.test.tsx` + Device GPU profiler | Host PASS / Device queued |

## 3. Contract, Drift & E2E Sign-Off

- Schema-generated contracts (`npm run contracts:check`): active in CI pre-merge.
- 41-feature capability registry & D1 `trig_reciprocal` + 54 Appendix B `golden_cases.json` parse check (`npm run golden:check`): active in CI pre-merge.
- Golden rule copy completeness (`48/48`, `npm run rulecopy:check`): active in CI pre-merge.
- Crash reporting boundary (`CalculatorErrorBoundary` + `CrashReporter`): zero-network local capture verified cleanly.
