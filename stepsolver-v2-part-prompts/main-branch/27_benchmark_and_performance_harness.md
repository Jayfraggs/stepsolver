# Part 27 — Benchmark and performance harness (start early, extend every part)

**Goal:** measure correctness, derivation quality and latency the way the gap analysis requires.
**Depends on:** 03 to start; grows with every part.

## Case format
JSONL: `id, category, input, options, expected (structured), equivalence_rule, requires_steps, tags`. Categories
follow the analysis: number/quantity, complex, algebra/equations, inequalities, functions, matrices/vectors,
geometry, sequences/series/calculus, statistics, graph (G-01..G-14 + seeded random valid expressions).

## Reference suites
This repo already holds earlier suites as notebooks under `Benchmarking tests/` (V2 Stress Suite 141 cases,
Hard & Adversarial Suite 89 cases). Extract inputs and expected results into JSONL **only after checking their
provenance** (the repo's own lint config treats them as third-party fixtures; record the finding in
`docs/provenance.md`).

## Metrics (per category, never one aggregate)
Coverage; strict correctness (domains, exclusions, units, all branches); answer equivalence; derivation
correctness (per-step verification pass rate); derivation completeness; method coverage; median and p95 latency
(submit to answer), **result-only vs full**, explanation latency, graph first-render and interaction latency;
timeout/crash rate; peak memory (`tracemalloc`/`resource`); offline success (network blocked).

## Protocol
Separate cold start from warm; warm-up set, shuffled order, >=5 repeats, median and p95; fixed seeds; machine info
recorded. Compare against the targets in the context file. Output Markdown + JSON reports in
`docs/benchmarks/`, plus a CI regression gate that fails if strict correctness drops in any category.

## Photomath comparison
Generate a CSV template for **manual** side-by-side runs (answer, steps, methods, timings, notes). Do not
automate or scrape Photomath. Do not invent a Photomath score.

## Tests
Harness self-tests with synthetic cases; metric computation checks; report regeneration is deterministic.

## Acceptance
`make bench` runs offline and writes the report; the report states which categories are unsupported.
