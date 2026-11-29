# Port map additions — `app-integration` branch

Existing modules and the app-branch parts that build on them (in addition to `main-branch/00_PORT_MAP.md`).

| Existing code | App-branch part |
|---|---|
| `mathjson.py` (`query_from_mathjson`, operation inference) | 30 (contract, rows, heads), 31 (limits), 35 (features) |
| `isolated.py`, `isolated_runner.py`, `errors.py` (`ParseError`, `QueryError`, `BackendError`, `LimitError`, `IsolatedErrorCode`) | 31 (error mapping, public `validate_query`, JSON entry points) |
| `sympy_verification.py`, `sympy_equivalence.py` | 32 (`verify_candidate`) |
| `presentation.py` (`SolvePayload`, `solve_payload`) | 29 (schema export), 31 (`result_ascii`, `result_kind`, `schema_version`) |

**New public surface on this branch (Parts 29–34):** `capabilities()`, `SCHEMA_VERSION`, JSON Schema export, `preview_json()`,
`solve_json()`, `problem_from_rows()`, public `validate_query()`, `warmup()`, `verify_candidate()`, golden harness under
`tests/golden/`, `docs/mathjson-contract.md`, `CHANGELOG.md`. Keep new code in a `stepsolver/contract/` package to minimise
merge conflicts with `main`; touch core files only with small hooks.
