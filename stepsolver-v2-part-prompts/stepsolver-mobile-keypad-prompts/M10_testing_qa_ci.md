# M10 — Testing, QA and CI (start in M02, finish last)

**Goal:** the keypad and calculator cannot silently break when the engine or MathLive changes.

- **Contract:** TypeScript types generated from the engine JSON Schemas; CI fails on drift. Copy `golden_cases.json` from the
  engine's tagged release; every golden case's LaTeX goes through the real editor + adapter and must equal `mathjson_rows`.
- **Capability drift test:** every registry `featureId` exists in the canonical list; every canonical FeatureId is used by a key
  or explicitly listed as "no key"; D1 `trig_reciprocal` handled.
- **Unit and component:** registry, gating, bridge protocol, state machine, adapters, `ruleCopy` coverage; RN Testing Library for
  components; snapshot tests of every keypad page (light/dark).
- **End-to-end (Maestro or Detox):** type `12+7\cdot3` -> preview 33 -> Show Solution; two-row system; an `unsolved` result with
  `origin: "llm"`; offline; rotation; history reopen; stub key press.
- **Device matrix:** low-end and mid Android, tablet, and iOS if shipped; record the device list and results.
- **CI:** lint, type-check, unit/component, contract and drift tests on every PR; e2e and perf budgets nightly; crash reporting wired.

## Acceptance
A single command runs the full pre-merge suite; the release checklist lists device runs and the budgets table.
