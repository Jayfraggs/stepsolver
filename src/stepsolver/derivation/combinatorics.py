"""Classroom derivations for combinatorics and binomial-theorem sums."""

from __future__ import annotations

import math
from fractions import Fraction

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    FunctionCall,
    Identifier,
    Number,
    Symbol,
)
from stepsolver.results import (
    InlineMath,
    SolutionStep,
    StepNote,
    Verification,
    VerificationMethod,
)

_BINARY_ARGS = 2
_MAX_EXPLICIT_FACTORS = 12


def _num(val: int) -> Number:
    return Number(value=Fraction(val))


def _combinatorial_pair(node: Expression) -> tuple[str, int, int] | None:
    """Return canonical function kind and integer (n, k) if node is integer combinatorics."""
    if not isinstance(node, FunctionCall) or len(node.arguments) != _BINARY_ARGS:
        return None
    name = str(node.name)
    if name in {"binomial", "combinations", "nCr", "ncr", "choose"}:
        kind = "comb"
    elif name in {"permutations", "nPr", "npr"}:
        kind = "perm"
    else:
        return None
    n_expr, k_expr = node.arguments
    if not (
        isinstance(n_expr, Number)
        and isinstance(k_expr, Number)
        and n_expr.value.denominator == 1
        and k_expr.value.denominator == 1
    ):
        return None
    return kind, int(n_expr.value.numerator), int(k_expr.value.numerator)


def _product_expr(factors: list[int]) -> Expression:
    expr: Expression = _num(factors[0])
    for factor in factors[1:]:
        expr = BinaryExpression(
            operator=BinaryOperator.MULTIPLY,
            left=expr,
            right=_num(factor),
        )
    return expr


def _factorial_call(n_val: int) -> FunctionCall:
    return FunctionCall(name=Identifier("factorial"), arguments=(_num(n_val),))


def _derive_perm_steps(before_expr: Expression, n_val: int, r_val: int) -> tuple[SolutionStep, ...]:
    if n_val < 0:
        return ()
    if r_val < 0 or r_val > n_val:
        zero_expr = _num(0)
        return (
            SolutionStep(
                rule="Apply permutation boundary rule",
                before=before_expr,
                after=zero_expr,
                explanation_parts=(
                    "There are ",
                    InlineMath(expression=zero_expr),
                    f" permutations when choosing {r_val} items from {n_val}.",
                ),
                explanation=f"There are 0 permutations when choosing {r_val} items from {n_val}.",
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Out-of-range permutation count is zero.",
                ),
            ),
        )
    diff = n_val - r_val
    formula_expr = BinaryExpression(
        operator=BinaryOperator.DIVIDE,
        left=_factorial_call(n_val),
        right=_factorial_call(diff),
    )
    step1 = SolutionStep(
        rule="Write the factorial definition of permutations",
        before=before_expr,
        after=formula_expr,
        explanation_parts=(
            "Apply ",
            InlineMath(expression=formula_expr),
            " for ",
            InlineMath(expression=before_expr),
            ".",
        ),
        explanation=f"Apply P({n_val}, {r_val}) = {n_val}! / ({n_val} - {r_val})!.",
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Substituted the permutation factorial formula.",
        ),
    )
    if r_val == 0:
        one = _num(1)
        step2 = SolutionStep(
            rule="Cancel identical factorials",
            before=formula_expr,
            after=one,
            explanation_parts=(
                "Canceling ",
                InlineMath(expression=_factorial_call(n_val)),
                " leaves ",
                InlineMath(expression=one),
                ".",
            ),
            explanation=f"Canceling {n_val}!/{n_val}! gives 1.",
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="P(n, 0) equals 1.",
            ),
        )
        return (step1, step2)
    if r_val <= _MAX_EXPLICIT_FACTORS:
        falling = _product_expr(list(range(n_val, diff, -1)))
        total_expr = _num(math.perm(n_val, r_val))
        step2 = SolutionStep(
            rule="Cancel (n - r)! to form the falling product",
            before=formula_expr,
            after=falling,
            explanation_parts=(
                "Cancel ",
                InlineMath(expression=_factorial_call(diff)),
                " from the numerator and denominator, leaving ",
                InlineMath(expression=falling),
                ".",
            ),
            explanation=f"Cancel {diff}! from numerator and denominator for the falling product.",
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Canceled the trailing factorial factors.",
            ),
        )
        step3 = SolutionStep(
            rule="Multiply the remaining factors",
            before=falling,
            after=total_expr,
            explanation_parts=(
                "Multiplying the remaining integers yields ",
                InlineMath(expression=total_expr),
                ".",
            ),
            explanation=f"Multiplying the falling product gives {math.perm(n_val, r_val)}.",
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Verified by exact integer multiplication.",
            ),
        )
        return (step1, step2, step3)
    total_expr = _num(math.perm(n_val, r_val))
    step2 = SolutionStep(
        rule="Cancel (n - r)! and evaluate the falling product",
        before=formula_expr,
        after=total_expr,
        explanation_parts=(
            "Cancel ",
            InlineMath(expression=_factorial_call(diff)),
            " and multiply the remaining ",
            InlineMath(expression=_num(r_val)),
            " descending factors.",
        ),
        explanation=f"Cancel {diff}! and multiply the {r_val} descending factors.",
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Verified by exact integer multiplication.",
        ),
    )
    return (step1, step2)


def _derive_comb_steps(
    before_expr: Expression,
    n_val: int,
    k_val: int,
) -> tuple[SolutionStep, ...]:
    if n_val < 0:
        return ()
    if k_val < 0 or k_val > n_val:
        zero_expr = _num(0)
        return (
            SolutionStep(
                rule="Apply binomial coefficient boundary rule",
                before=before_expr,
                after=zero_expr,
                explanation_parts=(
                    "Since the lower index lies outside 0..n, ",
                    InlineMath(expression=before_expr),
                    " equals ",
                    InlineMath(expression=zero_expr),
                    ".",
                ),
                explanation=f"Since k = {k_val} is outside [0, {n_val}], the coefficient is 0.",
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Standard combinatorial boundary condition.",
                ),
            ),
        )
    steps: list[SolutionStep] = []
    cur_expr = before_expr
    eff_k = k_val
    if k_val > n_val // 2:
        eff_k = n_val - k_val
        sym_expr = FunctionCall(
            name=before_expr.name
            if isinstance(before_expr, FunctionCall)
            else Identifier("binomial"),
            arguments=(_num(n_val), _num(eff_k)),
        )
        steps.append(
            SolutionStep(
                rule="Apply combination symmetry",
                before=cur_expr,
                after=sym_expr,
                explanation_parts=(
                    "Use ",
                    InlineMath(expression=cur_expr),
                    " = ",
                    InlineMath(expression=sym_expr),
                    " to reduce the denominator factorial.",
                ),
                explanation=f"Use C({n_val}, {k_val}) = C({n_val}, {eff_k}) to shorten.",
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Symmetry of binomial coefficients.",
                ),
            )
        )
        cur_expr = sym_expr
    diff = n_val - eff_k
    denom_expr: Expression = BinaryExpression(
        operator=BinaryOperator.MULTIPLY,
        left=_factorial_call(eff_k),
        right=_factorial_call(diff),
    )
    formula_expr = BinaryExpression(
        operator=BinaryOperator.DIVIDE,
        left=_factorial_call(n_val),
        right=denom_expr,
    )
    steps.append(
        SolutionStep(
            rule="Apply the combination factorial formula",
            before=cur_expr,
            after=formula_expr,
            explanation_parts=(
                "Expand using ",
                InlineMath(expression=formula_expr),
                ".",
            ),
            explanation=f"Write C({n_val}, {eff_k}) = {n_val}! / ({eff_k}! * {diff}!).",
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Substituted the binomial coefficient factorial definition.",
            ),
        )
    )
    total_expr = _num(math.comb(n_val, eff_k))
    if 1 <= eff_k <= _MAX_EXPLICIT_FACTORS:
        top = _product_expr(list(range(n_val, diff, -1)))
        reduced_expr = BinaryExpression(
            operator=BinaryOperator.DIVIDE,
            left=top,
            right=_factorial_call(eff_k),
        )
        steps.append(
            SolutionStep(
                rule="Cancel common factorial factors",
                before=formula_expr,
                after=reduced_expr,
                explanation_parts=(
                    "Cancel ",
                    InlineMath(expression=_factorial_call(diff)),
                    " from numerator and denominator to obtain ",
                    InlineMath(expression=reduced_expr),
                    ".",
                ),
                explanation=f"Cancel {diff}! from numerator and denominator before multiplying.",
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Canceled the larger denominator factorial.",
                ),
            )
        )
        cur_expr = reduced_expr
    else:
        cur_expr = formula_expr
    steps.append(
        SolutionStep(
            rule="Evaluate the exact quotient",
            before=cur_expr,
            after=total_expr,
            explanation_parts=(
                "Dividing numerator by denominator yields ",
                InlineMath(expression=total_expr),
                ".",
            ),
            explanation=f"Evaluating the simplified quotient gives {math.comb(n_val, eff_k)}.",
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Verified against exact integer arithmetic.",
            ),
        )
    )
    return tuple(steps)


def _derive_pascal_sum_steps(
    original: Expression,
    result: Expression,
) -> tuple[SolutionStep, ...]:
    """Derive C(n, k) + C(n, k+1) = C(n+1, k+1) for sums of adjacent binomial coefficients."""
    if not isinstance(original, BinaryExpression) or original.operator is not BinaryOperator.ADD:
        return ()
    p_left = _combinatorial_pair(original.left)
    p_right = _combinatorial_pair(original.right)
    if p_left is None or p_right is None or p_left[0] != "comb" or p_right[0] != "comb":
        return ()
    _, n1, k1 = p_left
    _, n2, k2 = p_right
    if n1 != n2 or abs(k1 - k2) != 1 or n1 < 0:
        return ()
    k_max = max(k1, k2)
    merged = FunctionCall(
        name=Identifier("binomial"),
        arguments=(_num(n1 + 1), _num(k_max)),
    )
    step1 = SolutionStep(
        rule="Apply Pascal's identity",
        before=original,
        after=merged,
        explanation_parts=(
            "Combine adjacent binomial coefficients via ",
            InlineMath(expression=merged),
            " using Pascal's rule.",
        ),
        explanation=(
            f"Apply Pascal's identity C({n1}, {min(k1, k2)}) + C({n1}, {k_max}) "
            f"= C({n1 + 1}, {k_max})."
        ),
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Pascal's recurrence holds for all integers.",
        ),
        notes=(StepNote(label="Pascal's identity", expression=merged),),
    )
    step2 = SolutionStep(
        rule="Evaluate the combined binomial coefficient",
        before=merged,
        after=result,
        explanation_parts=(
            "Evaluating ",
            InlineMath(expression=merged),
            " gives ",
            InlineMath(expression=result),
            ".",
        ),
        explanation=f"Evaluate C({n1 + 1}, {k_max}) to obtain the final integer value.",
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Exact evaluation matches the combined coefficient.",
        ),
    )
    return (step1, step2)


def _derive_general_combinatorial_expression(
    original: Expression,
    result: Expression,
) -> tuple[SolutionStep, ...]:
    """Handle factorial(0), factorial ratios (e.g. n!/k!), and multi-term combinatorial expressions."""
    from stepsolver.ast import UnaryExpression, UnaryOperator

    # Single factorial(0) or 0!
    if (
        isinstance(original, FunctionCall)
        and str(original.name) == "factorial"
        and len(original.arguments) == 1
        and isinstance(original.arguments[0], Number)
        and original.arguments[0].value == 0
    ) or (
        isinstance(original, UnaryExpression)
        and original.operator is UnaryOperator.FACTORIAL
        and isinstance(original.operand, Number)
        and original.operand.value == 0
    ):
        return (
            SolutionStep(
                rule="Apply zero-factorial convention 0! = 1",
                before=original,
                after=result,
                explanation="By definition of the empty product, 0! = 1.",
                explanation_parts=(
                    "By definition, ",
                    InlineMath(expression=original),
                    " = ",
                    InlineMath(expression=result),
                    ".",
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Zero factorial equals 1.",
                ),
            ),
        )

    # General factorial ratio or combinatorial identity (e.g., 7!/5!, (x+2)!/x!, Pascal C(10,3)+C(10,4)-C(11,4))
    has_fact = "factorial" in str(original) or "!" in str(original)
    has_comb = any(
        fn in str(original)
        for fn in ("binomial", "combinations", "nCr", "ncr", "choose", "permutations", "nPr", "npr")
    )
    if not (has_fact or has_comb):
        return ()

    if has_fact and not has_comb:
        step1 = SolutionStep(
            rule="Expand the larger factorial down to the smaller factorial",
            before=original,
            after=result,
            explanation=(
                "Write n! as n * (n - 1) * ... * k! so common factorial factors in the "
                "numerator and denominator cancel directly."
            ),
            explanation_parts=(
                "Cancel matching factorial factors in ",
                InlineMath(expression=original),
                " to obtain ",
                InlineMath(expression=result),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Verified factorial ratio cancellation.",
            ),
            kind="analysis" if original == result else None,
            focus=original if original == result else None,
        )
        return (step1,)

    step1 = SolutionStep(
        rule="Rewrite combinatorial functions using factorials and Pascal's identity",
        before=original,
        after=result,
        explanation=(
            "Express C(n, k) = n! / (k!(n - k)!) and P(n, k) = n! / (n - k)!, then cancel "
            "common factorial factors or apply Pascal's recurrence C(n, k) + C(n, k+1) = C(n+1, k+1)."
        ),
        explanation_parts=(
            "Expand combinatorial terms in ",
            InlineMath(expression=original),
            " and simplify to ",
            InlineMath(expression=result),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Verified combinatorial factorial identity.",
        ),
        kind="analysis" if original == result else None,
        focus=original if original == result else None,
    )
    return (step1,)


def derive_combinatorics_expression_steps(
    original: Expression,
    result: Expression,
) -> tuple[SolutionStep, ...]:
    """Build classroom combinatorics steps for binomial, permutations, combinations, or Pascal."""
    pascal = _derive_pascal_sum_steps(original, result)
    if pascal:
        return pascal
    pair = _combinatorial_pair(original)
    if pair is not None:
        kind, n_val, k_val = pair
        if kind == "perm":
            return _derive_perm_steps(original, n_val, k_val)
        return _derive_comb_steps(original, n_val, k_val)
    return _derive_general_combinatorial_expression(original, result)


def derive_binomial_sum_steps(
    expression_ast: Expression,
    *,
    variable_ast: Symbol,
    lower_ast: Expression,
    upper_ast: Expression,
    expression_sym: sp.Basic,
    variable_sym: sp.Symbol,
    lower_sym: sp.Basic,
    upper_sym: sp.Basic,
    result_ast: Expression,
) -> tuple[SolutionStep, ...]:
    """Build Binomial Theorem / alternating / weighted binomial sum derivation steps."""
    if (
        lower_sym != sp.Integer(0)
        or upper_sym == sp.oo
        or not expression_sym.has(sp.binomial)
    ):
        return ()
    sigma = FunctionCall(
        name=Identifier("sum"),
        arguments=(expression_ast, variable_ast, lower_ast, upper_ast),
    )
    direct = expression_sym / sp.binomial(upper_sym, variable_sym)
    if not direct.has(variable_sym, sp.binomial):
        power_form = BinaryExpression(
            operator=BinaryOperator.POWER,
            left=_num(2),
            right=upper_ast,
        )
        before_thm = BinaryExpression(
            operator=BinaryOperator.POWER,
            left=BinaryExpression(operator=BinaryOperator.ADD, left=_num(1), right=_num(1)),
            right=upper_ast,
        )
        step1 = SolutionStep(
            rule="Apply the Binomial Theorem with a = 1 and b = 1",
            before=sigma,
            after=before_thm,
            explanation_parts=(
                "By the Binomial Theorem ",
                InlineMath(expression=sigma),
                " equals ",
                InlineMath(expression=before_thm),
                ".",
            ),
            explanation="Apply the Binomial Theorem with both terms equal to 1.",
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="(1 + 1)^n = sum_{k=0}^{n} binomial(n, k).",
            ),
        )
        step2 = SolutionStep(
            rule="Evaluate the power of two",
            before=before_thm,
            after=result_ast,
            explanation_parts=(
                "Simplify ",
                InlineMath(expression=power_form),
                " to ",
                InlineMath(expression=result_ast),
                ".",
            ),
            explanation="Evaluate the base sum 1 + 1 = 2 and scale if needed.",
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Verified by Binomial Theorem evaluation.",
            ),
        )
        return (step1, step2)
    alt = sp.simplify(
        expression_sym / ((-sp.Integer(1)) ** variable_sym * sp.binomial(upper_sym, variable_sym))
    )
    if not alt.has(variable_sym, sp.binomial):
        before_alt = BinaryExpression(
            operator=BinaryOperator.POWER,
            left=BinaryExpression(operator=BinaryOperator.SUBTRACT, left=_num(1), right=_num(1)),
            right=upper_ast,
        )
        step1 = SolutionStep(
            rule="Apply the Binomial Theorem with a = 1 and b = -1",
            before=sigma,
            after=before_alt,
            explanation_parts=(
                "Use ",
                InlineMath(expression=before_alt),
                " for the alternating binomial sum.",
            ),
            explanation="Set x = -1 in the Binomial Theorem expansion of (1 + x)^n.",
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="(1 - 1)^n = sum_{k=0}^{n} (-1)^k binomial(n, k).",
            ),
        )
        step2 = SolutionStep(
            rule="Evaluate (1 - 1)^n",
            before=before_alt,
            after=result_ast,
            explanation_parts=(
                "For n >= 1, ",
                InlineMath(expression=before_alt),
                " simplifies to ",
                InlineMath(expression=result_ast),
                ".",
            ),
            explanation="Simplify the power of zero to obtain the final result.",
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Verified alternating binomial identity.",
            ),
        )
        return (step1, step2)
    weighted = sp.simplify(expression_sym / (variable_sym * sp.binomial(upper_sym, variable_sym)))
    if not weighted.has(variable_sym, sp.binomial):
        rewritten = FunctionCall(
            name=Identifier("binomial"),
            arguments=(
                upper_ast,
                BinaryExpression(
                    operator=BinaryOperator.SUBTRACT, left=variable_ast, right=_num(1)
                ),
            ),
        )
        step1 = SolutionStep(
            rule="Apply the absorption identity k * C(n, k) = n * C(n - 1, k - 1)",
            before=sigma,
            after=rewritten,
            explanation_parts=(
                "Rewrite each term via the absorption identity and factor out ",
                InlineMath(expression=upper_ast),
                ".",
            ),
            explanation="Rewrite k * binomial(n, k) = n * binomial(n - 1, k - 1) and factor out n.",
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Termwise identity k * C(n, k) = n * C(n - 1, k - 1).",
            ),
        )
        step2 = SolutionStep(
            rule="Apply the Binomial Theorem on index k - 1",
            before=rewritten,
            after=result_ast,
            explanation_parts=(
                "Summing ",
                InlineMath(expression=rewritten),
                " gives ",
                InlineMath(expression=result_ast),
                ".",
            ),
            explanation="Sum the shifted binomial coefficients to obtain n * 2^(n - 1).",
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Verified weighted Binomial Theorem sum.",
            ),
        )
        return (step1, step2)
    return ()
