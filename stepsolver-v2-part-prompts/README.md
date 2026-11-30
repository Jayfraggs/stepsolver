# StepSolver V2 part prompts — two packs

- `main-branch/` — the engine prompts (Photomath-style behaviour, result-only mode), app-neutral. Run these on `main`.
- `app-integration-branch/` — prompts specific to integrating the engine into the AI Study App: contract, schemas,
  capabilities, JSON entry points, verification, golden tests, plus per-part overlays. Run these on the git branch
  `app-integration` (see `app-integration-branch/00_BRANCH_SETUP.md`).

Rule of thumb: math lands on `main`; anything that names the app, a FeatureId, MathJSON heads or the JSON envelope lands
on `app-integration`. Start with `main-branch/00_README.md`.
