# Part 28 Report — Public API, CLI, Embedding & Release Verification

## Built

- **Public functional API & exports** ([`api.py`](../../src/stepsolver/api.py), [`__init__.py`](../../src/stepsolver/__init__.py)):
  - Added top-level `solve`, `preview`, `explain`, `analyze_function`, `graph`, `convert`, `format_latex`, and `clear_caches` alongside `practice`, `hint`, `check_step`, `parse`, and `format_ascii`.
  - Updated `Solver` (`solve`, `preview`, `explain`, `analyze_function`, `graph`, `convert`) and learning functions (`hint`, `check_step`, `practice`) to accept `SolveOptions` (honoring `domain`, `mode="RESULT_ONLY"`, `precision`, `include_scenes`, and `time_budget_ms`).
  - Added `.to_payload()` on `SolveResult` variants (`ExactResult`, `NumericResult`, `UnsolvedResult`, `DivergentResult`, `UndefinedResult`, `SingularMatrixResult`), `FunctionAnalysis`, `UnitConversionResult`, `GraphScene`, `NumberLineScene`, `VisualScene` subclasses, and learning dataclasses (`HintResponse`, `StepCheckResult`, `PracticeProblem`, `MasteryReport`).
  - Cleaned duplicate entries in `__all__` and fixed `ComplexNumber` / `PolarComplexNumber` / `ComplexRootsValue` rendering in [`formatter.py`](../../src/stepsolver/formatter.py) and [`latex.py`](../../src/stepsolver/latex.py), plus missing `Number` import in [`presentation.py`](../../src/stepsolver/presentation.py).
- **Versioned JSON contracts & sanitization** ([`schemas.py`](../../src/stepsolver/schemas.py), [`docs/schemas/`](../schemas/)):
  - Standardized `schema_version = 1`, `sanitize_json_value()` (stripping SymPy/AST objects and tagging `NaN`/`+/-Infinity` as `{"tagged": "nonfinite", "value": ...}`), structured `error_payload()`, and Draft 2020-12 JSON Schemas (`solve`, `preview`, `function_analysis`, `graph_scene`, `visual_scene`, `practice`, `error`).
- **CLI** ([`cli.py`](../../src/stepsolver/cli.py)):
  - Implemented `stepsolver solve|explain|preview|analyze|graph|convert|practice|bench` with `--result-only`, `--domain`, `--angle`, `--precision`, `--time-budget`, `--json`, and `--svg`, status-mapped exit codes (`0`/`1`/`2`), and JSON error payloads while preserving legacy positional query and stdin compatibility.
- **Embedding & release documentation**:
  - [`docs/embedding.md`](../embedding.md), [`CHANGELOG.md`](../../CHANGELOG.md), [`README.md`](../../README.md), and [`docs/capability-matrix.md`](../capability-matrix.md).

## `Benchmarking tests/` results (`results/`)

All 5 notebooks in `Benchmarking tests/` were executed offline against `main` (`stepsolver` working tree) and saved into separate folders under `results/`:

- [`results/math_solver_benchmark_colab/`](../../results/math_solver_benchmark_colab/summary.md): StepSolver **71/72** strictly correct (`98.6%`, `100.0%` coverage) vs SymPy direct `66/72`.
- [`results/math_solver_benchmark_v2/`](../../results/math_solver_benchmark_v2/summary.md): StepSolver **141/141** strictly correct (`100.0%`, `0` invalid, `0` runtime/parse errors) vs SymPy direct `128/141`.
- [`results/math_solver_capability_suite_v3_colab/`](../../results/math_solver_capability_suite_v3_colab/summary.md) (427 cases, Revision 2): StepSolver **88.6 / 100** (`90%` Tier 1, `92%` Tier 2, `72%` Tier 3, honesty `86`, `0` invalid steps, `0` input-incompatible, mean derivation `8.9/10`) vs SymPy direct `73.1 / 100`.
- [`results/math_solver_hard_suite_(claude)_colab/`](../../results/math_solver_hard_suite_(claude)_colab/summary.md) (89 cases): StepSolver **96.8 / 100** (`100%` Tier 1/2/3, `100` honesty, mean derivation `9.3/10`, `Eligible as-is: YES`) vs SymPy direct `77.9 / 100`.
- [`results/open_source_math_solver_benchmark_colab/`](../../results/open_source_math_solver_benchmark_colab/summary.md) (72 cases): StepSolver **72/72** completed (`0` errors, `0` unsolved) vs standalone SymPy `56/72`.

## Verification

- `poetry run ruff check .`: **All checks passed!**
- `poetry run pytest --no-cov -q`: full repository test suite passed (`956` passed, `1` skipped web-adapter test in `test_numeric_solver.py` guarded via `importorskip`).
- `mypy`, `pyright`, `ty check` (across modified modules and tests), `poetry check --strict`, and `git diff --check`: passed.
