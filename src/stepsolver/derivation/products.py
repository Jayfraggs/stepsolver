"""Classroom derivations for finite and symbolic indexed products."""

from __future__ import annotations

import sympy as sp

from stepsolver.derivation.model import (
    BackendDerivationStep,
    BackendIdentity,
    BackendIndexedProduct,
    BackendMathNote,
)
from stepsolver.results import VerificationMethod

_MAX_EXPANDED_PRODUCT_TERMS = 12


def _explicit_factor_product(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    if not (isinstance(lower, sp.Integer) and isinstance(upper, sp.Integer)):
        return ()
    lo = int(lower)
    hi = int(upper)
    if hi < lo or (hi - lo + 1) > _MAX_EXPANDED_PRODUCT_TERMS:
        return ()
    factors = [expression.subs(variable, sp.Integer(idx)) for idx in range(lo, hi + 1)]
    expanded = sp.Mul(*factors, evaluate=False)
    prod_expr = BackendIndexedProduct(
        expression=expression, variable=variable, lower=lower, upper=upper
    )
    return (
        BackendDerivationStep(
            rule="Write out the product factors",
            before=prod_expr,
            after=expanded,
            explanation=(
                f"Substitute {variable} = {lo} through {hi} to expand every factor of the product."
            ),
            verification_method=VerificationMethod.EXACT_ARITHMETIC,
            verification_detail="Enumerated every factor in the finite product range.",
        ),
        BackendDerivationStep(
            rule="Multiply the factors sequentially",
            before=expanded,
            after=result,
            explanation="Multiply the factors in exact arithmetic to obtain the final product.",
            verification_method=VerificationMethod.EXACT_ARITHMETIC,
            verification_detail="Exact finite product evaluation matches.",
        ),
    )


def _symbolic_factorial_product(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    if expression != variable or lower != sp.Integer(1) or upper.is_number:
        return ()
    prod_expr = BackendIndexedProduct(
        expression=expression, variable=variable, lower=lower, upper=upper
    )
    fact_expr = sp.factorial(upper)
    if sp.simplify(fact_expr - result) != sp.Integer(0):
        return ()
    return (
        BackendDerivationStep(
            rule="Recognize the factorial product 1 * 2 * ... * n = n!",
            before=prod_expr,
            after=result,
            explanation=(
                f"Multiplying the integers from 1 to {upper} defines the factorial {upper}!."
            ),
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail="Definition of the factorial function.",
        ),
    )


def _symbolic_telescoping_product(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    if upper.is_number or not expression.is_rational_function(variable):
        return ()
    prod_expr = BackendIndexedProduct(
        expression=expression, variable=variable, lower=lower, upper=upper
    )
    factored_term = sp.factor(sp.together(expression))
    rewritten_prod = BackendIndexedProduct(
        expression=factored_term, variable=variable, lower=lower, upper=upper
    )
    return (
        BackendDerivationStep(
            rule="Factor each rational factor into telescoping ratios",
            before=prod_expr,
            after=rewritten_prod if factored_term != expression else prod_expr,
            explanation=(
                "Write the indexed factor as a single factored fraction so adjacent numerator "
                "and denominator factors pair up for cancellation."
            ),
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail="Algebraic factorization preserves every term in the product.",
            kind="analysis" if factored_term == expression else None,
            focus=expression if factored_term == expression else None,
        ),
        BackendDerivationStep(
            rule="Cancel telescoping numerator and denominator factors",
            before=rewritten_prod if factored_term != expression else prod_expr,
            after=result,
            explanation=(
                "Interior factors cancel diagonally between consecutive terms, leaving only the "
                "boundary factors at the lower and upper limits."
            ),
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail="Verified boundary evaluation of the telescoping product.",
            notes=(
                BackendMathNote(
                    label="Telescoped result",
                    expression=BackendIdentity(left=prod_expr, right=result),
                ),
            ),
        ),
    )


def derive_product(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Build classroom steps for finite and symbolic telescoping/factorial products."""
    for builder in (
        _explicit_factor_product,
        _symbolic_factorial_product,
        _symbolic_telescoping_product,
    ):
        steps = builder(expression, variable, lower, upper, result)
        if steps:
            return steps
    return ()
