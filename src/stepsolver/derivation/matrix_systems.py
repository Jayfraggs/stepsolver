"""Matrix methods (Gauss-Jordan and Cramer's rule) for linear systems of equations."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

import sympy as sp

from stepsolver.ast import (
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
from stepsolver.derivation.matrix_algebra import matrix_to_ast
from stepsolver.results import (
    EmptySolutionSet,
    ExactResult,
    FiniteSolutionSet,
    MappingEntry,
    MappingValue,
    NoSolutionValue,
    ParametricSolutionSet,
    ScalarValue,
    SequenceValue,
    SolutionDomain,
    SolutionStep,
    StepNote,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)


@dataclass(frozen=True, slots=True, kw_only=True)
class LinearSystemMatrices:
    """Extracted coefficient matrix A, RHS vector b, equations, and variable symbols."""

    a_matrix: sp.Matrix
    b_vector: sp.Matrix
    equations: tuple[sp.Equality, ...]
    variables: tuple[sp.Symbol, ...]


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


def extract_linear_system(query: Query, converter: SympyConverter) -> LinearSystemMatrices | None:
    """Extract (A, b) from a linear solve([eq1, ...], [x1, ...]) query, or None if nonlinear."""
    if query.operation is not Operation.SOLVE or len(query.arguments) != 2:
        return None
    eq_arg, var_arg = query.arguments
    if not isinstance(eq_arg, SequenceExpression) or not isinstance(var_arg, SequenceExpression):
        return None
    if not eq_arg.items or not var_arg.items:
        return None
    sym_vars: list[sp.Symbol] = []
    for v_item in var_arg.items:
        if not isinstance(v_item, Symbol):
            return None
        s_var = converter.to_sympy(v_item)
        if not isinstance(s_var, sp.Symbol):
            return None
        sym_vars.append(s_var)

    equations: list[sp.Equality] = []
    rows_a: list[list[sp.Basic]] = []
    rows_b: list[list[sp.Basic]] = []
    for eq_expr in eq_arg.items:
        if not isinstance(eq_expr, Relation) or eq_expr.operator is not RelationOperator.EQUAL:
            return None
        lhs_s = converter.to_sympy(eq_expr.left)
        rhs_s = converter.to_sympy(eq_expr.right)
        diff = sp.expand(lhs_s - rhs_s)
        try:
            poly = sp.Poly(diff, tuple(sym_vars))
        except sp.PolynomialError:
            return None
        if poly.total_degree() > 1:
            return None
        coeffs = [sp.simplify(poly.coeff_monomial(v)) for v in sym_vars]
        const = sp.simplify(-poly.coeff_monomial(1))
        rows_a.append(coeffs)
        rows_b.append([const])
        equations.append(sp.Eq(lhs_s, rhs_s, evaluate=False))

    return LinearSystemMatrices(
        a_matrix=sp.Matrix(rows_a),
        b_vector=sp.Matrix(rows_b),
        equations=tuple(equations),
        variables=tuple(sym_vars),
    )


def _mapping_from_pairs(
    pairs: list[tuple[sp.Symbol, sp.Basic]],
    converter: SympyConverter,
) -> MappingValue:
    entries = [
        MappingEntry(
            key=Symbol(name=Identifier(str(var))),
            value=ScalarValue(expression=converter.from_sympy(val)),
        )
        for var, val in pairs
    ]
    entries.sort(key=lambda entry: str(entry.key))
    return MappingValue(entries=tuple(entries))


def _verify_substitution(
    equations: tuple[sp.Equality, ...],
    subs_map: dict[sp.Basic, sp.Basic],
) -> bool:
    for eq in equations:
        residual = sp.simplify(eq.lhs.xreplace(subs_map) - eq.rhs.xreplace(subs_map))
        if residual != _ZERO:
            return False
    return True


def _hstack_two(left: sp.MatrixBase, right: sp.MatrixBase) -> sp.Matrix:
    return sp.Matrix(
        [
            [left[r, c] for c in range(left.cols)] + [right[r, c] for c in range(right.cols)]
            for r in range(left.rows)
        ]
    )


def solve_system_gauss_jordan(query: Query, converter: SympyConverter) -> ExactResult | None:
    """Solve a linear system via augmented-matrix Gauss-Jordan elimination."""
    extracted = extract_linear_system(query, converter)
    if extracted is None:
        return None
    a_mat = extracted.a_matrix
    b_vec = extracted.b_vector
    variables = extracted.variables
    n_vars = len(variables)
    aug = _hstack_two(a_mat, b_vec)
    reduced, pivots_raw = aug.rref()
    pivots = tuple(pivots_raw)
    domain = query.domain or SolutionDomain.REAL

    steps: list[SolutionStep] = [
        _step(
            rule="Write the augmented matrix [A | b]",
            before=SequenceExpression(items=query.arguments),
            after=matrix_to_ast(aug, converter),
            explanation=(
                "Collect the coefficients of each equation into matrix A and the constants into "
                "column vector b to form [A | b]."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Built {aug.rows} by {aug.cols} augmented matrix.",
        ),
        _step(
            rule="Apply Gauss-Jordan elimination to reach RREF",
            before=matrix_to_ast(aug, converter),
            after=matrix_to_ast(reduced, converter),
            explanation="Perform elementary row operations until [A | b] is in reduced row echelon form.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Pivot columns: {[p + 1 for p in pivots]}.",
        ),
    ]

    if any(p >= n_vars for p in pivots):
        steps.append(
            _step(
                rule="Conclude the system is inconsistent",
                before=matrix_to_ast(reduced, converter),
                after=SequenceExpression(items=()),
                explanation=(
                    "A row reduces to [0 ... 0 | c] with nonzero c, which is a contradiction; "
                    "no solution exists."
                ),
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Pivot in augmented column proves empty solution set.",
            )
        )
        return ExactResult(
            query=query,
            value=NoSolutionValue(),
            steps=tuple(steps),
            solution_set=EmptySolutionSet(domain=domain),
        )

    if len(pivots) == n_vars:
        pairs = [(variables[i], sp.simplify(reduced[i, n_vars])) for i in range(n_vars)]
        subs_map: dict[sp.Basic, sp.Basic] = dict(pairs)
        if not _verify_substitution(extracted.equations, subs_map):
            return None
        mapping = _mapping_from_pairs(pairs, converter)
        sol_expr = SequenceExpression(
            items=tuple(
                Relation(
                    operator=RelationOperator.EQUAL,
                    left=Symbol(name=Identifier(str(var))),
                    right=converter.from_sympy(val),
                )
                for var, val in pairs
            )
        )
        steps.append(
            _step(
                rule="Read the unique solution and verify by substitution",
                before=matrix_to_ast(reduced, converter),
                after=sol_expr,
                explanation="Read each variable directly from its pivot row and verify in all equations.",
                method=VerificationMethod.SUBSTITUTION,
                detail="Substituting the solution into every original equation yields zero residual.",
            )
        )
        return ExactResult(
            query=query,
            value=SequenceValue(items=(mapping,)),
            steps=tuple(steps),
            solution_set=FiniteSolutionSet(values=(mapping,), domain=domain),
        )

    free_indices = [idx for idx in range(n_vars) if idx not in pivots]
    pivot_pairs: list[tuple[sp.Symbol, sp.Basic]] = []
    subs_map_param: dict[sp.Basic, sp.Basic] = {variables[f]: variables[f] for f in free_indices}
    for row_idx, piv_col in enumerate(pivots):
        expr = reduced[row_idx, n_vars]
        for f_idx in free_indices:
            expr -= reduced[row_idx, f_idx] * variables[f_idx]
        simplified = sp.simplify(expr)
        pivot_pairs.append((variables[piv_col], simplified))
        subs_map_param[variables[piv_col]] = simplified

    if not _verify_substitution(extracted.equations, subs_map_param):
        return None
    mapping = _mapping_from_pairs(pivot_pairs, converter)
    sol_expr = SequenceExpression(
        items=tuple(
            Relation(
                operator=RelationOperator.EQUAL,
                left=Symbol(name=Identifier(str(var))),
                right=converter.from_sympy(val),
            )
            for var, val in pivot_pairs
        )
    )
    steps.append(
        _step(
            rule="Express pivot variables in terms of free variables",
            before=matrix_to_ast(reduced, converter),
            after=sol_expr,
            explanation=(
                f"Treat {[str(variables[i]) for i in free_indices]} as free parameters and "
                "express the pivot variables in terms of them."
            ),
            method=VerificationMethod.SUBSTITUTION,
            detail="Substituting the parametric family into every original equation leaves zero residual.",
        )
    )
    return ExactResult(
        query=query,
        value=SequenceValue(items=(mapping,)),
        steps=tuple(steps),
        solution_set=ParametricSolutionSet(
            parameters=tuple(str(variables[i]) for i in free_indices),
            mappings=(mapping,),
            domain=domain,
        ),
    )


def cramer_applies(query: Query, converter: SympyConverter) -> tuple[bool, str]:
    """Check whether Cramer's rule applies (square linear system with det(A) != 0)."""
    extracted = extract_linear_system(query, converter)
    if extracted is None:
        return (False, "Cramer's rule only applies to linear equation systems.")
    a_mat = extracted.a_matrix
    if not a_mat.is_square:
        return (False, "Cramer's rule requires a square coefficient matrix.")
    if _is_zero(a_mat.det()):
        return (False, "Coefficient matrix is singular (det(A) = 0); Cramer's rule does not apply.")
    return (True, "Coefficient matrix is square with nonzero determinant, so Cramer's rule applies.")


def solve_system_cramer(query: Query, converter: SympyConverter) -> ExactResult | None:
    """Solve a nonsingular square linear system using Cramer's rule."""
    extracted = extract_linear_system(query, converter)
    if extracted is None:
        return None
    a_mat = extracted.a_matrix
    b_vec = extracted.b_vector
    variables = extracted.variables
    if not a_mat.is_square:
        return None
    det_a = sp.simplify(a_mat.det())
    if _is_zero(det_a):
        return None

    det_notes: list[StepNote] = [StepNote(label="det(A)", expression=converter.from_sympy(det_a))]
    pairs: list[tuple[sp.Symbol, sp.Basic]] = []
    for col_idx, var in enumerate(variables):
        replaced = sp.Matrix(
            [
                [b_vec[r, 0] if c == col_idx else a_mat[r, c] for c in range(a_mat.cols)]
                for r in range(a_mat.rows)
            ]
        )
        det_j = sp.simplify(replaced.det())
        val_j = sp.simplify(det_j / det_a)
        pairs.append((var, val_j))
        det_notes.append(
            StepNote(label=f"det(A_{col_idx + 1}) for {var}", expression=converter.from_sympy(det_j))
        )

    subs_map: dict[sp.Basic, sp.Basic] = dict(pairs)
    if not _verify_substitution(extracted.equations, subs_map):
        return None

    mapping = _mapping_from_pairs(pairs, converter)
    domain = query.domain or SolutionDomain.REAL
    sol_expr = SequenceExpression(
        items=tuple(
            Relation(
                operator=RelationOperator.EQUAL,
                left=Symbol(name=Identifier(str(var))),
                right=converter.from_sympy(val),
            )
            for var, val in pairs
        )
    )
    steps = (
        _step(
            rule="Compute coefficient matrix determinant D = det(A)",
            before=matrix_to_ast(a_mat, converter),
            after=Relation(
                operator=RelationOperator.NOT_EQUAL,
                left=FunctionCall(name=Identifier("det"), arguments=(matrix_to_ast(a_mat, converter),)),
                right=Number(value=Fraction(0)),
            ),
            explanation="Verify det(A) != 0 so Cramer's rule applies uniquely.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Computed D = {det_a} != 0.",
            notes=(StepNote(label="D", expression=converter.from_sympy(det_a)),),
        ),
        _step(
            rule="Evaluate Cramer determinants D_j and compute x_j = D_j / D",
            before=SequenceExpression(items=(matrix_to_ast(a_mat, converter), matrix_to_ast(b_vec, converter))),
            after=sol_expr,
            explanation=(
                "Replace column j of A with b to form A_j, then compute each variable as det(A_j) / det(A)."
            ),
            method=VerificationMethod.SUBSTITUTION,
            detail="Verified every variable value by substituting into all original equations.",
            notes=tuple(det_notes),
        ),
    )
    return ExactResult(
        query=query,
        value=SequenceValue(items=(mapping,)),
        steps=steps,
        solution_set=FiniteSolutionSet(values=(mapping,), domain=domain),
    )
