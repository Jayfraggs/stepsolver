# Part 4 — Optimize verified hot paths, support `ln` natively, and slim base installs

## Goal

Improve the operations that dominate measured latency while preserving exactness, domains, and meaningful steps. Use profiling and A/B measurements to guide the implementation; do not preemptively rewrite every operation.

## 1. Profile and optimize the integration hot path first

The supplied benchmark archive records approximately 407.9 ms warm median for `integrate` on the benchmark environment, including simple cases G01 (`3*x^2`), G02 (`2*x + 5`), and G03 (`cos(x)`). The proposed target is under 30 ms warm median for straightforward cases on the same baseline machine. Treat this as a measured target, not a brittle unit-test assertion or a promise for different hardware.

### Implementation direction

- Profile time spent in rule probing, AST/SymPy conversion, final verification, and formatting before changing code.
- Add narrow fast AST rules for obvious polynomials/powers and supported basic trig antiderivatives where the whole pattern is recognized. Construct the intended answer and steps directly; avoid trying multiple expensive symbolic integration methods for each unsuccessful rule probe.
- Ensure the ordinary rules for `3*x^2`, `2*x + 5`, and `cos(x)` terminate through the cheap path and produce existing-quality step explanations.
- Verify the final antiderivative once using a fast, mathematically appropriate residual/equivalence path. For eligible polynomial residuals, `expand(diff(F, x) - f) == 0` may be enough; use a stronger fallback for non-polynomial expressions, absolute values, logs, or anything inconclusive.
- Do not remove the verifier or mark steps verified just because an integration rule matched. Preserve domain checks for `1/x` and any cancelled denominator.

## 2. Tier equivalence checks instead of calling full `simplify` for every step

Audit per-step equivalence verification. A tiered strategy can be used only if the expression class and domain are understood:

1. Fast structural equality/canonical equality.
2. For polynomial/rational expressions where safe, expand an exact residual and prove it is zero.
3. For rational functions, `together(a - b).as_numer_denom()[0].expand()` may prove equivalence; separately preserve/check original denominator restrictions so cancellation does not change the domain.
4. For trig/log/exponential or difficult expressions, fall back to the current trusted symbolic proof (or an appropriate specialized identity routine). An inconclusive fast path must continue to the stronger path, not return `True`.

Retain the old trusted verifier temporarily as an oracle in tests where useful. Differentially compare fast-path decisions with the existing verifier on a representative expression corpus. Add explicit tests for:

- polynomial identities and non-identities;
- rational identities, zero denominators, and cancellation that changes excluded points;
- `sin(x)^2 + cos(x)^2 = 1`;
- logarithmic/exponential expressions and real-domain assumptions;
- expressions whose equality is unknown to a fast checker.

The optimization must never turn a false, undefined, or domain-invalid step into `Verified`.

## 3. Short-circuit rational-root and extraneous-root work

Inspect the current `solve` and numeric polynomial-solving hot paths. Where a rational-root-theorem candidate check is needed, evaluate integer/rational coefficients using an exact lightweight method (for example Python integers/`Fraction` with Horner evaluation after confirming the polynomial has rational coefficients) before invoking expensive general symbolic substitution/factorization. Do not assume `-1` or `1` is a root without evaluating it.

Only run extra extraneous-root work when the selected transformation can introduce extraneous candidates (for example, squaring or clearing denominators), **but always preserve the original domain exclusions**. Add regression tests for the affected candidate checks and the denominator/squaring cases in L01/L02. Keep K04's verified numeric root correct.

## 4. Render from AST once; do not format and re-parse intermediate strings

Trace LaTeX/ASCII rendering through the rule engine and presentation layers. The AST/typed steps should stay authoritative. If code formats and then reparses strings during intermediate rule applications, remove that round-trip so each final step's `before`/`after` expression is rendered once at the presentation boundary where possible.

Preserve user-visible ASCII/LaTeX output, precedence, parentheses, and exact derivation structure. Extend printer regression tests; especially keep the previously fixed exponent-base cases and signs, nested powers, unary minus, fractions, function arguments, and nested expressions stable. Compare old and new output on a fixture corpus.

## 5. Parse `ln(...)` as a native natural-log alias

The benchmark adapter previously normalized `ln` to `log` for E05 (`ln(e^x)`) and F05 (differentiate `ln(x)`). Support `ln` natively in the parser/AST's function mapping so the adapter no longer needs to rewrite those inputs.

- Implement this at the token/identifier or function-name mapping layer, not via a broad substring replacement.
- Map only the exact function identifier `ln` to the project's natural-log representation. Preserve `sin`, `sinh`, identifiers containing `ln`, and unknown-function rejection.
- `ln(e^x)` should simplify to `x` over its valid real domain; `diff(ln(x), x)` should produce `1/x` with the correct real-domain interpretation `x > 0`.
- Keep previous unknown-function safety: inputs such as `frobnicate(x)` must be rejected/declined honestly, not returned as “verified.”

Required tests: E05 and F05 through the direct public API with no adapter rewrite; `ln` in function calls/compounds; `frobnicate(x)` and another unsupported function remain unverified; identifiers or function names containing the letters `ln` are unchanged.

## 6. Make web dependencies optional without breaking core imports

Inspect `pyproject.toml` and imports in the **current checkout**. If the project still has `fastapi`, `uvicorn[standard]`, and `pydantic` as core dependencies used only by the web module, move them into a `web` optional extra using the project's existing PEP 621/Poetry conventions. For example, with PEP 621 metadata:

```toml
[project.optional-dependencies]
web = [
  "pydantic (>=...)",
  "fastapi (>=...)",
  "uvicorn[standard] (>=...)",
]
```

Keep the repository's actual compatible version bounds; this is a structural example, not a request to loosen pins. Update the lock file with the repository's supported Poetry version. Do not move a dependency out of core if a core module actually imports it; refactor only if required and within scope.

Required clean-environment checks:

- A base install imports `stepsolver`, constructs `Solver`, and runs a simple solve without installing web extras.
- The base environment's runtime install set is reduced to the intended core (ideally SymPy plus its transitive `mpmath` dependency); report the measured package count using the same benchmark counting rule.
- Installing the `web` extra makes `stepsolver-web` and web tests work.
- If users invoke the web entry point without extras, show a clear actionable missing-extra message instead of a confusing import traceback where feasible.

## 7. Check ODE adapter overrides before claiming the adaptation score

The provided run uses input overrides for J01/J02 ODE syntax in addition to E05/F05 `ln` normalization. `ln` support removes two overrides but leaves two of 72 (about 2.8%), which is above 2%. Inspect why the two ODE cases need overrides. If native input support can be added without a disproportionate parser/ODE redesign, add tests for both benchmark inputs and remove those overrides. Otherwise, report the exact remaining count and explicitly do not claim the <=2% target. Never rewrite the benchmark fixtures just to make them match the solver.

## 8. Measure the gains

Use the same Python/SymPy versions, hardware, warm-up policy, repeat count, and benchmark harness for before/after comparisons. At minimum compare `integrate`, `nsolve`, `solve`, `partial_fractions`, `limit`, `gradient`, `partial_derivative`, `solve_system`, `diff`, and `rref`. Prioritize integration, numeric solving, and solve/verification; do not spend effort on `rref` solely for latency when it is already under the benchmark's 10 ms full-score boundary.

Do not put absolute wall-time assertions in normal unit tests. Use repeated benchmarks and report median, p95, failure rate, peak memory where available, test correctness, and derivation quality. If a target is missed, show the real numbers and remaining bottleneck instead of weakening tests.
