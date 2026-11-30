# Part 23 — Statistics and elementary probability

**Goal:** deterministic descriptive statistics and elementary probability.
**Depends on:** 09.

## Scope note
Photomath's exact in-app statistics scope is not established. Create `docs/stats-scope.md` listing what is built
and what is not; **do not claim parity**.

## Descriptive
Mean, median, mode(s), range, quartiles (**state the quartile method used**; support inclusive and exclusive),
IQR, outliers (1.5×IQR), five-number summary, population vs sample variance and SD, weighted mean, z-scores,
percentiles, frequency tables, histogram-bin data, box-plot data, correlation and least-squares regression with steps.

## Probability
Sample spaces, basic probability, complement, union/intersection, conditional probability, independence, Bayes
(numbers given), expected value and variance of a discrete distribution, counting (reuse Part 09), binomial,
geometric, Poisson and normal distributions (exact formulas; normal CDF via the error function).
Stretch: confidence intervals and z/t tests (deterministic, via SymPy/mpmath special functions).

## Rules
Typed list/table input only. State assumptions (sample vs population, tie-handling, interpolation method) in the
result. Division by zero or empty data -> explained `undefined`.

## Tests
Compare against `statistics`/`fractions` oracles on seeded data; known textbook examples; edge cases (n=1, ties,
all-equal data, even/odd length).

## Acceptance
Capability matrix statistics/probability rows demonstrated for the built scope, others `not established`.
