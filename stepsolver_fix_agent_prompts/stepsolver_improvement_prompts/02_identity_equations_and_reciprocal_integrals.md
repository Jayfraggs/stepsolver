# Part 2 — Fix identity equations (C10) and reciprocal integration (G04)

## Goal

Implement C10 and G04 in StepSolver's typed result/derivation architecture. Add tests before or alongside the implementation. Do not return a result merely because its printed text looks right: ensure the result type, domain, and verifier agree with the mathematics.

## A. C10 — identity equation has all admissible solutions

Benchmark input:

```text
solve(2*x + 1 = 2*x + 1, x)
```

Expected canonical result: all real numbers, equivalent to benchmark `{"kind":"all","domain":"Reals"}` for this unrestricted input. The result must no longer be `UnsolvedResult`.

### Implementation requirements

1. In the equation-solving path, form `lhs - rhs` and determine whether it is provably identically zero using exact symbolic reasoning. Structural equality may be a fast path; otherwise use the repository's trusted exact equivalence utility. Do not infer identity from samples or from a merely inconclusive zero test.
2. Represent the answer using the current typed result model. Prefer `ExactResult` as requested, but inspect the `MathValue`/solution-set representation first. If it cannot express a universal solution set and exclusions, add the smallest well-typed value (for example, a universal/domain-restricted solution-set value) and carry it consistently through formatting, presentation, and serialization. Do not smuggle `Reals` into an ordinary scalar expression or leave an opaque placeholder that the benchmark cannot parse.
3. Determine the original equation's admissible domain before simplifying. The identity `1/(x - 1) = 1/(x - 1)` means all real `x` except `1`, not all of `Reals`. Preserve exclusions from both original sides. If the project cannot yet derive a domain condition soundly, state that limitation and implement only the soundly supported scope rather than overclaiming.
4. Add a short, meaningful worked step: subtract matching sides / cancel identical expressions, yielding `0 = 0`, followed by the conclusion “all admissible real values” (or the project's equivalent language). Ensure a verified transformation is attached to the step.
5. Keep the no-solution case separate: a nonzero constant residual is not an identity and must not return all real numbers. A zero test that is unknown must not return the universal set.

### Required tests

- C10 returns a successful exact/all-solutions result and not `UnsolvedResult`; canonicalized output matches the benchmark's all-real answer.
- At least one non-identity equation such as `2*x + 1 = 2*x + 2` does not return all real numbers.
- A domain-sensitive identity such as `1/(x - 1) = 1/(x - 1)` preserves `x != 1` if the parser/domain model can express it. Test both the typed result and the user-facing representation.
- Its derivation shows cancellation to `0 = 0` and a non-opaque conclusion.
- Existing equation, no-solution, inequality, and domain-sensitive tests remain passing.

## B. G04 — integrate `1/x` as `ln(abs(x)) + C` over the real domain

Benchmark input:

```text
integrate(1/x, x)
```

The antiderivative must work on both intervals `x < 0` and `x > 0`. Returning only `log(x)` is wrong for real negative inputs, and returning `UnsolvedResult` is not acceptable once the supported rule can be represented safely.

### Implementation requirements

1. Add or repair a narrow reciprocal/logarithmic integration rule. For `1/x`, return a native AST equivalent to `ln(abs(x)) + C` (or the project's canonical natural-log representation such as `log(Abs(x)) + C`). Prefer the existing AST function/absolute-value nodes; do not bypass the AST with an unparsed string.
2. If extending to the general `u'/u` rule, only apply it when the numerator is demonstrably the derivative of the denominator (up to a constant factor) and the domain treatment is sound. Do not let the rule shadow more general, already-correct integration strategies.
3. Preserve the singularity at `x = 0` in the result/step's domain information. The result is valid on each connected interval excluding zero; do not claim a globally defined real antiderivative through zero. Keep the project's convention for the integration constant `C`.
4. Verify the resulting antiderivative by differentiation. Where the request's domain is real, construct the verifier's SymPy symbol with a real assumption when appropriate so `diff(log(Abs(x)), x)` can reduce to `1/x`. Do not use assumptions to hide an actual domain mismatch.
5. Include a worked step identifying the logarithmic rule and the absolute value/domain reason. The benchmark derivation scorer expects evidence for `abs`/absolute value as well as an integration-rule explanation.

### Required tests

- `integrate(1/x, x)` returns a successful result whose final answer is equivalent to `log(Abs(x)) + C` and includes the absolute value.
- Differentiating the displayed antiderivative recovers `1/x` for a real `x` away from zero. Also check real-valuedness at representative negative and positive points such as `-4`, `-1/2`, `1/2`, and `4`.
- The derivation does not contain only an opaque final-result statement; it names the logarithmic/reciprocal rule and preserves the `x != 0` condition in the model where supported.
- Nearby regressions: `integrate(1/(x + 1), x)` if the general rule is implemented; `integrate(3*x^2, x)`, `integrate(2*x + 5, x)`, and `integrate(cos(x), x)` still produce the same correct answers and meaningful steps.
- Existing verifier/domain tests continue to pass, including any test designed to reject `log(x)` as a real antiderivative for negative `x`.

## Acceptance criteria for Part 2

- C10 and G04 are no longer declined in the direct solver result.
- Their canonical answers and domain behavior pass focused tests independently of the external benchmark.
- No expected answer, score, tolerance, or judge rule is changed to manufacture a pass.
