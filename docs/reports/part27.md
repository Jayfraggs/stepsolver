# Part 27 Report — Benchmark & Performance Harness

## Built

- **Offline benchmark & performance harness** ([`benchmark.py`](../../src/stepsolver/benchmark.py)):
  - Deterministic JSONL schema (`id, category, input, options, expected, equivalence_rule, requires_steps, tags`) with [`load_jsonl_cases`](../../src/stepsolver/benchmark.py#L229), [`write_jsonl_cases`](../../src/stepsolver/benchmark.py#L256), and [`build_core_part27_cases`](../../src/stepsolver/benchmark.py#L1052) covering all 10 domain categories (`number_quantity`, `complex`, `algebra_equations`, `inequalities`, `functions`, `matrices_vectors`, `geometry`, `sequences_series_calculus`, `statistics`, `graph` including `G-01`..`G-14` + seeded random valid expressions) plus explicit `unsupported_probes`.
  - Sanitized stabilization suite extractor ([`extract_stabilisation_suite_to_jsonl`](../../src/stepsolver/benchmark.py#L1014)) generating `benchmarks/v2_stress_141.jsonl` (`141` cases) and `benchmarks/hard_adversarial_89.jsonl` (`89` cases) after recording provenance in [`docs/provenance.md`](../provenance.md).
  - Strict per-category reporting ([`assemble_report`](../../src/stepsolver/benchmark.py#L828), [`render_report_markdown`](../../src/stepsolver/benchmark.py#L868), [`render_report_json`](../../src/stepsolver/benchmark.py#L863)): never collapses unrelated topics into one aggregate score; tracks coverage, strict correctness, symbolic/numeric equivalence, derivation verification & completeness rates, unique methods, warm median/p95 latencies, `RESULT_ONLY` vs full solve & `solve_payload` latencies, graph first-render vs zoom/resample latencies, separated cold-start subprocess import/first-call latencies ([`measure_cold_start`](../../src/stepsolver/benchmark.py#L211)), non-polluting `tracemalloc` peak memory pass, timeout/crash rates, and `00_CONTEXT` latency budget pass/fail.
  - Offline enforcement ([`block_network_sockets`](../../src/stepsolver/benchmark.py#L186)), CI accuracy regression gate ([`check_regression_gate`](../../src/stepsolver/benchmark.py#L920)), manual Photomath CSV side-by-side comparison template ([`write_photomath_csv_template`](../../src/stepsolver/benchmark.py#L931)), and offline `make bench` target in [`Makefile`](../../Makefile).

## Latest `make bench` results (`benchmarks/core_suite.jsonl`, `seed=2026`, `repeats=5`)

Generated reports: [`docs/benchmarks/latest_report.md`](../benchmarks/latest_report.md), [`docs/benchmarks/latest_report.json`](../benchmarks/latest_report.json), and [`docs/benchmarks/photomath_manual_comparison_template.csv`](../benchmarks/photomath_manual_comparison_template.csv).

- Cold start: `import = 749.321 ms`, `first_call = 74.865 ms` (offline socket guard active).
- Every category achieved **100%** strict accuracy, answer equivalence, coverage, step verification, and completeness (`0` timeouts, `0` crashes) and passed its `00_CONTEXT` p95 latency budget:
  - `number_quantity`: `0.77 ms` med / `1.15 ms` p95 (`< 100 ms` PASS)
  - `complex`: `15.54 ms` med / `17.26 ms` p95 (`< 100 ms` PASS)
  - `algebra_equations`: `6.32 ms` med / `12.14 ms` p95 (`< 500 ms` PASS)
  - `inequalities`: `55.77 ms` med / `56.32 ms` p95 (`< 500 ms` PASS)
  - `functions`: `4.80 ms` med / `5.03 ms` p95 (`< 500 ms` PASS)
  - `matrices_vectors`: `1.35 ms` med / `1.38 ms` p95 (`< 500 ms` PASS)
  - `geometry`: `0.15 ms` med / `0.16 ms` p95 (`< 500 ms` PASS)
  - `sequences_series_calculus`: `41.99 ms` med / `83.52 ms` p95 (`< 750 ms` PASS)
  - `statistics`: `35.42 ms` med / `76.25 ms` p95 (`< 500 ms` PASS)
  - `graph`: first-render median `1.64 ms` (`< 300 ms` PASS), resample/zoom median `1.65 ms` (`< 100 ms` PASS), overall p95 `8.60 ms` (`< 300 ms` PASS)
  - `unsupported_probes`: `0.93 ms` med / `1.09 ms` p95 (`< 500 ms` PASS)

## Explicitly unsupported / out-of-scope categories

- **transforms**: Laplace/Fourier symbolic transforms are not in public demonstrated coverage.
- **integer_programming**: Integer/mixed-integer LP is intentionally out of scope (`UnsolvedResult`, `reason_code='unsupported'`).
- **statistics_inference_extras**: ANOVA, chi-square contingency, logistic regression, and non-parametric rank tests are out of scope.

## Tests & quality checks

- `tests/test_benchmark_part27.py`: **4 passed**, **94.76%** branch+line coverage on `stepsolver.benchmark`.
- `ruff format`, `ruff check`, `mypy`, `pyright`, and `ty check`: **0 errors / 0 warnings**.
