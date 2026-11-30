# Part 1 of 5 — Fork StepSolver and prepare a safe working branch

## Mission

Fix the reported StepSolver correctness/presentation and fallback defects in a focused, reviewable contribution. Work in a fork of the upstream repository:

- Upstream: `https://github.com/DavideGalilei/stepsolver`
- Proposed branch: `fix/printer-validation-sympy-fallbacks`
- Suggested commit subject: `fix: preserve exponent grouping and harden solver fallbacks`

Do not implement the changes yet. First establish the correct repository, read its project guidance, and verify the baseline.

## 1. Check the environment and Git identity

1. Check `git --version`, `python --version`/`python3 --version`, `poetry --version`, and `gh --version` if available.
2. Check whether GitHub CLI is authenticated with `gh auth status`. Never print, request, copy, or commit access tokens.
3. Follow the repository's declared Python version range and package manager. The upstream README/`pyproject.toml` currently indicate Python 3.12–3.14 and Poetry; verify against the checked-out revision rather than assuming these details cannot change.
4. If a repository folder is already present, inspect `pwd`, `git remote -v`, `git status --short --branch`, and the current branch before doing anything. Do not overwrite, reset, or discard an existing working tree.

## 2. Fork and clone

Preferred route when GitHub CLI is installed and authenticated:

```bash
gh repo fork DavideGalilei/stepsolver --clone --remote
cd stepsolver
```

If this is unavailable, use GitHub's **Fork** action in a browser, then clone the fork URL shown by GitHub. Configure remotes so that `origin` points to the user's fork and `upstream` points to `https://github.com/DavideGalilei/stepsolver`. Verify with `git remote -v`. Never guess the user's GitHub username or fork URL.

Fetch the latest upstream changes and base the work on the fork's current default branch after checking that it is aligned with upstream. Then create the feature branch:

```bash
git fetch upstream
git switch main
git merge --ff-only upstream/main
git switch -c fix/printer-validation-sympy-fallbacks
```

If the default branch is not `main`, substitute the branch discovered from GitHub. Do not force-push, rebase shared work, or merge unrelated changes. If authentication or network access prevents a fork or fetch, explain the blocker and continue only in a clearly identified local clone/branch; do not claim the fork succeeded.

## 3. Read repository instructions before edits

Read `AGENTS.md`, `README.md`, `pyproject.toml`, the relevant package modules under `src/stepsolver/`, and the existing tests. Follow the repository's own conventions. In particular, preserve the product goal that an exact answer should come with meaningful, understandable derivation steps; avoid opaque `Compute exact result` steps for supported exact outcomes.

Inspect the current source tree rather than assuming file names from this prompt. Likely areas to trace include:

- expression formatting / precedence and ASCII or LaTeX rendering;
- parsing and validation of function calls;
- symbolic execution, SymPy conversion and result verification;
- orchestration / fallback dispatch;
- tests that cover formatter behavior, equation roots, undefined expressions, and advanced operations.

## 4. Capture a clean baseline

Install dependencies using the project's current documented workflow (likely `poetry install --with dev`). Run the most relevant existing tests, then the existing full test suite if practical. Record failures that occur before any edits; do not silently attribute pre-existing failures to this patch.

## Completion checklist

- [ ] `origin` is the user's fork and `upstream` is the canonical StepSolver repository, when credentials permit.
- [ ] Work is isolated on `fix/printer-validation-sympy-fallbacks` (or an equivalent clearly named branch if the repository's default branch differs).
- [ ] `AGENTS.md` and project tooling requirements have been read.
- [ ] Baseline test status and any environment blockers are recorded.
- [ ] No implementation changes have been made yet.

Proceed to Part 2 only after the repository and baseline are understood.
