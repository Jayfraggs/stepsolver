# Part 35 — App feature map (F1–F16) and the leftovers no other part owns

**Branch:** the math for each feature lands on `main` (via its owning part); canonical MathJSON, golden cases and flag flips are `app-integration` only.

**Goal:** make every app keypad feature flip its capability flag honestly. **Depends on:** 33, 34 and the topic
part named per row. **Reference:** work list §6 and Appendix A/B.

## Map: feature -> owning part -> flags -> golden cases
| F | Feature | Owning part | Flags | Golden |
|---|---|---|---|---|
| F1 | Trig families | 12 | trig, trig_inverse, hyperbolic, hyperbolic_inverse, trig_reciprocal | trig_*, hyper_* |
| F2 | Degrees and DMS | 06 | degrees, dms | degrees_01, dms_01 |
| F3 | Complex numbers | 07 | complex, conjugate | complex_01..03 |
| F4 | Sign | **this part** | sign | sign_01 |
| F5 | Matrices, determinants | 16 | matrix, determinant | matrix_01, determinant_01 |
| F6 | Combinatorics | 09 | combinatorics | comb_01..03 |
| F7 | Function definitions | 30 | function_def | function_def_01 |
| F8 | ODE notation | 22 | ode | ode_01, ode_02 |
| F9 | Subscripts, lists, sequences | **this part** | subscript, list, sequence | subscript_01 |
| F10 | Percent | 04 | percent | percent_01 |
| F11 | Mixed numbers | 04, 30 | mixed_number | mixed_01 |
| F12 | Inequalities | 11 | inequality | inequality_01 |
| F13 | Derivative variants | 20 | derivative, derivative_var, derivative_nth | deriv_01..03 |
| F14 | Limits | 20 | limit, limit_one_sided, infinity | limit_01..03, infinity_01 |
| F15 | Sums and products | 19 | sum | sum_01, sum_02 |
| F16 | Integrals incl. improper | 21 | integral, integral_definite | integral_*, status_divergent_01 |

## Verify-only (probably already working; flip flags once golden passes)
`arith fraction power root pi_e infinity abs factorial equation system log ln_exp`, plus the supported subsets of
trig/hyperbolic, `limit derivative integral integral_definite sum determinant combinatorics`.

## Owned here
- **F4 sign:** `sign(x)` for numbers (-1/0/1); symbolic handling with assumptions or an `unsolved` reason;
  derivative/limit behaviour defined or explicitly unsupported; MathJSON `Sign` head.
- **F9 subscripts/lists/sequences (D10):** define subscripts as indexed symbols (`x_1+x_1 -> 2*x_1`). Lists and
  sequence terms (`aₙ`) are **permanent stubs** (flags stay false) unless the owner defines them; document each.

## Every feature must satisfy the Definition of Done in the shared context
Canonical MathJSON, golden cases with `mathjson_rows`, stable step rule ids, a verification path, limits/reason
codes, flag flipped only when green, schemas re-exported, changelog, tag. Features are independent and can ship in
any order after Part 33.
