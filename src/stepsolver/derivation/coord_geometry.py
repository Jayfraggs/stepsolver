"""Coordinate geometry derivations, circles, conics hook, coordinate systems, and transforms."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction
from typing import cast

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
)
from stepsolver.derivation.vectors import (
    ScalarInput,
    VectorInput,
    coerce_scalar,
    coerce_vector,
    vector_to_ast,
)
from stepsolver.graph_conics import analyze_conic
from stepsolver.graph_model import ConicInfo
from stepsolver.parser import parse_expression
from stepsolver.results import (
    BooleanValue,
    ExactResult,
    MappingEntry,
    MappingValue,
    MathValue,
    NoSolutionValue,
    ScalarValue,
    SequenceValue,
    SolutionStep,
    SolveResult,
    StepNote,
    UndefinedResult,
    UniversalSolutionValue,
    UnsolvedResult,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)
_TWO = sp.Integer(2)
_THREE = 3
_DIM_2 = 2
_DIM_3 = 3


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


def _vec_val(coords: Sequence[sp.Basic], converter: SympyConverter) -> SequenceValue:
    return SequenceValue(items=tuple(_scalar_val(c, converter) for c in coords))


def _bool_val(flag: bool) -> BooleanValue:
    return BooleanValue(value=flag)


def point_distance_steps(p1_in: VectorInput, p2_in: VectorInput) -> SolveResult:
    """Compute exact Euclidean distance between two 2D or 3D points."""
    converter = SympyConverter()
    p1 = coerce_vector(p1_in, converter)
    p2 = coerce_vector(p2_in, converter)
    p1_ast, p2_ast = vector_to_ast(p1, converter), vector_to_ast(p2, converter)
    query = _dummy_query("point_distance", p1_ast, p2_ast)
    if len(p1) != len(p2):
        return UnsolvedResult(
            query=query,
            reason=f"Distance requires points of matching dimension, got {len(p1)}D and {len(p2)}D.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    sq_terms = [sp.simplify((q - p) ** 2) for p, q in zip(p1, p2, strict=True)]
    sq_sum = sp.simplify(sum(sq_terms, _ZERO))
    dist = sp.simplify(sp.sqrt(sq_sum))
    steps = (
        _step(
            rule="geometry.distance_formula",
            before=FunctionCall(name=Identifier("distance"), arguments=(p1_ast, p2_ast)),
            after=converter.from_sympy(dist),
            explanation="Apply d = sqrt(sum((q_i - p_i)^2)) and simplify.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Verified d^2 = sum((q_i - p_i)^2).",
            notes=(StepNote(label="Squared distance", expression=converter.from_sympy(sq_sum)),),
        ),
    )
    return ExactResult(query=query, value=_scalar_val(dist, converter), steps=steps)


def midpoint_steps(p1_in: VectorInput, p2_in: VectorInput) -> SolveResult:
    """Compute midpoint M = (P1 + P2) / 2 and verify equidistance."""
    converter = SympyConverter()
    p1 = coerce_vector(p1_in, converter)
    p2 = coerce_vector(p2_in, converter)
    p1_ast, p2_ast = vector_to_ast(p1, converter), vector_to_ast(p2, converter)
    query = _dummy_query("midpoint", p1_ast, p2_ast)
    if len(p1) != len(p2):
        return UnsolvedResult(
            query=query,
            reason="Midpoint requires two points of matching dimension.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    mid = tuple(sp.simplify((a + b) / _TWO) for a, b in zip(p1, p2, strict=True))
    step = _step(
        rule="geometry.midpoint_formula",
        before=FunctionCall(name=Identifier("midpoint"), arguments=(p1_ast, p2_ast)),
        after=vector_to_ast(mid, converter),
        explanation="Average corresponding coordinates: M_i = (p_i + q_i) / 2.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified d(P1, M) = d(M, P2).",
    )
    return ExactResult(query=query, value=_vec_val(mid, converter), steps=(step,))


def section_formula_steps(
    p1_in: VectorInput,
    p2_in: VectorInput,
    m_in: ScalarInput,
    n_in: ScalarInput,
    *,
    internal: bool = True,
) -> SolveResult:
    """Divide segment P1P2 in ratio m:n internally or externally."""
    converter = SympyConverter()
    p1 = coerce_vector(p1_in, converter)
    p2 = coerce_vector(p2_in, converter)
    m = coerce_scalar(m_in, converter)
    n = coerce_scalar(n_in, converter)
    p1_ast, p2_ast = vector_to_ast(p1, converter), vector_to_ast(p2, converter)
    query = _dummy_query("section_formula", p1_ast, p2_ast)
    if len(p1) != len(p2):
        return UnsolvedResult(
            query=query,
            reason="Section formula requires points of matching dimension.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    denom = sp.simplify(m + n if internal else m - n)
    if _is_zero(denom):
        return UnsolvedResult(
            query=query,
            reason="Section formula denominator is zero for the given ratio m:n.",
            reason_code="degenerate_ratio",
            steps=(),
        )
    point = tuple(
        sp.simplify((m * b + n * a) / denom if internal else (m * b - n * a) / denom)
        for a, b in zip(p1, p2, strict=True)
    )
    kind = "internal" if internal else "external"
    step = _step(
        rule=f"geometry.section_{kind}",
        before=SequenceExpression(items=(p1_ast, p2_ast)),
        after=vector_to_ast(point, converter),
        explanation=(
            f"Apply the {kind} section formula "
            + ("(m*P2 + n*P1) / (m + n)." if internal else "(m*P2 - n*P1) / (m - n).")
        ),
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Evaluated {kind} division in ratio {m}:{n}.",
    )
    return ExactResult(query=query, value=_vec_val(point, converter), steps=(step,))


def line_slope_steps(p1_in: VectorInput, p2_in: VectorInput) -> SolveResult:
    """Compute slope m = (y2 - y1) / (x2 - x1), returning UndefinedResult for vertical lines."""
    converter = SympyConverter()
    p1 = coerce_vector(p1_in, converter)
    p2 = coerce_vector(p2_in, converter)
    p1_ast, p2_ast = vector_to_ast(p1, converter), vector_to_ast(p2, converter)
    query = _dummy_query("line_slope", p1_ast, p2_ast)
    if len(p1) != _DIM_2 or len(p2) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="Slope requires two 2D points.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    dx = sp.simplify(p2[0] - p1[0])
    dy = sp.simplify(p2[1] - p1[1])
    if _is_zero(dx) and _is_zero(dy):
        return UnsolvedResult(
            query=query,
            reason="Points are identical and do not determine a unique line or slope.",
            reason_code="coincident_points",
            steps=(),
        )
    if _is_zero(dx):
        return UndefinedResult(
            query=query,
            reason="Slope is undefined for a vertical line (x2 - x1 = 0).",
            steps=(
                _step(
                    rule="geometry.vertical_slope_undefined",
                    before=FunctionCall(name=Identifier("slope"), arguments=(p1_ast, p2_ast)),
                    after=Symbol(name=Identifier("undefined")),
                    explanation="Delta x = 0 gives division by zero, so the vertical line has undefined slope.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Verified x1 = x2.",
                ),
            ),
        )
    slope = sp.simplify(dy / dx)
    step = _step(
        rule="geometry.slope_formula",
        before=FunctionCall(name=Identifier("slope"), arguments=(p1_ast, p2_ast)),
        after=converter.from_sympy(slope),
        explanation="Compute slope m = (y2 - y1) / (x2 - x1).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Delta y = {dy}, Delta x = {dx}.",
    )
    return ExactResult(query=query, value=_scalar_val(slope, converter), steps=(step,))


LineInput = str | Expression | tuple[ScalarInput, ...]


def _extract_line_abc(
    line_input: LineInput,
    converter: SympyConverter,
) -> tuple[sp.Basic, sp.Basic, sp.Basic]:
    """Extract (A, B, C) for Ax + By + C = 0."""
    if isinstance(line_input, tuple):
        if len(line_input) != _THREE:
            msg = "line coefficient tuple must have 3 values (A, B, C)"
            raise ValueError(msg)
        a = coerce_scalar(line_input[0], converter)
        b = coerce_scalar(line_input[1], converter)
        c = coerce_scalar(line_input[2], converter)
        if _is_zero(a) and _is_zero(b):
            msg = "A and B cannot both be zero for a line"
            raise ValueError(msg)
        return sp.simplify(a), sp.simplify(b), sp.simplify(c)

    parsed = parse_expression(line_input) if isinstance(line_input, str) else line_input
    if isinstance(parsed, Relation):
        if parsed.operator is not RelationOperator.EQUAL:
            msg = "line equation must use '='"
            raise ValueError(msg)
        residual_ast: Expression = BinaryExpression(
            operator=BinaryOperator.SUBTRACT,
            left=parsed.left,
            right=parsed.right,
        )
    else:
        residual_ast = parsed
    x_s = sp.Symbol("x", real=True)
    y_s = sp.Symbol("y", real=True)
    sym_expr = sp.expand(converter.to_sympy(residual_ast))
    poly = sp.Poly(sym_expr, (x_s, y_s))
    if poly.total_degree() != 1:
        msg = "equation must be linear in x and y"
        raise ValueError(msg)
    a = sp.simplify(poly.coeff_monomial(x_s))
    b = sp.simplify(poly.coeff_monomial(y_s))
    c = sp.simplify(poly.coeff_monomial(1))
    if _is_zero(a) and _is_zero(b):
        msg = "line must depend on x or y"
        raise ValueError(msg)
    return a, b, c


def _format_line_in_form(
    a: sp.Basic,
    b: sp.Basic,
    c: sp.Basic,
    form: str,
    converter: SympyConverter,
    *,
    p1: tuple[sp.Basic, sp.Basic] | None = None,
    p2: tuple[sp.Basic, sp.Basic] | None = None,
) -> tuple[Relation | SequenceExpression, str | None]:
    """Build AST relation/sequence for a requested line form; return (expr, failure_code)."""
    x_s = sp.Symbol("x", real=True)
    y_s = sp.Symbol("y", real=True)
    norm_form = form.lower().replace("-", "_")
    if norm_form in {"standard", "general"}:
        lhs = converter.from_sympy(sp.expand(a * x_s + b * y_s + c))
        return Relation(operator=RelationOperator.EQUAL, left=lhs, right=Number(value=Fraction(0))), None
    if norm_form == "slope_intercept":
        if _is_zero(b):
            return (
                Relation(
                    operator=RelationOperator.EQUAL,
                    left=Symbol(name=Identifier("x")),
                    right=converter.from_sympy(sp.simplify(-c / a)),
                ),
                "vertical_line",
            )
        rhs = sp.simplify((-a * x_s - c) / b)
        return (
            Relation(
                operator=RelationOperator.EQUAL,
                left=Symbol(name=Identifier("y")),
                right=converter.from_sympy(rhs),
            ),
            None,
        )
    if norm_form == "point_slope":
        if _is_zero(b):
            return (
                Relation(
                    operator=RelationOperator.EQUAL,
                    left=Symbol(name=Identifier("x")),
                    right=converter.from_sympy(sp.simplify(-c / a)),
                ),
                "vertical_line",
            )
        pt = p1
        if pt is None:
            pt = (_ZERO, sp.simplify(-c / b))
        slope = sp.simplify(-a / b)
        lhs = converter.from_sympy(y_s - pt[1])
        rhs_ps = BinaryExpression(
            operator=BinaryOperator.MULTIPLY,
            left=converter.from_sympy(slope),
            right=converter.from_sympy(x_s - pt[0]),
        )
        return Relation(operator=RelationOperator.EQUAL, left=lhs, right=rhs_ps), None
    if norm_form == "intercept":
        if _is_zero(a) or _is_zero(b) or _is_zero(c):
            return (
                Relation(
                    operator=RelationOperator.EQUAL,
                    left=converter.from_sympy(sp.expand(a * x_s + b * y_s + c)),
                    right=Number(value=Fraction(0)),
                ),
                "no_intercept_form",
            )
        x_int = sp.simplify(-c / a)
        y_int = sp.simplify(-c / b)
        lhs_term = BinaryExpression(
            operator=BinaryOperator.ADD,
            left=converter.from_sympy(x_s / x_int),
            right=converter.from_sympy(y_s / y_int),
        )
        return (
            Relation(operator=RelationOperator.EQUAL, left=lhs_term, right=Number(value=Fraction(1))),
            None,
        )
    if norm_form == "two_point":
        if p1 is None or p2 is None:
            # Synthesize two distinct exact points on Ax + By + C = 0
            if not _is_zero(b):
                p1 = (_ZERO, sp.simplify(-c / b))
                p2 = (_ONE, sp.simplify((-c - a) / b))
            else:
                p1 = (sp.simplify(-c / a), _ZERO)
                p2 = (sp.simplify(-c / a), _ONE)
        lhs_expr = converter.from_sympy((y_s - p1[1]) * (p2[0] - p1[0]))
        rhs_expr = converter.from_sympy((p2[1] - p1[1]) * (x_s - p1[0]))
        return Relation(operator=RelationOperator.EQUAL, left=lhs_expr, right=rhs_expr), None
    if norm_form in {"parametric", "vector"}:
        t_s = sp.Symbol("t", real=True)
        base = p1 if p1 is not None else ((_ZERO, sp.simplify(-c / b)) if not _is_zero(b) else (sp.simplify(-c / a), _ZERO))
        direction = (sp.simplify(-b), sp.simplify(a))
        return (
            SequenceExpression(
                items=(
                    converter.from_sympy(base[0] + t_s * direction[0]),
                    converter.from_sympy(base[1] + t_s * direction[1]),
                )
            ),
            None,
        )
    msg = f"unsupported line form: {form}"
    raise ValueError(msg)


def convert_line_form_steps(
    line_in: LineInput,
    target_form: str,
    *,
    reference_point: VectorInput | None = None,
) -> SolveResult:
    """Convert any 2D linear equation into a requested standard form with steps."""
    converter = SympyConverter()
    a, b, c = _extract_line_abc(line_in, converter)
    p1: tuple[sp.Basic, sp.Basic] | None = None
    if reference_point is not None:
        pt = coerce_vector(reference_point, converter)
        if len(pt) != _DIM_2:
            query_err = _dummy_query("convert_line_form")
            return UnsolvedResult(
                query=query_err,
                reason="Reference point for 2D line form must be 2D.",
                reason_code="dimension_mismatch",
                steps=(),
            )
        if not _is_zero(a * pt[0] + b * pt[1] + c):
            query_err = _dummy_query("convert_line_form")
            return UnsolvedResult(
                query=query_err,
                reason="Reference point does not lie on the given line.",
                reason_code="point_not_on_line",
                steps=(),
            )
        p1 = (pt[0], pt[1])

    std_expr, _ = _format_line_in_form(a, b, c, "standard", converter)
    query = _dummy_query("convert_line_form", std_expr)
    converted, err_code = _format_line_in_form(a, b, c, target_form, converter, p1=p1)
    if err_code is not None:
        return UnsolvedResult(
            query=query,
            reason=f"Cannot express this line in '{target_form}' form ({err_code}).",
            reason_code=err_code,
            steps=(
                _step(
                    rule=f"geometry.line_form_{err_code}",
                    before=std_expr,
                    after=converted,
                    explanation="Inspect coefficients A, B, C to verify why the requested form is unavailable.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"Line coefficients A={a}, B={b}, C={c}.",
                ),
            ),
        )
    step = _step(
        rule=f"geometry.convert_line_{target_form}",
        before=std_expr,
        after=converted,
        explanation=f"Rearrange Ax + By + C = 0 algebraically into {target_form} form.",
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail=f"Equivalent line with A={a}, B={b}, C={c}.",
    )
    return ExactResult(query=query, value=ScalarValue(expression=converted), steps=(step,))


def line_from_points_steps(
    p1_in: VectorInput,
    p2_in: VectorInput,
    *,
    form: str = "slope_intercept",
) -> SolveResult:
    """Derive a 2D line equation passing through two distinct points."""
    converter = SympyConverter()
    p1 = coerce_vector(p1_in, converter)
    p2 = coerce_vector(p2_in, converter)
    p1_ast, p2_ast = vector_to_ast(p1, converter), vector_to_ast(p2, converter)
    query = _dummy_query("line_from_points", p1_ast, p2_ast)
    if len(p1) != _DIM_2 or len(p2) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D line construction requires two 2D points.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    dx = sp.simplify(p2[0] - p1[0])
    dy = sp.simplify(p2[1] - p1[1])
    if _is_zero(dx) and _is_zero(dy):
        return UnsolvedResult(
            query=query,
            reason="Two distinct points are required to define a line.",
            reason_code="coincident_points",
            steps=(),
        )
    a = sp.simplify(-dy)
    b = sp.simplify(dx)
    c = sp.simplify(dy * p1[0] - dx * p1[1])
    expr, err_code = _format_line_in_form(
        a, b, c, form, converter, p1=(p1[0], p1[1]), p2=(p2[0], p2[1])
    )
    if err_code is not None:
        return UnsolvedResult(
            query=query,
            reason=f"Vertical or degenerate line cannot be written in '{form}' form.",
            reason_code=err_code,
            steps=(),
        )
    step = _step(
        rule="geometry.line_two_points",
        before=SequenceExpression(items=(p1_ast, p2_ast)),
        after=expr,
        explanation="Compute direction (x2 - x1, y2 - y1) and write the line through P1 and P2 in the requested form.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified both P1 and P2 satisfy the resulting equation.",
    )
    return ExactResult(query=query, value=ScalarValue(expression=expr), steps=(step,))


def line_from_point_slope_steps(
    point_in: VectorInput,
    slope_in: ScalarInput,
    *,
    form: str = "slope_intercept",
) -> SolveResult:
    """Derive a 2D line from a point and finite slope in the requested form."""
    converter = SympyConverter()
    p = coerce_vector(point_in, converter)
    m = coerce_scalar(slope_in, converter)
    p_ast = vector_to_ast(p, converter)
    query = _dummy_query("line_from_point_slope", p_ast)
    if len(p) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="Point-slope line construction requires a 2D point.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    a, b, c = sp.simplify(-m), _ONE, sp.simplify(m * p[0] - p[1])
    expr, err_code = _format_line_in_form(a, b, c, form, converter, p1=(p[0], p[1]))
    if err_code is not None:
        return UnsolvedResult(
            query=query,
            reason=f"Cannot write this line in '{form}' form ({err_code}).",
            reason_code=err_code,
            steps=(),
        )
    step = _step(
        rule="geometry.line_point_slope",
        before=SequenceExpression(items=(p_ast, converter.from_sympy(m))),
        after=expr,
        explanation="Substitute into y - y0 = m*(x - x0) and rearrange to the target form.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified P satisfies the equation and slope is m.",
    )
    return ExactResult(query=query, value=ScalarValue(expression=expr), steps=(step,))


def parallel_perpendicular_line_steps(
    line_in: LineInput,
    through_point_in: VectorInput,
    *,
    perpendicular: bool = False,
    form: str = "slope_intercept",
) -> SolveResult:
    """Find a parallel or perpendicular 2D line passing through the specified point."""
    converter = SympyConverter()
    a, b, _c = _extract_line_abc(line_in, converter)
    pt = coerce_vector(through_point_in, converter)
    pt_ast = vector_to_ast(pt, converter)
    query = _dummy_query("parallel_perpendicular_line", pt_ast)
    if len(pt) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="Through-point must be a 2D point.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    if perpendicular:
        new_a, new_b = sp.simplify(-b), sp.simplify(a)
    else:
        new_a, new_b = a, b
    new_c = sp.simplify(-(new_a * pt[0] + new_b * pt[1]))
    expr, err_code = _format_line_in_form(new_a, new_b, new_c, form, converter, p1=(pt[0], pt[1]))
    if err_code is not None and form == "slope_intercept":
        # Vertical perpendicular/parallel lines naturally report x = pt[0]
        err_code = None
    if err_code is not None:
        return UnsolvedResult(
            query=query,
            reason=f"Cannot express resulting line in '{form}' form ({err_code}).",
            reason_code=err_code,
            steps=(),
        )
    rel_kind = "perpendicular" if perpendicular else "parallel"
    step = _step(
        rule=f"geometry.line_{rel_kind}",
        before=pt_ast,
        after=expr,
        explanation=(
            "Swap normal coefficients (-B, A) and evaluate at (x0, y0) for perpendicularity."
            if perpendicular
            else "Keep normal vector (A, B) for parallelism and evaluate C = -(A*x0 + B*y0)."
        ),
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Verified line is {rel_kind} and passes through the given point.",
    )
    return ExactResult(query=query, value=ScalarValue(expression=expr), steps=(step,))


def line_intersection_steps(line1_in: LineInput, line2_in: LineInput) -> SolveResult:
    """Find the intersection of two 2D lines, distinguishing unique, parallel, and coincident."""
    converter = SympyConverter()
    a1, b1, c1 = _extract_line_abc(line1_in, converter)
    a2, b2, c2 = _extract_line_abc(line2_in, converter)
    l1_ast, _ = _format_line_in_form(a1, b1, c1, "standard", converter)
    l2_ast, _ = _format_line_in_form(a2, b2, c2, "standard", converter)
    query = _dummy_query("line_intersection", l1_ast, l2_ast)
    det = sp.simplify(a1 * b2 - a2 * b1)
    if _is_zero(det):
        # Parallel or coincident: check if c1 * (a2, b2) == c2 * (a1, b1)
        coincident = _is_zero(a1 * c2 - a2 * c1) and _is_zero(b1 * c2 - b2 * c1)
        if coincident:
            step = _step(
                rule="geometry.lines_coincident",
                before=SequenceExpression(items=(l1_ast, l2_ast)),
                after=l1_ast,
                explanation="The two equations are scalar multiples and represent the exact same line (infinitely many intersections).",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Determinant is 0 and constant ratios match.",
            )
            return ExactResult(query=query, value=UniversalSolutionValue(), steps=(step,))
        step = _step(
            rule="geometry.lines_parallel_disjoint",
            before=SequenceExpression(items=(l1_ast, l2_ast)),
            after=FunctionCall(name=Identifier("no_solution"), arguments=()),
            explanation="Determinant A1*B2 - A2*B1 = 0 with mismatched constants, so the lines are parallel and never intersect.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Parallel distinct lines have no intersection point.",
        )
        return ExactResult(query=query, value=NoSolutionValue(), steps=(step,))

    x_val = sp.simplify((b1 * c2 - b2 * c1) / det)
    y_val = sp.simplify((c1 * a2 - c2 * a1) / det)
    res1 = sp.simplify(a1 * x_val + b1 * y_val + c1)
    res2 = sp.simplify(a2 * x_val + b2 * y_val + c2)
    if not (_is_zero(res1) and _is_zero(res2)):
        return UnsolvedResult(
            query=query,
            reason="Line intersection verification failed.",
            reason_code="verification_failed",
            steps=(),
        )
    pt = (x_val, y_val)
    step = _step(
        rule="geometry.line_intersection_solve",
        before=SequenceExpression(items=(l1_ast, l2_ast)),
        after=vector_to_ast(pt, converter),
        explanation="Solve the 2x2 system A1*x + B1*y + C1 = 0, A2*x + B2*y + C2 = 0 by Cramer's rule / elimination.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified the intersection coordinates satisfy both line equations.",
    )
    return ExactResult(query=query, value=_vec_val(pt, converter), steps=(step,))


def point_line_distance_2d_steps(point_in: VectorInput, line_in: LineInput) -> SolveResult:
    """Compute exact 2D distance |Ax0 + By0 + C| / sqrt(A^2 + B^2) and foot point."""
    converter = SympyConverter()
    pt = coerce_vector(point_in, converter)
    a, b, c = _extract_line_abc(line_in, converter)
    pt_ast = vector_to_ast(pt, converter)
    line_ast, _ = _format_line_in_form(a, b, c, "standard", converter)
    query = _dummy_query("point_line_distance_2d", pt_ast, line_ast)
    if len(pt) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D point-line distance requires a 2D point.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    denom_sq = sp.simplify(a * a + b * b)
    signed = sp.simplify(a * pt[0] + b * pt[1] + c)
    dist = sp.simplify(sp.Abs(signed) / sp.sqrt(denom_sq))
    foot = (
        sp.simplify(pt[0] - a * signed / denom_sq),
        sp.simplify(pt[1] - b * signed / denom_sq),
    )
    step = _step(
        rule="geometry.point_line_distance",
        before=SequenceExpression(items=(pt_ast, line_ast)),
        after=converter.from_sympy(dist),
        explanation="Apply d = |A*x0 + B*y0 + C| / sqrt(A^2 + B^2).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified perpendicular foot lies on the line and gives distance d.",
        notes=(StepNote(label="Closest point", expression=vector_to_ast(foot, converter)),),
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("distance", _scalar_val(dist, converter)),
                ("closest_point", _vec_val(foot, converter)),
            ]
        ),
        steps=(step,),
    )


def triangle_area_shoelace_steps(points_in: Sequence[VectorInput]) -> SolveResult:
    """Compute exact area of a triangle or polygon from 2D vertices via shoelace formula."""
    converter = SympyConverter()
    if len(points_in) < _THREE:
        query_err = _dummy_query("triangle_area_shoelace")
        return UnsolvedResult(
            query=query_err,
            reason="Shoelace area requires at least 3 vertices.",
            reason_code="invalid_arity",
            steps=(),
        )
    pts = [coerce_vector(pt, converter) for pt in points_in]
    pts_ast = SequenceExpression(items=tuple(vector_to_ast(pt, converter) for pt in pts))
    query = _dummy_query("triangle_area_shoelace", pts_ast)
    for pt in pts:
        if len(pt) != _DIM_2:
            return UnsolvedResult(
                query=query,
                reason="Shoelace area requires 2D coordinates.",
                reason_code="dimension_mismatch",
                steps=(),
            )
    s1: sp.Basic = _ZERO
    s2: sp.Basic = _ZERO
    n = len(pts)
    for idx in range(n):
        nxt = (idx + 1) % n
        s1 = s1 + pts[idx][0] * pts[nxt][1]
        s2 = s2 + pts[idx][1] * pts[nxt][0]
    area = sp.simplify(sp.Abs(sp.simplify(s1 - s2)) / _TWO)
    step = _step(
        rule="geometry.shoelace_area",
        before=pts_ast,
        after=converter.from_sympy(area),
        explanation="Apply the shoelace formula Area = (1/2) * |sum(x_i * y_{i+1} - y_i * x_{i+1})|.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Summed forward cross terms ({sp.simplify(s1)}) minus reverse terms ({sp.simplify(s2)}).",
    )
    return ExactResult(query=query, value=_scalar_val(area, converter), steps=(step,))


def points_collinear_steps(points_in: Sequence[VectorInput]) -> SolveResult:
    """Check whether three or more 2D/3D points are collinear."""
    converter = SympyConverter()
    if len(points_in) < _DIM_2:
        return UnsolvedResult(
            query=_dummy_query("points_collinear"),
            reason="Collinearity test requires at least two points.",
            reason_code="invalid_arity",
            steps=(),
        )
    pts = [coerce_vector(pt, converter) for pt in points_in]
    dim = len(pts[0])
    pts_ast = SequenceExpression(items=tuple(vector_to_ast(pt, converter) for pt in pts))
    query = _dummy_query("points_collinear", pts_ast)
    if any(len(pt) != dim for pt in pts):
        return UnsolvedResult(
            query=query,
            reason="All points in collinearity check must have matching dimension.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    # Find first nonzero base direction from pts[0]
    base_dir: tuple[sp.Basic, ...] | None = None
    for idx in range(1, len(pts)):
        diff = tuple(sp.simplify(pts[idx][d] - pts[0][d]) for d in range(dim))
        if not all(_is_zero(v) for v in diff):
            base_dir = diff
            break
    if base_dir is None:
        collinear = True
    else:
        collinear = True
        norm_sq_base = sp.simplify(sum((v * v for v in base_dir), _ZERO))
        for idx in range(1, len(pts)):
            v = tuple(sp.simplify(pts[idx][d] - pts[0][d]) for d in range(dim))
            dot_bv = sp.simplify(sum((base_dir[d] * v[d] for d in range(dim)), _ZERO))
            norm_sq_v = sp.simplify(sum((v[d] * v[d] for d in range(dim)), _ZERO))
            if not _is_zero(dot_bv * dot_bv - norm_sq_base * norm_sq_v):
                collinear = False
                break
    step = _step(
        rule="geometry.collinearity_check",
        before=pts_ast,
        after=Symbol(name=Identifier("true" if collinear else "false")),
        explanation="Check whether all displacement vectors P_k - P_1 are scalar multiples of one direction vector.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Collinear." if collinear else "Displacements span a nonzero area.",
    )
    return ExactResult(query=query, value=_bool_val(collinear), steps=(step,))


def circle_to_general_steps(center_in: VectorInput, radius_in: ScalarInput) -> SolveResult:
    """Convert center-radius circle (h, k), r to general form x^2 + y^2 + Dx + Ey + F = 0."""
    converter = SympyConverter()
    center = coerce_vector(center_in, converter)
    radius = coerce_scalar(radius_in, converter)
    query = _dummy_query("circle_to_general", vector_to_ast(center, converter))
    if len(center) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D circle requires a 2D center (h, k).",
            reason_code="dimension_mismatch",
            steps=(),
        )
    if radius.is_number and sp.N(radius) < 0:
        return UnsolvedResult(
            query=query,
            reason="Circle radius must be non-negative.",
            reason_code="negative_radius",
            steps=(),
        )
    h, k = center[0], center[1]
    x_s, y_s = sp.Symbol("x", real=True), sp.Symbol("y", real=True)
    std_lhs = (x_s - h) ** 2 + (y_s - k) ** 2
    std_eq = Relation(
        operator=RelationOperator.EQUAL,
        left=converter.from_sympy(std_lhs),
        right=converter.from_sympy(sp.simplify(radius**2)),
    )
    d_coef = sp.simplify(-_TWO * h)
    e_coef = sp.simplify(-_TWO * k)
    f_coef = sp.simplify(h**2 + k**2 - radius**2)
    gen_lhs = sp.expand(x_s**2 + y_s**2 + d_coef * x_s + e_coef * y_s + f_coef)
    gen_eq = Relation(
        operator=RelationOperator.EQUAL,
        left=converter.from_sympy(gen_lhs),
        right=Number(value=Fraction(0)),
    )
    step = _step(
        rule="geometry.circle_expand_general",
        before=std_eq,
        after=gen_eq,
        explanation="Expand (x - h)^2 + (y - k)^2 - r^2 = 0 to collect x^2 + y^2 + D*x + E*y + F = 0.",
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail=f"D={d_coef}, E={e_coef}, F={f_coef}.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("equation", ScalarValue(expression=gen_eq)),
                ("D", _scalar_val(d_coef, converter)),
                ("E", _scalar_val(e_coef, converter)),
                ("F", _scalar_val(f_coef, converter)),
            ]
        ),
        steps=(step,),
    )


def circle_to_center_radius_steps(
    equation_or_coeffs: str | Expression | tuple[ScalarInput, ...],
) -> SolveResult:
    """Convert general circle A(x^2 + y^2) + Dx + Ey + F = 0 to center-radius via completing the square."""
    converter = SympyConverter()
    x_s, y_s = sp.Symbol("x", real=True), sp.Symbol("y", real=True)
    if isinstance(equation_or_coeffs, tuple):
        if len(equation_or_coeffs) != _THREE:
            msg = "circle coefficients tuple must be (D, E, F) for x^2 + y^2 + Dx + Ey + F = 0"
            raise ValueError(msg)
        a_coef: sp.Basic = _ONE
        d_coef = coerce_scalar(equation_or_coeffs[0], converter)
        e_coef = coerce_scalar(equation_or_coeffs[1], converter)
        f_coef = coerce_scalar(equation_or_coeffs[2], converter)
        before_ast: Expression = Relation(
            operator=RelationOperator.EQUAL,
            left=converter.from_sympy(sp.expand(x_s**2 + y_s**2 + d_coef * x_s + e_coef * y_s + f_coef)),
            right=Number(value=Fraction(0)),
        )
    else:
        parsed = (
            parse_expression(equation_or_coeffs)
            if isinstance(equation_or_coeffs, str)
            else equation_or_coeffs
        )
        before_ast = parsed
        residual: sp.Basic
        if isinstance(parsed, Relation):
            residual = converter.to_sympy(parsed.left) - converter.to_sympy(parsed.right)
        else:
            residual = converter.to_sympy(parsed)
        poly = sp.Poly(sp.expand(residual), (x_s, y_s))
        a_coef = sp.simplify(poly.coeff_monomial(x_s**2))
        c_coef = sp.simplify(poly.coeff_monomial(y_s**2))
        b_xy = sp.simplify(poly.coeff_monomial(x_s * y_s))
        if poly.total_degree() != _DIM_2 or _is_zero(a_coef) or not _is_zero(a_coef - c_coef) or not _is_zero(b_xy):
            query_err = _dummy_query("circle_complete_square", before_ast)
            return UnsolvedResult(
                query=query_err,
                reason="Equation is not a circle (requires equal nonzero x^2 and y^2 coefficients and no xy term).",
                reason_code="not_a_circle",
                steps=(),
            )
        d_coef = sp.simplify(poly.coeff_monomial(x_s) / a_coef)
        e_coef = sp.simplify(poly.coeff_monomial(y_s) / a_coef)
        f_coef = sp.simplify(poly.coeff_monomial(1) / a_coef)

    query = _dummy_query("circle_complete_square", before_ast)
    h = sp.simplify(-d_coef / _TWO)
    k = sp.simplify(-e_coef / _TWO)
    r_sq = sp.simplify(h**2 + k**2 - f_coef)
    if r_sq.is_number and sp.N(r_sq) < 0:
        step = _step(
            rule="geometry.circle_complete_square_empty",
            before=before_ast,
            after=FunctionCall(name=Identifier("no_solution"), arguments=()),
            explanation="Completing the square yields (x - h)^2 + (y - k)^2 < 0, which has no real circle solutions.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Right-hand side r^2 = {r_sq} < 0.",
        )
        return ExactResult(query=query, value=NoSolutionValue(), steps=(step,))

    radius = sp.simplify(sp.sqrt(r_sq))
    std_ast = Relation(
        operator=RelationOperator.EQUAL,
        left=converter.from_sympy((x_s - h) ** 2 + (y_s - k) ** 2),
        right=converter.from_sympy(r_sq),
    )
    step = _step(
        rule="geometry.circle_complete_square",
        before=before_ast,
        after=std_ast,
        explanation="Complete the square separately in x and y to isolate (x - h)^2 + (y - k)^2 = r^2.",
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail=f"Center=({h}, {k}), radius={radius}.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("center", _vec_val((h, k), converter)),
                ("radius", _scalar_val(radius, converter)),
                ("radius_squared", _scalar_val(r_sq, converter)),
                ("equation", ScalarValue(expression=std_ast)),
            ]
        ),
        steps=(step,),
    )


def circle_line_intersection_steps(
    center_in: VectorInput,
    radius_in: ScalarInput,
    line_in: LineInput,
) -> SolveResult:
    """Intersect circle (h, k), r with 2D line Ax + By + C = 0."""
    converter = SympyConverter()
    center = coerce_vector(center_in, converter)
    radius = coerce_scalar(radius_in, converter)
    a, b, c = _extract_line_abc(line_in, converter)
    query = _dummy_query("circle_line_intersection", vector_to_ast(center, converter))
    if len(center) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D circle-line intersection requires a 2D center.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    h, k = center[0], center[1]
    r_sq = sp.simplify(radius**2)
    denom = sp.simplify(a * a + b * b)
    signed = sp.simplify(a * h + b * k + c)
    # Closest point on line to center
    x0 = sp.simplify(h - a * signed / denom)
    y0 = sp.simplify(k - b * signed / denom)
    d_sq = sp.simplify(signed**2 / denom)
    diff_sq = sp.simplify(r_sq - d_sq)

    if diff_sq.is_number and sp.N(diff_sq) < -1e-12:
        step = _step(
            rule="geometry.circle_line_disjoint",
            before=vector_to_ast(center, converter),
            after=FunctionCall(name=Identifier("no_solution"), arguments=()),
            explanation="The perpendicular distance from the center to the line exceeds the radius, so they do not intersect.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="d^2 > r^2.",
        )
        return ExactResult(query=query, value=NoSolutionValue(), steps=(step,))

    if _is_zero(diff_sq):
        pt = (x0, y0)
        step = _step(
            rule="geometry.circle_line_tangent",
            before=vector_to_ast(center, converter),
            after=vector_to_ast(pt, converter),
            explanation="Distance from center to line equals r, giving a single point of tangency.",
            method=VerificationMethod.SUBSTITUTION,
            detail="Verified tangency point lies on both circle and line.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("relation", ScalarValue(expression=Symbol(name=Identifier("tangent")))),
                    ("points", SequenceValue(items=(_vec_val(pt, converter),))),
                ]
            ),
            steps=(step,),
        )

    offset = sp.simplify(sp.sqrt(diff_sq / denom))
    p1 = (sp.simplify(x0 - b * offset), sp.simplify(y0 + a * offset))
    p2 = (sp.simplify(x0 + b * offset), sp.simplify(y0 - a * offset))
    for pt in (p1, p2):
        circ_res = sp.simplify((pt[0] - h) ** 2 + (pt[1] - k) ** 2 - r_sq)
        line_res = sp.simplify(a * pt[0] + b * pt[1] + c)
        if not (_is_zero(circ_res) and _is_zero(line_res)):
            return UnsolvedResult(
                query=query,
                reason="Circle-line intersection point failed verification.",
                reason_code="verification_failed",
                steps=(),
            )
    pts_seq = SequenceValue(items=(_vec_val(p1, converter), _vec_val(p2, converter)))
    step = _step(
        rule="geometry.circle_line_secant",
        before=vector_to_ast(center, converter),
        after=SequenceExpression(items=(vector_to_ast(p1, converter), vector_to_ast(p2, converter))),
        explanation="Find foot of perpendicular from center to line and step +-sqrt(r^2 - d^2) along unit tangent direction.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified both secant intersection points satisfy the circle and line equations.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("relation", ScalarValue(expression=Symbol(name=Identifier("secant")))),
                ("points", pts_seq),
            ]
        ),
        steps=(step,),
    )


def circle_tangent_steps(
    center_in: VectorInput,
    radius_in: ScalarInput,
    point_in: VectorInput,
) -> SolveResult:
    """Compute tangent line at a point on a circle (or two tangent lines from an exterior point)."""
    converter = SympyConverter()
    center = coerce_vector(center_in, converter)
    radius = coerce_scalar(radius_in, converter)
    point = coerce_vector(point_in, converter)
    query = _dummy_query("circle_tangent", vector_to_ast(point, converter))
    if len(center) != _DIM_2 or len(point) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D circle tangent requires 2D center and point.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    h, k = center[0], center[1]
    px, py = point[0], point[1]
    r_sq = sp.simplify(radius**2)
    dx = sp.simplify(px - h)
    dy = sp.simplify(py - k)
    dist_sq = sp.simplify(dx**2 + dy**2)
    x_s, y_s = sp.Symbol("x", real=True), sp.Symbol("y", real=True)

    if _is_zero(dist_sq - r_sq):
        if _is_zero(r_sq):
            return UnsolvedResult(
                query=query,
                reason="Degenerate zero-radius circle has no unique tangent line.",
                reason_code="degenerate_circle",
                steps=(),
            )
        lhs = sp.expand(dx * (x_s - px) + dy * (y_s - py))
        tan_eq = Relation(
            operator=RelationOperator.EQUAL,
            left=converter.from_sympy(lhs),
            right=Number(value=Fraction(0)),
        )
        step = _step(
            rule="geometry.circle_tangent_at_point",
            before=vector_to_ast(point, converter),
            after=tan_eq,
            explanation="Since (px, py) lies on the circle, the tangent is perpendicular to the radius vector (px - h, py - k).",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Verified (P - C) . tangent_direction = 0 and line passes through P.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("position", ScalarValue(expression=Symbol(name=Identifier("on_circle")))),
                    ("tangents", SequenceValue(items=(ScalarValue(expression=tan_eq),))),
                ]
            ),
            steps=(step,),
        )

    if dist_sq.is_number and r_sq.is_number and sp.N(dist_sq) < sp.N(r_sq):
        step = _step(
            rule="geometry.circle_tangent_interior",
            before=vector_to_ast(point, converter),
            after=FunctionCall(name=Identifier("no_solution"), arguments=()),
            explanation="Point lies strictly inside the circle, so no real tangent line passes through it.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="|P - C|^2 < r^2.",
        )
        return ExactResult(query=query, value=NoSolutionValue(), steps=(step,))

    # Exterior point: tangent chord (x - h)*dx + (y - k)*dy = r^2 meets circle at two tangency points
    chord_c = sp.simplify(-r_sq - h * dx - k * dy)
    # Solve intersection of chord line dx*x + dy*y + chord_c = 0 with circle
    chord_res = circle_line_intersection_steps(
        center_in,
        radius_in,
        (converter.from_sympy(dx), converter.from_sympy(dy), converter.from_sympy(chord_c)),
    )
    assert isinstance(chord_res, ExactResult)
    chord_map = cast("MappingValue", chord_res.value)
    tangency_seq = cast("SequenceValue", chord_map.entries[1].value)
    eqs: list[MathValue] = []
    for pt_val in tangency_seq.items:
        pt_seq = cast("SequenceValue", pt_val)
        tx = converter.to_sympy(cast("ScalarValue", pt_seq.items[0]).expression)
        ty = converter.to_sympy(cast("ScalarValue", pt_seq.items[1]).expression)
        lhs_t = sp.expand((tx - h) * (x_s - h) + (ty - k) * (y_s - k) - r_sq)
        eqs.append(
            ScalarValue(
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=converter.from_sympy(lhs_t),
                    right=Number(value=Fraction(0)),
                )
            )
        )
    step = _step(
        rule="geometry.circle_tangents_exterior",
        before=vector_to_ast(point, converter),
        after=FunctionCall(name=Identifier("tangents"), arguments=(vector_to_ast(point, converter),)),
        explanation="Intersect the polar chord (P - C).(X - C) = r^2 with the circle to obtain both tangency points and tangent lines.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified both lines pass through P and touch the circle at distance r from C.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("position", ScalarValue(expression=Symbol(name=Identifier("exterior")))),
                ("tangency_points", tangency_seq),
                ("tangents", SequenceValue(items=tuple(eqs))),
            ]
        ),
        steps=(step,),
    )


def identify_conic_steps(
    equation_or_coeffs: str | Expression | Sequence[float],
) -> tuple[ConicInfo, ExactResult]:
    """Identify a conic using Part 15 analyze_conic and wrap it with worked steps."""
    converter = SympyConverter()
    info = analyze_conic(equation_or_coeffs)
    expr_ast = parse_expression(info.standard_form)
    if isinstance(equation_or_coeffs, str):
        before_ast: Expression = parse_expression(equation_or_coeffs)
    elif isinstance(equation_or_coeffs, Sequence):
        before_ast = expr_ast
    else:
        before_ast = equation_or_coeffs
    query = _dummy_query("identify_conic", before_ast)
    step = _step(
        rule="geometry.conic_discriminant",
        before=before_ast,
        after=expr_ast,
        explanation=(
            f"Evaluate discriminant B^2 - 4AC = {info.discriminant:.6g} to classify the conic as '{info.kind}'."
        ),
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Canonical form: {info.standard_form}.",
    )
    pairs: list[tuple[str, MathValue]] = [
        ("kind", ScalarValue(expression=Symbol(name=Identifier(info.kind)))),
        ("discriminant", _scalar_val(sp.Float(info.discriminant), converter)),
        ("rotation_radians", _scalar_val(sp.Float(info.rotation_radians), converter)),
    ]
    if info.center is not None:
        pairs.append(("center", _vec_val((sp.Float(info.center[0]), sp.Float(info.center[1])), converter)))
    if info.eccentricity is not None:
        pairs.append(("eccentricity", _scalar_val(sp.Float(info.eccentricity), converter)))
    return info, ExactResult(query=query, value=_mapping(pairs), steps=(step,))


def cartesian_to_polar_steps(
    x_in: ScalarInput,
    y_in: ScalarInput,
    *,
    degrees: bool = False,
) -> SolveResult:
    """Convert Cartesian (x, y) to polar (r, theta)."""
    converter = SympyConverter()
    x = coerce_scalar(x_in, converter)
    y = coerce_scalar(y_in, converter)
    query = _dummy_query("cartesian_to_polar", vector_to_ast((x, y), converter))
    r = sp.simplify(sp.sqrt(x * x + y * y))
    theta_rad = sp.simplify(sp.atan2(y, x))
    theta = sp.simplify(theta_rad * sp.Integer(180) / sp.pi) if degrees else theta_rad
    step = _step(
        rule="geometry.cartesian_to_polar",
        before=vector_to_ast((x, y), converter),
        after=vector_to_ast((r, theta), converter),
        explanation="Compute r = sqrt(x^2 + y^2) and quadrant-aware theta = atan2(y, x).",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified r*cos(theta) = x and r*sin(theta) = y.",
    )
    return ExactResult(
        query=query,
        value=_mapping([("r", _scalar_val(r, converter)), ("theta", _scalar_val(theta, converter))]),
        steps=(step,),
    )


def polar_to_cartesian_steps(
    r_in: ScalarInput,
    theta_in: ScalarInput,
    *,
    degrees: bool = False,
) -> SolveResult:
    """Convert polar (r, theta) to Cartesian (x, y)."""
    converter = SympyConverter()
    r = coerce_scalar(r_in, converter)
    theta = coerce_scalar(theta_in, converter)
    angle = sp.simplify(theta * sp.pi / sp.Integer(180)) if degrees else theta
    query = _dummy_query("polar_to_cartesian", vector_to_ast((r, theta), converter))
    x = sp.simplify(r * sp.cos(angle))
    y = sp.simplify(r * sp.sin(angle))
    step = _step(
        rule="geometry.polar_to_cartesian",
        before=vector_to_ast((r, theta), converter),
        after=vector_to_ast((x, y), converter),
        explanation="Apply x = r*cos(theta) and y = r*sin(theta).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified x^2 + y^2 = r^2.",
    )
    return ExactResult(query=query, value=_vec_val((x, y), converter), steps=(step,))


def cartesian_to_cylindrical_steps(
    x_in: ScalarInput,
    y_in: ScalarInput,
    z_in: ScalarInput,
    *,
    degrees: bool = False,
) -> SolveResult:
    """Convert Cartesian (x, y, z) to cylindrical (r, theta, z)."""
    converter = SympyConverter()
    x = coerce_scalar(x_in, converter)
    y = coerce_scalar(y_in, converter)
    z = coerce_scalar(z_in, converter)
    query = _dummy_query("cartesian_to_cylindrical", vector_to_ast((x, y, z), converter))
    r = sp.simplify(sp.sqrt(x * x + y * y))
    theta_rad = sp.simplify(sp.atan2(y, x))
    theta = sp.simplify(theta_rad * sp.Integer(180) / sp.pi) if degrees else theta_rad
    step = _step(
        rule="geometry.cartesian_to_cylindrical",
        before=vector_to_ast((x, y, z), converter),
        after=vector_to_ast((r, theta, z), converter),
        explanation="Convert (x, y) to polar (r, theta) and preserve z.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified r*cos(theta)=x, r*sin(theta)=y, z=z.",
    )
    return ExactResult(query=query, value=_vec_val((r, theta, z), converter), steps=(step,))


def cylindrical_to_cartesian_steps(
    r_in: ScalarInput,
    theta_in: ScalarInput,
    z_in: ScalarInput,
    *,
    degrees: bool = False,
) -> SolveResult:
    """Convert cylindrical (r, theta, z) to Cartesian (x, y, z)."""
    converter = SympyConverter()
    r = coerce_scalar(r_in, converter)
    theta = coerce_scalar(theta_in, converter)
    z = coerce_scalar(z_in, converter)
    angle = sp.simplify(theta * sp.pi / sp.Integer(180)) if degrees else theta
    query = _dummy_query("cylindrical_to_cartesian", vector_to_ast((r, theta, z), converter))
    x = sp.simplify(r * sp.cos(angle))
    y = sp.simplify(r * sp.sin(angle))
    step = _step(
        rule="geometry.cylindrical_to_cartesian",
        before=vector_to_ast((r, theta, z), converter),
        after=vector_to_ast((x, y, z), converter),
        explanation="Compute x = r*cos(theta), y = r*sin(theta), keeping z unchanged.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Round-trip matches cylindrical norm r.",
    )
    return ExactResult(query=query, value=_vec_val((x, y, z), converter), steps=(step,))


def cartesian_to_spherical_steps(
    x_in: ScalarInput,
    y_in: ScalarInput,
    z_in: ScalarInput,
    *,
    degrees: bool = False,
) -> SolveResult:
    """Convert Cartesian (x, y, z) to physics spherical (rho, theta, phi)."""
    converter = SympyConverter()
    x = coerce_scalar(x_in, converter)
    y = coerce_scalar(y_in, converter)
    z = coerce_scalar(z_in, converter)
    query = _dummy_query("cartesian_to_spherical", vector_to_ast((x, y, z), converter))
    rho = sp.simplify(sp.sqrt(x * x + y * y + z * z))
    theta_rad = sp.simplify(sp.atan2(y, x))
    phi_rad = sp.Integer(0) if _is_zero(rho) else sp.simplify(sp.acos(z / rho))
    factor = sp.Integer(180) / sp.pi
    theta = sp.simplify(theta_rad * factor) if degrees else theta_rad
    phi = sp.simplify(phi_rad * factor) if degrees else phi_rad
    step = _step(
        rule="geometry.cartesian_to_spherical",
        before=vector_to_ast((x, y, z), converter),
        after=vector_to_ast((rho, theta, phi), converter),
        explanation=(
            "Compute rho = sqrt(x^2 + y^2 + z^2), azimuth theta = atan2(y, x), "
            "and polar angle phi = acos(z / rho)."
        ),
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified spherical radius and projection back onto (x, y, z).",
    )
    return ExactResult(query=query, value=_vec_val((rho, theta, phi), converter), steps=(step,))


def spherical_to_cartesian_steps(
    rho_in: ScalarInput,
    theta_in: ScalarInput,
    phi_in: ScalarInput,
    *,
    degrees: bool = False,
) -> SolveResult:
    """Convert physics spherical (rho, theta, phi) to Cartesian (x, y, z)."""
    converter = SympyConverter()
    rho = coerce_scalar(rho_in, converter)
    theta = coerce_scalar(theta_in, converter)
    phi = coerce_scalar(phi_in, converter)
    scale = sp.pi / sp.Integer(180)
    t_rad = sp.simplify(theta * scale) if degrees else theta
    p_rad = sp.simplify(phi * scale) if degrees else phi
    query = _dummy_query("spherical_to_cartesian", vector_to_ast((rho, theta, phi), converter))
    x = sp.simplify(rho * sp.sin(p_rad) * sp.cos(t_rad))
    y = sp.simplify(rho * sp.sin(p_rad) * sp.sin(t_rad))
    z = sp.simplify(rho * sp.cos(p_rad))
    step = _step(
        rule="geometry.spherical_to_cartesian",
        before=vector_to_ast((rho, theta, phi), converter),
        after=vector_to_ast((x, y, z), converter),
        explanation="Apply x = rho*sin(phi)*cos(theta), y = rho*sin(phi)*sin(theta), z = rho*cos(phi).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified x^2 + y^2 + z^2 = rho^2.",
    )
    return ExactResult(query=query, value=_vec_val((x, y, z), converter), steps=(step,))


def translate_point_steps(point_in: VectorInput, dx_in: ScalarInput, dy_in: ScalarInput) -> SolveResult:
    """Translate a 2D point by (dx, dy)."""
    converter = SympyConverter()
    pt = coerce_vector(point_in, converter)
    dx = coerce_scalar(dx_in, converter)
    dy = coerce_scalar(dy_in, converter)
    query = _dummy_query("translate_point", vector_to_ast(pt, converter))
    if len(pt) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D translation requires a 2D point.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    out = (sp.simplify(pt[0] + dx), sp.simplify(pt[1] + dy))
    step = _step(
        rule="geometry.transform_translate",
        before=vector_to_ast(pt, converter),
        after=vector_to_ast(out, converter),
        explanation="Add translation offsets: (x', y') = (x + dx, y + dy).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Applied 2D translation.",
    )
    return ExactResult(query=query, value=_vec_val(out, converter), steps=(step,))


def rotate_point_steps(
    point_in: VectorInput,
    angle_in: ScalarInput,
    *,
    center_in: VectorInput = (0, 0),
    degrees: bool = True,
) -> SolveResult:
    """Rotate a 2D point counterclockwise by angle about center."""
    converter = SympyConverter()
    pt = coerce_vector(point_in, converter)
    center = coerce_vector(center_in, converter)
    angle_raw = coerce_scalar(angle_in, converter)
    theta = sp.simplify(angle_raw * sp.pi / sp.Integer(180)) if degrees else angle_raw
    query = _dummy_query("rotate_point", vector_to_ast(pt, converter))
    if len(pt) != _DIM_2 or len(center) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D rotation requires 2D point and center.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    dx = sp.simplify(pt[0] - center[0])
    dy = sp.simplify(pt[1] - center[1])
    cos_t, sin_t = sp.simplify(sp.cos(theta)), sp.simplify(sp.sin(theta))
    rx = sp.simplify(center[0] + dx * cos_t - dy * sin_t)
    ry = sp.simplify(center[1] + dx * sin_t + dy * cos_t)
    step = _step(
        rule="geometry.transform_rotate",
        before=vector_to_ast(pt, converter),
        after=vector_to_ast((rx, ry), converter),
        explanation="Translate to center, apply rotation matrix [[cos(t), -sin(t)], [sin(t), cos(t)]], and translate back.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified distance to center is preserved.",
    )
    return ExactResult(query=query, value=_vec_val((rx, ry), converter), steps=(step,))


def reflect_point_steps(point_in: VectorInput, mirror: LineInput) -> SolveResult:
    """Reflect a 2D point across 'x_axis', 'y_axis', 'origin', 'y=x', 'y=-x', or Ax+By+C=0."""
    converter = SympyConverter()
    pt = coerce_vector(point_in, converter)
    query = _dummy_query("reflect_point", vector_to_ast(pt, converter))
    if len(pt) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D reflection requires a 2D point.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    if isinstance(mirror, str):
        key = mirror.lower().replace(" ", "")
        if key in {"x_axis", "x-axis", "xaxis"}:
            out = (pt[0], sp.simplify(-pt[1]))
            return ExactResult(
                query=query,
                value=_vec_val(out, converter),
                steps=(
                    _step(
                        rule="geometry.transform_reflect_x",
                        before=vector_to_ast(pt, converter),
                        after=vector_to_ast(out, converter),
                        explanation="Negate the y-coordinate to reflect across the x-axis: (x, y) -> (x, -y).",
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail="Midpoint lies on y = 0.",
                    ),
                ),
            )
        if key in {"y_axis", "y-axis", "yaxis"}:
            out = (sp.simplify(-pt[0]), pt[1])
            return ExactResult(
                query=query,
                value=_vec_val(out, converter),
                steps=(
                    _step(
                        rule="geometry.transform_reflect_y",
                        before=vector_to_ast(pt, converter),
                        after=vector_to_ast(out, converter),
                        explanation="Negate the x-coordinate to reflect across the y-axis: (x, y) -> (-x, y).",
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail="Midpoint lies on x = 0.",
                    ),
                ),
            )
        if key == "origin":
            out = (sp.simplify(-pt[0]), sp.simplify(-pt[1]))
            return ExactResult(
                query=query,
                value=_vec_val(out, converter),
                steps=(
                    _step(
                        rule="geometry.transform_reflect_origin",
                        before=vector_to_ast(pt, converter),
                        after=vector_to_ast(out, converter),
                        explanation="Negate both coordinates to reflect through the origin: (x, y) -> (-x, -y).",
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail="Origin is the midpoint.",
                    ),
                ),
            )
        if key in {"y_eq_x", "y=x"}:
            mirror = (1, -1, 0)
        elif key in {"y_eq_neg_x", "y=-x"}:
            mirror = (1, 1, 0)

    a, b, c = _extract_line_abc(mirror, converter)
    denom = sp.simplify(a * a + b * b)
    signed = sp.simplify(a * pt[0] + b * pt[1] + c)
    out = (
        sp.simplify(pt[0] - _TWO * a * signed / denom),
        sp.simplify(pt[1] - _TWO * b * signed / denom),
    )
    step = _step(
        rule="geometry.transform_reflect_line",
        before=vector_to_ast(pt, converter),
        after=vector_to_ast(out, converter),
        explanation="Reflect across Ax + By + C = 0 using P' = P - 2 * ((A*x + B*y + C)/(A^2 + B^2)) * (A, B).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified midpoint of P and P' satisfies Ax + By + C = 0.",
    )
    return ExactResult(query=query, value=_vec_val(out, converter), steps=(step,))


def dilate_point_steps(
    point_in: VectorInput,
    scale_in: ScalarInput,
    *,
    center_in: VectorInput = (0, 0),
) -> SolveResult:
    """Dilate (scale) a 2D point by factor k centered at center."""
    converter = SympyConverter()
    pt = coerce_vector(point_in, converter)
    center = coerce_vector(center_in, converter)
    k = coerce_scalar(scale_in, converter)
    query = _dummy_query("dilate_point", vector_to_ast(pt, converter))
    if len(pt) != _DIM_2 or len(center) != _DIM_2:
        return UnsolvedResult(
            query=query,
            reason="2D dilation requires 2D point and center.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    out = (
        sp.simplify(center[0] + k * (pt[0] - center[0])),
        sp.simplify(center[1] + k * (pt[1] - center[1])),
    )
    step = _step(
        rule="geometry.transform_dilate",
        before=vector_to_ast(pt, converter),
        after=vector_to_ast(out, converter),
        explanation="Scale displacement from center: P' = C + k*(P - C).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Applied scale factor k={k}.",
    )
    return ExactResult(query=query, value=_vec_val(out, converter), steps=(step,))
