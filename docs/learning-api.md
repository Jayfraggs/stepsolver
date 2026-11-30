# Learning API (`hint`, `check_step`, `practice`, `ProgressStore`)

StepSolver provides deterministic, offline learning aids in [`learning.py`](../src/stepsolver/learning.py) (and as methods on [`Solver`](../src/stepsolver/solver.py)), requiring no ML model and no network access.

## Contextual Hints (`hint`)

```python
hint(
    problem: str,
    *,
    step_number: int = 1,
    level: int = 1,
    misconception: str | None = None,
    problem_family: str | None = None,
) -> HintResponse
```

- Keyed in `HINT_LIBRARY` by `(rule_id, problem_family, misconception)` with `*` wildcard fallbacks.
- **Three levels:** `1` (`nudge`), `2` (`idea`), `3` (`next_step`).
- Levels `1` and `2` never reveal the final answer (`reveals_answer=False`, final answer tokens scrubbed).

## Step Checking (`check_step`)

```python
check_step(problem: str, previous: str, user_step: str) -> StepCheckResult
```

- Returns `status`: `"valid_equivalent"`, `"not_equivalent"` (with `.misconception`, `.diagnosis`, and a targeted level-2 `.hint`), or `"cannot_tell"`.
- Diagnoses error models by applying candidate bug transforms and domain checks:
  - `sign_error`: moved term keeps wrong sign across `=`, or inequality direction is not flipped when dividing/multiplying by a negative.
  - `forgot_to_distribute`: factor outside parentheses omitted on inner terms (`a*(b + c) -> a*b + c` or `-(b + c) -> -b + c`).
  - `dropped_restriction`: clearing a denominator or cancelling a rational factor removes domain exclusions and admits forbidden roots.
  - `squared_without_checking`: squaring a radical equation introduces extraneous solutions without checking non-negativity.
  - `cancelled_term_not_factor`: cancelling additive terms across numerator/denominator (`(x + c)/x -> 1 + c` or `c`).

## Verified Practice Generation (`practice`, `practice_batch`)

```python
practice(
    topic: PracticeTopic = "linear_equation",
    *,
    difficulty: DifficultyTier = "medium",
    seed: int | None = None,
) -> PracticeProblem
```

- Topics: `"linear_equation"`, `"quadratic_factoring"`, `"fractions"`, `"inequality"`, `"derivative"`, `"integral"`, `"limit"`, `"word_problem"`.
- `"word_problem"` emits constrained schemas (`speed_distance_time`, `ratio`, `age`, `percentage`, `mixture`) with no ambiguous free-form text.
- **Independent verification & non-degeneracy:** Every candidate is solved via `Solver.solve` and cross-checked independently (root substitution, polynomial expansion, differentiation/antiderivative check, rational exactness) before emission; degenerate forms (e.g. zero leading coefficients, identical factors, $0=0$) are rejected and resampled deterministically from `seed`.
- **Deterministic difficulty score (`compute_difficulty_score`):**
  $$\text{score} = \log_2(\max(1, \text{coefficient\_magnitude}) + 1) + 1.5 \cdot \text{expected\_steps} + 2.0 \cdot \text{method\_tier} + 1.5 \cdot \mathbf{1}[\text{has\_fraction}]$$

## Local Progress Store (`ProgressStore`)

Stdlib `sqlite3` local event log (`ProgressStore(db_path=":memory:" | Path)`), with zero network or telemetry:

- `record_attempt(*, topic_tags, problem_source, correct, hints_used=0, elapsed_seconds=0.0, error_tag=None) -> int`
- `mastery(topic_tag: str) -> MasteryReport` — transparent heuristic:
  `mastered = (attempts >= 3) and (max(0.0, correct / attempts - min(0.25, 0.05 * avg_hints)) >= 0.80)`
- `repeated_errors(*, min_count: int = 2) -> tuple[ErrorSummary, ...]`
- `export_json() -> str` — sorted deterministic JSON export of all attempts.
- `delete_all() -> int` — deletes all stored local attempts and returns removed row count.
