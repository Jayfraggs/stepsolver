# Part 01 — Adopt the existing repo: licence, web split, baseline

**Goal:** make the existing StepSolver code the V2 engine on `main`, with clean ownership records, the web
runtime moved out, and a measured baseline. **No rewriting.**
**Depends on:** nothing. **Read first:** `00_CONTEXT_paste_into_every_session.md`, `00_PORT_MAP.md`.

## 1. Ownership and licence bookkeeping
Facts: `LICENSE` currently reads MIT, "Copyright (c) 2026 Davide Galilei". The original author has told the
owner (verbally) that the owner may change the copyright because of the substantial work added since.
Do this:
1. **Do not edit the copyright line until the owner supplies** `{{OWNER_NAME}}` and `{{CONFIRMATION_REF}}`
   (a link, email or note in which the original author confirms it in writing). If either is missing, leave
   `LICENSE` unchanged and flag it in the report.
2. With both supplied: set the `LICENSE` copyright line to the owner (or both names if the owner prefers), keep
   the MIT permission text intact, and update `pyproject.toml` `authors`.
3. Create `docs/provenance.md`: origin of the code, the author's confirmation (reference only, no private
   details), what is original to V2, and the date. Git history stays as is.
4. **Third-party notices stay.** `THIRD_PARTY_NOTICES.md` (mathsteps-adapted test inputs under Apache-2.0,
   SymPy-adapted tests under BSD-3) belongs to other authors; the original author cannot waive them. Keep them
   and keep them accurate. Vendored web assets (KaTeX, MathLive, Compute Engine) keep their notices and move
   with the web code.
5. Keep the README's honest note that the code is largely LLM-written and needs review. This is not legal
   advice; the report must say the owner is responsible for the licence decision.

## 2. Split the web runtime out
- Create branch `web-runtime` from the current `main` (it keeps the working web app untouched).
- On `main` remove: `web.py`, `web_entry.py`, `browser.py`, `web_assets/`, `frontend/`,
  `.github/workflows/pages.yml`, web tests (`test_web*.py`, `test_editor_contract.py`), the `web` extra, the
  `stepsolver-web` script, FastAPI/uvicorn/pydantic/httpx dev dependencies, frontend sections of `AGENTS.md`,
  and README web sections. Before deleting, grep each file's imports: keep anything the engine needs
  (`mathjson.py` stays as an input adapter if it has no web imports).
- Document in `docs/branches.md`: `main` = engine; `web-runtime` = UI adapter consuming the JSON contract
  (Part 28); `app-integration` = optional branch for app-specific contract work (see its own prompt pack). Add a CI/test check that fails if `src/` imports a web framework.

## 3. Tidy and merge guidance
- Move historical reports (`FINAL_STABILISATION_REPORT.md`, `Prompt_11_*.md`) to `docs/history/` with `git mv`.
- **Merge, don't overwrite, `AGENTS.md`:** keep the existing derivation preferences and regression expectations;
  append the V2 sections from the shared context (hard constraints, honesty rules, performance budgets, working
  agreement). Drop the frontend preferences (they live on `web-runtime`).
- Keep the package/import name `stepsolver`; record the decision in `docs/decisions/0001-package-name.md` and
  note that the PyPI distribution name needs a clash check before any release.
- Add a pytest fixture that fails any test opening a socket.

## 4. Baseline
- Run the full existing gate (ruff, mypy, pyright, ty, pytest with coverage, `poetry check --strict`). Record
  results in `docs/baseline.md`, including any failures that already exist. Fix only what blocks the gate.
- Seed `docs/capability-matrix.md` with every topic family from the gap analysis. Mark each
  `demonstrated`/`partial`/`not established` **from the existing tests and the README syntax table**, with test ids.
- Produce an import-time and cold-start measurement for `import stepsolver` and a trivial solve.

## Acceptance
- `main` is engine-only; `web-runtime` branch exists and its app still builds there.
- Gate green (or documented baseline failures) with no network used by tests.
- `docs/provenance.md`, `docs/branches.md`, `docs/baseline.md`, `docs/capability-matrix.md` exist; the licence
  line is changed only if `{{OWNER_NAME}}` and `{{CONFIRMATION_REF}}` were provided.
