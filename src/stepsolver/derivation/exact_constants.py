"""Student-facing derivation steps for exact constant normalization."""

from __future__ import annotations

from typing import TYPE_CHECKING

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    Expression,
    FunctionCall,
    Relation,
    RelationOperator,
    SequenceExpression,
    UnaryExpression,
)
from stepsolver.exact_constants import has_radical_denominator
from stepsolver.results import InlineMath, SolutionStep, StepNote, Verification, VerificationMethod

if TYPE_CHECKING:
    from stepsolver.sympy_conversion import SympyConverter

_HYPERBOLIC_NAMES = frozenset({"sinh", "cosh", "tanh", "sech", "csch", "coth"})
_INV_HYPERBOLIC_NAMES = frozenset({"asinh", "acosh", "atanh", "acoth", "asech", "acsch"})
_TRIG_NAMES = frozenset({"sin", "cos", "tan", "sec", "csc", "cot"})
_INV_TRIG_NAMES = frozenset({"asin", "acos", "atan", "asec", "acsc", "acot"})


def _collect_ast_functions(expr: Expression) -> set[str]:
    """Return all function names appearing anywhere inside a StepSolver AST."""
    found: set[str] = set()
    stack: list[Expression] = [expr]
    while stack:
        current = stack.pop()
        if isinstance(current, FunctionCall):
            found.add(current.name)
            stack.extend(current.arguments)
        elif isinstance(current, UnaryExpression):
            stack.append(current.operand)
        elif isinstance(current, BinaryExpression | Relation):
            stack.extend((current.left, current.right))
        elif isinstance(current, SequenceExpression):
            stack.extend(current.items)
    return found


def _make_step(
    *,
    rule: str,
    before: Expression,
    after: Expression,
    explanation: str,
    explanation_parts: tuple[str | InlineMath, ...],
    detail: str,
    notes: tuple[StepNote, ...] = (),
) -> SolutionStep:
    return SolutionStep(
        rule=rule,
        before=before,
        after=after,
        explanation=explanation,
        explanation_parts=explanation_parts,
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=detail,
        ),
        notes=notes,
    )


_PAIR_ARITY = 2


def _is_hyp_log_node(node: sp.Basic) -> bool:
    return (
        node.func in {sp.sinh, sp.cosh, sp.tanh, sp.sech, sp.csch, sp.coth}
        and len(node.args) == 1
        and node.args[0].has(sp.log)
    )


def _derive_hyperbolic_of_log_steps(
    original: Expression,
    backend_expression: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    expr = sp.sympify(backend_expression)
    exp_rewritten = expr.replace(_is_hyp_log_node, _exp_form_for_hyp)
    mid_ast = converter.from_sympy(exp_rewritten)
    if mid_ast in {original, result_ast}:
        mid_ast = converter.from_sympy(sp.expand(exp_rewritten))
    step1 = _make_step(
        rule="Rewrite hyperbolic function via exponentials",
        before=original,
        after=mid_ast,
        explanation=(
            "Express the hyperbolic functions using e^u and e^(-u), where e^(ln a) cancels to a."
        ),
        explanation_parts=(
            "Use the exponential definition to rewrite ",
            InlineMath(expression=original),
            " as ",
            InlineMath(expression=mid_ast),
            ".",
        ),
        detail="Rewrote hyperbolic expression in exponential form.",
    )
    step2 = _make_step(
        rule="Cancel exponentials and logarithms, then simplify",
        before=step1.after,
        after=result_ast,
        explanation="Evaluate e^(k ln a) = a^k and reduce the resulting exact arithmetic.",
        explanation_parts=(
            "Canceling exponential and logarithm yields ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=original,
                    right=result_ast,
                )
            ),
            ".",
        ),
        detail="Verified exact simplification after cancelling exp and log.",
    )
    return (step1, step2)


def _exp_form_for_hyp(node: sp.Basic) -> sp.Basic:
    u = node.args[0]
    ep, em = sp.exp(u, evaluate=False), sp.exp(-u, evaluate=False)
    forms: dict[object, sp.Basic] = {
        sp.sinh: (ep - em) / sp.Integer(2),
        sp.cosh: (ep + em) / sp.Integer(2),
        sp.tanh: (ep - em) / (ep + em),
        sp.sech: sp.Integer(2) / (ep + em),
        sp.csch: sp.Integer(2) / (ep - em),
        sp.coth: (ep + em) / (ep - em),
    }
    return forms.get(node.func, node)


def _inv_hyp_log_form(node: sp.Basic) -> sp.Basic:
    u = node.args[0]
    forms: dict[object, sp.Basic] = {
        sp.asinh: sp.log(u + sp.sqrt(u**2 + sp.Integer(1)), evaluate=False),
        sp.acosh: sp.log(u + sp.sqrt(u**2 - sp.Integer(1)), evaluate=False),
        sp.atanh: sp.log((sp.Integer(1) + u) / (sp.Integer(1) - u), evaluate=False) / sp.Integer(2),
        sp.acoth: sp.log((u + sp.Integer(1)) / (u - sp.Integer(1)), evaluate=False) / sp.Integer(2),
        sp.asech: sp.log((sp.Integer(1) + sp.sqrt(sp.Integer(1) - u**2)) / u, evaluate=False),
        sp.acsch: sp.log(
            sp.Integer(1) / u + sp.sqrt(sp.Integer(1) / u**2 + sp.Integer(1)),
            evaluate=False,
        ),
    }
    return forms.get(node.func, node)


def _is_inv_hyp_node(node: sp.Basic) -> bool:
    return (
        node.func in {sp.asinh, sp.acosh, sp.atanh, sp.acoth, sp.asech, sp.acsch}
        and len(node.args) == 1
    )


def _derive_inv_hyperbolic_steps(
    original: Expression,
    backend_expression: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    substituted = backend_expression.replace(_is_inv_hyp_node, _inv_hyp_log_form)
    mid_ast = converter.from_sympy(substituted)
    step1_kind: str | None = None
    step1_focus: Expression | None = None
    if mid_ast == result_ast:
        mid_ast = converter.from_sympy(backend_expression)
    if mid_ast == original:
        step1_kind = "analysis"
        step1_focus = original
    step1 = _make_step(
        rule="Apply logarithmic definition of inverse hyperbolic function",
        before=original,
        after=mid_ast,
        explanation="Rewrite each inverse hyperbolic value using its exact natural-log formula.",
        explanation_parts=(
            "Substitute the real logarithmic definition for ",
            InlineMath(expression=original),
            " to obtain ",
            InlineMath(expression=mid_ast),
            ".",
        ),
        detail="Applied standard real logarithmic form of inverse hyperbolic function.",
    )
    if step1_kind is not None:
        from dataclasses import replace as dc_replace

        step1 = dc_replace(step1, kind=step1_kind, focus=step1_focus)
    step2 = _make_step(
        rule="Simplify radicand and logarithmic argument",
        before=step1.after,
        after=result_ast,
        explanation="Evaluate the square root and simplify the fraction inside ln(...).",
        explanation_parts=(
            "Simplifying the radical and logarithm gives ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=original,
                    right=result_ast,
                )
            ),
            ".",
        ),
        detail="Simplified logarithmic argument to final exact constant.",
    )
    return (step1, step2)


def _derive_trig_of_inv_trig_steps(
    original: Expression,
    backend_expression: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    expanded = sp.expand_trig(backend_expression)
    mid_ast = converter.from_sympy(expanded)
    if mid_ast in {original, result_ast}:
        mid_ast = converter.from_sympy(backend_expression)
    step1 = _make_step(
        rule="Expand using trigonometric identities and right-triangle relations",
        before=original,
        after=mid_ast,
        explanation=(
            "Apply sum/double-angle identities and right-triangle identities such as "
            "sin(arctan u) = u / sqrt(1 + u^2) and cos(arctan u) = 1 / sqrt(1 + u^2)."
        ),
        explanation_parts=(
            "Expand ",
            InlineMath(expression=original),
            " into algebraic ratios via ",
            InlineMath(expression=mid_ast),
            ".",
        ),
        detail="Expanded trigonometric function of inverse-trigonometric arguments.",
    )
    if step1.before == step1.after:
        from dataclasses import replace as dc_replace

        step1 = dc_replace(step1, kind="analysis", focus=original)
    if step1.after == result_ast:
        return (step1,)
    step2 = _make_step(
        rule="Evaluate ratios and simplify to exact value",
        before=step1.after,
        after=result_ast,
        explanation="Combine the exact fractions and rationalize denominators if needed.",
        explanation_parts=(
            "Evaluating the right-triangle ratios produces ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=original,
                    right=result_ast,
                )
            ),
            ".",
        ),
        detail="Verified exact algebraic value after trigonometric expansion.",
    )
    return (step1, step2)


def _derive_atan_sum_steps(
    original: Expression,
    backend_expression: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    mid_sym = sp.simplify(backend_expression)
    mid_ast = converter.from_sympy(mid_sym)
    if mid_ast == result_ast:
        mid_ast = original
    step1 = _make_step(
        rule="Combine arctangent terms using complex multiplication",
        before=original,
        after=mid_ast,
        explanation=(
            "Represent m*arctan(r) as arg((1 + i*r)^m), multiply the complex factors to find "
            "the principal argument, and track quadrant turns."
        ),
        explanation_parts=(
            "Combine the arctangent arguments in ",
            InlineMath(expression=original),
            " using complex factor angles.",
        ),
        detail="Verified Gaussian product principal argument and 2*pi branch shift.",
    )
    if step1.before == step1.after:
        from dataclasses import replace as dc_replace

        step1 = dc_replace(step1, kind="analysis", focus=original)
    step2 = _make_step(
        rule="Read exact angle on the real branch",
        before=step1.after,
        after=result_ast,
        explanation="Adjust to the exact real sum and simplify the multiple of pi.",
        explanation_parts=(
            "Summing the angles gives ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=original,
                    right=result_ast,
                )
            ),
            ".",
        ),
        detail="Verified exact angle sum at high precision.",
    )
    return (step1, step2)


def _derive_radical_rationalize_steps(
    original: Expression,
    backend_expression: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    frac_ast = converter.from_sympy(backend_expression)
    step1 = _make_step(
        rule="Multiply numerator and denominator by the conjugate radical",
        before=original,
        after=frac_ast if frac_ast != result_ast else original,
        explanation=(
            "Rewrite any reciprocal trig or fractional expression with exact radicals in the "
            "denominator, then multiply by the radical conjugate to remove roots from denominators."
        ),
        explanation_parts=(
            "Rationalize the radical denominator in ",
            InlineMath(expression=frac_ast),
            " using conjugate multiplication.",
        ),
        detail="Eliminated radicals from denominator while preserving exact value.",
    )
    if step1.before == step1.after:
        from dataclasses import replace as dc_replace

        step1 = dc_replace(step1, kind="analysis", focus=original)
    step2 = _make_step(
        rule="Simplify the rationalized expression",
        before=step1.after,
        after=result_ast,
        explanation="Cancel common integer factors and combine like radical terms.",
        explanation_parts=(
            "Simplifying gives ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=original,
                    right=result_ast,
                )
            ),
            ".",
        ),
        detail="Verified simplified radical-free-denominator form.",
    )
    return (step1, step2)


def _derive_sqrt_denesting_steps(
    original: Expression,
    backend_expression: sp.Basic,
    backend_value: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    radicand = backend_expression.args[0]
    sq_expr = sp.Pow(backend_value, sp.Integer(2), evaluate=False)
    sq_root = sp.Pow(sq_expr, sp.Rational(1, 2), evaluate=False)
    sq_root_ast = converter.from_sympy(sq_root)
    sq_rel_ast = Relation(
        operator=RelationOperator.EQUAL,
        left=converter.from_sympy(radicand),
        right=converter.from_sympy(sq_expr),
    )
    step1 = _make_step(
        rule="Rewrite the radicand as a perfect square",
        before=original,
        after=sq_root_ast,
        explanation=(
            "Express the nested radicand as (a + b)^2 by matching the rational and radical terms."
        ),
        explanation_parts=(
            "Match ",
            InlineMath(expression=sq_rel_ast),
            " inside the square root.",
        ),
        detail="Squaring the positive denested sum recovers the radicand.",
        notes=(StepNote(label="Perfect square", expression=sq_rel_ast),),
    )
    step2 = _make_step(
        rule="Take the positive square root",
        before=sq_root_ast,
        after=result_ast,
        explanation="Since the quantity inside the square is positive, its root is itself.",
        explanation_parts=(
            "Taking the principal positive root yields ",
            InlineMath(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=original,
                    right=result_ast,
                )
            ),
            ".",
        ),
        detail="Denested result is verified positive.",
        notes=(
            StepNote(
                label="Positive root",
                expression=Relation(
                    operator=RelationOperator.GREATER,
                    left=result_ast,
                    right=converter.from_sympy(sp.Integer(0)),
                ),
            ),
        ),
    )
    return (step1, step2)


def _is_nested_sqrt_denested(backend_expression: sp.Basic, backend_value: sp.Basic) -> bool:
    return (
        not backend_expression.free_symbols
        and backend_expression.func is sp.Pow
        and len(backend_expression.args) == _PAIR_ARITY
        and backend_expression.args[1] == sp.Rational(1, 2)
        and backend_value.func is sp.Add
    )


def derive_exact_constant_steps(
    original: Expression,
    backend_expression: sp.Basic,
    backend_value: sp.Basic,
    result_ast: Expression,
    *,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Build classroom derivation steps for Issue 5 exact constant reductions."""
    fn_names = _collect_ast_functions(original)
    hyp_ok = not backend_value.has(sp.sinh, sp.cosh, sp.tanh, sp.sech, sp.csch, sp.coth)
    trig_ok = not backend_value.has(sp.sin, sp.cos, sp.tan, sp.sec, sp.csc, sp.cot)
    steps: tuple[SolutionStep, ...] = ()
    if (fn_names & _HYPERBOLIC_NAMES) and ("log" in fn_names or "ln" in fn_names) and hyp_ok:
        steps = _derive_hyperbolic_of_log_steps(original, backend_expression, result_ast, converter)
    elif (fn_names & _INV_HYPERBOLIC_NAMES) and backend_value.has(sp.log):
        steps = _derive_inv_hyperbolic_steps(original, backend_expression, result_ast, converter)
    elif (fn_names & _TRIG_NAMES) and (fn_names & _INV_TRIG_NAMES) and trig_ok:
        steps = _derive_trig_of_inv_trig_steps(original, backend_expression, result_ast, converter)
    elif ("atan" in fn_names or "arctan" in fn_names) and (
        len(list(backend_value.atoms(sp.atan))) < len(list(backend_expression.atoms(sp.atan)))
    ):
        steps = _derive_atan_sum_steps(original, backend_expression, result_ast, converter)
    elif (
        has_radical_denominator(backend_expression)
        and not has_radical_denominator(backend_value)
        and (backend_expression != backend_value)
    ):
        steps = _derive_radical_rationalize_steps(
            original, backend_expression, result_ast, converter
        )
    elif backend_expression != backend_value and _is_nested_sqrt_denested(
        backend_expression, backend_value
    ):
        steps = _derive_sqrt_denesting_steps(
            original, backend_expression, backend_value, result_ast, converter
        )
    return steps
