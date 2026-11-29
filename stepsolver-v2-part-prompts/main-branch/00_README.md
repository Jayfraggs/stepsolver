# StepSolver V2 — Part Prompts, `main` branch (engine, app-neutral)

Prompts for a coding agent that turn the StepSolver-vs-Photomath gap analysis into a deterministic, offline,
MIT-licensed math engine, built on your existing StepSolver code (adopted as-is, not rewritten), with a
**result-only mode**. Nothing here mentions any particular app. App-specific work lives in
`../app-integration-branch/` and is meant for the git branch `app-integration` only.

Scope decisions:
- Engine only. No web UI in `main`; the optional adapter lives in a `web-runtime` branch.
- No LLM, no heavy ML, no network in the engine at runtime or in tests.
- Graphing is data, not pixels (the engine emits scene data plus a reference SVG exporter).
- Adopt, don't rewrite: Parts 02, 03 and 08 retrofit cross-cutting features onto existing code; `00_PORT_MAP.md`
  lists the existing modules each part extends.

## How to use
1. Work in your existing repo on `main`. Part 01 adopts it (licence bookkeeping, web split, baseline).
2. Every session: give the agent `00_CONTEXT_paste_into_every_session.md` plus exactly one part file (after Part 01
   the context lives in the repo as `AGENTS.md`).
3. One part per session/PR. Do not start the next until the gate passes and `docs/reports/partNN.md` exists.

## Build order and dependencies
| # | Part | Needs |
|---|---|---|
| 01 | Adopt repo: licence, web split, baseline | — |
| 02 | Core model: outcomes, steps, verification, limits | 01 |
| 03 | **Result-only mode** = `preview()` + lazy `explain` | 02 |
| 04 | Numbers and quantity | 02, 03 |
| 05 | Units and conversions | 04 |
| 06 | Parser upgrades + calculator context | 02 |
| 07 | Complex numbers | 04, 06 |
| 08 | Multi-method framework | 02, 03 |
| 09 | Algebra, polynomials, combinatorics | 04, 08 |
| 10 | Equations and solution sets | 07, 08, 09 |
| 11 | Inequalities | 10 |
| 12 | Trigonometry and angles | 06, 10 |
| 13 | Function analysis | 10, 12 |
| 14 | Graph engine core | 13 |
| 15 | Graph engine advanced | 14, 11 |
| 16 | Matrices and linear algebra | 04, 08 |
| 17 | Vectors and coordinate geometry | 16, 12 |
| 18 | Geometry from typed givens | 12, 17, 05 |
| 20 | Calculus: derivatives, limits, tangents | 13 |
| 19 | Sequences, series, convergence tests | 09, 20 |
| 21 | Calculus: integrals and area | 20, 09, 15 |
| 22 | Power series, Taylor, ODEs, parametric/polar | 19, 20, 21 |
| 23 | Statistics and probability | 09 |
| 24 | Linear programming | 15, 16 |
| 25 | Visual learning scenes | 04, 09, 15, 18 |
| 26 | Hints, practice, progress | 08 + topic parts |
| 27 | Benchmark and performance harness (start early) | 03 onward |
| 28 | Public API, CLI, payloads (do last) | all |

Build 20 before 19 (limits are reused). Parts 16, 23 and 24 can run in parallel with the 10–15 chain.
Shortest path to a Photomath-feeling engine: 01, 02, 03, 04, 06, 08, 09, 10, 11, 12, 13, 14, 20, 21, 27, 28, then the rest.

## Every part ends the same way
`docs/reports/partNN.md`: built / tests added with ids / measured timings / partial or failing / decisions /
next-part risks.
