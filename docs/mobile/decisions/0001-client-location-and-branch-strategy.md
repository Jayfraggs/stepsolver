# ADR 0001 — Client Location, Branch Strategy, and Shared Keypad Spec

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

StepSolver `main` is strictly engine-only (pure Python + SymPy, zero web/UI dependencies). Two client surfaces need the Photomath-style 4-page keypad simultaneously:
1. Android / mobile React Native client (`stepsolver-mobile-keypad-prompts/`).
2. Web client (`web-runtime` branch).

No separate mobile app repository exists in the workspace or connected GitHub account.

## Decision

- Keep the mobile client inside this repository on a dedicated `mobile-client` branch under `clients/mobile/` (matching `stepsolver-mobile-keypad-prompts/README.md`).
- Keep the web client on its separate `web-runtime` branch.
- **Never merge `mobile-client` or `web-runtime` into `main`.** Engine updates flow from `main` into each client branch when needed.
- Keep the keypad specification (key IDs, `FeatureId` gating semantics, 4-page layout, MathLive LaTeX insert templates, and accessibility labels) aligned across both branches while implementing UI natively in React Native on `mobile-client` and in DOM/CSS/Web Components on `web-runtime`.

## Consequences

- `main` remains clean and framework-free.
- Mobile and Web keypads share identical mathematical behavior and capability flags without coupling React Native and Web runtime dependencies.
