"""1D number-line inequalities, exact 2D half-plane clipping, and general inequality regions."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    Relation,
    RelationOperator,
)
from stepsolver.graph_eval import CompiledExpression, collect_symbols, compile_graph_expression
from stepsolver.graph_implicit import sample_implicit
from stepsolver.graph_model import (
    GraphMarker,
    GraphRegion,
    GraphScene,
    GraphSeries,
    NumberLineInterval,
    NumberLineScene,
    RegionMask,
    Viewport,
)
from stepsolver.parser import parse_expression
from stepsolver.sympy_conversion import SympyConverter

_EPSILON = 1e-12
_LINEAR_DEGREES = 1
_MIN_POLYGON_VERTICES = 3


@dataclass(frozen=True, slots=True, kw_only=True)
class LinearHalfPlane:
    """Exact rational 2D half-plane constraint a*x + b*y <= c (or < c when strict)."""

    a: Fraction
    b: Fraction
    c: Fraction
    strict: bool
    expression: str

    def contains(self, x: Fraction, y: Fraction) -> bool:
        """Return True when the exact rational point (x, y) satisfies this constraint."""
        lhs = self.a * x + self.b * y
        return lhs < self.c if self.strict else lhs <= self.c

    def contains_closed(self, x: Fraction, y: Fraction) -> bool:
        """Return True when (x, y) lies in the closed half-plane a*x + b*y <= c."""
        return self.a * x + self.b * y <= self.c


@dataclass(frozen=True, slots=True, kw_only=True)
class LinearClipResult:
    """Exact rational polygon result from clipping linear half-planes."""

    clipped_vertices: tuple[tuple[Fraction, Fraction], ...]
    true_vertices: tuple[tuple[Fraction, Fraction], ...]
    is_bounded: bool
    is_empty: bool
    boundaries: tuple[GraphSeries, ...]


def _parse_relation(item: str | Expression) -> tuple[Relation, str]:
    if isinstance(item, str):
        parsed = parse_expression(item, allow_implicit_multiplication=True)
        label = item
    else:
        parsed = item
        label = repr(item)
    if not isinstance(parsed, Relation):
        msg = f"expected an inequality or relation, got {label!r}"
        raise ValueError(msg)
    return parsed, label


def _normalize_inequality_residual(
    relation: Relation,
) -> tuple[Expression, bool, bool]:
    """Return (residual_expr, is_equality, strict) normalized as residual <= 0 or residual < 0."""
    op = relation.operator
    if op is RelationOperator.EQUAL:
        return (
            BinaryExpression(operator=BinaryOperator.SUBTRACT, left=relation.left, right=relation.right),
            True,
            False,
        )
    if op in {RelationOperator.LESS, RelationOperator.LESS_EQUAL}:
        return (
            BinaryExpression(operator=BinaryOperator.SUBTRACT, left=relation.left, right=relation.right),
            False,
            op is RelationOperator.LESS,
        )
    if op in {RelationOperator.GREATER, RelationOperator.GREATER_EQUAL}:
        return (
            BinaryExpression(operator=BinaryOperator.SUBTRACT, left=relation.right, right=relation.left),
            False,
            op is RelationOperator.GREATER,
        )
    msg = f"unsupported relation operator {op.value!r} for region graphing"
    raise ValueError(msg)


def _to_fraction(expr: sp.Basic) -> Fraction | None:
    rational = sp.nsimplify(expr, rational=True)
    if isinstance(rational, sp.Integer):
        return Fraction(int(rational))
    if isinstance(rational, sp.Rational):
        return Fraction(int(rational.p), int(rational.q))
    if isinstance(rational, sp.Float):
        return Fraction(str(float(rational)))
    return None


def try_parse_linear_half_planes(
    items: Sequence[str | Expression],
    variables: tuple[str, str] = ("x", "y"),
) -> tuple[LinearHalfPlane, ...] | None:
    """Convert 2D linear inequalities into exact rational half-planes, or None if nonlinear."""
    converter = SympyConverter()
    x_sym = sp.Symbol(variables[0], real=True)
    y_sym = sp.Symbol(variables[1], real=True)
    planes: list[LinearHalfPlane] = []
    for item in items:
        relation, label = _parse_relation(item)
        if relation.operator is RelationOperator.NOT_EQUAL:
            return None
        residual_ast, is_eq, strict = _normalize_inequality_residual(relation)
        sym_expr = sp.expand(converter.to_sympy(residual_ast))
        if not sym_expr.free_symbols.issubset({x_sym, y_sym}):
            return None
        try:
            poly = sp.Poly(sym_expr, (x_sym, y_sym))
        except sp.PolynomialError:
            return None
        if poly.total_degree() > _LINEAR_DEGREES:
            return None
        a_frac = _to_fraction(poly.coeff_monomial(x_sym))
        b_frac = _to_fraction(poly.coeff_monomial(y_sym))
        c_neg = _to_fraction(poly.coeff_monomial(1))
        if a_frac is None or b_frac is None or c_neg is None:
            return None
        c_frac = -c_neg
        if is_eq:
            planes.append(LinearHalfPlane(a=a_frac, b=b_frac, c=c_frac, strict=False, expression=label))
            planes.append(LinearHalfPlane(a=-a_frac, b=-b_frac, c=-c_frac, strict=False, expression=label))
        else:
            planes.append(LinearHalfPlane(a=a_frac, b=b_frac, c=c_frac, strict=strict, expression=label))
    return tuple(planes)


def _clip_polygon_to_half_plane(
    polygon: list[tuple[Fraction, Fraction]],
    plane: LinearHalfPlane,
) -> list[tuple[Fraction, Fraction]]:
    """Exact Sutherland-Hodgman polygon clip against a*x + b*y <= c."""
    if not polygon:
        return []
    output: list[tuple[Fraction, Fraction]] = []
    count = len(polygon)
    for idx in range(count):
        prev_pt = polygon[(idx - 1) % count]
        curr_pt = polygon[idx]
        d_prev = plane.a * prev_pt[0] + plane.b * prev_pt[1] - plane.c
        d_curr = plane.a * curr_pt[0] + plane.b * curr_pt[1] - plane.c
        prev_in = d_prev <= 0
        curr_in = d_curr <= 0
        if curr_in:
            if not prev_in:
                t = d_prev / (d_prev - d_curr)
                output.append((
                    prev_pt[0] + t * (curr_pt[0] - prev_pt[0]),
                    prev_pt[1] + t * (curr_pt[1] - prev_pt[1]),
                ))
            output.append(curr_pt)
        elif prev_in:
            t = d_prev / (d_prev - d_curr)
            output.append((
                prev_pt[0] + t * (curr_pt[0] - prev_pt[0]),
                prev_pt[1] + t * (curr_pt[1] - prev_pt[1]),
            ))
    deduped: list[tuple[Fraction, Fraction]] = []
    for pt in output:
        if not deduped or deduped[-1] != pt:
            deduped.append(pt)
    if len(deduped) > 1 and deduped[0] == deduped[-1]:
        deduped.pop()
    return deduped


def _polygon_area(vertices: Sequence[tuple[Fraction, Fraction]]) -> Fraction:
    if len(vertices) < _MIN_POLYGON_VERTICES:
        return Fraction(0)
    total = Fraction(0)
    count = len(vertices)
    for idx in range(count):
        x1, y1 = vertices[idx]
        x2, y2 = vertices[(idx + 1) % count]
        total += x1 * y2 - x2 * y1
    return abs(total) / 2


def _check_bounded(planes: Sequence[LinearHalfPlane]) -> bool:
    """Return True iff the intersection of closed half-planes is bounded (normals span R^2)."""
    angles = sorted(
        math.atan2(float(plane.b), float(plane.a))
        for plane in planes
        if plane.a != 0 or plane.b != 0
    )
    if len(angles) < _MIN_POLYGON_VERTICES:
        return False
    for idx in range(len(angles) - 1):
        if angles[idx + 1] - angles[idx] >= math.pi - 1e-12:
            return False
    wrap_gap = (angles[0] + 2.0 * math.pi) - angles[-1]
    return wrap_gap < math.pi - 1e-12


def _clip_line_to_viewport(plane: LinearHalfPlane, viewport: Viewport) -> tuple[tuple[float, float], ...] | None:
    """Clip boundary line a*x + b*y = c to the rectangular viewport."""
    a = float(plane.a)
    b = float(plane.b)
    c = float(plane.c)
    if a == 0.0 and b == 0.0:
        return None
    candidates: list[tuple[float, float]] = []
    if abs(b) > _EPSILON:
        for x in (viewport.x_min, viewport.x_max):
            y = (c - a * x) / b
            if viewport.y_min - _EPSILON <= y <= viewport.y_max + _EPSILON:
                candidates.append((x, min(max(y, viewport.y_min), viewport.y_max)))
    if abs(a) > _EPSILON:
        for y in (viewport.y_min, viewport.y_max):
            x = (c - b * y) / a
            if viewport.x_min - _EPSILON <= x <= viewport.x_max + _EPSILON:
                candidates.append((min(max(x, viewport.x_min), viewport.x_max), y))
    unique: list[tuple[float, float]] = []
    for pt in candidates:
        if not any(math.hypot(pt[0] - q[0], pt[1] - q[1]) < 1e-9 for q in unique):
            unique.append(pt)
    if len(unique) < 2:
        return None
    unique.sort()
    return (unique[0], unique[-1])


def clip_half_planes(
    half_planes: Sequence[LinearHalfPlane],
    viewport: Viewport,
) -> LinearClipResult:
    """Perform exact rational half-plane clipping for a 2D linear inequality system."""
    x_min = Fraction(str(viewport.x_min))
    x_max = Fraction(str(viewport.x_max))
    y_min = Fraction(str(viewport.y_min))
    y_max = Fraction(str(viewport.y_max))
    polygon: list[tuple[Fraction, Fraction]] = [
        (x_min, y_min),
        (x_max, y_min),
        (x_max, y_max),
        (x_min, y_max),
    ]
    infeasible = False
    for plane in half_planes:
        if plane.a == 0 and plane.b == 0:
            satisfied = (Fraction(0) < plane.c) if plane.strict else (Fraction(0) <= plane.c)
            if not satisfied:
                infeasible = True
                break
            continue
        polygon = _clip_polygon_to_half_plane(polygon, plane)
        if not polygon:
            infeasible = True
            break

    # Check if strict inequalities eliminate a degenerate zero-area line/point region.
    if not infeasible and any(plane.strict for plane in half_planes) and _polygon_area(polygon) == 0:
        cx = sum((pt[0] for pt in polygon), Fraction(0)) / len(polygon)
        cy = sum((pt[1] for pt in polygon), Fraction(0)) / len(polygon)
        if not all(plane.contains(cx, cy) for plane in half_planes):
            infeasible = True
            polygon = []

    true_vertices_list: list[tuple[Fraction, Fraction]] = []
    if not infeasible:
        seen_vertices: set[tuple[Fraction, Fraction]] = set()
        for i in range(len(half_planes)):
            p1 = half_planes[i]
            for j in range(i + 1, len(half_planes)):
                p2 = half_planes[j]
                det = p1.a * p2.b - p2.a * p1.b
                if det == 0:
                    continue
                vx = (p1.c * p2.b - p2.c * p1.b) / det
                vy = (p1.a * p2.c - p2.a * p1.c) / det
                if (vx, vy) not in seen_vertices and all(
                    plane.contains_closed(vx, vy) for plane in half_planes
                ):
                    seen_vertices.add((vx, vy))
                    true_vertices_list.append((vx, vy))
        if len(true_vertices_list) > 1:
            cx_f = sum(float(v[0]) for v in true_vertices_list) / len(true_vertices_list)
            cy_f = sum(float(v[1]) for v in true_vertices_list) / len(true_vertices_list)
            true_vertices_list.sort(key=lambda pt: math.atan2(float(pt[1]) - cy_f, float(pt[0]) - cx_f))

    boundaries: list[GraphSeries] = []
    for idx, plane in enumerate(half_planes):
        seg = _clip_line_to_viewport(plane, viewport)
        if seg is not None:
            boundaries.append(
                GraphSeries(
                    expression=plane.expression,
                    style_key=idx,
                    segments=(seg,),
                    line_style="dashed" if plane.strict else "solid",
                    kind="boundary",
                )
            )

    is_bounded = False if infeasible else _check_bounded(half_planes)
    return LinearClipResult(
        clipped_vertices=tuple(polygon) if not infeasible else (),
        true_vertices=tuple(true_vertices_list),
        is_bounded=is_bounded,
        is_empty=infeasible or not polygon,
        boundaries=tuple(boundaries),
    )


def _coerce_items(
    inequalities: str | Expression | Sequence[str | Expression],
) -> list[str | Expression]:
    if isinstance(inequalities, str) or not isinstance(inequalities, Sequence):
        return [inequalities]
    return list(inequalities)


def _solve_1d_intervals(items: Sequence[str | Expression], var_name: str) -> tuple[NumberLineInterval, ...]:
    """Solve one or more 1D real inequalities into sorted disjoint intervals."""
    converter = SympyConverter()
    sym = sp.Symbol(var_name, real=True)
    combined: sp.Basic = sp.S.Reals
    for item in items:
        relation, _ = _parse_relation(item)
        left_s = converter.to_sympy(relation.left)
        right_s = converter.to_sympy(relation.right)
        sym_rel_map = {
            RelationOperator.LESS: sp.Lt(left_s, right_s),
            RelationOperator.LESS_EQUAL: sp.Le(left_s, right_s),
            RelationOperator.GREATER: sp.Gt(left_s, right_s),
            RelationOperator.GREATER_EQUAL: sp.Ge(left_s, right_s),
            RelationOperator.EQUAL: sp.Eq(left_s, right_s),
            RelationOperator.NOT_EQUAL: sp.Ne(left_s, right_s),
        }
        solved = sp.reduce_inequalities(sym_rel_map[relation.operator], sym).as_set()
        combined = sp.Intersection(combined, solved)

    if combined is sp.S.EmptySet:
        return ()

    parts = list(combined.args) if isinstance(combined, sp.Union) else [combined]

    intervals: list[NumberLineInterval] = []
    for part in parts:
        if isinstance(part, sp.Interval):
            start = None if part.start == -sp.oo else float(str(sp.N(part.start, 15)))
            end = None if part.end == sp.oo else float(str(sp.N(part.end, 15)))
            intervals.append(
                NumberLineInterval(
                    start=start,
                    end=end,
                    start_closed=not bool(part.left_open) if start is not None else False,
                    end_closed=not bool(part.right_open) if end is not None else False,
                    label=str(part),
                )
            )
        elif isinstance(part, sp.FiniteSet):
            for elem in sorted(part, key=lambda v: float(str(sp.N(v, 15)))):
                val = float(str(sp.N(elem, 15)))
                intervals.append(
                    NumberLineInterval(
                        start=val,
                        end=val,
                        start_closed=True,
                        end_closed=True,
                        label=f"{{{elem}}}",
                    )
                )
    intervals.sort(key=lambda iv: (-math.inf if iv.start is None else iv.start))
    return tuple(intervals)


def graph_number_line(
    inequalities: str | Expression | Sequence[str | Expression],
    viewport: Viewport | None = None,
    *,
    variable: str = "x",
) -> GraphScene:
    """Build a 1D number-line GraphScene for one or more 1-variable inequalities."""
    items = _coerce_items(inequalities)
    if not items:
        msg = "at least one inequality is required"
        raise ValueError(msg)
    label = " and ".join(_parse_relation(item)[1] for item in items)
    intervals = _solve_1d_intervals(items, variable)

    if viewport is None:
        finite_bounds = [
            bound
            for iv in intervals
            for bound in (iv.start, iv.end)
            if bound is not None
        ]
        if finite_bounds:
            lo = min(finite_bounds) - 3.0
            hi = max(finite_bounds) + 3.0
        else:
            lo, hi = -10.0, 10.0
        viewport = Viewport(x_min=lo, x_max=hi, y_min=-2.0, y_max=2.0)

    segments: list[tuple[tuple[float, float], ...]] = []
    markers: list[GraphMarker] = []
    for iv in intervals:
        x0 = viewport.x_min if iv.start is None else max(viewport.x_min, iv.start)
        x1 = viewport.x_max if iv.end is None else min(viewport.x_max, iv.end)
        if x0 < x1:
            segments.append(((x0, 0.0), (x1, 0.0)))
        if iv.start is not None and viewport.x_min <= iv.start <= viewport.x_max:
            markers.append(
                GraphMarker(
                    kind="closed_endpoint" if iv.start_closed else "open_endpoint",
                    x=iv.start,
                    y=0.0,
                    exactness="exact",
                )
            )
        if iv.end is not None and iv.end != iv.start and viewport.x_min <= iv.end <= viewport.x_max:
            markers.append(
                GraphMarker(
                    kind="closed_endpoint" if iv.end_closed else "open_endpoint",
                    x=iv.end,
                    y=0.0,
                    exactness="exact",
                )
            )

    series = (
        (
            GraphSeries(
                expression=label,
                style_key=0,
                segments=tuple(segments),
                line_style="solid",
                kind="number_line",
            ),
        )
        if segments
        else ()
    )
    nl_scene = NumberLineScene(
        variable=variable,
        expression=label,
        intervals=intervals,
        markers=tuple(markers),
    )
    return GraphScene(
        version=1,
        viewport=viewport,
        series=series,
        markers=tuple(markers),
        annotations=(),
        scene_kind="number_line",
        number_line=nl_scene,
    )


def _extract_mask_polygons(
    evaluators: Sequence[tuple[CompiledExpression, bool, bool]],
    viewport: Viewport,
    grid_n: int = 36,
) -> tuple[RegionMask, tuple[tuple[tuple[float, float], ...], ...]]:
    """Evaluate a nonlinear inequality system on a viewport grid and extract mask + polygons."""
    dx = (viewport.x_max - viewport.x_min) / grid_n
    dy = (viewport.y_max - viewport.y_min) / grid_n
    rows: list[tuple[bool, ...]] = []
    polygons: list[tuple[tuple[float, float], ...]] = []

    def _satisfies(x: float, y: float) -> bool:
        for compiled, is_eq, strict in evaluators:
            try:
                val = compiled.evaluate({"x": x, "y": y})
            except (ArithmeticError, ValueError, ZeroDivisionError):
                return False
            if is_eq:
                if abs(val) > _EPSILON:
                    return False
            elif strict:
                if not val < 0.0:
                    return False
            elif not val <= 0.0:
                return False
        return True

    for row in range(grid_n):
        y0 = viewport.y_min + row * dy
        y1 = y0 + dy
        ym = 0.5 * (y0 + y1)
        row_cells: list[bool] = []
        run_start: int | None = None
        for col in range(grid_n):
            x0 = viewport.x_min + col * dx
            xm = x0 + 0.5 * dx
            inside = _satisfies(xm, ym)
            row_cells.append(inside)
            if inside and run_start is None:
                run_start = col
            elif not inside and run_start is not None:
                rx0 = viewport.x_min + run_start * dx
                rx1 = viewport.x_min + col * dx
                polygons.append(((rx0, y0), (rx1, y0), (rx1, y1), (rx0, y1)))
                run_start = None
        if run_start is not None:
            rx0 = viewport.x_min + run_start * dx
            polygons.append(((rx0, y0), (viewport.x_max, y0), (viewport.x_max, y1), (rx0, y1)))
        rows.append(tuple(row_cells))

    mask = RegionMask(
        x_min=viewport.x_min,
        x_max=viewport.x_max,
        y_min=viewport.y_min,
        y_max=viewport.y_max,
        rows=grid_n,
        cols=grid_n,
        cells=tuple(rows),
    )
    return mask, tuple(polygons)


def point_in_region(
    expressions: str | Expression | Sequence[str | Expression],
    x: float,
    y: float | None = None,
    *,
    parameters: Mapping[str, float] | None = None,
) -> bool:
    """Return True iff (x) or (x, y) satisfies every inequality/relation in expressions."""
    items = _coerce_items(expressions)
    bindings = dict(parameters) if parameters is not None else {}
    bindings["x"] = x
    if y is not None:
        bindings["y"] = y
    for item in items:
        relation, _ = _parse_relation(item)
        residual_ast, is_eq, strict = _normalize_inequality_residual(relation)
        compiled = compile_graph_expression(residual_ast)
        try:
            val = compiled.evaluate(bindings)
        except (ArithmeticError, ValueError, ZeroDivisionError):
            return False
        if is_eq:
            if abs(val) > 1e-9:
                return False
        elif strict:
            if not val < 0.0:
                return False
        elif not val <= 0.0:
            return False
    return True


def graph_region(
    inequalities: str | Expression | Sequence[str | Expression],
    viewport: Viewport,
    *,
    mask_resolution: int = 36,
) -> GraphScene:
    """Build a GraphScene for 1D number-line inequalities or 2D inequality regions/systems."""
    items = _coerce_items(inequalities)
    if not items:
        msg = "at least one inequality is required"
        raise ValueError(msg)

    parsed_items = [_parse_relation(item) for item in items]
    all_symbols: set[str] = set()
    for relation, _ in parsed_items:
        all_symbols.update(collect_symbols(relation))

    if "y" not in all_symbols and len(all_symbols) <= 1:
        var_name = next(iter(all_symbols), "x")
        return graph_number_line(items, viewport, variable=var_name)

    linear_planes = try_parse_linear_half_planes(items)
    if linear_planes is not None:
        clip = clip_half_planes(linear_planes, viewport)
        poly_tuple = (
            (tuple((float(vx), float(vy)) for vx, vy in clip.clipped_vertices),)
            if clip.clipped_vertices and not clip.is_empty
            else ()
        )
        verts_float = tuple((float(vx), float(vy)) for vx, vy in clip.true_vertices)
        verts_exact = tuple((str(vx), str(vy)) for vx, vy in clip.true_vertices)
        region = GraphRegion(
            expression=" and ".join(label for _, label in parsed_items),
            style_key=0,
            polygons=poly_tuple,
            boundaries=clip.boundaries,
            vertices=verts_float,
            exact_vertices=verts_exact,
            is_bounded=clip.is_bounded,
            is_empty=clip.is_empty,
        )
        vertex_markers = tuple(
            GraphMarker(kind="vertex", x=vx, y=vy, exactness="exact")
            for vx, vy in verts_float
            if viewport.x_min <= vx <= viewport.x_max and viewport.y_min <= vy <= viewport.y_max
        )
        return GraphScene(
            version=1,
            viewport=viewport,
            series=clip.boundaries,
            markers=vertex_markers,
            annotations=(),
            scene_kind="region",
            regions=(region,),
        )

    # General nonlinear 2D inequality system.
    evaluators: list[tuple[CompiledExpression, bool, bool]] = []
    boundaries: list[GraphSeries] = []
    for idx, (relation, label) in enumerate(parsed_items):
        residual_ast, is_eq, strict = _normalize_inequality_residual(relation)
        compiled = compile_graph_expression(residual_ast)
        evaluators.append((compiled, is_eq, strict))
        boundary_segments = sample_implicit(residual_ast, viewport)
        boundaries.append(
            GraphSeries(
                expression=label,
                style_key=idx,
                segments=boundary_segments,
                line_style="dashed" if strict else "solid",
                kind="boundary",
            )
        )
    mask, polygons = _extract_mask_polygons(evaluators, viewport, grid_n=mask_resolution)
    is_empty = not any(cell for row in mask.cells for cell in row)
    region = GraphRegion(
        expression=" and ".join(label for _, label in parsed_items),
        style_key=0,
        polygons=polygons,
        mask_grid=mask,
        boundaries=tuple(boundaries),
        is_empty=is_empty,
    )
    return GraphScene(
        version=1,
        viewport=viewport,
        series=tuple(boundaries),
        markers=(),
        annotations=(),
        scene_kind="region",
        regions=(region,),
    )
