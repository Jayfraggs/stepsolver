"""Human-readable L'Hopital derivations for finite indeterminate limits."""

from __future__ import annotations

import sympy as sp

from stepsolver.derivation.model import (
    BackendDerivationStep,
    BackendDerivative,
    BackendEvaluationAtIndex,
    BackendIdentity,
    BackendInlineMath,
    BackendLimit,
    BackendMathNote,
    BackendQuotient,
)
from stepsolver.results import VerificationMethod

_MAX_LHOPITAL_ROUNDS = 3
_LHOPITAL_FUNCTIONS = (
    sp.exp,
    sp.log,
    sp.sin,
    sp.cos,
    sp.tan,
    sp.cot,
    sp.sec,
    sp.csc,
    sp.sinh,
    sp.cosh,
    sp.tanh,
)


def _has_lhopital_trigger(expression: sp.Basic, variable: sp.Symbol) -> bool:
    """Return whether an expression has transcendental or variable-exponent terms."""
    if any(expression.has(function) for function in _LHOPITAL_FUNCTIONS):
        return True
    return any(
        len(power.args) == 2 and power.args[1].has(variable)
        for power in expression.atoms(sp.Pow)
    )


def _substitution_value(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
) -> sp.Basic | None:
    """Evaluate one side of a quotient by direct substitution or infinite limit."""
    if point in {sp.oo, -sp.oo}:
        try:
            value = sp.limit(expression, variable, point)
        except (TypeError, ValueError, ZeroDivisionError, NotImplementedError):
            return None
        if isinstance(value, sp.AccumBounds) or value.has(sp.nan, sp.zoo):
            return None
        return value
    try:
        value = sp.simplify(expression.subs(variable, point))
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    if not value.has(sp.nan, sp.zoo, sp.oo, -sp.oo):
        return value
    return None


def _indeterminate_kind(
    numerator: sp.Basic,
    denominator: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
) -> str | None:
    """Return '0/0' or 'oo/oo' when both sides produce a supported L'Hopital form."""
    num_val = _substitution_value(numerator, variable, point)
    den_val = _substitution_value(denominator, variable, point)
    if num_val == sp.Integer(0) and den_val == sp.Integer(0):
        return "0/0"
    if num_val in {sp.oo, -sp.oo} and den_val in {sp.oo, -sp.oo}:
        return "oo/oo"
    return None


def _rewrite_for_lhopital(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
) -> tuple[sp.Basic, str | None]:
    """Rewrite reciprocal trig or decaying exponentials into a quotient when helpful."""
    rewritten = expression
    note: str | None = None
    if rewritten.has(sp.cot, sp.csc, sp.sec):
        rewritten = rewritten.replace(
            sp.cot,
            lambda arg: sp.cos(arg) / sp.sin(arg),
        ).replace(
            sp.csc,
            lambda arg: sp.Integer(1) / sp.sin(arg),
        ).replace(
            sp.sec,
            lambda arg: sp.Integer(1) / sp.cos(arg),
        )
        rewritten = sp.together(rewritten)
        note = "reciprocal trigonometric"
    if point in {sp.oo, -sp.oo} and rewritten.has(sp.exp):
        def _invert_decaying_exp(arg: sp.Basic) -> sp.Basic:
            if not arg.has(variable):
                return sp.exp(arg)
            try:
                arg_lim = sp.limit(arg, variable, point)
            except (TypeError, ValueError, ZeroDivisionError, NotImplementedError):
                return sp.exp(arg)
            if arg_lim == -sp.oo:
                return sp.Integer(1) / sp.exp(-arg)
            return sp.exp(arg)

        inverted = rewritten.replace(sp.exp, _invert_decaying_exp)
        if inverted != rewritten:
            rewritten = sp.together(inverted)
            note = "reciprocal exponential" if note is None else f"{note} and exponential"
    return rewritten, note


def _simplify_quotient_parts(
    numerator: sp.Basic,
    denominator: sp.Basic,
) -> tuple[sp.Basic, sp.Basic]:
    """Simplify algebraic or fractional-power quotients between L'Hopital rounds."""
    combined = sp.together(numerator / denominator)
    simplified = sp.powsimp(combined)
    new_num, new_den = sp.fraction(simplified)
    if new_den == sp.Integer(1) and simplified.has(sp.Pow):
        better_num, better_den = sp.fraction(sp.simplify(combined))
        if better_den != sp.Integer(1):
            return better_num, better_den
    return new_num, new_den


def derive_lhopital_limit(
    expression: sp.Basic,
    variable: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Resolve finite 0/0 or oo/oo limits with explicit L'Hopital rounds."""
    if getattr(result, "is_finite", None) is not True:
        return ()

    displayed_limit = BackendLimit(
        expression=expression,
        variable=variable,
        point=point,
        direction=direction,
    )
    steps: list[BackendDerivationStep] = []
    working_expr, rewrite_kind = _rewrite_for_lhopital(expression, variable, point)
    numerator, denominator = sp.fraction(sp.together(working_expr))
    if (
        denominator == sp.Integer(1)
        or not (
            _has_lhopital_trigger(numerator, variable)
            or _has_lhopital_trigger(denominator, variable)
        )
    ):
        return ()
    indeterminate = _indeterminate_kind(numerator, denominator, variable, point)
    if indeterminate is None:
        return ()

    if rewrite_kind is not None and working_expr != expression:
        rewritten_quotient = BackendQuotient(numerator=numerator, denominator=denominator)
        rewritten_limit = BackendLimit(
            expression=rewritten_quotient,
            variable=variable,
            point=point,
            direction=direction,
        )
        steps.append(
            BackendDerivationStep(
                rule="Rewrite into a quotient",
                before=displayed_limit,
                after=rewritten_limit,
                explanation=(
                    f"Use {rewrite_kind} definitions to combine the expression into a single "
                    "fraction."
                ),
                verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                verification_detail="Combining terms yields an equivalent quotient inside the limit.",
            )
        )
        current_limit = rewritten_limit
    else:
        current_limit = displayed_limit

    point_identity = BackendIdentity(left=variable, right=point)
    limit_val: sp.Basic
    if indeterminate == "0/0":
        indeterminate_expr = BackendQuotient(numerator=sp.Integer(0), denominator=sp.Integer(0))
        form_label = "0/0"
        form_desc = "zero"
        limit_val = sp.Integer(0)
        indeterminate_rule = "Check direct substitution"
        explanation_parts = (
            "Substitute ",
            BackendInlineMath(expression=point_identity),
            ". Both the numerator and denominator become zero, giving the indeterminate form ",
            BackendInlineMath(expression=indeterminate_expr),
            ".",
        )
    else:
        indeterminate_expr = BackendQuotient(numerator=sp.oo, denominator=sp.oo)
        form_label = "oo/oo"
        form_desc = "unbounded"
        limit_val = sp.oo
        indeterminate_rule = "Identify the indeterminate form"
        explanation_parts = (
            "As ",
            BackendInlineMath(expression=point_identity),
            ", both numerator and denominator give the indeterminate form ",
            BackendInlineMath(expression=indeterminate_expr),
            ".",
        )

    steps.append(
        BackendDerivationStep(
            rule=indeterminate_rule,
            before=current_limit,
            after=indeterminate_expr,
            explanation=(
                f"Evaluate the numerator and denominator as {variable} -> {point}. Both are "
                f"{form_desc}, so the limit has the indeterminate form {form_label}."
            ),
            explanation_parts=explanation_parts,
            verification_method=VerificationMethod.EXACT_ARITHMETIC,
            verification_detail=f"Direct evaluation yields the indeterminate form {form_label}.",
            notes=(
                BackendMathNote(
                    label="Numerator",
                    expression=BackendIdentity(
                        left=BackendEvaluationAtIndex(
                            expression=numerator,
                            variable=variable,
                            index=point,
                        ),
                        right=(
                            _substitution_value(numerator, variable, point) or limit_val
                        ),
                    ),
                ),
                BackendMathNote(
                    label="Denominator",
                    expression=BackendIdentity(
                        left=BackendEvaluationAtIndex(
                            expression=denominator,
                            variable=variable,
                            index=point,
                        ),
                        right=(
                            _substitution_value(denominator, variable, point) or limit_val
                        ),
                    ),
                ),
            ),
        )
    )

    current_numerator = numerator
    current_denominator = denominator
    active_indeterminate = indeterminate
    for round_number in range(1, _MAX_LHOPITAL_ROUNDS + 1):
        differentiated_numerator = sp.diff(current_numerator, variable)
        differentiated_denominator = sp.diff(current_denominator, variable)
        if differentiated_denominator == sp.Integer(0):
            return ()
        simplified_num, simplified_den = _simplify_quotient_parts(
            differentiated_numerator,
            differentiated_denominator,
        )
        differentiated_quotient = BackendQuotient(
            numerator=simplified_num,
            denominator=simplified_den,
        )
        differentiated_limit = BackendLimit(
            expression=differentiated_quotient,
            variable=variable,
            point=point,
            direction=direction,
        )
        match round_number:
            case 1:
                rule = "Apply L'Hôpital's rule"
                explanation = (
                    "Differentiate the numerator and denominator separately, then simplify their "
                    "new quotient inside the limit."
                )
            case _:
                rule = "Apply L'Hôpital's rule again"
                explanation = (
                    f"The transformed quotient still has the indeterminate form {active_indeterminate}, "
                    "so differentiate the numerator and denominator once more."
                )
        steps.append(
            BackendDerivationStep(
                rule=rule,
                before=current_limit,
                after=differentiated_limit,
                explanation=explanation,
                verification_method=VerificationMethod.DIFFERENTIATION,
                verification_detail=(
                    f"L'Hôpital's rule preserves the limit because the quotient has the "
                    f"indeterminate form {active_indeterminate}."
                ),
                notes=(
                    BackendMathNote(
                        label="Differentiate the numerator",
                        expression=BackendIdentity(
                            left=BackendDerivative(
                                expression=current_numerator,
                                variable=variable,
                            ),
                            right=differentiated_numerator,
                        ),
                    ),
                    BackendMathNote(
                        label="Differentiate the denominator",
                        expression=BackendIdentity(
                            left=BackendDerivative(
                                expression=current_denominator,
                                variable=variable,
                            ),
                            right=differentiated_denominator,
                        ),
                    ),
                ),
            ),
        )
        current_numerator = simplified_num
        current_denominator = simplified_den
        current_limit = differentiated_limit
        next_indeterminate = _indeterminate_kind(
            current_numerator,
            current_denominator,
            variable,
            point,
        )
        if next_indeterminate is None:
            break
        active_indeterminate = next_indeterminate
    else:
        return ()

    numerator_value = _substitution_value(current_numerator, variable, point)
    denominator_value = _substitution_value(current_denominator, variable, point)
    if numerator_value is None or denominator_value is None or denominator_value == sp.Integer(0):
        return ()
    if denominator_value in {sp.oo, -sp.oo}:
        if getattr(numerator_value, "is_finite", None) is not True or result != sp.Integer(0):
            return ()
        steps.append(
            BackendDerivationStep(
                rule="Evaluate the limit at infinity",
                before=current_limit,
                after=result,
                explanation=(
                    "The numerator remains bounded while the denominator grows without bound, "
                    "so the quotient approaches 0."
                ),
                verification_method=VerificationMethod.EXACT_ARITHMETIC,
                verification_detail="A finite numerator divided by an unbounded denominator tends to zero.",
            )
        )
        return tuple(steps)

    if sp.simplify(numerator_value / denominator_value - result) != sp.Integer(0):
        return ()
    substituted_quotient = BackendQuotient(
        numerator=numerator_value,
        denominator=denominator_value,
    )
    steps.append(
        BackendDerivationStep(
            rule="Substitute into the transformed limit",
            before=current_limit,
            after=result,
            explanation=(
                f"The transformed quotient is now defined as {variable} -> {point}, so substitute "
                "the limiting values and simplify."
            ),
            explanation_parts=(
                "The transformed quotient is now defined at ",
                BackendInlineMath(expression=point_identity),
                ", so evaluating gives ",
                BackendInlineMath(
                    expression=BackendIdentity(
                        left=substituted_quotient,
                        right=result,
                    ),
                ),
                ".",
            ),
            verification_method=VerificationMethod.EXACT_ARITHMETIC,
            verification_detail="Direct evaluation of the differentiated quotient is defined.",
            notes=(
                BackendMathNote(
                    label="Standard identity check",
                    expression=BackendIdentity(left=displayed_limit, right=result),
                ),
            ),
        ),
    )
    return tuple(steps)
