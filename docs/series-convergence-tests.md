# Series Convergence Test Strategy & Applicability Matrix (Part 19)

StepSolver evaluates infinite series $\sum_{n=n_0}^{\infty} a_n$ via a deterministic, honest convergence engine implemented in [`src/stepsolver/derivation/series_convergence.py`](../src/stepsolver/derivation/series_convergence.py). Every test returns a `SeriesTestReport` with explicit applicability (`applicable`, `applicability_reason`), decision (`"converges"`, `"diverges"`, or `"inconclusive"`), optional `convergence_kind` (`"absolute"` / `"conditional"`), and worked derivation steps.

## Strategy Execution Order (`CONVERGENCE_TEST_ORDER`)

The combined solver tries tests in the following deterministic order and **stops at the first conclusive test** (`"converges"` or `"diverges"`):

| Order | `test_id` | Name | Preconditions / Applicability | Conclusive Outcomes | Inconclusive Condition |
|---|---|---|---|---|---|
| 1 | `nth_term_divergence` | n-th Term Divergence Test | $\lim_{n\to\infty} a_n$ evaluable | `"diverges"` if $\lim a_n \neq 0$ or DNE | $\lim a_n = 0$ |
| 2 | `geometric` | Geometric Series Test | Constant ratio $r = a_{n+1}/a_n$ | `"converges"` ($|r| < 1$), `"diverges"` ($|r| \ge 1$) | Ratio depends on $n$ or symbolic |
| 3 | `p_series` | p-Series Test | Shifted rational power $c / (n + s)^p$ | `"converges"` ($p > 1$), `"diverges"` ($p \le 1$) | Other forms |
| 4 | `telescoping` | Telescoping Series Test | Partial-fraction difference $f(n) - f(n+m)$ | `"converges"` (finite tail), `"diverges"` (infinite tail) | Not telescoping |
| 5 | `ratio` | Ratio Test | $a_n \neq 0$ and $L = \lim \|a_{n+1}/a_n\|$ exists | `"converges"` abs ($L < 1$), `"diverges"` ($L > 1$ or $\infty$) | $L = 1$ |
| 6 | `root` | Root Test | $L = \lim \|a_n\|^{1/n}$ exists | `"converges"` abs ($L < 1$), `"diverges"` ($L > 1$ or $\infty$) | $L = 1$ |
| 7 | `alternating_series` | Alternating Series Test (Leibniz) | Alternating signs, $b_n > 0$ eventually decreasing | `"converges"` (`absolute` or `conditional`), `"diverges"` if $\lim b_n \neq 0$ | Non-alternating or non-decreasing |
| 8 | `limit_comparison` | Limit Comparison Test | $a_n > 0$, benchmark $b_n > 0$, $0 < \lim a_n/b_n < \infty$ | Matches known $b_n$ (`converges` / `diverges`) | Limit is $0$, $\infty$, or DNE |
| 9 | `direct_comparison` | Direct Comparison Test | $0 \le a_n \le b_n$ (conv.) or $a_n \ge b_n > 0$ (div.) | Matches known $b_n$ (`converges` / `diverges`) | Tail bound not satisfied |
| 10 | `integral` | Integral Test | Continuous, positive, decreasing $f(x)$ on $[M, \infty)$ | Matches $\int_M^\infty f(x)\,dx$ (`converges` / `diverges`) | Non-elementary integral or non-monotone |

## Result Status Mapping

- **`"converges"`** → `ExactResult` via `Solver.test_series_convergence(...)` (with decision, winning `test_id`, `convergence_kind`, and exact sum/limit when available); when `sum(..., oo)` has no closed form, `Solver.solve(...)` returns `UnsolvedResult(reason_code="no_closed_form")` noting convergence with the winning convergence-test proof steps.
- **`"diverges"`** → `DivergentResult` (Part 02 contract) with honest `DivergenceKind` (`positive_infinity`, `negative_infinity`, or `nonfinite`) and worked divergence proof steps (including `lim |a_n|` checks in `nth_term_divergence`).
- **`"inconclusive"`** → `UnsolvedResult(reason_code="inconclusive")` — StepSolver never fabricates a convergence claim when preconditions fail or tests return `inconclusive`.
