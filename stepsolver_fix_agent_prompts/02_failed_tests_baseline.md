# Failed-test baseline and Part 3 status

This document records the red baseline produced by the Part 2 regression tests and the
status after the Part 3 fixes.

The documentation lives outside the fork so the eventual contribution stays limited to
source, tests, and user-facing syntax documentation.

## Commands

Baseline and current focused run:

```powershell
poetry run pytest tests/test_formatter.py tests/test_advanced_backend_steps.py tests/test_parser.py tests/test_solver.py -q --tb=short
```

Full suite:

```powershell
poetry run pytest -q --tb=line
```

## Baseline summary

The regression suite contains **31 cases that fail against the unmodified
implementation**. They cover seven defect groups:

| Group | Failing cases | Baseline behavior |
|---|---:|---|
| Power-base formatting | 5 | `(2^3)^2`, `(-3)^2`, `(-x)^2`, `2^(-3)`, and `x^(-y)` rendered without required grouping |
| Public payload formatting | 3 | `solve_payload` exposed the same ungrouped bases for `simplify((2^3)^2)`, `expand((-3)^2)`, and `simplify((-x)^2)` |
| `ln` parser alias | 1 | `ln(x)` stayed an unknown function instead of the supported natural logarithm |
| `ln` solver equivalence | 1 | `diff(ln(x),x)` returned `UnsolvedResult` while `diff(log(x),x)` was exact |
| Undefined division | 5 | `1/(x-x)`, `simplify(1/(x-x))`, `sqrt(1/(x-x))`, `1/0`, and `diff(1/(x-x),x)` returned unsolved or exact results instead of a typed undefined result |
| Unknown functions | 5 | `frobnicate(x)`, `frobnicate(x + 1)`, `sin(frobnicate(x))`, `frobnicate(x) + 1`, and `diff(frobnicate(x),x)` were accepted or lost the function name |
| Complex roots | 2 | `solve(x^2+1=0,x)` and `solve(x^2+2*x+5=0,x)` were reduced to `NoSolutionValue` |
| Advanced opaque steps | 9 | Nine documented operation families returned one `Compute exact result` step |
| **Total** | **31** | |

## Power-base and payload failures

Failing test IDs:

- `test_powers_keep_semantically_required_grouping[(2^3)^2-...]`
- `test_powers_keep_semantically_required_grouping[(-3)^2-...]`
- `test_powers_keep_semantically_required_grouping[(-x)^2-...]`
- `test_powers_keep_semantically_required_grouping[2^(-3)-...]`
- `test_powers_keep_semantically_required_grouping[x^(-y)-...]`
- `test_frontend_payload_uses_grouped_power_bases[simplify((2^3)^2)-...]`
- `test_frontend_payload_uses_grouped_power_bases[expand((-3)^2)-...]`
- `test_frontend_payload_uses_grouped_power_bases[simplify((-x)^2)-...]`

Observed baseline payload values:

```text
simplify((2^3)^2)  -> before_ascii "2 ^ 3 ^ 2"   before_latex "2^{3}^{2}"
expand((-3)^2)     -> before_ascii "-3 ^ 2"      before_latex "-3^{2}"
simplify((-x)^2)   -> before_ascii "-x ^ 2"      before_latex "-x^{2}"
```

Root cause: a power's left operand was formatted at the power precedence itself, so a
nested power was not parenthesized. Number and unary-minus nodes also ignored the
requested parent precedence. The LaTeX path had the same left-operand and unary problem.

Related non-failing controls:

- `2^(3^2)` already rendered as `2 ^ 3 ^ 2` / `2^{3^{2}}`.
- `-(x^2)` already rendered as `-(x ^ 2)` / `-\left(x^{2}\right)`.

## `ln` failures

Failing test IDs:

- `test_ln_is_normalized_to_the_supported_natural_logarithm`
- `test_ln_is_a_documented_alias_for_the_natural_logarithm`

Observed baseline:

```text
format_expression(parse_expression("ln(x)")) == "ln(x)"
diff(ln(x),x) -> UnsolvedResult: could not evaluate
diff(log(x),x) -> ExactResult: 1 / x
```

Root cause: the ASCII parser had no `ln` alias. MathJSON already maps `Ln` to `log`, so
the parser was the inconsistent entry point.

Decision: `ln(x)` is an explicit alias for the documented natural logarithm `log(x)`.

## Undefined-division failures

Failing test IDs:

- `test_undefined_division_returns_a_typed_undefined_result[1/(x-x)]`
- `test_undefined_division_returns_a_typed_undefined_result[simplify(1/(x-x))]`
- `test_undefined_division_returns_a_typed_undefined_result[sqrt(1/(x-x))]`
- `test_undefined_division_returns_a_typed_undefined_result[1/0]`
- `test_undefined_division_returns_a_typed_undefined_result[diff(1/(x-x),x)]`

Observed baseline:

```text
1/(x-x)                  -> UnsolvedResult: the algebraic result failed symbolic equivalence verification
simplify(1/(x-x))        -> UnsolvedResult: the algebraic result failed symbolic equivalence verification
1/0                      -> UnsolvedResult: the algebraic result failed symbolic equivalence verification
diff(1/(x-x),x)          -> ExactResult
```

Root cause: the backend did not classify an identically zero denominator before
execution. Some paths produced SymPy's `zoo` sentinel and failed verification, while the
derivative path differentiated the undefined expression and returned an exact result.

## Unknown-function failures

Failing test IDs:

- `test_unknown_function_calls_are_rejected_before_verification[frobnicate(x)]`
- `test_unknown_function_calls_are_rejected_before_verification[frobnicate(x + 1)]`
- `test_unknown_function_calls_are_rejected_before_verification[sin(frobnicate(x))]`
- `test_unknown_function_calls_are_rejected_before_verification[frobnicate(x) + 1]`
- `test_unknown_function_calls_are_rejected_before_verification[diff(frobnicate(x),x)]`

Observed baseline:

```text
frobnicate(x)            -> ExactResult
frobnicate(x + 1)        -> ExactResult
sin(frobnicate(x))       -> ExactResult
frobnicate(x) + 1        -> ExactResult
diff(frobnicate(x),x)    -> UnsolvedResult without the function name in the reason
```

Root cause: `SympyConverter.function_to_sympy` fell through to
`sp.Function(name)(*arguments)` for every unknown name, and an echoed symbolic function
was not recognized as an unevaluated operation. The exact-result boundary therefore
accepted it.

## Complex-root failures

Failing test IDs:

- `test_negative_discriminant_returns_the_complete_complex_solution_set[solve(x^2+1=0,x)-...]`
- `test_negative_discriminant_returns_the_complete_complex_solution_set[solve(x^2+2*x+5=0,x)-...]`

Observed baseline:

```text
solve(x^2+1=0,x)       -> ExactResult, value NoSolutionValue
solve(x^2+2*x+5=0,x)   -> ExactResult, value NoSolutionValue
```

Root cause: `SympyBackend._real_solve_result` filters every non-real root before the
quadratic derivation sees the solution set.

These two cases remain red after Part 3 and are assigned to Part 4.

## Advanced opaque-step failures

All nine cases returned one step with rule `Compute exact result`.

| Case ID | Operation | Input | Baseline result |
|---|---|---|---|
| ODE-1 | dsolve | `dsolve(diff(y(x),x)=y(x),y(x))` | `Eq(y(x), C1 * exp(x))` |
| RECURRENCE-1 | rsolve | `rsolve(a(n+1)-a(n)=1,a(n))` | `C0 + n` |
| MATRIX-1 | matrix | `matrix([[1,2],[3,4]])` | `matrix([[1, 2], [3, 4]])` |
| DETERMINANT-1 | det | `det(matrix([[1,2],[3,4]]))` | `-2` |
| INVERSE-1 | inverse | `inverse(matrix([[1,2],[3,4]]))` | `matrix([[-2, 1], [3/2, -1/2]])` |
| RANK-1 | rank | `rank(matrix([[1,2],[2,4]]))` | `1` |
| RREF-1 | rref | `rref(matrix([[1,2],[2,4]]))` | `[matrix([[1, 2], [0, 0]]), [0]]` |
| EIGENVALUES-1 | eigenvalues | `eigenvalues(matrix([[2,0],[0,3]]))` | `{2: 1, 3: 1}` |
| INEQUALITY-1 | solve_inequality | `solve_inequality(x^2<4,x)` | `(-2 < x) & (x < 2)` |

Failing test IDs are the parameterized
`test_advanced_operation_has_student_facing_steps[...]` entries.

Root cause: `SympyStepBuilder.detailed_steps` only dispatches algebra, solve, diff,
integrate, limit, and sum. Every other operation falls through to the opaque fallback in
`SympyBackend._solve`.

The nine fixtures were identified from the repository's own operation inputs rather than
invented. The upstream benchmark identifiers mentioned in the task pack (`A05`, `A07`,
`C07`, `K02`) do not exist in this revision or in the two `agent/*` branches.

These nine cases remain red after Part 3 and are assigned to Part 4.

## Part 3 status

Passing after Part 3:

- All power-base and payload formatting regressions.
- Both `ln` regressions.
- All five undefined-division regressions.
- All five unknown-function regressions, including the multi-letter name nested in `diff`.
- Positive controls for `sin`, `cos`, `exp`, `log`, single-letter abstract functions in
  calculus, and ordinary rational division.

Still failing, intentionally:

- The two complex-root regressions.
- The nine advanced opaque-step regressions.

Current full-suite result after Part 3:

```text
2 failed  - tests/test_solver.py (complex roots)
9 failed  - tests/test_advanced_backend_steps.py (opaque steps)
```

No other test in the suite failed.

## Part 4 status

All eleven Part 3 failures are now green:

- `solve(x^2+1=0,x)` and `solve(x^2+2*x+5=0,x)` return the complete exact complex
  solution sets.
- All nine advanced operation fixtures now have operation-specific, verified derivations.
- Complex roots are verified over the complex domain; the solver no longer silently
  filters every non-real root.
- The advanced builders return `UnsolvedResult` when they can compute a backend value but
  cannot independently verify a human derivation, instead of presenting an opaque step.

Additional edge-case coverage was added in
`tests/test_advanced_step_builder_edges.py` for backend-value mismatches, malformed
queries, singular inverses, repeated eigenvalues, non-polynomial inequalities, and
rootless inequalities.

Final validation (Part 5):

```text
pytest:  568 passed
coverage: 90.50% (threshold 90%)
Ruff:    pass (ruff check . and ruff check --fix --exit-non-zero-on-fix .)
mypy:    pass (poetry run mypy src tests)
Pyright: pass
ty:      pass
Poetry:  poetry check --strict and poetry build pass
Frontend: 26 tests pass; production build passes
git diff --check: clean
```

`poetry run pre-commit run --all-files` could not run because pre-commit's isolated
hook environment tried to reach PyPI and the network was unavailable. The equivalent
local gates listed above were run directly. A whole-repository `ruff format --check .`
reports only the pre-existing unformatted `src/stepsolver/derivation/definite_integrals_basic.py`;
all changed files pass the formatter check and that unrelated file was left untouched.

Known limitation: an irreducible higher-degree equation such as `solve(x^5-x+1=0,x)`
still exposes SymPy's `CRootOf` representation in the exact result. It is not one of the
reported defects, and the derivation now labels the approximations honestly as covering
all complex roots rather than claiming only real roots.

Commit: `25b6f49 Fix complex roots and explain advanced operations`
Branch: `fix/printer-validation-sympy-fallbacks`
Pushed to: `origin` (`Jayfraggs/stepsolver`). Upstream was not pushed.
