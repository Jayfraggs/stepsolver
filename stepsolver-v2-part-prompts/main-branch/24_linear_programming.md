# Part 24 — Linear programming

**Goal:** small deterministic linear-programming solver with explained methods.
**Depends on:** 15, 16.

## Build
- Typed input: objective (max/min) and constraints (`<=`, `>=`, `=`, non-negativity).
- **2-variable graphical method:** exact half-plane intersection (rational arithmetic), feasible-region polygon,
  vertex list, objective evaluated at each vertex, optimum chosen; scene data via Part 15.
- **General simplex** (exact `Fraction` tableau, Bland's rule to avoid cycling), steps per pivot; two-phase for
  `>=`/`=` constraints; the two methods registered with Part 08 and cross-validated on 2-variable cases.
- Honest outcomes: `infeasible`, `unbounded`, multiple optima (list the optimal edge), degenerate vertices.
- Integer programming is out of scope (`unsupported`).

## Tests
Textbook problems; random feasible 2-variable problems with brute-force vertex enumeration oracle; infeasible,
unbounded and degenerate cases; simplex vs graphical agreement.

## Acceptance
Capability matrix linear-programming row demonstrated; feasible-region scene documented.
