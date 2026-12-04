"""Infinite-limit derivation strategies extracted from limits.py."""

from __future__ import annotations

from typing import TYPE_CHECKING

import sympy as sp

from stepsolver.derivation.model import (
    BackendDerivationStep,
    BackendIdentity,
    BackendLimit,
    BackendMathNote,
)
from stepsolver.results import VerificationMethod

if TYPE_CHECKING:
    from collections.abc import Callable

_POWER_ARITY = 2


def _has_fractional_power(expression: sp.Basic) -> bool:
    return any(
        len(p.args) == _POWER_ARITY
        and isinstance(p.args[1], sp.Rational)
        and not isinstance(p.args[1], sp.Integer)
        for p in expression.atoms(sp.Pow)
    )


def _derive_unscaled_radical_conjugate(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    *,
    result: sp.Basic,
    displayed: BackendLimit,
) -> tuple[BackendDerivationStep, ...]:
    candidate_radicand = sp.expand((expression + variable) ** 2)
    if _has_fractional_power(candidate_radicand) or (
        sp.simplify(expression - (sp.sqrt(candidate_radicand) - variable)) != sp.Integer(0)
    ):
        return ()
    try:
        rad_poly = sp.Poly(candidate_radicand, variable)
    except sp.PolynomialError:
        return ()
    if rad_poly.degree() != _POWER_ARITY or rad_poly.coeff_monomial(variable**2) != sp.Integer(1):
        return ()
    linear_coeff = rad_poly.coeff_monomial(variable)
    const_coeff = rad_poly.coeff_monomial(1)
    if (linear_coeff == sp.Integer(0) and const_coeff == sp.Integer(0)) or (
        sp.simplify(result - linear_coeff / 2) != sp.Integer(0)
    ):
        return ()
    root_expr = sp.sqrt(candidate_radicand)
    conjugate = root_expr + variable
    rationalized = (linear_coeff * variable + const_coeff) / conjugate
    normalized = (linear_coeff + const_coeff / variable) / (
        sp.sqrt(1 + linear_coeff / variable + const_coeff / variable**2) + 1
    )
    rationalized_limit = BackendLimit(
        expression=rationalized,
        variable=variable,
        point=point,
        direction=direction,
    )
    normalized_limit = BackendLimit(
        expression=normalized,
        variable=variable,
        point=point,
        direction=direction,
    )
    return (
        BackendDerivationStep(
            rule="Multiply by the conjugate",
            before=displayed,
            after=rationalized_limit,
            explanation=(
                "Multiply numerator and denominator by the radical conjugate to "
                "remove the subtraction."
            ),
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail=("Multiplying by the conjugate over itself preserves the limit."),
            notes=(BackendMathNote(label="Conjugate", expression=conjugate),),
        ),
        BackendDerivationStep(
            rule="Divide by the leading variable",
            before=rationalized_limit,
            after=normalized_limit,
            explanation=(
                "Divide numerator and denominator by the positive variable to "
                "isolate terms tending to zero."
            ),
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail=(
                "Dividing by the positive variable preserves the quotient near infinity."
            ),
        ),
        BackendDerivationStep(
            rule="Evaluate the normalized limit",
            before=normalized_limit,
            after=result,
            explanation=(
                "The 1/x and 1/x^2 terms vanish as x approaches infinity, giving the finite limit."
            ),
            verification_method=VerificationMethod.EXACT_ARITHMETIC,
            verification_detail="Reciprocal powers vanish at infinity.",
        ),
    )


def derive_infinite_radical_conjugate(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Rationalize ``sqrt(x**2+b*x+c)-x`` or ``x*(sqrt(x**2+c)-x)`` at +oo."""
    if point != sp.oo or not _has_fractional_power(expression):
        return ()

    displayed = BackendLimit(
        expression=expression,
        variable=variable,
        point=point,
        direction=direction,
    )
    unscaled = _derive_unscaled_radical_conjugate(
        expression, variable, point, direction, result=result, displayed=displayed
    )
    if unscaled:
        return unscaled

    difference = sp.simplify(expression / variable)
    radicand = sp.simplify((difference + variable) ** 2)
    constant = sp.simplify(radicand - variable**2)
    if constant.has(variable) or constant.is_positive is not True:
        return ()
    root = sp.sqrt(variable**2 + constant)
    if sp.simplify(difference - (root - variable)) != sp.Integer(0):
        return ()
    rationalized = constant * variable / (root + variable)
    normalized = constant / (sp.sqrt(1 + constant / variable**2) + 1)
    if sp.simplify(result - constant / 2) != sp.Integer(0):
        return ()
    rationalized_limit = BackendLimit(
        expression=rationalized,
        variable=variable,
        point=point,
        direction=direction,
    )
    normalized_limit = BackendLimit(
        expression=normalized,
        variable=variable,
        point=point,
        direction=direction,
    )
    return (
        BackendDerivationStep(
            rule="Multiply by the conjugate",
            before=displayed,
            after=rationalized_limit,
            explanation="Use the conjugate so the difference of squares removes the subtraction.",
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail="Multiplying by the conjugate quotient preserves the expression.",
            notes=(BackendMathNote(label="Conjugate", expression=root + variable),),
        ),
        BackendDerivationStep(
            rule="Divide by the leading variable",
            before=rationalized_limit,
            after=normalized_limit,
            explanation=(
                "Divide numerator and denominator by the positive variable to expose terms "
                "that vanish at infinity."
            ),
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail="The normalized quotient is equal for sufficiently large values.",
        ),
        BackendDerivationStep(
            rule="Evaluate the normalized limit",
            before=normalized_limit,
            after=result,
            explanation="The reciprocal-square term tends to zero, so substitute its limit.",
            verification_method=VerificationMethod.EXACT_ARITHMETIC,
            verification_detail="Continuity of the square root gives the exact value.",
        ),
    )


def _all_exponentials_decay(
    exps: list[sp.Basic],
    variable: sp.Symbol,
    point: sp.Basic,
) -> bool:
    for exp_atom in exps:
        try:
            if sp.limit(exp_atom.args[0], variable, point) != -sp.oo:
                return False
        except (TypeError, ValueError, ZeroDivisionError, NotImplementedError):
            return False
    return True


def _find_decaying_scaled_quotient(
    num: sp.Basic,
    den: sp.Basic,
    exp_args: list[sp.Basic],
    variable: sp.Symbol,
    point: sp.Basic,
    *,
    result: sp.Basic,
) -> sp.Basic | None:
    for scale_arg in (-exp_arg for exp_arg in exp_args):
        scale = sp.exp(scale_arg)
        scaled_num = sp.expand(sp.powsimp(num * scale))
        scaled_den = sp.expand(sp.powsimp(den * scale))
        if scaled_den == sp.Integer(0):
            continue
        rem_num_exps = [atom for atom in scaled_num.atoms(sp.exp) if atom.has(variable)]
        rem_den_exps = [atom for atom in scaled_den.atoms(sp.exp) if atom.has(variable)]
        if scaled_num.subs({atom: sp.Integer(0) for atom in rem_num_exps}).has(variable):
            continue
        if scaled_den.subs({atom: sp.Integer(0) for atom in rem_den_exps}).has(variable):
            continue
        if not _all_exponentials_decay(rem_num_exps + rem_den_exps, variable, point):
            continue
        lim_num = scaled_num.subs({atom: sp.Integer(0) for atom in rem_num_exps})
        lim_den = scaled_den.subs({atom: sp.Integer(0) for atom in rem_den_exps})
        if lim_den != sp.Integer(0) and sp.simplify(lim_num / lim_den - result) == sp.Integer(0):
            return scaled_num / scaled_den
    return None


def _derive_exponential_asymptote(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Derive finite limits of tanh(u) and exponential ratios at +-oo."""
    if getattr(result, "is_finite", None) is not True:
        return ()
    displayed_limit = BackendLimit(
        expression=expression,
        variable=variable,
        point=point,
        direction=direction,
    )
    steps: list[BackendDerivationStep] = []
    working_expr = expression
    current_limit = displayed_limit
    if expression.func is sp.tanh and len(expression.args) == 1:
        arg = expression.args[0]
        working_expr = (sp.exp(arg) - sp.exp(-arg)) / (sp.exp(arg) + sp.exp(-arg))
        exp_limit = BackendLimit(
            expression=working_expr,
            variable=variable,
            point=point,
            direction=direction,
        )
        steps.append(
            BackendDerivationStep(
                rule="Express hyperbolic tangent in exponentials",
                before=displayed_limit,
                after=exp_limit,
                explanation="Rewrite tanh(u) as (e^u - e^(-u)) / (e^u + e^(-u)).",
                verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                verification_detail="Hyperbolic tangent equals sinh divided by cosh.",
            )
        )
        current_limit = exp_limit

    num, den = sp.fraction(sp.together(working_expr))
    if not (num.has(sp.exp) or den.has(sp.exp)):
        return ()
    exp_args = [
        exp_atom.args[0]
        for exp_atom in working_expr.atoms(sp.exp)
        if exp_atom.args[0].has(variable)
    ]
    if not exp_args:
        return ()
    scaled_quotient = _find_decaying_scaled_quotient(
        num, den, exp_args, variable, point, result=result
    )
    if scaled_quotient is None:
        return ()
    scaled_limit = BackendLimit(
        expression=scaled_quotient,
        variable=variable,
        point=point,
        direction=direction,
    )
    steps.extend(
        (
            BackendDerivationStep(
                rule="Factor out the dominant exponential term",
                before=current_limit,
                after=scaled_limit,
                explanation=(
                    "Multiply numerator and denominator by the reciprocal of the dominant "
                    "exponential so all remaining exponential terms decay to zero."
                ),
                verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                verification_detail=(
                    "Scaling numerator and denominator by the same nonzero exponential "
                    "preserves the quotient."
                ),
            ),
            BackendDerivationStep(
                rule="Evaluate the decaying exponentials",
                before=scaled_limit,
                after=result,
                explanation="Each decaying exponential tends to 0, leaving the ratio of constants.",
                verification_method=VerificationMethod.EXACT_ARITHMETIC,
                verification_detail="Direct limit laws apply to the remaining constants.",
            ),
        )
    )
    return tuple(steps)


def _derive_rational_or_atan_infinite(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    result: sp.Basic,
    displayed_limit: BackendLimit,
) -> tuple[BackendDerivationStep, ...]:
    numerator, denominator = sp.fraction(sp.together(expression))
    try:
        numerator_polynomial = sp.Poly(numerator, variable)
        denominator_polynomial = sp.Poly(denominator, variable)
    except sp.PolynomialError:
        numerator_polynomial = None
        denominator_polynomial = None
    if numerator_polynomial is not None and denominator_polynomial is not None:
        numerator_degree = numerator_polynomial.degree()
        denominator_degree = denominator_polynomial.degree()
        if numerator_degree <= denominator_degree:
            numerator_leading = (
                numerator_polynomial.coeff_monomial(variable**numerator_degree)
                * variable**numerator_degree
            )
            denominator_leading = (
                denominator_polynomial.coeff_monomial(variable**denominator_degree)
                * variable**denominator_degree
            )
            return (
                BackendDerivationStep(
                    rule="Compare the leading powers",
                    before=displayed_limit,
                    after=result,
                    explanation=(
                        "At infinity, the highest-degree terms determine the ratio's limiting "
                        "behavior."
                    ),
                    verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    verification_detail=(
                        "Lower-degree terms vanish relative to the leading powers."
                    ),
                    notes=(
                        BackendMathNote(
                            label="Leading-term ratio",
                            expression=BackendLimit(
                                expression=numerator_leading / denominator_leading,
                                variable=variable,
                                point=point,
                            ),
                        ),
                    ),
                ),
            )
    if expression.has(sp.exp(variable)) and result in {sp.oo, -sp.oo}:
        generic_exponent = sp.Symbol("n", positive=True)
        return (
            BackendDerivationStep(
                rule="Use exponential growth",
                before=displayed_limit,
                after=result,
                explanation="An exponential grows faster than every fixed power of the variable.",
                verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                verification_detail="The standard exponential-over-power growth rule applies.",
                notes=(
                    BackendMathNote(
                        label="Growth rule",
                        expression=BackendIdentity(
                            left=BackendLimit(
                                expression=sp.exp(variable) / variable**generic_exponent,
                                variable=variable,
                                point=sp.oo,
                            ),
                            right=sp.oo,
                        ),
                    ),
                ),
            ),
        )
    if expression.func is sp.atan and len(expression.args) == 1:
        arg = expression.args[0]
        try:
            arg_limit = sp.limit(arg, variable, point)
        except (TypeError, ValueError, ZeroDivisionError, NotImplementedError):
            arg_limit = None
        if arg_limit in {sp.oo, -sp.oo}:
            expected_atan = sp.pi / 2 if arg_limit == sp.oo else -sp.pi / 2
            if sp.simplify(result - expected_atan) == sp.Integer(0):
                return (
                    BackendDerivationStep(
                        rule="Apply the inverse-tangent horizontal asymptote",
                        before=displayed_limit,
                        after=result,
                        explanation=(
                            "As its argument grows without bound toward positive (or negative) "
                            "infinity, arctan approaches pi/2 (or -pi/2)."
                        ),
                        verification_method=VerificationMethod.BACKEND_IDENTITY,
                        verification_detail="The inverse-tangent asymptote evaluates the limit.",
                        notes=(
                            BackendMathNote(
                                label="Asymptote",
                                expression=BackendIdentity(
                                    left=BackendLimit(
                                        expression=sp.atan(variable),
                                        variable=variable,
                                        point=arg_limit,
                                    ),
                                    right=expected_atan,
                                ),
                            ),
                        ),
                    ),
                )
    return ()


def _derive_reciprocal_substitution(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    result: sp.Basic,
    *,
    displayed_limit: BackendLimit,
    derive_limit_fn: Callable[
        [sp.Basic, sp.Symbol, sp.Basic, str | None, sp.Basic],
        tuple[BackendDerivationStep, ...],
    ],
) -> tuple[BackendDerivationStep, ...]:
    has_reciprocal = any(
        len(power.args) == _POWER_ARITY
        and power.args[0] == variable
        and power.args[1] == sp.Integer(-1)
        for power in expression.atoms(sp.Pow)
    )
    if not has_reciprocal:
        return ()
    sub_name = "t" if any(sym.name == "u" for sym in expression.free_symbols) else "u"
    sub_var = sp.Symbol(sub_name, real=True)
    transformed = sp.together(expression.subs(variable, sp.Integer(1) / sub_var))
    if transformed == expression or transformed.has(variable):
        return ()
    inner_steps = derive_limit_fn(transformed, sub_var, sp.Integer(0), None, result)
    if not inner_steps:
        return ()
    substituted_limit = BackendLimit(
        expression=transformed,
        variable=sub_var,
        point=sp.Integer(0),
        direction=None,
    )
    return (
        BackendDerivationStep(
            rule="Substitute reciprocal variable",
            before=displayed_limit,
            after=substituted_limit,
            explanation=(
                f"Substitute {sub_var} = 1/{variable}; as {variable} -> {point}, {sub_var} -> 0."
            ),
            verification_method=VerificationMethod.SUBSTITUTION,
            verification_detail=("Replacing 1/x with u transforms the infinite limit to u -> 0."),
            notes=(
                BackendMathNote(
                    label="Substitution",
                    expression=BackendIdentity(
                        left=sub_var,
                        right=sp.Integer(1) / variable,
                    ),
                ),
            ),
        ),
        *inner_steps,
    )


def derive_infinite_limit(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
    *,
    derive_limit_fn: Callable[
        [sp.Basic, sp.Symbol, sp.Basic, str | None, sp.Basic],
        tuple[BackendDerivationStep, ...],
    ]
    | None = None,
) -> tuple[BackendDerivationStep, ...]:
    """Derive rational, exponential, atan, and reciprocal-substituted infinite limits."""
    displayed_limit = BackendLimit(
        expression=expression,
        variable=variable,
        point=point,
        direction=direction,
    )
    rational_or_atan = _derive_rational_or_atan_infinite(
        expression, variable, point, result, displayed_limit
    )
    if rational_or_atan:
        return rational_or_atan

    exp_steps = _derive_exponential_asymptote(expression, variable, point, direction, result)
    if exp_steps:
        return exp_steps

    if derive_limit_fn is not None:
        return _derive_reciprocal_substitution(
            expression,
            variable,
            point,
            result,
            displayed_limit=displayed_limit,
            derive_limit_fn=derive_limit_fn,
        )
    return ()
