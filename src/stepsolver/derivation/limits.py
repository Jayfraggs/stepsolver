"""Human-readable finite and infinite limit strategies."""

from __future__ import annotations

import sympy as sp

from stepsolver.derivation.limits_bounded import derive_bounded_oscillation_limit
from stepsolver.derivation.limits_infinite import (
    derive_infinite_radical_conjugate,
    derive_infinite_limit,
)
from stepsolver.derivation.limits_lhopital import derive_lhopital_limit
from stepsolver.derivation.limits_two_sided import derive_two_sided_nonexistence
from stepsolver.derivation.model import (
    BackendDerivationStep,
    BackendIdentity,
    BackendLimit,
    BackendMathNote,
    BackendNotEqual,
)
from stepsolver.results import VerificationMethod

_POWER_ARITY = 2


def _derive_factorial_recurrence_limit(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Cancel neighboring factorials before evaluating an infinite limit."""
    if point not in {sp.oo, -sp.oo} or not expression.has(sp.factorial(variable)):
        return ()
    simplified = sp.simplify(expression)
    if simplified == expression or simplified.has(sp.factorial):
        return ()
    try:
        simplified_result = sp.limit(simplified, variable, point)
    except (NotImplementedError, TypeError, ValueError):
        return ()
    if sp.simplify(simplified_result - result) != sp.Integer(0):
        return ()
    displayed = BackendLimit(
        expression=expression,
        variable=variable,
        point=point,
        direction=direction,
    )
    simplified_limit = BackendLimit(
        expression=simplified,
        variable=variable,
        point=point,
        direction=direction,
    )
    generic = sp.Symbol("k", integer=True, positive=True)
    recurrence = BackendIdentity(
        left=sp.factorial(generic + 1),
        right=(generic + 1) * sp.factorial(generic),
    )
    return (
        BackendDerivationStep(
            rule="Apply the factorial recurrence",
            before=displayed,
            after=simplified_limit,
            explanation="Expand the larger neighboring factorial, then cancel the common one.",
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail="The factorial recurrence gives the simplified quotient exactly.",
            notes=(BackendMathNote(label="Factorial recurrence", expression=recurrence),),
        ),
        BackendDerivationStep(
            rule="Evaluate the simplified rational limit",
            before=simplified_limit,
            after=result,
            explanation="Compare the remaining leading powers as the variable tends to infinity.",
            verification_method=VerificationMethod.BACKEND_IDENTITY,
            verification_detail="The simplified rational expression has the displayed limit.",
        ),
    )


def _square_root_terms(expression: sp.Basic) -> tuple[sp.Basic, ...]:
    current = (
        (expression,)
        if expression.is_Pow
        and len(expression.args) == _POWER_ARITY
        and expression.args[1] == sp.Rational(1, 2)
        else ()
    )
    nested = tuple(item for argument in expression.args for item in _square_root_terms(argument))
    return (*current, *nested)


def _derive_radical_rationalization(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Rationalize a square-root difference that produces zero over zero."""
    rationalization = _radical_rationalization(expression, variable)
    if point in {sp.oo, -sp.oo} or rationalization is None:
        return ()
    conjugate, rationalized = rationalization
    substituted = sp.simplify(rationalized.subs(variable, point))
    if substituted != result or substituted.has(sp.zoo) or substituted.has(sp.nan):
        return ()
    displayed = BackendLimit(
        expression=expression,
        variable=variable,
        point=point,
        direction=direction,
    )
    rationalized_limit = BackendLimit(
        expression=rationalized,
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
                "Multiply numerator and denominator by the conjugate, then use the difference "
                "of squares to remove the radical from the numerator."
            ),
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail="The conjugate quotient equals one away from the hole.",
            notes=(BackendMathNote(label="Conjugate", expression=conjugate),),
        ),
        BackendDerivationStep(
            rule="Substitute into the rationalized expression",
            before=rationalized_limit,
            after=result,
            explanation="The rationalized expression is continuous at the approach point.",
            verification_method=VerificationMethod.EXACT_ARITHMETIC,
            verification_detail="Direct substitution gives the exact limit.",
        ),
    )


def _radical_rationalization(
    expression: sp.Basic,
    variable: sp.Symbol,
) -> tuple[sp.Basic, sp.Basic] | None:
    numerator, denominator = sp.fraction(sp.together(expression))
    square_roots = _square_root_terms(numerator)
    if len(square_roots) != 1:
        return None
    root = square_roots[0]
    constant = sp.simplify(root - numerator)
    if constant.has(variable) or constant == sp.Integer(0):
        return None
    if sp.simplify(numerator - (root - constant)) != sp.Integer(0):
        return None
    conjugate = root + constant
    radicand = root.args[0]
    rationalized = sp.cancel((radicand - constant**2) / (denominator * conjugate))
    if sp.simplify(rationalized - expression) != sp.Integer(0):
        return None
    return conjugate, rationalized


def _derive_variable_power_limit(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Handle variable powers using the exponential of a logarithm."""
    displayed = BackendLimit(
        expression=expression,
        variable=variable,
        point=point,
        direction=direction,
    )
    if expression == variable**variable and point == sp.Integer(0) and direction == "+":
        rewritten = sp.exp(variable * sp.log(variable))
        exponent_limit = BackendLimit(
            expression=variable * sp.log(variable),
            variable=variable,
            point=point,
            direction=direction,
        )
        if result != sp.Integer(1):
            return ()
        return (
            BackendDerivationStep(
                rule="Rewrite the variable power exponentially",
                before=displayed,
                after=BackendLimit(
                    expression=rewritten,
                    variable=variable,
                    point=point,
                    direction=direction,
                ),
                explanation="For positive x, write xˣ as e^(x log(x)).",
                verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                verification_detail="The exponential-logarithm identity holds for x > 0.",
                notes=(BackendMathNote(label="Exponent limit", expression=exponent_limit),),
            ),
            BackendDerivationStep(
                rule="Evaluate the exponent limit",
                before=exponent_limit,
                after=result,
                explanation="Since x log(x) tends to zero, continuity of e^t gives e^0 = 1.",
                verification_method=VerificationMethod.BACKEND_IDENTITY,
                verification_detail=(
                    "The standard x log(x) limit and continuity of the exponential apply."
                ),
            ),
        )
    if point == sp.oo and expression.is_Pow and len(expression.args) == _POWER_ARITY:
        base, exponent = expression.args
        increment = sp.simplify((base - 1) * variable)
        exponent_scale = sp.simplify(exponent / variable)
        expected = sp.exp(sp.simplify(increment * exponent_scale))
        if (
            not increment.has(variable)
            and not exponent_scale.has(variable)
            and exponent_scale != sp.Integer(0)
            and sp.simplify(result - expected) == sp.Integer(0)
        ):
            generic = sp.Symbol("a", real=True)
            return (
                BackendDerivationStep(
                    rule="Use the exponential-definition limit",
                    before=displayed,
                    after=result,
                    explanation=(
                        "This has the form (1+a/x)^(b x), whose limit is e^(a b). "
                        "Substitute the constant increment and exponent scale."
                    ),
                    verification_method=VerificationMethod.BACKEND_IDENTITY,
                    verification_detail="The defining exponential limit gives the exact value.",
                    notes=(
                        BackendMathNote(
                            label="General identity",
                            expression=BackendIdentity(
                                left=BackendLimit(
                                    expression=(1 + generic / variable) ** variable,
                                    variable=variable,
                                    point=sp.oo,
                                ),
                                right=sp.exp(generic),
                            ),
                        ),
                    ),
                ),
            )
    return ()


def _derive_algebraic_limit(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Use cancellation, sign analysis, substitution, or growth comparison."""
    displayed_limit = BackendLimit(
        expression=expression,
        variable=variable,
        point=point,
        direction=direction,
    )

    numerator, denominator = sp.fraction(sp.together(expression))
    if point not in {sp.oo, -sp.oo}:
        numerator_at_point = sp.simplify(numerator.subs(variable, point))
        denominator_at_point = sp.simplify(denominator.subs(variable, point))
        if numerator_at_point == sp.Integer(0) and denominator_at_point == sp.Integer(0):
            canceled = sp.cancel(expression)
            if str(canceled) != str(expression):
                canceled_limit = BackendLimit(
                    expression=canceled,
                    variable=variable,
                    point=point,
                    direction=direction,
                )
                return (
                    BackendDerivationStep(
                        rule="Factor and cancel the common factor",
                        before=displayed_limit,
                        after=canceled_limit,
                        explanation=(
                            "Factor the numerator and denominator, then cancel the common "
                            "factor for nearby values."
                        ),
                        verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                        verification_detail=(
                            "The original and canceled expressions agree away from the hole."
                        ),
                        notes=(
                            BackendMathNote(
                                label="The limit ignores the value at the hole",
                                expression=BackendNotEqual(left=variable, right=point),
                            ),
                        ),
                    ),
                    BackendDerivationStep(
                        rule="Substitute into the simplified expression",
                        before=canceled_limit,
                        after=result,
                        explanation=(
                            "The simplified expression is continuous at the approach point, "
                            "so substitute directly."
                        ),
                        verification_method=VerificationMethod.EXACT_ARITHMETIC,
                        verification_detail="Direct substitution gives the exact limit.",
                    ),
                )

        if direction in {"+", "-"} and denominator == variable - point:
            expected = sp.oo if direction == "+" else -sp.oo
            if result == expected and numerator == sp.Integer(1):
                side_symbol = sp.Symbol("u", positive=True)
                signed_denominator = side_symbol if direction == "+" else -side_symbol
                return (
                    BackendDerivationStep(
                        rule="Analyze the sign from the requested side",
                        before=displayed_limit,
                        after=result,
                        explanation=(
                            "The denominator approaches zero through positive values."
                            if direction == "+"
                            else "The denominator approaches zero through negative values."
                        ),
                        verification_method=VerificationMethod.EXACT_ARITHMETIC,
                        verification_detail=(
                            "The reciprocal grows without bound with the indicated sign."
                        ),
                        notes=(
                            BackendMathNote(
                                label="Nearby denominator sign",
                                expression=BackendIdentity(
                                    left=denominator,
                                    right=signed_denominator,
                                ),
                            ),
                        ),
                    ),
                )

        substituted = sp.simplify(expression.subs(variable, point))
        if substituted == result and not substituted.has(sp.zoo) and not substituted.has(sp.nan):
            return (
                BackendDerivationStep(
                    rule="Use direct substitution",
                    before=displayed_limit,
                    after=result,
                    explanation=(
                        "The expression is continuous at the approach point, so evaluate it "
                        "there directly."
                    ),
                    verification_method=VerificationMethod.EXACT_ARITHMETIC,
                    verification_detail="Exact substitution gives the displayed value.",
                ),
            )

    if point in {sp.oo, -sp.oo}:
        return derive_infinite_limit(
            expression,
            variable,
            point,
            direction,
            result,
            derive_limit_fn=derive_limit,
        )
    return ()


def derive_limit(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Derive familiar limits with the shortest standard student method."""
    strategies = (
        _derive_factorial_recurrence_limit,
        derive_lhopital_limit,
        _derive_variable_power_limit,
        derive_bounded_oscillation_limit,
        _derive_radical_rationalization,
        derive_infinite_radical_conjugate,
        _derive_algebraic_limit,
        derive_two_sided_nonexistence,
    )
    for strategy in strategies:
        derivation = strategy(expression, variable, point, direction, result)
        if derivation:
            return derivation
    return ()
