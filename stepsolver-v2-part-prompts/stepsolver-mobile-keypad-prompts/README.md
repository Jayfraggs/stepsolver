# StepSolver Mobile — Keypad and Calculator Client Prompts

Prompts for a coding agent that builds the **mobile-only, Photomath-style keypad** and makes the **calculator work on
mobile**, for the React Native study app that consumes the StepSolver engine. Separate from the engine prompt packs.

## What this builds
A native touch keypad driving a MathLive editor (in a WebView), a live preview while typing, Show Solution with
persisted steps and history, capability-gated keys, offline-tolerant behaviour, accessibility, tests and performance
budgets. Optional parts: a graph viewer and an on-device-engine feasibility spike.

## Branch / repo
Work happens in the **app repo** on a branch such as `calculator-keypad` (not in the engine repo). If you decide to keep it
inside the engine repo instead, use a `mobile-client` branch and put the code under `clients/mobile/`; the prompts say "the
app repo" throughout, so map paths accordingly. The keypad is **mobile only**: no desktop or web keypad, no hardware-keyboard
requirements.

## How to use
1. Per session give the agent `00_CONTEXT_MOBILE.md`, `keypad_layout_proposal.md` and exactly one part file.
2. One part per session/PR; each ends with `docs/mobile/reports/mNN.md` (built / tests / measured timings / partial /
   decisions / risks).
3. The agent has not seen your app code: **M01 is discovery** and must run first. Parts may be adapted to what it finds.
4. The engine side provides, from its `app-integration` pack: `capabilities()` and JSON Schemas, `docs/mathjson-contract.md`,
   golden cases with `mathjson_rows`. Until they exist, use the fixtures and mock service described in M05/M06.

## Order and dependencies
| # | Part | Needs |
|---|---|---|
| M01 | Discovery, baseline, decisions | — |
| M02 | Key registry and capability gating | M01 |
| M03 | Native keypad UI | M02 |
| M04 | Editor bridge (MathLive in a WebView) | M01 |
| M05 | Templates, MathJSON conformance, head spike | M02, M04 |
| M06 | Live preview and solve flow | M04, M05 |
| M07 | Show Solution, steps, persistence, history | M06 |
| M08 | Mobile performance and offline behaviour | M03–M07 |
| M09 | Accessibility and locale | M03–M07 |
| M10 | Testing, QA and CI | all (start at M02) |
| M11 | *Optional* graph viewer | engine graph parts, M06 |
| M12 | *Optional* on-device engine feasibility spike | M01 |

Parallel option: M03 (UI) and M04 (bridge) can run at the same time after M02.

## Out of scope
Camera/OCR/handwriting recognition, word-problem NLP, and copying Photomath's visual design, icons or assets. Design the
keypad yourself; the layout in `keypad_layout_proposal.md` is a proposal, not a replica.
