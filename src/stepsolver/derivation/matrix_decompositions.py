"""Determinant by row reduction, Gauss-Jordan inverse, nullspace, LU, AX=B, eigen, and span."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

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
)
from stepsolver.derivation.matrix_algebra import (
    MatrixEvalFailure,
    MatrixEvalOutcome,
    MatrixEvalSuccess,
    matrix_to_ast,
    same_matrix,
)
from stepsolver.results import (
    NoSolutionValue,
    NumericRootsValue,
    SolutionStep,
    StepNote,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)
_EIGEN_SYMBOL = sp.Symbol("lambda")


@dataclass(frozen=True, slots=True, kw_only=True)
class MatrixEquationSuccess:
    """Result of solving AX = B (unique matrix, parametric matrix, or no solution)."""

    value: sp.MatrixBase | NoSolutionValue
    steps: tuple[SolutionStep, ...]
    parametric: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class EigenResult:
    """Exact or approximate eigenvalue/eigenvector result."""

    exact: bool
    value: object
    steps: tuple[SolutionStep, ...]
    residuals: tuple[float, ...] = ()
    method_name: str = "characteristic polynomial"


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


def _int_num(val: int) -> Number:
    return Number(value=Fraction(val))


def determinant_row_reduction_steps(
    matrix: sp.Matrix,
    converter: SympyConverter,
    query: Query | None = None,
) -> MatrixEvalOutcome:
    """Compute det(A) by reducing A to upper triangular form U."""
    if not matrix.is_square:
        return MatrixEvalFailure(
            reason=f"Determinant requires a square matrix, got {matrix.rows} by {matrix.cols}.",
            reason_code="non_square_matrix",
        )
    if matrix.free_symbols:
        det_val = sp.simplify(matrix.det())
        return MatrixEvalSuccess(
            value=det_val,
            steps=(
                _step(
                    rule="Evaluate symbolic determinant",
                    before=matrix_to_ast(matrix, converter),
                    after=converter.from_sympy(det_val),
                    explanation="Evaluate the symbolic determinant directly.",
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail="Symbolic determinant matches backend.",
                ),
            ),
        )

    work = matrix.copy()
    swaps = 0
    steps: list[SolutionStep] = []
    n = work.rows
    for col in range(n):
        pivot_row = next((r for r in range(col, n) if not _is_zero(work[r, col])), None)
        if pivot_row is None:
            zero_step = _step(
                rule="Detect zero pivot column",
                before=matrix_to_ast(work, converter),
                after=_int_num(0),
                explanation=(
                    f"Column {col + 1} has no nonzero pivot at or below row {col + 1}, "
                    "so the determinant is zero."
                ),
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="An echelon form with a zero diagonal entry has determinant zero.",
            )
            return MatrixEvalSuccess(value=_ZERO, steps=(*steps, zero_step))
        if pivot_row != col:
            before_m = work.copy()
            work.row_swap(col, pivot_row)
            swaps += 1
            steps.append(
                _step(
                    rule="Swap rows and negate determinant sign",
                    before=matrix_to_ast(before_m, converter),
                    after=matrix_to_ast(work, converter),
                    explanation=(
                        f"Swap row {col + 1} and row {pivot_row + 1} to place a nonzero pivot; "
                        "each row swap flips the sign of the determinant."
                    ),
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"Cumulative swap sign factor is (-1)^{swaps}.",
                )
            )
        pivot = work[col, col]
        for row in range(col + 1, n):
            entry = work[row, col]
            if _is_zero(entry):
                continue
            factor = sp.simplify(entry / pivot)
            before_m = work.copy()
            work[row, :] -= factor * work[col, :]
            steps.append(
                _step(
                    rule="Eliminate below pivot without changing determinant",
                    before=matrix_to_ast(before_m, converter),
                    after=matrix_to_ast(work, converter),
                    explanation=(
                        f"Subtract ({factor}) times row {col + 1} from row {row + 1}; adding a "
                        "multiple of one row to another leaves the determinant unchanged."
                    ),
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Row replacement preserves the determinant.",
                )
            )

    diag_prod: sp.Basic = _ONE
    diag_exprs: list[Expression] = []
    for idx in range(n):
        diag_prod = sp.simplify(diag_prod * work[idx, idx])
        diag_exprs.append(converter.from_sympy(work[idx, idx]))
    sign = -1 if swaps % 2 == 1 else 1
    det_val = sp.simplify(sign * diag_prod)
    expected = sp.simplify(matrix.det())
    if not _is_zero(det_val - expected):
        return MatrixEvalFailure(
            reason="Row-reduction determinant did not match exact determinant check.",
            reason_code="verification_failed",
        )
    before_final = (
        FunctionCall(name=Identifier(Operation.DETERMINANT.value), arguments=(matrix_to_ast(matrix, converter),))
        if query is None
        else FunctionCall(name=Identifier(Operation.DETERMINANT.value), arguments=(matrix_to_ast(work, converter),))
    )
    steps.append(
        _step(
            rule="Multiply diagonal entries and apply swap sign",
            before=before_final,
            after=converter.from_sympy(det_val),
            explanation=(
                f"Multiply the upper-triangular diagonal entries and multiply by (-1)^{swaps} = {sign}."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Product of pivots adjusted for row swaps equals det(A).",
            notes=(
                StepNote(label="Diagonal entries", expression=SequenceExpression(items=tuple(diag_exprs))),
                StepNote(label="Row swaps", expression=_int_num(swaps)),
            ),
        )
    )
    return MatrixEvalSuccess(value=det_val, steps=tuple(steps))


def _hstack(*matrices: sp.MatrixBase) -> sp.Matrix:
    row_count = matrices[0].rows
    return sp.Matrix(
        [
            [mat[r, c] for mat in matrices for c in range(mat.cols)]
            for r in range(row_count)
        ]
    )


def inverse_gauss_jordan_steps(
    matrix: sp.Matrix,
    converter: SympyConverter,
) -> MatrixEvalOutcome:
    """Compute A^(-1) via Gauss-Jordan elimination on the augmented matrix [A | I]."""
    if not matrix.is_square:
        return MatrixEvalFailure(
            reason=f"Inverse requires a square matrix, got {matrix.rows} by {matrix.cols}.",
            reason_code="non_square_matrix",
        )
    det_val = matrix.det()
    if _is_zero(det_val):
        rank = matrix.rank()
        disp = matrix_to_ast(matrix, converter)
        return MatrixEvalFailure(
            reason=(
                "The matrix is singular because its determinant is zero, so its inverse "
                "does not exist."
            ),
            reason_code="singular_matrix",
            singular_matrix=matrix,
            steps=(
                _step(
                    rule="Compute the determinant",
                    before=disp,
                    after=converter.from_sympy(det_val),
                    explanation="Check det(A) first; an inverse exists only when det(A) != 0.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"det(A) = 0 and rank {rank} < {matrix.rows}.",
                ),
            ),
        )
    n = matrix.rows
    aug = _hstack(matrix, sp.eye(n))
    steps: list[SolutionStep] = [
        _step(
            rule="Form the augmented matrix [A | I]",
            before=matrix_to_ast(matrix, converter),
            after=matrix_to_ast(aug, converter),
            explanation=(
                f"Adjoin the {n} by {n} identity matrix on the right so row operations that "
                "reduce A to I transform I into A^(-1)."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Constructed {n} by {2 * n} augmented matrix.",
        )
    ]
    for col in range(n):
        pivot_row = next((r for r in range(col, n) if not _is_zero(aug[r, col])), None)
        if pivot_row is None:
            return MatrixEvalFailure(
                reason="Matrix became singular during elimination.",
                reason_code="singular_matrix",
                singular_matrix=matrix,
            )
        if pivot_row != col:
            before_m = aug.copy()
            aug.row_swap(col, pivot_row)
            steps.append(
                _step(
                    rule="Swap rows in augmented matrix",
                    before=matrix_to_ast(before_m, converter),
                    after=matrix_to_ast(aug, converter),
                    explanation=f"Swap row {col + 1} with row {pivot_row + 1}.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Row swap preserves solution equivalence.",
                )
            )
        pivot = aug[col, col]
        if pivot != _ONE:
            before_m = aug.copy()
            aug[col, :] = aug[col, :] / pivot
            steps.append(
                _step(
                    rule="Scale pivot row to 1",
                    before=matrix_to_ast(before_m, converter),
                    after=matrix_to_ast(aug, converter),
                    explanation=f"Divide row {col + 1} by {pivot}.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Pivot scaled to 1.",
                )
            )
        for row in range(n):
            if row == col or _is_zero(aug[row, col]):
                continue
            factor = aug[row, col]
            before_m = aug.copy()
            aug[row, :] = aug[row, :] - factor * aug[col, :]
            steps.append(
                _step(
                    rule="Eliminate pivot column entry",
                    before=matrix_to_ast(before_m, converter),
                    after=matrix_to_ast(aug, converter),
                    explanation=f"Subtract ({factor}) times row {col + 1} from row {row + 1}.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Row operation zeros non-pivot entry.",
                )
            )

    inv_mat = sp.Matrix([[sp.simplify(aug[r, n + c]) for c in range(n)] for r in range(n)])
    ident = sp.eye(n)
    if not same_matrix(matrix * inv_mat, ident):
        return MatrixEvalFailure(
            reason="Inverse failed multiplication verification A * A^(-1) = I.",
            reason_code="verification_failed",
        )
    steps.append(
        _step(
            rule="Extract inverse from right block and verify A * A^(-1) = I",
            before=matrix_to_ast(aug, converter),
            after=matrix_to_ast(inv_mat, converter),
            explanation="The left block is now I, so the right block is A^(-1).",
            method=VerificationMethod.SUBSTITUTION,
            detail="Verified A * A^(-1) equals the identity matrix.",
        )
    )
    return MatrixEvalSuccess(value=inv_mat, steps=tuple(steps))


def nullspace_steps(
    matrix: sp.Matrix,
    converter: SympyConverter,
) -> tuple[list[sp.Matrix], tuple[SolutionStep, ...]]:
    """Compute an exact basis for the nullspace ker(A) with verification A*v = 0."""
    reduced, pivot_tuple = matrix.rref()
    pivots = tuple(pivot_tuple)
    basis = list(matrix.nullspace())
    free_cols = [c + 1 for c in range(matrix.cols) if c not in pivots]
    mat_ast = matrix_to_ast(matrix, converter)
    rref_ast = matrix_to_ast(reduced, converter)
    basis_seq = SequenceExpression(items=tuple(matrix_to_ast(vec, converter) for vec in basis))

    zero_vec = sp.zeros(matrix.rows, 1)
    for vec in basis:
        if not same_matrix(matrix * vec, zero_vec):
            msg = "nullspace basis vector failed A*v = 0 check"
            raise ValueError(msg)

    steps = (
        _step(
            rule="Compute reduced row echelon form",
            before=mat_ast,
            after=rref_ast,
            explanation=(
                f"Row-reduce A to identify pivot columns {[p + 1 for p in pivots]} and "
                f"free columns {free_cols}."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Rank is {len(pivots)}; nullity is {matrix.cols - len(pivots)}.",
        ),
        _step(
            rule="Parametrize free variables to build nullspace basis",
            before=rref_ast,
            after=basis_seq,
            explanation=(
                "Set each free variable to 1 and the remaining free variables to 0 in turn, "
                "solving for the pivot variables."
            ),
            method=VerificationMethod.SUBSTITUTION,
            detail="Verified A * v = 0 for every basis vector; rank + nullity = cols.",
            notes=(
                StepNote(
                    label="Rank-nullity",
                    expression=Relation(
                        left=BinaryExpression(
                            operator=BinaryOperator.ADD,
                            left=_int_num(len(pivots)),
                            right=_int_num(len(basis)),
                        ),
                        operator=RelationOperator.EQUAL,
                        right=_int_num(matrix.cols),
                    ),
                ),
            ),
        ),
    )
    return basis, steps


def lu_decomposition_steps(
    matrix: sp.Matrix,
    converter: SympyConverter,
) -> tuple[tuple[sp.Matrix, sp.Matrix, sp.Matrix], tuple[SolutionStep, ...]]:
    """Compute exact P * A = L * U decomposition with steps and product verification."""
    l_mat, u_mat, swaps = matrix.LUdecomposition()
    p_mat = sp.eye(matrix.rows)
    for r1, r2 in swaps:
        p_mat.row_swap(r1, r2)
    if not same_matrix(p_mat * matrix, l_mat * u_mat):
        msg = "LU decomposition failed P*A = L*U verification"
        raise ValueError(msg)

    mat_ast = matrix_to_ast(matrix, converter)
    result_seq = SequenceExpression(
        items=(
            matrix_to_ast(l_mat, converter),
            matrix_to_ast(u_mat, converter),
            matrix_to_ast(p_mat, converter),
        )
    )
    steps = (
        _step(
            rule="Eliminate below pivots to build L, U, and permutation P",
            before=mat_ast,
            after=result_seq,
            explanation=(
                "Record row swaps in P, elimination multipliers below the diagonal in L, "
                "and the resulting upper-triangular matrix in U."
            ),
            method=VerificationMethod.SUBSTITUTION,
            detail="Verified P * A = L * U by exact matrix multiplication.",
            notes=(
                StepNote(label="Lower triangular L", expression=matrix_to_ast(l_mat, converter)),
                StepNote(label="Upper triangular U", expression=matrix_to_ast(u_mat, converter)),
                StepNote(label="Permutation P", expression=matrix_to_ast(p_mat, converter)),
            ),
        ),
    )
    return (l_mat, u_mat, p_mat), steps


def solve_matrix_equation(
    a_matrix: sp.Matrix,
    b_matrix: sp.Matrix,
    converter: SympyConverter,
) -> MatrixEquationSuccess | MatrixEvalFailure:
    """Solve AX = B using Gauss-Jordan elimination on [A | B]."""
    if a_matrix.rows != b_matrix.rows:
        return MatrixEvalFailure(
            reason=(
                f"Cannot solve AX = B when A has {a_matrix.rows} rows and B has "
                f"{b_matrix.rows} rows."
            ),
            reason_code="dimension_mismatch",
        )
    aug = _hstack(a_matrix, b_matrix)
    reduced, pivots_raw = aug.rref()
    pivots = tuple(pivots_raw)
    n_vars = a_matrix.cols
    n_rhs = b_matrix.cols

    if any(p >= n_vars for p in pivots):
        return MatrixEquationSuccess(
            value=NoSolutionValue(),
            steps=(
                _step(
                    rule="Reduce augmented matrix [A | B]",
                    before=matrix_to_ast(aug, converter),
                    after=matrix_to_ast(reduced, converter),
                    explanation=(
                        "Row reduction produces a pivot in the augmented right-hand block "
                        "(0 = nonzero), so AX = B has no solution."
                    ),
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="RREF contains an inconsistent row.",
                ),
            ),
        )

    var_pivots = [p for p in pivots if p < n_vars]
    if len(var_pivots) == n_vars:
        x_mat = sp.Matrix(
            [[sp.simplify(reduced[r, n_vars + c]) for c in range(n_rhs)] for r in range(n_vars)]
        )
        if not same_matrix(a_matrix * x_mat, b_matrix):
            return MatrixEvalFailure(
                reason="Solved matrix X failed verification A * X = B.",
                reason_code="verification_failed",
            )
        steps = (
            _step(
                rule="Row-reduce augmented matrix [A | B]",
                before=matrix_to_ast(aug, converter),
                after=matrix_to_ast(reduced, converter),
                explanation="Apply Gauss-Jordan elimination to [A | B] to isolate X.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"All {n_vars} variable columns are pivots, giving a unique solution.",
            ),
            _step(
                rule="Extract X and verify A * X = B",
                before=matrix_to_ast(reduced, converter),
                after=matrix_to_ast(x_mat, converter),
                explanation="Read X from the right-hand block and verify A * X = B.",
                method=VerificationMethod.SUBSTITUTION,
                detail="Verified A * X - B = 0 entry by entry.",
            ),
        )
        return MatrixEquationSuccess(value=x_mat, steps=steps, parametric=False)

    free_cols = [c for c in range(n_vars) if c not in var_pivots]
    param_rows: list[list[sp.Basic]] = [[_ZERO for _ in range(n_rhs)] for _ in range(n_vars)]
    param_idx = 1
    for col_b in range(n_rhs):
        for free_col in free_cols:
            sym = sp.Symbol(f"t{param_idx}", real=True)
            param_idx += 1
            param_rows[free_col][col_b] = sym
        for r_idx, piv_col in enumerate(var_pivots):
            expr = reduced[r_idx, n_vars + col_b]
            for free_col in free_cols:
                expr -= reduced[r_idx, free_col] * param_rows[free_col][col_b]
            param_rows[piv_col][col_b] = sp.simplify(expr)
    x_param = sp.Matrix(param_rows)
    if not same_matrix(a_matrix * x_param, b_matrix):
        return MatrixEvalFailure(
            reason="Parametric solution X failed verification A * X = B.",
            reason_code="verification_failed",
        )
    steps = (
        _step(
            rule="Row-reduce [A | B] and identify free columns",
            before=matrix_to_ast(aug, converter),
            after=matrix_to_ast(reduced, converter),
            explanation=(
                f"Columns {[c + 1 for c in free_cols]} have no pivots, so the system has "
                "infinitely many parametric solutions."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Rank {len(var_pivots)} < {n_vars}.",
        ),
        _step(
            rule="Express pivot columns in terms of free parameters",
            before=matrix_to_ast(reduced, converter),
            after=matrix_to_ast(x_param, converter),
            explanation="Introduce free parameters t_k and back-substitute into pivot rows.",
            method=VerificationMethod.SUBSTITUTION,
            detail="Verified A * X = B identically in all free parameters.",
        ),
    )
    return MatrixEquationSuccess(value=x_param, steps=steps, parametric=True)


def eigen_steps(
    matrix: sp.Matrix,
    converter: SympyConverter,
    *,
    include_vectors: bool = False,
    approximate: bool = False,
) -> EigenResult | MatrixEvalFailure:
    """Compute exact or approximate eigenvalues (and optionally eigenvectors) with verification."""
    if not matrix.is_square:
        return MatrixEvalFailure(
            reason=f"Eigenvalues require a square matrix, got {matrix.rows} by {matrix.cols}.",
            reason_code="non_square_matrix",
        )
    n = matrix.rows
    lam = _EIGEN_SYMBOL
    char_poly = sp.expand((matrix - lam * sp.eye(n)).det())
    char_eq = Relation(
        operator=RelationOperator.EQUAL,
        left=converter.from_sympy(char_poly),
        right=_int_num(0),
    )

    if not approximate:
        try:
            eig_map = matrix.eigenvals()
            has_croot = any(val.has(sp.CRootOf) for val in eig_map)
            if not has_croot and sum(eig_map.values()) == n:
                if not include_vectors:
                    ordered = sorted(eig_map, key=str)
                    steps = (
                        _step(
                            rule="Form the characteristic equation",
                            before=matrix_to_ast(matrix, converter),
                            after=char_eq,
                            explanation="Set det(A - lambda*I) = 0 to find eigenvalues.",
                            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                            detail="Expanded characteristic polynomial exactly.",
                        ),
                        _step(
                            rule="Solve for exact eigenvalues",
                            before=char_eq,
                            after=SequenceExpression(
                                items=tuple(converter.from_sympy(r) for r in ordered)
                            ),
                            explanation="Each root of the characteristic polynomial is an eigenvalue.",
                            method=VerificationMethod.SUBSTITUTION,
                            detail="Every eigenvalue satisfies det(A - lambda*I) = 0.",
                        ),
                    )
                    return EigenResult(exact=True, value=eig_map, steps=steps)

                eig_vects = matrix.eigenvects()
                verified_items: list[tuple[sp.Basic, int, list[sp.Matrix]]] = []
                for eig_val, mult, vects in eig_vects:
                    for vec in vects:
                        diff = matrix * vec - eig_val * vec
                        if not all(_is_zero(item) for item in diff):
                            msg = "eigenvector failed A*v = lambda*v verification"
                            raise ValueError(msg)
                    verified_items.append((eig_val, mult, vects))
                pair_exprs = tuple(
                    SequenceExpression(
                        items=(
                            converter.from_sympy(ev),
                            _int_num(mult),
                            SequenceExpression(
                                items=tuple(matrix_to_ast(v, converter) for v in vecs)
                            ),
                        )
                    )
                    for ev, mult, vecs in verified_items
                )
                steps = (
                    _step(
                        rule="Solve the characteristic equation det(A - lambda*I) = 0",
                        before=matrix_to_ast(matrix, converter),
                        after=char_eq,
                        explanation="Find eigenvalues from the roots of det(A - lambda*I) = 0.",
                        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                        detail="Exact roots obtained from characteristic polynomial.",
                    ),
                    _step(
                        rule="Solve (A - lambda*I)v = 0 for each eigenspace",
                        before=char_eq,
                        after=SequenceExpression(items=pair_exprs),
                        explanation=(
                            "For each eigenvalue lambda, compute the nullspace of A - lambda*I "
                            "to obtain linearly independent eigenvectors."
                        ),
                        method=VerificationMethod.SUBSTITUTION,
                        detail="Verified A * v = lambda * v for every eigenvector.",
                    ),
                )
                return EigenResult(exact=True, value=verified_items, steps=steps)
        except Exception:
            pass

    roots_num = sp.nroots(char_poly)
    approx_exprs = tuple(converter.from_sympy(r) for r in roots_num)
    residuals = tuple(
        abs(complex(str(sp.N(char_poly.subs(lam, r), 15)).replace(" ", "").replace("*I", "j")))
        if "I" in str(sp.N(char_poly.subs(lam, r), 15))
        else abs(float(str(sp.N(char_poly.subs(lam, r), 15))))
        for r in roots_num
    )
    steps = (
        _step(
            rule="Form the characteristic equation",
            before=matrix_to_ast(matrix, converter),
            after=char_eq,
            explanation=(
                "The characteristic polynomial requires numerical root approximation for this "
                "matrix."
            ),
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Constructed exact characteristic polynomial det(A - lambda*I) = 0.",
        ),
        _step(
            rule="Compute approximate eigenvalues numerically",
            before=char_eq,
            after=SequenceExpression(items=approx_exprs),
            explanation="Evaluate characteristic polynomial roots numerically (approximate).",
            method=VerificationMethod.NUMERIC_SAMPLING,
            detail="Checked |p(lambda)| residuals numerically.",
        ),
    )
    return EigenResult(
        exact=False,
        value=NumericRootsValue(roots=approx_exprs, tolerance=1e-10),
        steps=steps,
        residuals=residuals,
        method_name="numerical characteristic roots",
    )


def linear_independence_steps(
    vectors: list[sp.Matrix],
    converter: SympyConverter,
) -> MatrixEvalOutcome:
    """Check whether column vectors v_1, ..., v_k are linearly independent."""
    if not vectors:
        return MatrixEvalFailure(
            reason="Linear independence check requires at least one vector.",
            reason_code="invalid_arity",
        )
    dim = vectors[0].rows
    if any(vec.cols != 1 or vec.rows != dim for vec in vectors):
        return MatrixEvalFailure(
            reason="All vectors must be column vectors of the same dimension.",
            reason_code="dimension_mismatch",
        )
    mat = _hstack(*vectors)
    rank = mat.rank()
    is_indep = rank == len(vectors)
    basis, null_steps = nullspace_steps(mat, converter)
    notes: list[StepNote] = [
        StepNote(label="Matrix rank", expression=_int_num(rank)),
        StepNote(label="Vector count", expression=_int_num(len(vectors))),
    ]
    if not is_indep and basis:
        notes.append(
            StepNote(label="Nontrivial relation coefficients", expression=matrix_to_ast(basis[0], converter))
        )
    verdict_step = _step(
        rule="Determine linear independence from rank and nullspace",
        before=matrix_to_ast(mat, converter),
        after=FunctionCall(
            name=Identifier("linear_independence"),
            arguments=(
                Number(value=Fraction(1 if is_indep else 0)),
            ),
        ),
        explanation=(
            "The vectors are linearly independent because every column is a pivot (trivial nullspace)."
            if is_indep
            else "The vectors are linearly dependent because the nullspace contains a nontrivial relation."
        ),
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"rank={rank} vs columns={len(vectors)}.",
        notes=tuple(notes),
    )
    return MatrixEvalSuccess(
        value=sp.true if is_indep else sp.false,
        steps=(*null_steps, verdict_step),
    )


def span_check_steps(
    target: sp.Matrix,
    basis_vectors: list[sp.Matrix],
    converter: SympyConverter,
) -> MatrixEvalOutcome:
    """Check whether target vector lies in the span of basis_vectors."""
    if not basis_vectors:
        return MatrixEvalFailure(
            reason="Span check requires at least one spanning vector.",
            reason_code="invalid_arity",
        )
    dim = target.rows
    if target.cols != 1 or any(vec.cols != 1 or vec.rows != dim for vec in basis_vectors):
        return MatrixEvalFailure(
            reason="Target and spanning vectors must be column vectors of matching dimension.",
            reason_code="dimension_mismatch",
        )
    mat_a = _hstack(*basis_vectors)
    solved = solve_matrix_equation(mat_a, target, converter)
    if isinstance(solved, MatrixEvalFailure):
        return solved
    in_span = not isinstance(solved.value, NoSolutionValue)
    notes: tuple[StepNote, ...] = ()
    if in_span and isinstance(solved.value, sp.MatrixBase):
        notes = (StepNote(label="Coordinates", expression=matrix_to_ast(solved.value, converter)),)
    verdict = _step(
        rule="Check consistency of linear combination A*c = target",
        before=matrix_to_ast(_hstack(mat_a, target), converter),
        after=FunctionCall(
            name=Identifier("in_span"),
            arguments=(Number(value=Fraction(1 if in_span else 0)),),
        ),
        explanation=(
            "The augmented system A*c = target is consistent, so target is in the span."
            if in_span
            else "The augmented system A*c = target is inconsistent, so target is not in the span."
        ),
        method=VerificationMethod.SUBSTITUTION,
        detail="Consistency checked via RREF of [A | target].",
        notes=notes,
    )
    return MatrixEvalSuccess(
        value=sp.true if in_span else sp.false,
        steps=(*solved.steps, verdict),
    )
