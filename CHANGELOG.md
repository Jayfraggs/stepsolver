# Changelog

All notable changes to the `stepsolver` engine are documented in this file.

## Unreleased (V2 Engine Implementation)

### Added
- **Public API & Serialization (`Part 28`)**:
  - Top-level functional entrypoints `solve`, `preview`, `explain`, `analyze_function`, `graph`, `convert`, `format_latex`, `clear_caches`, `error_payload`, and `sanitize_json_value` exported cleanly in `stepsolver.__all__`.
  - Versioned `schema_version = 1` payloads across `SolvePayload`, `PreviewPayload`, `MatrixPayload`, `FunctionAnalysis`, `GraphScene`, `VisualScene` subclasses, `UnitConversionResult`, learning results (`PracticeProblem`, `HintResponse`, `StepCheckResult`, `MasteryReport`), and structured error responses; zero SymPy or `NaN`/`Infinity` leaks.
  - Shipped JSON Schema Draft 2020-12 contracts in [`docs/schemas/`](docs/schemas/) and embedding guide [`docs/embedding.md`](docs/embedding.md).
  - Expanded CLI [`stepsolver`](src/stepsolver/cli.py) with subcommands `solve`, `explain`, `preview`, `analyze`, `graph`, `convert`, `practice`, `bench` and flags `--result-only`, `--domain`, `--angle`, `--precision`, `--time-budget`, `--json`, `--svg`.
- **Offline Benchmark & Performance Harness (`Part 27`)**:
  - Deterministic JSONL benchmark harness (`stepsolver.benchmark`, `make bench`), per-category accuracy/step-verification/timing reports (`docs/benchmarks/`), cold-start & `tracemalloc` separation, offline socket guard, CI strict-accuracy regression gate, and Photomath side-by-side manual CSV template.
- **Learning Aids (`Part 26`)**:
  - 3-level non-leaking contextual `hint()`, misconception-aware `check_step()`, seeded verified `practice()` / `practice_batch()`, and local SQLite `ProgressStore`.
- **Visual Scenes (`Part 25`)**:
  - Renderer-neutral visual scenes (`FractionBarScene`, `AlgebraTilesScene`, `EquationBalanceScene`, `GraphTransformationScene`, `GeometryConstructionScene`, `NumberLineScene`, `StepAnimation`), `include_scenes` gating, semantic JSON, and deterministic SVG rendering.
- **Domain Derivations & Graph Engine (`Parts 14–24`)**:
  - Core & advanced 2D/3D graph scenes (implicit marching squares, 1D/2D inequality regions, exact half-plane clipping, conics, parametric/polar/piecewise, direction fields, sliders/keyframes), matrices/vectors/decompositions, typed geometry/formulas, sequences/series convergence tests/Taylor bounds, calculus/L'Hôpital/improper integrals/volumes, ODEs/Euler/RK4, statistics/probability/distributions/CIs, and 2D/simplex linear programming.

### Fixed
- Added missing `Number` AST import in `stepsolver.presentation._alternative_latex`.
- Guarded web-branch-only adapter imports in `tests/test_numeric_solver.py` so the full engine test suite runs without `stepsolver.browser`/`stepsolver.web`.
- Cleaned redundant unit parser branch in `Solver._parse_unit_expression`.
