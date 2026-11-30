# Branch model and sync rules — `app-integration`

| Branch | Purpose | Prompts |
|---|---|---|
| `main` | The engine. App-neutral. | `../main-branch/` |
| `web-runtime` | Optional browser/Pyodide adapter, consumes the engine's JSON payloads | — |
| `app-integration` | Everything specific to integrating the engine into the AI Study App | this folder |

## Create it
After Part 01's baseline is merged on `main`: `git switch -c app-integration main`. The app pins **git tags cut from this
branch**.

## What goes where
| Work | Lands on |
|---|---|
| New math capability (trig families, complex fixes, matrices, inequality fix, ODE notation, combinatorics, sums, derivative/limit variants, percent/mixed numbers, sign, degree/DMS parsing) and generic bug fixes (Part 34 items 1–4) | **`main`** first (feature/fix branch from `main`), then merge `main` into `app-integration` |
| Core model, result-only/`preview()`, parser upgrades (Parts 02, 03, 06) | `main` |
| Release/versioning for the app, `capabilities()` and flags, FeatureIds, JSON Schema export, `SCHEMA_VERSION`, changelog "Contract changes" (Part 29) | `app-integration` only |
| MathJSON contract doc, `problem_from_rows`, head wiring for the app's keypad templates (Part 30) | `app-integration` only |
| `solve_json`/`preview_json`/`validate_query`/`warmup`, `result_ascii`/`result_kind`, error envelope, memory check (Part 31) | `app-integration` only |
| `verify_candidate` (Part 32) | `app-integration` only |
| Golden suite, golden regression entries, flag flipping (Parts 33, 34, 35) | `app-integration` only |
| The radians-only restriction and the `unsolved`-only escalation rule (Part 02 overlay) | `app-integration` only |

## Sync rules
- Merge `main` into `app-integration` regularly (`git merge main`); do not rebase a branch other people use.
- Never merge `app-integration` into `main`. If the owner later decides part of the contract is generic, port it with an
  explicit decision record.
- Keep app code in a `stepsolver/contract/` package and `tests/golden/`; touch shared files (`presentation.py`,
  `results.py`, `__init__.py`, `pyproject.toml`) with small hooks only, to keep merges clean.
- Each part file here and each overlay says which commits go to `main`; when in doubt, math goes to `main` and anything
  that names the app, a FeatureId, MathJSON heads or the JSON envelope goes to `app-integration`.
- Releases for the app are tagged on `app-integration`; `CHANGELOG.md` with "Contract changes" lives there.
