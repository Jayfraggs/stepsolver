# StepSolver Geometry Formula Registry (Part 18)

StepSolver's typed geometry engine registers every named plane, circle, triangle, and solid formula in [`src/stepsolver/derivation/geometry_formulas.py`](../src/stepsolver/derivation/geometry_formulas.py). Every derivation emits three explicit steps — **Formula**, **Substitution**, and **Evaluation** — with exact symbolic/rational results ($\pi$, radicals) paired with decimal approximations and Part 05 unit awareness.

## Registered Formulas

| Formula ID | Name | Category | Output Dimension | Variables | Equation |
|---|---|---|---|---|---|
| `triangle.perimeter` | Triangle Perimeter | `plane` | `length` | `a, b, c` | `P = a + b + c` |
| `triangle.area_base_height` | Triangle Area (Base & Height) | `plane` | `area` | `b, h` | `A = (1/2) * b * h` |
| `triangle.area_heron` | Heron's Formula | `plane` | `area` | `a, b, c` | `A = sqrt(s * (s - a) * (s - b) * (s - c)), s = (a + b + c) / 2` |
| `triangle.area_sas` | Triangle Area (SAS) | `plane` | `area` | `a, b, C` | `A = (1/2) * a * b * sin(C)` |
| `triangle.area_equilateral` | Equilateral Triangle Area | `plane` | `area` | `s` | `A = (sqrt(3) / 4) * s^2` |
| `triangle.pythagoras` | Pythagorean Theorem | `triangle` | `length` | `a, b, c` | `a^2 + b^2 = c^2` |
| `rectangle.area` | Rectangle Area | `plane` | `area` | `w, h` | `A = w * h` |
| `rectangle.perimeter` | Rectangle Perimeter | `plane` | `length` | `w, h` | `P = 2 * (w + h)` |
| `square.area` | Square Area | `plane` | `area` | `s` | `A = s^2` |
| `parallelogram.area` | Parallelogram Area | `plane` | `area` | `b, h` | `A = b * h` |
| `rhombus.area_diagonals` | Rhombus / Kite Area | `plane` | `area` | `d1, d2` | `A = (1/2) * d1 * d2` |
| `trapezoid.area` | Trapezoid Area | `plane` | `area` | `b1, b2, h` | `A = ((b1 + b2) / 2) * h` |
| `polygon.regular_area` | Regular n-gon Area | `plane` | `area` | `n, s` | `A = (n * s^2) / (4 * tan(pi / n))` |
| `circle.circumference` | Circle Circumference | `circle` | `length` | `r` | `C = 2 * pi * r` |
| `circle.area` | Circle Area | `circle` | `area` | `r` | `A = pi * r^2` |
| `circle.arc_length` | Circular Arc Length | `circle` | `length` | `r, theta` | `s = r * theta` |
| `circle.sector_area` | Circular Sector Area | `circle` | `area` | `r, theta` | `A = (1/2) * r^2 * theta` |
| `circle.chord_length` | Circle Chord Length | `circle` | `length` | `r, theta` | `c = 2 * r * sin(theta / 2)` |
| `circle.segment_area` | Circular Segment Area | `circle` | `area` | `r, theta` | `A = (1/2) * r^2 * (theta - sin(theta))` |
| `prism.volume` | Rectangular Prism Volume | `solid` | `volume` | `l, w, h` | `V = l * w * h` |
| `prism.surface_area` | Rectangular Prism Surface Area | `solid` | `area` | `l, w, h` | `SA = 2 * (l*w + l*h + w*h)` |
| `cylinder.volume` | Right Circular Cylinder Volume | `solid` | `volume` | `r, h` | `V = pi * r^2 * h` |
| `cylinder.surface_area` | Right Circular Cylinder Surface Area | `solid` | `area` | `r, h` | `SA = 2 * pi * r * h + 2 * pi * r^2` |
| `cone.volume` | Right Circular Cone Volume | `solid` | `volume` | `r, h` | `V = (1/3) * pi * r^2 * h` |
| `cone.surface_area` | Right Circular Cone Surface Area | `solid` | `area` | `r, h` | `SA = pi * r^2 + pi * r * sqrt(r^2 + h^2)` |
| `pyramid.volume` | Pyramid Volume | `solid` | `volume` | `B, h` | `V = (1/3) * B * h` |
| `sphere.volume` | Sphere Volume | `solid` | `volume` | `r` | `V = (4/3) * pi * r^3` |
| `sphere.surface_area` | Sphere Surface Area | `solid` | `area` | `r` | `SA = 4 * pi * r^2` |

## API Entry Points

- `Solver.geometry_formulas()` / `list_geometry_formulas()` / `get_geometry_formula(formula_id)`
- `Solver.classify_shape(...)`
- `Solver.plane_figure(...)`, `Solver.circle_measures(...)`
- `Solver.right_triangle(...)`, `Solver.special_triangle(...)`, `Solver.similar_triangles(...)`
- `Solver.solid_geometry(...)`, `Solver.composite_solid(...)`
- `Solver.solve_geometry_unknown(...)` (delegates equation solving to Part 10 `Solver.solve`)
- `Solver.construct_triangle_scene(...)`, `Solver.construct_rectangle_scene(...)`, `Solver.construct_circle_scene(...)`, `Solver.construct_regular_polygon_scene(...)`
- `Solver.prove_geometry(...)` returns `UnsolvedResult(reason_code="unsupported")` cleanly.
