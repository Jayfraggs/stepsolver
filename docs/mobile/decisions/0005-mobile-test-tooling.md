# ADR 0005 — Mobile Test Tooling

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

`M01` and `M10` require fast unit/component/accessibility tests for the keypad registry, capability gating, bridge protocol, and state machine, plus end-to-end tests on Android for typing, live preview, Show Solution, rotation, offline mode, and history.

## Decision

- **Unit, component, and accessibility testing:** `Jest` + `@testing-library/react-native` (`RNTL`), plus snapshot checks for all 4 keypad pages in light and dark themes.
- **Bridge & MathLive conformance testing:** Headless Node/jsdom or WebView-harness test runner (`tools/mathjson-spike` in `M05`) executing against pinned `mathlive@0.110.0` and `@cortex-js/compute-engine@0.58.0`.
- **End-to-end Android UI testing:** `Maestro` (YAML-based flows, works cleanly with `adb` / Android APKs and WebView accessibility trees without invasive native Detox synchronization patches).
- **Mock API boundary:** `MSW` (Mock Service Worker) / typed fetch mock seeded from golden cases until the Fastify proxy and FastAPI `calc-service` are live.

## Consequences

- Every PR can run Jest + RNTL + MathLive conformance + contract drift checks offline in seconds without requiring an attached Android emulator.
- E2E Maestro flows require an Android emulator or physical device (currently absent in this remote Linux VM; must run in CI Android runner or developer device).
