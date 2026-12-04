"""Classroom steps for table-parity, parametric-a, and completing-the-square integrals."""

from __future__ import annotations

from typing import TYPE_CHECKING

import sympy as sp

from stepsolver.ast import (
    FunctionCall,
    Identifier,
    Operation,
    Relation,
    RelationOperator,
    Symbol,
)
from stepsolver.formatter import format_expression
from stepsolver.integrals_table import (
    MatchedIndefiniteIntegral,
    exponential_hyperbolic_fallback,
    match_quadratic_cts_integral,
    match_table_integral,
    positive_param_assumptions,
)
from stepsolver.results import (
    InlineMath,
    SolutionStep,
    StepConstraint,
    StepNote,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_equivalence import expressions_equivalent

if TYPE_CHECKING:
    from stepsolver.sympy_conversion import SympyConverter


def _make_integral_ast(
    integrand: sp.Basic,
    var: sp.Symbol,
    converter: SympyConverter,
) -> FunctionCall:
    return FunctionCall(
        name=Identifier(Operation.INTEGRATE.value),
        arguments=(converter.from_sympy(integrand), Symbol(name=Identifier(var.name))),
    )


def _table_steps(
    match: MatchedIndefiniteIntegral,
    integrand: sp.Basic,
    variable: sp.Symbol,
    backend_value: sp.Basic,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    u_sym = sp.Symbol("u", real=True)
    u_internal = sp.Symbol("_u_sub", real=True)
    before_ast = _make_integral_ast(integrand, variable, converter)
    after_ast = converter.from_sympy(backend_value)
    has_sub = match.inner != variable or match.slope != sp.Integer(1)
    if has_sub:
        scale = sp.simplify(match.coefficient / match.slope)
        u_int = (
            match.canonical_integrand
            if scale == sp.Integer(1)
            else scale * match.canonical_integrand
        )
        mid_ast = _make_integral_ast(u_int.subs(u_internal, u_sym), u_sym, converter)
        inner_txt = format_expression(converter.from_sympy(match.inner))
        slope_txt = format_expression(converter.from_sympy(match.slope))
        step1_rule = f"Substitute u = {inner_txt}"
        step1_expl = (
            f"Let u = {inner_txt}, so du = {slope_txt} d{variable.name} and keep constant factor."
        )
        step1_parts: tuple[str | InlineMath, ...] = (
            "Substitute ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=Symbol(name=Identifier("u")),
                    right=converter.from_sympy(match.inner),
                )
            ),
            " to rewrite the integral as ",
            InlineMath(expression=mid_ast),
            ".",
        )
    else:
        mid_ast = before_ast
        step1_rule = "Identify the standard antiderivative family"
        step1_expl = match.explanation
        step1_parts = (
            "Recognize the standard integrand in ",
            InlineMath(expression=before_ast),
            ".",
        )

    step1 = SolutionStep(
        rule=step1_rule,
        before=before_ast,
        after=mid_ast,
        explanation=step1_expl,
        explanation_parts=step1_parts,
        verification=Verification(
            method=VerificationMethod.SUBSTITUTION,
            detail="Substitution / pattern recognition is algebraically exact.",
        ),
        kind="analysis" if before_ast == mid_ast else None,
        focus=before_ast if before_ast == mid_ast else None,
    )
    can_deriv_eq = Relation(
        operator=RelationOperator.EQUAL,
        left=FunctionCall(
            name=Identifier(Operation.DIFFERENTIATE.value),
            arguments=(
                converter.from_sympy(match.canonical_antiderivative.subs(u_internal, u_sym)),
                Symbol(name=Identifier("u")),
            ),
        ),
        right=converter.from_sympy(match.canonical_integrand.subs(u_internal, u_sym)),
    )
    step2 = SolutionStep(
        rule=match.rule,
        before=mid_ast,
        after=after_ast,
        explanation=f"{match.explanation} Substitute back in terms of {variable.name} and add C.",
        explanation_parts=(
            "Apply the antiderivative rule to obtain ",
            InlineMath(expression=after_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.DIFFERENTIATION,
            detail="Differentiating the antiderivative recovers the integrand on real intervals.",
        ),
        notes=(StepNote(label="Derivative pair", expression=can_deriv_eq),),
    )
    return (step1, step2)


def _quadratic_steps(
    match: MatchedIndefiniteIntegral,
    integrand: sp.Basic,
    variable: sp.Symbol,
    backend_value: sp.Basic,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    u_sym = sp.Symbol("u", real=True)
    u_internal = sp.Symbol("_u_sub", real=True)
    before_ast = _make_integral_ast(integrand, variable, converter)
    after_ast = converter.from_sympy(backend_value)
    u_integrand = match.coefficient * match.canonical_integrand.subs(u_internal, u_sym)
    shifted_ast = _make_integral_ast(u_integrand, u_sym, converter)
    inner_txt = format_expression(converter.from_sympy(match.inner))
    constraints: tuple[StepConstraint, ...] = ()
    if match.constraint_expr is not None:
        c_ast = converter.from_sympy(match.constraint_expr)
        constraints = (
            StepConstraint(
                explanation="Domain parameter condition for the antiderivative formula.",
                expression=c_ast,
            ),
        )
    is_shifted = match.shift is not None and match.shift != sp.Integer(0)
    step1_rule = (
        "Complete the square and shift the variable"
        if is_shifted
        else "Identify the parametric quadratic structure"
    )
    step1 = SolutionStep(
        rule=step1_rule,
        before=before_ast,
        after=shifted_ast,
        explanation=f"Write the quadratic centered at u = {inner_txt} with radius r so du = dx.",
        explanation_parts=(
            "Substitute ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=Symbol(name=Identifier("u")),
                    right=converter.from_sympy(match.inner),
                )
            ),
            " to obtain ",
            InlineMath(expression=shifted_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SUBSTITUTION,
            detail="Completing the square and linear shift are exact algebraic identities.",
        ),
        introduced_constraints=constraints,
    )
    step2 = SolutionStep(
        rule=match.rule,
        before=shifted_ast,
        after=after_ast,
        explanation=f"{match.explanation} Substitute u = {inner_txt}.",
        explanation_parts=(
            "Evaluate the standard antiderivative in u and substitute back to get ",
            InlineMath(expression=after_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.DIFFERENTIATION,
            detail="Differentiating the antiderivative recovers the original integrand.",
        ),
    )
    return (step1, step2)


def _antiderivative_matches(
    candidate: sp.Basic,
    backend_value: sp.Basic,
    integrand: sp.Basic,
    variable: sp.Symbol,
) -> bool:
    cand_pos = positive_param_assumptions(candidate, variable)
    val_pos = positive_param_assumptions(backend_value, variable)
    int_pos = positive_param_assumptions(integrand, variable)
    if expressions_equivalent(
        sp.diff(cand_pos, variable), sp.diff(val_pos, variable), variable=variable
    ):
        return True
    return expressions_equivalent(sp.diff(val_pos, variable), int_pos, variable=variable)


def derive_table_or_quadratic_integral_steps(
    integrand: sp.Basic,
    variable: sp.Symbol,
    backend_value: sp.Basic,
    *,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Build classroom steps for table-parity, exp fallback, and parametric/CTS integrals."""
    table_match = match_table_integral(integrand, variable)
    if table_match is not None and _antiderivative_matches(
        table_match.result, backend_value, integrand, variable
    ):
        return _table_steps(table_match, integrand, variable, backend_value, converter)

    quad_match = match_quadratic_cts_integral(integrand, variable)
    if quad_match is not None and _antiderivative_matches(
        quad_match.result, backend_value, integrand, variable
    ):
        return _quadratic_steps(quad_match, integrand, variable, backend_value, converter)

    if integrand.has(sp.sinh, sp.cosh, sp.tanh, sp.sech, sp.csch, sp.coth):
        exp_anti = exponential_hyperbolic_fallback(integrand, variable)
        if exp_anti is not None and _antiderivative_matches(
            exp_anti, backend_value, integrand, variable
        ):
            before_ast = _make_integral_ast(integrand, variable, converter)
            exp_ast = _make_integral_ast(
                sp.simplify(integrand.rewrite(sp.exp)), variable, converter
            )
            after_ast = converter.from_sympy(backend_value)
            return (
                SolutionStep(
                    rule="Rewrite hyperbolic functions in exponential form",
                    before=before_ast,
                    after=exp_ast,
                    explanation="Express the hyperbolic integrand using e^u and e^(-u).",
                    explanation_parts=(
                        "Rewrite ",
                        InlineMath(expression=before_ast),
                        " as ",
                        InlineMath(expression=exp_ast),
                        ".",
                    ),
                    verification=Verification(
                        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                        detail="Hyperbolic exponential identities hold identically.",
                    ),
                ),
                SolutionStep(
                    rule="Integrate exponential terms and simplify",
                    before=exp_ast,
                    after=after_ast,
                    explanation="Integrate the exponential rational function and add constant C.",
                    explanation_parts=(
                        "Evaluating the integral gives ",
                        InlineMath(expression=after_ast),
                        ".",
                    ),
                    verification=Verification(
                        method=VerificationMethod.DIFFERENTIATION,
                        detail="Differentiating the result recovers the hyperbolic integrand.",
                    ),
                ),
            )
    return ()
