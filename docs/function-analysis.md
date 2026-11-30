# Function analysis

Use `Solver.analyze_function(expr)` to produce typed `Finding` values grouped in `FunctionAnalysis`.

## Finding statuses

- `exact`: verified by exact symbolic analysis
- `approximate`: numerical and explicitly labelled approximate
- `unresolved`: symbolic or numerical analysis could not establish the value
- `not_applicable`: the finding does not apply to this function or domain

Findings carry an `analysis_ref` for graph or UI links. Never treat `unresolved` as a computed answer.

## Public operations

- `evaluate_function(expression, point)` evaluates exact or approximate points
- `compose_functions(outer, inner)` computes `outer(inner(x))`
- `inverse_function(expression)` returns an exact inverse only when SymPy identifies a single branch; otherwise it returns an unresolved finding

## CLI

```text
stepsolver analyze "x^2-4"
```

The analyze command prints each finding kind, status, and value.
