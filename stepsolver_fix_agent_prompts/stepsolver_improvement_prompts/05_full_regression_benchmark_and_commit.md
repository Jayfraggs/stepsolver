# Part 5 — Full validation, benchmark comparison, review, and commit

## Goal

Validate the complete change set against StepSolver's own quality gates and the unchanged 72-case benchmark. Only after the result is clean should you commit and optionally push to the user's fork.

## 1. Run focused regressions first

Run the tests added in Parts 2–4, including:

- C10 identity/all-solutions result, domain-sensitive identity, and non-identity control.
- G04 reciprocal integral, derivative verification on negative/positive reals, and nearby integration regressions G01–G03.
- K03 numerical solving from 0.7 with real Newton workings, K04 without a supplied guess, invalid/nonconvergent numeric inputs, and old symbolic solve behavior.
- Native `ln` parsing (E05/F05), unsupported functions, ODE adapter cases J01/J02, fast verifier equivalence/domain safety, printer precedence, and clean base/web-extra installs.

For every failure, inspect the mathematics, result type, domain, and step evidence. Do not update a snapshot/expected output simply to make a test green if the actual output is wrong.

## 2. Run the full repository checks

Run the project's documented tests and static checks using its declared Python/Poetry versions. The current repository documentation includes:

```bash
poetry run pytest --cov=stepsolver --cov-fail-under=90
poetry run ruff check .
poetry run mypy src tests
poetry run pyright
poetry run ty check
poetry check --strict
```

Run any formatter, pre-commit hooks, frontend tests, package build checks, or CI equivalents documented by the actual checkout. Verify there are no new type errors, lint failures, import cycles, result serialization omissions, or missing coverage for the new branches. Ensure a base install and the optional web extra both behave as specified.

## 3. Re-run the exact benchmark, with no scoring changes

Use the same 72 cases, same reference answers/tolerances, judge version, solver versions, timeout, and adapter rules as the original benchmark whenever available. Record the actual solver commit, Python/SymPy versions, hardware, and command/config. Run repeatability checks and separate correctness from derivation scoring.

Expected improvement targets to verify—not assume:

- C10, K03, and G04 are successful and strictly correct.
- If and only if every case is accepted by the unchanged judge, StepSolver should reach 72/72 coverage and strict correctness for that dataset.
- K03 has an accepted numerical result and real worked Newton steps; K04 uses the independently validated root around `1.1673039782614187`.
- G04 passes the benchmark's real-valuedness check at both negative and positive sample points and includes absolute value in the antiderivative.
- No previously passing case regresses, including the earlier printer/unknown-function/undefined-expression fixes.
- Adapter override count meets the threshold before claiming the 2-point adaptation score. If overrides remain for J01/J02 after fixing E05/F05, the count is 2/72 (~2.8%) and does **not** meet a <=2% target.
- Dependency count is measured in a fresh base install, not inferred from `pyproject.toml`. Web extras are measured separately.
- Performance is compared across repeated warm runs. The supplied archive's ~407.9 ms integration median and ~412.2 ms common-case p95 are baseline measurements from its recorded environment, not universal constants. Aim for the proposed <30 ms simple-integration median on a comparable machine, but report actual results and don't put a hardware-sensitive timing assertion in the unit suite.

Do not modify benchmark case data, reference validation, score weights, score thresholds, reference answers, or timeouts to make the report look better. If the exact external benchmark harness is unavailable, run the repository tests and state clearly that the benchmark has not been rerun; do not manufacture a new score.

## 4. Review the complete diff

Before committing, inspect:

```bash
git status --short
git diff --check
git diff --stat
git diff
```

Confirm that:

- Changes are scoped to solver logic, result/formatting compatibility, tests, optional dependency metadata/lockfile, and required documentation.
- Public API additions are documented and backwards compatible.
- No temporary profiling scripts, environment-specific paths, benchmark result dumps, credentials, generated cache files, or unrelated formatting churn were committed.
- Fast verification cannot certify an inconclusive expression and domain exclusions remain covered.
- Any `NumericResult` or universal-solution value is handled by every exhaustive `match`, formatter, serializer, CLI/web response, and test that must support it.
- Base library import and core CLI solve work without web extras; web mode works with them installed.

## 5. Commit and push to the fork

Only commit after focused tests, full checks, and diff review are complete. Prefer a clear commit message such as:

```text
Improve solver coverage and verification performance
```

Use the repository's commit conventions if they differ. Do not amend/rewrite unrelated commits. Then verify the commit hash and status. Push the feature branch to `origin` only if `origin` is confirmed to be the user's fork and the environment is authenticated. Never push directly to `upstream`; do not claim the push succeeded unless Git confirms it. Do not open a pull request unless the user asked for one.

## Required final report to the user

Summarize:

1. Commit hash, branch, and fork push status.
2. Files and behaviors changed.
3. Focused test results and each full-check command's pass/fail status.
4. Before/after benchmark correctness, coverage, adapter overrides, dependency count, and latency medians/p95 where measured; name the environment and versions.
5. Any metric target not met and why. Explicitly distinguish a measured result from a projected score.

Never claim 72/72, a score improvement, dependency reduction, speedup, or successful push unless the corresponding run/command supports that claim.
