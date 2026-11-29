# Part 3 of 5 — Fix formatting, validate functions, and handle undefined expressions

## Mission

Implement the first group of targeted fixes: exponent-base formatting, strict unknown-function handling, and safe handling of division-by-zero expressions. Keep the patch small and preserve StepSolver's parser/AST/result architecture.

## A. Fix exponent-base formatting structurally

1. Fix the shared formatter/precedence logic that renders expressions. Do not patch only the strings `(2^3)^2` or `(-3)^2`, add input-specific special cases, or repair only the final answer line while leaving step expressions wrong.
2. Ensure a power's base is parenthesized whenever omitting parentheses could change interpretation. At minimum, cover:
   - a power expression used as the base of another power: `(2^3)^2`;
   - a unary-negative value/expression used as a power base: `(-3)^2`, `(-x)^2`;
   - the distinction between `2^(3^2)` and `(2^3)^2`;
   - negative exponents and unary negation outside a power.
3. Preserve the language's established power associativity. In most conventional math notation, exponentiation is right-associative, so `2^3^2` means `2^(3^2)`; the renderer must not blur that with `(2^3)^2`.
4. Use the typed AST's operator precedence/parent-child relationship, not fragile string inspection of rendered children. Keep ASCII and LaTeX behavior consistent where both formats are supported.
5. Verify that `format_expression`, solution steps, notes, and serialized/frontend payloads use the corrected formatter. Do not change mathematical values or solver logic just to make the display look right.

## B. Reject or explicitly normalize unsupported function names

1. Find where function-call names are parsed and where an AST call is converted to SymPy or marked verified.
2. Introduce or strengthen an explicit allowlist/registry tied to supported operations. An unknown symbol used as a function must never pass through as an apparently solved or verified result solely because it is preserved/echoed by a parser or backend.
3. For `frobnicate(x)` (and nested variants), return the project's clear typed parse/unsupported-function failure. Do not mark it exact, verified, or mathematically checked.
4. For `ln(x)`, make one explicit compatibility choice:
   - If StepSolver intends to support the common natural-log notation, map it deliberately to the established `log`/natural-log AST/backend representation, document the alias in the relevant syntax documentation, and test that it behaves exactly like the supported natural-log function; or
   - Reject it with a clear unsupported-function error if aliases are not part of the intended grammar.

   Never let `ln(x)` silently survive as an unevaluated unknown call and then receive a successful verification status. Do not change the meaning of `log` or conflate base-10 logs and natural logs. Follow existing conventions for error messages and public result types.
5. Keep function validation before solver fallback and before verification. A SymPy fallback must not bypass the project's input validation or make an untrusted function name executable.
6. Keep known documented functions working. Avoid `eval`, arbitrary `getattr`, or unrestricted creation of backend functions from user-supplied names.

## C. Catch undefined division at the correct boundary

1. Trace how division is represented in the custom AST and converted to SymPy. Determine whether `x-x` is simplified to zero during AST construction, conversion, or execution.
2. Handle `ZeroDivisionError` at the narrowest appropriate domain boundary and translate it to the established typed failure/undefined outcome. Avoid a broad `except Exception` that hides programming errors.
3. Ensure an input equivalent to `1/(x-x)` cannot crash the CLI/API with an uncaught exception and cannot produce a false exact/verified answer.
4. Preserve the distinction between an expression that is mathematically undefined and a computation that is merely unsupported or unsolved. If the public contract represents invalid expressions as exceptions, catch only at the API boundary that already promises error normalization; do not invent a conflicting contract.
5. Keep valid rational expressions and symbolic cancellation behavior unchanged. Do not rewrite every symbolic denominator as a numeric zero or lose domain restrictions unintentionally.

## D. Maintain architecture and quality

- Preserve immutable domain result types and keep raw SymPy objects inside the backend boundary as required by the project.
- Add only dependencies if truly necessary; these defects should normally be fixable with the existing stack.
- Keep type annotations strict and follow Ruff and the existing test style.
- Do not change unrelated UI, packaging, dependency groups, or the overall dependency footprint as part of this targeted patch. The reported heavy dependency set is context, not authorization for a broad dependency-removal refactor.

## Completion checklist

- [ ] Nested-power and negative-base rendering preserves semantic grouping in all public display paths.
- [ ] Unknown function calls can no longer become exact/verified by echoing.
- [ ] The `ln` behavior is explicit and covered by tests.
- [ ] Undefined division returns the established safe failure result instead of leaking `ZeroDivisionError`.
- [ ] Existing supported input syntax and exact symbolic behavior remain intact.
- [ ] Focused regressions from Part 2 pass.

Proceed to Part 4 after these changes and tests are stable.
