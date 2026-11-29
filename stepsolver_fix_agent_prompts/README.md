# StepSolver Fix — Coding Agent Prompt Pack

This folder contains five sequential Markdown prompts for a coding agent to fix the reported StepSolver issues in a fork of `DavideGalilei/stepsolver`, validate the changes, and commit them.

## Run order

1. `01_fork_and_prepare.md` — Fork, remotes, branch, project guidance, baseline.
2. `02_reproduce_and_tests.md` — Inspect the implementation and add regression tests.
3. `03_implement_safety_and_printer.md` — Fix exponent-base formatting, unknown-function validation, and undefined division.
4. `04_sympy_routing_and_steps.md` — Route complex roots, eligible unsolved outcomes, and the nine identified opaque-step cases through the existing SymPy backend.
5. `05_full_validation_and_commit.md` — Run test/type/lint/build gates, review the diff, commit, and push to the fork if authenticated.

Give the agent the files in numerical order. Treat the repository's current `AGENTS.md`, API contracts, tests, and actual checked-out source as authoritative when source details change. The agent must not invent the nine opaque-step fixtures; it must identify them from repository tests or benchmark output. The prompt pack asks for targeted fixes, not a broad dependency or architecture rewrite.
