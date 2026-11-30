# Solution-set model

Every exact solve result carries its existing `MathValue` and an optional typed `solution_set` overlay.

## Variants

- `FiniteSolutionSet`: finite exact or approximate values, including systems as mappings.
- `IntervalSolutionSet`: real interval unions.
- `EmptySolutionSet`: contradiction or no solutions in the requested domain.
- `UniversalSolutionSet`: an identity, with explicit excluded denominator points.
- `ParametricSolutionSet`: dependent systems or parameter/case families.
- `ComplexSolutionSet`: complex values in the complex domain.
- `CompoundSolutionSet`: and/or or other composed solution sets.

## Domain and exclusions

Each variant carries the effective `SolutionDomain`. Universal and rational results must preserve every original denominator restriction. A real-domain identity with a hole is therefore “all real values except x = 1,” never bare “all real numbers.”

## Compatibility

`solution_set` is an overlay: existing `value`, `steps`, formatting, serialization, and `SolveResult` status semantics remain unchanged.
