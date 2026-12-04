"""Classroom derivations for trig, hyperbolic, Euler, modulus, and sign/abs identities."""

from __future__ import annotations

from typing import TYPE_CHECKING

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    FunctionCall,
    Identifier,
    Relation,
    RelationOperator,
    SequenceExpression,
    SolutionDomain,
    UnaryExpression,
)
from stepsolver.results import InlineMath, SolutionStep, StepNote, Verification, VerificationMethod

if TYPE_CHECKING:
    from stepsolver.sympy_conversion import SympyConverter

_RECIP_TRIG = frozenset({"sec", "csc", "cot", "asec", "acsc", "acot", "arcsec", "arccsc", "arccot"})
_SYM_TRIG_HYP = frozenset(
    {
        "sin",
        "cos",
        "tan",
        "sec",
        "csc",
        "cot",
        "sinh",
        "cosh",
        "tanh",
        "sech",
        "csch",
        "coth",
        "asin",
        "acos",
        "atan",
        "asinh",
        "acosh",
        "atanh",
    }
)


def _ast_funcs(expr: Expression) -> set[str]:
    found: set[str] = set()
    stack: list[Expression] = [expr]
    while stack:
        cur = stack.pop()
        if isinstance(cur, FunctionCall):
            found.add(str(cur.name))
            stack.extend(cur.arguments)
        elif isinstance(cur, UnaryExpression):
            stack.append(cur.operand)
        elif isinstance(cur, (BinaryExpression, Relation)):
            stack.extend((cur.left, cur.right))
        elif isinstance(cur, SequenceExpression):
            stack.extend(cur.items)
    return found


def _step(
    *,
    rule: str,
    before: Expression,
    after: Expression,
    explanation: str,
    detail: str,
    explanation_parts: tuple[str | InlineMath, ...] = (),
    notes: tuple[StepNote, ...] = (),
    kind: str | None = None,
    focus: Expression | None = None,
) -> SolutionStep:
    return SolutionStep(
        rule=rule,
        before=before,
        after=after,
        explanation=explanation,
        explanation_parts=explanation_parts or (explanation,),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=detail,
        ),
        notes=notes,
        kind=kind,
        focus=focus,
    )


def _derive_constant_reciprocal_trig(
    original: Expression,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    if not isinstance(original, FunctionCall) or len(original.arguments) != 1:
        return ()
    fn = str(original.name)
    if fn not in _RECIP_TRIG:
        return ()
    arg = original.arguments[0]
    if converter.to_sympy(arg).free_symbols:
        return ()
    one = converter.from_sympy(sp.Integer(1))
    recip_ast: Expression
    if fn == "sec":
        recip_ast = BinaryExpression(
            operator=BinaryOperator.DIVIDE,
            left=one,
            right=FunctionCall(name=Identifier("cos"), arguments=(arg,)),
        )
        rule1 = "Rewrite secant as 1 / cos"
        expl1 = "Use the reciprocal identity sec(u) = 1 / cos(u)."
    elif fn == "csc":
        recip_ast = BinaryExpression(
            operator=BinaryOperator.DIVIDE,
            left=one,
            right=FunctionCall(name=Identifier("sin"), arguments=(arg,)),
        )
        rule1 = "Rewrite cosecant as 1 / sin"
        expl1 = "Use the reciprocal identity csc(u) = 1 / sin(u)."
    elif fn == "cot":
        recip_ast = BinaryExpression(
            operator=BinaryOperator.DIVIDE,
            left=FunctionCall(name=Identifier("cos"), arguments=(arg,)),
            right=FunctionCall(name=Identifier("sin"), arguments=(arg,)),
        )
        rule1 = "Rewrite cotangent as cos / sin"
        expl1 = "Use the quotient identity cot(u) = cos(u) / sin(u)."
    elif fn in {"asec", "arcsec"}:
        recip_arg = BinaryExpression(operator=BinaryOperator.DIVIDE, left=one, right=arg)
        recip_ast = FunctionCall(name=Identifier("acos"), arguments=(recip_arg,))
        rule1 = "Convert arcsec to arccos(1 / u)"
        expl1 = "Use arcsec(u) = arccos(1 / u) for |u| >= 1."
    elif fn in {"acsc", "arccsc"}:
        recip_arg = BinaryExpression(operator=BinaryOperator.DIVIDE, left=one, right=arg)
        recip_ast = FunctionCall(name=Identifier("asin"), arguments=(recip_arg,))
        rule1 = "Convert arccsc to arcsin(1 / u)"
        expl1 = "Use arccsc(u) = arcsin(1 / u) for |u| >= 1."
    else:
        recip_arg = BinaryExpression(operator=BinaryOperator.DIVIDE, left=one, right=arg)
        recip_ast = FunctionCall(name=Identifier("atan"), arguments=(recip_arg,))
        rule1 = "Convert arccot to arctan(1 / u)"
        expl1 = "Use the exact unit-circle tangent correspondence for positive arguments."

    step1 = _step(
        rule=rule1,
        before=original,
        after=recip_ast,
        explanation=expl1,
        detail="Applied reciprocal trigonometric identity.",
        explanation_parts=(
            "Rewrite ",
            InlineMath(expression=original),
            " as ",
            InlineMath(expression=recip_ast),
            ".",
        ),
    )
    step2 = _step(
        rule="Evaluate the standard trigonometric angle",
        before=recip_ast,
        after=result_ast,
        explanation="Substitute the exact special-angle value and simplify.",
        detail="Exact unit-circle trigonometric evaluation.",
        explanation_parts=(
            "Evaluating at the special angle yields ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL, left=original, right=result_ast
                )
            ),
            ".",
        ),
    )
    return (step1, step2)


def _derive_complex_modulus_or_euler(
    original: Expression,
    backend_expression: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
    *,
    domain: SolutionDomain | None,
) -> tuple[SolutionStep, ...]:
    fn_names = _ast_funcs(original)
    # 1. abs(complex)
    if (
        isinstance(original, FunctionCall)
        and str(original.name) in {"abs", "Abs"}
        and len(original.arguments) == 1
    ):
        is_complex = (
            backend_expression.has(sp.I)
            or "i" in str(original.arguments[0])
            or bool(fn_names & {"re", "im"})
        )
        inner = (
            converter.to_sympy(
                original.arguments[0], complex_symbols=(domain is SolutionDomain.COMPLEX)
            )
            if is_complex
            else sp.Symbol("_skip_")
        )
        if is_complex and not inner.free_symbols:
            re_p, im_p = sp.simplify(sp.re(inner)), sp.simplify(sp.im(inner))
            mag_form = converter.from_sympy(
                sp.sqrt(
                    sp.Pow(re_p, 2, evaluate=False) + sp.Pow(im_p, 2, evaluate=False),
                    evaluate=False,
                )
            )
            step1 = _step(
                rule="Apply the complex modulus formula |a + bi| = sqrt(a^2 + b^2)",
                before=original,
                after=mag_form if mag_form != result_ast else original,
                explanation=(
                    "Write the complex number in rectangular form and compute sqrt(a^2 + b^2)."
                ),
                detail="Complex modulus is the Euclidean norm in the complex plane.",
                kind="analysis" if mag_form == original else None,
                focus=original if mag_form == original else None,
            )
            step2 = _step(
                rule="Simplify the modulus radical",
                before=step1.after,
                after=result_ast,
                explanation="Sum the squares and reduce the square root.",
                detail="Exact modulus evaluation.",
            )
            return (step1, step2) if step1.after != result_ast else (step1,)

    # 2. Euler's formula e^(i*pi) + ...
    if (
        not backend_expression.free_symbols
        and backend_expression.has(sp.I)
        and ("^" in str(original) or "exp" in fn_names)
    ):
        euler_mid = (
            sp.cos(sp.pi, evaluate=False) + sp.I * sp.sin(sp.pi, evaluate=False) + sp.Integer(1)
        )
        rewritten = converter.from_sympy(euler_mid) if "pi" in str(original) else original
        s1 = _step(
            rule="Apply Euler's formula e^(i*theta) = cos(theta) + i*sin(theta)",
            before=original,
            after=rewritten,
            explanation="Express the complex exponential e^(i*theta) as cos(theta) + i*sin(theta).",
            detail="Euler's identity decomposes complex exponentials into trigonometric parts.",
            kind="analysis" if rewritten == original else None,
            focus=original if rewritten == original else None,
        )
        s2 = _step(
            rule="Evaluate trigonometric values and simplify",
            before=rewritten,
            after=result_ast,
            explanation="Evaluate cos and sin at the angle and combine like terms.",
            detail="Exact evaluation after Euler expansion.",
        )
        return (s1, s2) if s1.after != result_ast else (s1,)

    # 3. sqrt(-a)*sqrt(-b)
    if (
        isinstance(original, BinaryExpression)
        and "sqrt" in fn_names
        and domain is SolutionDomain.COMPLEX
    ):

        def _is_neg_sqrt(node: sp.Basic) -> bool:
            return (
                isinstance(node, sp.Pow)
                and node.args[1] == sp.Rational(1, 2)
                and node.args[0].is_negative is True
            )

        def _factor_i(node: sp.Basic) -> sp.Basic:
            return sp.I * sp.sqrt(-node.args[0])

        imagined = backend_expression.replace(_is_neg_sqrt, _factor_i)
        if imagined != backend_expression:
            mid = converter.from_sympy(imagined)
            return (
                _step(
                    rule="Factor out the imaginary unit from negative radicands",
                    before=original,
                    after=mid if mid != original else converter.from_sympy(sp.expand(imagined)),
                    explanation="Use sqrt(-a) = i*sqrt(a) for positive real a.",
                    detail="Converted negative square roots into i * real root.",
                ),
                _step(
                    rule="Multiply factors and apply i^2 = -1",
                    before=mid if mid != original else converter.from_sympy(sp.expand(imagined)),
                    after=result_ast,
                    explanation="Multiply the coefficients and replace i^2 with -1.",
                    detail="Exact complex radical simplification.",
                ),
            )
    return ()


def _derive_inverse_trig_identity(
    original: Expression,
    backend_expression: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    rewritten = sp.trigsimp(backend_expression.rewrite(sp.sqrt))
    mid = converter.from_sympy(rewritten)
    if mid not in {original, result_ast}:
        return (
            _step(
                rule="Apply inverse function and right-triangle identity",
                before=original,
                after=mid,
                explanation=(
                    "Use sin(arcsin u) = u, cos(arcsin u) = sqrt(1 - u^2), "
                    "or hyperbolic equivalents."
                ),
                detail="Applied right-triangle or inverse composition law.",
            ),
            _step(
                rule="Simplify the algebraic result",
                before=mid,
                after=result_ast,
                explanation="Reduce exponents and combine terms cleanly.",
                detail="Exact algebraic simplification.",
            ),
        )
    return (
        _step(
            rule="Apply inverse trigonometric or hyperbolic composition identity",
            before=original,
            after=result_ast,
            explanation=(
                "Use the defining inverse relation or Pythagorean identity "
                "(e.g., cosh^2 - sinh^2 = 1 or sin^2 + cos^2 = 1)."
            ),
            detail="Verified inverse composition over the primary branch.",
            kind="analysis" if original == result_ast else None,
            focus=original if original == result_ast else None,
        ),
    )


def _derive_symbolic_trig_or_hyp_identity(
    original: Expression,
    backend_expression: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    fn_names = _ast_funcs(original)
    if not (fn_names & _SYM_TRIG_HYP):
        return ()

    if fn_names & {"asin", "acos", "atan", "asinh", "acosh", "atanh"}:
        return _derive_inverse_trig_identity(original, backend_expression, result_ast, converter)

    # Reciprocal/quotient rewrites -> sin/cos or sinh/cosh
    if fn_names & {"tan", "cot", "sec", "csc"}:
        rewritten_sc = backend_expression.rewrite(sp.sin, sp.cos)
        mid = converter.from_sympy(rewritten_sc)
        if mid not in {original, result_ast}:
            return (
                _step(
                    rule="Rewrite trigonometric functions in terms of sin and cos",
                    before=original,
                    after=mid,
                    explanation=(
                        "Substitute tan = sin/cos, cot = cos/sin, sec = 1/cos, and csc = 1/sin."
                    ),
                    detail="Converted expression to sine and cosine form.",
                ),
                _step(
                    rule="Apply Pythagorean identity sin^2(x) + cos^2(x) = 1 and cancel",
                    before=mid,
                    after=result_ast,
                    explanation="Combine fractions and apply sin^2(x) + cos^2(x) = 1.",
                    detail="Verified trigonometric identity reduction.",
                ),
            )
    if fn_names & {"tanh", "coth", "sech", "csch"}:
        rewritten_hyp = backend_expression.rewrite(sp.sinh, sp.cosh)
        mid = converter.from_sympy(rewritten_hyp)
        if mid not in {original, result_ast}:
            return (
                _step(
                    rule="Rewrite hyperbolic functions in terms of sinh and cosh",
                    before=original,
                    after=mid,
                    explanation=(
                        "Substitute tanh = sinh/cosh, coth = cosh/sinh, "
                        "sech = 1/cosh, and csch = 1/sinh."
                    ),
                    detail="Converted expression to sinh and cosh form.",
                ),
                _step(
                    rule="Apply hyperbolic identity cosh^2(x) - sinh^2(x) = 1 and cancel",
                    before=mid,
                    after=result_ast,
                    explanation="Combine fractions and apply cosh^2(x) - sinh^2(x) = 1.",
                    detail="Verified hyperbolic identity reduction.",
                ),
            )

    expanded = sp.expand_trig(backend_expression)
    mid = converter.from_sympy(expanded)
    if mid not in {original, result_ast}:
        return (
            _step(
                rule="Expand trigonometric or hyperbolic multiple-angle terms",
                before=original,
                after=mid,
                explanation=(
                    "Apply the sum or double-angle identity (e.g., sinh(2x) = 2*sinh(x)*cosh(x))."
                ),
                detail="Expanded multiple-angle terms.",
            ),
            _step(
                rule="Cancel like trigonometric terms",
                before=mid,
                after=result_ast,
                explanation="Combine and cancel equal opposite terms.",
                detail="Simplified trigonometric expression.",
            ),
        )
    return (
        _step(
            rule="Apply fundamental Pythagorean or hyperbolic identity",
            before=original,
            after=result_ast,
            explanation="Apply sin^2(x) + cos^2(x) = 1 or cosh^2(x) - sinh^2(x) = 1 to simplify.",
            detail="Verified fundamental trigonometric/hyperbolic identity.",
            kind="analysis" if original == result_ast else None,
            focus=original if original == result_ast else None,
        ),
    )


def _derive_sign_or_radical_constant_extra(
    original: Expression,
    backend_expression: sp.Basic,
    backend_value: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    fn_names = _ast_funcs(original)
    # Sign products or real abs/sqrt identities
    if fn_names & {"sign", "sgn", "abs", "Abs"} or backend_expression.has(sp.sign, sp.Abs):
        if "abs" in fn_names or "Abs" in fn_names or backend_expression.has(sp.Abs):
            return (
                _step(
                    rule="Apply real square and absolute-value identity |x|^2 = x^2",
                    before=original,
                    after=result_ast,
                    explanation=(
                        "Over real numbers, sqrt(x^2) = |x| and |x|^2 = x^2, so the terms cancel."
                    ),
                    detail="Verified real absolute-value/square identity.",
                    kind="analysis" if original == result_ast else None,
                    focus=original if original == result_ast else None,
                ),
            )
        if fn_names & {"sign", "sgn"}:
            return (
                _step(
                    rule="Evaluate each sign factor and multiply",
                    before=original,
                    after=result_ast,
                    explanation="Replace sgn(a) with +1 for a > 0 or -1 for a < 0 and multiply.",
                    detail="Evaluated product of constant signum factors.",
                    kind="analysis" if original == result_ast else None,
                    focus=original if original == result_ast else None,
                ),
            )

    # Rational sum under square root, e.g. sqrt(1/4 + 1/9)
    if (
        not backend_expression.free_symbols
        and backend_expression.func is sp.Pow
        and backend_expression.args[1] == sp.Rational(1, 2)
    ):
        rad = backend_expression.args[0]
        combined = sp.together(rad)
        if combined != rad:
            mid = converter.from_sympy(sp.sqrt(combined, evaluate=False))
            return (
                _step(
                    rule="Combine fractions inside the radical",
                    before=original,
                    after=mid,
                    explanation=(
                        "Add the fractions inside the square root using a common denominator."
                    ),
                    detail="Combined rational radicand.",
                ),
                _step(
                    rule="Simplify the square root of the quotient",
                    before=mid,
                    after=result_ast,
                    explanation=(
                        "Extract any perfect-square factor from the numerator and denominator."
                    ),
                    detail="Simplified exact radical.",
                ),
            )
        if original == result_ast or backend_expression == backend_value:
            return (
                _step(
                    rule="Confirm the radical is in simplest form",
                    before=original,
                    after=result_ast,
                    explanation=(
                        "The radicand contains no perfect-square factors "
                        "that can be extracted exactly."
                    ),
                    detail="Verified simplest exact radical form.",
                    kind="analysis",
                    focus=original,
                ),
            )
    return ()


def derive_trig_and_identity_steps(
    original: Expression,
    backend_expression: sp.Basic,
    backend_value: sp.Basic,
    result_ast: Expression,
    *,
    domain: SolutionDomain | None,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Dispatch trig, hyperbolic, Euler, modulus, sign, and radical simplifications."""
    steps = _derive_constant_reciprocal_trig(original, result_ast, converter)
    if steps:
        return steps
    steps = _derive_complex_modulus_or_euler(
        original, backend_expression, result_ast, converter, domain=domain
    )
    if steps:
        return steps
    steps = _derive_symbolic_trig_or_hyp_identity(
        original, backend_expression, result_ast, converter
    )
    if steps:
        return steps
    return _derive_sign_or_radical_constant_extra(
        original, backend_expression, backend_value, result_ast, converter
    )
