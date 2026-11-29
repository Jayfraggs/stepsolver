# StepSolver V2 — shared context (paste with every part; becomes AGENTS.md in Part 01)

## Product
StepSolver V2 is a deterministic, offline, LLM-free math engine that behaves like Photomath: a
well-formed typed problem goes in; a verified answer, optional worked steps, optional alternative methods,
function analysis, graph data and learning aids come out. It is built on the existing StepSolver codebase, which is extended rather than rewritten, and is owned by the
repo owner under the MIT licence (see Part 01 and `docs/provenance.md`). `<pkg>` below is the import package,
`stepsolver`.

## Hard constraints
- No LLM calls, no model weights, no torch/tensorflow/onnx, no network access at runtime **or in tests**
  (add a test fixture that blocks sockets). Pin dependencies in the lockfile and never fetch data at runtime.
- Python >=3.12,<3.15 (CI on 3.12, 3.13, 3.14). Core dependency: SymPy >=1.14,<2 (+ mpmath, which SymPy ships). NumPy is an optional extra with a
  pure-Python fallback. No other runtime dependencies without an explicit decision recorded in
  `docs/decisions/`.
- Never `eval`/`exec` user text. All input passes through the parser into the engine's own AST.
- Out of scope: camera, OCR, handwriting, image recognition, keypad UI, free-form natural-language word problems,
  any UI rendering. The engine returns data; UIs draw it.

## Architecture rules
- The engine owns an immutable typed AST (`@dataclass(frozen=True, slots=True, kw_only=True)`), query model
  and result model. SymPy objects must never appear in public APIs or payloads.
- SymPy sits behind a `SymbolicBackend` protocol. Derivation code lives in `<pkg>/derivation/` as small
  modules per method family (no 1000-line files).
- Every operation family registers two providers (introduced in Part 03): a **result provider**
  (fast, no step construction) and an **explanation provider** (steps). Result-only mode must never
  build step objects.
- Presentation (ASCII, LaTeX, JSON payloads) is a separate layer over the domain result. It never
  changes a derivation.
- Payloads are versioned (`schema_version`) and covered by golden-file tests (Part 28).

## Honesty rules (the most important section)
- Distinct outcomes, never conflated: exact result, approximate result, no solution, identity/all-in-domain,
  `undefined`, `divergent`, `unsolved` (valid input the engine cannot do; carries a `reason_code`), and, outside
  the status field, structured errors (`invalid_input`, `limit_exceeded`). Richer internal reasons map onto the
  existing statuses (Part 02).
- Track **answer correctness** and **explanation completeness** separately
  (`complete`, `partial`, `answer_only`, `not_requested`). A backend answer without a human derivation is
  returned honestly as `answer_only`/`partial`. **Never fabricate steps.**
- Never accept a plausible final answer without checking it against the original problem
  (substitution, independent method, or high-precision numeric check). Label which check was used.
- Preserve restrictions from the original expression even when simplification cancels a factor.
- Distinguish real and complex domains explicitly; the requested/default domain is always stated in the result.
- If symbolic analysis fails, say `unresolved`/`unsupported`; do not invent a value.
- Wherever any part prompt says "`unsupported`", the wire result is `status: unsolved` with a `reason_code`
  (for example `unsupported_function`, `no_closed_form`); never invent a separate status.

## Step quality rules
- One meaningful transformation per step. No opaque steps such as "simplify", "collect" or
  "compute exact result" for exact results.
- Each step has: stable rule id (e.g. `equation.linear.isolate_variable`), human explanation made of
  prose and structured inline-math fragments (never ad-hoc Unicode/ASCII math inside prose), before/after
  AST, supporting notes (identities, substitutions), introduced domain constraints, and a verification record.
- Prefer classroom methods over jumping to an identity. Show why a method applies (indeterminate form,
  convergence condition, nonzero divisor, domain restriction).
- Methods that can introduce extraneous roots (squaring, multiplying by an expression, log steps) must
  substitute candidates back into the original problem.

## Performance budgets (warm, per request, local machine)
`preview` p95 <300 ms warm on the benchmark set (record p50/p95; import time and cold-first-request vs warm are
reported separately). Arithmetic/elementary algebra p95 <100 ms; typical equations and function analysis p95 <500 ms; typical
derivatives/elementary integrals p95 <750 ms; hard problems honour a configurable cooperative time/work budget and return
a structured `timeout`/`limit_exceeded` error or `unsolved` rather than hang (embedders may also kill the process); first graph scene <300 ms; graph resample after zoom/pan/slider
<100 ms p95 for simple/cached curves. Keep import time low (lazy-import SymPy submodules). Report cold start
and warm times separately.

## Testing and quality gate
- pytest with seeded, reproducible fuzzing; regression tests for every named case in the part; negative
  tests (undefined, no solution, unsupported, malformed input).
- Every supported operation needs tests for: result-only path, full-explanation path, status/domain
  labelling, per-step verification, and "no SymPy/plaintext-math leakage".
- Update `docs/capability-matrix.md` every part: topic, status (`demonstrated`/`partial`/`not established`),
  test ids proving it.
- Gate before finishing: ruff (strict), mypy, pyright, ty, pytest with coverage >=90%, `poetry check --strict`, `git diff --check`,
  plus any part-specific checks. Do not claim a check you did not run.

## Working agreement
1. Read the repo and the part prompt fully; write a short plan before coding.
2. Small commits, one concern each. Do not refactor unrelated code.
3. If a requirement is impossible or ambiguous, choose the conservative behaviour, record it in
   `docs/decisions/NNNN-title.md`, and continue. Do not stall.
4. Extend the existing code and follow its conventions. Do not rewrite a working module just to restyle it; if a
   module must be replaced, record why in `docs/decisions/`. `00_PORT_MAP.md` lists which existing modules each
   part builds on.
5. Finish by writing `docs/reports/partNN.md`:
   *Built / Tests added (ids) / Measured timings / Partial or failing / Decisions / Next-part risks.*
