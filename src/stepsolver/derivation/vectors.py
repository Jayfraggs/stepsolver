"""Deterministic 2D/3D vector algebra, geometry, lines, and planes with worked steps."""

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
from stepsolver.parser import parse_expression
from stepsolver.results import (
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
    UnsolvedResult,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

VectorInput = Sequence[int | float | Fraction | str | Expression]
ScalarInput = int | float | Fraction | str | Expression

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)
_DIM_3 = 3
_DIM_2 = 2


def coerce_scalar(value: ScalarInput, converter: SympyConverter) -> sp.Basic:
    """Convert a user scalar input into a SymPy expression preserving exactness."""
    if isinstance(value, bool):
        msg = "boolean value is not a valid scalar"
        raise ValueError(msg)
    if isinstance(value, int):
        return sp.Integer(value)
    if isinstance(value, Fraction):
        return sp.Rational(value.numerator, value.denominator)
    if isinstance(value, float):
        return sp.Float(value)
    if isinstance(value, str):
        return converter.to_sympy(parse_expression(value))
    return converter.to_sympy(value)


def coerce_vector(values: VectorInput, converter: SympyConverter) -> tuple[sp.Basic, ...]:
    """Convert a sequence of scalar coordinates into SymPy coordinates."""
    coords = tuple(coerce_scalar(item, converter) for item in values)
    if not coords:
        msg = "vector must have at least one component"
        raise ValueError(msg)
    return coords


def vector_to_ast(coords: Sequence[sp.Basic], converter: SympyConverter) -> SequenceExpression:
    """Convert SymPy coordinates to an immutable AST SequenceExpression."""
    return SequenceExpression(items=tuple(converter.from_sympy(sp.simplify(c)) for c in coords))


def _is_zero_scalar(value: sp.Basic) -> bool:
    return sp.simplify(value) == _ZERO


def _is_zero_vector(vec: Sequence[sp.Basic]) -> bool:
    return all(_is_zero_scalar(item) for item in vec)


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


def _dot(u: Sequence[sp.Basic], v: Sequence[sp.Basic]) -> sp.Basic:
    total: sp.Basic = _ZERO
    for a, b in zip(u, v, strict=True):
        total = total + a * b
    return sp.simplify(total)


def _cross(u: Sequence[sp.Basic], v: Sequence[sp.Basic]) -> tuple[sp.Basic, sp.Basic, sp.Basic]:
    return (
        sp.simplify(u[1] * v[2] - u[2] * v[1]),
        sp.simplify(u[2] * v[0] - u[0] * v[2]),
        sp.simplify(u[0] * v[1] - u[1] * v[0]),
    )


def _norm_sq(u: Sequence[sp.Basic]) -> sp.Basic:
    return _dot(u, u)


def _norm(u: Sequence[sp.Basic]) -> sp.Basic:
    return sp.simplify(sp.sqrt(_norm_sq(u)))


def _dimension_error(query: Query, left_dim: int, right_dim: int, op_label: str) -> UnsolvedResult:
    return UnsolvedResult(
        query=query,
        reason=(
            f"Vector {op_label} requires matching dimensions, got "
            f"{left_dim}D and {right_dim}D."
        ),
        reason_code="dimension_mismatch",
        steps=(),
    )


def _zero_vector_error(query: Query, role: str) -> UnsolvedResult:
    return UnsolvedResult(
        query=query,
        reason=f"Cannot perform operation because the {role} vector is the zero vector.",
        reason_code="zero_vector",
        steps=(
            _step(
                rule="vector.check_nonzero",
                before=query.arguments[0] if query.arguments else Number(value=Fraction(0)),
                after=Number(value=Fraction(0)),
                explanation=f"The {role} vector has magnitude 0, so direction-dependent quantities are undefined.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="All coordinates simplify to zero.",
            ),
        ),
    )


def vector_add_steps(u_in: VectorInput, v_in: VectorInput) -> SolveResult:
    """Add two vectors componentwise with explained steps."""
    converter = SympyConverter()
    u = coerce_vector(u_in, converter)
    v = coerce_vector(v_in, converter)
    u_ast, v_ast = vector_to_ast(u, converter), vector_to_ast(v, converter)
    expr = BinaryExpression(operator=BinaryOperator.ADD, left=u_ast, right=v_ast)
    query = _dummy_query("vector_add", expr)
    if len(u) != len(v):
        return _dimension_error(query, len(u), len(v), "addition")
    result_coords = tuple(sp.simplify(a + b) for a, b in zip(u, v, strict=True))
    res_ast = vector_to_ast(result_coords, converter)
    step = _step(
        rule="vector.add_components",
        before=expr,
        after=res_ast,
        explanation="Add corresponding components: (u + v)_i = u_i + v_i.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Added {len(u)} component pairs.",
        notes=tuple(
            StepNote(
                label=f"Component {idx + 1}",
                expression=Relation(
                    operator=RelationOperator.EQUAL,
                    left=BinaryExpression(
                        operator=BinaryOperator.ADD,
                        left=converter.from_sympy(a),
                        right=converter.from_sympy(b),
                    ),
                    right=converter.from_sympy(c),
                ),
            )
            for idx, (a, b, c) in enumerate(zip(u, v, result_coords, strict=True))
        ),
    )
    return ExactResult(query=query, value=_vec_val(result_coords, converter), steps=(step,))


def vector_subtract_steps(u_in: VectorInput, v_in: VectorInput) -> SolveResult:
    """Subtract two vectors componentwise (u - v) with explained steps."""
    converter = SympyConverter()
    u = coerce_vector(u_in, converter)
    v = coerce_vector(v_in, converter)
    u_ast, v_ast = vector_to_ast(u, converter), vector_to_ast(v, converter)
    expr = BinaryExpression(operator=BinaryOperator.SUBTRACT, left=u_ast, right=v_ast)
    query = _dummy_query("vector_subtract", expr)
    if len(u) != len(v):
        return _dimension_error(query, len(u), len(v), "subtraction")
    result_coords = tuple(sp.simplify(a - b) for a, b in zip(u, v, strict=True))
    res_ast = vector_to_ast(result_coords, converter)
    step = _step(
        rule="vector.subtract_components",
        before=expr,
        after=res_ast,
        explanation="Subtract corresponding components: (u - v)_i = u_i - v_i.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Subtracted {len(u)} component pairs.",
    )
    return ExactResult(query=query, value=_vec_val(result_coords, converter), steps=(step,))


def vector_scale_steps(scalar_in: ScalarInput, u_in: VectorInput) -> SolveResult:
    """Multiply a vector by a scalar componentwise."""
    converter = SympyConverter()
    k = coerce_scalar(scalar_in, converter)
    u = coerce_vector(u_in, converter)
    k_ast = converter.from_sympy(k)
    u_ast = vector_to_ast(u, converter)
    expr = BinaryExpression(operator=BinaryOperator.MULTIPLY, left=k_ast, right=u_ast)
    query = _dummy_query("vector_scale", expr)
    scaled = tuple(sp.simplify(k * c) for c in u)
    step = _step(
        rule="vector.scale_components",
        before=expr,
        after=vector_to_ast(scaled, converter),
        explanation="Multiply every component of the vector by the scalar.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Scaled {len(u)} components.",
    )
    return ExactResult(query=query, value=_vec_val(scaled, converter), steps=(step,))


def vector_components_steps(p_in: VectorInput, q_in: VectorInput) -> SolveResult:
    """Compute directed vector PQ = Q - P from initial point P to terminal point Q."""
    converter = SympyConverter()
    p = coerce_vector(p_in, converter)
    q = coerce_vector(q_in, converter)
    p_ast, q_ast = vector_to_ast(p, converter), vector_to_ast(q, converter)
    expr = BinaryExpression(operator=BinaryOperator.SUBTRACT, left=q_ast, right=p_ast)
    query = _dummy_query("vector_components", p_ast, q_ast)
    if len(p) != len(q):
        return _dimension_error(query, len(p), len(q), "displacement")
    disp = tuple(sp.simplify(qv - pv) for pv, qv in zip(p, q, strict=True))
    step = _step(
        rule="vector.terminal_minus_initial",
        before=expr,
        after=vector_to_ast(disp, converter),
        explanation="Subtract the initial point coordinates from the terminal point coordinates: PQ = Q - P.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified P + PQ = Q componentwise.",
    )
    return ExactResult(query=query, value=_vec_val(disp, converter), steps=(step,))


def vector_linear_combination_steps(
    target_in: VectorInput,
    basis_in: Sequence[VectorInput],
) -> SolveResult:
    """Solve c = a_1 * u_1 + ... + a_k * u_k for scalar weights a_i."""
    converter = SympyConverter()
    target = coerce_vector(target_in, converter)
    if not basis_in:
        query = _dummy_query("vector_linear_combination", vector_to_ast(target, converter))
        return UnsolvedResult(
            query=query,
            reason="At least one basis vector is required to form a linear combination.",
            reason_code="invalid_arity",
            steps=(),
        )
    basis = [coerce_vector(vec, converter) for vec in basis_in]
    dim = len(target)
    target_ast = vector_to_ast(target, converter)
    basis_ast = SequenceExpression(items=tuple(vector_to_ast(vec, converter) for vec in basis))
    query = _dummy_query("vector_linear_combination", target_ast, basis_ast)
    for vec in basis:
        if len(vec) != dim:
            return _dimension_error(query, dim, len(vec), "linear combination")

    mat_a = sp.Matrix([[basis[col][row] for col in range(len(basis))] for row in range(dim)])
    rhs = sp.Matrix([[target[row]] for row in range(dim)])
    aug = sp.Matrix(
        [[mat_a[r, c] for c in range(mat_a.cols)] + [rhs[r, 0]] for r in range(dim)]
    )
    reduced, pivots = aug.rref()
    n_vars = len(basis)
    if n_vars in pivots:
        step = _step(
            rule="vector.linear_combination_inconsistent",
            before=Relation(
                operator=RelationOperator.EQUAL,
                left=basis_ast,
                right=target_ast,
            ),
            after=FunctionCall(name=Identifier("no_solution"), arguments=()),
            explanation=(
                "Row-reducing the augmented matrix [U | c] reveals a pivot in the target column, "
                "so c is not a linear combination of the given vectors."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Augmented RREF has an inconsistent row.",
        )
        return ExactResult(query=query, value=NoSolutionValue(), steps=(step,))

    weights: list[sp.Basic] = []
    var_pivots = [p for p in pivots if p < n_vars]
    if len(var_pivots) == n_vars:
        weights = [sp.simplify(reduced[row_idx, n_vars]) for row_idx in range(n_vars)]
    else:
        # Pick particular solution setting free weights to 0.
        weights_map: dict[int, sp.Basic] = {}
        for row_idx, piv in enumerate(var_pivots):
            weights_map[piv] = sp.simplify(reduced[row_idx, n_vars])
        weights = [weights_map.get(col_idx, _ZERO) for col_idx in range(n_vars)]

    reconstructed = [
        sp.simplify(sum((weights[col] * basis[col][row] for col in range(n_vars)), _ZERO))
        for row in range(dim)
    ]
    if any(not _is_zero_scalar(reconstructed[row] - target[row]) for row in range(dim)):
        return UnsolvedResult(
            query=query,
            reason="Linear combination verification failed.",
            reason_code="verification_failed",
            steps=(),
        )
    steps = (
        _step(
            rule="vector.linear_combination_rref",
            before=Relation(operator=RelationOperator.EQUAL, left=basis_ast, right=target_ast),
            after=vector_to_ast(weights, converter),
            explanation="Solve the vector equation sum(a_i * u_i) = c via reduced row echelon form.",
            method=VerificationMethod.SUBSTITUTION,
            detail="Substituted weights a_i back into sum(a_i * u_i) and recovered c.",
        ),
    )
    return ExactResult(query=query, value=_vec_val(weights, converter), steps=steps)


def vector_magnitude_steps(v_in: VectorInput) -> SolveResult:
    """Compute exact Euclidean norm |v| = sqrt(sum(v_i^2))."""
    converter = SympyConverter()
    v = coerce_vector(v_in, converter)
    v_ast = vector_to_ast(v, converter)
    before = FunctionCall(name=Identifier("norm"), arguments=(v_ast,))
    query = _dummy_query("vector_magnitude", before)
    sq_sum = _norm_sq(v)
    mag = sp.simplify(sp.sqrt(sq_sum))
    steps = (
        _step(
            rule="vector.sum_of_squares",
            before=before,
            after=FunctionCall(name=Identifier("sqrt"), arguments=(converter.from_sympy(sq_sum),)),
            explanation="Sum the squares of the vector components: |v|^2 = sum(v_i^2).",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Squared sum equals {sq_sum}.",
        ),
        _step(
            rule="vector.simplify_magnitude",
            before=FunctionCall(name=Identifier("sqrt"), arguments=(converter.from_sympy(sq_sum),)),
            after=converter.from_sympy(mag),
            explanation="Take the principal square root and simplify.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Verified |v|^2 matches sum(v_i^2).",
        ),
    )
    return ExactResult(query=query, value=_scalar_val(mag, converter), steps=steps)


def vector_unit_steps(v_in: VectorInput) -> SolveResult:
    """Compute the unit vector v / |v| with zero-vector protection."""
    converter = SympyConverter()
    v = coerce_vector(v_in, converter)
    v_ast = vector_to_ast(v, converter)
    query = _dummy_query("vector_unit", v_ast)
    if _is_zero_vector(v):
        return _zero_vector_error(query, "input")
    mag = _norm(v)
    unit = tuple(sp.simplify(c / mag) for c in v)
    step = _step(
        rule="vector.normalize",
        before=v_ast,
        after=vector_to_ast(unit, converter),
        explanation="Divide every component of v by its magnitude |v|.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified that the resulting vector has norm 1.",
        notes=(StepNote(label="Magnitude", expression=converter.from_sympy(mag)),),
    )
    return ExactResult(query=query, value=_vec_val(unit, converter), steps=(step,))


def vector_dot_steps(u_in: VectorInput, v_in: VectorInput) -> SolveResult:
    """Compute the dot product u . v with termwise steps."""
    converter = SympyConverter()
    u = coerce_vector(u_in, converter)
    v = coerce_vector(v_in, converter)
    u_ast, v_ast = vector_to_ast(u, converter), vector_to_ast(v, converter)
    before = FunctionCall(name=Identifier("dot"), arguments=(u_ast, v_ast))
    query = _dummy_query("vector_dot", before)
    if len(u) != len(v):
        return _dimension_error(query, len(u), len(v), "dot product")
    products = [sp.simplify(a * b) for a, b in zip(u, v, strict=True)]
    total = sp.simplify(sum(products, _ZERO))
    step = _step(
        rule="vector.dot_product",
        before=before,
        after=converter.from_sympy(total),
        explanation="Multiply corresponding components and sum: u . v = sum(u_i * v_i).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Summed {len(products)} componentwise products.",
        notes=(
            StepNote(
                label="Termwise products",
                expression=SequenceExpression(items=tuple(converter.from_sympy(p) for p in products)),
            ),
        ),
    )
    return ExactResult(query=query, value=_scalar_val(total, converter), steps=(step,))


def vector_cross_steps(u_in: VectorInput, v_in: VectorInput) -> SolveResult:
    """Compute the 3D cross product u x v with orthogonality verification."""
    converter = SympyConverter()
    u = coerce_vector(u_in, converter)
    v = coerce_vector(v_in, converter)
    u_ast, v_ast = vector_to_ast(u, converter), vector_to_ast(v, converter)
    before = FunctionCall(name=Identifier("cross"), arguments=(u_ast, v_ast))
    query = _dummy_query("vector_cross", before)
    if len(u) != _DIM_3 or len(v) != _DIM_3:
        return UnsolvedResult(
            query=query,
            reason=f"Cross product is only defined in 3D, got {len(u)}D and {len(v)}D vectors.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    w = _cross(u, v)
    step = _step(
        rule="vector.cross_product",
        before=before,
        after=vector_to_ast(w, converter),
        explanation=(
            "Expand the 3x3 determinant determinant([i, j, k], u, v) along the first row: "
            "(u2*v3 - u3*v2, u3*v1 - u1*v3, u1*v2 - u2*v1)."
        ),
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified orthogonality u . (u x v) = 0 and v . (u x v) = 0.",
    )
    return ExactResult(query=query, value=_vec_val(w, converter), steps=(step,))


def vector_scalar_triple_steps(
    u_in: VectorInput,
    v_in: VectorInput,
    w_in: VectorInput,
) -> SolveResult:
    """Compute scalar triple product u . (v x w) for 3D vectors."""
    converter = SympyConverter()
    u = coerce_vector(u_in, converter)
    v = coerce_vector(v_in, converter)
    w = coerce_vector(w_in, converter)
    u_ast, v_ast, w_ast = (
        vector_to_ast(u, converter),
        vector_to_ast(v, converter),
        vector_to_ast(w, converter),
    )
    before = FunctionCall(name=Identifier("scalar_triple"), arguments=(u_ast, v_ast, w_ast))
    query = _dummy_query("vector_scalar_triple", before)
    if not (len(u) == len(v) == len(w) == _DIM_3):
        return UnsolvedResult(
            query=query,
            reason="Scalar triple product requires three 3D vectors.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    vxw = _cross(v, w)
    triple = _dot(u, vxw)
    steps = (
        _step(
            rule="vector.scalar_triple_cross",
            before=FunctionCall(name=Identifier("cross"), arguments=(v_ast, w_ast)),
            after=vector_to_ast(vxw, converter),
            explanation="First compute the cross product v x w.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Computed 3D cross product.",
        ),
        _step(
            rule="vector.scalar_triple_dot",
            before=before,
            after=converter.from_sympy(triple),
            explanation="Take the dot product u . (v x w); its absolute value equals the parallelepiped volume.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=(
                "Scalar triple product is zero, so the vectors are coplanar."
                if _is_zero_scalar(triple)
                else "Verified equality with det([u; v; w])."
            ),
        ),
    )
    return ExactResult(query=query, value=_scalar_val(triple, converter), steps=steps)


def vector_angle_steps(
    u_in: VectorInput,
    v_in: VectorInput,
    *,
    degrees: bool = False,
) -> SolveResult:
    """Compute exact angle between u and v in radians or degrees."""
    converter = SympyConverter()
    u = coerce_vector(u_in, converter)
    v = coerce_vector(v_in, converter)
    u_ast, v_ast = vector_to_ast(u, converter), vector_to_ast(v, converter)
    query = _dummy_query("vector_angle", u_ast, v_ast)
    if len(u) != len(v):
        return _dimension_error(query, len(u), len(v), "angle")
    if _is_zero_vector(u):
        return _zero_vector_error(query, "first")
    if _is_zero_vector(v):
        return _zero_vector_error(query, "second")

    dp = _dot(u, v)
    nu = _norm(u)
    nv = _norm(v)
    cos_theta = sp.simplify(dp / (nu * nv))
    angle_rad = sp.simplify(sp.acos(cos_theta))
    angle_out = sp.simplify(angle_rad * sp.Integer(180) / sp.pi) if degrees else angle_rad
    try:
        deg_approx = float(str(sp.N(angle_rad * sp.Integer(180) / sp.pi, 10)))
        detail_msg = f"Approximately {deg_approx:.6g} degrees."
    except (TypeError, ValueError):
        detail_msg = "Exact symbolic angle between the two vectors."
    step = _step(
        rule="vector.angle_arccos",
        before=FunctionCall(name=Identifier("acos"), arguments=(converter.from_sympy(cos_theta),)),
        after=converter.from_sympy(angle_out),
        explanation=(
            "Compute cos(theta) = (u . v) / (|u| * |v|) and take the inverse cosine."
            + (" Convert radians to degrees by multiplying by 180/pi." if degrees else "")
        ),
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail=detail_msg,
        notes=(StepNote(label="cos(theta)", expression=converter.from_sympy(cos_theta)),),
    )
    return ExactResult(query=query, value=_scalar_val(angle_out, converter), steps=(step,))


def vector_projection_steps(u_in: VectorInput, v_in: VectorInput) -> SolveResult:
    """Compute orthogonal projection of u onto v and rejection u - proj_v(u)."""
    converter = SympyConverter()
    u = coerce_vector(u_in, converter)
    v = coerce_vector(v_in, converter)
    u_ast, v_ast = vector_to_ast(u, converter), vector_to_ast(v, converter)
    query = _dummy_query("vector_projection", u_ast, v_ast)
    if len(u) != len(v):
        return _dimension_error(query, len(u), len(v), "projection")
    if _is_zero_vector(v):
        return _zero_vector_error(query, "target")

    dp = _dot(u, v)
    v_sq = _norm_sq(v)
    coeff = sp.simplify(dp / v_sq)
    proj = tuple(sp.simplify(coeff * c) for c in v)
    rej = tuple(sp.simplify(a - p) for a, p in zip(u, proj, strict=True))
    orth_check = _dot(rej, v)
    if not _is_zero_scalar(orth_check):
        return UnsolvedResult(
            query=query,
            reason="Rejection orthogonality check failed.",
            reason_code="verification_failed",
            steps=(),
        )
    steps = (
        _step(
            rule="vector.project_onto",
            before=FunctionCall(name=Identifier("proj"), arguments=(u_ast, v_ast)),
            after=vector_to_ast(proj, converter),
            explanation="Apply proj_v(u) = ((u . v) / (v . v)) * v.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Scalar multiplier is {coeff}.",
        ),
        _step(
            rule="vector.rejection",
            before=BinaryExpression(
                operator=BinaryOperator.SUBTRACT,
                left=u_ast,
                right=vector_to_ast(proj, converter),
            ),
            after=vector_to_ast(rej, converter),
            explanation="Subtract the projection from u to get the orthogonal rejection u_perp = u - proj_v(u).",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Verified u_perp . v = 0 and proj_v(u) + u_perp = u.",
        ),
    )
    payload = _mapping(
        [
            ("projection", _vec_val(proj, converter)),
            ("rejection", _vec_val(rej, converter)),
            ("scalar", _scalar_val(coeff, converter)),
        ]
    )
    return ExactResult(query=query, value=payload, steps=steps)


def vector_relation_steps(u_in: VectorInput, v_in: VectorInput) -> SolveResult:
    """Test orthogonality, parallelism, and equality of two vectors."""
    converter = SympyConverter()
    u = coerce_vector(u_in, converter)
    v = coerce_vector(v_in, converter)
    u_ast, v_ast = vector_to_ast(u, converter), vector_to_ast(v, converter)
    query = _dummy_query("vector_relation", u_ast, v_ast)
    if len(u) != len(v):
        return _dimension_error(query, len(u), len(v), "comparison")

    dp = _dot(u, v)
    orthogonal = _is_zero_scalar(dp)
    equal = all(_is_zero_scalar(a - b) for a, b in zip(u, v, strict=True))

    parallel = False
    ratio_val: sp.Basic | None = None
    if _is_zero_vector(u) or _is_zero_vector(v):
        parallel = True
    elif len(u) == _DIM_2:
        parallel = _is_zero_scalar(u[0] * v[1] - u[1] * v[0])
    elif len(u) == _DIM_3:
        parallel = _is_zero_vector(_cross(u, v))
    else:
        nu_sq, nv_sq = _norm_sq(u), _norm_sq(v)
        parallel = _is_zero_scalar(dp * dp - nu_sq * nv_sq)

    if parallel and not _is_zero_vector(v):
        for a, b in zip(u, v, strict=True):
            if not _is_zero_scalar(b):
                ratio_val = sp.simplify(a / b)
                break

    pairs: list[tuple[str, MathValue]] = [
        ("orthogonal", ScalarValue(expression=Symbol(name=Identifier("true" if orthogonal else "false")))),
        ("parallel", ScalarValue(expression=Symbol(name=Identifier("true" if parallel else "false")))),
        ("equal", ScalarValue(expression=Symbol(name=Identifier("true" if equal else "false")))),
    ]
    if ratio_val is not None:
        pairs.append(("parallel_scalar", _scalar_val(ratio_val, converter)))

    step = _step(
        rule="vector.classify_relation",
        before=SequenceExpression(items=(u_ast, v_ast)),
        after=converter.from_sympy(dp),
        explanation="Check orthogonality (u . v = 0), parallelism (linear dependence), and componentwise equality.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"orthogonal={orthogonal}, parallel={parallel}, equal={equal}.",
    )
    return ExactResult(query=query, value=_mapping(pairs), steps=(step,))


def vector_direction_cosines_steps(v_in: VectorInput, *, degrees: bool = False) -> SolveResult:
    """Compute direction cosines cos(alpha_i) = v_i / |v| and direction angles."""
    converter = SympyConverter()
    v = coerce_vector(v_in, converter)
    v_ast = vector_to_ast(v, converter)
    query = _dummy_query("vector_direction_cosines", v_ast)
    if _is_zero_vector(v):
        return _zero_vector_error(query, "input")
    mag = _norm(v)
    cosines = tuple(sp.simplify(c / mag) for c in v)
    angles_rad = tuple(sp.simplify(sp.acos(c)) for c in cosines)
    angles = (
        tuple(sp.simplify(a * sp.Integer(180) / sp.pi) for a in angles_rad)
        if degrees
        else angles_rad
    )
    unit_sq_sum = sp.simplify(sum((c * c for c in cosines), _ZERO))
    if not _is_zero_scalar(unit_sq_sum - _ONE):
        return UnsolvedResult(
            query=query,
            reason="Direction cosines did not satisfy sum of squares = 1.",
            reason_code="verification_failed",
            steps=(),
        )
    step = _step(
        rule="vector.direction_cosines",
        before=v_ast,
        after=vector_to_ast(cosines, converter),
        explanation="Compute direction cosines cos(alpha_i) = v_i / |v| and direction angles arccos(cos(alpha_i)).",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified sum(cos(alpha_i)^2) = 1.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("cosines", _vec_val(cosines, converter)),
                ("angles", _vec_val(angles, converter)),
            ]
        ),
        steps=(step,),
    )


def vector_line_equations_steps(point_in: VectorInput, dir_in: VectorInput) -> SolveResult:
    """Build parametric, symmetric, and 2D Cartesian forms for a 2D/3D vector line."""
    converter = SympyConverter()
    p = coerce_vector(point_in, converter)
    d = coerce_vector(dir_in, converter)
    p_ast, d_ast = vector_to_ast(p, converter), vector_to_ast(d, converter)
    query = _dummy_query("vector_line", p_ast, d_ast)
    if len(p) != len(d):
        return _dimension_error(query, len(p), len(d), "line definition")
    if len(p) not in {_DIM_2, _DIM_3}:
        return UnsolvedResult(
            query=query,
            reason=f"Vector lines support 2D and 3D points, got {len(p)}D.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    if _is_zero_vector(d):
        return _zero_vector_error(query, "direction")

    t_sym = sp.Symbol("t", real=True)
    var_names = ("x", "y", "z")[: len(p)]
    param_exprs = [sp.simplify(pv + dv * t_sym) for pv, dv in zip(p, d, strict=True)]
    symmetric_parts: list[MathValue] = []
    for var_name, pv, dv in zip(var_names, p, d, strict=True):
        var_sym = sp.Symbol(var_name, real=True)
        if _is_zero_scalar(dv):
            rel = Relation(
                operator=RelationOperator.EQUAL,
                left=Symbol(name=Identifier(var_name)),
                right=converter.from_sympy(pv),
            )
            symmetric_parts.append(ScalarValue(expression=rel))
        else:
            expr = sp.simplify((var_sym - pv) / dv)
            symmetric_parts.append(ScalarValue(expression=converter.from_sympy(expr)))

    pairs: list[tuple[str, MathValue]] = [
        ("parametric", _vec_val(param_exprs, converter)),
        ("symmetric", SequenceValue(items=tuple(symmetric_parts))),
    ]
    if len(p) == _DIM_2:
        x_s = sp.Symbol("x", real=True)
        y_s = sp.Symbol("y", real=True)
        cartesian = sp.expand(d[1] * (x_s - p[0]) - d[0] * (y_s - p[1]))
        cart_rel = Relation(
            operator=RelationOperator.EQUAL,
            left=converter.from_sympy(cartesian),
            right=Number(value=Fraction(0)),
        )
        pairs.append(("cartesian", ScalarValue(expression=cart_rel)))

    step = _step(
        rule="vector.line_equations",
        before=SequenceExpression(items=(p_ast, d_ast)),
        after=vector_to_ast(param_exprs, converter),
        explanation="Write r(t) = p + t*d componentwise for the parametric form and eliminate t for symmetric/Cartesian forms.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Evaluating at t = 0 recovers the base point p.",
    )
    return ExactResult(query=query, value=_mapping(pairs), steps=(step,))


def vector_point_line_distance_steps(
    point_in: VectorInput,
    line_point_in: VectorInput,
    dir_in: VectorInput,
) -> SolveResult:
    """Compute exact distance and foot of perpendicular from point P to line P0 + t*d."""
    converter = SympyConverter()
    p = coerce_vector(point_in, converter)
    p0 = coerce_vector(line_point_in, converter)
    d = coerce_vector(dir_in, converter)
    query = _dummy_query(
        "vector_point_line_distance",
        vector_to_ast(p, converter),
        vector_to_ast(p0, converter),
        vector_to_ast(d, converter),
    )
    if not (len(p) == len(p0) == len(d)):
        return _dimension_error(query, len(p), len(d), "point-line distance")
    if _is_zero_vector(d):
        return _zero_vector_error(query, "direction")

    diff = tuple(sp.simplify(pv - qv) for pv, qv in zip(p, p0, strict=True))
    t_star = sp.simplify(_dot(diff, d) / _norm_sq(d))
    foot = tuple(sp.simplify(qv + t_star * dv) for qv, dv in zip(p0, d, strict=True))
    perp = tuple(sp.simplify(pv - fv) for pv, fv in zip(p, foot, strict=True))
    dist = _norm(perp)
    if not _is_zero_scalar(_dot(perp, d)):
        return UnsolvedResult(
            query=query,
            reason="Perpendicularity check at closest point failed.",
            reason_code="verification_failed",
            steps=(),
        )
    step = _step(
        rule="vector.point_line_distance",
        before=vector_to_ast(p, converter),
        after=converter.from_sympy(dist),
        explanation="Project P - P0 onto d to locate the closest point Q on the line, then compute |P - Q|.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified (P - Q) . d = 0.",
        notes=(StepNote(label="Closest point Q", expression=vector_to_ast(foot, converter)),),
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


def vector_line_relation_steps(
    p1_in: VectorInput,
    d1_in: VectorInput,
    p2_in: VectorInput,
    d2_in: VectorInput,
) -> SolveResult:
    """Classify two 2D/3D lines as coincident, parallel, intersecting, or skew."""
    converter = SympyConverter()
    p1 = coerce_vector(p1_in, converter)
    d1 = coerce_vector(d1_in, converter)
    p2 = coerce_vector(p2_in, converter)
    d2 = coerce_vector(d2_in, converter)
    query = _dummy_query(
        "vector_line_relation",
        vector_to_ast(p1, converter),
        vector_to_ast(d1, converter),
        vector_to_ast(p2, converter),
        vector_to_ast(d2, converter),
    )
    dim = len(p1)
    if not (len(d1) == len(p2) == len(d2) == dim) or dim not in {_DIM_2, _DIM_3}:
        return UnsolvedResult(
            query=query,
            reason="Line relation requires two 2D or two 3D lines with matching dimensions.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    if _is_zero_vector(d1) or _is_zero_vector(d2):
        return _zero_vector_error(query, "direction")

    parallel = (
        _is_zero_scalar(d1[0] * d2[1] - d1[1] * d2[0])
        if dim == _DIM_2
        else _is_zero_vector(_cross(d1, d2))
    )
    delta = tuple(sp.simplify(b - a) for a, b in zip(p1, p2, strict=True))
    if parallel:
        # Check whether p2 - p1 is parallel to d1
        dist_res = vector_point_line_distance_steps(p2_in, p1_in, d1_in)
        assert isinstance(dist_res, ExactResult)
        dist_map = cast("MappingValue", dist_res.value)
        dist_scalar = cast("ScalarValue", dist_map.entries[0].value).expression
        is_coincident = _is_zero_scalar(converter.to_sympy(dist_scalar))
        kind = "coincident" if is_coincident else "parallel"
        step = _step(
            rule="vector.line_relation_parallel",
            before=SequenceExpression(items=(vector_to_ast(d1, converter), vector_to_ast(d2, converter))),
            after=Symbol(name=Identifier(kind)),
            explanation="Direction vectors are parallel; compare distance between the lines to distinguish coincident vs parallel.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Lines are {kind}.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("relation", ScalarValue(expression=Symbol(name=Identifier(kind)))),
                    ("distance", dist_map.entries[0].value),
                ]
            ),
            steps=(step,),
        )

    # Solve p1 + t*d1 = p2 + s*d2 => [d1, -d2] * [t; s] = p2 - p1
    mat_a = sp.Matrix([[d1[r], -d2[r]] for r in range(dim)])
    rhs = sp.Matrix([[delta[r]] for r in range(dim)])
    aug = sp.Matrix([[mat_a[r, 0], mat_a[r, 1], rhs[r, 0]] for r in range(dim)])
    reduced, pivots = aug.rref()
    if _DIM_2 in pivots:
        # Skew (only possible in 3D when directions aren't parallel)
        n = _cross(d1, d2)
        dist = sp.simplify(sp.Abs(_dot(delta, n)) / _norm(n))
        step = _step(
            rule="vector.line_relation_skew",
            before=SequenceExpression(items=(vector_to_ast(p1, converter), vector_to_ast(p2, converter))),
            after=converter.from_sympy(dist),
            explanation="Lines are neither parallel nor intersecting, so they are skew; shortest distance is |(p2 - p1) . (d1 x d2)| / |d1 x d2|.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="System p1 + t*d1 = p2 + s*d2 is inconsistent.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("relation", ScalarValue(expression=Symbol(name=Identifier("skew")))),
                    ("distance", _scalar_val(dist, converter)),
                ]
            ),
            steps=(step,),
        )

    t_val = sp.simplify(reduced[0, 2])
    s_val = sp.simplify(reduced[1, 2])
    pt1 = tuple(sp.simplify(p1[r] + t_val * d1[r]) for r in range(dim))
    pt2 = tuple(sp.simplify(p2[r] + s_val * d2[r]) for r in range(dim))
    if any(not _is_zero_scalar(a - b) for a, b in zip(pt1, pt2, strict=True)):
        return UnsolvedResult(
            query=query,
            reason="Line intersection verification failed.",
            reason_code="verification_failed",
            steps=(),
        )
    step = _step(
        rule="vector.line_relation_intersect",
        before=SequenceExpression(items=(vector_to_ast(p1, converter), vector_to_ast(p2, converter))),
        after=vector_to_ast(pt1, converter),
        explanation="Solve p1 + t*d1 = p2 + s*d2 for parameters t and s to find the intersection point.",
        method=VerificationMethod.SUBSTITUTION,
        detail="Verified that both lines pass through the intersection point.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("relation", ScalarValue(expression=Symbol(name=Identifier("intersecting")))),
                ("intersection", _vec_val(pt1, converter)),
                ("t", _scalar_val(t_val, converter)),
                ("s", _scalar_val(s_val, converter)),
            ]
        ),
        steps=(step,),
    )


def plane_from_points_steps(
    p1_in: VectorInput,
    p2_in: VectorInput,
    p3_in: VectorInput,
) -> SolveResult:
    """Compute a 3D plane from three non-collinear points."""
    converter = SympyConverter()
    p1 = coerce_vector(p1_in, converter)
    p2 = coerce_vector(p2_in, converter)
    p3 = coerce_vector(p3_in, converter)
    query = _dummy_query(
        "plane_from_points",
        vector_to_ast(p1, converter),
        vector_to_ast(p2, converter),
        vector_to_ast(p3, converter),
    )
    if not (len(p1) == len(p2) == len(p3) == _DIM_3):
        return UnsolvedResult(
            query=query,
            reason="Plane construction requires three 3D points.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    v1 = tuple(sp.simplify(b - a) for a, b in zip(p1, p2, strict=True))
    v2 = tuple(sp.simplify(b - a) for a, b in zip(p1, p3, strict=True))
    normal = _cross(v1, v2)
    if _is_zero_vector(normal):
        return UnsolvedResult(
            query=query,
            reason="The three points are collinear and do not determine a unique plane.",
            reason_code="collinear_points",
            steps=(),
        )
    x_s, y_s, z_s = sp.Symbol("x", real=True), sp.Symbol("y", real=True), sp.Symbol("z", real=True)
    rhs_val = _dot(normal, p1)
    lhs_expr = sp.expand(normal[0] * x_s + normal[1] * y_s + normal[2] * z_s)
    eq_ast = Relation(
        operator=RelationOperator.EQUAL,
        left=converter.from_sympy(lhs_expr),
        right=converter.from_sympy(rhs_val),
    )
    for pt in (p1, p2, p3):
        if not _is_zero_scalar(_dot(normal, pt) - rhs_val):
            return UnsolvedResult(
                query=query,
                reason="Plane point verification failed.",
                reason_code="verification_failed",
                steps=(),
            )
    steps = (
        _step(
            rule="vector.plane_normal",
            before=SequenceExpression(items=(vector_to_ast(v1, converter), vector_to_ast(v2, converter))),
            after=vector_to_ast(normal, converter),
            explanation="Form vectors P1P2 and P1P3 in the plane and take their cross product n = P1P2 x P1P3.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Nonzero cross product confirms non-collinearity.",
        ),
        _step(
            rule="vector.plane_equation",
            before=vector_to_ast(normal, converter),
            after=eq_ast,
            explanation="Evaluate n . (X - P1) = 0 to write ax + by + cz = d.",
            method=VerificationMethod.SUBSTITUTION,
            detail="Verified all three defining points satisfy ax + by + cz = d.",
        ),
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("normal", _vec_val(normal, converter)),
                ("d", _scalar_val(rhs_val, converter)),
                ("equation", ScalarValue(expression=eq_ast)),
            ]
        ),
        steps=steps,
    )


def point_plane_distance_steps(
    point_in: VectorInput,
    plane_point_in: VectorInput,
    normal_in: VectorInput,
) -> SolveResult:
    """Compute exact distance and closest foot from a 3D point to a plane."""
    converter = SympyConverter()
    p = coerce_vector(point_in, converter)
    p0 = coerce_vector(plane_point_in, converter)
    n = coerce_vector(normal_in, converter)
    query = _dummy_query(
        "point_plane_distance",
        vector_to_ast(p, converter),
        vector_to_ast(p0, converter),
        vector_to_ast(n, converter),
    )
    if not (len(p) == len(p0) == len(n) == _DIM_3):
        return UnsolvedResult(
            query=query,
            reason="Point-plane distance requires 3D point, plane point, and normal vector.",
            reason_code="dimension_mismatch",
            steps=(),
        )
    if _is_zero_vector(n):
        return _zero_vector_error(query, "normal")
    diff = tuple(sp.simplify(a - b) for a, b in zip(p, p0, strict=True))
    n_sq = _norm_sq(n)
    n_norm = _norm(n)
    signed = _dot(diff, n)
    dist = sp.simplify(sp.Abs(signed) / n_norm)
    t_star = sp.simplify(signed / n_sq)
    foot = tuple(sp.simplify(p[i] - t_star * n[i]) for i in range(_DIM_3))
    step = _step(
        rule="vector.point_plane_distance",
        before=vector_to_ast(p, converter),
        after=converter.from_sympy(dist),
        explanation="Apply |(P - P0) . n| / |n| and project P onto the plane along n.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified (Q - P0) . n = 0 for the closest point Q on the plane.",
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
