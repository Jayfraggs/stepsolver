# Prompt 06 — Domain Semantics, Algebraic Normalization, and Rational Constraints

You are working in the existing StepSolver fork at benchmark revision `25b6f49c` (or the current checked-out branch if it has moved). Implement the correctness fixes below in the real repository. Do not merely write a plan or provide suggested code: inspect the project, make the changes, add regression tests, and run the relevant tests.

## Mission

Fix the domain and algebra-normalization correctness misses without breaking the existing calculator API, derivation model, worker protocol, or other supported operations. Treat benchmark examples as regression fixtures, not as the full specification. First locate the actual parser, expression/MathValue representation, simplification pipeline, constraint propagation, and `stepsolver_worker.py`; file names may differ from this prompt.

## Required fixes

### 1. Real/complex domain propagation — V2 C15

`solve(x^2 + 4 = 0, x)` with `domain: "real"` must return an empty real solution set, not `{-2*i, 2*i}`. The current worker reportedly ignores `case["domain"]` (`domain_assumption_passed: False`).

- Trace where the benchmark case's domain is lost and propagate it through query construction and the StepSolver solve API.
- Add an explicit, validated domain representation/argument (at minimum real versus complex) if the API lacks one.
- Ensure the real-domain branch filters or prevents non-real solutions correctly. Do not accidentally convert “no real roots” into an engine failure.
- Preserve the documented/default domain behavior for inputs that do not specify a domain. Do not silently change global defaults unless the repository contract and tests establish that default.
- Add tests for real and complex domains, including `x^2 + 4 = 0`, a polynomial with both real and complex roots, and a normal all-real-root equation.

### 2. Rational simplification must preserve original exclusions — Hard M04

For `(x^3 - 8)/(x^2 - 4)`, simplify to `(x^2 + 2*x + 4)/(x + 2)` while preserving the original-domain exclusions `x != 2` and `x != -2`. The cancellation of `(x - 2)` must not make the original hole at `x = 2` disappear.

- Before cancellation, analyze the original denominator and collect its real roots as domain restrictions.
- Normalize/factor and cancel the rational expression using sound symbolic operations (for example `factor`, `cancel`, or equivalent project conventions).
- Attach the restrictions in the canonical `introduced_constraints` / domain metadata field used by downstream judging and presentation.
- Keep restrictions distinct from algebraic transformation steps, and avoid duplicate or contradictory constraints.
- Add tests for fully cancellable factors, partially cancellable factors, repeated roots, irreducible real denominators, and denominators with non-real roots (which should not become real-domain exclusions).

### 3. Denest nested radicals — Hard M08

For `sqrt(7 + 4*sqrt(3))`, produce `2 + sqrt(3)` when valid, rather than leaving the nested radical unchanged.

- Add `sympy.sqrtdenest` (or a project-compatible equivalent) in the appropriate simplify/normalization pipeline.
- Include a truthful worked derivation: `sqrt(7 + 4*sqrt(3)) = sqrt((2 + sqrt(3))^2) = 2 + sqrt(3)`, explaining why the positive root is selected.
- Do not apply unsafe denesting transformations that are invalid over the active domain or for symbolic sign-ambiguous terms.
- Add cases for successful denesting, a nested radical that cannot be denested simply, and symbolic expressions where sign assumptions matter.

### 4. Partial-fraction domain restrictions — V2 K07

For `apart(1/(x^2*(x + 1)), x)`, retain the correct decomposition while also reporting `x != 0` and `x != -1`.

- Extract real roots of the original denominator before decomposition.
- Preserve the restrictions in the result metadata through `apart` and worker serialization.
- Add regression tests for repeated poles, multiple poles, and no real poles.

## Implementation requirements

1. Inspect existing conventions and reuse established result types, expression parsing, constraint storage, and serialization. Avoid building a second domain system.
2. Never infer restrictions only from the simplified/final expression; derive them from the original input before cancellation or decomposition.
3. Ensure constraints survive all layers: parser → operation handler → result/value object → `stepsolver_worker.py` serialization → benchmark adapter.
4. Prefer structural assertions on the canonical result plus explicit domain/restriction assertions; do not rely only on pretty-printed strings.
5. Do not hard-code benchmark case IDs or expected answers into runtime logic.

## Acceptance gate

- C15 is strictly correct for the real domain and behaves correctly for the complex domain.
- M04 returns the cancelled/factored expression and preserves both original exclusions.
- M08 returns `2 + sqrt(3)` with a valid derivation.
- K07 returns the decomposition and both restrictions.
- New regression tests pass, existing relevant tests pass, and no other domain/constraint tests regress.
- Report changed files, commands run, test counts, and any remaining limitations. Do not claim success for tests that were not executed.
