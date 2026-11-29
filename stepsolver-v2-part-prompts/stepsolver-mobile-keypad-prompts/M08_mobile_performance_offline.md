# M08 — Mobile performance and offline behaviour

**Goal:** make the calculator feel instant on mid/low-end Android and degrade gracefully offline. **Depends on:** M03–M07.

## Measure first (cold and warm separately, real devices)
Calculator open, key press -> feedback, key press -> editor updated, last keystroke -> preview displayed (client time and server
time reported separately), page switch, memory (WebView + MathLive), frame drops, JS bundle size, steps-list scroll.

## Improve
- Prewarm and reuse the WebView during app idle; lazy-load heavy screens; keep MathJSON computation off the keypress path.
- Memoise keypad components; avoid layout thrash; Hermes bytecode; trim bundle size.
- Soft pre-checks from `capabilities().limits` to avoid hopeless requests (server stays authoritative); payload compression;
  retry with backoff; cancel on background; battery-friendly timers.

## Offline
Cached capabilities, readable history, preview shows a clear offline state, optional "solve when back online". Never silently
fake a result.

## Budgets in CI
Add perf marks and timing assertions (Maestro or `react-native-performance`) with thresholds from the context file; fail on regression.

## Acceptance
All budgets met on the target device list from M01 or a documented exception with a plan.
