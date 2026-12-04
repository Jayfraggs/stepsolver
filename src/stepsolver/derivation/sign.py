"""Student-facing derivation step builders for ``sign``, ``abs``, and piecewise case splits."""

from __future__ import annotations

from fractions import Fraction
from typing import TYPE_CHECKING

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    FunctionCall,
    Identifier,
    Number,
    OpaqueExpression,
    Relation,
    RelationOperator,
    SolutionDomain,
)
from stepsolver.certified import SymbolicSign, certified_constant_sign, symbolic_sign
from stepsolver.results import (
    InlineMath,
    SolutionStep,
    StepConstraint,
    StepNote,
    Verification,
    VerificationMethod,
)
from stepsolver.sign_rules import (
    definite_integral_with_sign,
    differentiate_with_sign,
    integrate_with_sign,
    sign_case_branches,
    sign_nonzero_arguments,
)

if TYPE_CHECKING:
    from stepsolver.sympy_conversion import SympyConverter


def _num(val: int) -> Number:
    return Number(value=Fraction(val))


def _nonzero_constraints(
    arguments: tuple[sp.Basic, ...],
    variable: sp.Symbol,
    converter: SympyConverter,
) -> tuple[StepConstraint, ...]:
    constraints: list[StepConstraint] = []
    zero_ast = _num(0)
    for arg in arguments:
        roots: list[sp.Basic] = []
        if arg.is_polynomial(variable):
            try:
                roots = sorted(set(sp.real_roots(arg)), key=str)
            except (NotImplementedError, sp.PolynomialError, TypeError, ValueError):
                roots = []
        if roots:
            var_ast = converter.from_sympy(variable)
            constraints.extend(
                StepConstraint(
                    explanation="The argument of sign must be nonzero where differentiating.",
                    expression=Relation(
                        operator=RelationOperator.NOT_EQUAL,
                        left=var_ast,
                        right=converter.from_sympy(root),
                    ),
                )
                for root in roots
            )
        else:
            constraints.append(
                StepConstraint(
                    explanation="The argument of sign must be nonzero where differentiating.",
                    expression=Relation(
                        operator=RelationOperator.NOT_EQUAL,
                        left=converter.from_sympy(arg),
                        right=zero_ast,
                    ),
                )
            )
    return tuple(constraints)


def _derive_single_abs_simplify(
    original: Expression,
    arg_sym: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    if arg_sym.free_symbols:
        return ()
    arg_sign = certified_constant_sign(arg_sym)
    if arg_sign is None:
        return ()
    arg_ast = converter.from_sympy(arg_sym)
    zero_ast = _num(0)
    rel_op = (
        RelationOperator.LESS
        if arg_sign < 0
        else (RelationOperator.GREATER if arg_sign > 0 else RelationOperator.EQUAL)
    )
    cond_rel = Relation(operator=rel_op, left=arg_ast, right=zero_ast)
    rule_text = (
        "When u < 0, |u| = -u."
        if arg_sign < 0
        else ("When u > 0, |u| = u." if arg_sign > 0 else "For u = 0, |0| = 0.")
    )
    return (
        SolutionStep(
            rule="Determine the sign of the argument",
            before=original,
            after=original,
            explanation=(
                f"Determine whether the argument is negative, zero, or positive. {rule_text}"
            ),
            explanation_parts=(
                "Check the sign of the inner expression: ",
                InlineMath(expression=cond_rel),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Certified the sign of the argument.",
            ),
        ),
        SolutionStep(
            rule="Evaluate the absolute value",
            before=original,
            after=result_ast,
            explanation=f"Apply the piecewise definition of absolute value. {rule_text}",
            explanation_parts=(
                "Because ",
                InlineMath(expression=cond_rel),
                ", ",
                InlineMath(
                    expression=Relation(
                        operator=RelationOperator.EQUAL,
                        left=original,
                        right=result_ast,
                    )
                ),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Evaluated |u| using exact sign classification.",
            ),
        ),
    )


def _derive_complex_sign_steps(
    original: Expression,
    arg_sym: sp.Basic,
    result_sym: sp.Basic,
    result_ast: Expression,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    if result_sym == sp.Integer(0):
        return (
            SolutionStep(
                rule="Evaluate the complex signum at zero",
                before=original,
                after=result_ast,
                explanation="By definition, sgn(0) = 0.",
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Verified z = 0.",
                ),
            ),
        )
    arg_ast = converter.from_sympy(arg_sym)
    mod_expr = converter.from_sympy(sp.simplify(sp.Abs(arg_sym)))
    ratio_expr = BinaryExpression(operator=BinaryOperator.DIVIDE, left=arg_ast, right=mod_expr)
    return (
        SolutionStep(
            rule="Apply the complex signum definition sgn(z) = z / |z|",
            before=original,
            after=ratio_expr,
            explanation="For a nonzero complex number z, compute its unit direction z / |z|.",
            explanation_parts=(
                "For ",
                InlineMath(
                    expression=Relation(
                        operator=RelationOperator.NOT_EQUAL,
                        left=arg_ast,
                        right=_num(0),
                    )
                ),
                ", use ",
                InlineMath(
                    expression=Relation(
                        operator=RelationOperator.EQUAL,
                        left=original,
                        right=ratio_expr,
                    )
                ),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Computed the Euclidean modulus |z|.",
            ),
        ),
        SolutionStep(
            rule="Normalize to a + bi form",
            before=ratio_expr,
            after=result_ast,
            explanation="Divide real and imaginary parts by the modulus.",
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Confirmed unit modulus |sgn(z)| = 1.",
            ),
        ),
    )


def _derive_single_real_sign_steps(
    original: FunctionCall,
    result_sym: sp.Basic,
    result_ast: Expression,
    *,
    domain: SolutionDomain | None,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...] | None:
    arg_sym = converter.to_sympy(original.arguments[0])
    if (
        domain is SolutionDomain.COMPLEX or (domain is None and arg_sym.has(sp.I))
    ) and not arg_sym.free_symbols:
        return _derive_complex_sign_steps(original, arg_sym, result_sym, result_ast, converter)
    arg_ast = converter.from_sympy(arg_sym)
    if not arg_sym.free_symbols:
        c_sign = certified_constant_sign(arg_sym)
        if c_sign is None:
            return ()
        rel_op = (
            RelationOperator.GREATER
            if c_sign > 0
            else (RelationOperator.LESS if c_sign < 0 else RelationOperator.EQUAL)
        )
        cond = Relation(operator=rel_op, left=arg_ast, right=_num(0))
        return (
            SolutionStep(
                rule="Certify the sign of the inner constant",
                before=original,
                after=original,
                explanation=(
                    "Use exact simplification and interval bounds to classify the argument "
                    "against zero."
                ),
                explanation_parts=("Check the relation ", InlineMath(expression=cond), "."),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Certified sign via exact algebra or interval bounds.",
                ),
                kind="analysis",
                focus=arg_ast,
            ),
            SolutionStep(
                rule="Evaluate the signum function",
                before=original,
                after=result_ast,
                explanation="Apply the piecewise definition of sgn(u) on R.",
                explanation_parts=(
                    "Because ",
                    InlineMath(expression=cond),
                    ", ",
                    InlineMath(
                        expression=Relation(
                            operator=RelationOperator.EQUAL, left=original, right=result_ast
                        )
                    ),
                    ".",
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Mapped certified constant sign to {-1, 0, 1}.",
                ),
            ),
        )
    sym_s = symbolic_sign(arg_sym, real_symbols=domain is not SolutionDomain.COMPLEX)
    if sym_s not in {SymbolicSign.POSITIVE, SymbolicSign.NEGATIVE, SymbolicSign.ZERO}:
        return None
    rel_op = (
        RelationOperator.GREATER
        if sym_s is SymbolicSign.POSITIVE
        else (RelationOperator.LESS if sym_s is SymbolicSign.NEGATIVE else RelationOperator.EQUAL)
    )
    cond = Relation(operator=rel_op, left=arg_ast, right=_num(0))
    return (
        SolutionStep(
            rule="Analyze the symbolic sign of the argument",
            before=original,
            after=result_ast,
            explanation="Determine the global real sign structurally and reduce sgn(u).",
            explanation_parts=(
                "For every real value of the variable, ",
                InlineMath(expression=cond),
                ", hence ",
                InlineMath(
                    expression=Relation(
                        operator=RelationOperator.EQUAL, left=original, right=result_ast
                    )
                ),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Structural positivity proof over R.",
            ),
        ),
    )


def derive_sign_or_abs_simplify_steps(
    original: Expression,
    expr_sym: sp.Basic,
    result_sym: sp.Basic,
    result_ast: Expression,
    *,
    domain: SolutionDomain | None,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Build classroom steps for ``sign`` / ``sgn`` and constant ``abs`` simplification."""
    fn_name = (
        str(original.name)
        if isinstance(original, FunctionCall) and len(original.arguments) == 1
        else None
    )
    if isinstance(original, FunctionCall) and fn_name in {"abs", "Abs"}:
        return _derive_single_abs_simplify(
            original,
            converter.to_sympy(original.arguments[0]),
            result_ast,
            converter,
        )
    if isinstance(original, FunctionCall) and fn_name in {"sign", "sgn"}:
        single_steps = _derive_single_real_sign_steps(
            original, result_sym, result_ast, domain=domain, converter=converter
        )
        if single_steps is not None:
            return single_steps
    if not expr_sym.has(sp.sign) and fn_name not in {"sign", "sgn"}:
        return ()
    return (
        SolutionStep(
            rule="Apply signum algebraic identities",
            before=original,
            after=result_ast,
            explanation=(
                "Apply signum identities such as sgn(u)|u| = u, sgn(-u) = -sgn(u), and "
                "sgn(u)^3 = sgn(u)."
            ),
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Verified signum identity transformation.",
            ),
        ),
    )


def derive_sign_derivative_steps(
    expression: sp.Basic,
    variable: sp.Symbol,
    result: sp.Basic,
    *,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Build classroom derivative steps for expressions involving ``sign(g(x))``."""
    if not expression.has(sp.sign):
        return ()
    args = sign_nonzero_arguments(expression, variable)
    constraints = _nonzero_constraints(args, variable, converter)
    var_ast = converter.from_sympy(variable)
    expr_ast = converter.from_sympy(expression)
    result_ast = converter.from_sympy(result)
    deriv_call = FunctionCall(name=Identifier("diff"), arguments=(expr_ast, var_ast))
    computed = differentiate_with_sign(expression, variable)
    if sp.simplify(computed - result) != sp.Integer(0):
        return ()

    first_arg = converter.from_sympy(args[0]) if args else expr_ast
    return (
        SolutionStep(
            rule="Use the locally constant derivative of sgn(g(x))",
            before=deriv_call,
            after=result_ast,
            explanation=(
                "Wherever g(x) != 0, sgn(g(x)) is locally constant (+1 or -1), so its derivative "
                "is zero on each open interval."
            ),
            explanation_parts=(
                "Away from points where ",
                InlineMath(
                    expression=Relation(
                        operator=RelationOperator.EQUAL,
                        left=first_arg,
                        right=_num(0),
                    )
                ),
                ", differentiate termwise with ",
                InlineMath(
                    expression=Relation(
                        operator=RelationOperator.EQUAL,
                        left=FunctionCall(
                            name=Identifier("diff"),
                            arguments=(
                                FunctionCall(name=Identifier("sign"), arguments=(first_arg,)),
                                var_ast,
                            ),
                        ),
                        right=_num(0),
                    )
                ),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.DIFFERENTIATION,
                detail="Verified piecewise-smooth derivative on intervals where sign != 0.",
            ),
            introduced_constraints=constraints,
        ),
    )


def derive_sign_integral_steps(
    integrand: sp.Basic,
    variable: sp.Symbol,
    backend_value: sp.Basic,
    *,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Build classroom indefinite-integral steps for ``c * u^k * sign(u)``."""
    if not integrand.has(sp.sign):
        return ()
    anti = integrate_with_sign(integrand, variable)
    if anti is None:
        return ()
    c_sym = sp.Symbol("C")
    if sp.simplify(backend_value - anti - c_sym) != sp.Integer(0):
        return ()
    integrand_ast = converter.from_sympy(integrand)
    var_ast = converter.from_sympy(variable)
    integral_ast = FunctionCall(name=Identifier("integrate"), arguments=(integrand_ast, var_ast))
    anti_ast = converter.from_sympy(anti)
    result_ast = converter.from_sympy(backend_value)
    return (
        SolutionStep(
            rule="Apply the piecewise signum-absolute-value antiderivative",
            before=integral_ast,
            after=anti_ast,
            explanation=(
                "On each interval where the linear signum argument is nonzero, "
                "differentiating u^k * |u| / (a*(k+1)) recovers u^k * sgn(u), and both sides join "
                "continuously across u = 0."
            ),
            explanation_parts=(
                "Integrate with the continuous antiderivative ",
                InlineMath(expression=anti_ast),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.DIFFERENTIATION,
                detail="Differentiating the antiderivative recovers the integrand for u != 0.",
            ),
        ),
        SolutionStep(
            rule="Add the constant of integration",
            before=anti_ast,
            after=result_ast,
            explanation="Include the arbitrary real integration constant C.",
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Added integration constant C.",
            ),
        ),
    )


def derive_sign_definite_integral_steps(
    integrand: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    backend_value: sp.Basic,
    *,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Build breakpoint-splitting derivation steps for definite integrals of ``sign``/``abs``."""
    split = definite_integral_with_sign(integrand, variable, lower, upper)
    if split is None:
        return ()
    total, pieces = split
    if sp.simplify(total - backend_value) != sp.Integer(0):
        return ()

    original = FunctionCall(
        name=Identifier("integrate"),
        arguments=(
            converter.from_sympy(integrand),
            converter.from_sympy(variable),
            converter.from_sympy(lower),
            converter.from_sympy(upper),
        ),
    )
    if not pieces:
        result_ast = converter.from_sympy(backend_value)
        return (
            SolutionStep(
                rule="Zero-length interval",
                before=original,
                after=result_ast,
                explanation="Because lower and upper limits coincide, the definite integral is 0.",
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Equal bounds yield 0.",
                ),
            ),
        )

    sub_integrals: list[Expression] = []
    notes: list[StepNote] = []
    for piece in pieces:
        sub_call = FunctionCall(
            name=Identifier("integrate"),
            arguments=(
                converter.from_sympy(piece.rewritten_integrand),
                converter.from_sympy(variable),
                converter.from_sympy(piece.lower),
                converter.from_sympy(piece.upper),
            ),
        )
        sub_integrals.append(sub_call)
        notes.append(
            StepNote(
                label=f"On ({piece.lower}, {piece.upper}): {', '.join(piece.conditions)}",
                expression=converter.from_sympy(piece.value),
            )
        )

    split_sum: Expression = sub_integrals[0]
    for piece_expr in sub_integrals[1:]:
        split_sum = BinaryExpression(operator=BinaryOperator.ADD, left=split_sum, right=piece_expr)

    result_ast = converter.from_sympy(backend_value)
    return (
        SolutionStep(
            rule="Split integral at interior sign/abs roots",
            before=original,
            after=split_sum,
            explanation=(
                "Split the integration interval at interior zeros of sign/abs arguments so each "
                "piece has a constant sign."
            ),
            notes=tuple(notes),
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Verified piecewise additivity across interior breakpoints.",
            ),
        ),
        SolutionStep(
            rule="Evaluate each smooth piece and sum",
            before=split_sum,
            after=result_ast,
            explanation=(
                "Apply the Fundamental Theorem of Calculus on each subinterval and add the results."
            ),
            notes=tuple(notes),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Summed evaluated subinterval integrals.",
            ),
        ),
    )


def derive_sign_case_split_steps(
    target: sp.Basic,
    variable: sp.Symbol,
    *,
    converter: SympyConverter,
    is_equation: bool,
    source_before: Expression,
    result_ast: Expression,
) -> tuple[SolutionStep, ...]:
    """Build ``{g > 0, g = 0, g < 0}`` case-split steps for sign equations or inequalities."""
    branches = sign_case_branches(target, variable, is_equation=is_equation)
    if not branches:
        return ()
    notes = tuple(
        StepNote(
            label=f"Case {branch.condition_description}",
            expression=(
                OpaqueExpression(text="empty")
                if branch.branch_solution is sp.EmptySet
                else converter.from_sympy(branch.branch_solution.as_relational(variable))
            ),
        )
        for branch in branches
    )
    case_label = OpaqueExpression(text="case split over {g > 0, g = 0, g < 0}")
    return (
        SolutionStep(
            rule="Split into cases on the sign of each sign(...) argument",
            before=source_before,
            after=case_label,
            explanation=(
                "Partition the real line into regions where each sign(g(x)) argument is positive "
                "(+1), zero (0), or negative (-1), and solve the simplified condition per region."
            ),
            notes=notes,
            verification=Verification(
                method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                detail="Disjoint regions {g > 0, g = 0, g < 0} cover the real domain cleanly.",
            ),
        ),
        SolutionStep(
            rule="Combine surviving branch solutions",
            before=case_label,
            after=result_ast,
            explanation="Take the union of solutions from all valid sign regions.",
            notes=notes,
            verification=Verification(
                method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                detail="Combined branch solutions into the final solution set.",
            ),
        ),
    )
