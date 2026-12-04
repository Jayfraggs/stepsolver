"""Comprehensive tests for Part 16 matrices and linear algebra toolkit."""

from __future__ import annotations

import random
from fractions import Fraction

import pytest

from stepsolver import (
    BooleanValue,
    ExactResult,
    MatrixPayload,
    MatrixValue,
    MethodRegistry,
    NoSolutionValue,
    NumericResult,
    ScalarValue,
    SequenceValue,
    SingularMatrixResult,
    Solver,
    UnsolvedResult,
    format_ascii,
    format_expression,
    matrix_payload,
    parse,
    solve_payload,
)
from stepsolver.ast import Number

_TWO = 2
_THREE = 3
_FOUR = 4
_FIVE = 5
_ZERO = Fraction(0)


@pytest.fixture
def solver() -> Solver:
    """Provide a default Solver instance."""
    return Solver()


def _matrix_to_fracs(value: MatrixValue) -> list[list[Fraction]]:
    result: list[list[Fraction]] = []
    for row in value.rows:
        out_row: list[Fraction] = []
        for cell in row:
            assert isinstance(cell, Number)
            out_row.append(cell.value)
        result.append(out_row)
    return result


def _mat_mul_fracs(a: list[list[Fraction]], b: list[list[Fraction]]) -> list[list[Fraction]]:
    return [
        [sum((a[r][k] * b[k][c] for k in range(len(b))), _ZERO) for c in range(len(b[0]))]
        for r in range(len(a))
    ]


def _scalar_from_result(result: ExactResult) -> Fraction:
    assert isinstance(result.value, ScalarValue)
    assert isinstance(result.value.expression, Number)
    return result.value.expression.value


def test_matrix_arithmetic_expressions_and_dot_products(solver: Solver) -> None:
    """Matrix add, subtract, scalar multiply, and multiply explain steps and dot products."""
    added = solver.solve("matrix([[1, 2], [3, 4]]) + matrix([[5, 6], [7, 8]])")
    assert isinstance(added, ExactResult)
    assert isinstance(added.value, MatrixValue)
    assert _matrix_to_fracs(added.value) == [
        [Fraction(6), Fraction(8)],
        [Fraction(10), Fraction(12)],
    ]
    assert added.steps

    sub = solver.matrix_subtract([[5, 3], [2, 1]], [[1, 4], [2, -1]])
    assert isinstance(sub, ExactResult)
    assert isinstance(sub.value, MatrixValue)
    assert _matrix_to_fracs(sub.value) == [
        [Fraction(4), Fraction(-1)],
        [Fraction(0), Fraction(2)],
    ]

    scaled = solver.matrix_scale(Fraction(1, 2), [[2, 4], [6, 8]])
    assert isinstance(scaled, ExactResult)
    assert isinstance(scaled.value, MatrixValue)
    assert _matrix_to_fracs(scaled.value) == [
        [Fraction(1), Fraction(2)],
        [Fraction(3), Fraction(4)],
    ]

    prod = solver.solve("matrix([[1, 2], [3, 4]]) * matrix([[2, 0], [1, 2]])")
    assert isinstance(prod, ExactResult)
    assert isinstance(prod.value, MatrixValue)
    assert _matrix_to_fracs(prod.value) == [
        [Fraction(4), Fraction(4)],
        [Fraction(10), Fraction(8)],
    ]
    assert any("dot product" in step.rule.lower() for step in prod.steps)
    assert any(
        any("dot product" in note.label.lower() for note in step.notes) for step in prod.steps
    )


def test_dimension_mismatches_return_explained_errors_not_exceptions(solver: Solver) -> None:
    """Dimension mismatches and non-square calls return UnsolvedResult with reason_code."""
    bad_add = solver.matrix_add([[1, 2]], [[1], [2]])
    assert isinstance(bad_add, UnsolvedResult)
    assert bad_add.reason_code == "dimension_mismatch"
    assert "dimensions differ" in bad_add.reason

    bad_mul = solver.solve("matrix([[1, 2, 3], [4, 5, 6]]) * matrix([[1, 2], [3, 4]])")
    assert isinstance(bad_mul, UnsolvedResult)
    assert bad_mul.reason_code == "dimension_mismatch"
    assert "inner dimensions" in bad_mul.reason

    bad_det = solver.solve("det(matrix([[1, 2, 3], [4, 5, 6]]))")
    assert isinstance(bad_det, UnsolvedResult)
    assert bad_det.reason_code == "non_square_matrix"

    bad_trace = solver.matrix_trace([[1, 2, 3], [4, 5, 6]])
    assert isinstance(bad_trace, UnsolvedResult)
    assert bad_trace.reason_code == "non_square_matrix"

    bad_inv = solver.matrix_inverse([[1, 2, 3], [4, 5, 6]])
    assert isinstance(bad_inv, UnsolvedResult)
    assert bad_inv.reason_code == "non_square_matrix"


def test_transpose_trace_powers_and_matrix_payload(solver: Solver) -> None:
    """Transpose, integer powers, trace, and MatrixPayload preserve exact rationals and views."""
    tr = solver.matrix_transpose([[1, 2, 3], [4, 5, 6]])
    assert isinstance(tr, ExactResult)
    assert isinstance(tr.value, MatrixValue)
    assert _matrix_to_fracs(tr.value) == [
        [Fraction(1), Fraction(4)],
        [Fraction(2), Fraction(5)],
        [Fraction(3), Fraction(6)],
    ]
    payload = matrix_payload(tr)
    assert isinstance(payload, MatrixPayload)
    assert payload.row_count == _THREE
    assert payload.col_count == _TWO
    assert payload.rows == (("1", "4"), ("2", "5"), ("3", "6"))
    assert r"\begin{bmatrix}" in payload.latex

    solve_pl = solve_payload(tr)
    assert solve_pl.matrix_data == payload

    trace_res = solver.matrix_trace([[2, 9], [-1, 5]])
    assert isinstance(trace_res, ExactResult)
    assert _scalar_from_result(trace_res) == Fraction(7)

    p0 = solver.matrix_power([[2, 1], [1, 3]], 0)
    assert isinstance(p0, ExactResult)
    assert isinstance(p0.value, MatrixValue)
    assert _matrix_to_fracs(p0.value) == [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(1)]]

    p3 = solver.matrix_power([[1, 1], [0, 1]], 3)
    assert isinstance(p3, ExactResult)
    assert isinstance(p3.value, MatrixValue)
    assert _matrix_to_fracs(p3.value) == [[Fraction(1), Fraction(3)], [Fraction(0), Fraction(1)]]

    p_neg = solver.matrix_power([[1, 2], [0, 1]], -2)
    assert isinstance(p_neg, ExactResult)
    assert isinstance(p_neg.value, MatrixValue)
    assert _matrix_to_fracs(p_neg.value) == [
        [Fraction(1), Fraction(-4)],
        [Fraction(0), Fraction(1)],
    ]

    p_sing = solver.matrix_power([[1, 2], [2, 4]], -1)
    assert isinstance(p_sing, SingularMatrixResult)


def test_determinant_and_inverse_methods_registered_and_cross_validated(solver: Solver) -> None:
    """Cofactor vs row-reduction det and adjugate vs Gauss-Jordan inverse agree via Part 08."""
    registry = MethodRegistry.with_defaults()

    det_query = parse("det(matrix([[2, 1, 3], [0, -1, 4], [1, 2, 1]]))")
    det_methods = {m.id for m in registry.applicable_methods(det_query)}
    assert {"determinant-cofactor", "determinant-row-reduction"}.issubset(det_methods)
    det_derivs = registry.cross_validate(det_query)
    assert len(det_derivs) >= _TWO
    assert all(d.steps for d in det_derivs)

    inv_query = parse("inverse(matrix([[2, 1, 0], [1, 1, 1], [0, 1, 3]]))")
    inv_methods = {m.id for m in registry.applicable_methods(inv_query)}
    assert {"inverse-adjugate", "inverse-gauss-jordan"}.issubset(inv_methods)
    inv_derivs = registry.cross_validate(inv_query)
    assert len(inv_derivs) >= _TWO

    # 4x4 matrix inverse uses Gauss-Jordan automatically.
    inv4 = solver.matrix_inverse([[1, 0, 2, 0], [0, 1, 0, 1], [0, 0, 1, 0], [0, 0, 0, 2]])
    assert isinstance(inv4, ExactResult)
    assert isinstance(inv4.value, MatrixValue)
    assert any("augmented" in step.rule.lower() for step in inv4.steps)


def test_nullspace_lu_and_matrix_equations(solver: Solver) -> None:
    """Nullspace, LU decomposition, and AX=B cover unique, parametric, and no-solution cases."""
    ns = solver.matrix_nullspace([[1, 2, 1], [2, 4, 2]])
    assert isinstance(ns, ExactResult)
    assert isinstance(ns.value, SequenceValue)
    assert len(ns.value.items) == _TWO

    lu = solver.matrix_lu([[2, 1, 1], [4, -6, 0], [-2, 7, 2]])
    assert isinstance(lu, ExactResult)
    assert isinstance(lu.value, SequenceValue)
    assert len(lu.value.items) == _THREE
    l_val, u_val, p_val = lu.value.items
    assert isinstance(l_val, MatrixValue)
    assert isinstance(u_val, MatrixValue)
    assert isinstance(p_val, MatrixValue)
    a_fracs = [
        [Fraction(2), Fraction(1), Fraction(1)],
        [Fraction(4), Fraction(-6), Fraction(0)],
        [Fraction(-2), Fraction(7), Fraction(2)],
    ]
    assert _mat_mul_fracs(_matrix_to_fracs(p_val), a_fracs) == _mat_mul_fracs(
        _matrix_to_fracs(l_val), _matrix_to_fracs(u_val)
    )

    ax_unique = solver.matrix_solve_equation([[2, 1], [1, -1]], [[5, 3], [1, 0]])
    assert isinstance(ax_unique, ExactResult)
    assert isinstance(ax_unique.value, MatrixValue)
    assert _matrix_to_fracs(ax_unique.value) == [
        [Fraction(2), Fraction(1)],
        [Fraction(1), Fraction(1)],
    ]

    ax_none = solver.matrix_solve_equation([[1, 1], [1, 1]], [[1], [2]])
    assert isinstance(ax_none, ExactResult)
    assert isinstance(ax_none.value, NoSolutionValue)

    ax_inf = solver.matrix_solve_equation([[1, 1], [2, 2]], [[3], [6]])
    assert isinstance(ax_inf, ExactResult)
    assert isinstance(ax_inf.value, MatrixValue)
    assert "t1" in format_expression(ax_inf.value.rows[0][0])


def test_eigenvalues_eigenvectors_and_approximate_degree5(solver: Solver) -> None:
    """Exact eigenvalues/eigenvectors satisfy Av=λv; degree-5 companion falls back honestly."""
    ev = solver.matrix_eigenvectors([[4, 1], [2, 3]])
    assert isinstance(ev, ExactResult)
    assert isinstance(ev.value, SequenceValue)
    assert ev.steps
    assert "A * v = lambda * v" in ev.steps[-1].verification.detail

    # Companion matrix for x^5 - x - 1 = 0 (unsolvable in radicals -> NumericResult).
    companion5 = [
        [0, 0, 0, 0, 1],
        [1, 0, 0, 0, 1],
        [0, 1, 0, 0, 0],
        [0, 0, 1, 0, 0],
        [0, 0, 0, 1, 0],
    ]
    approx = solver.matrix_eigenvalues(companion5)
    assert isinstance(approx, NumericResult)
    assert len(approx.value.roots) == _FIVE
    assert all(res < 1e-8 for res in approx.residuals)


def test_linear_systems_via_matrices_and_part10_methods(solver: Solver) -> None:
    """Gauss-Jordan and Cramer solve linear systems and register with MethodRegistry."""
    gj_unique = solver.solve_linear_system_matrix(["2*x + y = 5", "x - y = 1"], ["x", "y"])
    cramer_unique = solver.solve_linear_system_matrix(
        ["2*x + y = 5", "x - y = 1"], ["x", "y"], method="cramer"
    )
    assert isinstance(gj_unique, ExactResult)
    assert isinstance(cramer_unique, ExactResult)
    assert gj_unique.value == cramer_unique.value
    assert "{x: 2, y: 1}" in format_ascii(gj_unique)

    gj_none = solver.solve_linear_system_matrix(["x + y = 1", "x + y = 2"], ["x", "y"])
    assert isinstance(gj_none, ExactResult)
    assert isinstance(gj_none.value, NoSolutionValue)

    gj_inf = solver.solve_linear_system_matrix(["x + y = 2", "2*x + 2*y = 4"], ["x", "y"])
    assert isinstance(gj_inf, ExactResult)
    assert "2 - y" in format_ascii(gj_inf)

    registry = MethodRegistry.with_defaults()
    sys_query = parse("solve([2*x + y = 5, x - y = 1], [x, y])")
    methods = {m.id for m in registry.applicable_methods(sys_query)}
    assert {"system-gauss-jordan", "system-cramer"}.issubset(methods)

    # Cramer must NOT apply when det(A) = 0.
    sing_query = parse("solve([x + y = 2, 2*x + 2*y = 4], [x, y])")
    sing_methods = {m.id for m in registry.applicable_methods(sing_query)}
    assert "system-gauss-jordan" in sing_methods
    assert "system-cramer" not in sing_methods


def test_linear_independence_and_span_stretch(solver: Solver) -> None:
    """Linear independence and span checks handle independent, dependent, and out-of-span inputs."""
    indep = solver.matrix_linear_independence([[1, 0, 0], [0, 1, 0], [0, 0, 1]])
    assert isinstance(indep, ExactResult)
    assert isinstance(indep.value, BooleanValue)
    assert indep.value.value is True

    dep = solver.matrix_linear_independence([[1, 2], [2, 4], [3, 6]])
    assert isinstance(dep, ExactResult)
    assert isinstance(dep.value, BooleanValue)
    assert dep.value.value is False

    in_span = solver.matrix_in_span([5, 7], [[1, 2], [3, 1]])
    assert isinstance(in_span, ExactResult)
    assert isinstance(in_span.value, BooleanValue)
    assert in_span.value.value is True

    not_in_span = solver.matrix_in_span([0, 0, 1], [[1, 0, 0], [0, 1, 0]])
    assert isinstance(not_in_span, ExactResult)
    assert isinstance(not_in_span.value, BooleanValue)
    assert not_in_span.value.value is False


def test_matrix_properties_on_seeded_random_integer_matrices(solver: Solver) -> None:
    """Property checks: det(AB)=det(A)det(B), A*inv(A)=I, rank-nullity, and zero/singular edges."""
    rng = random.Random(1601)

    for size in (_TWO, _THREE):
        for _ in range(5):
            a_rows = [[rng.randint(-4, 4) for _ in range(size)] for _ in range(size)]
            b_rows = [[rng.randint(-4, 4) for _ in range(size)] for _ in range(size)]
            det_a_res = solver.matrix_det(a_rows)
            det_b_res = solver.matrix_det(b_rows)
            prod_res = solver.matrix_multiply(a_rows, b_rows)
            assert isinstance(det_a_res, ExactResult)
            assert isinstance(det_b_res, ExactResult)
            assert isinstance(prod_res, ExactResult)
            assert isinstance(prod_res.value, MatrixValue)
            det_ab_res = solver.matrix_det(_matrix_to_fracs(prod_res.value))
            assert isinstance(det_ab_res, ExactResult)
            assert _scalar_from_result(det_ab_res) == (
                _scalar_from_result(det_a_res) * _scalar_from_result(det_b_res)
            )

            # Determinant method agreement: cofactor vs row reduction.
            det_rr = solver.matrix_det(a_rows, method="determinant-row-reduction")
            assert isinstance(det_rr, ExactResult)
            assert _scalar_from_result(det_rr) == _scalar_from_result(det_a_res)

            # Check A * inv(A) = I when invertible, or SingularMatrixResult when det(A) == 0.
            inv_res = solver.matrix_inverse(a_rows)
            if _scalar_from_result(det_a_res) == _ZERO:
                assert isinstance(inv_res, SingularMatrixResult)
            else:
                assert isinstance(inv_res, ExactResult)
                assert isinstance(inv_res.value, MatrixValue)
                eye_res = solver.matrix_multiply(a_rows, _matrix_to_fracs(inv_res.value))
                assert isinstance(eye_res, ExactResult)
                assert isinstance(eye_res.value, MatrixValue)
                expected_eye = [
                    [Fraction(1 if r == c else 0) for c in range(size)] for r in range(size)
                ]
                assert _matrix_to_fracs(eye_res.value) == expected_eye

    # Rank-nullity on rectangular and zero matrices: rank(A) + nullity(A) = cols.
    rect_cases: list[list[list[int]]] = [
        [[0, 0, 0], [0, 0, 0]],
        [[1, 2, 3, 4], [2, 4, 6, 8]],
    ]
    for _ in range(6):
        rect_cases.append([[rng.randint(-3, 3) for _ in range(_FOUR)] for _ in range(_THREE)])

    for mat_rows in rect_cases:
        rank_res = solver.matrix_rank(mat_rows)
        null_res = solver.matrix_nullspace(mat_rows)
        assert isinstance(rank_res, ExactResult)
        assert isinstance(null_res, ExactResult)
        assert isinstance(null_res.value, SequenceValue)
        rank_val = int(_scalar_from_result(rank_res))
        nullity = len(null_res.value.items)
        assert rank_val + nullity == len(mat_rows[0])


def test_compound_matrix_expressions_and_error_branches(solver: Solver) -> None:
    """Nested matrix expressions and mismatched/invalid matrix operations return clean results."""
    combo = solver.solve(
        "transpose(matrix([[1, 2], [3, 4]])) + 2 * inverse(matrix([[1, 0], [1, 1]])) "
        "- matrix([[2, 2], [2, 2]]) / 2"
    )
    assert isinstance(combo, ExactResult)
    assert isinstance(combo.value, MatrixValue)
    assert _matrix_to_fracs(combo.value) == [
        [Fraction(2), Fraction(2)],
        [Fraction(-1), Fraction(5)],
    ]

    nested_scalar = solver.solve(
        "2 * trace(matrix([[1, 2], [3, 4]])) + det(matrix([[2, 0], [0, 3]])) + (1 + 2 * 3)"
    )
    assert isinstance(nested_scalar, ExactResult)
    assert _scalar_from_result(nested_scalar) == Fraction(23)

    det_nested = solver.solve("det(matrix([[1, 2], [3, 4]]) * transpose(matrix([[1, 0], [2, 1]])))")
    assert isinstance(det_nested, ExactResult)
    assert _scalar_from_result(det_nested) == Fraction(-2)

    tr_inv = solver.solve("trace(inverse(matrix([[2, 1], [1, 1]])))")
    assert isinstance(tr_inv, ExactResult)
    assert _scalar_from_result(tr_inv) == Fraction(3)

    neg_mat = solver.solve("-matrix([[1, -2], [3, 0]]) + (+matrix([[1, 0], [0, 1]]))")
    assert isinstance(neg_mat, ExactResult)
    assert isinstance(neg_mat.value, MatrixValue)
    assert _matrix_to_fracs(neg_mat.value) == [
        [Fraction(0), Fraction(2)],
        [Fraction(-3), Fraction(1)],
    ]

    neg_pow_expr = solver.solve("matrix([[1, 2], [0, 1]]) ** (-1)")
    assert isinstance(neg_pow_expr, ExactResult)
    assert isinstance(neg_pow_expr.value, MatrixValue)

    right_scale = solver.solve("matrix([[1, 2], [3, 4]]) * 3")
    assert isinstance(right_scale, ExactResult)
    assert isinstance(right_scale.value, MatrixValue)
    assert _matrix_to_fracs(right_scale.value) == [
        [Fraction(3), Fraction(6)],
        [Fraction(9), Fraction(12)],
    ]

    approx_add = solver.solve("matrix([[1, 2], [3, 4]]) + matrix([[0.5, 0.25], [0.5, 0.75]])")
    assert isinstance(approx_add, ExactResult)
    assert approx_add.steps

    scalar_ops = solver.solve("det(matrix([[2]])) ** 2 + 4 / 2 - 1 + (-3)")
    assert isinstance(scalar_ops, ExactResult)
    assert _scalar_from_result(scalar_ops) == Fraction(2)

    for query_text, expected_code in (
        ("matrix([[1, 2], [3, 4]]) + 5", "dimension_mismatch"),
        ("5 / matrix([[1, 2], [3, 4]])", "dimension_mismatch"),
        ("2 ** matrix([[1, 2], [3, 4]])", "invalid_matrix_exponent"),
        ("matrix([[1, 2], [3, 4]]) ** (1/2)", "invalid_matrix_exponent"),
        ("2 * transpose(det(matrix([[1]])))", "invalid_matrix"),
        ("2 * trace(det(matrix([[1]])))", "invalid_matrix"),
        ("2 * inverse(det(matrix([[1]])))", "invalid_matrix"),
        ("2 * det(det(matrix([[1]])))", "invalid_matrix"),
        ("2 * transpose(matrix([[1]]), matrix([[2]]))", "invalid_arity"),
        ("2 * trace(matrix([[1]]), matrix([[2]]))", "invalid_arity"),
        ("2 * inverse(matrix([[1]]), matrix([[2]]))", "invalid_arity"),
        ("2 * det(matrix([[1]]), matrix([[2]]))", "invalid_arity"),
        ("2 * transpose(matrix([[1, 2]]) + 5)", "dimension_mismatch"),
        ("2 * trace(matrix([[1, 2]]) + 5)", "dimension_mismatch"),
        ("2 * inverse(matrix([[1, 2]]) + 5)", "dimension_mismatch"),
        ("2 * det(matrix([[1, 2]]) + 5)", "dimension_mismatch"),
        ("-(matrix([[1, 2]]) + 5)", "dimension_mismatch"),
        ("matrix([[1, 2]]) + (matrix([[1, 2]]) + 5)", "dimension_mismatch"),
        ("2 * (matrix([[1, 2]]) + 5)", "dimension_mismatch"),
        ("(matrix([[1, 2]]) + 5) * 2", "dimension_mismatch"),
        ("(matrix([[1, 2]]) + 5) / 2", "dimension_mismatch"),
        ("2 * det(matrix([[1, 2, 3], [4, 5, 6]]))", "non_square_matrix"),
        ("2 * trace(matrix([[1, 2, 3], [4, 5, 6]]))", "non_square_matrix"),
        ("2 * inverse(matrix([[1, 2, 3], [4, 5, 6]]))", "non_square_matrix"),
        ("inverse(matrix([[1, 2, 3], [4, 5, 6]]))", "non_square_matrix"),
    ):
        err = solver.solve(query_text)
        assert isinstance(err, UnsolvedResult)
        assert err.reason_code == expected_code

    sing_nested = solver.solve("inverse(matrix([[1, 2], [2, 4]])) * matrix([[1, 0], [0, 1]])")
    assert isinstance(sing_nested, SingularMatrixResult)

    non_sq_pow = solver.matrix_power([[1, 2, 3], [4, 5, 6]], 2)
    assert isinstance(non_sq_pow, UnsolvedResult)
    assert non_sq_pow.reason_code == "non_square_matrix"

    bad_neg_pow = solver.matrix_power([[1, 2], [3, 4]], -1)
    assert isinstance(bad_neg_pow, ExactResult)
    mat_div_zero = solver.solve("matrix([[1, 2], [3, 4]]) / 0")
    assert mat_div_zero.__class__.__name__ == "UndefinedResult"


def test_decomposition_and_system_edge_branches(solver: Solver) -> None:
    """Exercise zero-pivot det, full-rank nullspace, LU row swaps, AX=B & system edges."""
    import sympy as sp

    from stepsolver.derivation.matrix_algebra import MatrixEvalFailure
    from stepsolver.derivation.matrix_decompositions import (
        determinant_row_reduction_steps,
        inverse_gauss_jordan_steps,
        linear_independence_steps,
        span_check_steps,
    )
    from stepsolver.sympy_conversion import SympyConverter

    det_zero = solver.matrix_det(
        [[1, 2, 3], [2, 4, 6], [0, 1, 1]],
        method="determinant-row-reduction",
    )
    assert isinstance(det_zero, ExactResult)
    assert _scalar_from_result(det_zero) == Fraction(0)

    converter = SympyConverter()
    non_sq_rr = determinant_row_reduction_steps(
        sp.Matrix(
            [
                [sp.Integer(1), sp.Integer(2), sp.Integer(3)],
                [sp.Integer(4), sp.Integer(5), sp.Integer(6)],
            ]
        ),
        converter,
    )
    assert isinstance(non_sq_rr, MatrixEvalFailure)
    assert non_sq_rr.reason_code == "non_square_matrix"

    sym_det_rr = solver.matrix_det([["a", 1], [0, "b"]], method="determinant-row-reduction")
    assert isinstance(sym_det_rr, ExactResult)
    assert sym_det_rr.steps

    inv_swap = solver.matrix_inverse([[0, 1], [1, 1]], method="inverse-gauss-jordan")
    assert isinstance(inv_swap, ExactResult)
    assert isinstance(inv_swap.value, MatrixValue)

    non_sq_gj = inverse_gauss_jordan_steps(
        sp.Matrix(
            [
                [sp.Integer(1), sp.Integer(2), sp.Integer(3)],
                [sp.Integer(4), sp.Integer(5), sp.Integer(6)],
            ]
        ),
        converter,
    )
    assert isinstance(non_sq_gj, MatrixEvalFailure)
    assert non_sq_gj.reason_code == "non_square_matrix"
    sing_gj = inverse_gauss_jordan_steps(
        sp.Matrix([[sp.Integer(1), sp.Integer(2)], [sp.Integer(2), sp.Integer(4)]]),
        converter,
    )
    assert isinstance(sing_gj, MatrixEvalFailure)
    assert sing_gj.reason_code == "singular_matrix"
    empty_indep = linear_independence_steps([], converter)
    assert isinstance(empty_indep, MatrixEvalFailure)
    empty_span = span_check_steps(sp.Matrix([[sp.Integer(1)], [sp.Integer(0)]]), [], converter)
    assert isinstance(empty_span, MatrixEvalFailure)

    lu_swap = solver.matrix_lu([[0, 1], [1, 1]])
    assert isinstance(lu_swap, ExactResult)
    assert isinstance(lu_swap.value, SequenceValue)
    assert len(lu_swap.value.items) == _THREE

    rect_lu = solver.matrix_lu([[1, 2, 3], [4, 5, 6]])
    assert isinstance(rect_lu, ExactResult)
    assert isinstance(rect_lu.value, SequenceValue)
    assert len(rect_lu.value.items) == _THREE

    full_null = solver.matrix_nullspace([[1, 0], [0, 1]])
    assert isinstance(full_null, ExactResult)
    assert isinstance(full_null.value, SequenceValue)
    assert len(full_null.value.items) == 0

    approx_eig = solver.matrix_eigenvalues([[1, 2], [3, 4]], approximate=True)
    assert isinstance(approx_eig, NumericResult)
    assert len(approx_eig.value.roots) == _TWO

    approx_eigvec = solver.matrix_eigenvectors(
        [
            [0, 0, 0, 0, -1],
            [1, 0, 0, 0, 0],
            [0, 1, 0, 0, 0],
            [0, 0, 1, 0, 0],
            [0, 0, 0, 1, 1],
        ]
    )
    assert isinstance(approx_eigvec, NumericResult)
    assert len(approx_eigvec.value.roots) == _FIVE

    bad_eig = solver.matrix_eigenvectors([[1, 2, 3], [4, 5, 6]])
    assert isinstance(bad_eig, UnsolvedResult)
    assert bad_eig.reason_code == "non_square_matrix"

    bad_ax = solver.matrix_solve_equation([[1, 2], [3, 4]], [[1], [2], [3]])
    assert isinstance(bad_ax, UnsolvedResult)
    assert bad_ax.reason_code == "dimension_mismatch"

    bad_indep = solver.matrix_linear_independence([[1, 2], [1, 2, 3]])
    assert isinstance(bad_indep, UnsolvedResult)
    assert bad_indep.reason_code == "dimension_mismatch"

    bad_span = solver.matrix_in_span([1, 2], [[1, 2, 3]])
    assert isinstance(bad_span, UnsolvedResult)
    assert bad_span.reason_code == "dimension_mismatch"

    approx_det = solver.matrix_det([[0.5, 0.0], [0.0, 4.0]])
    assert isinstance(approx_det, ExactResult)
    assert approx_det.steps

    registry = MethodRegistry.with_defaults()
    for bad_sys_text in (
        "solve([x^2 + y = 1, x - y = 0], [x, y])",
        "solve([sin(x) = 0, x + y = 1], [x, y])",
        "solve([x < 1, y = 2], [x, y])",
        "solve([], [x])",
        "solve([x = 1], [1])",
    ):
        q = parse(bad_sys_text)
        ids = {m.id for m in registry.applicable_methods(q)}
        assert "system-gauss-jordan" not in ids
        assert "system-cramer" not in ids

    for nonsquare_or_sing in (
        "solve([x + y = 1, 2*x + 2*y = 2], [x, y])",
        "solve([x + y = 1], [x, y])",
    ):
        q = parse(nonsquare_or_sing)
        ids = {m.id for m in registry.applicable_methods(q)}
        assert "system-gauss-jordan" in ids
        assert "system-cramer" not in ids
