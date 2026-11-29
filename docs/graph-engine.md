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
