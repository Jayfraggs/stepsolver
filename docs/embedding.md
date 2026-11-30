# Embedding Guide

StepSolver (`stepsolver`) is a pure-Python symbolic and numerical mathematics engine whose only runtime dependency is `sympy`. It keeps solver orchestration, AST parsing, verification, graph generation, and JSON payload rendering separated from any HTTP server or browser UI layer (which live on the separate `web-runtime` branch).

## Runtime Characteristics

- **Dependencies:** Python `>=3.12,<3.15` and `sympy (>=1.14,<2.0)`. Zero network calls, zero `eval`/`exec`, and zero web framework imports inside `src/stepsolver`.
- **Import & cold-start budget:** Importing `stepsolver` lazily defers heavy derivation modules (`methods`, `scenes`, `learning`, `benchmark`, graphing renderers) until called. Measured offline cold-start import latency on Python 3.12 (`core_suite` benchmark): ~750 ms (`import_ms`) including initial SymPy loading, and ~75 ms for the first `Solver().solve(...)` call. Subsequent warm calls run cleanly in ~1–56 ms median depending on operation category.
- **Deterministic output:** All derivation rules, practice generators (when given explicit `seed`), JSON payload dictionaries (`to_payload()`), and compact SVG/JSON scene exports are deterministic. Non-finite floats (`NaN`, `+/-Infinity`) are serialized as tagged JSON objects (`{"tagged": "nonfinite", "value": "..."}`) rather than non-standard JSON literals, and zero SymPy objects appear inside serialized payloads.
- **Global state & caches:** No global mutable solver singleton is kept; each `Solver()` instance holds its configured `SymbolicBackend`. Internal verification LRU caches (`solution_set`) are explicitly clearable via:

```python
from stepsolver import clear_caches

clear_caches()
```

- **Thread safety:** `Solver` and SymPy symbolic simplification internals are **not thread-safe**. Embedders serving concurrent requests must either instantiate separate worker processes (`stepsolver-isolated` or `multiprocessing`) or serialize calls cleanly behind a per-process mutex.

## Embedding from Another Process (`stepsolver-isolated`)

Use the disposable JSON worker entrypoint for untrusted user expressions:

```console
printf '{"expression":"solve(x^2-4=0,x)"}' | poetry run stepsolver-isolated
```

See [isolated-runner.md](isolated-runner.md) for pre-execution AST node/depth/digit bounds, response-byte limits (`DEFAULT_ISOLATED_LIMITS`), and supervisor OS isolation recommendations.

## Embedding Inside a Python Host Runtime

```python
from stepsolver import SolveOptions, clear_caches, error_payload, preview, solve

try:
    preview_obj = preview("integrate(x*exp(x), x)")
    result = solve(
        "integrate(x*exp(x), x)",
        options=SolveOptions(time_budget_ms=1000),
    )
    payload = result.to_payload()
except Exception as exc:
    payload = error_payload("internal_error", str(exc))
finally:
    clear_caches()
```

## Subinterpreter / C-API Embedding Notes

When embedding CPython via `Py_InitializeFromConfig` / C extensions:
1. Ensure the host virtual environment's `site-packages` containing `stepsolver` and `sympy` is on `sys.path` before importing `stepsolver`.
2. Reuse a persistent interpreter (or long-lived worker process) to amortize SymPy's ~750 ms one-time import cost across calls.
3. Periodically invoke `stepsolver.clear_caches()` between sessions or batches when bounding resident memory.
4. Keep each interpreter/worker single-threaded for StepSolver requests (or synchronize with a lock) and enforce `SolveOptions(time_budget_ms=...)` plus `stepsolver.isolated.validate_solve_request(...)` limits on untrusted expressions.
