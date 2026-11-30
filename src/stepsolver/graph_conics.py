"""Conic section identification from general form and analytic curve generation."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import sympy as sp

from stepsolver.ast import BinaryExpression, BinaryOperator, Expression, Relation, RelationOperator
from stepsolver.graph_model import (
    ConicInfo,
    GraphAnnotation,
    GraphMarker,
    GraphScene,
    GraphSeries,
    Viewport,
)
from stepsolver.parser import parse_expression
from stepsolver.sympy_conversion import SympyConverter

_EPSILON = 1e-10
_COEFF_COUNT = 6
_CONIC_DEGREE = 2


@dataclass(frozen=True, slots=True, kw_only=True)
class _ConicGeometry:
    center: tuple[float, float] = (0.0, 0.0)
    rx: float = 0.0
    ry: float = 0.0
    a: float = 0.0
    b: float = 0.0
    p4: float = 0.0
    vertex: tuple[float, float] = (0.0, 0.0)
    u: tuple[float, float] = (1.0, 0.0)
    v: tuple[float, float] = (0.0, 1.0)
    asym_dirs: tuple[tuple[float, float], tuple[float, float]] = ((1.0, 1.0), (1.0, -1.0))
    lines: tuple[tuple[float, float], ...] = ()
    parallel_origins: tuple[tuple[float, float], ...] = ()


def _fmt_num(value: float) -> str:
    cleaned = 0.0 if abs(value) < 1e-11 else value
    if abs(cleaned - round(cleaned)) < 1e-9:
        return str(int(round(cleaned)))
    return f"{cleaned:.4g}"


def _fmt_shift(var: str, center: float) -> str:
    if abs(center) < 1e-9:
        return var
    if center > 0:
        return f"({var} - {_fmt_num(center)})"
    return f"({var} + {_fmt_num(-center)})"


def _line_equation_string(px: float, py: float, dx: float, dy: float) -> str:
    """Return a clean line equation string passing through (px, py) with direction (dx, dy)."""
    if abs(dx) < 1e-9:
        return f"x = {_fmt_num(px)}"
    slope = dy / dx
    intercept = py - slope * px
    if abs(slope) < 1e-9:
        return f"y = {_fmt_num(intercept)}"
    slope_str = (
        ""
        if abs(slope - 1.0) < 1e-9
        else ("-" if abs(slope + 1.0) < 1e-9 else f"{_fmt_num(slope)}*")
    )
    if abs(intercept) < 1e-9:
        return f"y = {slope_str}x"
    sign = "+" if intercept > 0 else "-"
    return f"y = {slope_str}x {sign} {_fmt_num(abs(intercept))}"


def _extract_conic_coefficients(
    equation_or_coeffs: str | Expression | Sequence[float],
    variables: tuple[str, str] = ("x", "y"),
) -> tuple[tuple[float, float, float, float, float, float], str]:
    """Extract (A, B, C, D, E, F) for Ax^2 + Bxy + Cy^2 + Dx + Ey + F = 0."""
    if isinstance(equation_or_coeffs, str):
        parsed = parse_expression(equation_or_coeffs, allow_implicit_multiplication=True)
        label = equation_or_coeffs
    elif isinstance(equation_or_coeffs, Sequence):
        if len(equation_or_coeffs) != _COEFF_COUNT:
            msg = "conic coefficients must have 6 values (A, B, C, D, E, F)"
            raise ValueError(msg)
        vals = [float(v) for v in equation_or_coeffs]
        a, b, c, d, e, f = vals[0], vals[1], vals[2], vals[3], vals[4], vals[5]
        return (a, b, c, d, e, f), f"{a}x^2+{b}xy+{c}y^2+{d}x+{e}y+{f}=0"
    else:
        parsed = equation_or_coeffs
        label = repr(equation_or_coeffs)

    if isinstance(parsed, Relation):
        if parsed.operator is not RelationOperator.EQUAL:
            msg = "conic equation must use '=' or be a residual expression"
            raise ValueError(msg)
        residual: Expression = BinaryExpression(
            operator=BinaryOperator.SUBTRACT,
            left=parsed.left,
            right=parsed.right,
        )
    else:
        residual = parsed

    converter = SympyConverter()
    x_sym = sp.Symbol(variables[0], real=True)
    y_sym = sp.Symbol(variables[1], real=True)
    sym_expr = sp.expand(converter.to_sympy(residual))
    if not sym_expr.free_symbols.issubset({x_sym, y_sym}):
        msg = "conic equation can only reference x and y"
        raise ValueError(msg)
    try:
        poly = sp.Poly(sym_expr, (x_sym, y_sym))
    except sp.PolynomialError as error:
        msg = "conic equation must be a degree-2 polynomial in x and y"
        raise ValueError(msg) from error
    if poly.total_degree() != _CONIC_DEGREE:
        msg = f"conic equation must have total degree 2, got {poly.total_degree()}"
        raise ValueError(msg)

    a = float(str(sp.N(poly.coeff_monomial(x_sym**2), 15)))
    b = float(str(sp.N(poly.coeff_monomial(x_sym * y_sym), 15)))
    c = float(str(sp.N(poly.coeff_monomial(y_sym**2), 15)))
    d = float(str(sp.N(poly.coeff_monomial(x_sym), 15)))
    e = float(str(sp.N(poly.coeff_monomial(y_sym), 15)))
    f = float(str(sp.N(poly.coeff_monomial(1), 15)))
    return (a, b, c, d, e, f), label


def _analyze_from_coeffs(
    coeffs: tuple[float, float, float, float, float, float],
) -> tuple[ConicInfo, _ConicGeometry]:
    """Classify a conic and return ConicInfo plus internal geometry parameters."""
    a, b, c, d, e, f = coeffs
    disc = b * b - 4.0 * a * c
    theta = 0.0 if abs(b) <= _EPSILON else 0.5 * math.atan2(b, a - c)
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)
    e1 = (cos_t, sin_t)
    e2 = (-sin_t, cos_t)

    ap = a * cos_t * cos_t + b * cos_t * sin_t + c * sin_t * sin_t
    cp = a * sin_t * sin_t - b * cos_t * sin_t + c * cos_t * cos_t
    dp = d * cos_t + e * sin_t
    ep = -d * sin_t + e * cos_t
    fp = f

    if abs(disc) > _EPSILON:
        hp = -dp / (2.0 * ap)
        kp = -ep / (2.0 * cp)
        cx = hp * e1[0] + kp * e2[0]
        cy = hp * e1[1] + kp * e2[1]
        center = (cx, cy)
        rhs = -fp + ap * hp * hp + cp * kp * kp

        if disc < 0.0:
            if ap < 0.0:
                ap, cp, rhs = -ap, -cp, -rhs
            if rhs < -_EPSILON:
                info = ConicInfo(
                    kind="degenerate_empty",
                    general_coefficients=coeffs,
                    discriminant=disc,
                    rotation_radians=theta,
                    standard_form="empty set (no real points)",
                    center=center,
                    vertices=(),
                    foci=(),
                    eccentricity=None,
                    asymptotes=(),
                )
                return info, _ConicGeometry()
            if abs(rhs) <= _EPSILON:
                info = ConicInfo(
                    kind="degenerate_point",
                    general_coefficients=coeffs,
                    discriminant=disc,
                    rotation_radians=theta,
                    standard_form=f"{_fmt_shift('x', cx)}^2 + {_fmt_shift('y', cy)}^2 = 0",
                    center=center,
                    vertices=(center,),
                    foci=(),
                    eccentricity=None,
                    asymptotes=(),
                )
                return info, _ConicGeometry(center=center)
            rx = math.sqrt(rhs / ap)
            ry = math.sqrt(rhs / cp)
            if abs(rx - ry) <= 1e-9 * max(1.0, rx):
                r = 0.5 * (rx + ry)
                std = f"{_fmt_shift('x', cx)}^2 + {_fmt_shift('y', cy)}^2 = {_fmt_num(r * r)}"
                vertices: tuple[tuple[float, float], ...] = (
                    (cx + r, cy),
                    (cx - r, cy),
                    (cx, cy + r),
                    (cx, cy - r),
                )
                info = ConicInfo(
                    kind="circle",
                    general_coefficients=coeffs,
                    discriminant=disc,
                    rotation_radians=0.0,
                    standard_form=std,
                    center=center,
                    vertices=vertices,
                    foci=(center,),
                    eccentricity=0.0,
                    asymptotes=(),
                    semi_axes=(r, r),
                )
                return info, _ConicGeometry(center=center, rx=r, ry=r, u=(1.0, 0.0), v=(0.0, 1.0))

            if rx >= ry:
                major, minor, u_vec, v_vec = rx, ry, e1, e2
            else:
                major, minor, u_vec, v_vec = ry, rx, e2, (-e1[0], -e1[1])
            focal_c = math.sqrt(max(0.0, major * major - minor * minor))
            ecc = focal_c / major
            vertices = (
                (cx - major * u_vec[0], cy - major * u_vec[1]),
                (cx + major * u_vec[0], cy + major * u_vec[1]),
            )
            foci = (
                (cx - focal_c * u_vec[0], cy - focal_c * u_vec[1]),
                (cx + focal_c * u_vec[0], cy + focal_c * u_vec[1]),
            )
            x_term = "x'" if abs(theta) > _EPSILON else "x"
            y_term = "y'" if abs(theta) > _EPSILON else "y"
            x_c = hp if abs(theta) > _EPSILON else cx
            y_c = kp if abs(theta) > _EPSILON else cy
            std = (
                f"{_fmt_shift(x_term, x_c)}^2/{_fmt_num(rx * rx)} + "
                f"{_fmt_shift(y_term, y_c)}^2/{_fmt_num(ry * ry)} = 1"
            )
            info = ConicInfo(
                kind="ellipse",
                general_coefficients=coeffs,
                discriminant=disc,
                rotation_radians=theta,
                standard_form=std,
                center=center,
                vertices=vertices,
                foci=foci,
                eccentricity=ecc,
                asymptotes=(),
                semi_axes=(major, minor),
            )
            return info, _ConicGeometry(center=center, rx=major, ry=minor, u=u_vec, v=v_vec)

        if abs(rhs) <= _EPSILON:
            slope_r = math.sqrt(abs(ap / cp))
            d1 = (e1[0] + slope_r * e2[0], e1[1] + slope_r * e2[1])
            d2 = (e1[0] - slope_r * e2[0], e1[1] - slope_r * e2[1])
            lines = (
                _line_equation_string(cx, cy, d1[0], d1[1]),
                _line_equation_string(cx, cy, d2[0], d2[1]),
            )
            info = ConicInfo(
                kind="degenerate_lines",
                general_coefficients=coeffs,
                discriminant=disc,
                rotation_radians=theta,
                standard_form=f"{_fmt_shift('x', cx)}^2/a^2 - {_fmt_shift('y', cy)}^2/b^2 = 0",
                center=center,
                vertices=(center,),
                foci=(),
                eccentricity=None,
                asymptotes=lines,
            )
            return info, _ConicGeometry(center=center, lines=(d1, d2))

        if (rhs > 0.0 and ap > 0.0) or (rhs < 0.0 and ap < 0.0):
            a_axis = math.sqrt(rhs / ap)
            b_axis = math.sqrt(-rhs / cp)
            u_vec, v_vec = e1, e2
            sign_order = "+"
        else:
            a_axis = math.sqrt(rhs / cp)
            b_axis = math.sqrt(-rhs / ap)
            u_vec, v_vec = e2, (-e1[0], -e1[1])
            sign_order = "-"

        focal_c = math.hypot(a_axis, b_axis)
        ecc = focal_c / a_axis
        vertices = (
            (cx - a_axis * u_vec[0], cy - a_axis * u_vec[1]),
            (cx + a_axis * u_vec[0], cy + a_axis * u_vec[1]),
        )
        foci = (
            (cx - focal_c * u_vec[0], cy - focal_c * u_vec[1]),
            (cx + focal_c * u_vec[0], cy + focal_c * u_vec[1]),
        )
        d_asym1 = (a_axis * u_vec[0] + b_axis * v_vec[0], a_axis * u_vec[1] + b_axis * v_vec[1])
        d_asym2 = (a_axis * u_vec[0] - b_axis * v_vec[0], a_axis * u_vec[1] - b_axis * v_vec[1])
        asymptotes = (
            _line_equation_string(cx, cy, d_asym1[0], d_asym1[1]),
            _line_equation_string(cx, cy, d_asym2[0], d_asym2[1]),
        )
        x_term = "x'" if abs(theta) > _EPSILON else "x"
        y_term = "y'" if abs(theta) > _EPSILON else "y"
        x_c = hp if abs(theta) > _EPSILON else cx
        y_c = kp if abs(theta) > _EPSILON else cy
        if sign_order == "+":
            std = (
                f"{_fmt_shift(x_term, x_c)}^2/{_fmt_num(a_axis * a_axis)} - "
                f"{_fmt_shift(y_term, y_c)}^2/{_fmt_num(b_axis * b_axis)} = 1"
            )
        else:
            std = (
                f"{_fmt_shift(y_term, y_c)}^2/{_fmt_num(a_axis * a_axis)} - "
                f"{_fmt_shift(x_term, x_c)}^2/{_fmt_num(b_axis * b_axis)} = 1"
            )
        info = ConicInfo(
            kind="hyperbola",
            general_coefficients=coeffs,
            discriminant=disc,
            rotation_radians=theta,
            standard_form=std,
            center=center,
            vertices=vertices,
            foci=foci,
            eccentricity=ecc,
            asymptotes=asymptotes,
            semi_axes=(a_axis, b_axis),
        )
        return info, _ConicGeometry(
            center=center,
            a=a_axis,
            b=b_axis,
            u=u_vec,
            v=v_vec,
            asym_dirs=(d_asym1, d_asym2),
        )

    if abs(ap) >= abs(cp):
        lam, du, dv = ap, dp, ep
        u_vec, v_vec = e1, e2
    else:
        lam, du, dv = cp, ep, -dp
        u_vec, v_vec = e2, (-e1[0], -e1[1])
    if lam < 0.0:
        lam, du, dv, fp = -lam, -du, -dv, -fp

    if abs(dv) <= _EPSILON:
        inner_disc = du * du - 4.0 * lam * fp
        if inner_disc < -_EPSILON:
            info = ConicInfo(
                kind="degenerate_empty",
                general_coefficients=coeffs,
                discriminant=0.0,
                rotation_radians=theta,
                standard_form="empty set (no real points)",
                center=None,
                vertices=(),
                foci=(),
                eccentricity=None,
                asymptotes=(),
            )
            return info, _ConicGeometry()
        root_delta = math.sqrt(max(0.0, inner_disc)) / (2.0 * lam)
        u_mid = -du / (2.0 * lam)
        u_vals = (u_mid,) if abs(inner_disc) <= _EPSILON else (u_mid - root_delta, u_mid + root_delta)
        origins = tuple((u_val * u_vec[0], u_val * u_vec[1]) for u_val in u_vals)
        info = ConicInfo(
            kind="degenerate_lines",
            general_coefficients=coeffs,
            discriminant=0.0,
            rotation_radians=theta,
            standard_form="parallel or coincident lines",
            center=None,
            vertices=(),
            foci=(),
            eccentricity=None,
            asymptotes=tuple(
                _line_equation_string(pt[0], pt[1], v_vec[0], v_vec[1]) for pt in origins
            ),
        )
        return info, _ConicGeometry(parallel_origins=origins, v=v_vec)

    u0 = -du / (2.0 * lam)
    p4 = -dv / lam
    v0 = -(fp - lam * u0 * u0) / dv
    if p4 < 0.0:
        p4 = -p4
        v_vec = (-v_vec[0], -v_vec[1])
        v0 = -v0
    p = p4 / 4.0
    vx = u0 * u_vec[0] + v0 * v_vec[0]
    vy = u0 * u_vec[1] + v0 * v_vec[1]
    fx = u0 * u_vec[0] + (v0 + p) * v_vec[0]
    fy = u0 * u_vec[1] + (v0 + p) * v_vec[1]
    std = f"{_fmt_shift('u', u0)}^2 = {_fmt_num(p4)}*{_fmt_shift('v', v0)}"
    if abs(theta) <= _EPSILON:
        if abs(u_vec[0] - 1.0) < _EPSILON:
            v_str = _fmt_shift("y", vy) if v_vec[1] > 0 else f"-{_fmt_shift('y', vy)}"
            std = f"{_fmt_shift('x', vx)}^2 = {_fmt_num(p4)}*{v_str}"
        else:
            u_str = _fmt_shift("x", vx) if v_vec[0] > 0 else f"-{_fmt_shift('x', vx)}"
            std = f"{_fmt_shift('y', vy)}^2 = {_fmt_num(p4)}*{u_str}"

    info = ConicInfo(
        kind="parabola",
        general_coefficients=coeffs,
        discriminant=0.0,
        rotation_radians=theta,
        standard_form=std,
        center=None,
        vertices=((vx, vy),),
        foci=((fx, fy),),
        eccentricity=1.0,
        asymptotes=(),
        semi_axes=(p,),
    )
    return info, _ConicGeometry(vertex=(vx, vy), p4=p4, u=u_vec, v=v_vec)


def analyze_conic(
    equation_or_coeffs: str | Expression | Sequence[float],
    *,
    variables: tuple[str, str] = ("x", "y"),
) -> ConicInfo:
    """Identify a conic section from its general quadratic equation or coefficients."""
    coeffs, _ = _extract_conic_coefficients(equation_or_coeffs, variables=variables)
    info, _ = _analyze_from_coeffs(coeffs)
    return info


def _clip_infinite_line(
    origin: tuple[float, float],
    direction: tuple[float, float],
    viewport: Viewport,
) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """Clip parametric line origin + t * direction to viewport bounds."""
    ox, oy = origin
    dx, dy = direction
    t_vals: list[float] = []
    if abs(dx) > _EPSILON:
        for x_b in (viewport.x_min, viewport.x_max):
            t = (x_b - ox) / dx
            y = oy + t * dy
            if viewport.y_min - _EPSILON <= y <= viewport.y_max + _EPSILON:
                t_vals.append(t)
    if abs(dy) > _EPSILON:
        for y_b in (viewport.y_min, viewport.y_max):
            t = (y_b - oy) / dy
            x = ox + t * dx
            if viewport.x_min - _EPSILON <= x <= viewport.x_max + _EPSILON:
                t_vals.append(t)
    if len(t_vals) < 2:
        return None
    t_lo, t_hi = min(t_vals), max(t_vals)
    if t_hi - t_lo <= _EPSILON:
        return None
    return ((ox + t_lo * dx, oy + t_lo * dy), (ox + t_hi * dx, oy + t_hi * dy))


def _auto_conic_viewport(info: ConicInfo) -> Viewport:
    pts: list[tuple[float, float]] = list(info.vertices) + list(info.foci)
    if info.center is not None:
        pts.append(info.center)
    span = max(info.semi_axes) if info.semi_axes else 4.0
    if not pts:
        return Viewport(x_min=-10.0, x_max=10.0, y_min=-10.0, y_max=10.0)
    cx = sum(pt[0] for pt in pts) / len(pts)
    cy = sum(pt[1] for pt in pts) / len(pts)
    half = max(5.0, span * 2.0)
    return Viewport(x_min=cx - half, x_max=cx + half, y_min=cy - half, y_max=cy + half)


def graph_conic(
    equation_or_coeffs: str | Expression | Sequence[float],
    viewport: Viewport | None = None,
    *,
    samples: int = 240,
) -> GraphScene:
    """Identify a conic and generate its curve segments, markers, and asymptotes analytically."""
    coeffs, label = _extract_conic_coefficients(equation_or_coeffs)
    info, geom = _analyze_from_coeffs(coeffs)
    target_viewport = viewport if viewport is not None else _auto_conic_viewport(info)

    segments: list[tuple[tuple[float, float], ...]] = []
    annotations: list[GraphAnnotation] = []
    series_list: list[GraphSeries] = []
    diag = math.hypot(
        target_viewport.x_max - target_viewport.x_min,
        target_viewport.y_max - target_viewport.y_min,
    )

    if info.kind in {"circle", "ellipse"}:
        cx, cy = geom.center
        rx, ry = geom.rx, geom.ry
        u_vec, v_vec = geom.u, geom.v
        pts = tuple(
            (
                cx
                + rx * math.cos(2.0 * math.pi * i / samples) * u_vec[0]
                + ry * math.sin(2.0 * math.pi * i / samples) * v_vec[0],
                cy
                + rx * math.cos(2.0 * math.pi * i / samples) * u_vec[1]
                + ry * math.sin(2.0 * math.pi * i / samples) * v_vec[1],
            )
            for i in range(samples + 1)
        )
        segments.append(pts)

    elif info.kind == "hyperbola":
        cx, cy = geom.center
        a_axis, b_axis = geom.a, geom.b
        u_vec, v_vec = geom.u, geom.v
        t_max = math.asinh(max(3.0, diag / max(min(a_axis, b_axis), 0.1)))
        for branch_sign in (-1.0, 1.0):
            branch_pts: list[tuple[float, float]] = []
            for i in range(samples):
                t = -t_max + (2.0 * t_max) * i / (samples - 1)
                x = cx + branch_sign * a_axis * math.cosh(t) * u_vec[0] + b_axis * math.sinh(t) * v_vec[0]
                y = cy + branch_sign * a_axis * math.cosh(t) * u_vec[1] + b_axis * math.sinh(t) * v_vec[1]
                in_box = (
                    target_viewport.x_min - 2.0 <= x <= target_viewport.x_max + 2.0
                    and target_viewport.y_min - 2.0 <= y <= target_viewport.y_max + 2.0
                )
                if in_box:
                    branch_pts.append((x, y))
                elif len(branch_pts) >= 2:
                    segments.append(tuple(branch_pts))
                    branch_pts = []
                else:
                    branch_pts = []
            if len(branch_pts) >= 2:
                segments.append(tuple(branch_pts))

        asym_segments: list[tuple[tuple[float, float], ...]] = []
        for idx, d_vec in enumerate(geom.asym_dirs):
            clipped = _clip_infinite_line((cx, cy), d_vec, target_viewport)
            if clipped is not None:
                asym_segments.append(clipped)
                annotations.append(
                    GraphAnnotation(
                        kind="asymptote",
                        x1=clipped[0][0],
                        y1=clipped[0][1],
                        x2=clipped[1][0],
                        y2=clipped[1][1],
                        label=info.asymptotes[idx],
                    )
                )
        if asym_segments:
            series_list.append(
                GraphSeries(
                    expression="asymptotes",
                    style_key=1,
                    segments=tuple(asym_segments),
                    line_style="dashed",
                    kind="asymptote",
                )
            )

    elif info.kind == "parabola":
        vx, vy = geom.vertex
        p4 = geom.p4
        u_vec, v_vec = geom.u, geom.v
        t_max = math.sqrt(max(4.0, p4 * diag * 1.5))
        para_pts: list[tuple[float, float]] = []
        for i in range(samples):
            t = -t_max + (2.0 * t_max) * i / (samples - 1)
            s = (t * t) / p4
            x = vx + t * u_vec[0] + s * v_vec[0]
            y = vy + t * u_vec[1] + s * v_vec[1]
            in_box = (
                target_viewport.x_min - 2.0 <= x <= target_viewport.x_max + 2.0
                and target_viewport.y_min - 2.0 <= y <= target_viewport.y_max + 2.0
            )
            if in_box:
                para_pts.append((x, y))
            elif len(para_pts) >= 2:
                segments.append(tuple(para_pts))
                para_pts = []
            else:
                para_pts = []
        if len(para_pts) >= 2:
            segments.append(tuple(para_pts))

    elif info.kind == "degenerate_lines":
        if geom.lines:
            for d_vec in geom.lines:
                clipped = _clip_infinite_line(geom.center, d_vec, target_viewport)
                if clipped is not None:
                    segments.append(clipped)
        elif geom.parallel_origins:
            for origin in geom.parallel_origins:
                clipped = _clip_infinite_line(origin, geom.v, target_viewport)
                if clipped is not None:
                    segments.append(clipped)

    primary_series = GraphSeries(
        expression=label,
        style_key=0,
        segments=tuple(segments),
        line_style="solid",
        kind="conic",
    )
    all_series = (primary_series, *series_list)

    markers: list[GraphMarker] = []
    if info.center is not None:
        markers.append(GraphMarker(kind="center", x=info.center[0], y=info.center[1], exactness="exact"))
    for vx, vy in info.vertices:
        markers.append(GraphMarker(kind="vertex", x=vx, y=vy, exactness="exact"))
    for fx, fy in info.foci:
        markers.append(GraphMarker(kind="focus", x=fx, y=fy, exactness="exact"))

    return GraphScene(
        version=1,
        viewport=target_viewport,
        series=all_series,
        markers=tuple(markers),
        annotations=tuple(annotations),
        scene_kind="conic",
        conic=info,
    )
