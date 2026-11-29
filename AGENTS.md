# StepSolver project guidance

## Product goal

StepSolver must teach a person how to solve a problem, not merely expose a computer-algebra
result. An exact answer without a substantive, understandable derivation is a product defect.

## Derivation preferences

- Prefer reusable human methods—algebraic operations, substitution, factoring, differentiation
  rules, integration techniques, L’Hôpital’s rule, convergence tests, and generating methods—over
  jumping directly to a memorized identity.
- Identities may be shown as supporting notes or confirmation, but they should not replace the
  intermediate reasoning when a standard classroom method is available.
- Show one meaningful transformation per step. Do not collapse several operations into an opaque
  “simplify,” “collect,” or “compute exact result” step.
- Explicitly expose why a method applies: indeterminate forms, convergence conditions, domain
  restrictions, nonzero divisors, and other prerequisites belong in the worked solution.
- Display the operation being performed. For example, show terms added to both sides, quotients
  used to divide both sides, derivatives of numerator and denominator, substitutions, and actual
  cancellations before presenting the simplified result.
- Keep the final symbolic identity as a check when it helps, but optimize the main sequence for
  intuition, readability, and correspondence with handwritten mathematics.
- Use structured inline-math fragments for formulas inside prose explanations so the frontend
  renders them as LaTeX. Do not encode formulas with ad-hoc Unicode superscripts or ASCII syntax.
- Use `match` statements for genuine closed variants or operation families when they make the
  dispatch clearer; do not force pattern matching where ordinary conditions are simpler.

## Regression expectations

- Every supported exact result must have nonempty human steps and must avoid the opaque
  `Compute exact result` fallback.
- Add regressions for the reported expression and nearby structural or parameter variations.
- Tests should verify the named method, intermediate transformations, mathematical notes,
  applicability conditions, and absence of backend-specific or plaintext-math leakage.
- Fuzz or systematically vary coefficients, shifts, bounds, functions, and equivalent forms when
  extending a derivation family.

## V2 working agreement

- Keep the engine as the primary product surface on `main`; treat the browser UI as a separate
  runtime branch and do not merge web-only dependencies into the library core.
- Preserve the existing public APIs. Extend them in-place rather than rewriting working modules.
- Prefer small, reviewable patches with a direct regression or proof for the behavior being changed.
- Document any protocol or serialization changes in the docs tree and keep the contract stable
  across engine and UI layers.
- Be honest about uncertainty, untested behavior, and legal provenance. Do not claim that an
  implementation is complete without verifying it with the relevant tests or measurements.
- Keep runtime overhead in check: avoid unnecessary imports, network calls, and heavy operations in
  the import path; keep solver startup and JSON conversion lightweight.

## Hard constraints

- No network access in the test suite; failing sockets or outbound HTTP calls are a regression.
- No browser, FastAPI, or UI frameworks may be imported from `src/stepsolver` on the engine branch.
- Keep the package import name as `stepsolver` and do not change the engine's public surface unless
  the compatibility contract is explicitly updated.
- Keep license and provenance records accurate. If ownership confirmation has not been provided,
  leave the license line intact and document that uncertainty instead of rewriting it.

## Quality gate

Before committing, run the relevant focused regressions, the full Python suite when feasible, Ruff,
mypy, Pyright, ty, Poetry metadata validation, and `git diff --check`.
