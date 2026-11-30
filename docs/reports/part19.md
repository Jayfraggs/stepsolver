# Part 19 Report — Sequences, Sums, and Series Convergence Tests

## Built

- **Sequences, sums, and linear recurrences** ([`sequences.py`](../../src/stepsolver/derivation/sequences.py)):
  - **Pattern identification (`identify_sequence_steps`)**: classifies `arithmetic`, `geometric`, simple linear `recurrence`, or `neither` from listed terms with explicit common difference/ratio or transition verification and `MappingValue` outputs.
  - **Explicit <-> recursive conversions (`sequence_explicit_to_recursive_steps`)** and **$n$-th term formulas (`sequence_nth_term_steps`)**: derives $a_n = a_1 + (n - 1)d$ and $a_n = a_1 r^{n-1}$ with explicit starting index handling.
  - **Finite and infinite sums (`arithmetic_sum_steps`, `geometric_sum_steps`, `infinite_geometric_series_steps`)**: derives $S_n = \frac{n}{2}(2a_1 + (n-1)d)$, $S_n = a_1\frac{1-r^n}{1-r}$ ($r=1$ case included), and infinite geometric sum $\frac{a_1}{1-r}$ with explicit $|r| < 1$ convergence check or `DivergentResult` when $|r| \ge 1$.
  - **Sigma notation & telescoping sums (`sigma_sum_steps`, `telescoping_sum_steps`, `telescoping_decomposition`)**: closed forms for $\sum 1, \sum k, \sum k^2, \sum k^3$, linear combinations, shifted lower bounds, geometric sums, and rational partial-fraction telescoping ($f(k) - f(k+m)$) showing explicit decomposition, intermediate term cancellation, and upper-tail evaluation/limit steps for both finite and infinite upper bounds.
  - **Sequence limits (`sequence_limit_steps`)**: rational-in-$n$ dominant power comparison, squeeze theorem bounds for trigonometric oscillations (`cos(n)/n`, `sin(n)/n`), factorial/exponential ratio dominance, and fallback delegation to `Solver.solve("limit(...)")`.
  - **Constant-coefficient linear recurrences (`linear_recurrence_solve_steps`)**: constructs and solves the characteristic polynomial (distinct and repeated roots), fits initial conditions to obtain closed-form $a_n$, and verifies against sequence terms.
- **Deterministic series convergence engine** ([`series_convergence.py`](../../src/stepsolver/derivation/series_convergence.py), [`docs/series-convergence-tests.md`](../series-convergence-tests.md)):
  - Implemented all 10 standard calculus convergence tests: **Divergence ($n$-th term)**, **Geometric**, **$p$-series** (including shifted forms), **Telescoping**, **Ratio**, **Root**, **Alternating Series (Leibniz)** (with **absolute vs conditional** classification via recursive non-alternating sub-check), **Limit Comparison** (with automatic asymptotic power benchmark inference), **Direct Comparison**, and **Integral Test** (positivity + decreasing monotonicity tail check).
  - Each test returns a typed `SeriesTestReport` with `applicable`, `applicability_reason`, `decision` (`"converges"`, `"diverges"`, `"inconclusive"`), `convergence_kind`, optional `limit_value`, and `SolutionStep`s.
  - Deterministic strategy orchestrator (`test_series_convergence`, ordered by `CONVERGENCE_TEST_ORDER`) stops at the first conclusive test, emits `ExactResult` / `DivergentResult` (per Part 02), or returns an honest `UnsolvedResult(reason_code="inconclusive")`.
  - Exposed numerical sanity checker `series_partial_sums` and all Part 19 methods on [`Solver`](../../src/stepsolver/solver.py) and [`__init__.py`](../../src/stepsolver/__init__.py).

## Tests added (ids)

- `tests/test_sequences_series_part19.py` (5 test functions):
  - `test_sequence_identification_forms_sums_and_infinite_geometric`
  - `test_sigma_closed_forms_telescoping_and_brute_force_verification`
  - `test_sequence_limits_and_linear_recurrences`
  - `test_series_convergence_corpus_strategy_order_and_inconclusive`
  - `test_part19_edge_and_negative_branches`

## Measured timings (warm, local VM, mean of 5 calls)

- `identify_sequence`: `16.69 ms`
- `sigma_sum(k^2, 1..n)`: `31.49 ms`
- `telescoping_sum(1/(k*(k+1)), 1..oo)`: `34.60 ms`
- `sequence_limit((3*n^2+1)/(2*n^2-5))`: `2.10 ms`
- `solve_linear_recurrence(Fibonacci)`: `4.74 ms`
- `test_series_convergence(ratio: n/2^n)`: `17.23 ms`
- `test_series_convergence(alternating: (-1)^(n+1)/n)`: `18.86 ms`
- `test_series_convergence(integral: 1/(n*log(n)^2))`: `103.59 ms`

## Verification & quality checks

- `tests/test_sequences_series_part19.py` with coverage: **5 passed**, **90.91% branch+line coverage** (`sequences.py` 91%, `series_convergence.py` 90%).
- Combined regression suite across Parts 05, 12, 15, 16, 17, 18, 19 and core checks (`-k "not test_singular_inverse_payload"`): **129 passed, 1 deselected**.
- `mypy`, `pyright`, `ty check`, `poetry check --strict`, and `git diff --check`: passed with 0 errors and 0 warnings across Part 19 source and test modules (`__init__.py` included in `mypy` and `ty check`).

## Decisions

- Exposed `telescoping_decomposition` publicly from `sequences.py` for reuse by `telescoping_series_test`, ensuring finite upper tails cancel at `up + 1 + i` (`f(1) - f(N + 1)` rather than `f(N)`) and emitting separate decomposition, cancellation, and limit steps.
- Ordered `CONVERGENCE_TEST_ORDER` deterministically from fast closed-form checks (`nth_term_divergence`, `geometric`, `p_series`, `telescoping`) through structural tests (`ratio`, `root`, `alternating_series`) to comparison/integral fallbacks, stopping at the first conclusive test.
- Returned `UnsolvedResult(reason_code="inconclusive")` whenever a single requested test or the full strategy cannot classify convergence (such as `sin(n)/n`), rather than guessing.

## Next-part risks

- Part 20 (Calculus: derivatives, limits, tangents) can integrate directly with `sequence_limit_steps` delegation without duplicating limit heuristics.
