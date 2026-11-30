"""Part 21 Calculus II: indefinite, definite, improper integrals, applications, and Part 15 area shading."""

from __future__ import annotations

import math
from fractions import Fraction
from typing import TYPE_CHECKING, cast

import mpmath as mp
import sympy as sp

from stepsolver.ast import (
    Expression,
    Identifier,
    Number,
    Operation,
    Query,
    Symbol,
)
from stepsolver.derivation.calculus import (
    high_prec_float as _high_prec_float,
)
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
from stepsolver.derivation.definite_integrals import (
    derive_definite_integral,
    derive_improper_integral,
)
from stepsolver.graph_model import GraphRegion, GraphScene, GraphSeries, Viewport
from stepsolver.results import (
    DivergenceKind,
    DivergentResult,
    ExactResult,
    ScalarValue,
    SolutionStep,
    SolveResult,
    UnsolvedResult,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter
from stepsolver.sympy_rendering import SympyDerivationRenderer

if TYPE_CHECKING:
    from stepsolver.solver import Solver

INTEGRATION_TECHNIQUE_ORDER: tuple[str, ...] = (
    "elementary",
    "u_substitution",
    "trigonometric_integral",
    "trig_substitution",
    "completing_the_square",
    "partial_fractions",
    "integration_by_parts",
    "rational_radical",
)

_SPECIAL_FUNC_NAMES = frozenset(
    {
        "erf",
        "erfi",
        "erfc",
        "Si",
        "Ci",
        "Ei",
        "li",
        "fresnels",
        "fresnelc",
        "gamma",
        "uppergamma",
        "lowergamma",
        "hyper",
        "meijerg",
        "elliptic_k",
        "elliptic_e",
        "elliptic_f",
    }
)
_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)
_TWO = sp.Integer(2)


def _dummy_int_query(source: str, *args: Expression) -> Query:
    return Query(operation=Operation.INTEGRATE, arguments=args, source=source)


def _walk(expr: sp.Basic) -> list[sp.Basic]:
    nodes: list[sp.Basic] = [expr]
    for arg in expr.args:
        nodes.extend(_walk(arg))
    return nodes


def _has_special_or_unevaluated(expr: sp.Basic) -> str | None:
    if expr.has(sp.Integral):
        return "Integral"
    for atom in _walk(expr):
        fname = getattr(atom.func, "__name__", "")
        if fname in _SPECIAL_FUNC_NAMES:
            return fname
    return None


def _numeric_antideriv_check(
    integrand: sp.Basic,
    antideriv: sp.Basic,
    x_sym: sp.Symbol,
) -> str | None:
    """Check d/dx(antideriv) approx integrand numerically via central differences at safe sample points."""
    h = 1e-5
    matched = 0
    for pt_float in (0.41, 1.17, 2.09, -0.63):
        pt = sp.Rational(str(pt_float))
        f_val = _high_prec_float(integrand.xreplace({x_sym: pt}))
        F_plus = _high_prec_float(antideriv.xreplace({x_sym: pt + sp.Rational(str(h))}))
        F_minus = _high_prec_float(antideriv.xreplace({x_sym: pt - sp.Rational(str(h))}))
        if f_val is None or F_plus is None or F_minus is None:
            continue
        approx_deriv = (F_plus - F_minus) / (2.0 * h)
        if abs(approx_deriv - f_val) <= 1e-4 * max(1.0, abs(f_val)):
            matched += 1
        else:
            return None
    return f"Checked dF/dx numerically at {matched} point(s)." if matched else None


def _mpmath_quad_check(
    expr: sp.Basic,
    x_sym: sp.Symbol,
    low: sp.Basic,
    up: sp.Basic,
    exact_val: sp.Basic,
) -> str | None:
    """Verify definite integral against mpmath adaptive quadrature when finite & bounded."""
    a_f = _high_prec_float(low) if low != -sp.oo else None
    b_f = _high_prec_float(up) if up != sp.oo else None
    ex_f = _high_prec_float(exact_val)
    if (
        ex_f is None
        or (low not in {sp.oo, -sp.oo} and a_f is None)
        or (up not in {sp.oo, -sp.oo} and b_f is None)
    ):
        return None
    a_pt = mp.mpf("-inf") if low == -sp.oo else mp.mpf(str(a_f))
    b_pt = mp.mpf("inf") if up == sp.oo else mp.mpf(str(b_f))

    def _eval_num(t: object) -> float:
        return (
            _high_prec_float(expr.xreplace({x_sym: sp.Float(float(cast("float", t)), 20)})) or 0.0
        )

    try:
        q_val = float(cast("float", mp.quad(_eval_num, [a_pt, b_pt])))
    except Exception:
        return None
    if abs(q_val - ex_f) <= 1e-5 * max(1.0, abs(ex_f)):
        return f"Verified numerically with mpmath quadrature (~ {q_val:.10g})."
    return None


def _detect_technique(integrand: sp.Basic, x_sym: sp.Symbol, v1_steps: tuple[object, ...]) -> str:
    """Classify the primary textbook integration technique deterministically."""
    rules_text = " ".join(str(getattr(s, "rule", "")) for s in v1_steps).lower()
    if "by parts" in rules_text or "tabular" in rules_text or "cyclic" in rules_text:
        return "integration_by_parts"
    if "partial fraction" in rules_text or "reciprocal quadratic" in rules_text:
        return "partial_fractions"
    if "semicircle" in rules_text:
        return "trig_substitution"
    if "substitution" in rules_text:
        return "u_substitution"
    if integrand.has(sp.sqrt):
        return "trig_substitution"
    if integrand.is_rational_function(x_sym):
        _, den = sp.fraction(sp.together(integrand))
        if den.is_polynomial(x_sym) and sp.Poly(den, x_sym).degree() >= 2:
            factored = sp.factor_list(den, x_sym)[1]
            return "partial_fractions" if len(factored) > 1 else "completing_the_square"
    return "elementary"


_FALLBACK_EXPLANATIONS: dict[str, tuple[str, str]] = {
    "u_substitution": (
        "integral.u_substitution",
        "Apply u = g(x) substitution so g'(x) dx becomes du, integrate, then substitute back.",
    ),
    "integration_by_parts": (
        "integral.integration_by_parts_liate",
        "Choose u by LIATE priority and apply int u dv = u v - int v du.",
    ),
    "trig_substitution": (
        "integral.trig_substitution",
        "Apply a Pythagorean trigonometric substitution for the quadratic radical.",
    ),
    "trigonometric_integral": (
        "integral.trigonometric_identity_reduce",
        "Apply trigonometric identities to reduce powers before integrating.",
    ),
    "completing_the_square": (
        "integral.complete_square",
        "Complete the square in the denominator and integrate into arctan/log forms.",
    ),
    "partial_fractions": (
        "integral.partial_fractions",
        "Decompose rational integrand into partial fractions (Part 09) and integrate term-by-term.",
    ),
}


def indefinite_integral_steps(
    expression: str | Expression,
    *,
    var: str = "x",
    method: str | None = None,
    allow_special: bool = False,
    solver: Solver | None = None,
) -> SolveResult:
    """Compute indefinite integral + C with deterministic technique selection and verification."""
    from stepsolver.solver import Solver as _Solver

    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    query = _dummy_int_query(
        f"integrate({expr_ast}, {var})", expr_ast, Symbol(name=Identifier(var))
    )

    raw_src = expression if isinstance(expression, str) else str(expr_ast)
    active_solver = solver if solver is not None else _Solver()
    v1_res = active_solver.solve(f"integrate({raw_src}, {var})")
    raw_antideriv = sp.integrate(sym_expr, x_sym)
    special_kind = _has_special_or_unevaluated(raw_antideriv)

    if special_kind is not None:
        if special_kind == "Integral" or not allow_special:
            return UnsolvedResult(
                query=query,
                reason=(
                    f"Non-elementary integral (requires {special_kind}); no elementary antiderivative exists."
                ),
                reason_code="unsupported",
                steps=(),
            )
        c_sym = sp.Symbol("C")
        return ExactResult(
            query=query,
            value=_scalar_val(raw_antideriv + c_sym, converter),
            steps=(),
        )

    c_sym = sp.Symbol("C")
    diff_err = sp.simplify(sp.diff(raw_antideriv, x_sym) - sym_expr)
    if not _is_zero(diff_err):
        return UnsolvedResult(
            query=query,
            reason="Antiderivative could not be verified by differentiation.",
            reason_code="unsupported",
            steps=(),
        )
    num_msg = _numeric_antideriv_check(sym_expr, raw_antideriv, x_sym) or "Symbolic dF/dx verified."

    # Use V1 derivation steps when available and matching requested method
    from stepsolver.sympy_steps import derive_indefinite_integral

    v1_backend = derive_indefinite_integral(sym_expr, x_sym, raw_antideriv + c_sym)
    inferred = _detect_technique(sym_expr, x_sym, v1_backend)
    if method is not None and method not in INTEGRATION_TECHNIQUE_ORDER:
        return UnsolvedResult(
            query=query,
            reason=f"Unknown integration technique {method!r}.",
            reason_code="unsupported",
            steps=(),
        )
    chosen = method or inferred

    if v1_backend and (method is None or method == inferred or method == "elementary"):
        renderer = SympyDerivationRenderer(converter)
        steps = [renderer.solution_step(s) for s in v1_backend]
        last = steps[-1]
        steps[-1] = SolutionStep(
            rule=last.rule,
            before=last.before,
            after=last.after,
            explanation=last.explanation,
            explanation_parts=last.explanation_parts,
            verification=Verification(
                method=last.verification.method,
                detail=f"{last.verification.detail} Technique: {chosen}. {num_msg}",
            ),
            notes=last.notes,
            introduced_constraints=last.introduced_constraints,
        )
        ans_val = (
            v1_res.value
            if isinstance(v1_res, ExactResult)
            else _scalar_val(raw_antideriv + c_sym, converter)
        )
        return ExactResult(query=query, value=ans_val, steps=tuple(steps))

    built_steps: list[SolutionStep] = []
    if chosen == "partial_fractions" and sym_expr.is_rational_function(x_sym):
        pf = sp.apart(sym_expr, x_sym)
        built_steps.append(
            _step(
                rule="integral.partial_fractions_decompose",
                before=expr_ast,
                after=converter.from_sympy(pf),
                explanation="Decompose the rational integrand into partial fractions (Part 09).",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail=f"Partial fractions: {pf}.",
            )
        )
    else:
        rule_id, expl = _FALLBACK_EXPLANATIONS.get(
            chosen,
            (f"integral.{chosen}", f"Apply the {chosen.replace('_', ' ')} integration technique."),
        )
        built_steps.append(
            _step(
                rule=rule_id,
                before=expr_ast,
                after=converter.from_sympy(raw_antideriv),
                explanation=expl,
                method=VerificationMethod.DIFFERENTIATION,
                detail=f"Technique applied: {chosen}.",
            )
        )

    final_expr = raw_antideriv + c_sym
    built_steps.append(
        _step(
            rule="integral.add_constant",
            before=converter.from_sympy(raw_antideriv),
            after=converter.from_sympy(final_expr),
            explanation="Add the arbitrary integration constant + C representing the family of antiderivatives.",
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"Technique: {chosen}. dF/dx - f(x) = 0; {num_msg}",
        )
    )
    return ExactResult(
        query=query, value=_scalar_val(final_expr, converter), steps=tuple(built_steps)
    )


def _interior_poles(
    sym_expr: sp.Basic, x_sym: sp.Symbol, low: sp.Basic, up: sp.Basic
) -> list[sp.Basic]:
    """Find finite denominator zeros strictly inside (low, up)."""
    _, den = sp.fraction(sp.together(sym_expr))
    if not den.has(x_sym):
        return []
    sols_obj: object = sp.solve(sp.Eq(den, _ZERO), x_sym)
    sols = cast("list[sp.Basic]", sols_obj) if isinstance(sols_obj, list) else []
    a_f, b_f = _high_prec_float(low), _high_prec_float(up)
    if a_f is None or b_f is None:
        return []
    lo_f, hi_f = min(a_f, b_f), max(a_f, b_f)
    poles: list[sp.Basic] = []
    for p in sols:
        pf = _high_prec_float(p)
        if pf is not None and lo_f + 1e-12 < pf < hi_f - 1e-12:
            poles.append(sp.simplify(p))
    return sorted(poles, key=lambda v: _high_prec_float(v) or 0.0)


def definite_integral_steps(
    expression: str | Expression,
    lower: float | Fraction | str | Expression,
    upper: float | Fraction | str | Expression,
    *,
    var: str = "x",
) -> SolveResult:
    """Evaluate definite or improper integral with FTC, symmetry, limit convergence, and mpmath quadrature."""
    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    low_ast, low_sym = _parse_point(lower, converter)
    up_ast, up_sym = _parse_point(upper, converter)
    query = _dummy_int_query(
        f"integrate({expr_ast}, {var}, {low_ast}, {up_ast})",
        expr_ast,
        Symbol(name=Identifier(var)),
        low_ast,
        up_ast,
    )

    is_inf = low_sym in {sp.oo, -sp.oo} or up_sym in {sp.oo, -sp.oo}
    _, den = sp.fraction(sp.together(sym_expr))
    endpoint_pole = (
        not is_inf
        and den.has(x_sym)
        and (_is_zero(den.xreplace({x_sym: low_sym})) or _is_zero(den.xreplace({x_sym: up_sym})))
    )
    poles = [] if is_inf else _interior_poles(sym_expr, x_sym, low_sym, up_sym)
    is_improper = is_inf or endpoint_pole or bool(poles)

    raw_val = sp.simplify(sp.integrate(sym_expr, (x_sym, low_sym, up_sym)))
    if raw_val == sp.oo:
        return DivergentResult(
            query=query,
            kind=DivergenceKind.POSITIVE_INFINITY,
            reason="Improper integral diverges to +oo.",
            steps=(
                _step(
                    rule="integral.improper_diverges",
                    before=expr_ast,
                    after=Symbol(name=Identifier("oo")),
                    explanation="Evaluate improper integral via limit as bound/singularity is approached: diverges to +oo.",
                    method=VerificationMethod.BACKEND_IDENTITY,
                    detail="Improper limit = +oo.",
                ),
            ),
        )
    if raw_val == -sp.oo:
        return DivergentResult(
            query=query,
            kind=DivergenceKind.NEGATIVE_INFINITY,
            reason="Improper integral diverges to -oo.",
            steps=(
                _step(
                    rule="integral.improper_diverges",
                    before=expr_ast,
                    after=Symbol(name=Identifier("-oo")),
                    explanation="Evaluate improper integral via limit: diverges to -oo.",
                    method=VerificationMethod.BACKEND_IDENTITY,
                    detail="Improper limit = -oo.",
                ),
            ),
        )
    if isinstance(raw_val, sp.AccumBounds) or raw_val.has(sp.AccumBounds, sp.zoo, sp.nan):
        return DivergentResult(
            query=query,
            kind=DivergenceKind.NONFINITE,
            reason="Improper or oscillating integral has no finite limit.",
            steps=(),
        )
    if raw_val.has(sp.Integral):
        return UnsolvedResult(
            query=query,
            reason="Definite integral has no closed-form symbolic value.",
            reason_code="unsupported",
            steps=(),
        )

    steps: list[SolutionStep] = []
    # Check V1 improper or definite steps first
    if is_improper:
        v1_imp = derive_improper_integral(sym_expr, x_sym, low_sym, up_sym, raw_val)
        if v1_imp:
            steps.extend(SympyDerivationRenderer(converter).solution_step(s) for s in v1_imp)
        else:
            split_note = f"Splitting at interior singularity {poles}; " if poles else ""
            steps.append(
                _step(
                    rule="integral.improper_limit_converges",
                    before=expr_ast,
                    after=converter.from_sympy(raw_val),
                    explanation=f"{split_note}Express improper integral as limit(s) of proper integrals and confirm finite convergence.",
                    method=VerificationMethod.BACKEND_IDENTITY,
                    detail=f"Converges to {raw_val}.",
                )
            )
    else:
        # Even / odd symmetry shortcut on [-a, a]
        if _is_zero(low_sym + up_sym) and not _is_zero(up_sym):
            negated = sp.simplify(sym_expr.xreplace({x_sym: -x_sym}))
            if _is_zero(negated + sym_expr):
                steps.append(
                    _step(
                        rule="integral.odd_symmetry",
                        before=expr_ast,
                        after=Number(value=Fraction(0)),
                        explanation=f"f(-{var}) = -f({var}) on symmetric bounds [{low_sym}, {up_sym}], so the odd integral vanishes identically.",
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail="Odd integrand on symmetric interval [-a, a].",
                    )
                )
                return ExactResult(
                    query=query,
                    value=ScalarValue(expression=Number(value=Fraction(0))),
                    steps=tuple(steps),
                )
            if _is_zero(negated - sym_expr):
                steps.append(
                    _step(
                        rule="integral.even_symmetry",
                        before=expr_ast,
                        after=converter.from_sympy(2 * sym_expr),
                        explanation=f"f(-{var}) = f({var}) on symmetric bounds [-{up_sym}, {up_sym}], so integrate 2 * int_0^{up_sym} f({var}) d{var}.",
                        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                        detail="Even integrand symmetry shortcut applied.",
                    )
                )

        v1_def = derive_definite_integral(sym_expr, x_sym, low_sym, up_sym, raw_val)
        if v1_def:
            steps.extend(SympyDerivationRenderer(converter).solution_step(s) for s in v1_def)
        else:
            antideriv = sp.integrate(sym_expr, x_sym)
            if not antideriv.has(sp.Integral):
                steps.append(
                    _step(
                        rule="integral.ftc_evaluate",
                        before=converter.from_sympy(antideriv),
                        after=converter.from_sympy(raw_val),
                        explanation=f"Apply the Fundamental Theorem of Calculus: F({up_sym}) - F({low_sym}).",
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail=f"F({var}) = {antideriv}; F({up_sym}) - F({low_sym}) = {raw_val}.",
                    )
                )
            else:
                steps.append(
                    _step(
                        rule="integral.definite_exact",
                        before=expr_ast,
                        after=converter.from_sympy(raw_val),
                        explanation=f"Evaluate definite integral from {low_sym} to {up_sym}.",
                        method=VerificationMethod.BACKEND_IDENTITY,
                        detail=f"Exact value = {raw_val}.",
                    )
                )

    quad_msg = _mpmath_quad_check(sym_expr, x_sym, low_sym, up_sym, raw_val)
    if quad_msg and steps:
        last = steps[-1]
        steps[-1] = SolutionStep(
            rule=last.rule,
            before=last.before,
            after=last.after,
            explanation=last.explanation,
            explanation_parts=last.explanation_parts,
            verification=Verification(
                method=last.verification.method,
                detail=f"{last.verification.detail} {quad_msg}",
            ),
            notes=last.notes,
            introduced_constraints=last.introduced_constraints,
        )
    return ExactResult(query=query, value=_scalar_val(raw_val, converter), steps=tuple(steps))


def _sample_area_polygon(
    top_expr: sp.Basic,
    bot_expr: sp.Basic,
    x_sym: sp.Symbol,
    a_val: float,
    b_val: float,
    n_pts: int = 40,
) -> tuple[tuple[float, float], ...]:
    xs = [a_val + (b_val - a_val) * i / max(n_pts - 1, 2) for i in range(max(n_pts, 3))]
    upper_pts: list[tuple[float, float]] = []
    lower_pts: list[tuple[float, float]] = []
    for xv in xs:
        tv = _high_prec_float(top_expr.xreplace({x_sym: sp.Float(xv, 20)}))
        bv = _high_prec_float(bot_expr.xreplace({x_sym: sp.Float(xv, 20)}))
        if tv is not None and bv is not None and math.isfinite(tv) and math.isfinite(bv):
            upper_pts.append((xv, max(tv, bv)))
            lower_pts.append((xv, min(tv, bv)))
    if len(upper_pts) < 2:
        return ()
    return tuple([*upper_pts, *reversed(lower_pts), upper_pts[0]])


def build_area_shading_scene(
    f_expr: str | Expression,
    lower: float | Fraction | str | Expression,
    upper: float | Fraction | str | Expression,
    *,
    g_expr: str | Expression = "0",
    var: str = "x",
    n_sample: int = 40,
) -> GraphScene:
    """Build Part 15 GraphScene containing shaded area region polygons between f and g over [a, b]."""
    converter = SympyConverter()
    _, f_raw = _parse_expr(f_expr, converter)
    _, g_raw = _parse_expr(g_expr, converter)
    x_sym = sp.Symbol(var, real=True)
    f_sym = _replace_var(f_raw, var, x_sym)
    g_sym = _replace_var(g_raw, var, x_sym)
    _, a_sym = _parse_point(lower, converter)
    _, b_sym = _parse_point(upper, converter)
    a_f, b_f = _high_prec_float(a_sym), _high_prec_float(b_sym)
    if a_f is None or b_f is None or a_f >= b_f:
        msg = "Area shading requires finite ordered bounds a < b."
        raise ValueError(msg)

    poly = _sample_area_polygon(f_sym, g_sym, x_sym, a_f, b_f, n_sample)
    all_y = [y for _, y in poly] or [0.0, 1.0]
    y_lo, y_hi = min(all_y), max(all_y)
    pad = max((y_hi - y_lo) * 0.15, 0.5)
    series_list: list[GraphSeries] = []
    if poly:
        half = len(poly) // 2
        series_list.append(
            GraphSeries(expression=str(f_expr), style_key=0, segments=(poly[:half],))
        )
        series_list.append(
            GraphSeries(
                expression=str(g_expr), style_key=1, segments=(tuple(reversed(poly[half:-1])),)
            )
        )
    region = GraphRegion(
        expression=f"area({f_expr}, {g_expr}, [{a_f}, {b_f}])",
        style_key=0,
        polygons=(poly,) if poly else (),
        boundaries=tuple(series_list),
        is_bounded=True,
        is_empty=not bool(poly),
    )
    return GraphScene(
        version=1,
        viewport=Viewport(x_min=a_f - 0.5, x_max=b_f + 0.5, y_min=y_lo - pad, y_max=y_hi + pad),
        series=tuple(series_list),
        markers=(),
        annotations=(),
        scene_kind="region",
        regions=(region,),
    )


def area_between_curves_steps(
    f_expr: str | Expression,
    g_expr: str | Expression,
    lower: float | Fraction | str | Expression,
    upper: float | Fraction | str | Expression,
    *,
    var: str = "x",
) -> SolveResult:
    """Compute exact area between f and g over [a, b] by finding crossings and integrating |f - g|."""
    converter = SympyConverter()
    f_ast, f_raw = _parse_expr(f_expr, converter)
    g_ast, g_raw = _parse_expr(g_expr, converter)
    x_sym = sp.Symbol(var, real=True)
    f_sym = _replace_var(f_raw, var, x_sym)
    g_sym = _replace_var(g_raw, var, x_sym)
    low_ast, a_sym = _parse_point(lower, converter)
    up_ast, b_sym = _parse_point(upper, converter)
    a_f, b_f = _high_prec_float(a_sym), _high_prec_float(b_sym)
    query = _dummy_int_query(
        f"area_between({f_ast}, {g_ast}, {var}, {low_ast}, {up_ast})",
        f_ast,
        g_ast,
        low_ast,
        up_ast,
    )
    if a_f is None or b_f is None or a_f >= b_f:
        return UnsolvedResult(
            query=query,
            reason="Area between curves requires finite bounds with lower < upper.",
            reason_code="unsupported",
            steps=(),
        )

    diff_expr = sp.simplify(f_sym - g_sym)
    cross_obj: object = sp.solve(sp.Eq(diff_expr, _ZERO), x_sym)
    crossings: list[sp.Basic] = []
    if isinstance(cross_obj, list):
        for r in cast("list[sp.Basic]", cross_obj):
            rf = _high_prec_float(r)
            if rf is not None and a_f + 1e-10 < rf < b_f - 1e-10:
                crossings.append(sp.simplify(r))
    nodes = [a_sym, *sorted(crossings, key=lambda v: _high_prec_float(v) or 0.0), b_sym]

    steps: list[SolutionStep] = [
        _step(
            rule="area.find_intersections",
            before=f_ast,
            after=converter.from_sympy(diff_expr),
            explanation=f"Solve f({var}) - g({var}) = 0 inside ({a_sym}, {b_sym}) to split at sign changes.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Splitting nodes: {[str(n) for n in nodes]}.",
        )
    ]

    total_area: sp.Basic = _ZERO
    for idx in range(len(nodes) - 1):
        lo_i, hi_i = nodes[idx], nodes[idx + 1]
        lo_f = _high_prec_float(lo_i)
        hi_f = _high_prec_float(hi_i)
        if lo_f is None or hi_f is None or abs(hi_f - lo_f) < 1e-12:
            continue
        mid_f = 0.5 * (lo_f + hi_f)
        mid_val = _high_prec_float(diff_expr.xreplace({x_sym: sp.Float(mid_f, 20)}))
        integrand_i = diff_expr if (mid_val or 0.0) >= 0.0 else -diff_expr
        sub_area = sp.simplify(sp.integrate(integrand_i, (x_sym, lo_i, hi_i)))
        if sub_area.has(sp.Integral, sp.oo, -sp.oo, sp.zoo, sp.nan):
            return UnsolvedResult(
                query=query,
                reason=f"Could not evaluate exact sub-area on [{lo_i}, {hi_i}].",
                reason_code="unsupported",
                steps=tuple(steps),
            )
        total_area = sp.simplify(total_area + sub_area)
        steps.append(
            _step(
                rule=f"area.subinterval_{idx + 1}",
                before=converter.from_sympy(integrand_i),
                after=converter.from_sympy(sub_area),
                explanation=f"Integrate |f - g| over [{lo_i}, {hi_i}].",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Sub-area = {sub_area}.",
            )
        )

    quad_msg = _mpmath_quad_check(sp.Abs(diff_expr), x_sym, a_sym, b_sym, total_area)
    steps.append(
        _step(
            rule="area.sum_regions",
            before=f_ast,
            after=converter.from_sympy(total_area),
            explanation="Sum all positive sub-region areas to obtain total enclosed area.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Total area = {total_area}. {quad_msg or ''}".strip(),
        )
    )
    return ExactResult(query=query, value=_scalar_val(total_area, converter), steps=tuple(steps))


def average_value_steps(
    expression: str | Expression,
    lower: float | Fraction | str | Expression,
    upper: float | Fraction | str | Expression,
    *,
    var: str = "x",
) -> SolveResult:
    """Compute average value (1/(b - a)) * int_a^b f(x) dx."""
    converter = SympyConverter()
    expr_ast, _ = _parse_expr(expression, converter)
    _, a_sym = _parse_point(lower, converter)
    _, b_sym = _parse_point(upper, converter)
    query = _dummy_int_query(f"average_value({expr_ast}, {a_sym}, {b_sym})", expr_ast)
    if _is_zero(b_sym - a_sym):
        return UnsolvedResult(
            query=query,
            reason="Interval length b - a must be nonzero for average value.",
            reason_code="undefined",
            steps=(),
        )
    def_res = definite_integral_steps(expression, lower, upper, var=var)
    if not isinstance(def_res, ExactResult):
        return def_res
    x_sym = sp.Symbol(var, real=True)
    raw_int = _replace_var(
        converter.to_sympy(cast("ScalarValue", def_res.value).expression), var, x_sym
    )
    avg = sp.simplify(raw_int / (b_sym - a_sym))
    step = _step(
        rule="integral.average_value_divide",
        before=cast("ScalarValue", def_res.value).expression,
        after=converter.from_sympy(avg),
        explanation=f"Divide the definite integral by interval width ({b_sym} - {a_sym}).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"f_avg = {avg}.",
    )
    return ExactResult(query=query, value=_scalar_val(avg, converter), steps=(*def_res.steps, step))


def arc_length_steps(
    expression: str | Expression,
    lower: float | Fraction | str | Expression,
    upper: float | Fraction | str | Expression,
    *,
    var: str = "x",
) -> SolveResult:
    """Compute arc length int_a^b sqrt(1 + (f'(x))^2) dx."""
    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    df = sp.simplify(sp.diff(sym_expr, x_sym))
    arc_integrand = sp.sqrt(_ONE + df**2)
    def_res = definite_integral_steps(converter.from_sympy(arc_integrand), lower, upper, var=var)
    if isinstance(def_res, ExactResult):
        intro = _step(
            rule="integral.arc_length_setup",
            before=expr_ast,
            after=converter.from_sympy(arc_integrand),
            explanation=f"Form the arc-length integrand sqrt(1 + (f'({var}))^2) with f'({var}) = {df}.",
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"Integrand = {arc_integrand}.",
        )
        return ExactResult(query=def_res.query, value=def_res.value, steps=(intro, *def_res.steps))
    return def_res


def volume_of_revolution_steps(
    expression: str | Expression,
    lower: float | Fraction | str | Expression,
    upper: float | Fraction | str | Expression,
    *,
    g_expression: str | Expression = "0",
    var: str = "x",
    axis_value: float | Fraction | str | Expression = 0,
    method: str = "disk_washer",
) -> SolveResult:
    """Compute volume of revolution via disk/washer (about y = axis) or cylindrical shells (about x = axis)."""
    converter = SympyConverter()
    expr_ast, f_raw = _parse_expr(expression, converter)
    _, g_raw = _parse_expr(g_expression, converter)
    _, axis_sym = _parse_point(axis_value, converter)
    x_sym = sp.Symbol(var, real=True)
    f_sym = _replace_var(f_raw, var, x_sym)
    g_sym = _replace_var(g_raw, var, x_sym)
    query = _dummy_int_query(f"volume({expr_ast}, {method})", expr_ast)

    if method == "disk_washer":
        integrand = sp.pi * sp.Abs((f_sym - axis_sym) ** 2 - (g_sym - axis_sym) ** 2)
        if _is_zero(g_sym - axis_sym):
            integrand = sp.pi * (f_sym - axis_sym) ** 2
        res = definite_integral_steps(converter.from_sympy(integrand), lower, upper, var=var)
        label = f"Form disk/washer integrand pi * |(f - {axis_sym})^2 - (g - {axis_sym})^2|."
    elif method == "shell":
        integrand = 2 * sp.pi * sp.Abs(x_sym - axis_sym) * sp.Abs(f_sym - g_sym)
        # If bounds >= axis_sym cleanly on numeric check, drop outer Abs on (x - axis) and check f - g via area
        _, a_sym = _parse_point(lower, converter)
        _, b_sym = _parse_point(upper, converter)
        a_f, b_f, ax_f = (
            _high_prec_float(a_sym),
            _high_prec_float(b_sym),
            _high_prec_float(axis_sym),
        )
        if a_f is not None and b_f is not None and ax_f is not None and a_f >= ax_f - 1e-12:
            integrand = 2 * sp.pi * (x_sym - axis_sym) * (f_sym - g_sym)
            mid_val = _high_prec_float(
                (f_sym - g_sym).xreplace({x_sym: sp.Float(0.5 * (a_f + b_f), 20)})
            )
            if mid_val is not None and mid_val < 0:
                integrand = -integrand
        res = definite_integral_steps(converter.from_sympy(integrand), lower, upper, var=var)
        label = f"Form cylindrical shell integrand 2*pi * radius({var} - {axis_sym}) * height."
    else:
        return UnsolvedResult(
            query=query,
            reason=f"Unknown volume method {method!r}; expected 'disk_washer' or 'shell'.",
            reason_code="unsupported",
            steps=(),
        )

    if isinstance(res, ExactResult):
        intro = _step(
            rule=f"integral.volume_{method}_setup",
            before=expr_ast,
            after=converter.from_sympy(integrand),
            explanation=label,
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"Integrand = {integrand}.",
        )
        return ExactResult(query=query, value=res.value, steps=(intro, *res.steps))
    return res
