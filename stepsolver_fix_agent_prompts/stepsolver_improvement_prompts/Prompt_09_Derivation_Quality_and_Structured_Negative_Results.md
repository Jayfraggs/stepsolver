# Prompt 09 — Substantive Derivations and Structured Undefined/Divergent Results

Implement general derivation rules in the existing StepSolver fork (revision `25b6f49c` or current branch). Inspect its step schema, rule names, scoring/diagnostic conventions, outcome hierarchy, and benchmark adapters before changing them. Add tests and execute them; do not hard-code case IDs into runtime logic.

## Mission

Reduce opaque/empty derivations by adding reusable worked-step templates for equation solving, limits, sequences/series/sums, and systems. Also ensure mathematically undefined or divergent problems return structured negative outcomes with explanatory steps rather than empty-step failures or misleading `UnsolvedResult`s.

## A. Radical, absolute-value, logarithmic, and exponential equations

Target benchmark examples include V2 L02, L06, L12 and Hard N01, N03, N04, N05, N06, N07, N11. Build general templates from detected mathematical structure.

- **Radical equations** (`sqrt(A) = B` and supported generalizations): isolate the radical; state required domain/sign conditions (for principal real square roots, `A >= 0` and `B >= 0`); square both sides; solve the resulting equation; substitute candidates into the original equation and explicitly reject extraneous roots.
- **Absolute-value equations** (`|A| = B`): note `B >= 0` where applicable, split into `A = B` and `A = -B`, solve each branch, and combine/deduplicate valid solutions.
- **Logarithmic equations**: establish every log argument's domain before applying log identities; for `log(A) + log(B) = C`, show the combination only when the log bases/conditions permit it, exponentiate, solve, then remove candidates violating the original domain.
- **Exponential equations**: use valid matching-base transformations or logarithms; state any domain restrictions and check candidate solutions in the original equation.
- Steps must be generated from actual AST/expression patterns, not copied as static prose for the benchmark cases. Avoid invalid transformations (for example, squaring without checking extraneous roots).

## B. Limits, oscillation, squeeze theorem, series, and summations

Target examples include V2 H09 and Hard S05, S07, S08, S09, S14, S15, S16, S17. The report also names series/sum families S09–S12, S16, S17; cover those general patterns where present in the suite.

- **Squeeze/oscillating limits:** for `x*sin(1/x)` as `x -> 0`, show `-1 <= sin(1/x) <= 1`, multiply with the sign-safe bound (`-|x| <= x*sin(1/x) <= |x|`), then use the squeeze theorem. For other oscillatory forms, distinguish bounded-amplitude squeeze cases from genuinely non-convergent oscillation.
- **DNE limits:** for one-sided limits that disagree, evaluate/record the left and right behavior and conclude the two-sided limit does not exist. Do not label every oscillation as unbounded; explain the actual reason.
- **Taylor/Maclaurin series:** where derivatives at the expansion point are the applicable method, show the necessary derivative values `f^(k)(0)` and assemble the terms with the correct factorial denominators and order/remainder convention.
- **Finite/infinite sums:** identify and apply the valid arithmetic, geometric (`a/(1-r)` only under its convergence conditions), telescoping, or power-sum formula. Substitute bounds and explicitly handle convergence/divergence and index conventions.
- The derivation must correspond to the actual solved expression and requested order/bounds.

## C. Nonlinear 2×2 and linear 3×3 systems

Target Hard O01 and O02.

- For systems where substitution is suitable, show: (1) solve one equation for a variable, (2) substitute into the other equation and solve the resulting equation, and (3) back-substitute to obtain ordered solution tuples.
- For linear 3×3 systems, use a truthful Gaussian-elimination / row-reduction derivation when that is the actual method; show meaningful row-operation or elimination milestones rather than pretending a substitution method was used.
- Correctly represent zero, one, or infinitely many solutions and handle inconsistent/dependent equations.
- Do not force this template when a different method is necessary; use an appropriate truthful derivation for the detected case.

## D. Structured `UndefinedResult`, `DivergentResult`, and DNE outcomes

Target V2 L04 and L10, and Hard R10, R11, S06, T06.

- An expression such as `1/(x-x)` should return the repository's structured undefined outcome, with explanatory steps showing denominator simplification to zero and why division by zero is undefined. Preserve the existing mathematical meaning and avoid disguising an identically zero denominator as an ordinary removable singularity.
- For divergent/improper integrals or limits, return a structured divergent outcome with steps explaining the failed convergence or limiting behavior. Do not return a finite exact answer just because an intermediate symbolic expression looks finite.
- For S06 (left/right limit mismatch), return a structured DNE outcome where the current result type supports it, with at least two substantive steps comparing the one-sided behavior.
- For T06 (singular matrix with `det(A)=0`), distinguish “matrix is singular” from “the system has no solution”: check consistency/rank where relevant to determine no solution versus infinitely many solutions. Emit the correct structured result and elimination/determinant reasoning.
- Ensure all negative-result types have meaningful, scorable steps and correct worker serialization. If the benchmark scoring adapter currently skips all non-`answer` outcomes, update the adapter/tests only according to its documented contract; do not falsify outcomes just to make the scorer count them as answers.
- Avoid raising an unstructured exception for a mathematically valid undefined/divergent result. Reserve exceptions for actual API/parser/engineering failures.

## Derivation quality rules

- Each step should make a real mathematical contribution. Empty filler, duplicated expressions, or arbitrary rule labels do not count as substantive work.
- Keep a clear distinction between transformations, justifications, domain checks, verification, and the final result.
- Include checks for extraneous solutions, convergence, and restrictions when they are essential.
- Ensure result correctness first; derivation-score optimization must not weaken verification.

## Acceptance gate

- The target equation families receive substantive, mathematically valid steps rather than only “setup / compute exact result / final result.”
- DNE, undefined, divergent, singular-system, no-solution, and infinite-solution outcomes are correctly distinguished and include explanatory steps.
- Add generalized tests for each family, including counterexamples and edge conditions.
- Run existing derivation diagnostics and the targeted V2/Hard subsets; report exact results and any cases still opaque or unsupported.
