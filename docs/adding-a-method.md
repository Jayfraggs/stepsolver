# Adding a derivation method

A method is an independently verified route to a result. Methods wrap existing derivation code instead of duplicating the solver.

## Protocol

A method provides:

- A stable `id` and learner-facing `title`
- `applies(query, ctx) -> Applicability(yes, reason)`
- `derive(query, ctx) -> Derivation(result, steps)`

`Applicability` must reject methods that do not genuinely apply. For example, factoring is not applicable to a quadratic without linear rational factors.

## Implementation

Add a method class in `stepsolver/methods.py`, then register it in `MethodRegistry.with_defaults()` in the preferred classroom order.

The method must:

1. Validate the exact query family and domain.
2. Reuse an existing derivation or backend route.
3. Return substantive `SolutionStep` objects for exact methods.
4. Label numerical routes explicitly as approximate and include guess/tolerance/iteration data.
5. Produce the same final answer as every other applicable method.

## Cross-validation

Use `registry.cross_validate(query)` in tests and optionally at runtime. If applicable methods produce different final answers, raise an internal-consistency error rather than silently selecting one.

## Worked quadratic example

```python
class QuadraticFormulaMethod:
    id = "quadratic-formula"
    title = "Quadratic formula"

    def applies(self, query, ctx):
        # Confirm the solve target and quadratic degree.
        return Applicability(yes=True, reason="A quadratic formula applies.")

    def derive(self, query, ctx):
        result = SympyBackend().solve(query)
        return Derivation(method_id=self.id, result=result, steps=result.steps)
```
