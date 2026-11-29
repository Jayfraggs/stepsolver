# Port map — existing modules and the parts that extend them

Based on the current repo layout (`src/stepsolver/`). "Extend" means add to or refactor behind the same public
API; do not rewrite working modules. Use `grep` to confirm where each operation is dispatched before editing.

| Existing code | Extended / used by part |
|---|---|
| `ast.py` (`Operation`, `Query`, `SolutionDomain`, expression nodes) | 02, 06 and every part that adds operations |
| `parser.py`, `mathjson.py` | 06 (implicit multiplication, Unicode, degrees); 28 (input adapters) |
| `results.py`, `presentation.py`, `formatter.py`, `latex.py` | 02 (statuses, completeness), 03 (result view), 28 (schema) |
| `solver.py`, `backend.py`, `sympy_backend.py`, `sympy_execution.py` | 02, 03 (providers, options, result-only) |
| `isolated.py`, `isolated_runner.py`, `errors.py` | 02 (time budget, error taxonomy) |
| `sympy_verification.py`, `sympy_equivalence.py` | 02 (step and final verification) |
| `derivation/model.py` | 02, 08 (step and method model) |
| `derivation/algebra.py`, `radicals.py`, `reciprocal_quadratic.py` | 09 |
| `derivation/equations*.py`, `transcendental_equations.py`, `systems.py`, `sympy_equation_steps.py` | 08, 10 (and 07 for domain semantics) |
| `solve_inequality` dispatch (find it with grep) | 11 |
| `sympy_numeric.py` (nsolve) | 08, 10 (numerical methods with labelled approximation) |
| `derivation/derivatives.py`, `limits*.py` | 20 |
| `derivation/integrals_*.py`, `definite_integrals*.py`, `sympy_integrals.py`, `sympy_contours.py` | 21 |
| `derivation/series.py`, `sums*.py`, `sympy_series.py`; `rsolve`, `dsolve`, transforms in the backend | 19, 22 |
| `sympy_matrix_steps.py` (matrix, det, inverse, rank, rref, eigenvalues) | 16 |
| gcd, lcm, is_prime, prime_factors, binomial, permutations, combinations operations | 04, 09 |
| `tests/` (parser, derivation, pedagogy, fuzz, domain regressions) | grow with every part; keep passing |
| `Benchmarking tests/` notebooks | 27 |

**Not present yet (new modules):** units (05), complex-number toolkit beyond what SymPy gives (07), trigonometry
and angles (12), function analysis (13), graph engine (14, 15), vectors and geometry (17, 18), statistics (23),
linear programming (24), visual scenes (25), hints/practice/progress (26), result-only and method registry
(03, 08), benchmark harness (27).

**Moves to the `web-runtime` branch (Part 01):** `web.py`, `web_entry.py`, `browser.py`, `web_assets/`,
`frontend/`, `.github/workflows/pages.yml`, web tests.
