# 0002. Error and Result Contract

- Status: Accepted
- Date: 2026-12-03

## Context

Prior versions of StepSolver raised `QueryError` or raw Python exceptions mid-evaluation for several non-syntax inputs—such as calling an unrecognized function name (`frobnicate(x)`), passing invalid arity or non-matrix arguments, or hitting parser recursion limits on oversized inputs—making interactive UIs, isolated runners, and automated benchmark harnesses treat mathematical/unsupported failures inconsistently with structured `SolveResult` outcomes.

At the same time, genuine syntactic or malformed-request bugs by the caller (empty queries, unbalanced parentheses, non-existent solve targets like `solve(x + 1 = 0, z)`, invalid `domain` flags, or bad MathJSON envelopes) must remain explicit `ParseError` or `QueryError` exceptions at the API boundary so programming bugs fail loudly rather than impersonating unsolvable math.

## Decision

1. **`ParseError` (syntax errors at parse time):**
   Raised exclusively by the parser/tokenizer on syntactically invalid text (empty input, unbalanced delimiters, unexpected tokens), carrying a character `position` when available. `Solver.solve`, `Solver.preview`, and `Solver.explain` let `ParseError` propagate to API callers; the CLI translates it to a JSON `error_payload(code="parse_error", message=..., position=...)`.

2. **`QueryError` (caller contract errors):**
   Raised before symbolic execution for caller API misuse: missing solve target variables (`solve(x + 1 = 0, z)`), conflicting or invalid `domain` options, invalid MathJSON schemas, or bad arguments to standalone convenience helpers (`nsolve` options, `convert` unit names, `polynomial_divide` inputs, etc.).

3. **Structured `SolveResult` (`ReasonCode` on `UnsolvedResult` / `UndefinedResult`):**
   Once a syntactically valid query reaches `SympyBackend.solve` (or triggers direct input length/nesting guardrails in `Solver`), unrecognized function names (`unsupported_function`, with closest-match suggestions pointing to `docs/capability-matrix.md`), bad call arity/types (`unsupported_argument`, `invalid_arity`, `invalid_matrix`, `non_square_matrix`), unsupported operations (`unsupported_operation`), size/depth cap hits (`limit_exceeded`, > 8,192 chars or nesting depth > 200), domain/sign undecidability (`domain_undecidable`, `sign_undecidable`, `zero_undecidable`), verification failures (`verification_failed`), non-closed-form results (`no_closed_form`), and internal backend failures (`backend_error`) always return a typed `UnsolvedResult` or `UndefinedResult` (`division_by_zero`, `domain_violation`, `pole`, `indeterminate`) with a `ReasonCode` (`StrEnum`) value rather than raising an unhandled exception.

4. **Serialization & UI Contract:**
   - `SolvePayload` exposes `reason_code` and nullable `subexpression` alongside `status` (`"undefined"`, `"unsolved"`, etc.).
   - `error_payload` includes an optional nullable `position` field (`int | None`) for parser offset highlighting.
   - `IsolatedFailure.as_dict()` preserves its compact `{"ok": False, "error": {"code": ..., "message": ...}}` wire contract.

## Consequences

- Downstream callers (`solve`, `preview`, `explain`, CLI, and isolated subprocess runners) inspect `ParseError`/`QueryError` for invalid inputs/caller contracts and inspect `SolveResult` + `ReasonCode` for all mathematical, domain, complexity, or capability limits.
- Any newly added backend operation or precheck MUST catch internal conversion/arity errors inside the backend execution boundary and map them to an explicit `ReasonCode` member.
