# Part 5 of 5 — Full validation, final review, and commit

## Mission

Prove the targeted fixes work, run the repository's quality gates, review the diff for regressions and unrelated edits, and commit the work on the feature branch. Do not claim a check passed unless it actually ran and passed.

## 1. Run focused regressions first

Run the tests added in Parts 2–4, then related existing tests. Confirm these behavioral requirements explicitly:

- `(2^3)^2` and `(-3)^2` render with parentheses around their bases in the public formatter/output path.
- `2^(3^2)` remains distinguishable from `(2^3)^2`.
- `frobnicate(x)` is rejected rather than echoed as verified; `ln(x)` follows the documented decision (explicit natural-log alias or explicit rejection).
- `1/(x-x)` produces a controlled, typed undefined/error result without an uncaught `ZeroDivisionError` and without a false verified answer.
- C07/K02 or their confirmed fixture equivalents return complete complex-root sets where required.
- Every one of the nine identified opaque-step cases follows the expected SymPy route and returns a correct, honestly represented result.
- Existing known-good cases retain their outputs and valid functions continue to work.

When a failure occurs, diagnose and fix the cause rather than weakening an assertion to get green tests. Do not silently skip a regression.

## 2. Run all project quality gates

Read the current `AGENTS.md` and `pyproject.toml` and run the gates they require. The current upstream guidance and configuration list the following commands; confirm exact commands against the checked-out revision:

```bash
poetry run pytest --cov=stepsolver --cov-fail-under=90
poetry run ruff check .
poetry run mypy src tests
poetry run pyright
poetry run ty check
poetry check --strict
git diff --check
```

Also run frontend tests and a production build using the package manager and scripts actually defined in `frontend/package.json` (or the repository's current frontend setup). If the repository defines pre-commit hooks, run the prescribed hook suite, e.g. `poetry run pre-commit run --all-files`, when supported.

If a command is unavailable or fails because of the environment, record the exact command, failure, and reason. Do not claim all checks passed. Fix code-caused failures, including typing, coverage, formatting, lint, or frontend failures, before committing.

## 3. Inspect the final diff

Run:

```bash
git status --short
git diff --stat
git diff --check
git diff
```

Review every changed file. Confirm:

- Only relevant source, tests, and necessary documentation were changed.
- No credentials, tokens, local environment files, generated caches, benchmark output unrelated to this patch, or machine-specific configuration were added.
- No unexpected dependency changes were made.
- The `ln` policy is reflected consistently in tests and user-facing syntax docs if it is supported as an alias.
- Tests are deterministic and the nine advanced cases have identifiable names/IDs.
- No unknown function can bypass validation by reaching the new SymPy fallback.
- No exact result is marked verified without an appropriate check, and no opaque placeholder is presented as a meaningful derivation.
- `git diff --check` is clean.

Update documentation only where behavior/syntax actually changed. Do not make broad claims about complete support for all ODEs, matrices, inequalities, or every complex expression based on these targeted cases.

## 4. Commit the validated patch

Only after the relevant gates and diff review are complete:

```bash
git add <specific-source-files> <specific-test-files> <necessary-doc-files>
git commit -m "fix: preserve exponent grouping and harden solver fallbacks"
```

Stage explicit paths, not `git add .`, unless you have just verified that every untracked/modified file belongs in this commit. If the preferred subject conflicts with repository conventions, use the closest concise conventional-commit message.

Then verify:

```bash
git status --short --branch
git show --stat --oneline --decorate HEAD
```

The working tree should be clean apart from any clearly explained unrelated user files that must remain untouched. Do not amend/reset existing user commits, force-push, or push to upstream.

## 5. Push only to the fork and report accurately

If `origin` is verified to be the user's fork and credentials permit:

```bash
git push -u origin fix/printer-validation-sympy-fallbacks
```

Do not push to `upstream`. Do not open a pull request unless explicitly asked; provide the branch/commit and a concise PR-ready summary instead. If no GitHub authentication is available, leave the local commit intact and state that the push was not performed.

## Final report format

Return a concise report containing:

1. **Fork/branch:** the verified repository/remotes and branch, or the exact blocker.
2. **Changes:** formatter, function validation, undefined division handling, complex-root and SymPy fallback behavior.
3. **Regression evidence:** test names/case IDs, including the nine advanced cases.
4. **Quality gates:** each command marked PASS / FAIL / NOT RUN with a short note.
5. **Commit:** hash and subject, plus whether the branch was pushed to the fork.
6. **Known limitations:** any case that still returns `Unsolved`, has limited human-readable steps, or could not be verified.

Never claim that the repository was forked, tests passed, or a commit was pushed unless the operation actually succeeded.

## Definition of done

- [ ] Focused regression tests pass.
- [ ] Full project checks pass, or remaining failures/blockers are explicitly reported.
- [ ] Coverage threshold and static checks satisfy the repository's current policy.
- [ ] Final diff is scoped, reviewed, and whitespace-clean.
- [ ] Changes are committed on the feature branch.
- [ ] The commit is pushed only to the user's fork when possible.
- [ ] The final report accurately distinguishes completed work from limitations.
