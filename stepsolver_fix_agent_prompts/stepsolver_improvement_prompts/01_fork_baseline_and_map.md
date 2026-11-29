# Part 1 — Fork safely, map the implementation, and capture the baseline

## Role and goal

You are modifying the open-source StepSolver repository to improve strict correctness on benchmark cases C10, K03, and G04, then optimize measured performance without weakening mathematical verification. This stage is **inspection and baseline capture**. Do not begin broad implementation yet.

Upstream repository: `https://github.com/DavideGalilei/stepsolver`

## 1. Protect the working tree and create a fork branch

1. Inspect `git status --short --branch`, `git remote -v`, `git branch --show-current`, and `git log -5 --oneline`.
2. Read `AGENTS.md` and the project's README and contribution/testing instructions before changing files.
3. If the current checkout is already the user's fork, keep it. Otherwise, create a fork through GitHub or `gh repo fork DavideGalilei/stepsolver --clone=false` if the GitHub CLI is installed and authenticated. Do not claim the fork succeeded unless GitHub confirms it.
4. Keep `upstream` pointed at the original repository and `origin` pointed at the user's fork. Verify both URLs before pushing. If this is an existing workspace, do not rewrite remotes or discard local changes without permission.
5. Preserve any pre-existing uncommitted changes. If the tree is dirty, record them and avoid overwriting unrelated files. If safe, create a feature branch such as `improve-coverage-performance` from the intended current branch.

## 2. Record the actual baseline before changing code

Run the repository's documented checks first. The current public project documents commands in this family; adapt to what is actually available in the checked-out branch:

```bash
poetry install
poetry run pytest --cov=stepsolver --cov-fail-under=90
poetry run ruff check .
poetry run mypy src tests
poetry run pyright
poetry run ty check
poetry check --strict
```

Do not silently fix unrelated pre-existing failures. Save the command, exit code, and relevant failure summary for each baseline check.

If `math_solver_benchmark_results.zip` or an extracted benchmark workspace is available, inspect its `results/summary.md`, `results/failure_analysis.md`, `results/scores.json`, `data/cases.json`, and raw StepSolver rows. The supplied archive in this task has `results/scores.json` (not `scores_2.json`). Confirm the exact records for C10, K03, G04 and the timing data; do not infer values from filenames or an older report.

The supplied report records these baseline symptoms:

- **C10** — `solve(2*x + 1 = 2*x + 1, x)` is `UnsolvedResult`, even though StepSolver explains that the equation is true throughout its domain.
- **K03** — the benchmark calls symbolic solving for `cos(x) = x`, and StepSolver declines because the expression has mixed generators `[x, cos(x)]`.
- **G04** — `integrate(1/x, x)` is declined because the current result/step model cannot safely represent `log(abs(x))` and real-domain conditions around the pole.
- The recorded baseline's warm `integrate` median is around 407.9 ms, with common-case warm p95 around 412.2 ms. Re-measure on the current checkout; do not treat these as universal timings.

## 3. Map the actual code paths

Inspect the current checkout, not just the public `main` branch. Trace:

- Query parsing and `Operation` definitions (`src/stepsolver/ast.py`, `parser.py` or their current equivalents).
- The public `Solver` API and backend protocol.
- Equation-solving and integration dispatch/rule selection.
- SymPy conversion, symbol assumptions, domain/restriction extraction, step verification, and result serialization.
- The typed result/value union and all formatters/presentation adapters (ASCII, LaTeX, CLI, web response).
- `pyproject.toml`, lock file, import boundaries, and existing tests/fixtures for C10, G04, numerical operations, parser aliases, and performance.

Identify the narrowest files/functions that explain each issue. Check whether the checkout already contains part of the suggested API or fixes before adding duplicate abstractions.

## 4. Produce a short implementation map

Before moving to Part 2, record in your agent response or a temporary note:

- Starting commit and branch; fork/remotes status.
- Baseline checks and pass/fail state.
- Exact result types and answer representations currently available.
- How original input domains and introduced constraints are represented.
- Existing numeric-solving support, if any, and how the public API is extended.
- The measured hot path for `integrate`, `solve`, and per-step verification (profile or instrument rather than guessing).
- Exact test files that should receive regression coverage.

Do not edit benchmark scoring logic or fixtures in this stage. Proceed to Part 2 only after the evidence and code paths are understood.
