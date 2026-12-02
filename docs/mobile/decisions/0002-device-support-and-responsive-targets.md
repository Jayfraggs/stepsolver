# ADR 0002 — Device Support, Minimum OS Versions, and Responsive Targets

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

`00_CONTEXT_MOBILE.md` and `M03` require supporting both phones (portrait and landscape) and tablets without losing editor state or dropping below 48 dp touch targets, while bundling a modern MathLive (`0.110.0`) WebView offline.

## Decision

- **Framework setup:** React Native (`0.76+` target) with **Hermes** and **New Architecture (Fabric/TurboModules)** enabled, structured so Android builds run cleanly against `/opt/android-sdk` (Gradle + JDK 21, `platforms/android-34..36`).
- **Minimum OS versions:**
  - **Android:** `minSdkVersion 26` (Android 8.0) and `targetSdkVersion 35` — guarantees modern Chromium System WebView (ES2022 + Web Components / Shadow DOM required by MathLive `0.110.0`) and matches installed SDK platforms (`android-34`–`android-36`).
  - **iOS (when built on macOS):** iOS `15.1+` (matches React Native 0.76+ floor and modern WKWebView support).
- **Form factors (tablet + phone first-class):**
  - **Phone portrait:** keypad occupies ~40–45% of viewport height; multi-row MathLive editor and compact live-preview bar stay visible above it.
  - **Phone landscape:** compact keypad layout with reduced vertical padding and horizontal page switcher so the editor remains usable.
  - **Tablet (portrait & landscape):** wider keys or optional two-column page grouping, respecting safe areas, split-screen resizing, and orientation changes without unmounting the WebView.

## Consequences

- Prevents legacy Android WebView polyfill issues for MathLive Shadow DOM / ES2022 bundles.
- Requires responsive layout tokens measured in density-independent units (`dp`), not font-scaled widths.
