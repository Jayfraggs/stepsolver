# StepSolver engine work list
### Requirements from the AI Study App integration — for the fork owner and the V2 planning agent

**Fork:** https://github.com/Jayfraggs/stepsolver (v0.1.0 when reviewed; Python ≥3.12,<3.15; SymPy ≥1.14,<2). Upstream: DavideGalilei/stepsolver (MIT).
**Status:** the fork is **not frozen**; the app pins it by git tag and upgrades deliberately.
**How to read this:** self-contained. Sections 1–4 are context and decisions; section 5 (B1–B13) is the **blocking integration work**; section 6 (F1–F16) is **feature work** that lights up app keys when done; section 7 is the checklist every V2 feature must satisfy; Appendices hold the contract, key mapping, golden cases and probe log.
Every item lists **Problem** and **Expected outcomes**. Sizes (S ≤ ½ day, M ≈ 1–2 days, L ≥ 3 days) are rough guesses (low confidence).

---

## 1. Context

The app is a React Native tablet study workspace. Its calculator panel is being rebuilt Photomath-style:

- A **MathLive editor** (in a WebView) produces **MathJSON**, one expression per editor row; a **native keypad** drives it; a **live preview** appears while typing; **Show Solution** displays the steps.
- A FastAPI **calc-service** imports StepSolver **as a library** behind a pool of warm worker processes. A Fastify proxy sits in front. The app never talks to the engine directly.
- The old SymPy engine and the Evaluate/Solve/Simplify/Differentiate/Integrate tabs are deleted. **The engine infers the operation from the problem.**
- **Engine steps are persisted** on-device so repeat views, history and simple step explanations never need an LLM.
- If the engine returns `status: "unsolved"`, the proxy asks a cheap cloud LLM for an answer and then **verifies it with the engine's verification** (item B9). Only `unsolved` triggers this; invalid input, limits and timeouts never do.

**Consumer rules the engine can rely on (the app is tolerant on purpose, because the fork keeps changing):**
- Unknown payload fields are ignored; unknown step `rule` ids render as a generic step; an unknown `status` is displayed like `unsolved` (without escalation).
- A keypad key is enabled **iff** `capabilities().features[<FeatureId>] === true`. False = greyed, inert "stub". The app never branches on engine version — only on `features` and `schema_version`.
- The app wraps the engine payload untouched in its own envelope and uses the name `origin` for "engine vs llm" because the engine payload already owns a field called `source`.

**App-side terms used below:** *calc-service* = the Python service that imports the engine; *worker pool* = long-lived processes that each call `warmup()` once and are killed/respawned on timeout; *golden cases* = a 54-case acceptance suite (Appendix B) with expected values computed independently in SymPy 1.14.

## 2. What the code review found (facts from reading the repo; probes used guessed ASCII syntax, so failures may be syntax, not gaps)

| Finding | Evidence | Confidence |
|---|---|---|
| Operation inference from MathJSON already exists | `mathjson.query_from_mathjson`: `Integrate`, `D`/`Derivative`, `Limit`, `Sum`, `Product`, `nsolve` heads; a `List` of `Equal` → system solve; a relation → solve or inequality; list-of-lists → matrix; anything else → simplify | High |
| Multi-unknown relations solve for **all** symbols | same function builds `SequenceExpression(items=symbols)` when >1 symbol | High |
| Isolated-runner limits are **ASCII-only** | `validate_solve_request(expression: str)` parses text; `_validate_ast/_validate_finite_range/_validate_matrix` are private and take a `Query` — a MathJSON path would bypass every limit | High |
| Default limits | `DEFAULT_ISOLATED_LIMITS`: request 4096 B, expression 2048 chars, 256 AST nodes, depth 32, 64 symbols, matrix 8×8, 64 steps, 8192 chars per rendered field, finite ranges 10 000 terms | High |
| `SolvePayload.formatted_ascii` is a worksheet, not a value | output looks like `Input: … / Step 1 … / Result: …`; `result_latex` is `str \| None` | High |
| Stable-ish error pieces exist | `ParseError`, `QueryError`, `BackendError`, `LimitError` (+ `LimitViolation` enum), `IsolatedErrorCode{invalid_request,input_limit,expression_limit,result_limit,solver_failed}` | High |
| A verifier exists | `sympy_verification.SympyVerifier.verify_result(query, backend_value) -> Verification{method, detail}`; `sympy_equivalence.expressions_equivalent` | High (usage semantics unverified) |
| Payloads are frozen `dataclass`es, not pydantic | `presentation.py`: `SolvePayload{status, source, formatted_ascii, result_latex, reason, steps}` + step/note/constraint payloads | High |
| Performance | import ≈ 0.82 s; warm solves 0.01–0.1 s on six sample queries | High (small sample) |
| Operations already in the enum | simplify, expand, factor, cancel, apart, solve, nsolve, solve_inequality, diff, integrate, contour_integrate, limit, series, sum, product, matrix, det, inverse, rank, rref, eigenvalues, dsolve, rsolve, laplace/fourier (+inverse), gcd, lcm, is_prime, prime_factors, binomial, permutations, combinations, numeric | High |
| Supported MathJSON function heads today | Sin Cos Tan Arcsin Arccos Arctan Sinh Cosh Tanh Arsinh Exp Ln Log Sqrt Root Abs Gamma (+ structural heads, constants Pi ExponentialE ImaginaryUnit Infinity) | High |
| Missing / suspicious (see Appendix C) | conjugate, sign, cot/sec/csc, acosh unsupported; `(2+I)*(3-I)` not reduced; `solve(2*x+3>7,x)` → "No solution"; `y'` unparsable; matrix product unsolved | Medium-low |

## 3. Contract the app expects (shapes; **field-level truth must be the engine's exported JSON Schema**, item B3)

- **Solve payload:** engine `SolvePayload` verbatim (+ B7 `reason_code`, B12 `result_ascii`/`result_kind`).
- **Preview payload:** `{status, result_latex, result_ascii, alternative_latex|null, reason|null, reason_code|null}`.
- **Capabilities:** `{schema_version, engine_version, limits{max_rows, request_bytes, expression_characters, ast_nodes, ast_depth, symbols, matrix_rows, matrix_columns, steps, …}, features{<FeatureId>: bool}}`.
- **Request:** `{rows: [MathJSON…], options: {domain?: "real"|"complex", variable?: string, angle_mode?: "rad"}}`.
- **Error codes owned by the service/app layer:** `invalid_input`, `limit_exceeded`, `timeout`, `internal_error`. Engine-level inability is a **status**, not an error: `status:"unsolved"` + `reason_code`.
- **Escalation rule:** only `payload.status === "unsolved"` may reach the LLM fallback.

## 4. Decisions needed (resolve early; each changes tests or the golden file)

| # | Decision | Recommendation |
|---|---|---|
| D1 | `trig` flag granularity — as written it means sin cos tan cot sec csc all pass; only 3 work today | Add one FeatureId `trig_reciprocal` (cot sec csc, arccot arcsec arccsc, coth sech csch) so sin/cos/tan keys aren't blocked. Requires a one-line change to the app's FeatureId list and key mapping |
| D2 | Status for infinite limits — golden `limit_02/03` expect `+∞/−∞` as `exact`, but the engine has `DivergentResult` with `DivergenceKind.POSITIVE_INFINITY` | Decide: one-sided infinite limit = exact `∞` result, or `divergent` + kind. Update the golden cases to match |
| D3 | `e` as letter vs constant (code maps `"e"` and `ExponentialE` to Euler's constant) | Keep `e` = Euler's constant; document it |
| D4 | `2+2=4` (equation with no variable) — currently an error "an equation must contain at least one variable" | Prefer a truth check result (true) over an error |
| D5 | Multi-unknown single equation (`x+y=5`) — currently solves for all symbols | Define the policy; honor `options.variable` |
| D6 | Angle mode — v1 supports only radians; `°` converts at parse time | Accept `angle_mode:"rad"` only; reject `"deg"` until designed |
| D7 | Verification semantics for `solve` — substitution proves soundness, not completeness | Return `None` + note unless completeness is provable (e.g. polynomial degree count) |
| D8 | Canonical home of `golden_cases.json` | The engine repo; the app copies it on every fork upgrade |
| D9 | `request_bytes` (4096) vs MathJSON size — MathJSON is bulkier than ASCII | Measure real MathJSON sizes; raise the limit or measure after normalisation |
| D10 | Undefined key semantics: `□V□`, `list` (`□,□,□`, `□,□,□…`), `sequence` (`aₙ`), `rad`, `percent`, mixed numbers | Define each, or leave as **permanent stubs** (flag stays false) |

---

## 5. Blocking integration work (B1–B13)

### B1 — Release and packaging (S)
**Problem.** The version is a literal `0.1.0`, there is no schema version, no changelog, and no guarantee the package installs cleanly from a git URL without the web extras. The app pins by tag and must know when the payload shape changed.
**Expected outcomes.**
- Version bumped (e.g. `0.2.0`); `stepsolver.__version__` read via `importlib.metadata` (single source of truth).
- `stepsolver.SCHEMA_VERSION` (int, starts at 1), exported in `__all__`. **Policy:** bump only on breaking shape changes (field removed/renamed/retyped/meaning changed); additive optional fields need only a changelog line.
- `CHANGELOG.md` with a "Contract changes" heading per release.
- `pip install "stepsolver @ git+https://github.com/Jayfraggs/stepsolver.git@<tag>"` works in a clean venv on the calc-service Python, without web extras; `py.typed` shipped; LICENSE + THIRD_PARTY_NOTICES retained.

### B2 — `capabilities()` (M)
**Problem.** The app cannot know which keypad keys the engine supports, so unsupported keys would produce confusing failures (or every key would have to be hardcoded as supported).
**Expected outcomes.**
- `stepsolver.capabilities()` returns a frozen dataclass/dict: `schema_version`, `engine_version`, `limits` (from `DEFAULT_ISOLATED_LIMITS` plus a new `max_rows`, suggested 8), `features` with **exactly** the FeatureIds in Appendix A.
- Flags live in a checked-in table (not computed at runtime). A CI test asserts: every FeatureId present; **every true flag has all its golden cases passing**; every false flag has ≥ 1 golden case (so stubs stay tested); optional strict mode flags a stale false that now passes.
- Decision D1 applied (`trig_reciprocal`).

### B3 — JSON Schema export (S–M)
**Problem.** The payloads are plain dataclasses with no machine-readable schema, so the app (TypeScript) and calc-service (Pydantic) would hand-copy shapes and drift.
**Expected outcomes.**
- `scripts/export_schemas.py` (dev-only `pydantic` via `TypeAdapter(...).json_schema()`; verify it copes with `slots`/`kw_only` dataclasses) writes deterministic files: `schema/solve_payload.schema.json`, `preview_payload.schema.json`, `capabilities.schema.json`, `request.schema.json` (+ error payload after B7). Sorted keys, trailing newline.
- CI regenerates and runs `git diff --exit-code schema/`.
- Every payload produced by the golden run validates against its schema (`jsonschema` in tests).
- Field docs: what `SolvePayload.source` means; when `result_latex` is null.

### B4 — `preview()` (M)
**Problem.** The calculator shows a live result while typing before the user asks for steps. There is no step-free entry point and no decimal "alternative form".
**Expected outcomes.**
- `preview(problem, *, domain=None, angle_mode=None) -> PreviewPayload` with `status, result_latex, result_ascii, alternative_latex|null, reason|null, reason_code|null`. No steps.
- **Measure before optimising:** first implement as full solve that drops steps; only thread a `with_steps=False` flag into the backend if p95 on the golden set exceeds **300 ms warm**. Record p50/p95 in the changelog.
- `alternative_latex`: 6 significant figures, trailing zeros stripped, only for a single scalar result that is non-integer/irrational (`sympy_numeric.py` exists); otherwise null.
- Invalid/incomplete input returns structured `invalid_input`, never an exception.
- Consistency test: `preview.result_latex == solve.result_latex` for every golden case.

### B5 — Multi-row problems (M)
**Problem.** The editor sends one MathJSON expression per row. A system must currently be a single `List` of `Equal`s, and there is no function-definition scope (`f(x)=x²` then `f(3)`).
**Expected outcomes.**
- `problem_from_rows(rows)`: 1 row → `query_from_mathjson`; ≥2 rows all `Equal` → wrapped as `["List", …]` system; definition rows (`Equal(f(args), body)` where `f` is not a built-in) are substituted into the final expression (reject shadowing built-ins and recursion); any other mix → `invalid_input` with the row index.
- Inequalities inside a system → `unsolved` with `reason_code: "unsupported_system_inequality"` (valid math, unsupported).
- `options.variable` overrides variable inference; D4/D5 policies implemented.
- The `Error` head MathLive emits maps to `invalid_input` with the row.
- Golden `system_01` and `function_def_01` pass, plus negative tests (empty row, mixed rows, definition cycle).

### B6 — MathJSON contract document + operation inference (M; two passes)
**Problem.** The app's editor emits MathJSON for ~40 keypad templates; nobody has written down which canonical MathJSON each one must produce, which heads the engine accepts, or how the operation is inferred. Which heads MathLive actually emits is only known after an app-side spike.
**Expected outcomes.**
- `docs/mathjson-contract.md` with: the inference table (from the code review: `Integrate`/`D`/`Derivative`/`Limit`/`Sum`/`Product`/`nsolve` → that operation; list of `Equal` → system; `Equal` → solve; other relation → inequality; list-of-lists → matrix; else simplify/evaluate), **one canonical MathJSON per keypad template** (Appendix A), and the supported-head table.
- **Pass 1 before the app's spike**; **pass 2 after** it, adding the heads MathLive really emits. Rule per mismatch: *semantic* difference → engine; *pure reshaping* (e.g. a `Matrix` wrapper → list of lists) → the app's adapter.
- Heads to add where the features are in scope: `Determinant`, `Inverse`, `Transpose`, `Conjugate`, `Sign`, the trig families, combinatorics (`Choose`, permutation/combination forms), degree/DMS markers.
- Unknown head → structured error **naming the head**.
- A test feeds every canonical form through `query_from_mathjson` and checks operation + result, so the doc cannot drift.

### B7 — Error taxonomy and the escalation signal (M)
**Problem.** Unsupported functions raise `QueryError`, bad syntax raises `ParseError`, limits raise `LimitError`, and the isolated runner has its own code enum. The app must distinguish "your input is wrong" (never escalate) from "valid but the engine can't" (escalate to an LLM).
**Expected outcomes.**
- Stable mapping, implemented without string-matching messages (add `UnsupportedError(QueryError)`):

| Engine event | Contract result |
|---|---|
| `ParseError`, bad MathJSON shape, `Error` head | `error.code = invalid_input` (+ row/path); **never escalated** |
| Unsupported function/head | `status: unsolved`, `reason_code: unsupported_function`; escalatable |
| Backend gave up / `BackendError` on valid input | `status: unsolved`, `reason_code: no_closed_form` or `backend_error` |
| `LimitError` (any category) | `error.code = limit_exceeded`; **never escalated** (cost-abuse guard) |
| Worker timeout | `error.code = timeout` (decided by the pool, not the engine) |

- Additive `reason_code: str | None` on the payload; `UnsolvedResult` carries a code.
- Check what currently falls into `IsolatedErrorCode.solver_failed`.
- One test per table row, plus a test that **no exception escapes** `solve_json`/`preview_json`.

### B8 — Worker-safe JSON API, MathJSON limits, warmup, memory (L)
**Problem.** The calc-service runs the engine in long-lived worker processes and needs JSON-in/JSON-out entry points. The existing isolation limits don't apply to MathJSON, so oversized or deeply nested MathJSON would bypass them. Nobody has measured cold-start or memory growth.
**Expected outcomes.**
- `solve_json(request: dict) -> dict` and `preview_json(...)`: parse request → `problem_from_rows` (B5) → **new public `validate_query(query, limits)`** wrapping the private AST/finite-range/matrix validators → `Solver().solve(query, domain=…)` → `solve_payload` → bounded trimming (64 steps, 8192-char fields via `bounded_solution`; a `ValidatedSolveRequest` can be built directly after validation) → dict including `schema_version`. Never raises (B7 mapping).
- `warmup()` imports all lazy SymPy paths and runs a few tiny solves (solve, diff, integrate); record cold-first-request vs warm.
- `scripts/mem_check.py`: golden set ×50 in one process, RSS logged; documented growth number; if it grows, a SymPy cache-clear hook and a recommendation for the pool to recycle workers after N jobs.
- Documented: the engine is **not thread-safe**; one request at a time per process. **No in-engine timeouts via `signal.alarm`** (unavailable on Windows; the pool kills processes instead) — entry points must be picklable and spawn-safe (`__main__` guard).
- Limits from D9 readable via `capabilities().limits`.
- Tests: golden set passes through `solve_json`; an oversized/too-deep MathJSON is rejected as `limit_exceeded`.

### B9 — `verify_candidate` (M) — needed before the LLM fallback is enabled
**Problem.** When the engine can't solve something, an LLM proposes an answer. Its self-reported confidence is worthless, so the answer must be checked by the engine before the user sees a "verified" badge.
**Expected outcomes.**
- `verify_candidate(problem, candidate, *, kind=None) -> {verified: True|False|None, method, detail}`. `candidate` is `{result_ascii}` in the engine's own ASCII syntax (do not rely on LaTeX parsing; I did not check whether the engine can parse LaTeX, and SymPy's LaTeX parser needs antlr4).
- Method per operation: **solve** → substitute back into the original equation (D7: soundness only; return `None` + note unless completeness is provable); **indefinite integral** → differentiate candidate and compare to the integrand; **definite integral** → numeric quadrature; **diff / evaluate / simplify** → `expressions_equivalent`, else numeric sampling at ≥5 points avoiding poles/branch cuts; **limit** → numeric approach from both sides; **sum** → compare with a finite sum when bounded; **ODE** → `checkodesol`; **matrix/det** → exact comparison.
- Never returns `True` on an exception or timeout (returns `None`). Tolerance: mp.dps = 30, relative 1e-9.
- Reuse `SympyVerifier`/`Verification`/`VerificationMethod` where possible (add a "numeric sampling" method).
- Tests: for every golden case a deliberately wrong candidate (value + 1, sign flip, missing root) must return `False`; equivalent forms (`(x-2)(x+2)` vs `x²-4`, antiderivative with different constant) must return `True`.

### B10 — Golden harness in CI (M–L)
**Problem.** There is no machine-checked definition of "this feature works", so capability flags would be guesses. The golden cases currently carry LaTeX rows only, and the engine cannot parse LaTeX.
**Expected outcomes.**
- Every golden case gets `mathjson_rows` (canonical MathJSON from the B6 doc — the doc's example table and the test inputs are the same artefact); the generator script is extended accordingly.
- `tests/golden/` parametrised from the JSON, skipping cases whose feature flag is false and implementing every `compare` mode: `equivalent`, `solution_set`, `relational`, `solution_map`, `antiderivative` (differentiate result, compare to integrand, ignore `+C`), `matrix`, `ode_*` (arbitrary constant name), `status_only`.
- Helper converting a payload to a SymPy object via `result_ascii` (B12).
- CI matrix Python 3.12/3.13/3.14 (SymPy wheels), ruff + mypy kept green, schema-drift check (B3), capability-honesty check (B2).
- The file's semantic notes (`-3^2 = -9`, mixed number `2 1/3 = 2+1/3`, `{}_5P_2 = nPr`) are decisions — change a case only deliberately. D2 resolved in the golden file.

### B11 — Angle semantics (S)
**Problem.** Trig behaviour with degrees is undefined: the keypad has `°`, `° ′`, `° ′ ″` and `rad` keys, and results differ by 57×.
**Expected outcomes.**
- Documented and tested: bare trig arguments are **radians**; `x°` → `x·π/180` at parse time (exact; `sin(30*pi/180) → 1/2` already works); DMS `a°b′c″` → `a + b/60 + c/3600` degrees; `rad` is a no-op unit marker; `options.angle_mode` accepts only `"rad"` in v1 (D6).
- Golden `degrees_01` and `dms_01` pass. How the marker is encoded in MathJSON is stated in the B6 doc.

### B12 — Clean result value field (S)
**Problem.** `formatted_ascii` is a multi-line worksheet and `result_latex` can be null, so there is no machine-readable bare result. Preview, the golden harness, the verifier and history display all need one.
**Expected outcomes.**
- Additive `result_ascii: str` (value only, engine ASCII syntax, round-trippable through `parse_expression`) on solve and preview payloads; when `result_latex` is null, a documented fallback.
- Optional `result_kind`: `scalar | solution_set | relation | matrix | sequence | none` so consumers can render and compare correctly.
- In the schema (B3); changelog entry (additive → no `SCHEMA_VERSION` bump).

### B13 — Known correctness issues found by probing (S–M; verify first)
**Problem.** Probes (Appendix C) suggest bugs that would show up as wrong answers in the calculator. Some may be my wrong syntax.
**Expected outcomes.**
- `(2+I)*(3-I)` → `7 + I` (currently `-(i ^ 2) + i + 6`: `i²` is not reduced).
- Inequality `2x+3>7` → `x > 2` (currently "No solution" through `solve(...>...)`; confirm whether `solve_inequality` is the intended entry point and that MathJSON inference reaches it).
- Matrix product returns a matrix (currently `unsolved`: "a sequence is only valid where an operation expects one").
- ODE notation either parses or is reported as `unsolved/unsupported` with a reason (currently a bare `ParseError` on `'`).
- Each becomes a permanent regression case in the golden file.

---

## 6. Feature work (F1–F16) — each flips a capability flag when its golden cases pass

*Probable-already-OK, verify only (flags may be set true once golden passes):* `arith fraction power root pi_e infinity abs factorial equation system log ln_exp` plus the supported subsets of trig/hyperbolic, `limit derivative integral integral_definite sum determinant combinatorics`.

### F1 — Trig families (`trig`, `trig_inverse`, `hyperbolic`, `hyperbolic_inverse`, proposed `trig_reciprocal`)
**Problem.** Only sin/cos/tan, asin/acos/atan, sinh/cosh/tanh and asinh exist. `cot`, `sec`, `acosh` raise `Unsupported function` (and by extension csc, arccot/arcsec/arccsc, coth/sech/csch, arcosh/artanh/arcoth/arsech/arcsch). The keypad's trig page shows all of them.
**Expected outcomes.** Functions, evaluation at exact special angles, simplification rules, derivative/integral rules, step rules with stable ids, MathJSON heads, LaTeX output; golden cases for each family; flags per D1.

### F2 — Degrees and DMS (`degrees`, `dms`)
**Problem.** See B11. No degree-aware parsing or display exists.
**Expected outcomes.** Parse `°`, `′`, `″` markers; exact results (`sin 30° = 1/2`); degree-valued answers displayed with `°` where the input was in degrees (decide); DMS conversion steps.

### F3 — Complex numbers (`complex`, `conjugate`)
**Problem.** Arithmetic leaves `i²` unreduced; `conjugate` is unsupported; modulus `|3+4i|` and division by a complex number are unverified.
**Expected outcomes.** Reduce powers of `i`; multiply/divide/add complex numbers to `a+bi`; conjugate; modulus; `z`-named variables remain symbols; steps explain each reduction.

### F4 — Sign (`sign`)
**Problem.** `sign` raises `Unsupported function`.
**Expected outcomes.** `sign(x)` for numbers (−1/0/1), symbolic handling with assumptions or an `unsolved` reason; derivative/limit behaviour defined or explicitly unsupported.

### F5 — Matrices and determinants (`matrix`, `determinant`)
**Problem.** `det` works from the DSL, but a matrix expression (add, subtract, scalar and matrix multiplication, transpose, inverse) is `unsolved`, and MathJSON has no `Matrix`/`Determinant` heads. Operations `inverse`, `rank`, `rref`, `eigenvalues` exist but aren't reachable from MathJSON.
**Expected outcomes.** MathJSON heads and inference; matrix arithmetic with steps; det/inverse/transpose/rank steps; limits (8×8) enforced by `validate_query`; non-square/singular inputs report `singular` or `invalid_input` appropriately.

### F6 — Combinatorics (`combinatorics`)
**Problem.** `binomial`, `permutations`, `combinations` work from the DSL, but there are no MathJSON heads or keypad-notation parsing for `nCr`, `nPr`, `\binom`, and the Photomath-style `□V□` key has no defined meaning.
**Expected outcomes.** Canonical MathJSON per form; steps showing the factorial expansion; D10 decision on `V` (define it or keep it a permanent stub).

### F7 — Function definitions and function-call templates (`function_def`)
**Problem.** The keypad has `f(x)`, `f(x,y)`, `□(□)`, `□(□,□)` keys; there is no definition scope or evaluation.
**Expected outcomes.** Per B5: definitions + evaluation, substitution steps, derivative/integral of a defined function where reasonable, clear errors for undefined functions.

### F8 — ODE notation (`ode`)
**Problem.** `y'`, `dy/dx`, `dx`, `dy` symbols are on the keypad; `y'=2*x` fails to parse and `Operation.DSOLVE` isn't reachable from MathJSON.
**Expected outcomes.** Parse derivative notation into `dsolve`; first-order separable/linear/exact steps at minimum; general solution with an arbitrary-constant naming convention (golden accepts any constant name); unsupported ODE classes → `unsolved` with a reason code.

### F9 — Subscripts, lists, sequences (`subscript`, `list`, `sequence`)
**Problem.** `x₁` as a symbol, `□,□,□` lists and `aₙ` sequence terms have no defined semantics in the engine.
**Expected outcomes.** Either define them (indexed symbols; list-taking operations such as gcd/lcm/mean; sequence terms with `rsolve`) or document them as **permanent stubs** (flag stays false).

### F10 — Percent (`percent`)
**Problem.** The `%` key exists; semantics of `10%`, `100 - 10%`, `50% of 80` aren't defined.
**Expected outcomes.** Documented rules (e.g. `x%` = `x/100`; additive context options if desired) with golden cases `percent_01`+.

### F11 — Mixed numbers (`mixed_number`)
**Problem.** `2 1/3` must mean `2 + 1/3`, not `2 × 1/3`; MathJSON for it is undefined.
**Expected outcomes.** Canonical MathJSON; conversion steps (mixed → improper); results optionally shown as mixed numbers; golden `mixed_01` passes.

### F12 — Inequalities (`inequality`)
**Problem.** `2x+3>7` produced "No solution" in the probe; `≥ ≤ <` and compound/absolute-value inequalities are unverified.
**Expected outcomes.** Correct interval/relational answers (`x > 2`) with steps incl. sign-flip on negative multiplication; interval notation output; golden `inequality_01`+ passes.

### F13 — Derivative variants (`derivative`, `derivative_var`, `derivative_nth`)
**Problem.** The keypad offers `d/dx`, `d/d□`, `dⁿ/d□ⁿ`; only the `D`/`Derivative` heads exist, and partial/nth/variable-slot forms need verification.
**Expected outcomes.** Canonical MathJSON per form; nth-derivative and arbitrary-variable differentiation with steps; partial derivatives defined or declared unsupported.

### F14 — Limits (`limit`, `limit_one_sided`, `infinity`)
**Problem.** One-sided limits and limits at ±∞ need verified encodings; D2 (how infinite results are statused) is open.
**Expected outcomes.** Canonical MathJSON incl. side marker; limits at infinity; L'Hôpital/standard-limit steps; D2 reflected in golden `limit_02/03`.

### F15 — Sums and products (`sum`)
**Problem.** Finite sums work (`sum(n,n,1,10) → 55`); closed forms for symbolic bounds, infinite series and the 10 000-term cap behaviour need definition.
**Expected outcomes.** Finite numeric and symbolic-bound sums with steps; infinite series convergence status (`divergent` vs value); cap violation → `limit_exceeded`.

### F16 — Integrals including improper (`integral`, `integral_definite`)
**Problem.** Indefinite/definite integrals work in the samples; improper integrals (`∫₀^∞ 1/x dx`) must report `divergent` and substitution/parts steps must remain stable.
**Expected outcomes.** Golden `integral_*` and `status_divergent_01` pass; step rule ids stable and documented.

---

## 7. Checklist for every new V2 feature (so the app lights up automatically)

1. **FeatureId** added to the shared list (Appendix A) — tell the app team if it's a new id.
2. **Canonical MathJSON** documented in `docs/mathjson-contract.md` (+ inference rule).
3. **Golden cases** added (with `mathjson_rows`, expected value computed independently of the engine, correct `compare` mode, `expect_status`).
4. **Steps**: stable `rule` ids, `explanation_parts` (text vs latex), before/after LaTeX, notes/constraints where applicable.
5. **Verification** path (B9) for the operation, with wrong-candidate tests.
6. **Limits** considered (`validate_query`), `reason_code`s defined, no exception escapes `solve_json`.
7. **Capability flag** flipped only when all golden cases for the feature pass in CI.
8. **Schema**: re-export (B3); bump `SCHEMA_VERSION` only if a shape broke; changelog "Contract changes" entry.
9. **Tag a release**; the app bumps its pin per its runbook (copy schemas, regenerate types, run golden tests).
10. If the feature needs a keypad key or template, say so — the app adds it to its key registry, gated by the flag.

## 8. Sequencing

**Critical path:** B1 → B3 → B6 (pass 1) → B5 / B7 / B8 → B10 → flags honest.
- **M1:** B1, B3 skeleton, CI skeleton, B2 with all flags false, D1–D10 decided.
- **M2:** B6 pass 1, B5, B8 core (`solve_json`, `validate_query`), B7, B12.
- **M3:** B4, B10 (with `mathjson_rows`), B13 fixes, flip flags truthfully.
- **M4:** B11, B8 warmup + memory check, B6 pass 2 (after the app's MathLive spike).
- **M5:** B9 (required before the app enables the LLM fallback).
- **F1–F16** any time after M3; each is independent and flag-gated.

## 9. Ready-to-integrate checklist
- [ ] Tag installs by git URL in a clean venv (Python 3.12–3.14, SymPy ≥ 1.14)
- [ ] `capabilities()` honest and enforced by test; D1 applied
- [ ] Schema files committed and drift-checked; payloads validate
- [ ] `preview()` exists; p50/p95 recorded; `result_ascii` present
- [ ] `docs/mathjson-contract.md` covers every template in Appendix A
- [ ] Structured errors (`invalid_input` vs `unsolved` + `reason_code`)
- [ ] `solve_json` / `preview_json` / `warmup()` / `validate_query`; memory check documented
- [ ] Golden harness green for every true flag; D2 resolved in the golden file
- [ ] `verify_candidate` with adversarial tests (before the LLM fallback)

---

## Appendix A — FeatureIds and keypad mapping

**FeatureIds (canonical):**
Core: `arith fraction mixed_number power root percent pi_e infinity abs factorial inequality equation system`
Functions: `log ln_exp trig trig_inverse hyperbolic hyperbolic_inverse degrees dms function_def sign list subscript sequence`
Calculus: `limit limit_one_sided derivative derivative_var derivative_nth integral integral_definite sum ode`
Discrete/complex/linear: `combinatorics complex conjugate matrix determinant`
**Proposed addition (D1):** `trig_reciprocal`.

**Keypad key → FeatureId** (a key is enabled iff its flag is true; `null` = always enabled):
- `paren`, `var_x` → null · `gt` (> ≥ < ≤) → inequality · `fraction` → fraction (alt mixed number → mixed_number) · `sqrt`/∛/nth → root · `square`/cube/power → power · `pi` (π, π/2, π/3) → pi_e · `percent` → percent · digits/`.`/operators → arith · `=` → equation · ↵ (≥2 rows) → system
- `abs` → abs · `f(x)`, `f(x,y)`, `□(□)`, `□(□,□)` → function_def · `log10`, `log2`, `log□` → log · `e`, `exp`, `ln` → ln_exp · `i`, `z` → complex · `z̄` → conjugate · `matrix` → matrix · `det` → determinant · `□C□`, `□P□`, `binomial`, `□V□` → combinatorics (V is a permanent stub until defined) · `sign` → sign · `!` → factorial · `□,□,□`, `□,□,□…` → list · subscript box → subscript · `aₙ` → sequence
- trig: sin cos tan → trig · cot sec csc (+ arc*, hyperbolic reciprocals) → trig_reciprocal (D1) · arcsin arccos arctan → trig_inverse · sinh cosh tanh → hyperbolic · arsinh arcosh artanh → hyperbolic_inverse · `□°` → degrees · `□°□′`, `□°□′□″` → dms · `rad` → degrees
- calculus: `lim` → limit · `lim+`, `lim−` → limit_one_sided · `∞` → infinity · `d/dx` → derivative · `d/d□` → derivative_var · `dⁿ/d□ⁿ` → derivative_nth · `∫□dx`, `∫□d□` → integral · `∫` with bounds → integral_definite · `Σ` → sum · `dy/dx`, `dx`, `dy`, `y′` → ode

## Appendix B — Golden cases (54 cases, expectations computed independently with SymPy 1.14.0)
`feature` = FeatureId (skip the case when its flag is false). Compare modes: `equivalent` (simplify(a−b)=0), `solution_set`, `relational`, `solution_map`, `antiderivative` (differentiate the result, compare to the integrand; ignore `+C`), `matrix`, `ode_*` (any constant name), `status_only`. Inputs are LaTeX as typed in the editor; the engine side needs `mathjson_rows` (B10).

| id | feature | LaTeX rows | op | expected | compare | status |
|---|---|---|---|---|---|---|
| `arith_01` | arith | `12+7\cdot3` | evaluate | `33` | equivalent | exact |
| `percent_01` | percent | `100-(10\%\cdot100)` | evaluate | `90` | equivalent | exact |
| `fraction_01` | fraction | `\frac{3}{4}+\frac{1}{6}` | evaluate | `11/12` | equivalent | exact |
| `mixed_01` | mixed_number | `2\frac{1}{3}+1\frac{1}{2}` | evaluate | `23/6` | equivalent | exact |
| `power_01` | power | `(-3)^2` | evaluate | `9` | equivalent | exact |
| `power_02` | power | `-3^2` | evaluate | `-9` | equivalent | exact |
| `power_03` | power | `2^{10}` | evaluate | `1024` | equivalent | exact |
| `root_01` | root | `\sqrt{50}` | evaluate | `5*sqrt(2)` | equivalent | exact |
| `root_02` | root | `\sqrt[3]{27}` | evaluate | `3` | equivalent | exact |
| `constants_01` | pi_e | `2\pi` | evaluate | `2*pi` | equivalent | exact |
| `abs_01` | abs | `\|{-7}\|+\|3-9\|` | evaluate | `13` | equivalent | exact |
| `factorial_01` | factorial | `5!` | evaluate | `120` | equivalent | exact |
| `equation_01` | equation | `2x+3=11` | solve | `["4"]` | solution_set | exact |
| `equation_02` | equation | `x^2-4=0` | solve | `["-2", "2"]` | solution_set | exact |
| `inequality_01` | inequality | `2x+3>7` | solve_inequality | `(2 < x) & (x < oo)` | relational | exact |
| `system_01` | system | `x+y=5 ⏎ x-y=1` | solve_system | `{"x": "3", "y": "2"}` | solution_map | exact |
| `log_01` | log | `\log_{2}(8)` | evaluate | `3` | equivalent | exact |
| `log_02` | log | `\log_{10}(1000)` | evaluate | `3` | equivalent | exact |
| `log_03` | log | `\log_{3}(81)` | evaluate | `4` | equivalent | exact |
| `ln_exp_01` | ln_exp | `\ln(e^{3})` | evaluate | `3` | equivalent | exact |
| `ln_exp_02` | ln_exp | `\exp(0)` | evaluate | `1` | equivalent | exact |
| `trig_01` | trig | `\sin(\pi/6)` | evaluate | `1/2` | equivalent | exact |
| `trig_02` | trig | `\cos(0)` | evaluate | `1` | equivalent | exact |
| `trig_inv_01` | trig_inverse | `\arcsin(1)` | evaluate | `pi/2` | equivalent | exact |
| `hyper_01` | hyperbolic | `\sinh(0)` | evaluate | `0` | equivalent | exact |
| `hyper_inv_01` | hyperbolic_inverse | `\operatorname{arsinh}(0)` | evaluate | `0` | equivalent | exact |
| `degrees_01` | degrees | `\sin(30^\circ)` | evaluate | `1/2` | equivalent | exact |
| `dms_01` | dms | `\sin(30^\circ0'0'')` | evaluate | `1/2` | equivalent | exact |
| `function_def_01` | function_def | `f(x)=x^2 ⏎ f(3)` | evaluate | `9` | equivalent | exact |
| `sign_01` | sign | `\operatorname{sign}(-5)` | evaluate | `-1` | equivalent | exact |
| `subscript_01` | subscript | `x_1+x_1` | simplify | `2*x_1` | equivalent | exact |
| `limit_01` | limit | `\lim_{x\to0}\frac{\sin 3x}{x}` | limit | `3` | equivalent | exact |
| `limit_02` | limit_one_sided | `\lim_{x\to0^{+}}\frac{1}{x}` | limit | `oo` | equivalent | exact |
| `limit_03` | limit_one_sided | `\lim_{x\to0^{-}}\frac{1}{x}` | limit | `-oo` | equivalent | exact |
| `infinity_01` | infinity | `\lim_{x\to\infty}\frac{1}{x}` | limit | `0` | equivalent | exact |
| `deriv_01` | derivative | `\frac{d}{dx}\left(x^{2}\sin x\right)` | differentiate | `x**2*cos(x) + 2*x*sin(x)` | equivalent | exact |
| `deriv_02` | derivative_var | `\frac{d}{dt}\left(t^{3}\right)` | differentiate | `3*t**2` | equivalent | exact |
| `deriv_03` | derivative_nth | `\frac{d^{2}}{dx^{2}}\left(x^{4}\right)` | differentiate | `12*x**2` | equivalent | exact |
| `integral_01` | integral | `\int x e^{x}\,dx` | integrate | `x*exp(x)` | antiderivative | exact |
| `integral_02` | integral_definite | `\int_{0}^{\pi}\sin^{2}x\,dx` | integrate | `pi/2` | equivalent | exact |
| `sum_01` | sum | `\sum_{n=1}^{10} n` | sum | `55` | equivalent | exact |
| `sum_02` | sum | `\sum_{k=0}^{4} 2^{k}` | sum | `31` | equivalent | exact |
| `ode_01` | ode | `\frac{dy}{dx}=2x` | ode | `x**2` | ode_particular_plus_const | exact |
| `ode_02` | ode | `y'=y` | ode | `exp(x)` | ode_homogeneous_const_multiple | exact |
| `comb_01` | combinatorics | `\binom{5}{2}` | evaluate | `10` | equivalent | exact |
| `comb_02` | combinatorics | `{}_{5}C_{2}` | evaluate | `10` | equivalent | exact |
| `comb_03` | combinatorics | `{}_{5}P_{2}` | evaluate | `20` | equivalent | exact |
| `complex_01` | complex | `(2+i)(3-i)` | evaluate | `7 + I` | equivalent | exact |
| `complex_02` | conjugate | `\overline{3+4i}` | evaluate | `3 - 4*I` | equivalent | exact |
| `complex_03` | complex | `\|3+4i\|` | evaluate | `5` | equivalent | exact |
| `matrix_01` | matrix | `\begin{bmatrix}1&2\\3&4\end{bmatrix}\cdot\begin{bmatrix}0&1\\1&0\end{bmatrix}` | evaluate | `[[2, 1], [4, 3]]` | matrix | exact |
| `determinant_01` | determinant | `\det\begin{bmatrix}1&2\\3&4\end{bmatrix}` | evaluate | `-2` | equivalent | exact |
| `status_undefined_01` | arith | `\frac{1}{0}` | evaluate | `—` | status_only | undefined |
| `status_divergent_01` | integral_definite | `\int_{0}^{\infty}\frac{1}{x}\,dx` | integrate | `—` | status_only | divergent |

Notes: `-3^2 = -9` (unary minus binds looser than power); `2\frac{1}{3}` = 2 + 1/3; bare trig arguments are radians, a degree mark converts; `{}_5C_2` assumes C = nCr and `{}_5P_2` assumes P = nPr; `limit_02/03` expect `±∞` as `exact` pending decision D2.

## Appendix C — Probe log (guessed ASCII syntax; run on v0.1.0, Python 3.12)

| Query | Result |
|---|---|
| `matrix([[1,2],[3,4]])*matrix([[0,1],[1,0]])` | `unsolved` — "a sequence is only valid where an operation expects one" |
| `det([[1,2],[3,4]])`, `det(matrix([[1,2],[3,4]]))` | exact, `-2` |
| `conjugate(3+4*I)` | `QueryError: Unsupported function: conjugate` |
| `(2+I)*(3-I)` | exact, `-(i ^ 2) + i + 6` (**not reduced**) |
| `binomial(5,2)`, `combinations(5,2)`, `permutations(5,2)` | exact, `10`, `10`, `20` |
| `sign(-5)` | `QueryError: Unsupported function: sign` |
| `sum(n,n,1,10)` | exact, `55` |
| `dsolve(y'=2*x)` | `ParseError: unexpected character "'" at position 8` |
| `abs(-7)`, `5!` | exact, `7`, `120` |
| `solve(2*x+3>7,x)` | exact, **"No solution"** (expected `x > 2`) |
| `solve([x+y=5,x-y=1],[x,y])` | exact, `[{x: 3, y: 2}]` |
| `1/0` | `undefined` |
| `limit(1/x,x,0)` | `divergent` (two-sided: correct) |
| `sin(30*pi/180)` | exact, `1/2` |
| `cot(pi/4)`, `sec(0)`, `acosh(1)` | `QueryError: Unsupported function` |
| Timing | import ≈ 0.82 s; six warm solves 0.01–0.1 s (`solve`, `diff`, `integrate`, `simplify`, `limit`, definite integral) |
