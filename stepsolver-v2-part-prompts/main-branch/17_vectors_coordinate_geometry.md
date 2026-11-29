# Part 17 — Vectors and coordinate geometry

**Goal:** deterministic 2D/3D vector tools and coordinate geometry, with drawable scene data.
**Depends on:** 16, 12.

## Vectors
Arithmetic, scalar multiples, components, linear combinations (solve `c = a*u + b*v`), magnitude, unit vector,
dot product, cross product, scalar triple product, angle between (exact and degrees), projection/rejection,
orthogonality/parallel/equality tests, direction angles and cosines, vector lines (parametric, symmetric,
Cartesian) in 2D/3D, line-line relations (intersect/parallel/skew), point-line distance; planes (stretch):
plane from three points, point-plane distance. Vector scene data (arrows, components, projections).

## Coordinate geometry
Distance, midpoint, section formula, slope, line equations in every standard form and conversions between them,
parallel/perpendicular lines, intersections, point-line distance, triangle area (shoelace), collinearity,
circle equations (centre-radius <-> general via completing the square), circle-line intersection and tangent,
conic identification hooks (reuse Part 15), **coordinate-system conversions** (polar<->Cartesian,
cylindrical/spherical) and point transformations (translate, rotate, reflect, dilate).

## Tests
Property tests (`u·(u×v)=0`, `|u×v|²+(u·v)²=|u|²|v|²`, projection orthogonality); circle-tangent and
distance-formula cross checks; conversion round trips; degenerate cases (zero vector, parallel vectors).

## Acceptance
Capability matrix vectors/coordinate-geometry rows demonstrated; scene data documented.
