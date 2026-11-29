# StepSolver — `app-integration` branch prompts

App-specific work for integrating the engine into the AI Study App (React Native tablet app; MathLive/MathJSON editor;
FastAPI calc-service importing the engine as a library in a worker pool; engine steps persisted on-device; LLM fallback
only for `status: "unsolved"`). Full requirements: `reference/stepsolver_engine_work_list.md` (B1–B13, F1–F16, D1–D10,
golden cases). Put that file in the repo (e.g. `docs/integration/`) so the agent can read it.

## How to use
1. Read `00_BRANCH_SETUP.md`; create the `app-integration` branch from `main`.
2. Per session give the agent: `../main-branch/00_CONTEXT_paste_into_every_session.md`, `00_CONTEXT_APP_ADDENDUM.md`,
   `00_DECISIONS.md`, and one part (29–35). When you run a **main-branch part for app reasons** (the topic parts), also
   give the agent its overlay from `overlays/`.
3. Part numbers 29–35 continue the main numbering. Part 28 (public API) has an app overlay: do it last on this branch.
4. Answer or override the decisions in `00_DECISIONS.md` early; otherwise the recommended defaults apply.

## Run order (work-list milestones)
| Milestone | Parts | Work-list items |
|---|---|---|
| M0 | main 01, 02, 06 (+ overlays 01, 02, 06) | setup, angle rule |
| M1 | 29 release, `capabilities()` (all flags false), schema export | B1, B2, B3 |
| M2 | 30 MathJSON contract + rows · 31 errors, JSON entry points, `result_ascii` | B5, B6 pass 1, B7, B8, B12 |
| M3 | main 03 (+ overlay) · 33 golden harness · 34 known bug fixes (fixes on `main`) | B4, B10, B13 |
| M4 | 31 warmup + memory · 30 pass 2 (after the app's MathLive spike) | B8, B6, B11 |
| M5 | 32 `verify_candidate` (required before the LLM fallback is enabled) | B9 |
| Features | 35 map: math on `main` (topic parts 04, 06, 07, 09, 10, 11, 12, 16, 19–22), flags and golden here | F1–F16 |

Topic-part overlays in `overlays/` list the app requirements for each engine part (percent and mixed numbers, complex
`i²`, inequalities, matrices, derivative/limit variants, improper integrals, ODE notation, etc.). Photomath-parity parts that
the app does not request (units, graph engine, geometry, statistics, linear programming, visual scenes, hints) stay
on `main` and get no FeatureIds unless the app team asks.

## Every part ends the same way
`docs/reports/partNN.md` (built / tests / timings / partial / decisions / risks), as in the main pack.
