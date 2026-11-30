# Part 25 — Visual learning scenes (data-only)

**Goal:** deterministic scene descriptors for fraction visuals, algebra tiles, equation balance and animated
steps. The engine emits **data**; a UI draws it.
**Depends on:** 04, 09, 15, 18.

## Scene types (versioned JSON)
- `FractionBarScene`: equivalent fractions, common denominators, add/subtract/multiply/divide, fraction-to-decimal
  on a number line.
- `AlgebraTilesScene`: unit, x and x² tiles (positive/negative); factoring as a rectangle/area model; completing
  the square layout. **Consistency check:** the tile counts must symbolically equal the polynomial.
- `EquationBalanceScene`: balance-scale state per step ("add 3 to both sides").
- `GraphTransformationScene`: keyframes from Part 15 parameter sets (shift, stretch, reflect).
- `GeometryConstructionScene`: ordered construction steps from Part 18.
- `NumberLineScene` for comparisons, intervals and inequalities.
- `StepAnimation`: a keyframe timeline derived **1:1 from solution steps**. Each keyframe references the step
  number and rule id. Animations never exist independently of the derivation. A static end-state frame per step is
  always provided for reduced-motion UIs.

## Rules
- Scenes are generated only when `include_scenes` is set; never in result-only unless requested.
- No colours or pixel sizes: semantic roles (`positive`, `negative`, `highlight`) plus relative geometry.
- Unsupported steps produce no animation rather than a misleading one.
- Reference SVG snapshot exporter per scene type for tests.

## Tests
Scene validity (schema), tile-polynomial consistency, fraction-area exactness, keyframe-to-step reference
integrity, snapshot tests, determinism (same input -> byte-identical JSON).

## Acceptance
`docs/scene-format.md` documents every scene and field; capability matrix visual rows demonstrated.
