# Prompt 08 — Native Identity, `nsolve`, and ODE (`dsolve`) Support

Work directly in the existing StepSolver fork at revision `25b6f49c` (or the current checked-out branch). Inspect the parser, operation enum/registry, function allow-list, value/result types, worker adapter, and serialization before coding. Implement native support and regression tests; do not solve this by adding hard-coded benchmark overrides.

## Mission

Close three capability gaps: equations that are identities over a domain, numerical root solving via `nsolve`, and ordinary differential equations via `dsolve`. The operations must work through the normal parser and worker path without per-case `adapter_inputs` overrides.

## A. Identity equations and universal solution sets — C10, C14, L08

StepSolver detects identities such as `2*x + 1 = 2*x + 1` and `(x + 1)^2 = x^2 + 2*x + 1`, but reportedly returns `UnsolvedResult` because the value model cannot represent “all values in the domain.”

- Add a suitable structured representation such as `AllRealValue` / `UniversalSetValue(domain="Reals")`, or use the repository's canonical equivalent if one already exists.
- Ensure the serializer/worker canonicalizer emits the agreed form, such as `{"kind":"all","domain":"Reals"}`, and the judge/consumer accepts it.
- Distinguish an identity from a contradiction and from an equation with a finite set of solutions.
- Preserve input-domain restrictions. For `1/(x - 1) = 1/(x - 1)`, return all real numbers except `x = 1`, not all reals without qualification.
- Support universal solution sets for the relevant equation domains without incorrectly treating all complex solutions as all real solutions.
- Add tests for identity, identity with a denominator exclusion, contradiction, and finite solution sets; validate both structured values and serialized canonical forms.

## B. Native `nsolve(lhs = rhs, x[, guess])` — K03, K08, K09, K10, K11

The benchmark dispatches `nsolve(eq, x, guess)` when a guess exists, but StepSolver reportedly rejects it as an unknown function.

- Register `nsolve` in the native operation registry/enum and parser allow-list. Accept the intended two- or three-argument forms, validating that the equation, target variable, and optional initial guess are well-formed.
- Solve `lhs = rhs` by finding a root of `lhs - rhs` using `sympy.nsolve` (aim for 30-digit precision where the public result format supports it; use the installed SymPy API correctly). A fallback such as `mpmath.findroot` is optional and must preserve error handling and precision semantics.
- Do not promise all roots from a local numerical solve: the supplied initial guess and convergence basin matter. Return a structured numerical answer with precision/status metadata consistent with existing result types.
- Emit 2–3 real numerical-method steps: define `f(x) = lhs - rhs`, compute `f'(x)` when appropriate, and explain the initial guess and iterative convergence. Newton–Raphson may be shown only when it accurately describes the method used; otherwise describe the actual numerical method without falsely claiming Newton iterations.
- Handle no guess, malformed guesses, non-convergence, unsupported variable forms, and roots where the derivative is zero or the method needs special care.
- Add unit and worker-level regression tests for K03 (`cos(x)=x`), K08 (`x^3 - 2*x - 5 = 0`), K09 (`exp(-x)=x`), K10 (`sin(x)=1/2` with a suitable guess), and K11 (`ln(x)=1`), plus failure/edge tests. Assert numerical tolerance and derivation quality rather than string equality alone.

## C. Native ODE parsing and `dsolve` worker mapping — J05, J06, J01, J02, U01–U07

The worker's `_build(case)` reportedly has no general `op == "dsolve"` branch, so some cases work only through hardcoded `adapter_inputs` overrides.

- Add a general `dsolve` branch that constructs the normal query from the benchmark problem metadata (ODE, function/dependent variable, and independent variable). Adapt the exact names to the repository's actual schema; do not copy a snippet blindly if the schema differs.
- Teach the parser/normalizer to handle the standard SymPy derivative forms used for ODEs, including `Derivative(y(x), x)` and `Derivative(y(x), (x, 2))`, alongside supported `diff(y(x), x)` syntax.
- Register/route `dsolve` as a native supported operation and serialize its solution using existing structured equation/ODE result types.
- Preserve integration constants, dependent/independent-variable relationships, and any initial/boundary conditions supplied by the input. Do not silently drop conditions or invent them.
- Remove the need for per-case `adapter_inputs` overrides where the general adapter can express the case. Do not remove unrelated overrides without proving they're unnecessary.
- Add tests for `y' + 2*y = 0` (J05), `y'' - 3*y' + 2*y = 0` (J06), first- and second-order equations, symbolic derivative parsing, conditions when supported, and malformed ODEs.

## Integration rules

- Use the existing dispatch, parser, error types, result/value models, and worker protocol.
- Keep `ParseError`/`StepSolverError` behavior consistent with the repository's public contract; do not convert genuine parse failures into fake mathematical answers.
- No production code may branch on benchmark case IDs.
- Add tests at the library layer and through `stepsolver_worker.py` so parser/operation support is proven end-to-end.

## Acceptance gate

- C10, C14, and L08 represent identity solution sets correctly, retaining exclusions.
- K03/K08/K09/K10/K11 dispatch to native `nsolve`, return verified numerical roots within tolerance, and include truthful numerical-method steps.
- J05/J06 and the existing J/U ODE cases pass through general `dsolve` query construction without case-specific input overrides where not required.
- All new and existing relevant tests pass. Report remaining unsupported forms and exact verification performed.
