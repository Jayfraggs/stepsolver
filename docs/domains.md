# Domain semantics

## Number domains

- `REAL` restricts primary solve results to real values.
- `COMPLEX` permits complex roots and keeps them primary results.
- Omitting `domain` preserves each operation's documented default. Isolated polynomial solving currently defaults to complex solutions.

## Complex roots

`solve(x^2 + 4 = 0, x)` has no real solutions in `REAL` domain. In `COMPLEX` domain it returns `-2*i` and `2*i`.

The principal square root and principal argument are used for complex operations:

- Principal square root: argument in `(-pi/2, pi/2]`.
- Principal argument: angle in `(-pi, pi]`.

## API

Use `Solver.complex_number`, `complex_conjugate`, `complex_modulus`, `complex_argument`, `complex_polar`, and `complex_nth_roots` for exact typed complex-toolkit operations.


## Real-Domain Enforcement Rules (`domain="real"`, v0.2.0+)

When `domain="real"` is active (either passed explicitly via `Solver().solve(..., domain="real")`, `SolveOptions(domain="real")`, or `Operation.SOLVE_INEQUALITY`), `stepsolver` validates subexpressions bottom-up in $\mathbb{R}$ and forbids complex intermediates (such as `sqrt(-1)^2` or `sqrt(-4) * sqrt(-4)`).

| Expression / Function | Real Domain Requirement | Violation Outcome |
| --- | --- | --- |
| `sqrt(u)`, even `root(u, 2k)` | $u \ge 0$ | `UndefinedResult(reason_code="domain_violation")` |
| `u^(p/q)` (`q` odd, gcd = 1), odd `root(u, 2k+1)` | Defined on all $\mathbb{R}$ (`(-8)^(1/3) = -2`) | Exact real root; even `q` on negative $u$ -> `domain_violation` |
| `0^y` | $y > 0 \implies 0$ | $y = 0 \implies$ `indeterminate`; $y < 0 \implies$ `division_by_zero` |
| Division `a / b` | $b \neq 0$ | `UndefinedResult(reason_code="division_by_zero")` |
| `tan(u)`, `sec(u)` / `cot(u)`, `csc(u)` | $\cos(u) \neq 0$ / $\sin(u) \neq 0$ | `UndefinedResult(reason_code="pole")` (all domains) |
| `factorial(n)`, `gamma(n)` | $n \notin \mathbb{Z}_{<0}$ / $n \notin \mathbb{Z}_{\le 0}$ | `UndefinedResult(reason_code="pole")` (all domains) |
| `log(u)`, `ln(u)`, `log(u, b)` | $u > 0$, $b > 0$, $b \neq 1$ | $u = 0 \implies$ `pole`; $u < 0$ or invalid $b \implies$ `domain_violation` |
| `asin(u)`, `acos(u)` | $-1 \le u \le 1$ | `UndefinedResult(reason_code="domain_violation")` |
| `acosh(u)` / `atanh(u)` | $u \ge 1$ / $-1 < u < 1$ | `UndefinedResult(reason_code="domain_violation")` |
| `asech(u)` / `acoth(u)` / `acsch(u)` | $0 < u \le 1$ / $\|u\| > 1$ / $u \neq 0$ | `UndefinedResult(reason_code="domain_violation"` / `"pole"`) |
| `asec(u)`, `acsc(u)` | $\|u\| \ge 1$ | `UndefinedResult(reason_code="domain_violation")` |

### Pinned Omitted-Domain Defaults

When the `domain` parameter is omitted (`domain=None`):
- `solve(<equation>, x)` defaults to **`complex`** (e.g., `solve(x^2 + 4 = 0, x)` returns `[-2*i, 2*i]`).
- `solve_inequality(...)` and `solve(<inequality | != | chain>, x)` solve over **`real`**.
- Scalar algebraic evaluation (`simplify(...)`, etc.) allows principal complex values unless `domain="real"` is requested, while genuine poles (`tan(pi/2)`, `cot(0)`, `sec(pi/2)`, `csc(pi)`, `factorial(-3)`, `log(0)`, `1/0`, `0^0`) remain `UndefinedResult` regardless of domain.
- `sign` / `sgn` uses certified multi-precision interval arithmetic (`signed` nonzero constants and real symbolic case-splits, raising `UnsolvedResult(reason_code="sign_undecidable")` if a constant zero test remains undecidable at maximum precision).
- `conjugate` (`conj`), `re` (`real`), `im` (`imag`), and principal `arg` (`(-pi, pi]`, undefined at `0`) normalize across real and complex domains; non-holomorphic complex differentiation of `conjugate(z)`, `re(z)`, `im(z)`, or `arg(z)` returns `UnsolvedResult(reason_code="non_holomorphic")`.
