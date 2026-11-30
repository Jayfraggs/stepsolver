# Part 3 — Add real numerical root finding and worked Newton steps (K03/K04)

## Goal

Give StepSolver an intentional numerical root-finding API instead of sending numerical problems through generic symbolic `solve`. The benchmark case K03 is `cos(x) = x` with initial guess `0.7`; K04 is `x^5 - x - 1 = 0` with no explicit guess.

## 1. Design the public API in the project's idiom

Inspect the current AST, operation enum, `Solver`, `SymbolicBackend`, result union, serialization, CLI/web presentation, and tests before choosing an implementation. Add a documented API that the benchmark adapter can invoke directly, for example:

```python
Solver().nsolve("cos(x) = x", var="x", guess=0.7)
```

or the equivalent first-class `nsolve` query if that is more consistent with the repository. Avoid requiring the adapter to rewrite `cos(x) = x` into a generic symbolic `solve` call. If the API returns a new numeric result type, carry it through the public result union and any affected formatter/presentation layer; do not represent a decimal approximation as an exact symbolic result just to reuse `ExactResult`.

Define and document the semantics for: equation versus residual input, variable selection, guess type, numeric precision/tolerance, maximum iterations, real versus complex solving, convergence failure, and missing initial guess. Keep old `Solver.solve(...)` behavior backward compatible.

## 2. Implement guarded numerical solving

- Prefer the repository's installed SymPy numerical solver (`nsolve`) or `mpmath.findroot` behind the backend boundary. Do not write an unbounded Newton loop or add a new heavyweight dependency for this task.
- For an equation `lhs = rhs`, solve the residual `f(x) = lhs - rhs`; use a real symbol/real solver path when the query domain is real.
- For K03, use the supplied starting value `x0 = 0.7`. The expected root is approximately `0.73908513321516`; the benchmark tolerance is `1e-8`.
- Verify the returned value is finite, satisfies the residual tolerance, and matches the requested solution domain. If a candidate did not converge or is a pole/complex value where real was requested, return a meaningful unsolved/failed numeric outcome instead of presenting it as verified.
- Handle expected numerical failures (nonconvergence, invalid start, zero derivative, singular Jacobian, overflow, non-finite values) without uncaught raw exceptions. Bound iterations and retries.
- When a guess is omitted, use a documented deterministic strategy appropriate to the expression. For a polynomial such as K04, polynomial root computation or bounded deterministic candidate guesses may be appropriate. Do not imply arbitrary transcendental equations have a unique root when no initial guess was provided. If no safe default exists, explain that an initial guess is needed.

## 3. Emit real, checkable Newton-method derivation steps

For K03, generate a worked derivation from the actual iteration values rather than hardcoding the final root or a decorative formula. It should include:

1. Define `f(x) = cos(x) - x` and `f'(x) = -sin(x) - 1`.
2. State Newton's update `x_(n+1) = x_n - f(x_n)/f'(x_n)` and the initial guess `x_0 = 0.7`.
3. Show two or three numerical iterations with values computed at the configured precision, followed by the approximate root and a residual/convergence check.

Every numerical step must be consistent with the values and formula. Add typed notes/steps if the existing result model supports them; do not emit one opaque “numeric solver returned a root” placeholder. Verification should check the iteration equation and final residual within the documented tolerance.

## 4. Integrate the benchmark adapter honestly

If the benchmark harness/worker code is available in the current workspace and in scope, update the StepSolver adapter to call the new `nsolve` API directly for cases whose operation is `nsolve`. Do not change the reference values or scoring rules. If the adapter lives in a separate repository/file that is not available, implement and test the public API in StepSolver and report the exact adapter call needed; do not claim the external benchmark used the new path until it did.

Also inspect the recorded override accounting. The provided baseline says adapter overrides were used for E05/F05 (`ln` normalization) and J01/J02 (ODE syntax). Removing only the two `ln` overrides leaves 2/72 = about 2.8%, which is still above a strict 2% ceiling. Part 4 therefore must either eliminate the ODE overrides through native supported syntax or clearly report that the adaptation target remains unmet; do not claim that `ln` aliasing alone passes it.

## Required tests

- K03 using guess `0.7` returns a numerical result within `1e-8` of `0.7390851332`, with a finite small residual and at least two genuine Newton iterations shown.
- `f(x)`, `f'(x)`, iteration values, and final approximation are internally consistent. The derivation scorer's milestone vocabulary should naturally detect Newton/iteration/numeric/root/initial guess.
- K04, with no guess, finds the real root near `1.1673039782614187` (within the existing tolerance). Do not hardcode the specification's known inaccurate printed value `1.167304015`; the benchmark report validated the actual root and allows additional complex roots.
- Test one invalid start or nonconvergent equation; it must fail safely with a meaningful typed outcome and no uncaught numerical exception.
- Test complex/non-real candidates against a real-domain request and avoid reporting them as valid real roots.
- Test old symbolic `solve` behavior remains unchanged for algebraic examples and that the direct numeric API is covered by unit/integration tests.
- Test public formatting/serialization for the numeric result if the result union/presentation changes.

## Acceptance criteria for Part 3

K03 is solved through a numeric API, produces real worked steps, and passes both the mathematical judge and derivation-quality checks. K04 still passes with the verified root and no altered benchmark fixture. Failures are bounded and typed, not raw exceptions.
