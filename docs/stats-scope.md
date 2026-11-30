# Part 23 Statistics and Elementary Probability Scope Note

Photomath's exact in-app statistics and probability scope is **not established**; StepSolver does **not** claim parity.

## Built (Deterministic, Typed Inputs Only)

- **Descriptive statistics (`descriptive_stats_steps`, `regression_correlation_steps`)**:
  - Arithmetic mean, weighted mean, median, mode(s) (supports multimodal & uniform ties), range.
  - Quartiles (`exclusive` / TI-84 method and `inclusive` / linear interpolation method, explicitly reported), IQR, $1.5 \times \text{IQR}$ fences & outliers, five-number summary, percentiles ($0 \dots 100$).
  - Sample ($n - 1$ denominator) vs population ($n$ denominator) variance and standard deviation; z-scores.
  - Frequency tables, fixed-count histogram bins, and box-plot summary data.
  - Pearson correlation coefficient $r$ and ordinary least-squares line $\hat{y} = m x + b$ with explicit covariance/sum-of-squares steps.
- **Probability & distributions (`probability_steps`, `discrete_distribution_steps`, `distribution_steps`, `confidence_interval_z_t_steps`)**:
  - Counting via Part 09 (`combinations`, `permutations`), complement, union, intersection, conditional probability, independence test, and Bayes' theorem (tabular/numeric inputs).
  - Arbitrary finite discrete distributions ($E[X]$, $\operatorname{Var}(X)$, $\sigma_X$).
  - Binomial (PMF & CDF), Geometric (PMF & CDF), Poisson (PMF & CDF), Normal (PDF + exact CDF via $\operatorname{erf}$).
  - Stretch: deterministic 1-sample $z$ and Student-$t$ confidence intervals and hypothesis test statistics / two-sided $p$-values via `mpmath` (`erf` and incomplete beta `betainc`).

## Not Built / Explicitly Out of Scope

- Multivariate ANOVA, non-parametric rank tests (Mann–Whitney, Kruskal–Wallis), chi-square goodness-of-fit, logistic/nonlinear regression, MCMC/Bayesian conjugate sampling, and natural-language word-problem extraction.
- Division by zero ($n = 0$, $n < 2$ for sample variance, $\sigma = 0$, $P(B) = 0$, zero total weight, invalid distribution sums $\ne 1$) returns explained `UnsolvedResult(reason_code="undefined")`.
