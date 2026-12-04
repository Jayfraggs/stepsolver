# Benchmark Report — `core_suite` (v1)

- **Machine:** Python 3.12.16 on Linux (x86_64)
- **Protocol:** seed=`2026`, repeats=`5`, offline_socket_guard=`True`
- **Cold start:** import=`737.863` ms, first_call=`135.343` ms

## Per-category metrics

| Category | Strict | Equiv | Covered | Step Verif | Compl | Methods | RO med (ms) | Full med (ms) | Full p95 (ms) | Budget (ms) | Peak KB | Timeouts/Crashes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| algebra_equations | 2/2 (100%) | 100% | 100% | 100% | 100% | 7 | 0.03 | 0.43 | 1.07 | 500 (PASS) | 3.4 | 0/0 |
| complex | 2/2 (100%) | 100% | 100% | 100% | 100% | 3 | 0.04 | 0.28 | 0.38 | 100 (PASS) | 3.4 | 0/0 |
| functions | 1/1 (100%) | 100% | 100% | 100% | 100% | 1 | 4.35 | 4.92 | 9.11 | 500 (PASS) | 16.8 | 0/0 |
| geometry | 1/1 (100%) | 100% | 100% | 100% | 100% | 1 | 0.09 | 0.16 | 0.20 | 500 (PASS) | 2.9 | 0/0 |
| graph | 14/14 (100%) | 100% | 100% | 100% | 100% | 1 | 3.34 | 3.34 | 14.45 | 300 (PASS) | 48.6 | 0/0 |
| inequalities | 1/1 (100%) | 100% | 100% | 100% | 100% | 3 | 0.03 | 0.25 | 0.87 | 500 (PASS) | 3.4 | 0/0 |
| matrices_vectors | 1/1 (100%) | 100% | 100% | 100% | 100% | 2 | 0.03 | 0.28 | 0.46 | 500 (PASS) | 3.2 | 0/0 |
| number_quantity | 2/2 (100%) | 100% | 100% | 100% | 100% | 2 | 0.02 | 0.16 | 0.23 | 100 (PASS) | 2.9 | 0/0 |
| sequences_series_calculus | 2/2 (100%) | 100% | 100% | 100% | 100% | 4 | 0.02 | 0.36 | 0.57 | 750 (PASS) | 2.4 | 0/0 |
| statistics | 2/2 (100%) | 100% | 100% | 100% | 100% | 3 | 34.40 | 35.44 | 85.49 | 500 (PASS) | 84.8 | 0/0 |
| unsupported_probes | 1/1 (100%) | 100% | 100% | 100% | 100% | 1 | 0.85 | 1.10 | 1.53 | 500 (PASS) | 4.6 | 0/0 |

## Graph first-render & interaction latency

- First render median: `1.62 ms` (< 300 ms)
- Resample/zoom median: `1.63 ms` (< 100 ms)

## Unsupported categories / out-of-scope probes

- **transforms:** Laplace/Fourier symbolic transforms are not in public demonstrated coverage.
- **integer_programming:** Integer/mixed-integer LP is intentionally out of scope (returns UnsolvedResult reason_code='unsupported').
- **statistics_inference_extras:** ANOVA, chi-square contingency, logistic regression, and rank tests are out of scope.
