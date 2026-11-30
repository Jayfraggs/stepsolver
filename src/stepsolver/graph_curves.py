"""Piecewise functions, adaptive parametric/polar curves, and ODE direction fields."""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import sympy as sp

from stepsolver.ast import Expression, FunctionCall, Relation, SequenceExpression
from stepsolver.formatter import format_expression
from stepsolver.graph_eval import CompiledExpression, compile_graph_expression
from stepsolver.graph_model import (
    DirectionField,
    DirectionFieldVector,
    GraphMarker,
    GraphScene,
    GraphSeries,
    Viewport,
)
from stepsolver.parser import parse_expression
from stepsolver.sympy_conversion import SympyConverter

_EPSILON = 1e-9
_TURNING_COS_THRESHOLD = 0.94  # ~20 degrees turning angle triggers cusp/loop refinement
_MAX_RECURSION_DEPTH = 5
_MIN_DT_RATIO = 1e-5
_JUMP_GUARD_FACTOR = 4.0
_CHAIN_TOKEN_PATTERN = re.compile(r"(<=|>=|<|>|!=|=)")


@dataclass(frozen=True, slots=True, kw_only=True)
class PiecewiseBranch:
    """One branch of a piecewise real function."""

    expression: str
    condition: str


@dataclass(frozen=True, slots=True)
class _IntervalSpec:
    start: float
    end: float
    start_closed: bool
    end_closed: bool


def _condition_to_sympy_set(condition: str, variable: str, covered: sp.Set) -> sp.Set:
    """Convert a branch condition string into a real SymPy Set."""
    stripped = condition.strip().lower()
    if stripped in {"otherwise", "else", "true", "all"}:
        return sp.Complement(sp.S.Reals, covered)

    sym = sp.Symbol(variable, real=True)
    if " and " in stripped:
        result: sp.Set = sp.S.Reals
        for part in stripped.split(" and "):
            result = sp.Intersection(result, _condition_to_sympy_set(part, variable, sp.S.EmptySet))
        return result
    if " or " in stripped:
        result_or: sp.Set = sp.S.EmptySet
        for part in stripped.split(" or "):
            result_or = sp.Union(result_or, _condition_to_sympy_set(part, variable, sp.S.EmptySet))
        return result_or

    # Support chained inequalities like "0 <= x < 2".
    tokens = _CHAIN_TOKEN_PATTERN.split(condition.strip())
    op_count = sum(1 for tok in tokens if tok in {"<=", ">=", "<", ">", "!=", "="})
    if op_count >= 2:
        parts_and: list[str] = []
        # tokens = [expr0, op0, expr1, op1, expr2, ...]
        for idx in range(0, len(tokens) - 2, 2):
            parts_and.append(f"{tokens[idx].strip()} {tokens[idx + 1]} {tokens[idx + 2].strip()}")
        combined: sp.Set = sp.S.Reals
        for sub in parts_and:
            combined = sp.Intersection(combined, _condition_to_sympy_set(sub, variable, sp.S.EmptySet))
        return combined

    parsed = parse_expression(condition, allow_implicit_multiplication=True)
    if not isinstance(parsed, Relation):
        msg = f"piecewise condition must be a relation, got {condition!r}"
        raise ValueError(msg)
    converter = SympyConverter()
    left_s = converter.to_sympy(parsed.left)
    right_s = converter.to_sympy(parsed.right)
    rel_map = {
        "<": sp.Lt(left_s, right_s),
        "<=": sp.Le(left_s, right_s),
        ">": sp.Gt(left_s, right_s),
        ">=": sp.Ge(left_s, right_s),
        "=": sp.Eq(left_s, right_s),
        "!=": sp.Ne(left_s, right_s),
    }
    return sp.solveset(rel_map[parsed.operator.value], sym, domain=sp.S.Reals)


def _sympy_set_to_intervals(sym_set: sp.Set) -> tuple[list[_IntervalSpec], list[float]]:
    """Decompose a real SymPy set into intervals and isolated singleton points."""
    intervals: list[_IntervalSpec] = []
    points: list[float] = []
    items = list(sym_set.args) if isinstance(sym_set, sp.Union) else [sym_set]
    for item in items:
        if isinstance(item, sp.Interval):
            lo = -math.inf if item.start == -sp.oo else float(str(sp.N(item.start, 15)))
            hi = math.inf if item.end == sp.oo else float(str(sp.N(item.end, 15)))
            intervals.append(
                _IntervalSpec(
                    start=lo,
                    end=hi,
                    start_closed=not bool(item.left_open) if math.isfinite(lo) else False,
                    end_closed=not bool(item.right_open) if math.isfinite(hi) else False,
                )
            )
        elif isinstance(item, sp.FiniteSet):
            for elem in item:
                points.append(float(str(sp.N(elem, 15))))
    intervals.sort(key=lambda iv: iv.start)
    points.sort()
    return intervals, points


def _sample_branch_interval(
    compiled: CompiledExpression,
    x_start: float,
    x_end: float,
    viewport: Viewport,
    variable: str,
    samples: int = 121,
) -> tuple[tuple[tuple[float, float], ...], ...]:
    """Sample one explicit branch on [x_start, x_end] clipped to viewport."""
    if x_end <= x_start:
        return ()
    segments: list[list[tuple[float, float]]] = [[]]
    previous: tuple[float, float] | None = None
    jump_limit = max(10.0, (viewport.y_max - viewport.y_min) * 0.35)
    for idx in range(samples):
        x = x_start + (x_end - x_start) * idx / (samples - 1)
        try:
            y = compiled.evaluate({variable: x})
        except (ArithmeticError, ValueError, ZeroDivisionError):
            if segments[-1]:
                segments.append([])
            previous = None
            continue
        if not (viewport.y_min - 1.0 <= y <= viewport.y_max + 1.0):
            if segments[-1]:
                segments.append([])
            previous = None
            continue
        pt = (x, y)
        if previous is not None and abs(y - previous[1]) > jump_limit:
            segments.append([])
        segments[-1].append(pt)
        previous = pt
    return tuple(tuple(seg) for seg in segments if len(seg) >= 2)


def graph_piecewise(
    branches: Sequence[PiecewiseBranch | tuple[str, str]],
    viewport: Viewport,
    *,
    variable: str = "x",
) -> GraphScene:
    """Build a GraphScene for a piecewise function with open/closed endpoint markers."""
    normalized = [
        branch if isinstance(branch, PiecewiseBranch) else PiecewiseBranch(expression=branch[0], condition=branch[1])
        for branch in branches
    ]
    if not normalized:
        msg = "piecewise graph requires at least one branch"
        raise ValueError(msg)

    covered: sp.Set = sp.S.EmptySet
    series_list: list[GraphSeries] = []
    closed_points: dict[tuple[float, float], GraphMarker] = {}
    open_points: dict[tuple[float, float], GraphMarker] = {}

    for branch_idx, branch in enumerate(normalized):
        compiled = compile_graph_expression(branch.expression)
        branch_set = _condition_to_sympy_set(branch.condition, variable, covered)
        covered = sp.Union(covered, branch_set)
        intervals, singletons = _sympy_set_to_intervals(branch_set)

        branch_segments: list[tuple[tuple[float, float], ...]] = []
        for iv in intervals:
            lo = max(iv.start, viewport.x_min)
            hi = min(iv.end, viewport.x_max)
            if lo < hi:
                branch_segments.extend(_sample_branch_interval(compiled, lo, hi, viewport, variable))

            for bound, is_closed in ((iv.start, iv.start_closed), (iv.end, iv.end_closed)):
                if not math.isfinite(bound) or not (viewport.x_min <= bound <= viewport.x_max):
                    continue
                try:
                    y_val = compiled.evaluate({variable: bound})
                except (ArithmeticError, ValueError, ZeroDivisionError):
                    continue
                if not (viewport.y_min <= y_val <= viewport.y_max):
                    continue
                key = (round(bound, 9), round(y_val, 9))
                if is_closed:
                    closed_points[key] = GraphMarker(
                        kind="closed_endpoint",
                        x=bound,
                        y=y_val,
                        exactness="exact",
                        analysis_ref=f"branch-{branch_idx}",
                    )
                else:
                    open_points[key] = GraphMarker(
                        kind="open_endpoint",
                        x=bound,
                        y=y_val,
                        exactness="exact",
                        analysis_ref=f"branch-{branch_idx}",
                    )

        for pt_x in singletons:
            if not (viewport.x_min <= pt_x <= viewport.x_max):
                continue
            try:
                pt_y = compiled.evaluate({variable: pt_x})
            except (ArithmeticError, ValueError, ZeroDivisionError):
                continue
            if viewport.y_min <= pt_y <= viewport.y_max:
                key = (round(pt_x, 9), round(pt_y, 9))
                closed_points[key] = GraphMarker(
                    kind="closed_endpoint",
                    x=pt_x,
                    y=pt_y,
                    exactness="exact",
                    analysis_ref=f"branch-{branch_idx}",
                )

        series_list.append(
            GraphSeries(
                expression=f"{branch.expression} if {branch.condition}",
                style_key=branch_idx,
                segments=tuple(branch_segments),
                line_style="solid",
                kind="piecewise",
            )
        )

    # A closed endpoint at the exact same (x, y) supersedes an open endpoint from an adjacent branch.
    markers: list[GraphMarker] = list(closed_points.values())
    for key, marker in open_points.items():
        if key not in closed_points:
            markers.append(marker)
    markers.sort(key=lambda m: (m.x, m.y, m.kind))

    return GraphScene(
        version=1,
        viewport=viewport,
        series=tuple(series_list),
        markers=tuple(markers),
        annotations=(),
        scene_kind="piecewise",
    )


def _auto_viewport_from_points(points: Sequence[tuple[float, float]]) -> Viewport:
    if not points:
        return Viewport(x_min=-10.0, x_max=10.0, y_min=-10.0, y_max=10.0)
    xs = [pt[0] for pt in points]
    ys = [pt[1] for pt in points]
    x_lo, x_hi = min(xs), max(xs)
    y_lo, y_hi = min(ys), max(ys)
    x_pad = max(1.0, 0.15 * (x_hi - x_lo))
    y_pad = max(1.0, 0.15 * (y_hi - y_lo))
    return Viewport(
        x_min=x_lo - x_pad,
        x_max=x_hi + x_pad,
        y_min=y_lo - y_pad,
        y_max=y_hi + y_pad,
    )


def _adaptive_parametric_samples(
    eval_pt: Callable[[float], tuple[float, float] | None],
    t_min: float,
    t_max: float,
    *,
    initial_steps: int = 96,
    max_depth: int = _MAX_RECURSION_DEPTH,
) -> list[list[tuple[float, float]]]:
    """Adaptively sample a 2D curve (x(t), y(t)) in parameter t, safe for cusps & loops."""
    typed_fn = eval_pt

    span = t_max - t_min
    min_dt = span * _MIN_DT_RATIO
    coarse_ts = [t_min + span * idx / initial_steps for idx in range(initial_steps + 1)]
    samples: list[tuple[float, tuple[float, float] | None]] = []

    def _subdivide(
        t0: float,
        p0: tuple[float, float] | None,
        t1: float,
        p1: tuple[float, float] | None,
        depth: int,
    ) -> list[tuple[float, tuple[float, float] | None]]:
        if depth >= max_depth or (t1 - t0) <= min_dt:
            return [(t0, p0)]
        tm = 0.5 * (t0 + t1)
        pm = typed_fn(tm)
        if p0 is None or p1 is None or pm is None:
            # Refine near domain boundaries/poles unless all three fail.
            if p0 is None and p1 is None and pm is None:
                return [(t0, None)]
            return _subdivide(t0, p0, tm, pm, depth + 1) + _subdivide(tm, pm, t1, p1, depth + 1)

        # Check chord deviation & turning angle at midpoint.
        mid_x = 0.5 * (p0[0] + p1[0])
        mid_y = 0.5 * (p0[1] + p1[1])
        chord_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        deviation = math.hypot(pm[0] - mid_x, pm[1] - mid_y)
        v1x, v1y = pm[0] - p0[0], pm[1] - p0[1]
        v2x, v2y = p1[0] - pm[0], p1[1] - pm[1]
        n1 = math.hypot(v1x, v1y)
        n2 = math.hypot(v2x, v2y)
        sharp_turn = False
        if n1 > _EPSILON and n2 > _EPSILON:
            cos_angle = (v1x * v2x + v1y * v2y) / (n1 * n2)
            sharp_turn = cos_angle < _TURNING_COS_THRESHOLD
        needs_refine = (
            (chord_len > 0.25)
            or (chord_len > 1e-4 and deviation > 0.02 * max(chord_len, 1e-3))
            or (sharp_turn and chord_len > 0.01)
        )
        if needs_refine:
            return _subdivide(t0, p0, tm, pm, depth + 1) + _subdivide(tm, pm, t1, p1, depth + 1)
        return [(t0, p0)]

    coarse_pts = [typed_fn(t) for t in coarse_ts]
    for idx in range(initial_steps):
        samples.extend(
            _subdivide(coarse_ts[idx], coarse_pts[idx], coarse_ts[idx + 1], coarse_pts[idx + 1], 0)
        )
    samples.append((t_max, coarse_pts[-1]))

    # Estimate typical step size to detect true pole blowup jumps without splitting smooth loops.
    step_lengths: list[float] = []
    for idx in range(len(samples) - 1):
        p_cur = samples[idx][1]
        p_nxt = samples[idx + 1][1]
        if p_cur is not None and p_nxt is not None:
            step_lengths.append(math.hypot(p_nxt[0] - p_cur[0], p_nxt[1] - p_cur[1]))
    median_step = sorted(step_lengths)[len(step_lengths) // 2] if step_lengths else 1.0
    jump_threshold = max(20.0, median_step * _JUMP_GUARD_FACTOR * 10.0)

    segments: list[list[tuple[float, float]]] = [[]]
    prev: tuple[float, float] | None = None
    for _, pt in samples:
        if pt is None:
            if segments[-1]:
                segments.append([])
            prev = None
            continue
        if prev is not None and math.hypot(pt[0] - prev[0], pt[1] - prev[1]) > jump_threshold:
            segments.append([])
        segments[-1].append(pt)
        prev = pt
    return [seg for seg in segments if len(seg) >= 2]


def graph_parametric(
    x_expr: str | Expression,
    y_expr: str | Expression,
    t_min: float,
    t_max: float,
    viewport: Viewport | None = None,
    *,
    parameter: str = "t",
    parameters: Mapping[str, float] | None = None,
) -> GraphScene:
    """Graph a parametric curve (x(t), y(t)) over [t_min, t_max]."""
    if t_max <= t_min:
        msg = "parametric range must satisfy t_min < t_max"
        raise ValueError(msg)
    compiled_x = compile_graph_expression(x_expr)
    compiled_y = compile_graph_expression(y_expr)
    base_params = dict(parameters) if parameters is not None else {}

    def _eval(t_val: float) -> tuple[float, float] | None:
        bindings = dict(base_params)
        bindings[parameter] = t_val
        try:
            xv = compiled_x.evaluate(bindings)
            yv = compiled_y.evaluate(bindings)
        except (ArithmeticError, ValueError, ZeroDivisionError):
            return None
        return (xv, yv) if (math.isfinite(xv) and math.isfinite(yv)) else None

    raw_segments = _adaptive_parametric_samples(_eval, float(t_min), float(t_max))
    all_pts = [pt for seg in raw_segments for pt in seg]
    target_viewport = viewport if viewport is not None else _auto_viewport_from_points(all_pts)

    # Clip segments to viewport with small margin without losing curve continuity inside viewport.
    clipped: list[tuple[tuple[float, float], ...]] = []
    margin_x = 0.25 * (target_viewport.x_max - target_viewport.x_min)
    margin_y = 0.25 * (target_viewport.y_max - target_viewport.y_min)
    for seg in raw_segments:
        current: list[tuple[float, float]] = []
        for x, y in seg:
            in_box = (
                target_viewport.x_min - margin_x <= x <= target_viewport.x_max + margin_x
                and target_viewport.y_min - margin_y <= y <= target_viewport.y_max + margin_y
            )
            if in_box:
                current.append((x, y))
            elif len(current) >= 2:
                clipped.append(tuple(current))
                current = []
            else:
                current = []
        if len(current) >= 2:
            clipped.append(tuple(current))

    x_label = x_expr if isinstance(x_expr, str) else repr(x_expr)
    y_label = y_expr if isinstance(y_expr, str) else repr(y_expr)
    series = GraphSeries(
        expression=f"({x_label}, {y_label})",
        style_key=0,
        segments=tuple(clipped),
        line_style="solid",
        kind="parametric",
        parameter_range=(float(t_min), float(t_max)),
    )
    return GraphScene(
        version=1,
        viewport=target_viewport,
        series=(series,),
        markers=(),
        annotations=(),
        scene_kind="parametric",
        parameters=tuple(sorted(base_params.items())),
    )


def graph_polar(
    r_expr: str | Expression,
    theta_min: float = 0.0,
    theta_max: float = 2.0 * math.pi,
    viewport: Viewport | None = None,
    *,
    parameter: str = "theta",
    parameters: Mapping[str, float] | None = None,
) -> GraphScene:
    """Graph a polar curve r = f(theta) over [theta_min, theta_max]."""
    if theta_max <= theta_min:
        msg = "polar range must satisfy theta_min < theta_max"
        raise ValueError(msg)
    compiled_r = compile_graph_expression(r_expr)
    base_params = dict(parameters) if parameters is not None else {}

    def _eval(theta: float) -> tuple[float, float] | None:
        bindings = dict(base_params)
        bindings[parameter] = theta
        bindings.setdefault("t", theta)
        try:
            r_val = compiled_r.evaluate(bindings)
        except (ArithmeticError, ValueError, ZeroDivisionError):
            return None
        if not math.isfinite(r_val) or abs(r_val) > 1e6:
            return None
        return (r_val * math.cos(theta), r_val * math.sin(theta))

    raw_segments = _adaptive_parametric_samples(_eval, float(theta_min), float(theta_max))
    all_pts = [pt for seg in raw_segments for pt in seg]
    target_viewport = viewport if viewport is not None else _auto_viewport_from_points(all_pts)

    margin_x = 0.25 * (target_viewport.x_max - target_viewport.x_min)
    margin_y = 0.25 * (target_viewport.y_max - target_viewport.y_min)
    clipped: list[tuple[tuple[float, float], ...]] = []
    for seg in raw_segments:
        current: list[tuple[float, float]] = []
        for x, y in seg:
            in_box = (
                target_viewport.x_min - margin_x <= x <= target_viewport.x_max + margin_x
                and target_viewport.y_min - margin_y <= y <= target_viewport.y_max + margin_y
            )
            if in_box:
                current.append((x, y))
            elif len(current) >= 2:
                clipped.append(tuple(current))
                current = []
            else:
                current = []
        if len(current) >= 2:
            clipped.append(tuple(current))

    r_label = r_expr if isinstance(r_expr, str) else repr(r_expr)
    series = GraphSeries(
        expression=f"r = {r_label}",
        style_key=0,
        segments=tuple(clipped),
        line_style="solid",
        kind="polar",
        parameter_range=(float(theta_min), float(theta_max)),
    )
    return GraphScene(
        version=1,
        viewport=target_viewport,
        series=(series,),
        markers=(),
        annotations=(),
        scene_kind="polar",
        parameters=tuple(sorted(base_params.items())),
    )


def _extract_ode_rhs(ode_expression: str | Expression) -> tuple[Expression, str]:
    """Accept 'f(x, y)', 'dy/dx = f(x, y)', or \"y' = f(x, y)\" and return RHS AST."""
    if isinstance(ode_expression, str):
        text = ode_expression.strip()
        if "=" in text:
            lhs_text, rhs_text = text.split("=", 1)
            lhs_clean = lhs_text.replace(" ", "").lower()
            if lhs_clean in {"dy/dx", "y'", "y_prime", "dydx"}:
                return parse_expression(rhs_text, allow_implicit_multiplication=True), text
        return parse_expression(text, allow_implicit_multiplication=True), text
    if isinstance(ode_expression, Relation):
        return ode_expression.right, repr(ode_expression)
    return ode_expression, repr(ode_expression)


def graph_direction_field(
    ode_expression: str | Expression,
    viewport: Viewport,
    *,
    rows: int = 15,
    cols: int = 15,
    length_scale: float = 0.6,
    parameters: Mapping[str, float] | None = None,
) -> GraphScene:
    """Compute a slope direction field for a first-order ODE dy/dx = f(x, y)."""
    if rows <= 0 or cols <= 0:
        msg = "direction field rows and cols must be positive"
        raise ValueError(msg)
    rhs_ast, label = _extract_ode_rhs(ode_expression)
    compiled = compile_graph_expression(rhs_ast)
    base_params = dict(parameters) if parameters is not None else {}

    cell_w = (viewport.x_max - viewport.x_min) / cols
    cell_h = (viewport.y_max - viewport.y_min) / rows
    seg_len = min(cell_w, cell_h) * length_scale

    vectors: list[DirectionFieldVector] = []
    segments: list[tuple[tuple[float, float], ...]] = []
    for r_idx in range(rows):
        y = viewport.y_min + (r_idx + 0.5) * cell_h
        for c_idx in range(cols):
            x = viewport.x_min + (c_idx + 0.5) * cell_w
            bindings = dict(base_params)
            bindings["x"] = x
            bindings["y"] = y
            try:
                slope = compiled.evaluate(bindings)
            except ZeroDivisionError:
                vectors.append(DirectionFieldVector(x=x, y=y, dx=0.0, dy=seg_len, slope=None))
                segments.append(((x, y - 0.5 * seg_len), (x, y + 0.5 * seg_len)))
                continue
            except (ArithmeticError, ValueError):
                continue
            if not math.isfinite(slope):
                continue
            norm = math.hypot(1.0, slope)
            dx = seg_len / norm
            dy = slope * dx
            vectors.append(DirectionFieldVector(x=x, y=y, dx=dx, dy=dy, slope=slope))
            segments.append(((x - 0.5 * dx, y - 0.5 * dy), (x + 0.5 * dx, y + 0.5 * dy)))

    field = DirectionField(expression=label, vectors=tuple(vectors), rows=rows, cols=cols)
    series = GraphSeries(
        expression=label,
        style_key=0,
        segments=tuple(segments),
        line_style="solid",
        kind="direction_field",
    )
    return GraphScene(
        version=1,
        viewport=viewport,
        series=(series,),
        markers=(),
        annotations=(),
        scene_kind="direction_field",
        direction_field=field,
        parameters=tuple(sorted(base_params.items())),
    )


def parse_piecewise_call(call: FunctionCall) -> tuple[PiecewiseBranch, ...]:
    """Extract PiecewiseBranch entries from piecewise((expr, cond), ...) syntax."""
    branches: list[PiecewiseBranch] = []
    pair_len = 2
    for arg in call.arguments:
        if not isinstance(arg, SequenceExpression) or len(arg.items) != pair_len:
            msg = "piecewise arguments must be (expression, condition) pairs"
            raise ValueError(msg)
        expr_ast, cond_ast = arg.items
        branches.append(
            PiecewiseBranch(
                expression=format_expression(expr_ast),
                condition=format_expression(cond_ast),
            )
        )
    return tuple(branches)
