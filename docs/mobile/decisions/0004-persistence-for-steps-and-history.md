# ADR 0004 — On-Device Persistence for Steps, History, and Capability Cache

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

`00_CONTEXT_MOBILE.md` and `M07` require full offline reopen of solved problems and worked steps (including `rows`, `options`, `steps`, `result_latex`, `origin`, `schema_version`, timestamp, search, pin, delete) as well as caching the last good `capabilities()` response keyed by `schema_version` (`M02`).

## Decision

- Use **SQLite** (`react-native-quick-sqlite` or `expo-sqlite`) as the primary on-device store for solved problem history, step payloads, and cached capabilities responses, managed with explicit versioned schema migrations (`PRAGMA user_version` / migration runner).
- Store lightweight UI preferences (last keypad page per session, haptics enabled, reduced-motion override, left/right-handed layout preference) in a fast synchronous key-value store (`react-native-mmkv` or SQLite settings table).
- Key cached capabilities by `schema_version` so forward/backward schema upgrades safely invalidate stale flag caches without crashing.

## Consequences

- Supports fast indexed search, pinning, and offline reopening of up to 64-step solutions without loading large JSON blobs into memory upfront.
- Requires migration tests in `M07` (`v1 -> vN` schema upgrades).
