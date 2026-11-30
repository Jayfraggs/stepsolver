"""Multi-method derivation registry and public method metadata."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import sympy as sp

from stepsolver.ast import Operation, Query, Relation
from stepsolver.results import (
    ExactResult,
    MethodTitle,
    NumericResult,
    SolutionStep,
    SolveResult,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class Applicability:
    """Whether a method genuinely applies to a query."""

    yes: bool
    reason: str


@dataclass(frozen=True, slots=True, kw_only=True)
class MethodContext:
    """Context passed while selecting or deriving a method."""

    cross_validate: bool = True


@dataclass(frozen=True, slots=True, kw_only=True)
class Derivation:
    """Steps and final result for one independently requested method."""

    method_id: str
    result: SolveResult
    steps: tuple[SolutionStep, ...]


class Method(Protocol):
    """Structural protocol for one named classroom derivation method."""

    id: str
    title: str

    def applies(self, query: Query, ctx: MethodContext) -> Applicability: ...

    def derive(self, query: Query, ctx: MethodContext) -> Derivation: ...


class _BackendMethod:
    def __init__(self, *, method_id: str, title: str, operation: Operation | None = None) -> None:
        self.id = method_id
        self.title = title
        self._operation = operation

    def _solve(self, query: Query) -> SolveResult:
        from stepsolver.sympy_backend import SympyBackend

        return SympyBackend().solve(query)


class _QuadraticFactoringMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="quadratic-factoring", title="Factoring")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is not Operation.SOLVE or len(query.arguments) != 2:
            return Applicability(yes=False, reason="This is not a two-variable solve query.")

        polynomial = _quadratic_polynomial(query)
        if polynomial is None:
            return Applicability(yes=False, reason="The equation could not be classified as a polynomial quadratic.")
        factored = sp.factor(polynomial.as_expr())
        if str(factored) == str(polynomial.as_expr()) or not (factored.is_Mul or factored.is_Pow):
            return Applicability(yes=False, reason="The quadratic has no applicable linear rational factors.")
        return Applicability(yes=True, reason="The quadratic factors into linear factors.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        result = self._solve(query)
        return Derivation(method_id=self.id, result=result, steps=getattr(result, "steps", ()))


class _QuadraticFormulaMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="quadratic-formula", title="Quadratic formula")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is not Operation.SOLVE or len(query.arguments) != 2:
            return Applicability(yes=False, reason="This is not a solve query.")
        polynomial = _quadratic_polynomial(query)
        if polynomial is not None and polynomial.degree() == 2:
            return Applicability(yes=True, reason="A quadratic formula applies to every quadratic.")
        return Applicability(yes=False, reason="The equation is not quadratic.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        result = self._solve(query)
        return Derivation(method_id=self.id, result=result, steps=getattr(result, "steps", ()))


class _IntegerGCDFactorMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="integer-gcd-factorization", title="Prime factorization")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is Operation.GCD:
            return Applicability(yes=True, reason="The integer inputs can be compared by prime factors.")
        return Applicability(yes=False, reason="Prime-factor GCD only applies to gcd queries.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        return Derivation(method_id=self.id, result=self._solve(query), steps=())


class _IntegerGCDEuclidMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="integer-gcd-euclid", title="Euclidean algorithm")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is Operation.GCD:
            return Applicability(yes=True, reason="Euclid's algorithm applies to any pair of integers.")
        return Applicability(yes=False, reason="Euclid's algorithm only applies to gcd queries.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        return Derivation(method_id=self.id, result=self._solve(query), steps=())


class _IntegerLCMFactorMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="integer-lcm-factorization", title="Prime factorization")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is Operation.LCM:
            return Applicability(yes=True, reason="LCM can be found from prime factorizations.")
        return Applicability(yes=False, reason="LCM factorization only applies to lcm queries.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        return Derivation(method_id=self.id, result=self._solve(query), steps=())


class _NewtonMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="newton", title="Newton's method")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is Operation.NSOLVE:
            return Applicability(
                yes=True,
                reason="Newton iteration applies when a real initial guess and differentiable residual are available.",
            )
        return Applicability(yes=False, reason="Newton's method only applies to numerical solve queries.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        result = self._solve(query)
        return Derivation(method_id=self.id, result=result, steps=getattr(result, "steps", ()))


def _extract_square_matrix(query: Query, expected_op: Operation) -> sp.Matrix | None:
    if query.operation is not expected_op or len(query.arguments) != 1:
        return None
    from stepsolver.derivation.matrix_algebra import MatrixEvalSuccess, evaluate_matrix_expression
    from stepsolver.sympy_conversion import SympyConverter

    converter = SympyConverter()
    outcome = evaluate_matrix_expression(query.arguments[0], converter)
    if not isinstance(outcome, MatrixEvalSuccess) or not isinstance(outcome.value, sp.MatrixBase):
        return None
    mat = outcome.value
    if not mat.is_square:
        return None
    return sp.Matrix([[mat[r, c] for c in range(mat.cols)] for r in range(mat.rows)])


class _DeterminantCofactorMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="determinant-cofactor", title="Cofactor expansion")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        mat = _extract_square_matrix(query, Operation.DETERMINANT)
        if mat is None:
            return Applicability(yes=False, reason="Cofactor expansion requires a square matrix determinant query.")
        return Applicability(yes=True, reason="Laplace cofactor expansion applies to any square matrix.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        from stepsolver.sympy_conversion import SympyConverter
        from stepsolver.sympy_matrix_steps import SympyMatrixStepBuilder

        mat = _extract_square_matrix(query, Operation.DETERMINANT)
        if mat is None:
            raise ValueError("determinant-cofactor requires a square matrix")
        converter = SympyConverter()
        det_val = sp.simplify(mat.det())
        steps = SympyMatrixStepBuilder(converter).steps(query, det_val)
        result = ExactResult(query=query, value=converter.to_value(det_val), steps=steps)
        return Derivation(method_id=self.id, result=result, steps=steps)


class _DeterminantRowReductionMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="determinant-row-reduction", title="Row reduction")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        mat = _extract_square_matrix(query, Operation.DETERMINANT)
        if mat is None:
            return Applicability(yes=False, reason="Row reduction requires a square matrix determinant query.")
        return Applicability(yes=True, reason="Gaussian row reduction reduces any square matrix to upper triangular form.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        from stepsolver.derivation.matrix_algebra import MatrixEvalSuccess
        from stepsolver.derivation.matrix_decompositions import determinant_row_reduction_steps
        from stepsolver.sympy_conversion import SympyConverter

        mat = _extract_square_matrix(query, Operation.DETERMINANT)
        if mat is None:
            raise ValueError("determinant-row-reduction requires a square matrix")
        converter = SympyConverter()
        outcome = determinant_row_reduction_steps(mat, converter, query=query)
        if not isinstance(outcome, MatrixEvalSuccess):
            raise ValueError(outcome.reason)
        result = ExactResult(query=query, value=converter.to_value(outcome.value), steps=outcome.steps)
        return Derivation(method_id=self.id, result=result, steps=outcome.steps)


class _InverseAdjugateMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="inverse-adjugate", title="Adjugate formula")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        mat = _extract_square_matrix(query, Operation.INVERSE)
        if mat is None:
            return Applicability(yes=False, reason="Adjugate inverse requires a square matrix inverse query.")
        if sp.simplify(mat.det()) == sp.Integer(0):
            return Applicability(yes=False, reason="Matrix is singular (det = 0); no inverse exists.")
        return Applicability(yes=True, reason="The adjugate over determinant formula applies to nonsingular square matrices.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        from stepsolver.sympy_conversion import SympyConverter
        from stepsolver.sympy_matrix_steps import SympyMatrixStepBuilder

        mat = _extract_square_matrix(query, Operation.INVERSE)
        if mat is None:
            raise ValueError("inverse-adjugate requires a square matrix")
        converter = SympyConverter()
        inv_mat = mat.inv()
        steps = SympyMatrixStepBuilder(converter).steps(query, inv_mat)
        result = ExactResult(query=query, value=converter.to_value(inv_mat), steps=steps)
        return Derivation(method_id=self.id, result=result, steps=steps)


class _InverseGaussJordanMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="inverse-gauss-jordan", title="Gauss-Jordan elimination")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        mat = _extract_square_matrix(query, Operation.INVERSE)
        if mat is None:
            return Applicability(yes=False, reason="Gauss-Jordan inverse requires a square matrix inverse query.")
        if sp.simplify(mat.det()) == sp.Integer(0):
            return Applicability(yes=False, reason="Matrix is singular (det = 0); no inverse exists.")
        return Applicability(yes=True, reason="Augmenting [A | I] and reducing to [I | A^(-1)] applies to any nonsingular matrix.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        from stepsolver.derivation.matrix_algebra import MatrixEvalSuccess
        from stepsolver.derivation.matrix_decompositions import inverse_gauss_jordan_steps
        from stepsolver.sympy_conversion import SympyConverter

        mat = _extract_square_matrix(query, Operation.INVERSE)
        if mat is None:
            raise ValueError("inverse-gauss-jordan requires a square matrix")
        converter = SympyConverter()
        outcome = inverse_gauss_jordan_steps(mat, converter)
        if not isinstance(outcome, MatrixEvalSuccess):
            raise ValueError(outcome.reason)
        result = ExactResult(query=query, value=converter.to_value(outcome.value), steps=outcome.steps)
        return Derivation(method_id=self.id, result=result, steps=outcome.steps)


class _SystemGaussJordanMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="system-gauss-jordan", title="Gauss-Jordan elimination (matrix)")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        from stepsolver.derivation.matrix_systems import extract_linear_system
        from stepsolver.sympy_conversion import SympyConverter

        if extract_linear_system(query, SympyConverter()) is None:
            return Applicability(yes=False, reason="Gauss-Jordan matrix elimination applies only to linear equation systems.")
        return Applicability(yes=True, reason="The system is linear and can be solved by reducing its augmented matrix [A | b].")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        from stepsolver.derivation.matrix_systems import solve_system_gauss_jordan
        from stepsolver.sympy_conversion import SympyConverter

        result = solve_system_gauss_jordan(query, SympyConverter())
        if result is None:
            raise ValueError("system-gauss-jordan requires a linear system")
        return Derivation(method_id=self.id, result=result, steps=result.steps)


class _SystemCramerMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="system-cramer", title="Cramer's rule")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        from stepsolver.derivation.matrix_systems import cramer_applies
        from stepsolver.sympy_conversion import SympyConverter

        yes, reason = cramer_applies(query, SympyConverter())
        return Applicability(yes=yes, reason=reason)

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        from stepsolver.derivation.matrix_systems import solve_system_cramer
        from stepsolver.sympy_conversion import SympyConverter

        result = solve_system_cramer(query, SympyConverter())
        if result is None:
            raise ValueError("system-cramer requires a nonsingular square linear system")
        return Derivation(method_id=self.id, result=result, steps=result.steps)


class _LPGraphicalMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="lp-graphical", title="Graphical method (linear programming)")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        from stepsolver.derivation.linear_programming import extract_lp_query

        spec = extract_lp_query(query)
        if spec is None:
            return Applicability(yes=False, reason="Query is not a linear program.")
        if spec.integer:
            return Applicability(yes=False, reason="Integer LP is outside continuous graphical LP scope.")
        if len(spec.variables) != 2:
            return Applicability(
                yes=False,
                reason=f"Graphical method requires 2 decision variables (got {len(spec.variables)}).",
            )
        return Applicability(
            yes=True,
            reason="Two-variable linear program can be solved by exact half-plane vertex enumeration.",
        )

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        from stepsolver.derivation.linear_programming import extract_lp_query, lp_graphical_steps

        spec = extract_lp_query(query)
        if spec is None:
            raise ValueError("lp-graphical requires a 2-variable linear program query")
        result = lp_graphical_steps(spec)
        return Derivation(method_id=self.id, result=result, steps=result.steps)


class _LPSimplexMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="lp-simplex", title="Two-phase simplex method (Bland's rule)")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        from stepsolver.derivation.linear_programming import extract_lp_query

        spec = extract_lp_query(query)
        if spec is None:
            return Applicability(yes=False, reason="Query is not a linear program.")
        if spec.integer:
            return Applicability(yes=False, reason="Integer LP is outside continuous simplex LP scope.")
        return Applicability(
            yes=True,
            reason="Two-phase simplex with Bland's rule applies to general finite-dimensional LPs.",
        )

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        from stepsolver.derivation.linear_programming import extract_lp_query, lp_simplex_steps

        spec = extract_lp_query(query)
        if spec is None:
            raise ValueError("lp-simplex requires a linear program query")
        result = lp_simplex_steps(spec)
        return Derivation(method_id=self.id, result=result, steps=result.steps)


class MethodRegistry:
    """Ordered registry for alternative derivation methods."""

    def __init__(self, methods: tuple[Method, ...] = ()) -> None:
        self._methods = methods

    @classmethod
    def with_defaults(cls) -> MethodRegistry:
        return cls((
            _QuadraticFactoringMethod(),
            _QuadraticFormulaMethod(),
            _IntegerGCDFactorMethod(),
            _IntegerGCDEuclidMethod(),
            _IntegerLCMFactorMethod(),
            _NewtonMethod(),
            _DeterminantCofactorMethod(),
            _DeterminantRowReductionMethod(),
            _InverseAdjugateMethod(),
            _InverseGaussJordanMethod(),
            _SystemGaussJordanMethod(),
            _SystemCramerMethod(),
            _LPGraphicalMethod(),
            _LPSimplexMethod(),
        ))

    def applicable_methods(self, query: Query, ctx: MethodContext | None = None) -> tuple[MethodTitle, ...]:
        context = ctx or MethodContext()
        titles: list[MethodTitle] = []
        for method in self._methods:
            applicability = method.applies(query, context)
            if applicability.yes:
                titles.append(MethodTitle(id=method.id, title=method.title, applicability_reason=applicability.reason))
        return tuple(titles)

    def derive(self, query: Query, method_id: str, ctx: MethodContext | None = None) -> Derivation:
        context = ctx or MethodContext()
        for method in self._methods:
            if method.id == method_id:
                applicability = method.applies(query, context)
                if not applicability.yes:
                    raise ValueError(f"method {method_id!r} does not apply: {applicability.reason}")
                return method.derive(query, context)
        raise KeyError(f"unknown method {method_id!r}")

    def cross_validate(self, query: Query, ctx: MethodContext | None = None) -> tuple[Derivation, ...]:
        context = ctx or MethodContext(cross_validate=True)
        derivations = tuple(
            self.derive(query, title.id, context)
            for title in self.applicable_methods(query, context)
        )
        if len(derivations) > 1:
            answers = tuple(format_result_answer(item.result) for item in derivations)
            if len(set(answers)) != 1:
                raise RuntimeError("registered methods returned inconsistent final answers")
        return derivations


def format_result_answer(result: SolveResult) -> str:
    """Stable lightweight answer key for cross-method agreement checks."""
    if isinstance(result, (ExactResult, NumericResult)):
        from stepsolver.formatter import format_value

        return format_value(result.value)
    return result.__class__.__name__


def _quadratic_polynomial(query: Query) -> sp.Poly | None:
    """Safely extract a polynomial residual for quadratic method applicability."""
    if query.operation is not Operation.SOLVE or len(query.arguments) != 2:
        return None
    equation = query.arguments[0]
    variable = query.arguments[1]
    if not isinstance(equation, Relation):
        return None
    from stepsolver.sympy_conversion import SympyConverter

    converter = SympyConverter()
    try:
        left = converter.to_sympy(equation.left)
        right = converter.to_sympy(equation.right)
        residual = sp.expand(left - right)
        target = converter.to_sympy(variable)
        polynomial = sp.Poly(residual, target)
    except (AttributeError, TypeError, ValueError, sp.PolynomialError):
        return None
    return polynomial
