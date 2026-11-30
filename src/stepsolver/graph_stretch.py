"""Optional stretch graph helpers: 3D surface grids, quadric classification, complex-plane scenes."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    Relation,
    RelationOperator,
    Symbol,
)
from stepsolver.graph_eval import compile_graph_expression
from stepsolver.graph_model import (
    GraphAnnotation,
    GraphMarker,
    GraphScene,
    GraphSeries,
    QuadricInfo,
    SurfaceGrid,
    Viewport,
)
from stepsolver.parser import parse_expression
from stepsolver.sympy_conversion import SympyConverter

if TYPE_CHECKING:
    from collections.abc import Sequence

_EPSILON = 1e-9
_JACOBI_SWEEPS = 25
_QUADRIC_DEGREE = 2


def sample_surface_grid(
    expression: str | Expression,
    *,
    x_range: tuple[float, float] = (-5.0, 5.0),
    y_range: tuple[float, float] = (-5.0, 5.0),
    nx: int = 21,
    ny: int = 21,
) -> SurfaceGrid:
    """Sample z = f(x, y) on a rectangular grid without NumPy."""
    if nx < 2 or ny < 2:
        msg = "surface grid requires at least 2 samples per axis"
        raise ValueError(msg)
    if x_range[1] <= x_range[0] or y_range[1] <= y_range[0]:
        msg = "surface grid ranges must satisfy min < max"
        raise ValueError(msg)

    if isinstance(expression, str):
        parsed = parse_expression(expression, allow_implicit_multiplication=True)
        label = expression
    else:
        parsed = expression
        label = repr(expression)

    if isinstance(parsed, Relation):
        if parsed.operator is not RelationOperator.EQUAL:
            msg = "surface grid equation must use '='"
            raise ValueError(msg)
        if isinstance(parsed.left, Symbol) and str(parsed.left.name) == "z":
            rhs_ast = parsed.right
        elif isinstance(parsed.right, Symbol) and str(parsed.right.name) == "z":
            rhs_ast = parsed.left
        else:
            msg = "surface grid relation must have z isolated on one side"
            raise ValueError(msg)
    else:
        rhs_ast = parsed

    compiled = compile_graph_expression(rhs_ast)
    x_vals = tuple(x_range[0] + (x_range[1] - x_range[0]) * i / (nx - 1) for i in range(nx))
    y_vals = tuple(y_range[0] + (y_range[1] - y_range[0]) * j / (ny - 1) for j in range(ny))
    z_rows: list[tuple[float | None, ...]] = []
    for y in y_vals:
        row: list[float | None] = []
        for x in x_vals:
            try:
                z = compiled.evaluate({"x": x, "y": y})
                row.append(z if math.isfinite(z) else None)
            except (ArithmeticError, ValueError, ZeroDivisionError):
                row.append(None)
        z_rows.append(tuple(row))
    return SurfaceGrid(
        expression=label,
        x_values=x_vals,
        y_values=y_vals,
        z_values=tuple(z_rows),
    )


def _jacobi_eigenvalues_3x3(matrix: list[list[float]]) -> tuple[float, float, float]:
    """Compute eigenvalues of a real 3x3 symmetric matrix via Jacobi rotations."""
    a = [row[:] for row in matrix]
    for _ in range(_JACOBI_SWEEPS):
        best_p, best_q, best_val = 0, 1, abs(a[0][1])
        for p, q in ((0, 2), (1, 2)):
            if abs(a[p][q]) > best_val:
                best_p, best_q, best_val = p, q, abs(a[p][q])
        if best_val < 1e-13:
            break
        p, q = best_p, best_q
        app, aqq, apq = a[p][p], a[q][q], a[p][q]
        tau = (aqq - app) / (2.0 * apq)
        t = (
            1.0 / (tau + math.sqrt(1.0 + tau * tau))
            if tau >= 0
            else -1.0 / (-tau + math.sqrt(1.0 + tau * tau))
        )
        c = 1.0 / math.sqrt(1.0 + t * t)
        s = t * c
        a[p][p] = app - t * apq
        a[q][q] = aqq + t * apq
        a[p][q] = 0.0
        a[q][p] = 0.0
        for r in range(3):
            if r in {p, q}:
                continue
            arp, arq = a[r][p], a[r][q]
            a[r][p] = a[p][r] = c * arp - s * arq
            a[r][q] = a[q][r] = s * arp + c * arq
    vals = sorted((a[0][0], a[1][1], a[2][2]), reverse=True)
    return (vals[0], vals[1], vals[2])


def _solve_3x3(matrix: list[list[float]], rhs: list[float]) -> tuple[float, float, float]:
    """Solve a nonsingular 3x3 linear system using partial-pivot Gaussian elimination."""
    a = [matrix[i][:] + [rhs[i]] for i in range(3)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda r: abs(a[r][col]))
        a[col], a[pivot] = a[pivot], a[col]
        div = a[col][col]
        for j in range(col, 4):
            a[col][j] /= div
        for r in range(3):
            if r == col:
                continue
            factor = a[r][col]
            for j in range(col, 4):
                a[r][j] -= factor * a[col][j]
    return (a[0][3], a[1][3], a[2][3])


def _det_nxn(matrix: list[list[float]]) -> float:
    """Compute determinant of a small square matrix via Gaussian elimination."""
    n = len(matrix)
    a = [row[:] for row in matrix]
    det = 1.0
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[pivot][col]) < 1e-14:
            return 0.0
        if pivot != col:
            a[col], a[pivot] = a[pivot], a[col]
            det = -det
        det *= a[col][col]
        for r in range(col + 1, n):
            factor = a[r][col] / a[col][col]
            for j in range(col, n):
                a[r][j] -= factor * a[col][j]
    return det


def classify_quadric(equation: str | Expression) -> QuadricInfo:
    """Classify a 3D quadric surface Ax^2 + By^2 + Cz^2 + ... = 0 as data."""
    if isinstance(equation, str):
        parsed = parse_expression(equation, allow_implicit_multiplication=True)
        label = equation
    else:
        parsed = equation
        label = repr(equation)
    if isinstance(parsed, Relation):
        if parsed.operator is not RelationOperator.EQUAL:
            msg = "quadric classification requires an equality equation"
            raise ValueError(msg)
        residual: Expression = BinaryExpression(
            operator=BinaryOperator.SUBTRACT,
            left=parsed.left,
            right=parsed.right,
        )
    else:
        residual = parsed

    converter = SympyConverter()
    x_s, y_s, z_s = sp.Symbol("x", real=True), sp.Symbol("y", real=True), sp.Symbol("z", real=True)
    sym_expr = sp.expand(converter.to_sympy(residual))
    poly = sp.Poly(sym_expr, (x_s, y_s, z_s))
    if poly.total_degree() != _QUADRIC_DEGREE:
        msg = f"quadric surface must have degree 2, got {poly.total_degree()}"
        raise ValueError(msg)

    cxx = float(str(sp.N(poly.coeff_monomial(x_s**2), 15)))
    cyy = float(str(sp.N(poly.coeff_monomial(y_s**2), 15)))
    czz = float(str(sp.N(poly.coeff_monomial(z_s**2), 15)))
    cxy = 0.5 * float(str(sp.N(poly.coeff_monomial(x_s * y_s), 15)))
    cxz = 0.5 * float(str(sp.N(poly.coeff_monomial(x_s * z_s), 15)))
    cyz = 0.5 * float(str(sp.N(poly.coeff_monomial(y_s * z_s), 15)))
    dx = float(str(sp.N(poly.coeff_monomial(x_s), 15)))
    dy = float(str(sp.N(poly.coeff_monomial(y_s), 15)))
    dz = float(str(sp.N(poly.coeff_monomial(z_s), 15)))
    f0 = float(str(sp.N(poly.coeff_monomial(1), 15)))

    q3 = [[cxx, cxy, cxz], [cxy, cyy, cyz], [cxz, cyz, czz]]
    eigvals = _jacobi_eigenvalues_3x3(q3)
    nonzero = [v for v in eigvals if abs(v) > _EPSILON]
    rank3 = len(nonzero)
    center: tuple[float, float, float] | None = None

    if rank3 == 3:
        center = _solve_3x3(q3, [-0.5 * dx, -0.5 * dy, -0.5 * dz])
        cx, cy, cz = center
        quad_c = (
            cx * (q3[0][0] * cx + q3[0][1] * cy + q3[0][2] * cz)
            + cy * (q3[1][0] * cx + q3[1][1] * cy + q3[1][2] * cz)
            + cz * (q3[2][0] * cx + q3[2][1] * cy + q3[2][2] * cz)
        )
        k_val = quad_c + dx * cx + dy * cy + dz * cz + f0
        pos = sum(1 for v in nonzero if v > 0)
        neg = 3 - pos
        if abs(k_val) <= _EPSILON:
            kind = "elliptic_cone" if (pos == 2 or neg == 2) else "degenerate_point"
        else:
            eff = [(-v if k_val > 0 else v) for v in eigvals]
            e_pos = sum(1 for v in eff if v > 0)
            if e_pos == 3:
                kind = "ellipsoid"
            elif e_pos == 2:
                kind = "hyperboloid_one_sheet"
            elif e_pos == 1:
                kind = "hyperboloid_two_sheets"
            else:
                kind = "degenerate_empty"
    elif rank3 == 2:
        m4 = [
            [cxx, cxy, cxz, 0.5 * dx],
            [cxy, cyy, cyz, 0.5 * dy],
            [cxz, cyz, czz, 0.5 * dz],
            [0.5 * dx, 0.5 * dy, 0.5 * dz, f0],
        ]
        det4 = _det_nxn(m4)
        same_sign = (nonzero[0] > 0 and nonzero[1] > 0) or (nonzero[0] < 0 and nonzero[1] < 0)
        if abs(det4) > _EPSILON:
            kind = "elliptic_paraboloid" if same_sign else "hyperbolic_paraboloid"
        else:
            kind = "elliptic_cylinder" if same_sign else "hyperbolic_cylinder"
    elif rank3 == 1:
        kind = "parabolic_cylinder"
    else:
        kind = "degenerate_quadric"

    return QuadricInfo(
        kind=kind,
        expression=label,
        eigenvalues=eigvals,
        center=center,
    )


def graph_complex_plane(
    points: Sequence[complex | tuple[float, float]],
    viewport: Viewport | None = None,
    *,
    show_modulus_circles: bool = False,
    connect_polygon: bool = False,
) -> GraphScene:
    """Build an Argand complex-plane GraphScene with point markers and optional modulus circles."""
    coords = [
        (float(pt[0]), float(pt[1])) if isinstance(pt, tuple) else (float(pt.real), float(pt.imag))
        for pt in points
    ]
    if viewport is None:
        if coords:
            max_r = max(max(abs(x), abs(y)) for x, y in coords)
            bound = max(2.0, max_r * 1.35)
        else:
            bound = 5.0
        viewport = Viewport(x_min=-bound, x_max=bound, y_min=-bound, y_max=bound)

    markers = tuple(
        GraphMarker(
            kind="complex_point",
            x=x,
            y=y,
            exactness="exact",
            analysis_ref=f"z={x}+{y}i",
        )
        for x, y in coords
    )
    series_list: list[GraphSeries] = []
    if connect_polygon and len(coords) >= 2:
        loop = (*coords, coords[0]) if len(coords) >= 3 else tuple(coords)
        series_list.append(
            GraphSeries(
                expression="complex_polygon",
                style_key=0,
                segments=(loop,),
                line_style="solid",
                kind="complex_plane",
            )
        )
    if show_modulus_circles:
        radii = sorted({round(math.hypot(x, y), 9) for x, y in coords if math.hypot(x, y) > _EPSILON})
        for idx, radius in enumerate(radii, start=1):
            circle_pts = tuple(
                (
                    radius * math.cos(2.0 * math.pi * step / 96),
                    radius * math.sin(2.0 * math.pi * step / 96),
                )
                for step in range(97)
            )
            series_list.append(
                GraphSeries(
                    expression=f"|z|={radius}",
                    style_key=idx,
                    segments=(circle_pts,),
                    line_style="dashed",
                    kind="complex_modulus",
                )
            )
    annotations = (
        GraphAnnotation(kind="axis_label", x1=viewport.x_max, y1=0.0, label="Re"),
        GraphAnnotation(kind="axis_label", x1=0.0, y1=viewport.y_max, label="Im"),
    )
    return GraphScene(
        version=1,
        viewport=viewport,
        series=tuple(series_list),
        markers=markers,
        annotations=annotations,
        scene_kind="complex_plane",
    )
