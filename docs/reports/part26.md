# Part 26 Report — Hints, Practice Generation, Local Progress

## Built

- **Contextual 3-level hints & error-model step checking** ([`learning.py`](../../src/stepsolver/learning.py)):
  - `HINT_LIBRARY` keyed by `(rule_id, problem_family, misconception)` with `*` fallbacks; `hint(problem, *, step_number=1, level=1..3, ...)` emits `nudge -> idea -> next_step` while scrubbing/blocking final answer leakage before level 3 (`reveals_answer=False`).
  - `check_step(problem, previous, user_step)` returns `valid_equivalent`, `not_equivalent` (with diagnosis + targeted level-2 hint), or `cannot_tell`, matching 5 misconception error models: `sign_error`, `forgot_to_distribute`, `dropped_restriction`, `squared_without_checking`, and `cancelled_term_not_factor`.
- **Verified seeded practice generator**:
  - `practice()` and `practice_batch()` cover `linear_equation`, `quadratic_factoring`, `fractions`, `inequality`, `derivative`, `integral`, `limit`, and constrained structured `word_problem` schemas (`speed_distance_time`, `ratio`, `age`, `percentage`, `mixture`).
  - Rejects degenerate coefficients/roots, confirms every question both via `Solver.solve` and an independent symbolic oracle, and scores difficulty deterministically via `compute_difficulty_score` (`DifficultyFeatures`).
- **Local stdlib SQLite progress store**:
  - `ProgressStore` tracks attempts locally with topic tags, hint counts, elapsed time, and error tags; computes transparent mastery (`mastery`, `MASTERY_FORMULA`, `MIN_MASTERY_ATTEMPTS = 3`), aggregates `repeated_errors`, and supports `export_json()` and `delete_all()`.
- **Public wiring & documentation**:
  - Exposed `hint`, `check_step`, `practice`, `practice_batch`, `ProgressStore`, and dataclasses on [`__init__.py`](../../src/stepsolver/__init__.py) and [`Solver`](../../src/stepsolver/solver.py).
  - Documented the APIs in [`docs/learning-api.md`](../learning-api.md) and updated [`docs/capability-matrix.md`](../capability-matrix.md).

## Tests added (ids)

- `tests/test_learning_part26.py` (5 functions, 12 test cases parametrized across all 8 topics):
  - `test_contextual_three_level_hints_never_leak_answer_before_last_level`
  - `test_check_step_valid_cannot_tell_and_all_five_misconception_models`
  - `test_practice_generation_seeded_verified_and_non_degenerate`
  - `test_difficulty_score_monotonic_in_documented_features`
  - `test_progress_store_mastery_repeated_errors_export_and_delete`
  - `test_learning_edge_branches_and_fallbacks`

## Measured timings (warm, local VM, mean of 3 calls)

- `hint(linear, level=2)`: `8.37 ms`
- `check_step(sign_error)`: `25.31 ms`
- `practice(linear_equation)`: `14.28 ms`
- `progress(record + mastery)`: `0.13 ms`

## Verification & quality checks

- `tests/test_learning_part26.py`: **13 passed**, **91.57% branch+line coverage** (`learning.py`).
- `mypy` (`learning.py`), `pyright` (`learning.py`, `test_learning_part26.py`), and `ty check` (`learning.py`, `test_learning_part26.py`): **0 errors / 0 warnings**.
- Combined regression suite across Part 26, Part 25, Part 24, Part 08, public API, isolated runner, and engine-only split (`55 passed`), `poetry check --strict`, and `git diff --check`: passed.
