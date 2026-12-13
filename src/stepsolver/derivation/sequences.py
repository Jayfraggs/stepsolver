"""Sequences, recurrences, sigma closed forms, telescoping sums, and sequence limits."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction
from itertools import pairwise
from typing import TYPE_CHECKING, cast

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
    RelationOperator,
    SequenceExpression,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.derivation.vectors import ScalarInput, coerce_scalar
from stepsolver.errors import BackendError, QueryError
from stepsolver.parser import parse_expression
from stepsolver.results import (
    DivergenceKind,
    DivergentResult,
    ExactResult,
    InlineMath,
    MappingEntry,
    MappingValue,
    MathValue,
    ReasonCode,
    ScalarValue,
    SequenceValue,
    SolutionDomain,
    SolutionStep,
    SolveOptions,
    SolveResult,
    StepNote,
    UnsolvedResult,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter
from stepsolver.sympy_equivalence import expressions_equivalent

if TYPE_CHECKING:
    from collections.abc import Callable

    from stepsolver.solver import Solver

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)
_TWO = sp.Integer(2)
_THREE = sp.Integer(3)
_FOUR = sp.Integer(4)
_MIN_TERMS = 2
_MIN_RECURRENCE_TERMS = 4
_N_TWO = 2
_N_THREE = 3
_CONCRETE_CHECK_LIMIT = 2000


def _is_zero(value: sp.Basic) -> bool:
    return sp.simplify(value) == _ZERO


def _step(
    *,
    rule: str,
    before: Expression,
    after: Expression,
    explanation: str,
    method: VerificationMethod,
    detail: str,
    notes: tuple[StepNote, ...] = (),
) -> SolutionStep:
    return SolutionStep(
        rule=rule,
        before=before,
        after=after,
        explanation=explanation,
        verification=Verification(method=method, detail=detail),
        notes=notes,
    )


def _dummy_query(source: str, *args: Expression) -> Query:
    return Query(operation=Operation.SIMPLIFY, arguments=args, source=source)


def _mapping(pairs: Sequence[tuple[str, MathValue]]) -> MappingValue:
    return MappingValue(
        entries=tuple(MappingEntry(key=Symbol(name=Identifier(k)), value=v) for k, v in pairs)
    )


def _scalar_val(expr: sp.Basic, converter: SympyConverter) -> ScalarValue:
    return ScalarValue(expression=converter.from_sympy(sp.simplify(expr)))


def _parse_expr(raw: str | Expression, converter: SympyConverter) -> tuple[Expression, sp.Basic]:
    ast_expr = parse_expression(raw) if isinstance(raw, str) else raw
    return ast_expr, converter.to_sympy(ast_expr)


def _replace_var(expr: sp.Basic, var_name: str, target: sp.Symbol) -> sp.Basic:
    return expr.xreplace({sp.Symbol(var_name, real=True): target, sp.Symbol(var_name): target})


def identify_sequence_steps(
    terms_in: Sequence[ScalarInput],
    *,
    var: str = "n",
    start_index: int = 1,
) -> SolveResult:
    """Identify arithmetic, geometric, simple 2-term recurrence, or neither from listed terms."""
    converter = SympyConverter()
    query = _dummy_query("identify_sequence")
    if len(terms_in) < _MIN_TERMS:
        return UnsolvedResult(
            query=query,
            reason="Sequence identification requires at least 2 listed terms.",
            reason_code="invalid_arity",
            steps=(),
        )
    terms = [coerce_scalar(t, converter) for t in terms_in]
    terms_ast = SequenceExpression(items=tuple(converter.from_sympy(t) for t in terms))
    n_sym = sp.Symbol(var, real=True)

    diffs = [sp.simplify(terms[i + 1] - terms[i]) for i in range(len(terms) - 1)]
    if all(_is_zero(d - diffs[0]) for d in diffs[1:]):
        d = diffs[0]
        a1 = terms[0]
        explicit = sp.simplify(a1 + (n_sym - sp.Integer(start_index)) * d)
        next_term = sp.simplify(terms[-1] + d)
        rec_rel = Relation(
            operator=RelationOperator.EQUAL,
            left=FunctionCall(name=Identifier("a"), arguments=(Symbol(name=Identifier(var)),)),
            right=BinaryExpression(
                operator=BinaryOperator.ADD,
                left=FunctionCall(
                    name=Identifier("a"),
                    arguments=(
                        BinaryExpression(
                            operator=BinaryOperator.SUBTRACT,
                            left=Symbol(name=Identifier(var)),
                            right=Number(value=Fraction(1)),
                        ),
                    ),
                ),
                right=converter.from_sympy(d),
            ),
        )
        step = _step(
            rule="sequence.identify_arithmetic",
            before=terms_ast,
            after=converter.from_sympy(explicit),
            explanation="Successive differences are constant, so the sequence is arithmetic with common difference d.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Constant common difference d = {d}.",
            notes=(StepNote(label="Common difference d", expression=converter.from_sympy(d)),),
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("kind", ScalarValue(expression=Symbol(name=Identifier("arithmetic")))),
                    ("common_difference", _scalar_val(d, converter)),
                    ("explicit", _scalar_val(explicit, converter)),
                    ("recursive", ScalarValue(expression=rec_rel)),
                    ("next_term", _scalar_val(next_term, converter)),
                ]
            ),
            steps=(step,),
        )

    if not any(_is_zero(t) for t in terms[:-1]):
        ratios = [sp.simplify(terms[i + 1] / terms[i]) for i in range(len(terms) - 1)]
        if all(_is_zero(r - ratios[0]) for r in ratios[1:]):
            r = ratios[0]
            a1 = terms[0]
            explicit = sp.simplify(a1 * sp.Pow(r, n_sym - sp.Integer(start_index)))
            next_term = sp.simplify(terms[-1] * r)
            rec_rel = Relation(
                operator=RelationOperator.EQUAL,
                left=FunctionCall(name=Identifier("a"), arguments=(Symbol(name=Identifier(var)),)),
                right=BinaryExpression(
                    operator=BinaryOperator.MULTIPLY,
                    left=converter.from_sympy(r),
                    right=FunctionCall(
                        name=Identifier("a"),
                        arguments=(
                            BinaryExpression(
                                operator=BinaryOperator.SUBTRACT,
                                left=Symbol(name=Identifier(var)),
                                right=Number(value=Fraction(1)),
                            ),
                        ),
                    ),
                ),
            )
            step = _step(
                rule="sequence.identify_geometric",
                before=terms_ast,
                after=converter.from_sympy(explicit),
                explanation="Consecutive term ratios are constant, so the sequence is geometric with ratio r.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Constant ratio r = {r}.",
                notes=(StepNote(label="Common ratio r", expression=converter.from_sympy(r)),),
            )
            return ExactResult(
                query=query,
                value=_mapping(
                    [
                        ("kind", ScalarValue(expression=Symbol(name=Identifier("geometric")))),
                        ("common_ratio", _scalar_val(r, converter)),
                        ("explicit", _scalar_val(explicit, converter)),
                        ("recursive", ScalarValue(expression=rec_rel)),
                        ("next_term", _scalar_val(next_term, converter)),
                    ]
                ),
                steps=(step,),
            )

    # Try homogeneous 2nd-order linear recurrence a_n = p*a_{n-1} + q*a_{n-2}
    if len(terms) >= _MIN_RECURRENCE_TERMS:
        mat = sp.Matrix([[terms[1], terms[0]], [terms[2], terms[1]]])
        if not _is_zero(mat.det()):
            rhs_vec = sp.Matrix([[terms[2]], [terms[3]]])
            sol = sp.Matrix([[sp.simplify(x)] for x in cast("sp.Matrix", mat.inv()) * rhs_vec])
            p_c, q_c = sol[0, 0], sol[1, 0]
            if all(
                _is_zero(terms[i] - (p_c * terms[i - 1] + q_c * terms[i - 2]))
                for i in range(2, len(terms))
            ):
                next_t = sp.simplify(p_c * terms[-1] + q_c * terms[-2])
                step = _step(
                    rule="sequence.identify_recurrence",
                    before=terms_ast,
                    after=SequenceExpression(
                        items=(converter.from_sympy(p_c), converter.from_sympy(q_c))
                    ),
                    explanation="Matched a constant-coefficient 2-step recurrence a_n = c1*a_{n-1} + c2*a_{n-2}.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"Recurrence coefficients c1={p_c}, c2={q_c} hold for all listed terms.",
                )
                return ExactResult(
                    query=query,
                    value=_mapping(
                        [
                            (
                                "kind",
                                ScalarValue(
                                    expression=Symbol(name=Identifier("linear_recurrence"))
                                ),
                            ),
                            (
                                "coefficients",
                                SequenceValue(
                                    items=(
                                        _scalar_val(p_c, converter),
                                        _scalar_val(q_c, converter),
                                    )
                                ),
                            ),
                            ("next_term", _scalar_val(next_t, converter)),
                        ]
                    ),
                    steps=(step,),
                )

    step = _step(
        rule="sequence.identify_neither",
        before=terms_ast,
        after=Symbol(name=Identifier("neither")),
        explanation="Differences and consecutive ratios are not constant, so the sequence is neither arithmetic nor geometric.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"First differences: {diffs}.",
    )
    return ExactResult(
        query=query,
        value=_mapping([("kind", ScalarValue(expression=Symbol(name=Identifier("neither"))))]),
        steps=(step,),
    )


def sequence_explicit_to_recursive_steps(
    formula: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SolveResult:
    """Convert an explicit sequence formula a_n to a base case and recursive relation."""
    converter = SympyConverter()
    expr_ast, sym_expr = _parse_expr(formula, converter)
    n_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_expr, var, n_sym)
    query = _dummy_query("sequence_explicit_to_recursive", expr_ast)

    a0 = sp.simplify(sym_expr.xreplace({n_sym: sp.Integer(start_index)}))
    prev = sp.simplify(sym_expr.xreplace({n_sym: n_sym - _ONE}))
    diff = sp.simplify(sym_expr - prev)
    if not diff.has(n_sym):
        step = _step(
            rule="sequence.explicit_to_recursive_arithmetic",
            before=expr_ast,
            after=converter.from_sympy(diff),
            explanation="Evaluate a_{n} - a_{n-1}, which simplifies to a constant d, yielding a_n = a_{n-1} + d.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"a_{start_index} = {a0}, common difference d = {diff}.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("kind", ScalarValue(expression=Symbol(name=Identifier("arithmetic")))),
                    ("initial_value", _scalar_val(a0, converter)),
                    ("difference", _scalar_val(diff, converter)),
                ]
            ),
            steps=(step,),
        )
    if not _is_zero(prev):
        ratio = sp.simplify(sym_expr / prev)
        if not ratio.has(n_sym):
            step = _step(
                rule="sequence.explicit_to_recursive_geometric",
                before=expr_ast,
                after=converter.from_sympy(ratio),
                explanation="Evaluate a_n / a_{n-1}, which is constant r, yielding a_n = r * a_{n-1}.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"a_{start_index} = {a0}, common ratio r = {ratio}.",
            )
            return ExactResult(
                query=query,
                value=_mapping(
                    [
                        ("kind", ScalarValue(expression=Symbol(name=Identifier("geometric")))),
                        ("initial_value", _scalar_val(a0, converter)),
                        ("ratio", _scalar_val(ratio, converter)),
                    ]
                ),
                steps=(step,),
            )

    step = _step(
        rule="sequence.explicit_to_recursive_general",
        before=expr_ast,
        after=converter.from_sympy(diff),
        explanation="Express the step difference a_n = a_{n-1} + (f(n) - f(n-1)) with the starting value.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"a_{start_index} = {a0}.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("kind", ScalarValue(expression=Symbol(name=Identifier("general")))),
                ("initial_value", _scalar_val(a0, converter)),
                ("step_difference", _scalar_val(diff, converter)),
            ]
        ),
        steps=(step,),
    )


def sequence_nth_term_steps(
    *,
    kind: str,
    first_term: ScalarInput,
    step_param: ScalarInput,
    n: ScalarInput,
    start_index: int = 1,
) -> SolveResult:
    """Compute exact n-th term for arithmetic (d) or geometric (r) sequences."""
    converter = SympyConverter()
    a1 = coerce_scalar(first_term, converter)
    p = coerce_scalar(step_param, converter)
    n_v = coerce_scalar(n, converter)
    query = _dummy_query("sequence_nth_term")
    k_norm = kind.lower().strip()
    offset = sp.simplify(n_v - sp.Integer(start_index))
    if k_norm == "arithmetic":
        val = sp.simplify(a1 + offset * p)
        rule, exp = "sequence.nth_arithmetic", "Use a_n = a_1 + (n - 1)*d."
    elif k_norm == "geometric":
        val = sp.simplify(a1 * sp.Pow(p, offset))
        rule, exp = "sequence.nth_geometric", "Use a_n = a_1 * r^(n - 1)."
    else:
        return UnsolvedResult(
            query=query,
            reason=f"Unsupported sequence type {kind!r}; expected 'arithmetic' or 'geometric'.",
            reason_code="unsupported_sequence",
            steps=(),
        )
    step = _step(
        rule=rule,
        before=converter.from_sympy(n_v),
        after=converter.from_sympy(val),
        explanation=exp,
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Evaluated term at index {n_v}.",
    )
    return ExactResult(query=query, value=_scalar_val(val, converter), steps=(step,))


def arithmetic_sum_steps(
    first_term: ScalarInput, diff: ScalarInput, n_in: ScalarInput
) -> SolveResult:
    """Compute sum S_n = (n / 2) * (2*a1 + (n - 1)*d) of first n arithmetic terms."""
    converter = SympyConverter()
    a1 = coerce_scalar(first_term, converter)
    d = coerce_scalar(diff, converter)
    n = coerce_scalar(n_in, converter)
    query = _dummy_query("arithmetic_sum")
    nf = sp.N(n) if n.is_number else None
    if nf is not None and (not n.is_integer or nf <= 0):
        return UnsolvedResult(
            query=query,
            reason="Number of terms n must be a positive integer.",
            reason_code="invalid_index",
            steps=(),
        )
    an = sp.simplify(a1 + (n - _ONE) * d)
    sn = sp.simplify(n * (a1 + an) / _TWO)
    step = _step(
        rule="sequence.arithmetic_partial_sum",
        before=SequenceExpression(
            items=(converter.from_sympy(a1), converter.from_sympy(d), converter.from_sympy(n))
        ),
        after=converter.from_sympy(sn),
        explanation="Apply S_n = (n/2) * (2*a_1 + (n - 1)*d) = (n/2) * (a_1 + a_n).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Last term a_n = {an}, S_n = {sn}.",
    )
    return ExactResult(query=query, value=_scalar_val(sn, converter), steps=(step,))


def geometric_sum_steps(
    first_term: ScalarInput, ratio: ScalarInput, n_in: ScalarInput
) -> SolveResult:
    """Compute finite sum S_n of first n terms of a geometric sequence."""
    converter = SympyConverter()
    a1 = coerce_scalar(first_term, converter)
    r = coerce_scalar(ratio, converter)
    n = coerce_scalar(n_in, converter)
    query = _dummy_query("geometric_sum")
    if n.is_number and (not n.is_integer or sp.N(n) <= 0):
        return UnsolvedResult(
            query=query,
            reason="Number of terms n must be a positive integer.",
            reason_code="invalid_index",
            steps=(),
        )
    if _is_zero(r - _ONE):
        sn = sp.simplify(n * a1)
        exp = "Since r = 1, every term equals a_1, so S_n = n * a_1."
    else:
        sn = sp.simplify(a1 * (_ONE - sp.Pow(r, n)) / (_ONE - r))
        exp = "Apply S_n = a_1 * (1 - r^n) / (1 - r)."
    step = _step(
        rule="sequence.geometric_partial_sum",
        before=SequenceExpression(
            items=(converter.from_sympy(a1), converter.from_sympy(r), converter.from_sympy(n))
        ),
        after=converter.from_sympy(sn),
        explanation=exp,
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"S_n = {sn}.",
    )
    return ExactResult(query=query, value=_scalar_val(sn, converter), steps=(step,))


def infinite_geometric_series_steps(first_term: ScalarInput, ratio: ScalarInput) -> SolveResult:
    """Evaluate infinite geometric series sum a1 * r^k with explicit |r| < 1 check."""
    converter = SympyConverter()
    a1 = coerce_scalar(first_term, converter)
    r = coerce_scalar(ratio, converter)
    query = _dummy_query(
        "infinite_geometric_series", converter.from_sympy(a1), converter.from_sympy(r)
    )
    if _is_zero(a1):
        step = _step(
            rule="series.geometric_zero",
            before=converter.from_sympy(_ZERO),
            after=Number(value=Fraction(0)),
            explanation="Every term is zero, so the infinite sum converges to 0.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="a1 = 0.",
        )
        return ExactResult(query=query, value=_scalar_val(_ZERO, converter), steps=(step,))

    abs_r = sp.Abs(r)
    if not abs_r.is_number:
        return UnsolvedResult(
            query=query,
            reason="Geometric ratio r is symbolic; convergence requires knowing |r| < 1.",
            reason_code="symbolic_ratio",
            steps=(),
        )
    abs_f = float(str(sp.N(abs_r, 15)))
    if abs_f >= 1.0:
        r_f = float(str(sp.N(r, 15))) if r.is_real else -1.0
        div_kind = DivergenceKind.POSITIVE_INFINITY if r_f >= 1.0 else DivergenceKind.NONFINITE
        step = _step(
            rule="series.geometric_divergent",
            before=converter.from_sympy(r),
            after=Symbol(name=Identifier("divergent")),
            explanation="For a nonzero geometric series, convergence requires |r| < 1; here |r| >= 1, so the terms do not tend to 0 and the series diverges.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"|r| = {abs_r} >= 1.",
        )
        return DivergentResult(
            query=query,
            kind=div_kind,
            reason=f"Infinite geometric series diverges because |r| = {abs_r} >= 1.",
            steps=(step,),
        )
    total = sp.simplify(a1 / (_ONE - r))
    step = _step(
        rule="series.geometric_convergent",
        before=SequenceExpression(items=(converter.from_sympy(a1), converter.from_sympy(r))),
        after=converter.from_sympy(total),
        explanation="Check |r| < 1 so the geometric series converges, then evaluate S = a_1 / (1 - r).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Verified |r| = {abs_r} < 1; S = {total}.",
    )
    return ExactResult(query=query, value=_scalar_val(total, converter), steps=(step,))


def _power_sum_formula(upper: sp.Basic, power: int) -> sp.Basic:
    if power == 0:
        return upper
    if power == 1:
        return upper * (upper + _ONE) / _TWO
    if power == _N_TWO:
        return upper * (upper + _ONE) * (_TWO * upper + _ONE) / sp.Integer(6)
    if power == _N_THREE:
        return (upper * (upper + _ONE) / _TWO) ** 2
    msg = f"unsupported power sum degree {power}"
    raise ValueError(msg)


def telescoping_decomposition(
    sym_expr: sp.Basic,
    k_sym: sp.Symbol,
) -> tuple[sp.Basic, int] | None:
    """Detect rational f(k) - f(k + shift) via partial fractions."""
    if not sym_expr.is_rational_function(k_sym):
        return None
    pf = sp.apart(sym_expr, k_sym)
    terms = pf.as_ordered_terms()
    if len(terms) < _MIN_TERMS:
        return None
    for shift in (1, 2, 3):
        # Try building candidate g(k) such that g(k) - g(k + shift) == sym_expr
        if len(terms) == _MIN_TERMS:
            t1, t2 = terms[0], terms[1]
            if _is_zero(t2 + t1.xreplace({k_sym: k_sym + sp.Integer(shift)})):
                return sp.simplify(t1), shift
            if _is_zero(t1 + t2.xreplace({k_sym: k_sym + sp.Integer(shift)})):
                return sp.simplify(t2), shift
    return None


def telescoping_sum_steps(
    expr_in: str | Expression,
    *,
    var: str = "k",
    lower: ScalarInput = 1,
    upper: ScalarInput | str = "oo",
) -> SolveResult:
    """Evaluate finite or infinite telescoping sum via partial-fraction cancellation."""
    converter = SympyConverter()
    expr_ast, sym_expr = _parse_expr(expr_in, converter)
    k_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_expr, var, k_sym)
    low = coerce_scalar(lower, converter)
    inf_upper = upper == "oo" or str(upper).strip().lower() in {"oo", "infinity", "inf"}
    up = sp.oo if inf_upper else coerce_scalar(upper, converter)
    query = _dummy_query("telescoping_sum", expr_ast)

    decomp = telescoping_decomposition(sym_expr, k_sym)
    if decomp is None:
        return UnsolvedResult(
            query=query,
            reason="Could not recognize a telescoping f(k) - f(k + m) decomposition.",
            reason_code="not_telescoping",
            steps=(),
        )
    f_k, shift = decomp
    n_sym = sp.Symbol("N", real=True)
    decomposed_ast = converter.from_sympy(f_k - f_k.xreplace({k_sym: k_sym + sp.Integer(shift)}))
    steps: list[SolutionStep] = [
        _step(
            rule="sum.telescoping_decompose",
            before=expr_ast,
            after=decomposed_ast,
            explanation=f"Decompose the rational summand into f({var}) - f({var} + {shift}) with shift {shift}.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"f({var}) = {f_k}.",
        )
    ]
    surviving = sum((f_k.xreplace({k_sym: low + sp.Integer(i)}) for i in range(shift)), _ZERO)
    if inf_upper:
        tail_expr = -sum(
            (f_k.xreplace({k_sym: n_sym + sp.Integer(1 + i)}) for i in range(shift)),
            _ZERO,
        )
        steps.append(
            _step(
                rule="sum.telescoping_cancel",
                before=decomposed_ast,
                after=converter.from_sympy(surviving + tail_expr),
                explanation=(
                    f"Sum from {var} = {low} to N; all intermediate terms cancel except the first {shift} positive term(s) and last {shift} negative term(s)."
                ),
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail=f"Surviving partial sum expression S_N = {sp.simplify(surviving + tail_expr)}.",
            )
        )
        tail_lim = sp.limit(tail_expr, n_sym, sp.oo)
        if tail_lim in {sp.oo, -sp.oo} or tail_lim.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
            return DivergentResult(
                query=query,
                kind=DivergenceKind.NONFINITE,
                reason="Telescoping partial sums do not have a finite limit.",
                steps=tuple(steps),
            )
        total = sp.simplify(surviving + tail_lim)
        steps.append(
            _step(
                rule="sum.telescoping_limit",
                before=converter.from_sympy(surviving + tail_expr),
                after=converter.from_sympy(total),
                explanation="Take the limit of the surviving tail as N approaches infinity.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"lim_(N -> oo) S_N = {total}.",
            )
        )
    else:
        upper_tail = sum(
            (f_k.xreplace({k_sym: up + sp.Integer(1 + i)}) for i in range(shift)),
            _ZERO,
        )
        total = sp.simplify(surviving - upper_tail)
        steps.append(
            _step(
                rule="sum.telescoping_cancel",
                before=decomposed_ast,
                after=converter.from_sympy(total),
                explanation=(
                    f"Cancel overlapping terms across {var} = {low}..{up}, leaving f({low}..) - f({up} + 1..)."
                ),
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Surviving difference evaluates to {total}.",
            )
        )
    return ExactResult(query=query, value=_scalar_val(total, converter), steps=tuple(steps))


def sigma_sum_steps(
    expr_in: str | Expression,
    *,
    var: str = "k",
    lower: ScalarInput = 1,
    upper: ScalarInput = "n",
) -> SolveResult:
    """Evaluate sigma notation sums with closed forms (1, k, k^2, k^3, geometric, telescoping)."""
    converter = SympyConverter()
    expr_ast, sym_expr = _parse_expr(expr_in, converter)
    k_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_expr, var, k_sym)
    low = coerce_scalar(lower, converter)
    up = (
        sp.oo
        if str(upper).strip().lower() in {"oo", "infinity", "inf"}
        else coerce_scalar(upper, converter)
    )
    query = _dummy_query("sigma_sum", expr_ast)

    # First check polynomial linear combination in k of degree <= 3
    if sym_expr.is_polynomial(k_sym) and up != sp.oo:
        poly = sp.Poly(sp.expand(sym_expr), k_sym)
        if poly.degree() <= _N_THREE:
            deg = poly.degree()
            total_up: sp.Basic = _ZERO
            for p in range(deg + 1):
                coeff = sp.simplify(poly.coeff_monomial(k_sym**p if p > 0 else 1))
                if not _is_zero(coeff):
                    total_up = total_up + coeff * _power_sum_formula(up, p)
            if low != _ONE:
                total_low_minus_1: sp.Basic = _ZERO
                low_m1 = low - _ONE
                for p in range(deg + 1):
                    coeff = sp.simplify(poly.coeff_monomial(k_sym**p if p > 0 else 1))
                    if not _is_zero(coeff):
                        total_low_minus_1 = total_low_minus_1 + coeff * _power_sum_formula(
                            low_m1, p
                        )
                total = sp.simplify(total_up - total_low_minus_1)
            else:
                total = sp.simplify(total_up)

            # Independent brute-force check on concrete small upper bound
            if low.is_integer and up.is_integer:
                li, ui = int(str(low)), int(str(up))
                if 0 <= ui - li <= _CONCRETE_CHECK_LIMIT:
                    brute = sp.simplify(
                        sum(
                            (sym_expr.xreplace({k_sym: sp.Integer(i)}) for i in range(li, ui + 1)),
                            _ZERO,
                        )
                    )
                    if not _is_zero(total - brute):
                        return UnsolvedResult(
                            query=query,
                            reason="Sigma closed form failed brute-force verification.",
                            reason_code="verification_failed",
                            steps=(),
                        )
            step = _step(
                rule="sum.sigma_polynomial_closed_form",
                before=expr_ast,
                after=converter.from_sympy(total),
                explanation=(
                    "Use linearity of summation and standard closed forms for sum(1), sum(k), sum(k^2), sum(k^3)."
                ),
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Closed form evaluated on [{low}, {up}].",
            )
            return ExactResult(query=query, value=_scalar_val(total, converter), steps=(step,))

    # Check telescoping
    tele = telescoping_sum_steps(
        expr_in, var=var, lower=lower, upper="oo" if up == sp.oo else upper
    )
    if isinstance(tele, (ExactResult, DivergentResult)):
        return tele

    # General fallback via SymPy summation
    res = sp.simplify(sp.summation(sym_expr, (k_sym, low, up)))
    if up == sp.oo and res.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
        return DivergentResult(
            query=query,
            kind=DivergenceKind.NONFINITE,
            reason="Infinite summation does not converge to a finite value.",
            steps=(),
        )
    step = _step(
        rule="sum.sigma_evaluate",
        before=expr_ast,
        after=converter.from_sympy(res),
        explanation="Evaluate the summation over the stated index range.",
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail=f"Summed for {var} from {low} to {up}.",
    )
    return ExactResult(query=query, value=_scalar_val(res, converter), steps=(step,))


def sequence_limit_steps(
    expr_in: str | Expression,
    *,
    var: str = "n",
) -> SolveResult:
    """Evaluate lim_{n->oo} a_n using rational dominant-term, squeeze, ratio, or Solver limit engine."""
    from stepsolver.solver import Solver

    converter = SympyConverter()
    expr_ast, sym_expr = _parse_expr(expr_in, converter)
    n_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_expr, var, n_sym)
    query = Query(
        operation=Operation.LIMIT,
        arguments=(expr_ast, Symbol(name=Identifier(var)), Symbol(name=Identifier("oo"))),
        source=f"limit({expr_in}, {var}, oo)",
    )

    # 1. Dominant-term analysis for rational functions of n
    if sym_expr.is_rational_function(n_sym):
        num, den = sp.fraction(sp.together(sym_expr))
        num_poly, den_poly = sp.Poly(sp.expand(num), n_sym), sp.Poly(sp.expand(den), n_sym)
        deg_n, deg_d = num_poly.degree(), den_poly.degree()
        lead_n = sp.simplify(num_poly.all_coeffs()[0])
        lead_d = sp.simplify(den_poly.all_coeffs()[0])
        if deg_n < deg_d:
            step = _step(
                rule="sequence.limit_dominant_degree_denominator",
                before=expr_ast,
                after=Number(value=Fraction(0)),
                explanation=f"Divide numerator and denominator by n^{deg_d}; since deg(num)={deg_n} < deg(den)={deg_d}, the limit is 0.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Denominator grows faster than numerator.",
            )
            return ExactResult(query=query, value=_scalar_val(_ZERO, converter), steps=(step,))
        if deg_n == deg_d:
            lim_val = sp.simplify(lead_n / lead_d)
            step = _step(
                rule="sequence.limit_dominant_equal_degree",
                before=expr_ast,
                after=converter.from_sympy(lim_val),
                explanation=f"Divide numerator and denominator by n^{deg_n} and take the ratio of leading coefficients.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Leading ratio {lead_n} / {lead_d} = {lim_val}.",
            )
            return ExactResult(query=query, value=_scalar_val(lim_val, converter), steps=(step,))
        ratio_sign = sp.simplify(lead_n / lead_d)
        is_neg = ratio_sign.is_number and float(str(sp.N(ratio_sign))) < 0
        kind = DivergenceKind.NEGATIVE_INFINITY if is_neg else DivergenceKind.POSITIVE_INFINITY
        return DivergentResult(
            query=query,
            kind=kind,
            reason=f"Numerator degree ({deg_n}) exceeds denominator degree ({deg_d}), so sequence diverges.",
            steps=(
                _step(
                    rule="sequence.limit_dominant_degree_numerator",
                    before=expr_ast,
                    after=Symbol(name=Identifier("-infinity" if is_neg else "infinity")),
                    explanation="Numerator degree strictly exceeds denominator degree as n -> oo.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"Leading coefficient ratio is {ratio_sign}.",
                ),
            ),
        )

    # 2. Squeeze theorem for bounded trig / (-1)^n over growing denominator
    num_s, den_s = sp.fraction(sp.together(sym_expr))
    if (
        num_s.has(sp.sin, sp.cos) or num_s.has(sp.Pow(_ONE * (-1), n_sym)) or "(-1)**" in str(num_s)
    ) and den_s.has(n_sym):
        den_lim = sp.limit(sp.Abs(den_s), n_sym, sp.oo)
        if den_lim == sp.oo:
            step = _step(
                rule="sequence.limit_squeeze_theorem",
                before=expr_ast,
                after=Number(value=Fraction(0)),
                explanation="The numerator is bounded while |denominator| -> oo, so by the Squeeze Theorem the sequence converges to 0.",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Bounded numerator / growing denominator -> 0.",
            )
            return ExactResult(query=query, value=_scalar_val(_ZERO, converter), steps=(step,))

    # 3. Ratio form for factorial / exponential sequences -> 0 or diverges
    if sym_expr.has(sp.factorial):
        next_term = sym_expr.xreplace({n_sym: n_sym + _ONE})
        ratio = sp.simplify(sp.Abs(next_term / sym_expr))
        r_lim = sp.limit(ratio, n_sym, sp.oo)
        if r_lim.is_number and not r_lim.has(sp.oo, sp.zoo, sp.nan):
            rf = float(str(sp.N(r_lim, 15)))
            if rf < 1.0:
                step = _step(
                    rule="sequence.limit_ratio_criterion",
                    before=expr_ast,
                    after=Number(value=Fraction(0)),
                    explanation=f"Compute |a_(n+1) / a_n| -> {r_lim} < 1, so a_n -> 0.",
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail="Ratio limit < 1 implies convergence to 0.",
                )
                return ExactResult(query=query, value=_scalar_val(_ZERO, converter), steps=(step,))
            if rf > 1.0:
                return DivergentResult(
                    query=query,
                    kind=DivergenceKind.POSITIVE_INFINITY,
                    reason=f"Sequence ratio |a_(n+1)/a_n| -> {r_lim} > 1, so |a_n| diverges.",
                    steps=(),
                )
        if r_lim == sp.oo:
            return DivergentResult(
                query=query,
                kind=DivergenceKind.POSITIVE_INFINITY,
                reason="Sequence ratio |a_(n+1)/a_n| -> oo, so sequence diverges.",
                steps=(),
            )

    # 4. Delegate to existing Solver limit engine (Part 20 / V1)
    x_sym = sp.Symbol("x", real=True)
    lim_x = sym_expr.xreplace({n_sym: x_sym})
    limit_str = f"limit({lim_x}, x, oo)"
    try:
        return Solver().solve(limit_str)
    except Exception:
        lim_raw = sp.limit(sym_expr, n_sym, sp.oo)
        if lim_raw in {sp.oo, -sp.oo} or lim_raw.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
            return DivergentResult(
                query=query,
                kind=DivergenceKind.NONFINITE,
                reason=f"Sequence does not converge to a finite limit ({lim_raw}).",
                steps=(),
            )
        return ExactResult(
            query=query,
            value=_scalar_val(lim_raw, converter),
            steps=(
                _step(
                    rule="sequence.limit_evaluate",
                    before=expr_ast,
                    after=converter.from_sympy(lim_raw),
                    explanation="Evaluate lim_{n->oo} a_n.",
                    method=VerificationMethod.BACKEND_IDENTITY,
                    detail=f"Limit is {lim_raw}.",
                ),
            ),
        )


def linear_recurrence_solve_steps(
    coefficients: Sequence[ScalarInput],
    initial_terms: Sequence[ScalarInput],
    *,
    var: str = "n",
    start_index: int = 0,
) -> SolveResult:
    """Solve a_n = c1*a_{n-1} + ... + ck*a_{n-k} via characteristic polynomial."""
    converter = SympyConverter()
    query = _dummy_query("linear_recurrence_solve")
    k = len(coefficients)
    if k == 0 or len(initial_terms) != k:
        return UnsolvedResult(
            query=query,
            reason="Linear recurrence requires k coefficients matching k initial terms.",
            reason_code="invalid_arity",
            steps=(),
        )
    coeffs = [coerce_scalar(c, converter) for c in coefficients]
    inits = [coerce_scalar(a, converter) for a in initial_terms]
    lam = sp.Symbol("lambda", real=True)
    char_poly = sp.Pow(lam, k) - sum((coeffs[i] * sp.Pow(lam, k - 1 - i) for i in range(k)), _ZERO)
    poly_obj = sp.Poly(sp.expand(char_poly), lam)

    roots_list: list[tuple[sp.Basic, int]] = []
    # Factor roots with multiplicities via sp.roots
    roots_dict = sp.roots(poly_obj)
    total_mult = sum(roots_dict.values())
    if total_mult != k:
        return UnsolvedResult(
            query=query,
            reason="Characteristic equation roots could not be found in closed form.",
            reason_code="no_closed_form",
            steps=(),
        )
    for root_val, mult in roots_dict.items():
        roots_list.append((sp.simplify(root_val), mult))

    n_sym = sp.Symbol(var, real=True)
    basis: list[sp.Basic] = []
    for root_val, mult in roots_list:
        for p in range(mult):
            n_factor = _ONE if p == 0 else sp.Pow(n_sym, p)
            r_factor = _ZERO if _is_zero(root_val) else sp.Pow(root_val, n_sym)
            basis.append(sp.simplify(n_factor * r_factor))

    mat_rows: list[list[sp.Basic]] = []
    for idx in range(k):
        n_idx = sp.Integer(start_index + idx)
        mat_rows.append([sp.simplify(b.xreplace({n_sym: n_idx})) for b in basis])
    mat_a = sp.Matrix(mat_rows)
    if _is_zero(mat_a.det()):
        return UnsolvedResult(
            query=query,
            reason="Initial value linear system is singular.",
            reason_code="singular_initial_system",
            steps=(),
        )
    rhs = sp.Matrix([[v] for v in inits])
    weights = [sp.simplify(w) for w in cast("sp.Matrix", mat_a.inv()) * rhs]
    closed_form = sp.simplify(sum((weights[j] * basis[j] for j in range(k)), _ZERO))

    # Verify initial terms and 2 extra recurrence steps
    seq_vals = [sp.simplify(v) for v in inits]
    for _ in range(2):
        nxt = sp.simplify(sum((coeffs[i] * seq_vals[-1 - i] for i in range(k)), _ZERO))
        seq_vals.append(nxt)
    for idx, expected in enumerate(seq_vals):
        evaluated = sp.simplify(closed_form.xreplace({n_sym: sp.Integer(start_index + idx)}))
        if not _is_zero(evaluated - expected):
            return UnsolvedResult(
                query=query,
                reason="Recurrence closed form failed verification against sequence terms.",
                reason_code="verification_failed",
                steps=(),
            )

    steps = (
        _step(
            rule="sequence.characteristic_polynomial",
            before=converter.from_sympy(char_poly),
            after=SequenceExpression(items=tuple(converter.from_sympy(r) for r, _ in roots_list)),
            explanation="Form the characteristic polynomial r^k - sum(c_i * r^(k-i)) = 0 and solve for its roots.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Found {len(roots_list)} distinct characteristic roots.",
        ),
        _step(
            rule="sequence.solve_initial_conditions",
            before=SequenceExpression(items=tuple(converter.from_sympy(v) for v in inits)),
            after=converter.from_sympy(closed_form),
            explanation="Combine root modes (with n^p factors for repeated roots) and solve the initial-value linear system.",
            method=VerificationMethod.SUBSTITUTION,
            detail="Verified closed form reproduces all initial terms and next recurrence steps.",
        ),
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("closed_form", _scalar_val(closed_form, converter)),
                (
                    "roots",
                    SequenceValue(items=tuple(_scalar_val(r, converter) for r, _ in roots_list)),
                ),
            ]
        ),
        steps=steps,
    )


_MIN_SEQ_TERMS = 2
_MAX_INLINE_STEPS = 8
_MAX_SEQ_ITEMS = 64
_MAX_RECURRENCE_TERMS = 10_000
_MAX_INT_DIGITS = 100
_ALLOWED_MAX_SHIFT = 2


def _extract_mapping_entry(mapping: MappingValue, key_name: str) -> MathValue | None:
    for entry in mapping.entries:
        if isinstance(entry.key, Symbol) and entry.key.name == key_name:
            return entry.value
    return None


def _finite_difference_next(
    sym_items: list[sp.Basic],
    converter: SympyConverter,
    query: Query,
) -> ExactResult | None:
    table: list[list[sp.Basic]] = [sym_items]
    while len(table[-1]) >= _MIN_SEQ_TERMS:
        curr = table[-1]
        diffs = [sp.simplify(b - a) for a, b in pairwise(curr)]
        table.append(diffs)
        if len(diffs) >= _MIN_SEQ_TERMS and all(
            expressions_equivalent(d, diffs[0]) for d in diffs[1:]
        ):
            next_sym = sp.simplify(sum((row[-1] for row in table), _ZERO))
            order = len(table) - 1
            seq_ast = SequenceExpression(
                items=tuple(converter.from_sympy(item) for item in sym_items)
            )
            diffs_ast = SequenceExpression(
                items=tuple(converter.from_sympy(item) for item in diffs)
            )
            next_ast = converter.from_sympy(next_sym)
            step_diff = SolutionStep(
                rule=f"Compute order-{order} finite differences",
                before=seq_ast,
                after=diffs_ast,
                explanation=(
                    f"Take successive differences {order} time(s) until a constant row appears."
                ),
                explanation_parts=(
                    f"Taking order-{order} differences of ",
                    InlineMath(expression=seq_ast),
                    " yields constant row ",
                    InlineMath(expression=diffs_ast),
                    ".",
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"Order-{order} differences are all equal to {diffs[0]}.",
                ),
            )
            step_next = SolutionStep(
                rule="Extend the difference table by one term",
                before=diffs_ast,
                after=next_ast,
                explanation=(
                    "Add the last entry of each difference row to project the next sequence term."
                ),
                explanation_parts=(
                    "Summing the trailing entries gives next term ",
                    InlineMath(expression=next_ast),
                    ".",
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"Projected next term equals {next_sym}.",
                ),
            )
            return ExactResult(
                query=query,
                value=ScalarValue(expression=next_ast),
                steps=(step_diff, step_next),
            )
    return None


def _coerce_seq_next_items(
    expr_or_items: Expression | Sequence[ScalarInput],
    query: Query,
) -> tuple[tuple[Expression, ...], UnsolvedResult | None]:
    if (
        isinstance(expr_or_items, FunctionCall)
        and str(expr_or_items.name) == "sequence_next"
        and len(expr_or_items.arguments) == 1
    ):
        expr_or_items = expr_or_items.arguments[0]

    raw_items: tuple[Expression | ScalarInput, ...]
    if isinstance(expr_or_items, SequenceExpression):
        raw_items = expr_or_items.items
    elif isinstance(expr_or_items, (list, tuple)):
        raw_items = tuple(expr_or_items)
    else:
        return (), UnsolvedResult(
            query=query,
            reason="sequence_next expects a list of sequence terms.",
            reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
            steps=(),
        )

    if len(raw_items) > _MAX_SEQ_ITEMS:
        return (), UnsolvedResult(
            query=query,
            reason=f"Sequence has {len(raw_items)} items, exceeding limit {_MAX_SEQ_ITEMS}.",
            reason_code=ReasonCode.LIMIT_EXCEEDED,
            steps=(),
        )
    if len(raw_items) < _MIN_SEQ_TERMS:
        return (), UnsolvedResult(
            query=query,
            reason="sequence_next requires at least 2 terms to identify a pattern.",
            reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
            steps=(),
        )

    ast_items: list[Expression] = []
    for item in raw_items:
        if isinstance(item, SequenceExpression):
            return (), UnsolvedResult(
                query=query,
                reason="sequence_next requires scalar sequence terms, not nested lists.",
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        ast_items.append(
            parse_expression(str(item))
            if isinstance(item, (str, int, float, Fraction))
            else item
        )
    return tuple(ast_items), None


def sequence_next_steps(
    expr_or_items: Expression | Sequence[ScalarInput],
    *,
    query: Query | None = None,
) -> SolveResult:
    """Identify arithmetic, geometric, polynomial, or linear-recurrence next term."""
    eff_query = query or _dummy_query("sequence_next")
    ast_items, err = _coerce_seq_next_items(expr_or_items, eff_query)
    if err is not None:
        return err

    converter = SympyConverter()
    sym_items: list[sp.Basic] = []
    for item in ast_items:
        try:
            sym = sp.simplify(converter.to_sympy(item))
        except (BackendError, QueryError, TypeError, ValueError) as exc:
            return UnsolvedResult(
                query=eff_query,
                reason=str(exc),
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        if sym.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
            return UnsolvedResult(
                query=eff_query,
                reason="Sequence terms must be finite values.",
                reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                steps=(),
            )
        sym_items.append(sym)

    ident = identify_sequence_steps(list(ast_items))
    if isinstance(ident, ExactResult) and isinstance(ident.value, MappingValue):
        kind_val = _extract_mapping_entry(ident.value, "kind")
        next_val = _extract_mapping_entry(ident.value, "next_term")
        kind_name = (
            kind_val.expression.name
            if isinstance(kind_val, ScalarValue) and isinstance(kind_val.expression, Symbol)
            else ""
        )
        if kind_name in {"arithmetic", "geometric"} and isinstance(next_val, ScalarValue):
            return ExactResult(query=eff_query, value=next_val, steps=ident.steps)

    poly_res = _finite_difference_next(sym_items, converter, eff_query)
    if poly_res is not None:
        return poly_res

    if isinstance(ident, ExactResult) and isinstance(ident.value, MappingValue):
        kind_val = _extract_mapping_entry(ident.value, "kind")
        next_val = _extract_mapping_entry(ident.value, "next_term")
        kind_name = (
            kind_val.expression.name
            if isinstance(kind_val, ScalarValue) and isinstance(kind_val.expression, Symbol)
            else ""
        )
        if kind_name == "linear_recurrence" and isinstance(next_val, ScalarValue):
            return ExactResult(query=eff_query, value=next_val, steps=ident.steps)

    return UnsolvedResult(
        query=eff_query,
        reason=(
            "Could not determine a unique arithmetic, geometric, polynomial, or recurrence rule."
        ),
        reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
        steps=(),
    )


def _check_int_digits(sym: sp.Basic, query: Query, row_index: int) -> UnsolvedResult | None:
    for atom in sym.atoms(sp.Integer):
        if len(str(abs(int(str(atom))))) > _MAX_INT_DIGITS:
            return UnsolvedResult(
                query=query,
                reason=f"Sequence term exceeds the {_MAX_INT_DIGITS}-digit integer limit.",
                reason_code=ReasonCode.LIMIT_EXCEEDED,
                row_index=row_index,
                steps=(),
            )
    return None


def _collect_recurrence_shifts(
    expr: Expression,
    seq_name: str,
    n_sym: sp.Symbol,
    converter: SympyConverter,
) -> tuple[set[int], str | None]:
    shifts: set[int] = set()
    if isinstance(expr, FunctionCall):
        if str(expr.name) == seq_name:
            if len(expr.arguments) != 1:
                return set(), f"Sequence '{seq_name}' must take exactly 1 index argument."
            try:
                arg_sym = sp.simplify(converter.to_sympy(expr.arguments[0]))
            except (BackendError, QueryError, TypeError, ValueError) as exc:
                return set(), str(exc)
            diff = sp.simplify(n_sym - arg_sym)
            if not isinstance(diff, sp.Integer) or int(diff) <= 0:
                return set(), (
                    f"Recurrence reference '{seq_name}(...)' must use a positive backward shift."
                )
            shifts.add(int(diff))
            return shifts, None
        for arg in expr.arguments:
            sub, err = _collect_recurrence_shifts(arg, seq_name, n_sym, converter)
            if err is not None:
                return set(), err
            shifts.update(sub)
    elif isinstance(expr, UnaryExpression):
        return _collect_recurrence_shifts(expr.operand, seq_name, n_sym, converter)
    elif isinstance(expr, (BinaryExpression, Relation)):
        sub_l, err_l = _collect_recurrence_shifts(expr.left, seq_name, n_sym, converter)
        if err_l is not None:
            return set(), err_l
        sub_r, err_r = _collect_recurrence_shifts(expr.right, seq_name, n_sym, converter)
        if err_r is not None:
            return set(), err_r
        shifts.update(sub_l)
        shifts.update(sub_r)
    elif isinstance(expr, SequenceExpression):
        for item in expr.items:
            sub, err = _collect_recurrence_shifts(item, seq_name, n_sym, converter)
            if err is not None:
                return set(), err
            shifts.update(sub)
    return shifts, None


def _expr_to_rsolve_sympy(
    expr: Expression,
    seq_name: str,
    seq_fn: sp.FunctionClass,
    converter: SympyConverter,
) -> sp.Basic:
    if isinstance(expr, FunctionCall) and str(expr.name) == seq_name and len(expr.arguments) == 1:
        idx_sym = converter.to_sympy(expr.arguments[0])
        return cast("sp.Basic", seq_fn(idx_sym))
    if isinstance(expr, UnaryExpression):
        inner = _expr_to_rsolve_sympy(expr.operand, seq_name, seq_fn, converter)
        return -inner if expr.operator is UnaryOperator.NEGATIVE else inner
    if isinstance(expr, BinaryExpression):
        left = _expr_to_rsolve_sympy(expr.left, seq_name, seq_fn, converter)
        right = _expr_to_rsolve_sympy(expr.right, seq_name, seq_fn, converter)
        match expr.operator:
            case BinaryOperator.ADD:
                return left + right
            case BinaryOperator.SUBTRACT:
                return left - right
            case BinaryOperator.MULTIPLY:
                return left * right
            case BinaryOperator.DIVIDE:
                return left / right
            case BinaryOperator.POWER:
                return left**right
    return converter.to_sympy(expr)


def _extract_homogeneous_coeffs(
    rhs_sym: sp.Basic,
    seq_fn: sp.FunctionClass,
    n_sym: sp.Symbol,
    order: int,
) -> list[sp.Basic] | None:
    if order > _ALLOWED_MAX_SHIFT or order < 1:
        return None
    expanded = sp.expand(rhs_sym)
    shifted = [seq_fn(n_sym - k) for k in range(1, order + 1)]
    coeffs: list[sp.Basic] = []
    remainder = expanded
    for term in shifted:
        c = sp.simplify(expanded.coeff(term))
        if c.has(n_sym, seq_fn):
            return None
        coeffs.append(c)
        remainder = sp.simplify(remainder - c * term)
    if remainder != _ZERO:
        return None
    return coeffs


def _try_recurrence_closed_form(
    seq_name: str,
    var_name: str,
    rhs_expr: Expression,
    base_cases: dict[int, sp.Basic],
    *,
    order: int,
    converter: SympyConverter,
) -> tuple[sp.Basic | None, tuple[SolutionStep, ...]]:
    n_sym = cast("sp.Symbol", converter.to_sympy(Symbol(name=Identifier(var_name))))
    seq_fn = sp.Function(seq_name)
    try:
        rhs_sym = _expr_to_rsolve_sympy(rhs_expr, seq_name, seq_fn, converter)
    except (BackendError, QueryError, TypeError, ValueError):
        return None, ()

    min_base = min(base_cases)
    init_vals = [base_cases[min_base + k] for k in range(order)]
    coeffs = _extract_homogeneous_coeffs(rhs_sym, seq_fn, n_sym, order)
    if coeffs is not None:
        lin_res = linear_recurrence_solve_steps(
            [converter.from_sympy(c) for c in coeffs],
            [converter.from_sympy(v) for v in init_vals],
            var=var_name,
            start_index=min_base,
        )
        if isinstance(lin_res, ExactResult) and isinstance(lin_res.value, MappingValue):
            cf_entry = _extract_mapping_entry(lin_res.value, "closed_form")
            if isinstance(cf_entry, ScalarValue):
                return converter.to_sympy(cf_entry.expression), lin_res.steps

    try:
        init_map: dict[sp.Basic, sp.Basic] = {
            seq_fn(sp.Integer(k)): v for k, v in base_cases.items()
        }
        rsolve_fn = cast(
            "Callable[[sp.Basic, sp.Basic, dict[sp.Basic, sp.Basic]], sp.Basic | None]",
            sp.rsolve,
        )
        solved = rsolve_fn(seq_fn(n_sym) - rhs_sym, seq_fn(n_sym), init_map)
    except (ValueError, TypeError, NotImplementedError):
        return None, ()
    if solved is None or solved.has(seq_fn, sp.RootOf, sp.zoo, sp.nan):
        return None, ()

    for idx, val in base_cases.items():
        if not expressions_equivalent(solved.xreplace({n_sym: sp.Integer(idx)}), val):
            return None, ()

    rhs_sub = rhs_sym
    for shift in range(1, order + 1):
        rhs_sub = rhs_sub.subs(seq_fn(n_sym - shift), solved.xreplace({n_sym: n_sym - shift}))
    if sp.simplify(solved - rhs_sub) != _ZERO:
        return None, ()

    cf_ast = converter.from_sympy(solved)
    rule_ast = Relation(
        operator=RelationOperator.EQUAL,
        left=FunctionCall(name=Identifier(seq_name), arguments=(Symbol(name=Identifier(var_name)),)),
        right=rhs_expr,
    )
    steps = (
        SolutionStep(
            rule="Solve the recurrence relation for a closed form",
            before=rule_ast,
            after=cf_ast,
            explanation=(
                "Find the closed-form solution matching both the recurrence equation and initial "
                "conditions."
            ),
            explanation_parts=(
                "Solving ",
                InlineMath(expression=rule_ast),
                " with initial conditions yields ",
                InlineMath(expression=cf_ast),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.SUBSTITUTION,
                detail="Verified closed form satisfies all initial conditions and the recurrence.",
            ),
        ),
    )
    return solved, steps


def _iterate_recurrence(
    seq_name: str,
    var_name: str,
    rhs_expr: Expression,
    base_cases: dict[int, sp.Basic],
    *,
    target_k: int,
    converter: SympyConverter,
    query: Query,
    final_row_idx: int,
) -> tuple[sp.Basic | None, tuple[SolutionStep, ...], UnsolvedResult | None]:
    n_sym = cast("sp.Symbol", converter.to_sympy(Symbol(name=Identifier(var_name))))
    seq_fn = sp.Function(seq_name)
    rhs_sym = _expr_to_rsolve_sympy(rhs_expr, seq_name, seq_fn, converter)
    terms = dict(base_cases)
    start_k = max(base_cases) + 1
    steps: list[SolutionStep] = []
    total_iters = target_k - start_k + 1

    for idx in range(start_k, target_k + 1):
        expr_at_idx = rhs_sym.xreplace({n_sym: sp.Integer(idx)})
        pred_map: dict[sp.Basic, sp.Basic] = {
            seq_fn(sp.Integer(prev_idx)): prev_val for prev_idx, prev_val in terms.items()
        }
        val = sp.simplify(expr_at_idx.subs(pred_map))
        digit_err = _check_int_digits(val, query, final_row_idx)
        if digit_err is not None:
            return None, (), digit_err
        terms[idx] = val
        if total_iters <= _MAX_INLINE_STEPS or idx in {start_k, start_k + 1, target_k}:
            call_ast = FunctionCall(
                name=Identifier(seq_name),
                arguments=(Number(value=Fraction(idx)),),
            )
            val_ast = converter.from_sympy(val)
            steps.append(
                SolutionStep(
                    rule=f"Compute {seq_name}({idx}) from earlier terms",
                    before=call_ast,
                    after=val_ast,
                    explanation=f"Substitute known predecessor values into the recurrence for n = {idx}.",
                    explanation_parts=(
                        "Substitute predecessors to evaluate ",
                        InlineMath(expression=call_ast),
                        " = ",
                        InlineMath(expression=val_ast),
                        ".",
                    ),
                    verification=Verification(
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail=f"Evaluated {seq_name}({idx}) = {val}.",
                    ),
                )
            )
    return terms[target_k], tuple(steps), None


def _parse_recurrence_rows(
    rows_asts: Sequence[Query],
    converter: SympyConverter,
) -> tuple[
    str | None,
    str,
    Expression | None,
    dict[int, sp.Basic],
    int,
    UnsolvedResult | None,
]:
    def_rows = list(rows_asts[:-1])
    seq_name: str | None = None
    var_name = "n"
    rhs_rule: Expression | None = None
    rule_idx = -1
    base_cases: dict[int, sp.Basic] = {}

    for idx, row_q in enumerate(def_rows):
        if len(row_q.arguments) != 1 or not isinstance(row_q.arguments[0], Relation):
            return None, var_name, None, {}, -1, None
        rel = row_q.arguments[0]
        if rel.operator is not RelationOperator.EQUAL or not isinstance(rel.left, FunctionCall):
            return None, var_name, None, {}, -1, None
        if len(rel.left.arguments) != 1:
            return None, var_name, None, {}, -1, None
        fname = str(rel.left.name)
        if seq_name is None:
            seq_name = fname
        elif fname != seq_name:
            return None, var_name, None, {}, -1, None

        arg = rel.left.arguments[0]
        if isinstance(arg, Symbol):
            if rhs_rule is not None:
                return (
                    seq_name,
                    var_name,
                    None,
                    {},
                    idx,
                    UnsolvedResult(
                        query=row_q,
                        reason=f"Duplicate recurrence rule for '{seq_name}'.",
                        reason_code=ReasonCode.INVALID_INPUT,
                        row_index=idx,
                        steps=(),
                    ),
                )
            var_name = arg.name
            rhs_rule = rel.right
            rule_idx = idx
        else:
            try:
                arg_sym = sp.simplify(converter.to_sympy(arg))
                rhs_sym = sp.simplify(converter.to_sympy(rel.right))
            except (BackendError, QueryError, TypeError, ValueError) as exc:
                return (
                    seq_name,
                    var_name,
                    None,
                    {},
                    idx,
                    UnsolvedResult(
                        query=row_q,
                        reason=str(exc),
                        reason_code=ReasonCode.INVALID_INPUT,
                        row_index=idx,
                        steps=(),
                    ),
                )
            if not isinstance(arg_sym, sp.Integer):
                return (
                    seq_name,
                    var_name,
                    None,
                    {},
                    idx,
                    UnsolvedResult(
                        query=row_q,
                        reason=f"Base case index '{arg}' must be an integer.",
                        reason_code=ReasonCode.INVALID_INPUT,
                        row_index=idx,
                        steps=(),
                    ),
                )
            base_cases[int(arg_sym)] = rhs_sym

    return seq_name, var_name, rhs_rule, base_cases, rule_idx, None


def _has_function_call(expr: Expression, fn_name: str) -> bool:
    if isinstance(expr, FunctionCall):
        if str(expr.name) == fn_name:
            return True
        return any(_has_function_call(arg, fn_name) for arg in expr.arguments)
    if isinstance(expr, UnaryExpression):
        return _has_function_call(expr.operand, fn_name)
    if isinstance(expr, (BinaryExpression, Relation)):
        return _has_function_call(expr.left, fn_name) or _has_function_call(expr.right, fn_name)
    if isinstance(expr, SequenceExpression):
        return any(_has_function_call(item, fn_name) for item in expr.items)
    return False


def solve_recurrence_rows_steps(
    rows_asts: Sequence[Query],
    final_row_expr: Expression,
    *,
    raw_source: str,
    converter: SympyConverter,
    solver: Solver,
    domain: SolutionDomain | None = None,
    options: SolveOptions | None = None,
) -> SolveResult | None:
    """Solve a multi-row sequence recurrence (base cases + recurrence + query row)."""
    seq_name, var_name, rhs_rule, base_cases, rule_idx, parse_err = _parse_recurrence_rows(
        rows_asts, converter
    )
    if parse_err is not None:
        return parse_err
    if seq_name is None or rhs_rule is None:
        return None

    n_sym = cast("sp.Symbol", converter.to_sympy(Symbol(name=Identifier(var_name))))
    if not base_cases and not _has_function_call(rhs_rule, seq_name):
        return None
    shifts, shift_err = _collect_recurrence_shifts(rhs_rule, seq_name, n_sym, converter)
    final_idx = len(rows_asts) - 1
    final_query = Query(
        operation=rows_asts[-1].operation,
        arguments=rows_asts[-1].arguments,
        source=raw_source,
        domain=domain,
    )
    if shift_err is not None or not shifts:
        return UnsolvedResult(
            query=final_query,
            reason=shift_err or f"Recurrence rule for '{seq_name}' must reference earlier terms.",
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=rule_idx,
            steps=(),
        )
    if not base_cases:
        return UnsolvedResult(
            query=final_query,
            reason=f"Recurrence '{seq_name}' requires at least {max(shifts)} base case(s).",
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=rule_idx,
            steps=(),
        )

    order = max(shifts)
    min_base = min(base_cases)
    for k in range(min_base, min_base + order):
        if k not in base_cases:
            return UnsolvedResult(
                query=final_query,
                reason=f"Missing base case {seq_name}({k}) for order-{order} recurrence.",
                reason_code=ReasonCode.INVALID_INPUT,
                row_index=rule_idx,
                steps=(),
            )

    if not (
        isinstance(final_row_expr, FunctionCall)
        and str(final_row_expr.name) == seq_name
        and len(final_row_expr.arguments) == 1
    ):
        return None

    target_arg = final_row_expr.arguments[0]
    closed_form, cf_steps = _try_recurrence_closed_form(
        seq_name, var_name, rhs_rule, base_cases, order=order, converter=converter
    )
    if isinstance(target_arg, Symbol):
        if closed_form is None:
            return UnsolvedResult(
                query=final_query,
                reason=f"No closed-form expression could be determined for '{seq_name}'.",
                reason_code=ReasonCode.NO_CLOSED_FORM,
                row_index=final_idx,
                steps=(),
            )
        t_sym = cast("sp.Symbol", converter.to_sympy(target_arg))
        cf_sub = sp.simplify(closed_form.subs(n_sym, t_sym))
        cf_ast = converter.from_sympy(cf_sub)
        return ExactResult(
            query=final_query,
            value=ScalarValue(expression=cf_ast),
            steps=cf_steps,
        )

    try:
        target_sym = sp.simplify(converter.to_sympy(target_arg))
    except (BackendError, QueryError, TypeError, ValueError) as exc:
        return UnsolvedResult(
            query=final_query,
            reason=str(exc),
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=final_idx,
            steps=(),
        )
    if not isinstance(target_sym, sp.Integer) or int(target_sym) < min_base:
        return UnsolvedResult(
            query=final_query,
            reason=(
                f"Index {target_arg} must be an integer >= {min_base} for sequence '{seq_name}'."
            ),
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=final_idx,
            steps=(),
        )

    target_k = int(target_sym)
    if target_k in base_cases:
        val_ast = converter.from_sympy(base_cases[target_k])
        step = SolutionStep(
            rule="Apply the given initial condition",
            before=final_row_expr,
            after=val_ast,
            explanation=f"Read {seq_name}({target_k}) directly from the stated initial condition.",
            explanation_parts=(
                "By the given initial condition, ",
                InlineMath(expression=final_row_expr),
                " = ",
                InlineMath(expression=val_ast),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Initial condition gives {seq_name}({target_k}) = {base_cases[target_k]}.",
            ),
        )
        return ExactResult(query=final_query, value=ScalarValue(expression=val_ast), steps=(step,))

    if target_k - min_base + 1 > _MAX_RECURRENCE_TERMS:
        return UnsolvedResult(
            query=final_query,
            reason=(
                f"Target index {target_k} exceeds the {_MAX_RECURRENCE_TERMS}-term recurrence limit."
            ),
            reason_code=ReasonCode.LIMIT_EXCEEDED,
            row_index=final_idx,
            steps=(),
        )

    if closed_form is not None:
        val_sym = sp.simplify(closed_form.xreplace({n_sym: sp.Integer(target_k)}))
        digit_err = _check_int_digits(val_sym, final_query, final_idx)
        if digit_err is not None:
            return digit_err
        val_ast = converter.from_sympy(val_sym)
        sub_step = SolutionStep(
            rule=f"Evaluate the closed form at {var_name} = {target_k}",
            before=converter.from_sympy(closed_form),
            after=val_ast,
            explanation=f"Substitute {var_name} = {target_k} into the closed-form formula.",
            explanation_parts=(
                f"Substituting {var_name} = {target_k} yields ",
                InlineMath(expression=final_row_expr),
                " = ",
                InlineMath(expression=val_ast),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Evaluated closed form at {target_k} = {val_sym}.",
            ),
        )
        return ExactResult(
            query=final_query,
            value=ScalarValue(expression=val_ast),
            steps=(*cf_steps, sub_step),
        )

    iter_val, iter_steps, iter_err = _iterate_recurrence(
        seq_name,
        var_name,
        rhs_rule,
        base_cases,
        target_k=target_k,
        converter=converter,
        query=final_query,
        final_row_idx=final_idx,
    )
    if iter_err is not None or iter_val is None:
        return iter_err or UnsolvedResult(
            query=final_query,
            reason=f"Failed to iterate recurrence for '{seq_name}'.",
            reason_code=ReasonCode.INCONCLUSIVE,
            row_index=final_idx,
            steps=(),
        )
    del solver, options
    return ExactResult(
        query=final_query,
        value=ScalarValue(expression=converter.from_sympy(iter_val)),
        steps=iter_steps,
    )
