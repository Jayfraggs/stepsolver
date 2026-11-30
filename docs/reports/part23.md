# Part 23 Report — Statistics and Elementary Probability

## Built

- **Scope declaration** ([`docs/stats-scope.md`](../stats-scope.md)): explicitly documents built descriptive, regression, probability, discrete/continuous distribution, and $z/t$ inference capabilities without claiming Photomath parity.
- **Descriptive statistics & regression** ([`statistics_prob.py`](../../src/stepsolver/derivation/statistics_prob.py)):
  - `descriptive_stats_steps`: computes exact rational mean, weighted mean, median, mode(s) with ties, range, quartiles (`exclusive` hinges and `inclusive` linear interpolation, stated explicitly in output), IQR, $1.5 \times \text{IQR}$ fences & outliers, five-number summary, population vs sample variance & SD, z-scores, percentiles ($0..100$), frequency tables, histogram bins, and box-plot data.
  - `regression_correlation_steps`: computes exact OLS least-squares regression line $\hat{y} = m x + b$ and Pearson correlation $r$ with explicit sum-of-squares steps; zero variance or $n < 2$ returns explained `UnsolvedResult(reason_code="undefined")`.
- **Probability, distributions & $z/t$ inference**:
  - `probability_steps`: `basic`, `complement`, `union`, `conditional`, `independence` check, and `bayes` posterior updates with zero-denominator / out-of-range guards (`reason_code="undefined"`); Part 09 [`Solver.combinations`](../../src/stepsolver/solver.py) and `Solver.permutations` reused directly.
  - `discrete_distribution_steps`: computes $E[X], \operatorname{Var}(X), \sigma_X$ enforcing $p_i \ge 0$ and $\sum p_i = 1$.
  - `distribution_steps`: Binomial (PMF/CDF), Geometric (PMF/CDF), Poisson (PMF/CDF), and Normal (PDF + exact CDF via `sp.erf` wired cleanly through [`sympy_conversion.py`](../../src/stepsolver/sympy_conversion.py)).
  - `confidence_interval_z_t_steps`: deterministic 1-sample $z$ and Student-$t$ confidence intervals and two-sided hypothesis test $p$-values via `mpmath` (`erfinv`, `erfc`, `betainc`).

## Tests added (ids)

- `tests/test_part23_stats_prob.py` (3 test functions):
  - `test_descriptive_stats_vs_python_statistics_and_edge_cases`
  - `test_regression_correlation_probability_distributions_and_inference`
  - `test_part23_edge_and_error_branches`

## Measured timings (warm, local VM, mean of 3 calls)

- `descriptive_stats(n=8, weights)`: `102.56 ms`
- `regression_correlation(n=4)`: `15.29 ms`
- `distribution(normal cdf)`: `28.74 ms`
- `confidence_interval_z_t(t)`: `5.43 ms`

## Verification & quality checks

- `tests/test_part23_stats_prob.py` with coverage: **3 passed**, **95.54% branch+line coverage** (`statistics_prob.py`).
- `mypy`, `pyright`, and `ty check` (`statistics_prob.py`, `sympy_conversion.py`, `test_part23_stats_prob.py`): 0 errors, 0 warnings.
- Combined regression suite across Part 22, Part 23, Part 09/15/core API (`71 passed`), `poetry check --strict`, and `git diff --check`: passed.
