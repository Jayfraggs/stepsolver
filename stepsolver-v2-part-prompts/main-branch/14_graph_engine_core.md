# Part 14 — Graph engine core (data, not pixels)

**Goal:** a renderer-agnostic 2D function-graph engine producing correct, interaction-ready scene data.
**Depends on:** 13.

## Scene model (versioned, JSON-serialisable)
`Viewport`; `Series` as a list of **polyline segments** (breaks at discontinuities, never a false connecting
line); `Marker` (point, open/closed hole, root, extremum, intersection) with kind, exactness label and
`analysis_ref`; `Annotation` (asymptote lines, tangent/secant, labels); axis ticks from a "nice number"
generator; `style_key` per series (a semantic index, not colours).

## Engine
1. Parse once with the shared AST; analyse via Part 13 (domain, poles, holes).
2. **Compile** to a numeric callable through a whitelisted lambdify layer (no `eval` of text). Pure-Python
   `math`/`cmath` backend; optional NumPy backend behind the `fast` extra; identical results within tolerance.
3. **Adaptive sampling:** coarse grid, refine where angle/curvature or value jumps exceed thresholds, with
   depth and point caps; deterministic.
4. **Discontinuities:** use analytic domain/poles first, then numeric jump heuristics (opposite-sign blow-up
   across a pole). Break segments; clip to viewport with margin; draw holes (G-11).
5. **Viewport tools:** robust auto-fit y-range (ignore blow-ups), `zoom(factor, centre)`, `pan(dx, dy)`,
   `resample(viewport)` with caching.
6. **Interaction helpers:** `value_at(series, x)`, `nearest_point(x, y, tolerance)` (trace/crosshair), coordinate
   table for chosen x values, multiple-function overlay with intersection markers (solve `f-g=0`, verify).
7. Roots/intercepts/extrema/inflection/asymptote markers pulled from Part 13; tangent and secant overlays.
8. **Exporters:** deterministic reference SVG exporter (pure Python) for tests and "export image"; JSON
   export/import of a graph definition (expression strings + viewport + options, versioned).

## Tests (from the gap analysis)
G-01 line; G-02 parabola (roots ±2, vertex (0,-4)); G-03 `1/(x-2)` pole with no connecting line; G-04 `ln(x)`
no samples at x<=0; G-05 `sqrt(x-1)` endpoint; G-06 `|x-2|` corner; G-07 `sin(x)` period; G-08 degree-mode
`sin(180°)`; G-09 `x^2` & `2x` intersections; G-11 `(x^2-1)/(x-1)` hole at x=1; G-14 `1/x` wide range with no
overflow or false connection. Snapshot-test the SVG exporter. Seeded random-expression fuzz: no exception, no NaN
in output, every segment inside the domain.

## Performance
First scene <300 ms (single normal function, warm); resample <100 ms p95 for simple/cached curves; record
timings for 1, 5 and 20 overlaid curves and peak memory.

## Acceptance
`graph(expr_or_list, viewport, options)` returns a `GraphScene`; CLI `graph --svg out.svg`; correctness beats speed.
