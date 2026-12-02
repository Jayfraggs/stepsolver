"""Analytical graph marker and asymptote enrichment for the web /api/graph endpoint."""

from __future__ import annotations

from dataclasses import replace
from typing import cast

import sympy as sp

from stepsolver.ast import BinaryExpression, FunctionCall, Relation, Symbol
from stepsolver.graph import GraphScene, graph_scene, graph_scene_svg
from stepsolver.graph_model import GraphAnnotation, GraphMarker, Viewport
from stepsolver.parser import parse_expression
from stepsolver.sympy_conversion import SympyConverter

_MAX_ANALYTICAL_SOLUTIONS = 8
_IMAG_TOL = 1e-9


def _extract_rhs_text(expression: str) -> str:
    parsed = parse_expression(expression, allow_implicit_multiplication=True)
    if isinstance(parsed, Relation) and isinstance(parsed.left, Symbol) and parsed.left.name == "y":
        idx = expression.find("=")
        if idx != -1:
            return expression[idx + 1 :].strip()
    if (
        isinstance(parsed, Relation)
        and isinstance(parsed.right, Symbol)
        and parsed.right.name == "y"
    ):
        idx = expression.find("=")
        if idx != -1:
            return expression[:idx].strip()
    return expression.strip()


def _to_complex(expr: sp.Basic) -> complex | None:
    text = str(sp.N(expr)).replace(" ", "").replace("*I", "j").replace("I", "1j")
    try:
        return complex(text)
    except ValueError:
        return None


def _safe_real_roots(expr: sp.Basic, sym: sp.Symbol, lo: float, hi: float) -> list[float]:
    try:
        sols = sp.solve(sp.Eq(expr, sp.Integer(0)), sym)
    except (NotImplementedError, ValueError, TypeError):
        return []
    if not isinstance(sols, list):
        return []
    sol_list = cast("list[object]", sols)
    out: list[float] = []
    for raw in sol_list[:_MAX_ANALYTICAL_SOLUTIONS]:
        if not isinstance(raw, sp.Basic):
            continue
        val = _to_complex(raw)
        if val is not None and abs(val.imag) <= _IMAG_TOL and lo <= val.real <= hi:
            out.append(float(val.real))
    return sorted(out)


def _to_univariate_sympy(expression: str) -> tuple[sp.Basic, sp.Symbol] | None:
    try:
        rhs = _extract_rhs_text(expression)
        ast_node = parse_expression(rhs, allow_implicit_multiplication=True)
    except (ValueError, TypeError, SyntaxError):
        return None
    if not isinstance(ast_node, Relation | FunctionCall | BinaryExpression | Symbol):
        return None
    try:
        sym_expr = SympyConverter().to_sympy(ast_node)
    except (ValueError, TypeError, NotImplementedError, ArithmeticError):
        return None
    free = sorted(sym_expr.free_symbols, key=lambda s: s.name)
    if len(free) != 1:
        return None
    return sym_expr, free[0]


def _extrema_markers(
    sym_expr: sp.Basic,
    den: sp.Basic,
    sym: sp.Symbol,
    viewport: Viewport,
) -> list[GraphMarker]:
    try:
        deriv = sp.diff(sym_expr, sym)
    except (TypeError, ValueError, ZeroDivisionError):
        return []
    out: list[GraphMarker] = []
    for cx in _safe_real_roots(deriv, sym, viewport.x_min, viewport.x_max):
        pt = sp.Float(cx)
        den_val = _to_complex(den.subs(sym, pt))
        if den_val is not None and abs(den_val) <= _IMAG_TOL:
            continue
        cy = _to_complex(sym_expr.subs(sym, pt))
        if (
            cy is not None
            and abs(cy.imag) <= _IMAG_TOL
            and viewport.y_min <= cy.real <= viewport.y_max
        ):
            out.append(
                GraphMarker(
                    kind="vertex",
                    x=cx,
                    y=float(cy.real),
                    exactness="exact",
                    analysis_ref=f"extremum at ({cx:g}, {float(cy.real):g})",
                )
            )
    return out


def _analyze_series_features(
    expression: str,
    viewport: Viewport,
) -> tuple[list[GraphMarker], list[GraphAnnotation]]:
    markers: list[GraphMarker] = []
    annotations: list[GraphAnnotation] = []
    resolved = _to_univariate_sympy(expression)
    if resolved is None:
        return markers, annotations
    sym_expr, sym = resolved

    markers.extend(
        GraphMarker(
            kind="root",
            x=rx,
            y=0.0,
            exactness="exact",
            analysis_ref=f"root at x={rx:g}",
        )
        for rx in _safe_real_roots(sym_expr, sym, viewport.x_min, viewport.x_max)
    )

    num, den = sp.fraction(sp.together(sym_expr))
    for px in _safe_real_roots(den, sym, viewport.x_min, viewport.x_max):
        pt = sp.Float(px)
        num_val = _to_complex(num.subs(sym, pt))
        if num_val is not None and abs(num_val) <= _IMAG_TOL:
            try:
                lim_expr = sp.limit(sym_expr, sym, pt)
            except (TypeError, ValueError):
                continue
            lim_val = _to_complex(lim_expr)
            if (
                lim_val is not None
                and abs(lim_val.imag) <= _IMAG_TOL
                and viewport.y_min <= lim_val.real <= viewport.y_max
            ):
                markers.append(
                    GraphMarker(
                        kind="hole",
                        x=px,
                        y=float(lim_val.real),
                        exactness="exact",
                        analysis_ref=f"hole at x={px:g}",
                    )
                )
        else:
            annotations.append(
                GraphAnnotation(
                    kind="asymptote",
                    x1=px,
                    y1=viewport.y_min,
                    x2=px,
                    y2=viewport.y_max,
                    label=f"{sym.name} = {px:g}",
                )
            )

    markers.extend(_extrema_markers(sym_expr, den, sym, viewport))
    return markers, annotations


def build_graph_payload(
    expressions: list[str],
    viewport: Viewport,
) -> tuple[dict[str, object], str]:
    """Build enriched GraphScene JSON payload + deterministic fallback SVG string."""
    scene = graph_scene(expressions, viewport)
    extra_markers: list[GraphMarker] = list(scene.markers)
    extra_annotations: list[GraphAnnotation] = list(scene.annotations)

    if scene.scene_kind == "function":
        seen_markers = {(m.kind, round(m.x, 6), round(m.y, 6)) for m in extra_markers}
        for expr in expressions:
            m_list, a_list = _analyze_series_features(expr, viewport)
            for marker in m_list:
                key = (marker.kind, round(marker.x, 6), round(marker.y, 6))
                if key not in seen_markers:
                    seen_markers.add(key)
                    extra_markers.append(marker)
            extra_annotations.extend(a_list)

    enriched: GraphScene = replace(
        scene,
        markers=tuple(extra_markers),
        annotations=tuple(extra_annotations),
    )
    return enriched.to_payload(), graph_scene_svg(enriched)
