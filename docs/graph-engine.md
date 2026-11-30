# Graph engine core

`Solver.graph(expression_or_list, viewport)` produces a versioned, renderer-neutral `GraphScene`.

## Scene model

- `Viewport`: rectangular real-coordinate bounds
- `GraphSeries`: expression, semantic style key, and discontinuity-safe polyline segments
- `GraphMarker`: roots, holes, extrema/intersections, and exactness metadata
- `GraphAnnotation`: asymptotes and labelled overlays

## Sampling

The graph compiler uses a whitelisted AST interpreter and pure-Python `math`/`cmath` operations. It never calls Python `eval` or `exec`. Sampling splits on poles, jump-like discontinuities, and out-of-viewport values.

## Export

- `Solver.graph_svg(scene)` returns deterministic reference SVG
- `Solver.graph_json(scene)` returns compact versioned JSON
- `Solver.graph_from_json(document)` restores a scene

CLI export:

```text
stepsolver graph --svg out.svg "x^2"
```

## Advanced graphing (Part 15)

See [graph-scene-format.md](graph-scene-format.md) for the complete versioned schema.

- **Implicit relations:** adaptive marching squares (`Solver.graph_implicit` or `Solver.graph("x^2 + y^2 = 9", vp)`)
- **Inequality regions & number lines:** 1D intervals (`Solver.graph_number_line`), 2D solid/dashed boundaries + region masks, and exact `Fraction` half-plane clipping for linear systems (`clip_half_planes`)
- **Piecewise, parametric & polar curves:** `Solver.graph_piecewise`, `Solver.graph_parametric`, `Solver.graph_polar`
- **Conic identification & analytic plots:** `Solver.analyze_conic`, `Solver.graph_conic`
- **Parameters / sliders & keyframes:** `ParameterSet`, `Solver.compile_parametric_graph`, `Solver.graph_scene_pair`, `Solver.graph_keyframes`, `Solver.graph_transformation_keyframes`
- **ODE direction fields:** `Solver.graph_direction_field`
- **Optional 3D / complex-plane helpers:** `Solver.sample_surface_grid`, `Solver.classify_quadric`, `Solver.graph_complex_plane`
