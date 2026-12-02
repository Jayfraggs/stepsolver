# MathLive / ComputeEngine Heads & Conformance Report (Mobile M05)

- **ComputeEngine:** `0.58.0` · **MathLive:** `0.110.0`
- **Templates probed:** `104` (`66` direct ok, `7` pure reshaping in `mathjsonAdapter.ts`, `31` semantic / gated engine issues)
- **Appendix B Golden Cases checked:** `54`

## Pure Structural Reshaping (`src/adapters/mathjsonAdapter.ts`)

- `["Matrix", body, ...]` -> unwraps to nested `["List", ["List", ...]]` (strips bracket style literal strings that fail strict engine decoding).
- `["Lb", x]` (`\log_{2}`) -> reshapes to `["Log", x, 2]`.
- `["Delimiter", ["Sequence", ...items], ...]` / `["Sequence", ...items]` -> reshapes to `["List", ...items]`.
- Multi-row arrays -> combined via `adaptRowsToMathJson()` into `["List", ...rows]`.
- Unknown/semantic heads pass through unchanged.

## Notable Mismatches & Engine Issues

| Key / Area | Emitted Raw Heads | Classification | Details |
|---|---|---|---|
| `mixed_number` (`mixed_number`) | `InvisibleOperator, Divide` | `semantic_or_engine_issue` | Semantic: ComputeEngine parses `2\frac{1}{3}` as InvisibleOperator(2, Divide(1,3)) instead of mixed addition. |
| `percent` (`percent`) | `Multiply` | `semantic_or_engine_issue` | Semantic: ComputeEngine evaluates `10%` to float 0.1 rather than preserving exact Percent node. |
| `fn_fxy` (`function_def`) | `InvisibleOperator, Delimiter, Sequence` | `pure_reshaping` | Normalized structurally in mathjsonAdapter.ts. |
| `fn_slot2` (`function_def`) | `InvisibleOperator, Delimiter, Sequence` | `pure_reshaping` | Normalized structurally in mathjsonAdapter.ts. |
| `log10` (`log`) | `Log` | `semantic_or_engine_issue` | Semantic: ComputeEngine drops subscript 10 and emits unary `["Log", x]`, which StepSolver evaluates in natural base e. |
| `log2` (`log`) | `Lb` | `pure_reshaping` | Normalized structurally in mathjsonAdapter.ts. |
| `conjugate` (`conjugate`) | `OverBar` | `semantic_or_engine_issue` | Head mismatch: ComputeEngine emits `["OverBar", x]`; engine lacks conjugate function. |
| `matrix` (`matrix`) | `Matrix, List` | `pure_reshaping` | Normalized structurally in mathjsonAdapter.ts. |
| `matrix_bracket` (`matrix`) | `Matrix, List` | `pure_reshaping` | Normalized structurally in mathjsonAdapter.ts. |
| `det` (`determinant`) | `Determinant, Matrix, List` | `pure_reshaping` | Normalized structurally in mathjsonAdapter.ts. |
| `comb_c` (`combinatorics`) | `InvisibleOperator` | `semantic_or_engine_issue` | Notation/semantic: `{}_nC_r` splits into `InvisibleOperator("_", n, C_r)`. |
| `binomial` (`combinatorics`) | `InvisibleOperator, Error, LatexString` | `semantic_or_engine_issue` | Parse Error: ComputeEngine 0.58.0 rejects `\binom{n}{k}` as unexpected-command. |
| `var_v` (`combinatorics`) | `InvisibleOperator` | `semantic_or_engine_issue` | Permanent stub key: undefined variation symbol V. |
| `sign` (`sign`) | `InvisibleOperator, Delimiter` | `semantic_or_engine_issue` | Function lookup: ComputeEngine parses `\operatorname{sign}(x)` as InvisibleOperator("sign", Delimiter(x)). |
| `list_3` (`list`) | `Delimiter, Sequence` | `pure_reshaping` | Normalized structurally in mathjsonAdapter.ts. |
| `list_ellipsis` (`list`) | `Delimiter, Sequence` | `semantic_or_engine_issue` | Notation: includes ContinuationPlaceholder atom after ellipsis. |
| `cot` (`trig_reciprocal`) | `Cot` | `semantic_or_engine_issue` | Engine gap: `Cot` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false). |
| `sec` (`trig_reciprocal`) | `Sec` | `semantic_or_engine_issue` | Engine gap: `Sec` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false). |
| `csc` (`trig_reciprocal`) | `Csc` | `semantic_or_engine_issue` | Engine gap: `Csc` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false). |
| `arccot` (`trig_reciprocal`) | `InvisibleOperator, Delimiter` | `semantic_or_engine_issue` | Head mismatch: ComputeEngine parses `\operatorname{arccot}` as InvisibleOperator("arccot", ...). |
| `arcsec` (`trig_reciprocal`) | `Arcsec` | `semantic_or_engine_issue` | Engine gap: `Arcsec` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false). |
| `arccsc` (`trig_reciprocal`) | `Arccsc` | `semantic_or_engine_issue` | Engine gap: `Arccsc` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false). |
| `coth` (`trig_reciprocal`) | `Coth` | `semantic_or_engine_issue` | Engine gap: `Coth` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false). |
| `sech` (`trig_reciprocal`) | `Sech` | `semantic_or_engine_issue` | Engine gap: `Sech` not yet in StepSolver _FUNCTIONS table (trig_reciprocal = false). |
| `csch` (`trig_reciprocal`) | `InvisibleOperator, Delimiter` | `semantic_or_engine_issue` | Head mismatch: ComputeEngine parses `\operatorname{csch}` as InvisibleOperator("csch", ...). |
| `arcosh` (`hyperbolic_inverse`) | `Arcosh` | `semantic_or_engine_issue` | Engine gap: `Arcosh` not yet in StepSolver _FUNCTIONS table (hyperbolic_inverse = false). |
| `artanh` (`hyperbolic_inverse`) | `Artanh` | `semantic_or_engine_issue` | Engine gap: `Artanh` not yet in StepSolver _FUNCTIONS table (hyperbolic_inverse = false). |
| `deg` (`degrees`) | `Degrees` | `semantic_or_engine_issue` | Semantic/Engine gap: ComputeEngine emits `["Degrees", val]`; engine deg conversion disabled. |
| `rad` (`degrees`) | `Sin, InvisibleOperator, __unit__` | `semantic_or_engine_issue` | Head mismatch: ComputeEngine emits `["__unit__", "rad"]`. |
| `dms_dm` (`dms`) | `Degrees` | `semantic_or_engine_issue` | Lossy decimal fold: ComputeEngine collapses DMS into approximate decimal `Degrees(2.0333...)`. |
| `dms_full` (`dms`) | `InvisibleOperator, Degrees, Prime` | `semantic_or_engine_issue` | Mixed `Degrees` + `Prime` head for seconds. |
| `lim_plus` (`limit_one_sided`) | `Limit, Function, PseudoInverse` | `semantic_or_engine_issue` | Semantic quirk: ComputeEngine emits `["PseudoInverse", a]` for `a^{+}` right-hand limit bound. |
| `lim_minus` (`limit_one_sided`) | `Limit, Function, Superminus` | `semantic_or_engine_issue` | Semantic quirk: ComputeEngine emits `["Superminus", a]` for `a^{-}` left-hand limit bound. |
| `deriv_nth` (`derivative_nth`) | `InvisibleOperator, Divide, Power, Delimiter` | `semantic_or_engine_issue` | Semantic/notation: ComputeEngine splits `\frac{d^2}{dx^2}(x^4)` into InvisibleOperator instead of `D`/`Derivative`. |
| `ode_dydx` (`ode`) | `Divide, InvisibleOperator` | `semantic_or_engine_issue` | ODE disabled (`ode = false`); parses fraction of differentials. |
| `ode_dx` (`ode`) | `InvisibleOperator` | `semantic_or_engine_issue` | Differential symbol alone (`ode = false`). |
| `ode_dy` (`ode`) | `InvisibleOperator` | `semantic_or_engine_issue` | Differential symbol alone (`ode = false`). |
| `ode_yprime` (`ode`) | `Prime` | `semantic_or_engine_issue` | Prime notation `["Prime", "y"]` (`ode = false`). |

## All Template Probes

| Key ID | Page | FeatureId | Sample LaTeX | Raw Heads | Classification |
|---|---|---|---|---|---|
| `digit_0` | basic | `arith` | `0` | `` | `ok` |
| `digit_1` | basic | `arith` | `1` | `` | `ok` |
| `digit_2` | basic | `arith` | `2` | `` | `ok` |
| `digit_3` | basic | `arith` | `3` | `` | `ok` |
| `digit_4` | basic | `arith` | `4` | `` | `ok` |
| `digit_5` | basic | `arith` | `5` | `` | `ok` |
| `digit_6` | basic | `arith` | `6` | `` | `ok` |
| `digit_7` | basic | `arith` | `7` | `` | `ok` |
| `digit_8` | basic | `arith` | `8` | `` | `ok` |
| `digit_9` | basic | `arith` | `9` | `` | `ok` |
| `decimal` | basic | `arith` | `1.5` | `` | `ok` |
| `op_add` | basic | `arith` | `2+3` | `Add` | `ok` |
| `op_sub` | basic | `arith` | `5-2` | `Subtract` | `ok` |
| `op_mul` | basic | `arith` | `7\cdot3` | `Multiply` | `ok` |
| `op_div` | basic | `arith` | `8\div2` | `Divide` | `ok` |
| `paren` | basic | `null` | `\left(x\right)` | `Delimiter` | `ok` |
| `var_x` | basic | `null` | `x` | `` | `ok` |
| `var_y` | basic | `null` | `y` | `` | `ok` |
| `var_t` | basic | `null` | `t` | `` | `ok` |
| `var_n` | basic | `null` | `n` | `` | `ok` |
| `fraction` | basic | `fraction` | `\frac{x}{2}` | `Divide` | `ok` |
| `mixed_number` | basic | `mixed_number` | `2\frac{2}{2}` | `InvisibleOperator, Divide` | `semantic_or_engine_issue` |
| `sqrt` | basic | `root` | `\sqrt{x}` | `Sqrt` | `ok` |
| `cbrt` | basic | `root` | `\sqrt[3]{x}` | `Root` | `ok` |
| `nth_root` | basic | `root` | `\sqrt[2]{x}` | `Root` | `ok` |
| `square` | basic | `power` | `x^{2}` | `Power` | `ok` |
| `cube` | basic | `power` | `x^{3}` | `Power` | `ok` |
| `power` | basic | `power` | `2^{3}` | `Power` | `ok` |
| `pi` | basic | `pi_e` | `\pi` | `` | `ok` |
| `pi_half` | basic | `pi_e` | `\frac{\pi}{2}` | `Divide` | `ok` |
| `pi_third` | basic | `pi_e` | `\frac{\pi}{3}` | `Divide` | `ok` |
| `percent` | basic | `percent` | `10\%\cdot100` | `Multiply` | `semantic_or_engine_issue` |
| `equals` | basic | `equation` | `2x=6` | `Equal, InvisibleOperator` | `ok` |
| `gt` | basic | `inequality` | `2x>4` | `Greater, InvisibleOperator` | `ok` |
| `ge` | basic | `inequality` | `2x\ge4` | `GreaterEqual, InvisibleOperator` | `ok` |
| `lt` | basic | `inequality` | `2x<4` | `Less, InvisibleOperator` | `ok` |
| `le` | basic | `inequality` | `2x\le4` | `LessEqual, InvisibleOperator` | `ok` |
| `abs` | basic | `abs` | `\left\|x\right\|` | `Abs` | `ok` |
| `factorial` | basic | `factorial` | `5!` | `Factorial` | `ok` |
| `fn_fx` | functions | `function_def` | `f(x)` | `InvisibleOperator, Delimiter` | `ok` |
| `fn_fxy` | functions | `function_def` | `f(x,y)` | `InvisibleOperator, Delimiter, Sequence` | `pure_reshaping` |
| `fn_slot1` | functions | `function_def` | `g(x)` | `InvisibleOperator, Delimiter` | `ok` |
| `fn_slot2` | functions | `function_def` | `g(x,y)` | `InvisibleOperator, Delimiter, Sequence` | `pure_reshaping` |
| `log10` | functions | `log` | `\log_{10}(x)` | `Log` | `semantic_or_engine_issue` |
| `log2` | functions | `log` | `\log_{2}(x)` | `Lb` | `pure_reshaping` |
| `log_base` | functions | `log` | `\log_{3}(x)` | `Log` | `ok` |
| `const_e` | functions | `ln_exp` | `e` | `` | `ok` |
| `exp` | functions | `ln_exp` | `\exp(x)` | `Exp` | `ok` |
| `ln` | functions | `ln_exp` | `\ln(x)` | `Ln` | `ok` |
| `imag_i` | functions | `complex` | `i` | `` | `ok` |
| `var_z` | functions | `complex` | `z` | `` | `ok` |
| `conjugate` | functions | `conjugate` | `\overline{x}` | `OverBar` | `semantic_or_engine_issue` |
| `matrix` | functions | `matrix` | `\begin{pmatrix}2&2\\2&2\end{pmatrix}` | `Matrix, List` | `pure_reshaping` |
| `matrix_bracket` | functions | `matrix` | `\begin{bmatrix}2&2\\2&2\end{bmatrix}` | `Matrix, List` | `pure_reshaping` |
| `det` | functions | `determinant` | `\det\left(\begin{pmatrix}2&2\\2&2\end{pmatrix}\right)` | `Determinant, Matrix, List` | `pure_reshaping` |
| `comb_c` | functions | `combinatorics` | `{}_{2}C_{2}` | `InvisibleOperator` | `semantic_or_engine_issue` |
| `perm_p` | functions | `combinatorics` | `{}_{2}P_{2}` | `InvisibleOperator` | `ok` |
| `binomial` | functions | `combinatorics` | `\binom{2}{2}` | `InvisibleOperator, Error, LatexString` | `semantic_or_engine_issue` |
| `var_v` | functions | `combinatorics` | `{}_{2}V_{2}` | `InvisibleOperator` | `semantic_or_engine_issue` |
| `sign` | functions | `sign` | `\operatorname{sign}(x)` | `InvisibleOperator, Delimiter` | `semantic_or_engine_issue` |
| `list_3` | functions | `list` | `2,2,2` | `Delimiter, Sequence` | `pure_reshaping` |
| `list_ellipsis` | functions | `list` | `2,2,2,\ldots` | `Delimiter, Sequence` | `semantic_or_engine_issue` |
| `subscript` | functions | `subscript` | `2_{2}` | `Subscript` | `ok` |
| `seq_an` | functions | `sequence` | `a_{n}` | `` | `ok` |
| `sin` | trig | `trig` | `\sin(x)` | `Sin` | `ok` |
| `cos` | trig | `trig` | `\cos(x)` | `Cos` | `ok` |
| `tan` | trig | `trig` | `\tan(x)` | `Tan` | `ok` |
| `cot` | trig | `trig_reciprocal` | `\cot(x)` | `Cot` | `semantic_or_engine_issue` |
| `sec` | trig | `trig_reciprocal` | `\sec(x)` | `Sec` | `semantic_or_engine_issue` |
| `csc` | trig | `trig_reciprocal` | `\csc(x)` | `Csc` | `semantic_or_engine_issue` |
| `arcsin` | trig | `trig_inverse` | `\arcsin(x)` | `Arcsin` | `ok` |
| `arccos` | trig | `trig_inverse` | `\arccos(x)` | `Arccos` | `ok` |
| `arctan` | trig | `trig_inverse` | `\arctan(x)` | `Arctan` | `ok` |
| `arccot` | trig | `trig_reciprocal` | `\operatorname{arccot}(x)` | `InvisibleOperator, Delimiter` | `semantic_or_engine_issue` |
| `arcsec` | trig | `trig_reciprocal` | `\operatorname{arcsec}(x)` | `Arcsec` | `semantic_or_engine_issue` |
| `arccsc` | trig | `trig_reciprocal` | `\operatorname{arccsc}(x)` | `Arccsc` | `semantic_or_engine_issue` |
| `sinh` | trig | `hyperbolic` | `\sinh(x)` | `Sinh` | `ok` |
| `cosh` | trig | `hyperbolic` | `\cosh(x)` | `Cosh` | `ok` |
| `tanh` | trig | `hyperbolic` | `\tanh(x)` | `Tanh` | `ok` |
| `coth` | trig | `trig_reciprocal` | `\coth(x)` | `Coth` | `semantic_or_engine_issue` |
| `sech` | trig | `trig_reciprocal` | `\operatorname{sech}(x)` | `Sech` | `semantic_or_engine_issue` |
| `csch` | trig | `trig_reciprocal` | `\operatorname{csch}(x)` | `InvisibleOperator, Delimiter` | `semantic_or_engine_issue` |
| `arsinh` | trig | `hyperbolic_inverse` | `\operatorname{arsinh}(x)` | `Arsinh` | `ok` |
| `arcosh` | trig | `hyperbolic_inverse` | `\operatorname{arcosh}(x)` | `Arcosh` | `semantic_or_engine_issue` |
| `artanh` | trig | `hyperbolic_inverse` | `\operatorname{artanh}(x)` | `Artanh` | `semantic_or_engine_issue` |
| `deg` | trig | `degrees` | `2^\circ` | `Degrees` | `semantic_or_engine_issue` |
| `rad` | trig | `degrees` | `\sin(2\,\mathrm{rad})` | `Sin, InvisibleOperator, __unit__` | `semantic_or_engine_issue` |
| `dms_dm` | trig | `dms` | `2^\circ2'` | `Degrees` | `semantic_or_engine_issue` |
| `dms_full` | trig | `dms` | `2^\circ2'2''` | `InvisibleOperator, Degrees, Prime` | `semantic_or_engine_issue` |
| `lim` | calculus | `limit` | `\lim_{x\to 2}x` | `Limit, Function` | `ok` |
| `lim_plus` | calculus | `limit_one_sided` | `\lim_{x\to 2^{+}}x` | `Limit, Function, PseudoInverse` | `semantic_or_engine_issue` |
| `lim_minus` | calculus | `limit_one_sided` | `\lim_{x\to 2^{-}}x` | `Limit, Function, Superminus` | `semantic_or_engine_issue` |
| `infinity` | calculus | `infinity` | `\infty` | `` | `ok` |
| `deriv_dx` | calculus | `derivative` | `\frac{d}{dx}\left(x\right)` | `D, Delimiter` | `ok` |
| `deriv_var` | calculus | `derivative_var` | `\frac{d}{dt}\left(t^3\right)` | `D, Delimiter, Power` | `ok` |
| `deriv_nth` | calculus | `derivative_nth` | `\frac{d^{2}}{dx^{2}}\left(x^4\right)` | `InvisibleOperator, Divide, Power, Delimiter` | `semantic_or_engine_issue` |
| `int_dx` | calculus | `integral` | `\int x\,dx` | `Integrate` | `ok` |
| `int_dvar` | calculus | `integral` | `\int t^{2}\,dt` | `Integrate, Power` | `ok` |
| `int_def` | calculus | `integral_definite` | `\int_{2}^{2}x\,dx` | `Integrate, Tuple` | `ok` |
| `sum` | calculus | `sum` | `\sum_{n=2}^{2}x` | `Sum, Tuple` | `ok` |
| `ode_dydx` | calculus | `ode` | `\frac{dy}{dx}` | `Divide, InvisibleOperator` | `semantic_or_engine_issue` |
| `ode_dx` | calculus | `ode` | `dx` | `InvisibleOperator` | `semantic_or_engine_issue` |
| `ode_dy` | calculus | `ode` | `dy` | `InvisibleOperator` | `semantic_or_engine_issue` |
| `ode_yprime` | calculus | `ode` | `y'` | `Prime` | `semantic_or_engine_issue` |
