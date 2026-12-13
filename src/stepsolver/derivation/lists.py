"""Step-by-step list simplification and list/aggregate function derivations."""

from __future__ import annotations

import math
from dataclasses import dataclass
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
    Operation,
    Query,
    Relation,
    SequenceExpression,
    UnaryExpression,
)
from stepsolver.derivation.matrix_algebra import matrix_to_ast
from stepsolver.derivation.sequences import sequence_next_steps
from stepsolver.errors import BackendError, QueryError
from stepsolver.formatter import format_expression
from stepsolver.results import (
    DivergentResult,
    ExactResult,
    InlineMath,
    MathValue,
    NumericResult,
    ReasonCode,
    ScalarValue,
    SequenceValue,
    SingularMatrixResult,
    SolutionDomain,
    SolutionStep,
    SolveResult,
    UndefinedResult,
    UnsolvedResult,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter
from stepsolver.sympy_equivalence import expressions_equivalent
from stepsolver.sympy_execution import simplify_expression

if TYPE_CHECKING:
    from collections.abc import Callable

MAX_LIST_ITEMS = 64
MAX_INTEGER_DIGITS = 100
_MIN_PAIR_COUNT = 2
_NON_REAL_MSG = "Cannot order non-real values."

LIST_FUNCTION_NAMES = frozenset({"gcd", "lcm", "mean", "median", "mode", "min", "max", "sum_list"})


@dataclass(frozen=True, slots=True, kw_only=True)
class ListEvalOutcome:
    """Evaluated list function result or structured failure."""

    value: MathValue | None = None
    ast_value: Expression | None = None
    steps: tuple[SolutionStep, ...] = ()
    error: UnsolvedResult | None = None


def _children_of(expr: Expression) -> tuple[Expression, ...]:
    if isinstance(expr, SequenceExpression):
        return expr.items
    if isinstance(expr, FunctionCall):
        return expr.arguments
    if isinstance(expr, UnaryExpression):
        return (expr.operand,)
    if isinstance(expr, (BinaryExpression, Relation)):
        return (expr.left, expr.right)
    return ()


def check_sequence_limits(expression: Expression, query: Query) -> UnsolvedResult | None:
    """Return an UnsolvedResult if any SequenceExpression exceeds MAX_LIST_ITEMS."""
    if isinstance(expression, SequenceExpression) and len(expression.items) > MAX_LIST_ITEMS:
        return UnsolvedResult(
            query=query,
            reason=(
                f"List contains {len(expression.items)} items, exceeding the limit of "
                f"{MAX_LIST_ITEMS}."
            ),
            reason_code=ReasonCode.LIMIT_EXCEEDED,
            steps=(),
        )
    for child in _children_of(expression):
        nested = check_sequence_limits(child, query)
        if nested is not None:
            return nested
    return None


def _is_homogeneous_2d(seq_expr: SequenceExpression) -> bool:
    if not seq_expr.items:
        return False
    first = seq_expr.items[0]
    if not isinstance(first, SequenceExpression) or not first.items:
        return False
    width = len(first.items)
    for row in seq_expr.items:
        if not isinstance(row, SequenceExpression) or len(row.items) != width:
            return False
        if any(isinstance(cell, SequenceExpression) for cell in row.items):
            return False
    return True


def _ast_to_value(expr: Expression) -> MathValue:
    if isinstance(expr, SequenceExpression):
        return SequenceValue(items=tuple(_ast_to_value(item) for item in expr.items))
    return ScalarValue(expression=expr)


def _simplify_sequence_ast(
    seq_expr: SequenceExpression,
    converter: SympyConverter,
    domain: SolutionDomain | None,
    simplify_fn: Callable[[sp.Basic, SolutionDomain | None], sp.Basic],
) -> tuple[SequenceExpression, bool]:
    complex_syms = domain is SolutionDomain.COMPLEX
    simplified_items: list[Expression] = []
    has_symbols = False
    for item in seq_expr.items:
        if isinstance(item, SequenceExpression):
            sub_seq, sub_sym = _simplify_sequence_ast(item, converter, domain, simplify_fn)
            simplified_items.append(sub_seq)
            has_symbols = has_symbols or sub_sym
        else:
            sym_val = converter.to_sympy(item, complex_symbols=complex_syms)
            if sym_val.free_symbols:
                has_symbols = True
            simp_sym = simplify_fn(sym_val, domain)
            simplified_items.append(converter.from_sympy(simp_sym))
    return SequenceExpression(items=tuple(simplified_items)), has_symbols


def _simplify_sym(expr: sp.Basic, domain: SolutionDomain | None) -> sp.Basic:
    return simplify_expression(expr, domain=domain)


def simplify_list_result(
    query: Query,
    seq_expr: SequenceExpression,
    converter: SympyConverter,
    domain: SolutionDomain | None = None,
) -> SolveResult:
    """Simplify a 1D list elementwise or route a homogeneous 2D list as a matrix."""
    limit_err = check_sequence_limits(seq_expr, query)
    if limit_err is not None:
        return limit_err

    if _is_homogeneous_2d(seq_expr):
        try:
            mat = converter.matrix_from_expression(seq_expr)
            simp_mat = sp.Matrix(
                [
                    [_simplify_sym(mat[r, c], domain) for c in range(mat.cols)]
                    for r in range(mat.rows)
                ]
            )
            after_ast = matrix_to_ast(simp_mat, converter)
            step = SolutionStep(
                rule="Simplify matrix entries",
                before=seq_expr,
                after=after_ast,
                explanation=(
                    "Recognize the homogeneous 2D list as a matrix and simplify each entry."
                ),
                explanation_parts=(
                    "Recognize the homogeneous 2D list as a matrix ",
                    InlineMath(expression=after_ast),
                    " and simplify each entry.",
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Every matrix entry was simplified exactly.",
                ),
            )
            return ExactResult(
                query=query,
                value=converter.to_value(simp_mat),
                steps=(step,),
            )
        except (BackendError, QueryError, TypeError, ValueError):
            pass

    simplified_seq, has_symbols = _simplify_sequence_ast(
        seq_expr, converter, domain, _simplify_sym
    )
    method = (
        VerificationMethod.SYMBOLIC_EQUIVALENCE
        if has_symbols
        else VerificationMethod.EXACT_ARITHMETIC
    )
    step = SolutionStep(
        rule="Simplify each list element",
        before=seq_expr,
        after=simplified_seq,
        explanation="Simplify every element of the list independently while preserving order.",
        explanation_parts=(
            "Simplify every element of ",
            InlineMath(expression=seq_expr),
            " to obtain ",
            InlineMath(expression=simplified_seq),
            ".",
        ),
        verification=Verification(
            method=method,
            detail="Each simplified element is mathematically equivalent to its input.",
        ),
    )
    return ExactResult(query=query, value=_ast_to_value(simplified_seq), steps=(step,))


def _extract_list_items(
    arguments: tuple[Expression, ...],
    query: Query,
    op_name: str,
) -> tuple[tuple[Expression, ...], UnsolvedResult | None]:
    if not arguments:
        return (), UnsolvedResult(
            query=query,
            reason=f"Operation '{op_name}' requires at least one argument.",
            reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
            steps=(),
        )
    if len(arguments) == 1 and isinstance(arguments[0], SequenceExpression):
        items = arguments[0].items
    elif any(isinstance(arg, SequenceExpression) for arg in arguments):
        return (), UnsolvedResult(
            query=query,
            reason=f"Operation '{op_name}' expects either a single list or scalar arguments.",
            reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
            steps=(),
        )
    else:
        items = arguments
    if len(items) > MAX_LIST_ITEMS:
        return (), UnsolvedResult(
            query=query,
            reason=(
                f"List contains {len(items)} items, exceeding the limit of {MAX_LIST_ITEMS}."
            ),
            reason_code=ReasonCode.LIMIT_EXCEEDED,
            steps=(),
        )
    if not items:
        return (), UnsolvedResult(
            query=query,
            reason=f"Operation '{op_name}' requires a non-empty list.",
            reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
            steps=(),
        )
    for item in items:
        if isinstance(item, SequenceExpression):
            return (), UnsolvedResult(
                query=query,
                reason=f"Operation '{op_name}' requires flat scalar elements, not nested lists.",
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
    return items, None


def _coerce_integers(
    items: tuple[Expression, ...],
    query: Query,
    op_name: str,
    converter: SympyConverter,
) -> tuple[list[int], UnsolvedResult | None]:
    if len(items) < _MIN_PAIR_COUNT:
        return [], UnsolvedResult(
            query=query,
            reason=f"Operation '{op_name}' requires at least 2 integer arguments.",
            reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
            steps=(),
        )
    ints: list[int] = []
    for item in items:
        try:
            sym = _simplify_sym(converter.to_sympy(item), None)
        except (BackendError, QueryError, TypeError, ValueError) as exc:
            return [], UnsolvedResult(
                query=query,
                reason=str(exc),
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        if not isinstance(sym, sp.Integer):
            return [], UnsolvedResult(
                query=query,
                reason=(
                    f"Operation '{op_name}' requires integer values, got "
                    f"{format_expression(item)}."
                ),
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        val = int(sym)
        if len(str(abs(val))) > MAX_INTEGER_DIGITS:
            return [], UnsolvedResult(
                query=query,
                reason=f"Integer argument exceeds {MAX_INTEGER_DIGITS} digits.",
                reason_code=ReasonCode.LIMIT_EXCEEDED,
                steps=(),
            )
        ints.append(val)
    return ints, None


def _eval_gcd_lcm(
    op_name: str,
    items: tuple[Expression, ...],
    query: Query,
    converter: SympyConverter,
) -> ListEvalOutcome:
    ints, err = _coerce_integers(items, query, op_name, converter)
    if err is not None:
        return ListEvalOutcome(error=err)
    is_gcd = op_name == "gcd"
    result_int = math.gcd(*ints) if is_gcd else math.lcm(*ints)
    if len(str(abs(result_int))) > MAX_INTEGER_DIGITS:
        return ListEvalOutcome(
            error=UnsolvedResult(
                query=query,
                reason=f"Result exceeds the {MAX_INTEGER_DIGITS}-digit integer limit.",
                reason_code=ReasonCode.LIMIT_EXCEEDED,
                steps=(),
            )
        )
    call_expr = FunctionCall(name=Identifier(op_name), arguments=items)
    result_ast = Number(value=Fraction(result_int))
    label = "greatest common divisor" if is_gcd else "least common multiple"
    if len(ints) == _MIN_PAIR_COUNT:
        step = SolutionStep(
            rule=f"Compute the {label}",
            before=call_expr,
            after=result_ast,
            explanation=f"Compute the {label} of {ints[0]} and {ints[1]} to get {result_int}.",
            explanation_parts=(
                f"Compute the {label} ",
                InlineMath(expression=call_expr),
                " = ",
                InlineMath(expression=result_ast),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"{op_name}({ints[0]}, {ints[1]}) = {result_int}.",
            ),
        )
        return ListEvalOutcome(
            value=ScalarValue(expression=result_ast),
            ast_value=result_ast,
            steps=(step,),
        )

    running = ints[0]
    steps: list[SolutionStep] = []
    current_expr: Expression = call_expr
    for nxt in ints[1:]:
        prev = running
        running = math.gcd(prev, nxt) if is_gcd else math.lcm(prev, nxt)
        pair_call = FunctionCall(
            name=Identifier(op_name),
            arguments=(Number(value=Fraction(prev)), Number(value=Fraction(nxt))),
        )
        step_ast = Number(value=Fraction(running))
        steps.append(
            SolutionStep(
                rule=f"Fold pairwise {op_name}",
                before=pair_call,
                after=step_ast,
                explanation=f"Combine {op_name}({prev}, {nxt}) = {running}.",
                explanation_parts=(
                    "Combine ",
                    InlineMath(expression=pair_call),
                    " = ",
                    InlineMath(expression=step_ast),
                    ".",
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"Verified pairwise {op_name}({prev}, {nxt}) = {running}.",
                ),
            )
        )
        current_expr = step_ast
    return ListEvalOutcome(
        value=ScalarValue(expression=current_expr),
        ast_value=current_expr,
        steps=tuple(steps),
    )


def _eval_sum_or_mean(
    op_name: str,
    items: tuple[Expression, ...],
    query: Query,
    converter: SympyConverter,
    domain: SolutionDomain | None,
) -> ListEvalOutcome:
    complex_syms = domain is SolutionDomain.COMPLEX
    try:
        sym_items = [
            _simplify_sym(converter.to_sympy(item, complex_symbols=complex_syms), domain)
            for item in items
        ]
    except (BackendError, QueryError, TypeError, ValueError) as exc:
        return ListEvalOutcome(
            error=UnsolvedResult(
                query=query,
                reason=str(exc),
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        )
    has_symbols = any(bool(sym.free_symbols) for sym in sym_items)
    method = (
        VerificationMethod.SYMBOLIC_EQUIVALENCE
        if has_symbols
        else VerificationMethod.EXACT_ARITHMETIC
    )
    sum_expr_ast: Expression = items[0]
    for item in items[1:]:
        sum_expr_ast = BinaryExpression(operator=BinaryOperator.ADD, left=sum_expr_ast, right=item)

    total_sym = _simplify_sym(sp.Add(*sym_items), domain)
    total_ast = converter.from_sympy(total_sym)
    sum_step = SolutionStep(
        rule="Sum the list elements",
        before=SequenceExpression(items=items),
        after=total_ast,
        explanation="Add all elements of the list together.",
        explanation_parts=(
            "Add the ",
            f"{len(items)} element(s): ",
            InlineMath(expression=sum_expr_ast),
            " = ",
            InlineMath(expression=total_ast),
            ".",
        ),
        verification=Verification(
            method=method,
            detail="Summation of all elements verified.",
        ),
    )
    if op_name in {"sum_list", "sum"}:
        return ListEvalOutcome(
            value=ScalarValue(expression=total_ast),
            ast_value=total_ast,
            steps=(sum_step,),
        )

    count_ast = Number(value=Fraction(len(items)))
    quot_ast = BinaryExpression(operator=BinaryOperator.DIVIDE, left=total_ast, right=count_ast)
    mean_sym = _simplify_sym(total_sym / sp.Integer(len(items)), domain)
    mean_ast = converter.from_sympy(mean_sym)
    mean_step = SolutionStep(
        rule="Divide by the element count",
        before=quot_ast,
        after=mean_ast,
        explanation=f"Divide the sum by {len(items)} to find the arithmetic mean.",
        explanation_parts=(
            "Divide by ",
            InlineMath(expression=count_ast),
            ": ",
            InlineMath(expression=quot_ast),
            " = ",
            InlineMath(expression=mean_ast),
            ".",
        ),
        verification=Verification(
            method=method,
            detail=f"Mean equals sum divided by {len(items)}.",
        ),
    )
    return ListEvalOutcome(
        value=ScalarValue(expression=mean_ast),
        ast_value=mean_ast,
        steps=(sum_step, mean_step),
    )


def _compare_real(left: sp.Basic, right: sp.Basic) -> int:
    if expressions_equivalent(left, right):
        return 0
    diff = sp.simplify(left - right)
    if diff.is_negative is True:
        return -1
    if diff.is_positive is True:
        return 1
    approx = sp.N(diff, 60)
    if approx.is_real is False:
        raise ValueError(_NON_REAL_MSG)
    val = float(str(approx))
    if val < 0:
        return -1
    if val > 0:
        return 1
    return 0


def _coerce_real_items(
    items: tuple[Expression, ...],
    query: Query,
    op_name: str,
    converter: SympyConverter,
) -> tuple[list[sp.Basic], UnsolvedResult | None]:
    sym_items: list[sp.Basic] = []
    for item in items:
        try:
            sym = _simplify_sym(converter.to_sympy(item), None)
        except (BackendError, QueryError, TypeError, ValueError) as exc:
            return [], UnsolvedResult(
                query=query,
                reason=str(exc),
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        if sym.free_symbols or sym.is_real is False or sym.has(sp.I, sp.zoo, sp.nan, sp.oo, -sp.oo):
            return [], UnsolvedResult(
                query=query,
                reason=f"Operation '{op_name}' requires finite real numeric values.",
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        approx = sp.N(sym, 40)
        if approx.is_real is False:
            return [], UnsolvedResult(
                query=query,
                reason=f"Operation '{op_name}' requires finite real numeric values.",
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        sym_items.append(sym)
    return sym_items, None


def _sort_real_items(sym_items: list[sp.Basic]) -> list[sp.Basic]:
    ordered: list[sp.Basic] = []
    for item in sym_items:
        inserted = False
        for idx, existing in enumerate(ordered):
            if _compare_real(item, existing) < 0:
                ordered.insert(idx, item)
                inserted = True
                break
        if not inserted:
            ordered.append(item)
    return ordered


def _eval_min_max(
    op_name: str,
    items: tuple[Expression, ...],
    query: Query,
    converter: SympyConverter,
) -> ListEvalOutcome:
    sym_items, err = _coerce_real_items(items, query, op_name, converter)
    if err is not None:
        return ListEvalOutcome(error=err)
    best = sym_items[0]
    want_min = op_name == "min"
    for cand in sym_items[1:]:
        cmp = _compare_real(cand, best)
        if (want_min and cmp < 0) or (not want_min and cmp > 0):
            best = cand
    list_ast = SequenceExpression(items=tuple(converter.from_sympy(s) for s in sym_items))
    best_ast = converter.from_sympy(best)
    kind = "minimum" if want_min else "maximum"
    step = SolutionStep(
        rule=f"Select the {kind} value",
        before=FunctionCall(name=Identifier(op_name), arguments=(list_ast,)),
        after=best_ast,
        explanation=f"Compare the {len(sym_items)} real values and select the {kind}.",
        explanation_parts=(
            "Compare the values in ",
            InlineMath(expression=list_ast),
            f"; the {kind} is ",
            InlineMath(expression=best_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Verified exact {kind} among all {len(sym_items)} items.",
        ),
    )
    return ListEvalOutcome(
        value=ScalarValue(expression=best_ast),
        ast_value=best_ast,
        steps=(step,),
    )


def _eval_median(
    items: tuple[Expression, ...],
    query: Query,
    converter: SympyConverter,
) -> ListEvalOutcome:
    sym_items, err = _coerce_real_items(items, query, "median", converter)
    if err is not None:
        return ListEvalOutcome(error=err)
    ordered = _sort_real_items(sym_items)
    unsorted_ast = SequenceExpression(items=tuple(converter.from_sympy(s) for s in sym_items))
    sorted_ast = SequenceExpression(items=tuple(converter.from_sympy(s) for s in ordered))
    sort_step = SolutionStep(
        rule="Sort the values in ascending order",
        before=unsorted_ast,
        after=sorted_ast,
        explanation="Order the list from least to greatest before locating the center.",
        explanation_parts=(
            "Sort ",
            InlineMath(expression=unsorted_ast),
            " as ",
            InlineMath(expression=sorted_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Values sorted in ascending order.",
        ),
    )
    n = len(ordered)
    if n % _MIN_PAIR_COUNT == 1:
        mid_sym = ordered[n // _MIN_PAIR_COUNT]
        mid_ast = converter.from_sympy(mid_sym)
        pick_step = SolutionStep(
            rule="Select the middle value",
            before=sorted_ast,
            after=mid_ast,
            explanation=f"Since the list has an odd count ({n}), take the middle element.",
            explanation_parts=(
                f"With {n} ordered values, the middle element is ",
                InlineMath(expression=mid_ast),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Selected element at index {n // _MIN_PAIR_COUNT}.",
            ),
        )
        return ListEvalOutcome(
            value=ScalarValue(expression=mid_ast),
            ast_value=mid_ast,
            steps=(sort_step, pick_step),
        )

    left_mid = ordered[n // _MIN_PAIR_COUNT - 1]
    right_mid = ordered[n // _MIN_PAIR_COUNT]
    left_ast = converter.from_sympy(left_mid)
    right_ast = converter.from_sympy(right_mid)
    avg_expr = BinaryExpression(
        operator=BinaryOperator.DIVIDE,
        left=BinaryExpression(operator=BinaryOperator.ADD, left=left_ast, right=right_ast),
        right=Number(value=Fraction(2)),
    )
    med_sym = _simplify_sym((left_mid + right_mid) / sp.Integer(_MIN_PAIR_COUNT), None)
    med_ast = converter.from_sympy(med_sym)
    avg_step = SolutionStep(
        rule="Average the two middle values",
        before=avg_expr,
        after=med_ast,
        explanation=(
            f"Since the list has an even count ({n}), average the two middle values."
        ),
        explanation_parts=(
            f"With {n} ordered values, average the two middle entries: ",
            InlineMath(expression=avg_expr),
            " = ",
            InlineMath(expression=med_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Median computed as the midpoint of the two middle values.",
        ),
    )
    return ListEvalOutcome(
        value=ScalarValue(expression=med_ast),
        ast_value=med_ast,
        steps=(sort_step, avg_step),
    )


def _eval_mode(
    items: tuple[Expression, ...],
    query: Query,
    converter: SympyConverter,
    domain: SolutionDomain | None,
) -> ListEvalOutcome:
    complex_syms = domain is SolutionDomain.COMPLEX
    try:
        sym_items = [
            _simplify_sym(converter.to_sympy(item, complex_symbols=complex_syms), domain)
            for item in items
        ]
    except (BackendError, QueryError, TypeError, ValueError) as exc:
        return ListEvalOutcome(
            error=UnsolvedResult(
                query=query,
                reason=str(exc),
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        )
    buckets: list[tuple[sp.Basic, int]] = []
    for sym in sym_items:
        matched = False
        for idx, (rep, count) in enumerate(buckets):
            if expressions_equivalent(sym, rep):
                buckets[idx] = (rep, count + 1)
                matched = True
                break
        if not matched:
            buckets.append((sym, 1))

    max_count = max(count for _, count in buckets)
    mode_syms = [rep for rep, count in buckets if count == max_count]
    list_ast = SequenceExpression(items=tuple(converter.from_sympy(s) for s in sym_items))
    mode_asts = tuple(converter.from_sympy(m) for m in mode_syms)
    if len(mode_asts) == 1:
        after_ast: Expression = mode_asts[0]
        result_val: MathValue = ScalarValue(expression=mode_asts[0])
    else:
        after_ast = SequenceExpression(items=mode_asts)
        result_val = SequenceValue(items=tuple(ScalarValue(expression=m) for m in mode_asts))

    step = SolutionStep(
        rule="Select the most frequent value(s)",
        before=list_ast,
        after=after_ast,
        explanation=(
            f"Count occurrences of each distinct value; the maximum frequency is {max_count}."
        ),
        explanation_parts=(
            "In ",
            InlineMath(expression=list_ast),
            f", the highest frequency is {max_count}, giving ",
            InlineMath(expression=after_ast),
            ".",
        ),
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Mode(s) verified with maximum frequency {max_count}.",
        ),
    )
    return ListEvalOutcome(
        value=result_val,
        ast_value=after_ast if len(mode_asts) == 1 else None,
        steps=(step,),
    )


def evaluate_list_function(
    op_name: str,
    arguments: tuple[Expression, ...],
    query: Query,
    converter: SympyConverter,
    domain: SolutionDomain | None = None,
) -> ListEvalOutcome:
    """Evaluate a list or multi-argument aggregate function with classroom steps."""
    items, err = _extract_list_items(arguments, query, op_name)
    if err is not None:
        return ListEvalOutcome(error=err)
    dispatch = {
        "gcd": lambda: _eval_gcd_lcm("gcd", items, query, converter),
        "lcm": lambda: _eval_gcd_lcm("lcm", items, query, converter),
        "mean": lambda: _eval_sum_or_mean("mean", items, query, converter, domain),
        "sum_list": lambda: _eval_sum_or_mean("sum_list", items, query, converter, domain),
        "sum": lambda: _eval_sum_or_mean("sum", items, query, converter, domain),
        "min": lambda: _eval_min_max("min", items, query, converter),
        "max": lambda: _eval_min_max("max", items, query, converter),
        "median": lambda: _eval_median(items, query, converter),
        "mode": lambda: _eval_mode(items, query, converter, domain),
    }
    handler = dispatch.get(op_name)
    if handler is None:
        return ListEvalOutcome(
            error=UnsolvedResult(
                query=query,
                reason=f"Unsupported list operation '{op_name}'.",
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        )
    return handler()


def evaluate_list_function_result(
    query: Query,
    converter: SympyConverter,
    domain: SolutionDomain | None = None,
) -> SolveResult:
    """Evaluate a top-level list-function Query into a SolveResult."""
    op_name = query.operation.value
    outcome = evaluate_list_function(op_name, query.arguments, query, converter, domain)
    if outcome.error is not None:
        return outcome.error
    if outcome.value is None:
        return UnsolvedResult(
            query=query,
            reason=f"Operation '{op_name}' produced no value.",
            reason_code=ReasonCode.INCONCLUSIVE,
            steps=outcome.steps,
        )
    return ExactResult(query=query, value=outcome.value, steps=outcome.steps)


def _has_non_int_gcd_lcm_args(query: Query) -> bool:
    if len(query.arguments) != _MIN_PAIR_COUNT or any(
        isinstance(arg, SequenceExpression) for arg in query.arguments
    ):
        return True
    converter = SympyConverter()
    for arg in query.arguments:
        try:
            sym = _simplify_sym(converter.to_sympy(arg), None)
        except (BackendError, QueryError, TypeError, ValueError):
            return True
        if not isinstance(sym, sp.Integer):
            return True
    return False


def is_list_query(query: Query) -> bool:
    """Return True if query targets a list simplification or list/aggregate operation."""
    op = query.operation
    list_ops = {
        Operation.MEAN,
        Operation.MEDIAN,
        Operation.MODE,
        Operation.MIN,
        Operation.MAX,
        Operation.SUM_LIST,
    }
    if op is Operation.SIMPLIFY and len(query.arguments) == 1:
        return isinstance(query.arguments[0], SequenceExpression)
    if op in list_ops:
        return True
    if op in {Operation.GCD, Operation.LCM}:
        return _has_non_int_gcd_lcm_args(query)
    if op is Operation.SUM and len(query.arguments) == 1:
        return isinstance(query.arguments[0], SequenceExpression)
    return False


def _expand_function_call(
    expr: FunctionCall,
    query: Query,
    converter: SympyConverter,
    domain: SolutionDomain | None,
) -> tuple[Expression, tuple[SolutionStep, ...], SolveResult | None]:
    name = str(expr.name)
    new_args: list[Expression] = []
    steps: list[SolutionStep] = []
    for arg in expr.arguments:
        rewritten, arg_steps, err = expand_list_calls_in_expression(arg, query, converter, domain)
        if err is not None:
            return expr, (), err
        new_args.append(rewritten)
        steps.extend(arg_steps)

    updated = FunctionCall(name=expr.name, arguments=tuple(new_args))
    is_single_list_sum = (
        name == "sum"
        and len(updated.arguments) == 1
        and isinstance(updated.arguments[0], SequenceExpression)
    )
    if name in LIST_FUNCTION_NAMES or is_single_list_sum:
        outcome = evaluate_list_function(name, updated.arguments, query, converter, domain)
        if outcome.error is not None or outcome.ast_value is None:
            err_res = outcome.error or UnsolvedResult(
                query=query,
                reason=f"Embedded '{name}' returned a multi-valued list result.",
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
            return expr, (), err_res
        steps.extend(outcome.steps)
        return outcome.ast_value, tuple(steps), None

    if name == "sequence_next":
        target = updated.arguments[0] if len(updated.arguments) == 1 else updated
        seq_res = sequence_next_steps(target, query=query)
        if isinstance(seq_res, ExactResult) and isinstance(seq_res.value, ScalarValue):
            steps.extend(seq_res.steps)
            return seq_res.value.expression, tuple(steps), None
        return expr, (), seq_res

    return updated, tuple(steps), None


def _expand_sequence_expr(
    expr: SequenceExpression,
    query: Query,
    converter: SympyConverter,
    domain: SolutionDomain | None,
) -> tuple[Expression, tuple[SolutionStep, ...], SolveResult | None]:
    new_items: list[Expression] = []
    steps: list[SolutionStep] = []
    for item in expr.items:
        rewritten, item_steps, err = expand_list_calls_in_expression(item, query, converter, domain)
        if err is not None:
            return expr, (), err
        new_items.append(rewritten)
        steps.extend(item_steps)
    return SequenceExpression(items=tuple(new_items)), tuple(steps), None


def _expand_binary_or_relation(
    expr: BinaryExpression | Relation,
    query: Query,
    converter: SympyConverter,
    domain: SolutionDomain | None,
) -> tuple[Expression, tuple[SolutionStep, ...], SolveResult | None]:
    left, l_steps, l_err = expand_list_calls_in_expression(expr.left, query, converter, domain)
    if l_err is not None:
        return expr, (), l_err
    right, r_steps, r_err = expand_list_calls_in_expression(expr.right, query, converter, domain)
    if r_err is not None:
        return expr, (), r_err
    rebuilt: Expression = (
        BinaryExpression(operator=expr.operator, left=left, right=right)
        if isinstance(expr, BinaryExpression)
        else Relation(operator=expr.operator, left=left, right=right)
    )
    return rebuilt, (*l_steps, *r_steps), None


def expand_list_calls_in_expression(
    expr: Expression,
    query: Query,
    converter: SympyConverter,
    domain: SolutionDomain | None = None,
) -> tuple[Expression, tuple[SolutionStep, ...], SolveResult | None]:
    """Recursively evaluate embedded list/sequence function calls inside an expression."""
    if isinstance(expr, FunctionCall):
        return _expand_function_call(expr, query, converter, domain)
    if isinstance(expr, SequenceExpression):
        return _expand_sequence_expr(expr, query, converter, domain)
    if isinstance(expr, UnaryExpression):
        sub, sub_steps, err = expand_list_calls_in_expression(
            expr.operand, query, converter, domain
        )
        out: Expression = UnaryExpression(operator=expr.operator, operand=sub)
        return (expr, (), err) if err is not None else (out, sub_steps, None)
    if isinstance(expr, (BinaryExpression, Relation)):
        return _expand_binary_or_relation(expr, query, converter, domain)
    return expr, (), None


def has_embedded_list_or_sequence_call(expr: Expression) -> bool:
    """Return True if an expression tree contains a list/sequence aggregate call."""
    if isinstance(expr, FunctionCall):
        name = str(expr.name)
        is_list_sum = (
            name == "sum"
            and len(expr.arguments) == 1
            and isinstance(expr.arguments[0], SequenceExpression)
        )
        if name in LIST_FUNCTION_NAMES or name == "sequence_next" or is_list_sum:
            return True
    return any(has_embedded_list_or_sequence_call(child) for child in _children_of(expr))


def prepend_steps_to_result(
    res: SolveResult,
    query: Query,
    prefix_steps: tuple[SolutionStep, ...],
) -> SolveResult:
    """Attach prefix derivation steps and outer query to a SolveResult."""
    if isinstance(res, ExactResult):
        out: SolveResult = ExactResult(
            query=query,
            value=res.value,
            steps=(*prefix_steps, *res.steps),
            alternative_methods=res.alternative_methods,
            solution_set=res.solution_set,
            scenes=res.scenes,
        )
    elif isinstance(res, UndefinedResult):
        out = UndefinedResult(
            query=query,
            reason=res.reason,
            steps=(*prefix_steps, *res.steps),
            reason_code=res.reason_code,
            row_index=res.row_index,
        )
    elif isinstance(res, UnsolvedResult):
        out = UnsolvedResult(
            query=query,
            reason=res.reason,
            steps=(*prefix_steps, *res.steps),
            reason_code=res.reason_code,
            row_index=res.row_index,
        )
    elif isinstance(res, NumericResult):
        out = NumericResult(
            query=query,
            value=res.value,
            steps=(*prefix_steps, *res.steps),
            method=res.method,
            residuals=res.residuals,
        )
    elif isinstance(res, DivergentResult):
        out = DivergentResult(
            query=query,
            kind=res.kind,
            reason=res.reason,
            steps=(*prefix_steps, *res.steps),
        )
    else:
        out = SingularMatrixResult(
            query=query,
            reason=res.reason,
            steps=(*prefix_steps, *res.steps),
            determinant=res.determinant,
            rank=res.rank,
            size=res.size,
        )
    return out
