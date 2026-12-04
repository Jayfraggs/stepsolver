"""Table-parity, exponential-fallback, parametric, and completing-square integral matchers."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

import sympy as sp

from stepsolver.certified import certified_constant_sign
from stepsolver.sympy_support import differentiates_on_real_intervals

_POWER_ARITY = 2
_QUADRATIC_DEGREE = 2
_U_VAR = sp.Symbol("_u_sub", real=True)


@dataclass(frozen=True, slots=True, kw_only=True)
class MatchedIndefiniteIntegral:
    """Structured antiderivative match for execution and classroom derivation steps."""

    antiderivative: sp.Basic
    result: sp.Basic
    kind: str
    coefficient: sp.Basic
    inner: sp.Basic
    slope: sp.Basic
    canonical_integrand: sp.Basic
    canonical_antiderivative: sp.Basic
    rule: str
    explanation: str
    shift: sp.Basic | None = None
    radius: sp.Basic | None = None
    leading_coeff: sp.Basic | None = None
    constraint_expr: sp.Basic | None = None


_TRIG_FUNCS: tuple[object, ...] = (
    sp.sin,
    sp.cos,
    sp.tan,
    sp.sec,
    sp.csc,
    sp.cot,
)
_HYP_FUNCS: tuple[object, ...] = (
    sp.sinh,
    sp.cosh,
    sp.tanh,
    sp.sech,
    sp.csch,
    sp.coth,
)
_INV_HYP_FUNCS: tuple[object, ...] = (sp.asinh, sp.acosh, sp.atanh)


@cache
def _canonical_lookup() -> dict[sp.Basic, tuple[sp.Basic, sp.Basic, str, str, str]]:
    """Build canonical integral lookup table lazily on first integration query."""
    trig_table: tuple[tuple[sp.Basic, sp.Basic, str, str], ...] = (
        (
            sp.sec(_U_VAR) ** 2,
            sp.tan(_U_VAR),
            "Use the secant-squared antiderivative",
            "Since d/du tan(u) = sec(u)^2, the antiderivative is tan(u) + C.",
        ),
        (
            sp.csc(_U_VAR) ** 2,
            -sp.cot(_U_VAR),
            "Use the cosecant-squared antiderivative",
            "Since d/du (-cot(u)) = csc(u)^2, the antiderivative is -cot(u) + C.",
        ),
        (
            sp.sec(_U_VAR) * sp.tan(_U_VAR),
            sp.sec(_U_VAR),
            "Use the secant-tangent antiderivative",
            "Since d/du sec(u) = sec(u)*tan(u), the antiderivative is sec(u) + C.",
        ),
        (
            sp.csc(_U_VAR) * sp.cot(_U_VAR),
            -sp.csc(_U_VAR),
            "Use the cosecant-cotangent antiderivative",
            "Since d/du (-csc(u)) = csc(u)*cot(u), the antiderivative is -csc(u) + C.",
        ),
        (
            sp.sec(_U_VAR),
            sp.log(sp.Abs(sp.sec(_U_VAR) + sp.tan(_U_VAR))),
            "Use the logarithmic secant antiderivative",
            "Multiply by (sec u + tan u)/(sec u + tan u) to integrate sec(u) as ln|sec u + tan u| + C.",
        ),
        (
            sp.csc(_U_VAR),
            -sp.log(sp.Abs(sp.csc(_U_VAR) + sp.cot(_U_VAR))),
            "Use the logarithmic cosecant antiderivative",
            "Multiply by (csc u + cot u)/(csc u + cot u) to obtain -ln|csc u + cot u| + C.",
        ),
        (
            sp.cot(_U_VAR),
            sp.log(sp.Abs(sp.sin(_U_VAR))),
            "Use the logarithmic cotangent antiderivative",
            "Write cot(u) = cos(u)/sin(u) and substitute v = sin(u) to obtain ln|sin(u)| + C.",
        ),
        (
            sp.tan(_U_VAR),
            -sp.log(sp.Abs(sp.cos(_U_VAR))),
            "Use the logarithmic tangent antiderivative",
            "Write tan(u) = sin(u)/cos(u) and substitute v = cos(u) to obtain -ln|cos(u)| + C.",
        ),
    )

    hyp_table: tuple[tuple[sp.Basic, sp.Basic, str, str], ...] = (
        (
            sp.sech(_U_VAR) ** 2,
            sp.tanh(_U_VAR),
            "Use the hyperbolic secant-squared antiderivative",
            "Since d/du tanh(u) = sech(u)^2, the antiderivative is tanh(u) + C.",
        ),
        (
            sp.csch(_U_VAR) ** 2,
            -sp.coth(_U_VAR),
            "Use the hyperbolic cosecant-squared antiderivative",
            "Since d/du (-coth(u)) = csch(u)^2, the antiderivative is -coth(u) + C.",
        ),
        (
            sp.sech(_U_VAR) * sp.tanh(_U_VAR),
            -sp.sech(_U_VAR),
            "Use the hyperbolic secant-tangent antiderivative",
            "Since d/du (-sech(u)) = sech(u)*tanh(u), the antiderivative is -sech(u) + C.",
        ),
        (
            sp.csch(_U_VAR) * sp.coth(_U_VAR),
            -sp.csch(_U_VAR),
            "Use the hyperbolic cosecant-cotangent antiderivative",
            "Since d/du (-csch(u)) = csch(u)*coth(u), the antiderivative is -csch(u) + C.",
        ),
        (
            sp.tanh(_U_VAR),
            sp.log(sp.cosh(_U_VAR)),
            "Use the logarithmic hyperbolic tangent antiderivative",
            "Write tanh(u) = sinh(u)/cosh(u) with cosh(u) > 0 to obtain ln(cosh(u)) + C.",
        ),
        (
            sp.coth(_U_VAR),
            sp.log(sp.Abs(sp.sinh(_U_VAR))),
            "Use the logarithmic hyperbolic cotangent antiderivative",
            "Write coth(u) = cosh(u)/sinh(u) to obtain ln|sinh(u)| + C away from u = 0.",
        ),
        (
            sp.sech(_U_VAR),
            sp.Integer(2) * sp.atan(sp.tanh(_U_VAR / sp.Integer(2))),
            "Use the hyperbolic secant antiderivative",
            (
                "Rewrite sech(u) = 2/(e^u + e^-u) or substitute t = tanh(u/2) to get "
                "2*arctan(tanh(u/2)) + C."
            ),
        ),
        (
            sp.csch(_U_VAR),
            sp.log(sp.Abs(sp.tanh(_U_VAR / sp.Integer(2)))),
            "Use the hyperbolic cosecant antiderivative",
            "Substitute t = tanh(u/2) to integrate csch(u) as ln|tanh(u/2)| + C.",
        ),
        (
            sp.sinh(_U_VAR),
            sp.cosh(_U_VAR),
            "Use the hyperbolic sine antiderivative",
            "Since d/du cosh(u) = sinh(u), the antiderivative is cosh(u) + C.",
        ),
        (
            sp.cosh(_U_VAR),
            sp.sinh(_U_VAR),
            "Use the hyperbolic cosine antiderivative",
            "Since d/du sinh(u) = cosh(u), the antiderivative is sinh(u) + C.",
        ),
    )

    inv_hyp_table: tuple[tuple[sp.Basic, sp.Basic, str, str], ...] = (
        (
            sp.asinh(_U_VAR),
            _U_VAR * sp.asinh(_U_VAR) - sp.sqrt(_U_VAR**2 + sp.Integer(1)),
            "Integrate inverse hyperbolic sine by parts",
            (
                "Apply integration by parts with u = arsinh(v) and dv = dv to obtain "
                "v*arsinh(v) - sqrt(v^2 + 1) + C."
            ),
        ),
        (
            sp.acosh(_U_VAR),
            _U_VAR * sp.acosh(_U_VAR) - sp.sqrt(_U_VAR**2 - sp.Integer(1)),
            "Integrate inverse hyperbolic cosine by parts",
            "Apply integration by parts with u = arcosh(v) and dv = dv for v > 1.",
        ),
        (
            sp.atanh(_U_VAR),
            _U_VAR * sp.atanh(_U_VAR) + sp.log(sp.Abs(sp.Integer(1) - _U_VAR**2)) / sp.Integer(2),
            "Integrate inverse hyperbolic tangent by parts",
            "Apply integration by parts with u = artanh(v) and dv = dv on |v| < 1.",
        ),
    )

    return {
        **{pat: (pat, anti, rule, expl, "trig_table") for pat, anti, rule, expl in trig_table},
        sp.cos(_U_VAR) ** (-2): (*trig_table[0], "trig_table"),
        sp.sin(_U_VAR) ** (-2): (*trig_table[1], "trig_table"),
        sp.sin(_U_VAR) * sp.cos(_U_VAR) ** (-2): (*trig_table[2], "trig_table"),
        sp.cos(_U_VAR) * sp.sin(_U_VAR) ** (-2): (*trig_table[3], "trig_table"),
        sp.cos(_U_VAR) ** (-1): (*trig_table[4], "trig_table"),
        sp.sin(_U_VAR) ** (-1): (*trig_table[5], "trig_table"),
        sp.cos(_U_VAR) / sp.sin(_U_VAR): (*trig_table[6], "trig_table"),
        sp.sin(_U_VAR) / sp.cos(_U_VAR): (*trig_table[7], "trig_table"),
        **{pat: (pat, anti, rule, expl, "hyperbolic_table") for pat, anti, rule, expl in hyp_table},
        sp.cosh(_U_VAR) ** (-2): (*hyp_table[0], "hyperbolic_table"),
        sp.sinh(_U_VAR) ** (-2): (*hyp_table[1], "hyperbolic_table"),
        sp.sinh(_U_VAR) * sp.cosh(_U_VAR) ** (-2): (*hyp_table[2], "hyperbolic_table"),
        sp.cosh(_U_VAR) * sp.sinh(_U_VAR) ** (-2): (*hyp_table[3], "hyperbolic_table"),
        sp.sinh(_U_VAR) / sp.cosh(_U_VAR): (*hyp_table[4], "hyperbolic_table"),
        sp.cosh(_U_VAR) / sp.sinh(_U_VAR): (*hyp_table[5], "hyperbolic_table"),
        sp.cosh(_U_VAR) ** (-1): (*hyp_table[6], "hyperbolic_table"),
        sp.sinh(_U_VAR) ** (-1): (*hyp_table[7], "hyperbolic_table"),
        **{
            pat: (pat, anti, rule, expl, "inv_hyperbolic_table")
            for pat, anti, rule, expl in inv_hyp_table
        },
    }


def _extract_shared_linear_arg(
    integrand: sp.Basic,
    variable: sp.Symbol,
) -> tuple[sp.Basic, sp.Basic] | None:
    """Return ``(arg, slope)`` if all trig/hyp calls share one linear argument in ``variable``."""
    args_found = [
        atom.args[0]
        for func in (*_TRIG_FUNCS, *_HYP_FUNCS, *_INV_HYP_FUNCS)
        for atom in integrand.atoms(func)
        if len(atom.args) == 1 and atom.args[0].has(variable)
    ]
    if not args_found:
        return None
    first = args_found[0]
    try:
        poly = sp.Poly(first, variable)
    except (sp.PolynomialError, TypeError, ValueError):
        return None
    if poly.degree() != 1:
        return None
    slope = poly.coeff_monomial(variable)
    if slope.has(variable) or slope == sp.Integer(0):
        return None
    if any(sp.simplify(arg - first) != sp.Integer(0) for arg in args_found[1:]):
        return None
    return (first, slope)


def _match_canonical_core(core_u: sp.Basic) -> tuple[sp.Basic, sp.Basic, str, str, str] | None:
    return _canonical_lookup().get(core_u)


def match_table_integral(
    integrand: sp.Basic,
    variable: sp.Symbol,
) -> MatchedIndefiniteIntegral | None:
    """Match trig reciprocal, hyperbolic, or inverse-hyperbolic integrand with linear inner u."""
    linear = _extract_shared_linear_arg(integrand, variable)
    if linear is None:
        return None
    arg, slope = linear
    expr_in_u = sp.simplify(
        integrand.subs(variable, (_U_VAR - sp.simplify(arg - slope * variable)) / slope)
    )
    if expr_in_u.has(variable):
        return None
    coeff, core_u = expr_in_u.as_independent(_U_VAR, as_Add=False)
    if coeff.has(_U_VAR) or not core_u.has(_U_VAR):
        return None
    matched = _match_canonical_core(core_u)
    if matched is None:
        return None
    pat_u, anti_u, rule, expl, kind = matched
    scale = sp.simplify(coeff / slope)
    anti_raw = anti_u.subs(_U_VAR, arg)
    full_anti = anti_raw if scale == sp.Integer(1) else scale * anti_raw
    return MatchedIndefiniteIntegral(
        antiderivative=full_anti,
        result=sp.Add(full_anti, sp.Symbol("C"), evaluate=False),
        kind=kind,
        coefficient=coeff,
        inner=arg,
        slope=slope,
        canonical_integrand=pat_u,
        canonical_antiderivative=anti_u,
        rule=rule,
        explanation=expl,
    )


def _positive_radius(expr: sp.Basic) -> sp.Basic | None:
    """Extract positive sqrt(expr) for numeric constants or exact symbolic squares a^2."""
    if not expr.free_symbols:
        if certified_constant_sign(expr) == 1:
            return sp.simplify(sp.sqrt(expr))
        return None
    factors: list[sp.Basic] = []
    for factor in expr.as_ordered_factors():
        if not factor.free_symbols:
            if certified_constant_sign(factor) != 1:
                return None
            factors.append(sp.simplify(sp.sqrt(factor)))
        elif (
            factor.func is sp.Pow
            and len(factor.args) == _POWER_ARITY
            and factor.args[1].is_integer is True
            and int(str(factor.args[1])) % _POWER_ARITY == 0
        ):
            half_exp = sp.Integer(int(str(factor.args[1])) // _POWER_ARITY)
            factors.append(sp.Pow(factor.args[0], half_exp))
        else:
            return None
    return sp.Mul(*factors) if factors else sp.Integer(1)


def _split_sqrt_denominator(
    denominator: sp.Basic,
    variable: sp.Symbol,
) -> tuple[sp.Basic, sp.Basic] | None:
    """Extract ``(const_factor, radicand)`` if ``denominator == const * sqrt(Q(x))``."""
    const_factor, var_part = denominator.as_independent(variable, as_Add=False)
    if (
        var_part.func is sp.Pow
        and len(var_part.args) == _POWER_ARITY
        and var_part.args[1] == sp.Rational(1, 2)
    ):
        return (const_factor, var_part.args[0])
    return None


def _match_reciprocal_quadratic(
    num: sp.Basic,
    den: sp.Basic,
    variable: sp.Symbol,
) -> MatchedIndefiniteIntegral | None:
    try:
        poly = sp.Poly(den, variable)
    except (sp.PolynomialError, TypeError, ValueError):
        return None
    if poly.degree() != _QUADRATIC_DEGREE:
        return None
    a_c, b_c, d_c = poly.all_coeffs()
    shift = sp.simplify(b_c / (sp.Integer(2) * a_c))
    q_const = sp.simplify(d_c - b_c**2 / (sp.Integer(4) * a_c))
    p_ratio = sp.simplify(q_const / a_c)
    u_expr = variable + shift
    r_pos = _positive_radius(p_ratio)
    if r_pos is not None:
        can_int = sp.Integer(1) / (_U_VAR**2 + r_pos**2)
        can_anti = sp.atan(_U_VAR / r_pos) / r_pos
        anti = sp.simplify(num / (a_c * r_pos)) * sp.atan(u_expr / r_pos)
        return MatchedIndefiniteIntegral(
            antiderivative=anti,
            result=sp.Add(anti, sp.Symbol("C"), evaluate=False),
            kind="quadratic_atan",
            coefficient=sp.simplify(num / a_c),
            inner=u_expr,
            slope=sp.Integer(1),
            canonical_integrand=can_int,
            canonical_antiderivative=can_anti,
            rule="Apply the arctangent formula after completing the square",
            explanation=(
                "Rewrite A*x^2 + B*x + D as A*((x + h)^2 + r^2) and apply (1/r)*arctan(u/r)."
            ),
            shift=shift,
            radius=r_pos,
            leading_coeff=a_c,
            constraint_expr=sp.Ne(r_pos, sp.Integer(0)) if r_pos.free_symbols else None,
        )
    r_neg = _positive_radius(-p_ratio)
    if r_neg is not None:
        can_int = sp.Integer(1) / (_U_VAR**2 - r_neg**2)
        log_pair = sp.log(sp.Abs(_U_VAR - r_neg)) - sp.log(sp.Abs(_U_VAR + r_neg))
        can_anti = log_pair / (sp.Integer(2) * r_neg)
        anti = sp.simplify(num / (sp.Integer(2) * a_c * r_neg)) * (
            sp.log(sp.Abs(u_expr - r_neg)) - sp.log(sp.Abs(u_expr + r_neg))
        )
        return MatchedIndefiniteIntegral(
            antiderivative=anti,
            result=sp.Add(anti, sp.Symbol("C"), evaluate=False),
            kind="quadratic_log",
            coefficient=sp.simplify(num / a_c),
            inner=u_expr,
            slope=sp.Integer(1),
            canonical_integrand=can_int,
            canonical_antiderivative=can_anti,
            rule="Integrate the difference of squares via partial fractions and logarithms",
            explanation="Factor u^2 - r^2 = (u - r)(u + r) and integrate each linear term.",
            shift=shift,
            radius=r_neg,
            leading_coeff=a_c,
            constraint_expr=sp.Ne(r_neg, sp.Integer(0)) if r_neg.free_symbols else None,
        )
    return None


def _match_sqrt_quadratic(
    num: sp.Basic,
    const_den: sp.Basic,
    radicand: sp.Basic,
    variable: sp.Symbol,
) -> MatchedIndefiniteIntegral | None:
    try:
        poly = sp.Poly(radicand, variable)
    except (sp.PolynomialError, TypeError, ValueError):
        return None
    if poly.degree() != _QUADRATIC_DEGREE:
        return None
    a_c, b_c, d_c = poly.all_coeffs()
    shift = sp.simplify(b_c / (sp.Integer(2) * a_c))
    q_const = sp.simplify(d_c - b_c**2 / (sp.Integer(4) * a_c))
    u_expr = variable + shift
    neg_a_root = _positive_radius(-a_c)
    if neg_a_root is not None:
        r_asin = _positive_radius(sp.simplify(-q_const / a_c))
        if r_asin is not None:
            anti = sp.simplify(num / (const_den * neg_a_root)) * sp.asin(u_expr / r_asin)
            return MatchedIndefiniteIntegral(
                antiderivative=anti,
                result=sp.Add(anti, sp.Symbol("C"), evaluate=False),
                kind="quadratic_sqrt_asin",
                coefficient=sp.simplify(num / (const_den * neg_a_root)),
                inner=u_expr,
                slope=sp.Integer(1),
                canonical_integrand=sp.Integer(1) / sp.sqrt(r_asin**2 - _U_VAR**2),
                canonical_antiderivative=sp.asin(_U_VAR / r_asin),
                rule="Apply the inverse-sine antiderivative after completing the square",
                explanation="Express the radicand as k*(r^2 - u^2) and apply arcsin(u/r).",
                shift=shift,
                radius=r_asin,
                leading_coeff=-a_c,
                constraint_expr=sp.Gt(r_asin, sp.Integer(0)) if r_asin.free_symbols else None,
            )
    pos_a_root = _positive_radius(a_c)
    if pos_a_root is not None:
        r_pos = _positive_radius(sp.simplify(q_const / a_c))
        if r_pos is not None:
            anti = sp.simplify(num / (const_den * pos_a_root)) * sp.asinh(u_expr / r_pos)
            return MatchedIndefiniteIntegral(
                antiderivative=anti,
                result=sp.Add(anti, sp.Symbol("C"), evaluate=False),
                kind="quadratic_sqrt_asinh",
                coefficient=sp.simplify(num / (const_den * pos_a_root)),
                inner=u_expr,
                slope=sp.Integer(1),
                canonical_integrand=sp.Integer(1) / sp.sqrt(_U_VAR**2 + r_pos**2),
                canonical_antiderivative=sp.asinh(_U_VAR / r_pos),
                rule="Apply the inverse hyperbolic sine antiderivative after completing the square",
                explanation="Express the radicand as k*(u^2 + r^2) and apply arsinh(u/r).",
                shift=shift,
                radius=r_pos,
                leading_coeff=a_c,
                constraint_expr=sp.Gt(r_pos, sp.Integer(0)) if r_pos.free_symbols else None,
            )
        r_neg = _positive_radius(sp.simplify(-q_const / a_c))
        if r_neg is not None:
            anti = sp.simplify(num / (const_den * pos_a_root)) * sp.log(
                sp.Abs(u_expr + sp.sqrt(u_expr**2 - r_neg**2))
            )
            return MatchedIndefiniteIntegral(
                antiderivative=anti,
                result=sp.Add(anti, sp.Symbol("C"), evaluate=False),
                kind="quadratic_sqrt_log",
                coefficient=sp.simplify(num / (const_den * pos_a_root)),
                inner=u_expr,
                slope=sp.Integer(1),
                canonical_integrand=sp.Integer(1) / sp.sqrt(_U_VAR**2 - r_neg**2),
                canonical_antiderivative=sp.log(sp.Abs(_U_VAR + sp.sqrt(_U_VAR**2 - r_neg**2))),
                rule="Apply the hyperbolic cosine / logarithmic antiderivative for u^2 - r^2",
                explanation=(
                    "Express the radicand as k*(u^2 - r^2) and apply ln|u + sqrt(u^2 - r^2)|."
                ),
                shift=shift,
                radius=r_neg,
                leading_coeff=a_c,
                constraint_expr=sp.Gt(r_neg, sp.Integer(0)) if r_neg.free_symbols else None,
            )
    return None


def match_quadratic_cts_integral(
    integrand: sp.Basic,
    variable: sp.Symbol,
) -> MatchedIndefiniteIntegral | None:
    """Match parametric ``a`` and completing-the-square ``1/Q(x)`` and ``1/sqrt(Q(x))`` forms."""
    num, den = sp.fraction(sp.together(integrand))
    if num.has(variable) or not den.has(variable):
        return None
    sqrt_split = _split_sqrt_denominator(den, variable)
    if sqrt_split is not None:
        const_den, radicand = sqrt_split
        return _match_sqrt_quadratic(num, const_den, radicand, variable)
    return _match_reciprocal_quadratic(num, den, variable)


def exponential_hyperbolic_fallback(
    integrand: sp.Basic,
    variable: sp.Symbol,
) -> sp.Basic | None:
    """Integrate a hyperbolic expression by rewriting in exponentials when SymPy stays inert."""
    if not integrand.has(*_HYP_FUNCS):
        return None
    rewritten = sp.simplify(integrand.rewrite(sp.exp))
    anti = sp.integrate(rewritten, variable)
    if anti.has(sp.Integral):
        return None
    simplified = sp.simplify(anti)
    if differentiates_on_real_intervals(simplified, integrand, variable):
        return simplified
    return None


def positive_param_assumptions(expr: sp.Basic, variable: sp.Symbol) -> sp.Basic:
    """Substitute unrestricted parameter symbols with positive symbols for equivalence checks."""
    subs_map: dict[sp.Basic, sp.Basic] = {
        sym: sp.Symbol(sym.name, real=True, positive=True)
        for sym in expr.free_symbols
        if sym != variable
    }
    return expr.xreplace(subs_map) if subs_map else expr


__all__ = [
    "MatchedIndefiniteIntegral",
    "exponential_hyperbolic_fallback",
    "match_quadratic_cts_integral",
    "match_table_integral",
    "positive_param_assumptions",
]
