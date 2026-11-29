# Keypad layout proposal (reference for M02/M03) — derived from the work list's Appendix A

This is a **proposal**, not a copy of Photomath. FeatureId = capability flag that enables the key (`—` = always enabled).
Insert templates use MathLive placeholder syntax (`#?`); confirm exact syntax per MathLive version in M04/M05.

## Page A — Basic
| Key id | Label | Insert template | FeatureId |
|---|---|---|---|
| digits 0–9, `.` | 0–9 . | digit | arith |
| `+ − × ÷` | operators | `+`, `-`, `\cdot`, `\div` | arith |
| `paren` | ( ) | `\left(#@\right)` | — |
| `var_x` | x | `x` | — |
| `fraction` | ▫/▫ | `\frac{#@}{#?}`; long-press: mixed number `#?\frac{#?}{#?}` | fraction (alt: mixed_number) |
| `sqrt` | √ | `\sqrt{#@}`; long-press ∛, nth root `\sqrt[#?]{#@}` | root |
| `square` / cube / power | x² x³ xⁿ | `^{2}`, `^{3}`, `^{#?}` | power |
| `pi` | π | `\pi`; long-press π/2, π/3 | pi_e |
| `percent` | % | `\%` | percent |
| `=` | = | `=` | equation |
| `gt` | > ≥ < ≤ | `>`, `\ge`, `<`, `\le` | inequality |
| `abs` | \|▫\| | `\left|#@\right|` | abs |
| `!` | n! | `!` | factorial |
| enter | ↵ (new row; ≥2 rows = system) | row command | system |
| backspace, ←, →, clear | edit keys | commands (hold to repeat) | — |

## Page B — Functions and discrete
| Key id | Label | Insert template | FeatureId |
|---|---|---|---|
| `f(x)`, `f(x,y)`, `□(□)`, `□(□,□)` | function forms | `f(x)`, `f(x,y)`, `#?(#?)`, `#?(#?,#?)` | function_def |
| `log10`, `log2`, `log□` | log | `\log_{10}(#@)`, `\log_{2}(#@)`, `\log_{#?}(#@)` | log |
| `e`, `exp`, `ln` | e, exp, ln | `e`, `\exp(#@)`, `\ln(#@)` | ln_exp |
| `i`, `z`, `z̄` | complex | `i`, `z`, `\overline{#@}` | complex (z̄: conjugate) |
| `matrix`, `det` | matrix, det | `\begin{pmatrix}#?&#?\\#?&#?\end{pmatrix}`, determinant form | matrix, determinant |
| `□C□`, `□P□`, `binomial`, `□V□` | combinatorics | `{}_{#?}C_{#?}`, `{}_{#?}P_{#?}`, `\binom{#?}{#?}`, `{}_{#?}V_{#?}` | combinatorics (V = permanent stub) |
| `sign` | sign | `\operatorname{sign}(#@)` | sign |
| `□,□,□`, `□,□,□…` | list | `#?,#?,#?` | list |
| subscript box, `aₙ` | subscript, sequence | `#?_{#?}`, `a_{n}` | subscript, sequence |

## Page C — Trigonometry
| Keys | Insert template | FeatureId |
|---|---|---|
| sin cos tan | `\sin(#@)` ... | trig |
| cot sec csc, arccot arcsec arccsc, coth sech csch | `\cot(#@)` ... | trig_reciprocal (D1) |
| arcsin arccos arctan | `\arcsin(#@)` ... | trig_inverse |
| sinh cosh tanh | `\sinh(#@)` ... | hyperbolic |
| arsinh arcosh artanh | `\operatorname{arsinh}(#@)` ... | hyperbolic_inverse |
| `□°`, `rad` | `#?^\circ`, `\mathrm{rad}` | degrees |
| `□°□′`, `□°□′□″` | `#?^\circ#?'`, `#?^\circ#?'#?''` | dms |

## Page D — Calculus
| Keys | Insert template | FeatureId |
|---|---|---|
| `lim` | `\lim_{x\to #?}#@` | limit |
| `lim+`, `lim−` | `\lim_{x\to #?^{+}}#@`, `...^{-}` | limit_one_sided |
| `∞` | `\infty` | infinity |
| `d/dx`, `d/d□`, `dⁿ/d□ⁿ` | `\frac{d}{dx}\left(#@\right)`, `\frac{d}{d#?}\left(#@\right)`, `\frac{d^{#?}}{d#?^{#?}}\left(#@\right)` | derivative, derivative_var, derivative_nth |
| `∫□dx`, `∫□d□` | `\int #@\,dx`, `\int #@\,d#?` | integral |
| `∫` with bounds | `\int_{#?}^{#?}#@\,dx` | integral_definite |
| `Σ` | `\sum_{n=#?}^{#?}#@` | sum |
| `dy/dx`, `dx`, `dy`, `y′` | `\frac{dy}{dx}`, `dx`, `dy`, `y'` | ode |

Notes: `#@` = the current selection (MathLive), `#?` = placeholder. Stub keys (flag false) stay visible but greyed.
