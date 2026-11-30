"""Part 22 Parametric and Polar Calculus + Curve Parameterisations with Part 15 scene integration."""

from __future__ import annotations

import math
from fractions import Fraction
from typing import cast

import sympy as sp

from stepsolver.ast import Expression, Identifier, Operation, Query, Symbol
from stepsolver.derivation.calculus import (
    is_zero as _is_zero,
)
from stepsolver.derivation.calculus import (
    make_step as _step,
)
from stepsolver.derivation.calculus import (
    parse_expr as _parse_expr,
)
from stepsolver.derivation.calculus import (
    parse_point as _parse_point,
)
from stepsolver.derivation.calculus import (
    replace_var as _replace_var,
)
from stepsolver.derivation.calculus import (
    scalar_val as _scalar_val,
)
from stepsolver.derivation.integrals import definite_integral_steps
from stepsolver.graph_curves import graph_parametric, graph_polar
from stepsolver.graph_model import GraphScene
from stepsolver.results import (
    ExactResult,
    MappingEntry,
    MappingValue,
    MathValue,
    ScalarValue,
    SolutionStep,
    SolveResult,
    UnsolvedResult,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)


def _dummy_query(op: Operation, source: str, *args: Expression) -> Query:
    return Query(operation=op, arguments=args, source=source)


def _mapping(pairs: list[tuple[str, MathValue]]) -> MappingValue:
    return MappingValue(
        entries=tuple(MappingEntry(key=Symbol(name=Identifier(k)), value=v) for k, v in pairs)
    )


def parametric_calculus_steps(
    x_expr: str | Expression,
    y_expr: str | Expression,
    *,
    t_var: str = "t",
    t0: float | Fraction | str | Expression | None = None,
    t_range: tuple[float | Fraction | str, float | Fraction | str] | None = None,
) -> SolveResult:
    """Compute parametric dy/dx, d^2y/dx^2, optional tangent line at t0, and optional arc length."""
    converter = SympyConverter()
    x_ast, x_raw = _parse_expr(x_expr, converter)
    _, y_raw = _parse_expr(y_expr, converter)
    t_sym = sp.Symbol(t_var, real=True)
    x_t = _replace_var(x_raw, t_var, t_sym)
    y_t = _replace_var(y_raw, t_var, t_sym)
    query = _dummy_query(Operation.DIFFERENTIATE, f"parametric({x_t}, {y_t})", x_ast)

    dx_dt = sp.simplify(sp.diff(x_t, t_sym))
    dy_dt = sp.simplify(sp.diff(y_t, t_sym))
    if _is_zero(dx_dt):
        return UnsolvedResult(
            query=query,
            reason=f"dx/d{t_var} = 0 identically; parametric curve is vertical.",
            reason_code="undefined",
            steps=(),
        )
    dy_dx = sp.simplify(dy_dt / dx_dt)
    d2y_dx2 = sp.simplify(sp.diff(dy_dx, t_sym) / dx_dt)
    steps: list[SolutionStep] = [
        _step(
            rule="parametric.first_derivative",
            before=x_ast,
            after=converter.from_sympy(dy_dx),
            explanation=f"Compute dy/dx = (dy/d{t_var}) / (dx/d{t_var}) = ({dy_dt}) / ({dx_dt}).",
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"dx/dt = {dx_dt}, dy/dt = {dy_dt}.",
        ),
        _step(
            rule="parametric.second_derivative",
            before=converter.from_sympy(dy_dx),
            after=converter.from_sympy(d2y_dx2),
            explanation=f"Compute d^2y/dx^2 = d/d{t_var}(dy/dx) / (dx/d{t_var}).",
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"d^2y/dx^2 = {d2y_dx2}.",
        ),
    ]
    entries: list[tuple[str, MathValue]] = [
        ("dy_dx", _scalar_val(dy_dx, converter)),
        ("d2y_dx2", _scalar_val(d2y_dx2, converter)),
    ]

    if t0 is not None:
        _, t0_sym = _parse_point(t0, converter)
        dx_val = sp.simplify(dx_dt.xreplace({t_sym: t0_sym}))
        if _is_zero(dx_val):
            return UnsolvedResult(
                query=query,
                reason=f"Vertical tangent at {t_var} = {t0_sym}: dx/d{t_var} = 0.",
                reason_code="undefined",
                steps=tuple(steps),
            )
        x0 = sp.simplify(x_t.xreplace({t_sym: t0_sym}))
        y0 = sp.simplify(y_t.xreplace({t_sym: t0_sym}))
        slope = sp.simplify(dy_dx.xreplace({t_sym: t0_sym}))
        x_line = sp.Symbol("x", real=True)
        tangent = sp.simplify(slope * (x_line - x0) + y0)
        entries.extend(
            [
                ("point_x", _scalar_val(x0, converter)),
                ("point_y", _scalar_val(y0, converter)),
                ("slope", _scalar_val(slope, converter)),
                ("tangent", _scalar_val(tangent, converter)),
            ]
        )
        steps.append(
            _step(
                rule="parametric.tangent_line",
                before=converter.from_sympy(dy_dx),
                after=converter.from_sympy(tangent),
                explanation=f"Evaluate (x, y) and dy/dx at {t_var} = {t0_sym} to form tangent y = {tangent}.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Point ({x0}, {y0}), slope = {slope}.",
            )
        )

    if t_range is not None:
        arc_integrand = sp.sqrt(dx_dt**2 + dy_dt**2)
        arc_res = definite_integral_steps(
            converter.from_sympy(arc_integrand), t_range[0], t_range[1], var=t_var
        )
        if isinstance(arc_res, ExactResult):
            entries.append(("arc_length", arc_res.value))
            steps.append(
                _step(
                    rule="parametric.arc_length",
                    before=converter.from_sympy(arc_integrand),
                    after=cast("ScalarValue", arc_res.value).expression,
                    explanation=f"Integrate speed sqrt((dx/d{t_var})^2 + (dy/d{t_var})^2) over [{t_range[0]}, {t_range[1]}].",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Verified via Part 21 definite integral engine.",
                )
            )
        else:
            return arc_res

    return ExactResult(query=query, value=_mapping(entries), steps=tuple(steps))


def polar_calculus_steps(
    r_expr: str | Expression,
    *,
    theta_var: str = "theta",
    theta0: float | Fraction | str | Expression | None = None,
    theta_range: tuple[float | Fraction | str, float | Fraction | str] | None = None,
) -> SolveResult:
    """Compute polar slope dy/dx, optional area (1/2) int r^2 dtheta, and optional polar arc length."""
    converter = SympyConverter()
    r_ast, r_raw = _parse_expr(r_expr, converter)
    th_sym = sp.Symbol(theta_var, real=True)
    r_th = _replace_var(r_raw, theta_var, th_sym)
    query = _dummy_query(Operation.DIFFERENTIATE, f"polar({r_ast})", r_ast)

    dr = sp.simplify(sp.diff(r_th, th_sym))
    num = sp.simplify(dr * sp.sin(th_sym) + r_th * sp.cos(th_sym))
    den = sp.simplify(dr * sp.cos(th_sym) - r_th * sp.sin(th_sym))
    slope_expr = sp.simplify(num / den) if not _is_zero(den) else None
    steps: list[SolutionStep] = []
    entries: list[tuple[str, MathValue]] = []

    if slope_expr is not None:
        entries.append(("dy_dx", _scalar_val(slope_expr, converter)))
        steps.append(
            _step(
                rule="polar.slope",
                before=r_ast,
                after=converter.from_sympy(slope_expr),
                explanation=(
                    f"Use x = r cos({theta_var}), y = r sin({theta_var}) to compute "
                    "dy/dx = (r' sin + r cos) / (r' cos - r sin)."
                ),
                method=VerificationMethod.DIFFERENTIATION,
                detail=f"r' = {dr}.",
            )
        )
        if theta0 is not None:
            _, th0_sym = _parse_point(theta0, converter)
            den_at = sp.simplify(den.xreplace({th_sym: th0_sym}))
            if _is_zero(den_at):
                return UnsolvedResult(
                    query=query,
                    reason=f"Vertical tangent at {theta_var} = {th0_sym} (dx/d{theta_var} = 0).",
                    reason_code="undefined",
                    steps=tuple(steps),
                )
            slope_pt = sp.simplify(slope_expr.xreplace({th_sym: th0_sym}))
            entries.append(("slope_at_theta0", _scalar_val(slope_pt, converter)))

    if theta_range is not None:
        area_integrand = sp.Rational(1, 2) * r_th**2
        area_res = definite_integral_steps(
            converter.from_sympy(area_integrand), theta_range[0], theta_range[1], var=theta_var
        )
        if not isinstance(area_res, ExactResult):
            return area_res
        entries.append(("area", area_res.value))
        steps.append(
            _step(
                rule="polar.area",
                before=converter.from_sympy(area_integrand),
                after=cast("ScalarValue", area_res.value).expression,
                explanation=f"Compute polar area A = (1/2) int r^2 d{theta_var} over [{theta_range[0]}, {theta_range[1]}].",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Verified via Part 21 definite integral engine.",
            )
        )
        arc_integrand = sp.sqrt(r_th**2 + dr**2)
        arc_res = definite_integral_steps(
            converter.from_sympy(arc_integrand), theta_range[0], theta_range[1], var=theta_var
        )
        if isinstance(arc_res, ExactResult):
            entries.append(("arc_length", arc_res.value))
            steps.append(
                _step(
                    rule="polar.arc_length",
                    before=converter.from_sympy(arc_integrand),
                    after=cast("ScalarValue", arc_res.value).expression,
                    explanation=f"Compute polar arc length int sqrt(r^2 + (r')^2) d{theta_var}.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Polar arc length evaluated.",
                )
            )

    return ExactResult(query=query, value=_mapping(entries), steps=tuple(steps))


def parameterize_curve_steps(
    kind: str,
    *,
    x0: float | Fraction | str = 0,
    y0: float | Fraction | str = 0,
    x1: float | Fraction | str = 1,
    y1: float | Fraction | str = 1,
    radius: float | Fraction | str = 1,
    a: float | Fraction | str = 2,
    b: float | Fraction | str = 1,
    expression: str | Expression | None = None,
    t_var: str = "t",
    t_range: tuple[float, float] | None = None,
) -> tuple[SolveResult, GraphScene]:
    """Parameterize line, circle, ellipse, or function graph and plot via Part 15."""
    converter = SympyConverter()
    t_sym = sp.Symbol(t_var, real=True)
    norm_k = kind.strip().lower()
    if norm_k == "line":
        _, p0x = _parse_point(x0, converter)
        _, p0y = _parse_point(y0, converter)
        _, p1x = _parse_point(x1, converter)
        _, p1y = _parse_point(y1, converter)
        xt = sp.simplify(p0x + t_sym * (p1x - p0x))
        yt = sp.simplify(p0y + t_sym * (p1y - p0y))
        lo_t, hi_t = t_range if t_range is not None else (0.0, 1.0)
        verify_detail = f"t=0 -> ({p0x}, {p0y}), t=1 -> ({p1x}, {p1y})."
    elif norm_k == "circle":
        _, cx = _parse_point(x0, converter)
        _, cy = _parse_point(y0, converter)
        _, rad = _parse_point(radius, converter)
        xt = sp.simplify(cx + rad * sp.cos(t_sym))
        yt = sp.simplify(cy + rad * sp.sin(t_sym))
        lo_t, hi_t = t_range if t_range is not None else (0.0, math.tau)
        verify_detail = f"Identity (x - {cx})^2 + (y - {cy})^2 = ({rad})^2 holds identically."
    elif norm_k == "ellipse":
        _, cx = _parse_point(x0, converter)
        _, cy = _parse_point(y0, converter)
        _, sa = _parse_point(a, converter)
        _, sb = _parse_point(b, converter)
        xt = sp.simplify(cx + sa * sp.cos(t_sym))
        yt = sp.simplify(cy + sb * sp.sin(t_sym))
        lo_t, hi_t = t_range if t_range is not None else (0.0, math.tau)
        verify_detail = f"Identity ((x - {cx})/{sa})^2 + ((y - {cy})/{sb})^2 = 1 holds identically."
    elif norm_k == "function":
        if expression is None:
            msg = "Function parameterization requires expression."
            raise ValueError(msg)
        _, f_raw = _parse_expr(expression, converter)
        f_t = _replace_var(f_raw, "x", t_sym)
        xt = t_sym
        yt = sp.simplify(f_t)
        lo_t, hi_t = t_range if t_range is not None else (-3.0, 3.0)
        verify_detail = f"(t, f(t)) traces y = {f_raw}."
    else:
        msg = f"Unknown parameterization kind {kind!r}."
        raise ValueError(msg)

    scene = graph_parametric(
        converter.from_sympy(xt), converter.from_sympy(yt), lo_t, hi_t, parameter=t_var
    )
    query = _dummy_query(Operation.SIMPLIFY, f"parameterize({norm_k})")
    step = _step(
        rule=f"parametric.curve_{norm_k}",
        before=Symbol(name=Identifier(norm_k)),
        after=converter.from_sympy(xt),
        explanation=f"Parameterize {norm_k} as x({t_var}) = {xt}, y({t_var}) = {yt}.",
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail=verify_detail,
    )
    res = ExactResult(
        query=query,
        value=_mapping([("x_t", _scalar_val(xt, converter)), ("y_t", _scalar_val(yt, converter))]),
        steps=(step,),
    )
    return res, scene


def polar_plot_scene(
    r_expr: str | Expression,
    theta_min: float = 0.0,
    theta_max: float = math.tau,
    *,
    parameter: str = "theta",
) -> GraphScene:
    """Plot polar curve r(theta) cleanly via Part 15 graph_polar."""
    return graph_polar(r_expr, theta_min, theta_max, parameter=parameter)
