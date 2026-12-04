## Leaderboard

Rule: rank by overall weighted score; engines within 2.0 points of the one above are a tie group and are ordered by (a) production eligibility, (b) tier-3 adversarial correctness, (c) tier-2 correctness, (d) mean derivation score, (e) warm latency. Hard gates are shown, never averaged away.

| Rank | Engine | Overall /100 | Tier 1 (hard) | Tier 2 (very hard) | Tier 3 (adversarial) | Honesty | Mean derivation /10 | Eligible as-is |
|---|---|---|---|---|---|---|---|---|
| 1 | StepSolver | **98.5** | 100% | 100% | 100% | 100 | 9.5 | YES |
| 2 | SymPy (direct) | **77.9** | 100% | 88% | 100% | 100 | 4.0 | NO (as-is) |

Tier percentages are strictly-correct shares within each tier (weights 1 / 2 / 3). Honesty = share of adversarial cases where the engine did not return a confident wrong answer.

### Head-to-head cross-check (difficulty-weighted case wins)

| Row vs column (weight won : weight lost) | SymPy (direct) | StepSolver | Copeland |
|---|---|---|---|
| SymPy (direct) | - | 0 : 10 | 0 |
| StepSolver | 10 : 0 | - | 1 |

Copeland order: StepSolver > SymPy (direct). Agrees with the primary ranking: **yes**.

### How stable is the ranking? (bootstrap over cases, 2000 resamples)

| Engine | Overall (mean) | 95% interval | P(rank 1) | P(rank 2) |
|---|---|---|---|---|
| StepSolver | 98.5 | 98.2 - 98.9 | 100% | 0% |
| SymPy (direct) | 77.9 | 75.0 - 80.4 | 0% | 100% |

- StepSolver outranks SymPy (direct) in 100% of resamples -> statistically separable.

Only the case-dependent components are resampled; reliability, performance and integration are held fixed, so these intervals describe test-sample uncertainty, not run-to-run noise.

### How much does the ranking depend on the weights?

The bootstrap above is conditional on the declared weights. Re-drawing the component weights and counting how often each engine ranks first (components fixed at their observed values):

| Weight scheme | StepSolver | SymPy (direct) |
|---|---|---|
| moderate reweighting (Dirichlet around the declared weights, concentration 20) | 100% | 0% |
| arbitrary reweighting (uniform over all weight vectors) | 100% | 0% |

If the engine on top changes between schemes, the order is a statement about the weights as much as about the engines: compare the per-component table in section 8 and the Copeland cross-check.

