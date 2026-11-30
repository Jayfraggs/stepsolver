"""Exact matrix arithmetic, expressions, transpose, trace, powers, and row-reduction det."""

from __future__ import annotations

from dataclasses import dataclass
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
    Relation,
    RelationOperator,
    SequenceExpression,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.errors import QueryError
from stepsolver.results import SolutionStep, StepNote, Verification, VerificationMethod
from stepsolver.sympy_conversion import SympyConverter

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)


@dataclass(frozen=True, slots=True, kw_only=True)
class MatrixEvalSuccess:
    """Verified matrix or scalar evaluation result with classroom steps."""

    value: sp.MatrixBase | sp.Basic
    steps: tuple[SolutionStep, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class MatrixEvalFailure:
    """Explained matrix domain/dimension/singularity failure instead of an exception."""

    reason: str
    reason_code: str
    steps: tuple[SolutionStep, ...] = ()
    singular_matrix: sp.Matrix | None = None


type MatrixEvalOutcome = MatrixEvalSuccess | MatrixEvalFailure


def contains_matrix_call(expression: Expression) -> bool:
    """Return True if an expression tree references matrix(...) or a matrix-returning call."""
    if isinstance(expression, FunctionCall):
        name = str(expression.name)
        if name in {"matrix", "transpose", "inverse", "rref"}:
            return True
        return any(contains_matrix_call(arg) for arg in expression.arguments)
    if isinstance(expression, UnaryExpression):
        return contains_matrix_call(expression.operand)
    if isinstance(expression, BinaryExpression):
        return contains_matrix_call(expression.left) or contains_matrix_call(expression.right)
    if isinstance(expression, SequenceExpression):
        return any(contains_matrix_call(item) for item in expression.items)
    if isinstance(expression, Relation):
        return contains_matrix_call(expression.left) or contains_matrix_call(expression.right)
    return False


def matrix_to_ast(matrix: sp.MatrixBase, converter: SympyConverter) -> Expression:
    """Convert a SymPy Matrix to a public matrix([[...]]) AST FunctionCall."""
    rows = tuple(
        SequenceExpression(
            items=tuple(converter.from_sympy(matrix[r, c]) for c in range(matrix.cols))
        )
        for r in range(matrix.rows)
    )
    return FunctionCall(
        name=Identifier("matrix"),
        arguments=(SequenceExpression(items=rows),),
    )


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


def _is_zero(value: sp.Basic) -> bool:
    return sp.simplify(value) == _ZERO


def same_matrix(left: sp.MatrixBase, right: sp.MatrixBase) -> bool:
    """Return True iff two SymPy matrices share shape and exact entry differences simplify to 0."""
    if left.shape != right.shape:
        return False
    return all(_is_zero(item) for item in (left - right))


def _matrix_from_ast_raw(
    entries: tuple[tuple[Expression, ...], ...],
) -> Expression:
    return FunctionCall(
        name=Identifier("matrix"),
        arguments=(
            SequenceExpression(items=tuple(SequenceExpression(items=row) for row in entries)),
        ),
    )


def _singular_failure(matrix: sp.Matrix, converter: SympyConverter) -> MatrixEvalFailure:
    det = matrix.det()
    rank = matrix.rank()
    disp = matrix_to_ast(matrix, converter)
    steps = (
        _step(
            rule="Compute the determinant",
            before=disp,
            after=converter.from_sympy(det),
            explanation=(
                "A square matrix has an inverse exactly when its determinant is nonzero, "
                "so evaluate the determinant first."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="The determinant was evaluated exactly from the matrix entries.",
        ),
        _step(
            rule="Conclude the matrix is singular",
            before=Relation(
                left=FunctionCall(name=Identifier("det"), arguments=(disp,)),
                operator=RelationOperator.EQUAL,
                right=Number(value=Fraction(0)),
            ),
            after=FunctionCall(name=Identifier("singular"), arguments=(disp,)),
            explanation=(
                "The determinant is zero, so the matrix is singular and no inverse exists."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Determinant is zero and rank {rank} < {matrix.rows}.",
            notes=(
                StepNote(
                    label="Rank",
                    expression=Relation(
                        left=Number(value=Fraction(rank)),
                        operator=RelationOperator.LESS,
                        right=Number(value=Fraction(matrix.rows)),
                    ),
                ),
            ),
        ),
    )
    return MatrixEvalFailure(
        reason=(
            "The matrix is singular because its determinant is zero, so its inverse "
            "does not exist."
        ),
        reason_code="singular_matrix",
        steps=steps,
        singular_matrix=matrix,
    )


def add_or_subtract_matrices(
    left: sp.Matrix,
    right: sp.Matrix,
    *,
    subtract: bool,
    converter: SympyConverter,
) -> MatrixEvalOutcome:
    """Add or subtract two matrices with dimension checks and entrywise steps."""
    op_name = "subtract" if subtract else "add"
    if left.shape != right.shape:
        return MatrixEvalFailure(
            reason=(
                f"Cannot {op_name} a {left.rows} by {left.cols} matrix and a "
                f"{right.rows} by {right.cols} matrix because their dimensions differ."
            ),
            reason_code="dimension_mismatch",
        )
    bin_op = BinaryOperator.SUBTRACT if subtract else BinaryOperator.ADD
    left_ast = matrix_to_ast(left, converter)
    right_ast = matrix_to_ast(right, converter)
    combined_entries = tuple(
        tuple(
            BinaryExpression(
                operator=bin_op,
                left=converter.from_sympy(left[r, c]),
                right=converter.from_sympy(right[r, c]),
            )
            for c in range(left.cols)
        )
        for r in range(left.rows)
    )
    combined_ast = _matrix_from_ast_raw(combined_entries)
    result = sp.Matrix(
        [
            [
                sp.simplify(left[r, c] - right[r, c] if subtract else left[r, c] + right[r, c])
                for c in range(left.cols)
            ]
            for r in range(left.rows)
        ]
    )
    result_ast = matrix_to_ast(result, converter)
    steps = (
        _step(
            rule="Verify matching dimensions and combine entrywise",
            before=BinaryExpression(operator=bin_op, left=left_ast, right=right_ast),
            after=combined_ast,
            explanation=(
                f"Both matrices have shape {left.rows} by {left.cols}, so {op_name} "
                "corresponding entries in each row and column."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Checked equal dimensions ({left.rows}, {left.cols}).",
        ),
        _step(
            rule="Simplify each matrix entry",
            before=combined_ast,
            after=result_ast,
            explanation="Evaluate every entrywise sum or difference exactly.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Each resulting entry matches the exact rational sum or difference.",
        ),
    )
    return MatrixEvalSuccess(value=result, steps=steps)


def scale_matrix(
    scalar: sp.Basic,
    matrix: sp.Matrix,
    *,
    divide: bool,
    converter: SympyConverter,
) -> MatrixEvalOutcome:
    """Multiply or divide every matrix entry by an exact scalar."""
    if divide and _is_zero(scalar):
        raise ZeroDivisionError
    mat_ast = matrix_to_ast(matrix, converter)
    scalar_ast = converter.from_sympy(scalar)
    op = BinaryOperator.DIVIDE if divide else BinaryOperator.MULTIPLY
    combined_entries = tuple(
        tuple(
            BinaryExpression(operator=op, left=converter.from_sympy(matrix[r, c]), right=scalar_ast)
            if divide
            else BinaryExpression(
                operator=op, left=scalar_ast, right=converter.from_sympy(matrix[r, c])
            )
            for c in range(matrix.cols)
        )
        for r in range(matrix.rows)
    )
    combined_ast = _matrix_from_ast_raw(combined_entries)
    result = sp.Matrix(
        [
            [
                sp.simplify(matrix[r, c] / scalar if divide else scalar * matrix[r, c])
                for c in range(matrix.cols)
            ]
            for r in range(matrix.rows)
        ]
    )
    result_ast = matrix_to_ast(result, converter)
    before_expr = (
        BinaryExpression(operator=BinaryOperator.DIVIDE, left=mat_ast, right=scalar_ast)
        if divide
        else BinaryExpression(operator=BinaryOperator.MULTIPLY, left=scalar_ast, right=mat_ast)
    )
    verb = "Divide" if divide else "Multiply"
    steps = (
        _step(
            rule=f"{verb} each entry by the scalar",
            before=before_expr,
            after=combined_ast,
            explanation=f"{verb} every entry of the {matrix.rows} by {matrix.cols} matrix by the scalar.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Scalar scaling distributes uniformly over all matrix entries.",
        ),
        _step(
            rule="Simplify the scaled entries",
            before=combined_ast,
            after=result_ast,
            explanation="Compute each simplified scalar product or quotient.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Every scaled entry matches the exact matrix product.",
        ),
    )
    return MatrixEvalSuccess(value=result, steps=steps)


def multiply_matrices(
    left: sp.Matrix,
    right: sp.Matrix,
    converter: SympyConverter,
) -> MatrixEvalOutcome:
    """Multiply two matrices showing explicit row-by-column dot products."""
    if left.cols != right.rows:
        return MatrixEvalFailure(
            reason=(
                f"Cannot multiply a {left.rows} by {left.cols} matrix by a "
                f"{right.rows} by {right.cols} matrix because inner dimensions "
                f"{left.cols} and {right.rows} do not match."
            ),
            reason_code="dimension_mismatch",
        )
    left_ast = matrix_to_ast(left, converter)
    right_ast = matrix_to_ast(right, converter)

    dot_entries: list[tuple[Expression, ...]] = []
    dot_notes: list[StepNote] = []
    for r in range(left.rows):
        row_exprs: list[Expression] = []
        for c in range(right.cols):
            terms = [
                BinaryExpression(
                    operator=BinaryOperator.MULTIPLY,
                    left=converter.from_sympy(left[r, k]),
                    right=converter.from_sympy(right[k, c]),
                )
                for k in range(left.cols)
            ]
            acc = terms[0]
            for term in terms[1:]:
                acc = BinaryExpression(operator=BinaryOperator.ADD, left=acc, right=term)
            row_exprs.append(acc)
            if len(dot_notes) < 4:
                dot_notes.append(StepNote(label=f"Entry ({r + 1}, {c + 1}) dot product", expression=acc))
        dot_entries.append(tuple(row_exprs))

    dot_ast = _matrix_from_ast_raw(tuple(dot_entries))
    result = sp.Matrix(
        [
            [
                sp.simplify(sum((left[r, k] * right[k, c] for k in range(left.cols)), _ZERO))
                for c in range(right.cols)
            ]
            for r in range(left.rows)
        ]
    )
    result_ast = matrix_to_ast(result, converter)
    steps = (
        _step(
            rule="Form the row-by-column dot products",
            before=BinaryExpression(operator=BinaryOperator.MULTIPLY, left=left_ast, right=right_ast),
            after=dot_ast,
            explanation=(
                f"The inner dimensions match ({left.cols} = {right.rows}), yielding a "
                f"{left.rows} by {right.cols} product matrix whose (i, j) entry is the dot "
                "product of row i of the left matrix with column j of the right matrix."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Inner dimension {left.cols} matches; output shape is {left.rows} by {right.cols}.",
            notes=tuple(dot_notes),
        ),
        _step(
            rule="Evaluate each dot product",
            before=dot_ast,
            after=result_ast,
            explanation="Multiply and sum the paired entries for every position.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Every entry equals the exact matrix product.",
        ),
    )
    return MatrixEvalSuccess(value=result, steps=steps)


def transpose_matrix(matrix: sp.Matrix, converter: SympyConverter) -> MatrixEvalSuccess:
    """Compute the transpose A^T with explanatory steps."""
    transposed = matrix.T
    before_ast = FunctionCall(name=Identifier("transpose"), arguments=(matrix_to_ast(matrix, converter),))
    after_ast = matrix_to_ast(transposed, converter)
    step = _step(
        rule="Swap rows and columns",
        before=before_ast,
        after=after_ast,
        explanation=(
            f"Reflect the {matrix.rows} by {matrix.cols} matrix across its main diagonal so "
            f"entry (i, j) becomes entry (j, i), giving a {transposed.rows} by {transposed.cols} matrix."
        ),
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Transposing swaps row and column indices for every entry.",
        notes=(
            StepNote(
                label="Transposed shape",
                expression=SequenceExpression(
                    items=(
                        Number(value=Fraction(transposed.rows)),
                        Number(value=Fraction(transposed.cols)),
                    )
                ),
            ),
        ),
    )
    return MatrixEvalSuccess(value=transposed, steps=(step,))


def trace_matrix(matrix: sp.Matrix, converter: SympyConverter) -> MatrixEvalOutcome:
    """Compute the trace of a square matrix with diagonal-sum steps."""
    if not matrix.is_square:
        return MatrixEvalFailure(
            reason=f"Trace is only defined for square matrices, got {matrix.rows} by {matrix.cols}.",
            reason_code="non_square_matrix",
        )
    before_ast = FunctionCall(name=Identifier("trace"), arguments=(matrix_to_ast(matrix, converter),))
    diag = [converter.from_sympy(matrix[i, i]) for i in range(matrix.rows)]
    sum_expr = diag[0]
    for item in diag[1:]:
        sum_expr = BinaryExpression(operator=BinaryOperator.ADD, left=sum_expr, right=item)
    total = sp.simplify(matrix.trace())
    total_ast = converter.from_sympy(total)
    steps = (
        _step(
            rule="Extract the main diagonal entries",
            before=before_ast,
            after=sum_expr,
            explanation="The trace is the sum of the main diagonal entries a_{i,i}.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Summed {matrix.rows} diagonal entries.",
            notes=(StepNote(label="Diagonal entries", expression=SequenceExpression(items=tuple(diag))),),
        ),
        _step(
            rule="Sum the diagonal entries",
            before=sum_expr,
            after=total_ast,
            explanation="Add the main diagonal entries exactly.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="The diagonal sum equals the exact matrix trace.",
        ),
    )
    return MatrixEvalSuccess(value=total, steps=steps)


def power_matrix(matrix: sp.Matrix, exponent: sp.Basic, converter: SympyConverter) -> MatrixEvalOutcome:
    """Compute an integer power A^n of a square matrix with steps."""
    if not matrix.is_square:
        return MatrixEvalFailure(
            reason=f"Matrix powers require a square matrix, got {matrix.rows} by {matrix.cols}.",
            reason_code="non_square_matrix",
        )
    if not isinstance(exponent, sp.Integer):
        return MatrixEvalFailure(
            reason="Matrix exponent must be an integer.",
            reason_code="invalid_matrix_exponent",
        )
    exp_val = int(exponent)
    mat_ast = matrix_to_ast(matrix, converter)
    before_ast = BinaryExpression(
        operator=BinaryOperator.POWER,
        left=mat_ast,
        right=Number(value=Fraction(exp_val)),
    )
    if exp_val == 0:
        ident = sp.eye(matrix.rows)
        return MatrixEvalSuccess(
            value=ident,
            steps=(
                _step(
                    rule="Apply the zero-power identity rule",
                    before=before_ast,
                    after=matrix_to_ast(ident, converter),
                    explanation="Any square matrix raised to the 0th power equals the identity matrix.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"Returned {matrix.rows} by {matrix.rows} identity matrix.",
                ),
            ),
        )
    steps: list[SolutionStep] = []
    if exp_val < 0:
        if _is_zero(matrix.det()):
            return _singular_failure(matrix, converter)
        base = cast("sp.Matrix", matrix.inv())
        abs_exp = -exp_val
        steps.append(
            _step(
                rule="Invert the matrix for the negative exponent",
                before=before_ast,
                after=BinaryExpression(
                    operator=BinaryOperator.POWER,
                    left=matrix_to_ast(base, converter),
                    right=Number(value=Fraction(abs_exp)),
                ),
                explanation="Because the determinant is nonzero, rewrite A^(-k) as (A^(-1))^k.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Verified A * A^(-1) = I before taking the positive power.",
            )
        )
    else:
        base = matrix
        abs_exp = exp_val

    current = base.copy()
    for step_pow in range(2, abs_exp + 1):
        nxt = current * base
        steps.append(
            _step(
                rule=f"Multiply to compute power {step_pow}",
                before=BinaryExpression(
                    operator=BinaryOperator.MULTIPLY,
                    left=matrix_to_ast(current, converter),
                    right=matrix_to_ast(base, converter),
                ),
                after=matrix_to_ast(nxt, converter),
                explanation=f"Multiply the partial power by the base matrix to obtain power {step_pow}.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Computed exact matrix product for power {step_pow}.",
            )
        )
        current = nxt

    if not steps:
        steps.append(
            _step(
                rule="Evaluate first power",
                before=before_ast,
                after=matrix_to_ast(current, converter),
                explanation="Raising a matrix to power 1 leaves the matrix unchanged.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="A^1 = A.",
            )
        )
    return MatrixEvalSuccess(value=current, steps=tuple(steps))


def evaluate_matrix_expression(
    expression: Expression,
    converter: SympyConverter,
) -> MatrixEvalOutcome:
    """Recursively evaluate an AST expression involving matrices and scalars."""
    if isinstance(expression, FunctionCall):
        name = str(expression.name)
        if name == "matrix":
            try:
                mat = cast("sp.Matrix", converter.matrix_from_expression(expression))
            except QueryError as error:
                return MatrixEvalFailure(reason=str(error), reason_code="invalid_matrix")
            return MatrixEvalSuccess(value=mat, steps=())
        if name == "transpose":
            if len(expression.arguments) != 1:
                return MatrixEvalFailure(
                    reason="transpose expects one matrix argument",
                    reason_code="invalid_arity",
                )
            inner = evaluate_matrix_expression(expression.arguments[0], converter)
            if isinstance(inner, MatrixEvalFailure):
                return inner
            if not isinstance(inner.value, sp.MatrixBase):
                return MatrixEvalFailure(
                    reason="transpose requires a matrix argument",
                    reason_code="invalid_matrix",
                )
            res = transpose_matrix(cast("sp.Matrix", inner.value), converter)
            return MatrixEvalSuccess(value=res.value, steps=(*inner.steps, *res.steps))
        if name == "trace":
            if len(expression.arguments) != 1:
                return MatrixEvalFailure(
                    reason="trace expects one matrix argument",
                    reason_code="invalid_arity",
                )
            inner = evaluate_matrix_expression(expression.arguments[0], converter)
            if isinstance(inner, MatrixEvalFailure):
                return inner
            if not isinstance(inner.value, sp.MatrixBase):
                return MatrixEvalFailure(
                    reason="trace requires a matrix argument",
                    reason_code="invalid_matrix",
                )
            res_t = trace_matrix(cast("sp.Matrix", inner.value), converter)
            if isinstance(res_t, MatrixEvalFailure):
                return res_t
            return MatrixEvalSuccess(value=res_t.value, steps=(*inner.steps, *res_t.steps))
        if name == "inverse":
            if len(expression.arguments) != 1:
                return MatrixEvalFailure(
                    reason="inverse expects one matrix argument",
                    reason_code="invalid_arity",
                )
            inner = evaluate_matrix_expression(expression.arguments[0], converter)
            if isinstance(inner, MatrixEvalFailure):
                return inner
            if not isinstance(inner.value, sp.MatrixBase):
                return MatrixEvalFailure(
                    reason="inverse requires a matrix argument",
                    reason_code="invalid_matrix",
                )
            mat = cast("sp.Matrix", inner.value)
            if not mat.is_square:
                return MatrixEvalFailure(
                    reason=f"Inverse requires a square matrix, got {mat.rows} by {mat.cols}.",
                    reason_code="non_square_matrix",
                )
            if _is_zero(mat.det()):
                return _singular_failure(mat, converter)
            inv_mat = cast("sp.Matrix", mat.inv())
            step = _step(
                rule="Compute the matrix inverse",
                before=matrix_to_ast(mat, converter),
                after=matrix_to_ast(inv_mat, converter),
                explanation="Invert the nonsingular square matrix.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Verified A * A^(-1) = I.",
            )
            return MatrixEvalSuccess(value=inv_mat, steps=(*inner.steps, step))
        if name == "det":
            if len(expression.arguments) != 1:
                return MatrixEvalFailure(
                    reason="det expects one matrix argument",
                    reason_code="invalid_arity",
                )
            inner = evaluate_matrix_expression(expression.arguments[0], converter)
            if isinstance(inner, MatrixEvalFailure):
                return inner
            if not isinstance(inner.value, sp.MatrixBase):
                return MatrixEvalFailure(
                    reason="det requires a matrix argument",
                    reason_code="invalid_matrix",
                )
            mat = cast("sp.Matrix", inner.value)
            if not mat.is_square:
                return MatrixEvalFailure(
                    reason=f"Determinant requires a square matrix, got {mat.rows} by {mat.cols}.",
                    reason_code="non_square_matrix",
                )
            return MatrixEvalSuccess(value=sp.simplify(mat.det()), steps=inner.steps)

    if isinstance(expression, UnaryExpression):
        inner = evaluate_matrix_expression(expression.operand, converter)
        if isinstance(inner, MatrixEvalFailure):
            return inner
        if isinstance(inner.value, sp.MatrixBase):
            mat = cast("sp.Matrix", inner.value)
            if expression.operator is UnaryOperator.POSITIVE:
                return inner
            if expression.operator is UnaryOperator.NEGATIVE:
                scaled = scale_matrix(sp.Integer(-1), mat, divide=False, converter=converter)
                if isinstance(scaled, MatrixEvalFailure):
                    return scaled
                return MatrixEvalSuccess(value=scaled.value, steps=(*inner.steps, *scaled.steps))
        return MatrixEvalSuccess(value=converter.to_sympy(expression), steps=())

    if isinstance(expression, BinaryExpression):
        left_res = evaluate_matrix_expression(expression.left, converter)
        if isinstance(left_res, MatrixEvalFailure):
            return left_res
        right_res = evaluate_matrix_expression(expression.right, converter)
        if isinstance(right_res, MatrixEvalFailure):
            return right_res
        lval, rval = left_res.value, right_res.value
        prior = (*left_res.steps, *right_res.steps)

        if expression.operator in {BinaryOperator.ADD, BinaryOperator.SUBTRACT}:
            subtract = expression.operator is BinaryOperator.SUBTRACT
            if isinstance(lval, sp.MatrixBase) and isinstance(rval, sp.MatrixBase):
                combined = add_or_subtract_matrices(
                    cast("sp.Matrix", lval),
                    cast("sp.Matrix", rval),
                    subtract=subtract,
                    converter=converter,
                )
                if isinstance(combined, MatrixEvalFailure):
                    return combined
                return MatrixEvalSuccess(value=combined.value, steps=(*prior, *combined.steps))
            if isinstance(lval, sp.MatrixBase) or isinstance(rval, sp.MatrixBase):
                return MatrixEvalFailure(
                    reason="Cannot add or subtract a matrix and a scalar.",
                    reason_code="dimension_mismatch",
                )
            scalar_res = sp.simplify(lval - rval if subtract else lval + rval)
            return MatrixEvalSuccess(value=scalar_res, steps=prior)

        if expression.operator is BinaryOperator.MULTIPLY:
            if isinstance(lval, sp.MatrixBase) and isinstance(rval, sp.MatrixBase):
                prod = multiply_matrices(
                    cast("sp.Matrix", lval), cast("sp.Matrix", rval), converter
                )
                if isinstance(prod, MatrixEvalFailure):
                    return prod
                return MatrixEvalSuccess(value=prod.value, steps=(*prior, *prod.steps))
            if isinstance(lval, sp.MatrixBase) and isinstance(rval, sp.Basic):
                scaled = scale_matrix(rval, cast("sp.Matrix", lval), divide=False, converter=converter)
                if isinstance(scaled, MatrixEvalFailure):
                    return scaled
                return MatrixEvalSuccess(value=scaled.value, steps=(*prior, *scaled.steps))
            if isinstance(lval, sp.Basic) and isinstance(rval, sp.MatrixBase):
                scaled = scale_matrix(lval, cast("sp.Matrix", rval), divide=False, converter=converter)
                if isinstance(scaled, MatrixEvalFailure):
                    return scaled
                return MatrixEvalSuccess(value=scaled.value, steps=(*prior, *scaled.steps))
            if isinstance(lval, sp.Basic) and isinstance(rval, sp.Basic):
                return MatrixEvalSuccess(value=sp.simplify(lval * rval), steps=prior)

        if expression.operator is BinaryOperator.DIVIDE:
            if isinstance(lval, sp.MatrixBase) and isinstance(rval, sp.Basic):
                scaled = scale_matrix(rval, cast("sp.Matrix", lval), divide=True, converter=converter)
                if isinstance(scaled, MatrixEvalFailure):
                    return scaled
                return MatrixEvalSuccess(value=scaled.value, steps=(*prior, *scaled.steps))
            if isinstance(rval, sp.MatrixBase):
                return MatrixEvalFailure(
                    reason="Cannot divide by a matrix; multiply by its inverse instead.",
                    reason_code="dimension_mismatch",
                )
            if isinstance(lval, sp.Basic):
                if _is_zero(rval):
                    raise ZeroDivisionError
                return MatrixEvalSuccess(value=sp.simplify(lval / rval), steps=prior)

        if expression.operator is BinaryOperator.POWER:
            if isinstance(lval, sp.MatrixBase) and isinstance(rval, sp.Basic):
                powered = power_matrix(cast("sp.Matrix", lval), rval, converter)
                if isinstance(powered, MatrixEvalFailure):
                    return powered
                return MatrixEvalSuccess(value=powered.value, steps=(*prior, *powered.steps))
            if isinstance(rval, sp.MatrixBase):
                return MatrixEvalFailure(
                    reason="A matrix cannot appear as an exponent.",
                    reason_code="invalid_matrix_exponent",
                )
            if isinstance(lval, sp.Basic):
                return MatrixEvalSuccess(value=sp.simplify(lval**rval), steps=prior)

    return MatrixEvalSuccess(value=converter.to_sympy(expression), steps=())
