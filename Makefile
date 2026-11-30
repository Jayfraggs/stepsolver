.PHONY: bench test

bench:
	poetry run python -m stepsolver.benchmark --suite benchmarks/core_suite.jsonl --repeats 5 --seed 2026 --report-md docs/benchmarks/latest_report.md --report-json docs/benchmarks/latest_report.json --photomath-csv docs/benchmarks/photomath_manual_comparison_template.csv

test:
	poetry run pytest -q
