"""Adaptive marching-squares sampler for implicit 2D relations F(x, y) = 0."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from stepsolver.ast import BinaryExpression, BinaryOperator, Expression, Relation, RelationOperator
from stepsolver.graph_eval import CompiledExpression, compile_graph_expression
from stepsolver.graph_model import GraphScene, GraphSeries, Viewport
from stepsolver.parser import parse_expression

if TYPE_CHECKING:
    from collections.abc import Mapping

type _GridVertex = tuple[int, int]
type _EdgeKey = tuple[_GridVertex, _GridVertex]

_BISECTION_ITERS = 28
_ZERO_TOLERANCE = 1e-12
_POLE_JUMP_THRESHOLD = 20.0
_POLE_RESIDUAL_LIMIT = 1e-3
_CASE_PAIRS: dict[int, tuple[tuple[int, int], ...]] = {
    0: (),
    1: ((3, 0),),
    2: ((0, 1),),
    3: ((3, 1),),
    4: ((1, 2),),
    5: ((3, 0), (1, 2)),
    6: ((0, 2),),
    7: ((3, 2),),
    8: ((2, 3),),
    9: ((0, 2),),
    10: ((0, 1), (2, 3)),
    11: ((1, 2),),
    12: ((1, 3),),
    13: ((0, 1),),
    14: ((3, 0),),
    15: (),
}
_SADDLE_ALT: dict[int, tuple[tuple[int, int], ...]] = {
    5: ((3, 2), (0, 1)),
    10: ((3, 0), (1, 2)),
}
_MASK_FOUR = 4
_MASK_EIGHT = 8
_MASK_FIVE = 5
_MASK_TEN = 10


def _implicit_residual_ast(source: str | Expression) -> tuple[Expression, str]:
    """Convert an implicit relation or expression into F(x, y) = lhs - rhs."""
    if isinstance(source, str):
        parsed = parse_expression(source, allow_implicit_multiplication=True)
        label = source
    else:
        parsed = source
        label = repr(source)
    if isinstance(parsed, Relation):
        if parsed.operator is not RelationOperator.EQUAL:
            msg = "implicit graphing requires an equality relation or residual expression"
            raise ValueError(msg)
        residual = BinaryExpression(
            operator=BinaryOperator.SUBTRACT,
            left=parsed.left,
            right=parsed.right,
        )
        return residual, label
    return parsed, label


def _safe_eval(
    compiled: CompiledExpression,
    x: float,
    y: float,
    x_var: str,
    y_var: str,
    params: Mapping[str, float],
) -> float | None:
    bindings = dict(params)
    bindings[x_var] = x
    bindings[y_var] = y
    try:
        value = compiled.evaluate(bindings)
    except (ArithmeticError, ValueError, ZeroDivisionError):
        return None
    return value if math.isfinite(value) else None


def _canonical_edge(a: _GridVertex, b: _GridVertex) -> _EdgeKey:
    return (a, b) if a <= b else (b, a)


def _refine_edge_root(
    compiled: CompiledExpression,
    p0: tuple[float, float],
    p1: tuple[float, float],
    v0: float,
    v1: float,
    x_var: str,
    y_var: str,
    params: Mapping[str, float],
) -> tuple[float, float] | None:
    """Locate the zero crossing along edge p0 -> p1 via bisection with pole rejection."""
    if abs(v0) <= _ZERO_TOLERANCE:
        return p0
    if abs(v1) <= _ZERO_TOLERANCE:
        return p1
    mid_x = 0.5 * (p0[0] + p1[0])
    mid_y = 0.5 * (p0[1] + p1[1])
    v_mid = _safe_eval(compiled, mid_x, mid_y, x_var, y_var, params)
    if v_mid is None:
        return None
    max_end = max(abs(v0), abs(v1))
    if max_end > _POLE_JUMP_THRESHOLD and abs(v_mid) > 2.0 * max_end:
        return None

    ax, ay, av = p0[0], p0[1], v0
    bx, by = p1[0], p1[1]
    for _ in range(_BISECTION_ITERS):
        mx = 0.5 * (ax + bx)
        my = 0.5 * (ay + by)
        mv = _safe_eval(compiled, mx, my, x_var, y_var, params)
        if mv is None:
            return None
        if abs(mv) <= _ZERO_TOLERANCE:
            return (mx, my)
        if (av > 0.0 and mv > 0.0) or (av < 0.0 and mv < 0.0):
            ax, ay, av = mx, my, mv
        else:
            bx, by = mx, my
    rx = 0.5 * (ax + bx)
    ry = 0.5 * (ay + by)
    rv = _safe_eval(compiled, rx, ry, x_var, y_var, params)
    if rv is None or abs(rv) > max(_POLE_RESIDUAL_LIMIT, 0.05 * max_end):
        return None
    return (rx, ry)


def _stitch_segments(
    raw_segments: list[tuple[_EdgeKey, _EdgeKey]],
    edge_points: dict[_EdgeKey, tuple[float, float]],
) -> tuple[tuple[tuple[float, float], ...], ...]:
    """Stitch micro-segments sharing canonical edge endpoints into continuous polylines."""
    if not raw_segments:
        return ()
    adjacency: dict[_EdgeKey, list[int]] = {}
    for seg_idx, (e0, e1) in enumerate(raw_segments):
        adjacency.setdefault(e0, []).append(seg_idx)
        adjacency.setdefault(e1, []).append(seg_idx)

    used = [False] * len(raw_segments)
    chains: list[tuple[tuple[float, float], ...]] = []

    def _trace(start_seg: int, start_edge: _EdgeKey) -> tuple[tuple[float, float], ...]:
        used[start_seg] = True
        a, b = raw_segments[start_seg]
        curr = b if a == start_edge else a
        keys = [start_edge, curr]
        while True:
            candidates = [idx for idx in adjacency.get(curr, ()) if not used[idx]]
            if not candidates:
                break
            nxt = candidates[0]
            used[nxt] = True
            na, nb = raw_segments[nxt]
            curr = nb if na == curr else na
            keys.append(curr)
            if curr == start_edge:
                break
        return tuple(edge_points[key] for key in keys)

    # First trace open chains starting at degree-1 endpoints.
    for edge, segs in adjacency.items():
        if len(segs) == 1 and not used[segs[0]]:
            chains.append(_trace(segs[0], edge))

    # Then trace remaining closed loops or branch leftovers.
    for seg_idx, (e0, _) in enumerate(raw_segments):
        if not used[seg_idx]:
            chains.append(_trace(seg_idx, e0))

    return tuple(chain for chain in chains if len(chain) >= 2)


def sample_implicit(
    relation_or_expr: str | Expression,
    viewport: Viewport,
    *,
    coarse_cells: int = 32,
    subdivisions: int = 4,
    variables: tuple[str, str] = ("x", "y"),
    parameters: Mapping[str, float] | None = None,
) -> tuple[tuple[tuple[float, float], ...], ...]:
    """Sample an implicit 2D curve F(x, y) = 0 using adaptive marching squares."""
    residual_ast, _ = _implicit_residual_ast(relation_or_expr)
    compiled = compile_graph_expression(residual_ast)
    params = dict(parameters) if parameters is not None else {}
    x_var, y_var = variables
    fine_cells = coarse_cells * subdivisions
    dx = (viewport.x_max - viewport.x_min) / fine_cells
    dy = (viewport.y_max - viewport.y_min) / fine_cells
    coarse_dx = (viewport.x_max - viewport.x_min) / coarse_cells
    coarse_dy = (viewport.y_max - viewport.y_min) / coarse_cells

    vertex_cache: dict[_GridVertex, float | None] = {}

    def _vertex_value(ix: int, iy: int) -> float | None:
        key = (ix, iy)
        if key not in vertex_cache:
            x = viewport.x_min + ix * dx
            y = viewport.y_min + iy * dy
            vertex_cache[key] = _safe_eval(compiled, x, y, x_var, y_var, params)
        return vertex_cache[key]

    def _vertex_point(ix: int, iy: int) -> tuple[float, float]:
        return (viewport.x_min + ix * dx, viewport.y_min + iy * dy)

    # Identify active coarse cells (sign change, near zero, or center sign flip).
    active_coarse: set[tuple[int, int]] = set()
    diag = math.hypot(coarse_dx, coarse_dy)
    for ci in range(coarse_cells):
        for cj in range(coarse_cells):
            ix0, iy0 = ci * subdivisions, cj * subdivisions
            ix1, iy1 = ix0 + subdivisions, iy0 + subdivisions
            vals = (
                _vertex_value(ix0, iy0),
                _vertex_value(ix1, iy0),
                _vertex_value(ix1, iy1),
                _vertex_value(ix0, iy1),
            )
            finite_vals = [v for v in vals if v is not None]
            if not finite_vals:
                continue
            has_pos = any(v >= 0.0 for v in finite_vals)
            has_neg = any(v <= 0.0 for v in finite_vals)
            center_x = viewport.x_min + (ci + 0.5) * coarse_dx
            center_y = viewport.y_min + (cj + 0.5) * coarse_dy
            center_v = _safe_eval(compiled, center_x, center_y, x_var, y_var, params)
            center_flip = (
                center_v is not None
                and ((center_v <= 0.0 and any(v > 0.0 for v in finite_vals))
                     or (center_v >= 0.0 and any(v < 0.0 for v in finite_vals)))
            )
            near_zero = min(abs(v) for v in finite_vals) <= max(1.0, diag * 2.0)
            if (has_pos and has_neg) or center_flip or near_zero or len(finite_vals) < _MASK_FOUR:
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        ni, nj = ci + di, cj + dj
                        if 0 <= ni < coarse_cells and 0 <= nj < coarse_cells:
                            active_coarse.add((ni, nj))

    edge_points: dict[_EdgeKey, tuple[float, float]] = {}
    raw_segments: list[tuple[_EdgeKey, _EdgeKey]] = []

    def _edge_point(va: _GridVertex, vb: _GridVertex, fa: float, fb: float) -> _EdgeKey | None:
        key = _canonical_edge(va, vb)
        if key not in edge_points:
            pt = _refine_edge_root(
                compiled,
                _vertex_point(*va),
                _vertex_point(*vb),
                fa,
                fb,
                x_var,
                y_var,
                params,
            )
            if pt is None:
                return None
            edge_points[key] = pt
        return key

    for ci, cj in sorted(active_coarse):
        for si in range(subdivisions):
            for sj in range(subdivisions):
                ix0 = ci * subdivisions + si
                iy0 = cj * subdivisions + sj
                ix1, iy1 = ix0 + 1, iy0 + 1
                v0 = _vertex_value(ix0, iy0)
                v1 = _vertex_value(ix1, iy0)
                v2 = _vertex_value(ix1, iy1)
                v3 = _vertex_value(ix0, iy1)
                if v0 is None or v1 is None or v2 is None or v3 is None:
                    continue
                mask = (
                    (1 if v0 >= 0.0 else 0)
                    | (2 if v1 >= 0.0 else 0)
                    | (_MASK_FOUR if v2 >= 0.0 else 0)
                    | (_MASK_EIGHT if v3 >= 0.0 else 0)
                )
                if mask in {0, 15}:
                    continue
                pairs = _CASE_PAIRS[mask]
                if mask in {_MASK_FIVE, _MASK_TEN}:
                    xm = viewport.x_min + (ix0 + 0.5) * dx
                    ym = viewport.y_min + (iy0 + 0.5) * dy
                    vm = _safe_eval(compiled, xm, ym, x_var, y_var, params)
                    if vm is not None and ((mask == _MASK_FIVE and vm < 0.0) or (mask == _MASK_TEN and vm >= 0.0)):
                        pairs = _SADDLE_ALT[mask]

                corners: tuple[tuple[_GridVertex, float], ...] = (
                    ((ix0, iy0), v0),
                    ((ix1, iy0), v1),
                    ((ix1, iy1), v2),
                    ((ix0, iy1), v3),
                )
                edge_defs = (
                    (corners[0], corners[1]),
                    (corners[1], corners[2]),
                    (corners[3], corners[2]),
                    (corners[0], corners[3]),
                )
                for e_a, e_b in pairs:
                    (va, fa), (vb, fb) = edge_defs[e_a]
                    (vc, fc), (vd, fd) = edge_defs[e_b]
                    ka = _edge_point(va, vb, fa, fb)
                    kb = _edge_point(vc, vd, fc, fd)
                    if ka is not None and kb is not None and ka != kb:
                        raw_segments.append((ka, kb))

    return _stitch_segments(raw_segments, edge_points)


def graph_implicit(
    relation_or_expr: str | Expression | list[str],
    viewport: Viewport,
    *,
    parameters: Mapping[str, float] | None = None,
) -> GraphScene:
    """Build a GraphScene for one or more implicit 2D relations."""
    items: list[str | Expression] = (
        list(relation_or_expr) if isinstance(relation_or_expr, list) else [relation_or_expr]
    )
    series: list[GraphSeries] = []
    for style_key, item in enumerate(items):
        _, label = _implicit_residual_ast(item)
        segments = sample_implicit(item, viewport, parameters=parameters)
        series.append(
            GraphSeries(
                expression=label,
                style_key=style_key,
                segments=segments,
                line_style="solid",
                kind="implicit",
            )
        )
    param_items = tuple(sorted((parameters or {}).items()))
    return GraphScene(
        version=1,
        viewport=viewport,
        series=tuple(series),
        markers=(),
        annotations=(),
        scene_kind="implicit",
        parameters=param_items,
    )
