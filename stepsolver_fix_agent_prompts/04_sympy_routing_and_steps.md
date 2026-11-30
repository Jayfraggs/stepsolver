# Part 4 of 5 — Route complex roots and weak derivation cases through SymPy

## Mission

Use StepSolver's existing SymPy backend as the computation path for complex-root problems, relevant unsolved fallbacks, and the nine confirmed cases that currently return opaque placeholder steps. Improve coverage without compromising input validation, truthful verification, the typed public API, or the product requirement for understandable workings.

## 1. Understand the existing backend contract before changing routing

Trace `Solver`, the `SymbolicBackend` protocol, `SympyBackend`, conversion/execution helpers, result variants, and verification. The current project architecture deliberately isolates SymPy behind an adapter and keeps SymPy objects out of the public API. Reuse that architecture rather than calling SymPy ad hoc from the CLI or frontend.

Identify why each case currently fails: limited derivation strategy, a real-only assumption, incorrect backend conversion, a deliberate unsupported-operation boundary, or a failure in verification/rendering. Record the reason so the change addresses the correct layer.

## 2. Complex roots (including C07/K02 where present)

- Ensure supported polynomial/equation solving uses SymPy's complete solution set where the handwritten/custom derivation path cannot represent or discover complex roots.
- For a polynomial with non-real roots such as `x^2 + 1 = 0`, return both exact roots (`i` and `-i`, or equivalent representations) under the project's supported syntax. Do not discard non-real results just because a real-root derivation is easier.
- Prefer exact symbolic values over approximate floats unless the request explicitly asks for numerical approximations.
- Normalize backend results into the project's established result/AST/public serialization types. Keep deterministic, documented solution ordering where practical, but do not write tests that depend on irrelevant ordering if the API does not promise it.
- Make verification compatible with complex solutions. Verification must establish that each returned solution satisfies the equation under the project's semantics, or explicitly report why verification is inconclusive. It must not reject all complex roots solely because they are not real.
- Preserve real-domain restrictions for operations where the input explicitly establishes a real domain; do not globally alter assumptions just to make one polynomial pass.

## 3. Route eligible `Unsolved` outcomes to SymPy

Add a narrow, deliberate fallback in the orchestration layer for recognized, validated operations when the current derivation strategy returns an `Unsolved` result or cannot produce a supported derivation. Before implementation, determine whether a SymPy attempt already occurred and where the missing route belongs.

Rules:

1. The fallback is for a valid, recognized operation whose supported computation may be possible through the symbolic backend. It is not a way to bypass parse errors, unknown-function validation, invalid input, division-by-zero/domain errors, timeouts, or security boundaries.
2. Do not turn an unsupported SymPy `UnevaluatedExpr`, an incomplete answer, or a backend exception into a fake `ExactResult` or `Verified` status.
3. Keep a clear distinction among: exact verified result, known divergent/undefined outcome, unsolved/unsupported result, and validation failure.
4. Avoid redundant repeat computations or recursion loops where the fallback returns to the same derivation strategy. Establish a clear one-way/guarded dispatch path.
5. Convert and validate the backend output before returning it through the public API. Do not leak raw SymPy objects.

## 4. The nine opaque-step cases: use SymPy for computation, not as an opaque display shortcut

Use the exact nine regression cases identified in Part 2. Their reported categories include differential equations/ODEs, matrices, and inequalities; discover the actual full set from existing fixtures or the benchmark report rather than guessing.

For each case:

- Dispatch the mathematical operation through the existing SymPy backend/execution adapter when the current step strategy would otherwise emit a single generic `Compute exact result` placeholder.
- Preserve operation-specific validation and domain assumptions.
- Return the correct domain result, and construct student-facing steps using existing meaningful derivation strategies where available: e.g. explain the setup and method, show relevant transformations/row operations/solution conditions, and include the final result as confirmation.
- If the backend can compute the result but StepSolver cannot yet explain it honestly, do not fabricate a sequence of steps or describe one opaque result as a detailed derivation. Prefer a clear `Unsolved`/limited-explanation outcome (with the supported answer only if the existing result contract allows an answer without verified steps) until a truthful derivation is implemented. Follow the current `AGENTS.md` requirement: supported exact results should have nonempty human steps and should avoid the opaque placeholder.
- Keep matrix shapes, equality constraints, inequality direction/solution sets, constants of integration, and ODE conditions faithful to the operation's semantics.

Write case-specific tests that demonstrate the target dispatch path and validate actual mathematical output. Include at least one normal supported path that must not be routed into fallback unnecessarily.

## 5. Verification and errors

- Review whether verification checks equations/inequalities/matrices/ODEs using operation-specific logic. Never accept a result just because the backend returned an object.
- Preserve conditions and exclusions such as denominators being nonzero, logarithm domains, or solution-family constraints where they matter.
- On backend failure, return the established honest unsolved/error result; don't suppress the failure and then label the original input as verified.
- Keep unknown-function and undefined-division regressions from Part 3 passing through the new routes.

## 6. Performance and dependency scope

The report says StepSolver is slower and brings a relatively heavy dependency set, including FastAPI/Uvicorn. Do not use this task as permission to remove web/runtime dependencies or redesign packaging. Avoid duplicate backend calls, repeated conversion, and unnecessary expensive symbolic work within the targeted fixes. If useful, record simple before/after timings for the target fixtures, with the same interpreter/environment and no flaky hard speed threshold; correctness is the release gate.

## Completion checklist

- [ ] Complex-root cases return a complete, exact solution set where appropriate.
- [ ] Eligible `Unsolved` cases can reach SymPy through guarded orchestration.
- [ ] All nine identified opaque-step cases use the intended backend route and have tests.
- [ ] Exact results are converted and verified honestly; unsupported or invalid inputs are not mislabeled.
- [ ] Public API/result types and the custom-AST/SymPy boundary remain intact.
- [ ] The regression suite from Parts 2 and 3 remains green.

Proceed to Part 5 only after implementation, routing, and regression tests are complete.
