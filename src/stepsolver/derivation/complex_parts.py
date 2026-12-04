"""Student-facing derivation steps for ``conjugate``, ``re``, ``im``, ``arg``, and ``a + bi``."""

from __future__ import annotations

from typing import TYPE_CHECKING

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    FunctionCall,
    Relation,
    RelationOperator,
    SolutionDomain,
)
from stepsolver.results import InlineMath, SolutionStep, Verification, VerificationMethod

if TYPE_CHECKING:
    from stepsolver.sympy_conversion import SympyConverter


def _derive_conjugate_steps(
    original: FunctionCall,
    arg_sym: sp.Basic,
    result_ast: Expression,
    *,
    domain: SolutionDomain | None,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    arg_ast = converter.from_sympy(arg_sym)
    if domain is SolutionDomain.COMPLEX and arg_sym.free_symbols:
        return (
            SolutionStep(
                rule="Apply complex conjugate identities",
                before=original,
                after=result_ast,
                explanation=(
                    "Use conjugate involution conj(conj(z)) = z and linearity over sums and "
                    "products in C."
                ),
                explanation_parts=(
                    "Apply complex conjugation laws to simplify ",
                    InlineMath(
                        expression=Relation(
                            operator=RelationOperator.EQUAL, left=original, right=result_ast
                        )
                    ),
                    ".",
                ),
                verification=Verification(
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail="Verified complex conjugate algebraic identities.",
                ),
            ),
        )
    expanded = sp.simplify(sp.expand_complex(arg_sym))
    re_part = sp.simplify(sp.re(expanded))
    im_part = sp.simplify(sp.im(expanded))
    rect_ast = converter.from_sympy(re_part + sp.I * im_part)
    is_same = rect_ast == arg_ast
    step1 = SolutionStep(
        rule="Write the argument in rectangular form a + bi",
        before=original,
        after=original if is_same else rect_ast,
        explanation="Separate the inner expression into its real part a and imaginary part b.",
        explanation_parts=(
            "Write the inner number as ",
            InlineMath(expression=rect_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Normalized argument to a + bi.",
        ),
        kind="analysis" if is_same else None,
        focus=arg_ast if is_same else None,
    )
    step2 = SolutionStep(
        rule="Negate the imaginary part: conj(a + bi) = a - bi",
        before=step1.after,
        after=result_ast,
        explanation="Reflect across the real axis by flipping the sign of the imaginary term.",
        explanation_parts=(
            "Negating the imaginary part gives ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL, left=original, right=result_ast
                )
            ),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Verified Re(conj(z)) = Re(z) and Im(conj(z)) = -Im(z).",
        ),
    )
    return (step1, step2)


def _derive_re_im_steps(
    fn_name: str,
    original: FunctionCall,
    arg_sym: sp.Basic,
    result_ast: Expression,
    *,
    domain: SolutionDomain | None,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    is_re = fn_name in {"re", "real"}
    label = "Re" if is_re else "Im"
    if domain is SolutionDomain.COMPLEX and arg_sym.free_symbols:
        return (
            SolutionStep(
                rule=f"Apply {label} complex projection identities",
                before=original,
                after=result_ast,
                explanation=f"Simplify {label}(...) using conjugate symmetry over C.",
                verification=Verification(
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail=f"Simplified complex {label} expression.",
                ),
            ),
        )
    rect_expr = sp.simplify(sp.expand_complex(arg_sym))
    rect_ast = converter.from_sympy(rect_expr)
    rect_call = FunctionCall(name=original.name, arguments=(rect_ast,))
    step1 = SolutionStep(
        rule="Express the argument in rectangular a + bi form",
        before=original,
        after=rect_call,
        explanation=(
            "Rewrite the inner expression as a + bi (rationalizing any complex denominator)."
        ),
        explanation_parts=(
            "In standard form, the argument is ",
            InlineMath(expression=rect_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Decomposed complex expression into real and imaginary components.",
        ),
        kind="analysis" if rect_call == original else None,
        focus=original.arguments[0] if rect_call == original else None,
    )
    step2 = SolutionStep(
        rule=f"Extract the {'real' if is_re else 'imaginary'} component",
        before=step1.after,
        after=result_ast,
        explanation=(
            f"Read off {'the real coefficient a' if is_re else 'the coefficient b multiplying i'}."
        ),
        explanation_parts=(
            "Thus ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL, left=original, right=result_ast
                )
            ),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"Extracted exact {label} component.",
        ),
    )
    return (step1, step2)


def _derive_arg_steps(
    original: FunctionCall,
    arg_sym: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    rect = sp.simplify(sp.expand_complex(arg_sym))
    re_part = sp.simplify(sp.re(rect))
    im_part = sp.simplify(sp.im(rect))
    re_ast = converter.from_sympy(re_part)
    im_ast = converter.from_sympy(im_part)
    arg_call = FunctionCall(name=original.name, arguments=(converter.from_sympy(rect),))
    step1 = SolutionStep(
        rule="Identify real and imaginary components (a, b)",
        before=original,
        after=arg_call,
        explanation="Express z = a + bi to determine its quadrant or coordinate axis.",
        explanation_parts=(
            "Here ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=converter.from_sympy(sp.re(rect)),
                    right=re_ast,
                )
            ),
            " and ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=converter.from_sympy(sp.im(rect)),
                    right=im_ast,
                )
            ),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Identified rectangular coordinates in the complex plane.",
        ),
        kind="analysis" if arg_call == original else None,
        focus=original.arguments[0] if arg_call == original else None,
    )
    step2 = SolutionStep(
        rule="Determine principal angle in (-pi, pi]",
        before=step1.after,
        after=result_ast,
        explanation=(
            "Use the signed quadrant (axis angle or arctan(|b/a|) adjusted by +/-pi when a < 0) "
            "and recognize exact special angles."
        ),
        explanation_parts=(
            "On the principal branch (-pi, pi], ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL, left=original, right=result_ast
                )
            ),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Verified principal argument lies in (-pi, pi].",
        ),
    )
    return (step1, step2)


def _derive_complex_quotient_steps(
    original: BinaryExpression,
    expr_sym: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    num, den = sp.fraction(expr_sym)
    if den == sp.Integer(1) or not den.has(sp.I):
        return ()
    conj_den = sp.simplify(sp.conjugate(den))
    conj_den_ast = converter.from_sympy(conj_den)
    num_conj = converter.from_sympy(sp.expand(num * conj_den))
    den_norm_sq = converter.from_sympy(sp.simplify(sp.expand_complex(den * conj_den)))
    rationalized = BinaryExpression(
        operator=BinaryOperator.DIVIDE, left=num_conj, right=den_norm_sq
    )
    step1 = SolutionStep(
        rule="Multiply numerator and denominator by the complex conjugate",
        before=original,
        after=rationalized,
        explanation="Multiply top and bottom by the conjugate of the denominator to eliminate i.",
        explanation_parts=(
            "Multiply by ",
            InlineMath(expression=conj_den_ast),
            " / ",
            InlineMath(expression=conj_den_ast),
            " so the denominator becomes real.",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Rationalized complex denominator.",
        ),
    )
    step2 = SolutionStep(
        rule="Separate into rectangular a + bi form",
        before=rationalized,
        after=result_ast,
        explanation="Divide real and imaginary parts by the real denominator.",
        explanation_parts=(
            "Simplifying gives ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL, left=original, right=result_ast
                )
            ),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Reduced complex quotient to rectangular a + bi form.",
        ),
    )
    return (step1, step2)


def _derive_fn_complex_steps(
    fn_name: str,
    original: FunctionCall,
    result_ast: Expression,
    *,
    domain: SolutionDomain | None,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    arg_sym = converter.to_sympy(
        original.arguments[0],
        complex_symbols=(domain is SolutionDomain.COMPLEX),
    )
    if fn_name in {"conjugate", "conj"}:
        return _derive_conjugate_steps(
            original, arg_sym, result_ast, domain=domain, converter=converter
        )
    if fn_name in {"re", "real", "im", "imag"}:
        return _derive_re_im_steps(
            fn_name, original, arg_sym, result_ast, domain=domain, converter=converter
        )
    if fn_name == "arg":
        return _derive_arg_steps(original, arg_sym, result_ast, converter)
    return ()


def derive_complex_parts_simplify_steps(
    original: Expression,
    expr_sym: sp.Basic,
    result_ast: Expression,
    *,
    domain: SolutionDomain | None,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Build classroom steps for ``conjugate``, ``re``, ``im``, ``arg``, and ``a + bi``."""
    steps: tuple[SolutionStep, ...] = ()
    if isinstance(original, FunctionCall) and len(original.arguments) == 1:
        steps = _derive_fn_complex_steps(
            str(original.name), original, result_ast, domain=domain, converter=converter
        )
    if (
        not steps
        and isinstance(original, BinaryExpression)
        and original.operator is BinaryOperator.DIVIDE
    ):
        steps = _derive_complex_quotient_steps(original, expr_sym, result_ast, converter)
    if not steps and expr_sym.has(sp.conjugate, sp.re, sp.im, sp.arg):
        steps = (
            SolutionStep(
                rule="Apply complex-part algebraic identities",
                before=original,
                after=result_ast,
                explanation=(
                    "Use conjugation, real/imaginary decomposition, and Re(z) + i*Im(z) = z."
                ),
                verification=Verification(
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail="Verified complex-part identity simplification.",
                ),
            ),
        )
    if not steps and not expr_sym.free_symbols and expr_sym.has(sp.I):
        steps = (
            SolutionStep(
                rule="Simplify to rectangular a + bi normal form",
                before=original,
                after=result_ast,
                explanation="Expand complex powers and group real and imaginary components.",
                verification=Verification(
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail="Converted expression to canonical a + bi form.",
                ),
            ),
        )
    return steps
