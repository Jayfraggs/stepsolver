# Part 19 — Sequences and series convergence

**Goal:** sequences, sums and a deterministic series-convergence test engine.
**Depends on:** 09, **20 (build Part 20 first; limits are reused here)**.

## Sequences
Identify arithmetic / geometric / neither from listed terms (also simple recurrences); explicit <-> recursive forms;
n-th term; sum of first n terms (arithmetic, geometric); infinite geometric series with `|r|<1` check;
sigma-notation evaluation and closed forms (`Σk`, `Σk²`, `Σk³`, linear combinations); telescoping sums and
partial sums; **sequence limits** (rational in n, dominant-term, squeeze, ratio forms) via the limit engine;
linear recurrences with constant coefficients (characteristic equation).

## Series convergence tests
Divergence (n-th term), geometric, p-series, integral, comparison, limit comparison, ratio, root, alternating series
(Leibniz), absolute vs conditional convergence. Each test returns `Applicability`, a decision (`converges`,
`diverges`, `inconclusive`) and steps. A deterministic strategy tries tests in a documented order and stops at
the first conclusive one. **`inconclusive` is a valid honest answer.** Status `divergent` is used per Part 02.

## Tests
Corpus of classic convergent/divergent series with known answers; strategy-order tests; numerical partial-sum
sanity checks (not proofs); sigma closed forms compared with brute-force sums for many n.

## Acceptance
Capability matrix sequences/series rows demonstrated; test applicability matrix documented.
