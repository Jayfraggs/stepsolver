# Part 13 — Function analysis service

**Goal:** first-class function analysis feeding the graph engine and explanations.
**Depends on:** 10, 12.

## Output model
`FunctionAnalysis` made of `Finding[T]` values, each labelled `exact`, `approximate`, `unresolved` or
`not_applicable`, with an `analysis_ref` id (so a graph annotation can link back to its derivation) and
optional steps. **Never invent a value when symbolic analysis fails.**

## Findings
Domain (interval set, from radicals/logs/denominators/tan); range where feasible (extrema + limits, quadratics,
bounded trig, monotonic pieces); x- and y-intercepts; real roots with multiplicities; local extrema (first and
second derivative tests, endpoint handling on restricted domains); increasing/decreasing intervals; inflection
points and concavity; asymptotes (vertical, horizontal, oblique) and **holes**; even/odd/symmetry; period/amplitude;
continuity and discontinuity classification (removable, jump, infinite).

## Function operations
Evaluation `f(a)`; arithmetic (`f+g`, `f*g`, `f/g` with combined domain); **composition** `f∘g` with domain;
**inverse** (solve for x, restrict domain/range, verify `f(f⁻¹(x))=x`, flag non-invertible via a horizontal-line
test and suggest a restricted domain); **transformations** (identify parent function and shifts/stretches/
reflections from the algebraic form); **tangent and normal line** at a point; intersections of two functions
(exact when solvable, otherwise numerical with validation); piecewise functions.

## Tests
- The graph cases G-02, G-03, G-04, G-05, G-06, G-07, G-09, G-11 as analysis tests.
- Property tests: roots satisfy f=0; extrema have f'=0 (or non-differentiable point flagged); inverse composition identity.
- Unresolved/approximate labelling tests on hard inputs; timeouts honoured.

## Acceptance
`analyze_function(expr, options)` and CLI `analyze` exist; capability matrix function-analysis rows demonstrated.
