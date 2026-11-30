# Part 02 — Core model: options, outcomes, steps, verification, limits

**Goal:** the shared foundation every later part builds on.
**Depends on:** 01.

**Adopting existing code:** the repo already has `SolutionStep`, `StepNote`, `StepConstraint`, `Verification`,
`ExactResult`, `NumericResult`, `UnsolvedResult`, `DivergentResult`, `UndefinedResult`, `SingularMatrixResult`,
`NoSolutionValue`, `UniversalSolutionValue`, `SolutionDomain`, `SolvePayload`, the isolated runner and
`sympy_verification.py`/`sympy_equivalence.py`. Audit them first and **extend** rather than replace: map each
requirement below to what exists, add only what is missing, keep public names working, and record the mapping
in `docs/decisions/`.

## Build
1. **`SolveOptions`** (frozen dataclass): `mode` (`FULL` | `RESULT_ONLY`, Part 03), `domain` (reuse
   `SolutionDomain`: real | complex; default behaviour per Part 07), `variable` (optional override of variable
   inference), `angle_mode` (`RADIANS` | `DEGREES` | `GRADIANS`), `precision`, `time_budget_ms`,
   `include_alternatives`, `include_graph`, `include_scenes`.
2. **Outcome model = the existing statuses plus `reason_code`.** Do not invent a parallel status set. Keep `exact`,
   `unsolved`, `undefined`, `divergent`, ... exactly as `presentation.py` emits them (confirm and document the
   list). Add an optional `reason_code: str | None` to payloads and a code to `UnsolvedResult`. Mapping
   (implement without string-matching messages; add `UnsupportedError(QueryError)`):

   | Engine event | Result |
   |---|---|
   | `ParseError`, malformed input | structured error `invalid_input` (+ position/path) |
   | Unsupported function/operation | `status: unsolved`, `reason_code: unsupported_function` (names it) |
   | Backend gave up / `BackendError` on valid input | `status: unsolved`, `reason_code: no_closed_form` or `backend_error` |
   | `LimitError` (any category) | structured error `limit_exceeded` |
   | Time budget exceeded | structured error `timeout` |

   "No solution", "all values in the domain", "undefined" and "divergent" are real results with their own
   statuses/values, never `unsolved`. `unsolved` means exactly: valid input the engine cannot do.
3. **Explanation completeness** (additive optional field): `complete`, `partial`, `answer_only`, `not_requested`.
   Answer correctness and explanation completeness are tracked separately; never fabricate steps.
4. **Step model:** extend the existing step types: stable dotted `rule` ids (e.g. `equation.linear.isolate_variable`)
   documented in `docs/rule-ids.md` and protected by a test (renames need a changelog entry), `explanation_parts`
   (text vs math), before/after, notes, `introduced_constraints`, `Verification`. Steps never hold SymPy objects.
5. **`DomainContext`:** accumulates restrictions (denominator != 0, radicand >= 0, log argument > 0, tan poles)
   and carries them to the final result even if a later step cancels the factor.
6. **Verification framework:** extend `sympy_verification.py`: `verify_step(before, after, relation)` with
   `equivalent`, `implies` (declared non-equivalent, e.g. squaring) and a new `numeric_sampling` method (seeded,
   avoids poles and branch cuts, mp.dps 30, relative tolerance 1e-9). `verify_final(query, result)` checks by
   substitution, independent method or high-precision numerics; failure downgrades the result and raises an
   internal-consistency finding that tests treat as failure.
7. **Limits and time budget.** Deterministic caps (iteration counts, sampling points, term counts, node counts)
   raise `LimitError`. A cooperative deadline object is threaded through derivations for `time_budget_ms`; optional
   subprocess isolation with CPU/memory limits reuses the isolated runner. **No `signal.alarm`** (not portable).
   Entry points are picklable and spawn-safe; document that the engine is not thread-safe.
8. **Rule lint:** a test fails if an exact result contains a step whose rule id is in the banned opaque list
   (`simplify`, `compute_exact_result`, `collect`) or if explanation parts contain raw ASCII math.

## Tests
- Property tests: random equivalent/non-equivalent step pairs verify correctly; squaring accepted only as `implies`.
- Domain context keeps `x != 1` after cancelling `(x-1)`.
- One test per mapping row; a test that no exception escapes the public entry points.
- Time budget fires on a deliberately slow dummy derivation. Serialization round trip with no SymPy types.

## Acceptance
Later parts import these types without modification; `docs/capability-matrix.md` documents the vocabulary.
