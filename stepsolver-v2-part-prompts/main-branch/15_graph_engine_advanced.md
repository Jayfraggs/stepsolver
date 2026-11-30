# Part 15 — Graph engine advanced

**Goal:** implicit relations, regions, piecewise, parametric/polar, conics and parameter sliders.
**Depends on:** 14, 11.

## Build
- **Implicit relations** (`x^2+y^2=9`, `x^2-y^2=1`): adaptive marching squares with refinement, output as polyline
  segments; never forced into `y=f(x)` (G-12).
- **Inequality regions:** 1-variable on a number line; 2-variable shading as boundary curves (solid for `<=`,
  dashed for `<`) plus region polygons/masks; systems of inequalities with the intersection region; **exact
  half-plane clipping for linear systems** (used by Part 24) (G-10 for the 1-variable case).
- **Piecewise functions:** per-interval series with open/closed endpoint markers.
- **Parametric and polar curves:** adaptive in the parameter, cusp/loop safe, parameter range explicit.
- **Conics:** identify from the general form (discriminant, rotation), standard form, centre, vertices, foci,
  eccentricity, asymptotes; generate the curve analytically.
- **Parameters/sliders:** `ParameterSet` with ranges and steps; recompute reusing the compiled function so slider
  moves stay fast (G-13 `y=(x-a)^2+b` vertex tracks the parameters). Produce before/after scene pairs and
  keyframe lists for transformations (Part 25 consumes them).
- Direction-field data (grid of slopes) for ODEs (Part 22 consumes it).
- Stretch (do last, optional): 3D surface sample grids for `z=f(x,y)` and quadric classification as data;
  complex-plane scenes.

## Tests
G-10, G-12, G-13; conic identification table tests; region membership sampling tests (points inside the
polygon satisfy the system, points outside violate it); segment-continuity and closed-curve tests; slider
recompute latency measured; deterministic snapshots via the SVG exporter.

## Acceptance
Capability matrix graphing rows demonstrated; `docs/graph-scene-format.md` documents every scene type and field.
