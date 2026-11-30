# Part 11 — Inequalities

**Goal:** complete single-variable inequality coverage with interval/set-builder answers and sign charts.
**Depends on:** 10.

## Build
- Linear (sign flip on negative multiply/divide, stated explicitly), quadratic, higher-degree polynomial,
  rational (**excluded denominator roots always open**, multiplicity effect on sign changes), absolute-value
  (`|f|<a`, `|f|>a`, `|f|<|g|` via cases/squaring with justification), radical, exponential and logarithmic
  (domain first), compound ("and"/"or"/chains `a<f<b`), systems of one-variable inequalities (intersection).
- **Sign-chart data structure:** critical points (exact), factors with multiplicity, sign per interval, the
  test point used and why; used by the explanation and available as scene data.
- Answers: interval notation, set-builder, and number-line data (points with open/closed flags). Empty set and
  "all reals (in the domain)" handled and labelled.
- Parameterised inequalities with case splits (basic cases only; else `unsupported`).
- Methods: sign chart, graphical (data via Part 14 once available), algebraic case analysis.

## Tests
- Named regressions for the reported rational, higher-degree and absolute-value inequality failures.
- Random-sample verification: sample points inside/outside each returned interval and test against the original
  inequality at high precision; boundary points checked exactly.
- Excluded-root and multiplicity edge cases.

## Acceptance
Capability matrix inequalities row demonstrated; `docs/interval-notation.md` explains output conventions.
