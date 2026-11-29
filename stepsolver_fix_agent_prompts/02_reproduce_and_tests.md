# Part 2 of 5 — Reproduce the defects and write regression tests first

## Mission

Build a small, explicit regression suite for the reported cases before changing implementation code. Locate existing benchmark/test fixtures (including IDs such as `A05`, `A07`, `C07`, and `K02`) and reuse their exact inputs and expected behavior wherever the repository contains them. Do not invent missing benchmark inputs or assume that an ID exists in the source tree.

## 1. Trace the real execution path

Follow each input through parsing, AST construction, solver orchestration, SymPy conversion/execution, result verification, formatting, and public serialization. Identify the narrowest layer that owns each defect. Prefer a shared, reusable fix over a result-specific string replacement.

Search the code and tests for the formatter entry points (the README currently documents `format_expression`), result variants such as exact/unsolved/divergent outcomes, unknown-function handling, `ZeroDivisionError`, complex root handling, and the opaque `Compute exact result` fallback. Confirm public APIs and test fixtures from the checked-out revision.

## 2. Add a regression for exponent precedence and negative bases

Cover at minimum:

- `(2^3)^2`: the rendered expression must visibly retain parentheses around the *entire left exponent base*, e.g. `(2 ^ 3) ^ 2` in ASCII or `\left(2^{3}\right)^{2}` in LaTeX. It must not render as `2 ^ 3 ^ 2` because that normally means `2^(3^2)`.
- `(-3)^2`: the rendered expression must visibly group the negative base, e.g. `(-3) ^ 2` or `\left(-3\right)^2`. It must not render as `-3 ^ 2`, which normally means `-(3^2)`.

Test the actual public formatter/payload path used by the application, not just a helper that the application does not call. Assert numeric/symbolic meaning as well as display, using AST/SymPy equality or the repository's supported result types. Add nearby precedence regressions as appropriate: `2^(3^2)` versus `(2^3)^2`, `(-x)^2`, `-(x^2)`, and a negative exponent such as `2^(-3)`. Preserve existing formatting conventions and associativity.

## 3. Add regressions for function validation

- An unrecognized call such as `frobnicate(x)` must not return an exact-looking result or a `Verified` status merely because the function is echoed or left unevaluated.
- `ln(x)` must either be deliberately recognized as the natural logarithm and normalized to the project's supported logarithm representation, with a test confirming equivalence to `log(x)`, **or** be rejected as an unsupported function. Choose based on the project's documented syntax and intended compatibility; do not silently treat it as a verified mathematical result.
- Retain positive tests for every documented/supported function family, for example `sin`, `cos`, `exp`, and `log`, if those are in the project's actual supported function whitelist.
- Test variations in nesting, e.g. `frobnicate(x + 1)`, and unknown names nested within otherwise valid expressions. Validation must happen before a fallback can make the input look successfully solved.

Use the parser's typed error/result conventions. Do not introduce unrestricted Python `eval`, dynamic imports, arbitrary `getattr`, or arbitrary SymPy function construction just to accept function names.

## 4. Add regressions for undefined division

Test the equivalent of `1/(x-x)` using the public syntax and parser supported by the project. Because symbolic simplification can collapse `x-x` to zero, the test must exercise the actual failure point. Required behavior:

- no uncaught `ZeroDivisionError` escapes the public solver/API;
- no exact or `Verified` answer is returned for an expression undefined due to division by zero;
- the result is a clear, typed invalid/undefined/unsolved outcome consistent with existing public contracts;
- ordinary valid division still works.

Also cover a literal zero denominator such as `1/0` only if the grammar is intended to accept it, and use `pytest.raises` only if the documented API contract explicitly requires an exception. Do not weaken tests to accept arbitrary failures.

## 5. Add regressions for complex roots and fallback cases

- Use the repository's actual `C07` and `K02` fixtures where available. Include a small, unambiguous polynomial with non-real roots (e.g. `x^2 + 1 = 0`) if that matches the supported `solve` grammar.
- Assert the full mathematically correct solution set, including complex roots (for the example, `i` and `-i`, or equivalent exact values). Do not drop roots because they are non-real, coerce them to floats unnecessarily, or label incomplete real-only roots as complete.
- Find and list the **exact nine** existing advanced cases that currently produce a single opaque placeholder step. Record their case IDs, operation, input and expected result/quality in a parameterized test or table-driven fixture. The prompt's known categories include ODEs, matrices, and inequalities, but the agent must discover all nine from project fixtures/benchmark results rather than making up the remaining cases.
- Add tests that show those cases take the intended SymPy fallback route and still produce a correct typed result. Where the project regards an operation as supported and exact, require useful, nonempty student-facing steps rather than one opaque placeholder.
- Test an ordinary input that legitimately remains unsolved so the change does not mislabel all unsupported work as solved.

## 6. Keep tests focused and diagnostic

Prefer small parameterized tests near existing related tests. Name tests by behavior, assert public behavior and mathematical meaning, and avoid brittle assertions about private implementation details unless a routing test needs an explicit spy/mock. A routing test should prove that the expected backend path is taken without pinning harmless internal call order.

## Completion checklist

- [ ] Reproductions exist for A05/A07 (or equivalent identified fixtures).
- [ ] Unknown-function behavior and the `ln` compatibility decision are tested.
- [ ] Undefined division is tested through a public entry point.
- [ ] Complex-root completeness is tested with exact values.
- [ ] All nine opaque-step cases are identified from real fixtures and covered.
- [ ] New tests fail for the reported defects before the implementation changes, where the baseline supports reproducing them.

Proceed to Part 3 after the regression tests and their inputs are understood.
