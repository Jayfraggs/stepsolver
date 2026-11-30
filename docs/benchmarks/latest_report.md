# Benchmark Report — `core_suite` (v1)

- **Machine:** Python 3.12.16 on Linux (x86_64)
- **Protocol:** seed=`2026`, repeats=`5`, offline_socket_guard=`True`
- **Cold start:** import=`749.321` ms, first_call=`74.865` ms

## Per-category metrics

| Category | Strict | Equiv | Covered | Step Verif | Compl | Methods | RO med (ms) | Full med (ms) | Full p95 (ms) | Budget (ms) | Peak KB | Timeouts/Crashes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| algebra_equations | 2/2 (100%) | 100% | 100% | 100% | 100% | 7 | 4.77 | 6.32 | 12.14 | 500 (PASS) | 28.2 | 0/0 |
| complex | 2/2 (100%) | 100% | 100% | 100% | 100% | 2 | 14.10 | 15.54 | 17.26 | 100 (PASS) | 33.0 | 0/0 |
| functions | 1/1 (100%) | 100% | 100% | 100% | 100% | 1 | 4.25 | 4.80 | 5.03 | 500 (PASS) | 16.8 | 0/0 |
| geometry | 1/1 (100%) | 100% | 100% | 100% | 100% | 1 | 0.09 | 0.15 | 0.16 | 500 (PASS) | 2.9 | 0/0 |
| graph | 14/14 (100%) | 100% | 100% | 100% | 100% | 1 | 3.27 | 3.37 | 8.60 | 300 (PASS) | 48.6 | 0/0 |
| inequalities | 1/1 (100%) | 100% | 100% | 100% | 100% | 3 | 55.08 | 55.77 | 56.32 | 500 (PASS) | 120.6 | 0/0 |
| matrices_vectors | 1/1 (100%) | 100% | 100% | 100% | 100% | 2 | 0.48 | 1.35 | 1.38 | 500 (PASS) | 12.2 | 0/0 |
| number_quantity | 2/2 (100%) | 100% | 100% | 100% | 100% | 2 | 0.47 | 0.77 | 1.15 | 100 (PASS) | 6.4 | 0/0 |
| sequences_series_calculus | 2/2 (100%) | 100% | 100% | 100% | 100% | 4 | 40.60 | 41.99 | 83.52 | 750 (PASS) | 181.4 | 0/0 |
| statistics | 2/2 (100%) | 100% | 100% | 100% | 100% | 3 | 34.82 | 35.42 | 76.25 | 500 (PASS) | 84.0 | 0/0 |
| unsupported_probes | 1/1 (100%) | 100% | 100% | 100% | 100% | 1 | 0.82 | 0.93 | 1.09 | 500 (PASS) | 4.7 | 0/0 |

## Graph first-render & interaction latency

- First render median: `1.64 ms` (< 300 ms)
- Resample/zoom median: `1.65 ms` (< 100 ms)

## Unsupported categories / out-of-scope probes

- **transforms:** Laplace/Fourier symbolic transforms are not in public demonstrated coverage.
- **integer_programming:** Integer/mixed-integer LP is intentionally out of scope (returns UnsolvedResult reason_code='unsupported').
- **statistics_inference_extras:** ANOVA, chi-square contingency, logistic regression, and rank tests are out of scope.
