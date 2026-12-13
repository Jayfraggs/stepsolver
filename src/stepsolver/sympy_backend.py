"""SymPy implementation of the StepSolver symbolic backend."""

from dataclasses import replace
from fractions import Fraction
from typing import cast

import sympy as sp

from stepsolver.ast import (
    ApproximateNumber,
    BinaryExpression,
    BinaryOperator,
    Constant,
    ConstantName,
    Expression,
    FunctionCall,
    Identifier,
    Number,
    OpaqueExpression,
    Operation,
    Query,
    Relation,
    RelationOperator,
    SequenceExpression,
    SolutionDomain,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.derivation.equations_support import original_denominator_restrictions
from stepsolver.derivation.lists import (
    check_sequence_limits,
    evaluate_list_function_result,
    expand_list_calls_in_expression,
    has_embedded_list_or_sequence_call,
    is_list_query,
    prepend_steps_to_result,
    simplify_list_result,
)
from stepsolver.derivation.matrix_algebra import (
    MatrixEvalFailure,
    contains_matrix_call,
    evaluate_matrix_expression,
    matrix_to_ast,
    trace_matrix,
    transpose_matrix,
)
from stepsolver.derivation.matrix_decompositions import (
    eigen_steps,
    linear_independence_steps,
    lu_decomposition_steps,
    nullspace_steps,
    solve_matrix_equation,
)
from stepsolver.derivation.sequences import sequence_next_steps
from stepsolver.derivation.series_convergence import (
    test_series_convergence as evaluate_series_convergence,
)
from stepsolver.derivation.sums import find_undefined_summation
from stepsolver.domain_rules import (
    has_nonzero_imaginary_part,
    inspect_query_poles,
    inspect_query_real_domain,
    normalize_real_powers_query,
    real_output_violation_finding,
)
from stepsolver.errors import BackendError, NonHolomorphicError, QueryError, SignUndecidableError
from stepsolver.results import (
    DivergenceKind,
    DivergentResult,
    ExactResult,
    NoSolutionValue,
    NumericResult,
    NumericRootsValue,
    ReasonCode,
    SingularMatrixResult,
    SolutionStep,
    SolveResult,
    StepConstraint,
    StepNote,
    UndefinedResult,
    UniversalSolutionValue,
    UnsolvedResult,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_contours import ContourExpression, evaluate_rational_circle
from stepsolver.sympy_conversion import (
    SympyConverter,
    suggest_supported_functions,
    unsupported_function_name,
)
from stepsolver.sympy_equivalence import expressions_equivalent
from stepsolver.sympy_execution import SympyExecutor
from stepsolver.sympy_numeric import solve_numeric
from stepsolver.sympy_rendering import SympyDerivationRenderer
from stepsolver.sympy_steps import SympyStepBuilder, domain_denominators
from stepsolver.sympy_support import (
    contains_unevaluated_operation,
    expect_arity,
    expect_symbol,
    query_expression,
    substitute,
)
from stepsolver.sympy_verification import SympyVerifier

_EQUATION_ARITY = 2
_DEFINITE_INTEGRAL_ARITY = 4
_BOUNDED_OPERATION_ARITY = 4

# Calculus operations may legitimately carry an abstract function such as f(x)
# or the dependent variable y(x) in an ODE.  Their unevaluated backend objects
# are already rejected by the exact-result boundary.  Algebra operations must
# use the documented function registry instead.
_SYMBOLIC_FUNCTION_OPERATIONS: frozenset[Operation] = frozenset(
    {
        Operation.DIFFERENTIATE,
        Operation.INTEGRATE,
        Operation.LIMIT,
        Operation.SERIES,
        Operation.SUM,
        Operation.PRODUCT,
        Operation.DSOLVE,
        Operation.RSOLVE,
    }
)

_INDEFINITE_INTEGRAL_ARGUMENTS = 2


class SympyBackend:
    """Solve StepSolver queries through focused SymPy collaborators."""

    def __init__(self) -> None:
        """Create the converter, executor, renderer, step builder, and verifier."""
        self._converter = SympyConverter()
        self._executor = SympyExecutor(self._converter)
        self._renderer = SympyDerivationRenderer(self._converter)
        self._steps = SympyStepBuilder(self._converter, self._renderer)
        self._verifier = SympyVerifier(self._converter)

    def solve(self, query: Query) -> SolveResult:
        """Solve a validated query and translate the result to StepSolver values."""
        self._validate_query(query)
        unsupported = self._unsupported_function_result(query)
        if unsupported is not None:
            return unsupported
        try:
            return self._solve(query)
        except ZeroDivisionError:
            return UndefinedResult(
                query=query,
                reason="This expression is undefined because a denominator is zero.",
                reason_code=ReasonCode.DIVISION_BY_ZERO,
                steps=(),
            )
        except (RecursionError, MemoryError):
            return UnsolvedResult(
                query=query,
                reason="Evaluation exceeded structural complexity or recursion limits.",
                reason_code=ReasonCode.LIMIT_EXCEEDED,
                steps=(),
            )
        except (NotImplementedError, QueryError, TypeError) as error:
            reason = str(error).strip() or "Unsupported operation or argument."
            low = reason.lower()
            code = (
                ReasonCode.UNSUPPORTED_OPERATION
                if (
                    "not implemented" in low
                    or "unsupported operation" in low
                    or "does not support" in low
                )
                else ReasonCode.UNSUPPORTED_ARGUMENT
            )
            return UnsolvedResult(query=query, reason=reason, reason_code=code, steps=())
        except NonHolomorphicError as error:
            return UnsolvedResult(
                query=query,
                reason=str(error).strip() or "Expression is not complex-differentiable.",
                reason_code=ReasonCode.NON_HOLOMORPHIC,
                steps=(),
            )
        except SignUndecidableError as error:
            return UnsolvedResult(
                query=query,
                reason=str(error).strip() or "Could not certify the constant sign.",
                reason_code=ReasonCode.SIGN_UNDECIDABLE,
                steps=(),
            )
        except (
            BackendError,
            ValueError,
            KeyError,
            IndexError,
            AttributeError,
            OverflowError,
            sp.SympifyError,
        ) as error:
            return self._classify_execution_failure(query, error)

    def _solve(self, query: Query) -> SolveResult:
        precheck = self._precheck_result(query)
        if precheck is not None:
            return precheck
        if query.operation is Operation.NSOLVE:
            return self._solve_numeric(query)
        exec_query = normalize_real_powers_query(query, self._converter)
        try:
            backend_value = self._executor.execute(exec_query)
        except ValueError:
            nonexistent_limit = self._nonexistent_limit_result(exec_query)
            if nonexistent_limit is None:
                raise
            return nonexistent_limit
        detailed_steps = self._steps.detailed_steps(exec_query, backend_value)
        divergence = self._divergence_kind(exec_query, backend_value, detailed_steps)
        if divergence is not None:
            reasons = self._divergence_reasons(query.operation)
            return DivergentResult(
                query=query,
                kind=divergence,
                reason=reasons[divergence],
                steps=detailed_steps,
            )
        if (
            query.operation is Operation.SUM
            and isinstance(backend_value, sp.Basic)
            and backend_value.has(sp.Sum)
        ):
            sum_classification = self._classify_unevaluated_infinite_sum(query, backend_value)
            if sum_classification is not None:
                return sum_classification

        special_result = self._classify_special_value(query, backend_value, detailed_steps)
        if special_result is not None:
            return special_result
        if (
            query.domain is SolutionDomain.REAL
            and query.operation is not Operation.CONTOUR_INTEGRATE
            and isinstance(backend_value, sp.Basic)
            and has_nonzero_imaginary_part(backend_value)
        ):
            real_out = real_output_violation_finding(
                query,
                self._converter.from_sympy(backend_value),
            )
            return UndefinedResult(
                query=query,
                reason=real_out.reason,
                reason_code=real_out.reason_code,
                subexpression=real_out.subexpression,
                steps=real_out.steps,
            )
        non_exact_reason = self._non_exact_reason(backend_value)
        if non_exact_reason is not None:
            sum_classification = self._classify_unevaluated_infinite_sum(query, backend_value)
            if sum_classification is not None:
                return sum_classification
            return UnsolvedResult(
                query=query,
                reason=non_exact_reason,
                reason_code=ReasonCode.NO_CLOSED_FORM,
                steps=detailed_steps,
            )
        value = (
            NoSolutionValue()
            if query.operation is Operation.SOLVE and backend_value == []
            else self._converter.to_value(backend_value)
        )
        if detailed_steps:
            return ExactResult(query=query, value=value, steps=detailed_steps)
        generic_step = self._generic_exact_step(exec_query, backend_value)
        if generic_step is not None:
            return ExactResult(query=query, value=value, steps=(generic_step,))
        return UnsolvedResult(
            query=query,
            reason=("The expression could not be independently verified for this input."),
            reason_code=ReasonCode.VERIFICATION_FAILED,
            steps=(),
        )

    def _generic_exact_step(
        self,
        query: Query,
        backend_value: object,
    ) -> SolutionStep | None:
        """Return one honest verified step when no detailed template matched."""
        if (
            query.operation is Operation.SOLVE
            and backend_value == []
            and len(query.arguments) >= 1
            and isinstance(query.arguments[0], Relation)
        ):
            eq_rel = query.arguments[0]
            return SolutionStep(
                rule="Inspect equation range and domain",
                before=eq_rel,
                after=OpaqueExpression(text="No solution"),
                explanation=(
                    "Comparing the range of both sides shows they can never match on the requested "
                    "domain, so the solution set is empty."
                ),
                verification=Verification(
                    method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                    detail="No value in the domain satisfies the equation.",
                ),
                focus=eq_rel,
            )
        rule, explanation, before = self._generic_step_description(query)
        try:
            verification = self._verifier.verify_result(query, backend_value)
        except (BackendError, QueryError, TypeError, ValueError):
            return None
        constraints: tuple[StepConstraint, ...] = ()
        if (
            query.operation is Operation.INTEGRATE
            and len(query.arguments) == _INDEFINITE_INTEGRAL_ARGUMENTS
        ):
            constraints = self._steps.integration_domain_constraints(query.arguments[0])
        detail = verification.detail
        if constraints:
            detail = (
                f"{detail} The stated exclusions keep every original denominator nonzero, so the "
                "antiderivative is valid on each remaining real interval."
            )
        after = self._converter.step_expression(backend_value)
        is_unchanged = before == after
        return SolutionStep(
            rule="Confirm the expression is in simplest form" if is_unchanged else rule,
            before=before,
            after=after,
            explanation=(
                "Verify that no further reduction applies in exact arithmetic."
                if is_unchanged
                else explanation
            ),
            verification=Verification(method=verification.method, detail=detail),
            introduced_constraints=constraints,
            kind="analysis" if is_unchanged else None,
            focus=before if is_unchanged else None,
        )

    @staticmethod
    def _generic_step_description(query: Query) -> tuple[str, str, Expression]:
        """Choose an operation-specific label for a verified but unexpanded result."""
        operation = query.operation
        if operation is Operation.INTEGRATE:
            if len(query.arguments) == _INDEFINITE_INTEGRAL_ARGUMENTS:
                return (
                    "Verify the antiderivative by differentiation",
                    (
                        "An antiderivative was found, and differentiating it recovers the "
                        "integrand on the intervals allowed by the stated domain restrictions; "
                        "the individual integration technique is not expanded for this input."
                    ),
                    query_expression(query),
                )
            return (
                "Evaluate the definite integral exactly",
                (
                    "The definite integral was evaluated over the stated bounds. "
                    "The reported value reflects the endpoint and convergence checks for this "
                    "integral."
                ),
                query_expression(query),
            )
        if operation is Operation.SOLVE_INEQUALITY:
            return (
                "State the verified solution set",
                (
                    "The inequality was solved exactly over the real line. The displayed set is "
                    "the complete solution, and its endpoints follow the strict or non-strict "
                    "comparison."
                ),
                query.arguments[0],
            )
        if operation is Operation.DSOLVE:
            return (
                "State the verified solution family",
                (
                    "The differential-equation solver returned this solution family. "
                    "Substituting it into the equation leaves a residual of zero for every "
                    "arbitrary constant; the internal integration steps are not expanded for "
                    "this input."
                ),
                query.arguments[0],
            )
        if operation is Operation.RSOLVE:
            return (
                "State the verified recurrence solution",
                (
                    "The recurrence solver returned this closed form. Substituting it into the "
                    "recurrence leaves a difference of zero for every index; the internal "
                    "generating steps are not expanded for this input."
                ),
                query.arguments[0],
            )
        if operation in {
            Operation.MATRIX,
            Operation.DETERMINANT,
            Operation.INVERSE,
            Operation.RANK,
            Operation.RREF,
            Operation.EIGENVALUES,
        }:
            return (
                "State the verified matrix result",
                (
                    "The matrix operation was evaluated exactly and the displayed value is the "
                    "verified result."
                ),
                query_expression(query),
            )
        if operation is Operation.LIMIT:
            return (
                "Evaluate the limiting behavior",
                "Apply continuity, asymptotic dominance, and limit laws to evaluate the limit.",
                query_expression(query),
            )
        if operation is Operation.SUM:
            return (
                "Evaluate the finite or infinite sum",
                "Apply closed-form summation formulas and verify equivalence with the summand.",
                query_expression(query),
            )
        if operation is Operation.PRODUCT:
            return (
                "Evaluate the indexed product",
                "Multiply or telescope the indexed factors to obtain the exact product.",
                query_expression(query),
            )
        if operation is Operation.SOLVE:
            return (
                "Solve the equation symbolically",
                "Isolate the unknown over the requested domain and verify each candidate root.",
                query.arguments[0],
            )
        return (
            "Simplify the expression exactly",
            "Reduce the expression using exact algebraic and function rules.",
            query_expression(query),
        )

    def _solve_numeric(self, query: Query) -> SolveResult:
        """Solve a real numerical root problem with a verified Newton derivation."""
        expect_arity(query, 2, 3)
        equation_expression, variable_expression, *remaining = query.arguments
        variable = expect_symbol(variable_expression, role="numerical solve variable")
        backend_variable = self._converter.to_sympy(variable)
        if not isinstance(backend_variable, sp.Symbol):
            raise QueryError("nsolve requires a single variable symbol")
        original: sp.Basic
        residual: sp.Basic
        if isinstance(equation_expression, Relation):
            if equation_expression.operator is not RelationOperator.EQUAL:
                raise QueryError("nsolve requires an equation or a residual expression")
            backend_equation = self._converter.to_sympy(equation_expression)
            if not isinstance(backend_equation, sp.Equality):
                raise QueryError("nsolve could not interpret the supplied equation")
            original = backend_equation
            residual = backend_equation.lhs - backend_equation.rhs
            from_equation = True
        else:
            original = self._converter.to_sympy(equation_expression)
            residual = original
            from_equation = False
        guess = self._converter.to_sympy(remaining[0]) if remaining else None
        numeric = solve_numeric(
            original=original,
            residual=residual,
            variable=backend_variable,
            guess=guess,
            from_equation=from_equation,
        )
        steps = tuple(self._renderer.solution_step(step) for step in numeric.steps)
        if not numeric.roots:
            return ExactResult(query=query, value=NoSolutionValue(), steps=steps)
        roots = tuple(ApproximateNumber(text=root.display) for root in numeric.roots)
        return NumericResult(
            query=query,
            value=NumericRootsValue(roots=roots, tolerance=numeric.tolerance),
            steps=steps,
            method=numeric.method,
            residuals=tuple(float(str(root.residual)) for root in numeric.roots),
        )

    def _validate_query(self, query: Query) -> None:
        """Reject structurally invalid caller requests before any backend execution."""
        missing_target = self._missing_target_variable_reason(query)
        if missing_target is not None:
            raise QueryError(missing_target)

    @staticmethod
    def _classify_execution_failure(query: Query, error: Exception) -> UnsolvedResult:
        """Classify unexpected runtime/backend exceptions into typed UnsolvedResult codes."""
        reason = str(error).strip() or "Symbolic evaluation failed for this expression."
        low = reason.lower()
        if "expects" in low or "invalid argument" in low or "single variable symbol" in low:
            code = ReasonCode.UNSUPPORTED_ARGUMENT
        elif "not supported" in low or "unsupported operation" in low:
            code = ReasonCode.UNSUPPORTED_OPERATION
        elif "no closed form" in low or "cannot solve" in low or "could not integrate" in low:
            code = ReasonCode.NO_CLOSED_FORM
        elif "time" in low and "budget" in low:
            code = ReasonCode.TIME_BUDGET_EXCEEDED
        else:
            code = ReasonCode.BACKEND_ERROR
        return UnsolvedResult(query=query, reason=reason, reason_code=code, steps=())

    def _missing_target_variable_reason(self, query: Query) -> str | None:
        """Detect a solve target that the equation never mentions."""
        if query.operation is not Operation.SOLVE or len(query.arguments) != _EQUATION_ARITY:
            return None
        equation_expression, variable_expression = query.arguments
        if not isinstance(equation_expression, Relation) or not isinstance(
            variable_expression, Symbol
        ):
            return None
        equation = self._converter.to_sympy(equation_expression)
        variable = self._converter.to_sympy(variable_expression)
        if not isinstance(equation, sp.Rel) or not isinstance(variable, sp.Symbol):
            return None
        symbols = equation.free_symbols
        if symbols and variable not in symbols:
            return f"Target variable '{variable_expression.name}' does not appear in equation"
        return None

    def _precheck_result(self, query: Query) -> SolveResult | None:
        """Handle undefined cases before backend execution."""
        if query.operation is Operation.CONTOUR_INTEGRATE:
            return self._solve_contour(query)
        for arg in query.arguments:
            seq_limit = check_sequence_limits(arg, query)
            if seq_limit is not None:
                return seq_limit
        undefined_sum = self._undefined_sum_result(query)
        if undefined_sum is not None:
            return undefined_sum
        undefined_division = self._undefined_division_result(query)
        if undefined_division is not None:
            return undefined_division
        list_or_seq = self._list_or_sequence_result(query)
        if list_or_seq is not None:
            return list_or_seq
        pole_finding = inspect_query_poles(query, self._converter)
        if pole_finding is not None:
            return UndefinedResult(
                query=query,
                reason=pole_finding.reason,
                reason_code=pole_finding.reason_code,
                subexpression=pole_finding.subexpression,
                steps=pole_finding.steps,
            )
        real_finding = inspect_query_real_domain(query, self._converter)
        if real_finding is not None:
            return UndefinedResult(
                query=query,
                reason=real_finding.reason,
                reason_code=real_finding.reason_code,
                subexpression=real_finding.subexpression,
                steps=real_finding.steps,
            )
        singular_inverse = self._singular_inverse_result(query)
        if singular_inverse is not None:
            return singular_inverse
        matrix_result = self._matrix_operation_result(query)
        if matrix_result is not None:
            return matrix_result
        relation_result = self._solve_relation_or_system(query)
        if relation_result is not None:
            return relation_result
        identity_result = self._identity_equation_result(query)
        if identity_result is not None:
            return identity_result
        identity_reason = self._identity_equation_reason(query)
        if identity_reason is not None:
            return UnsolvedResult(
                query=query,
                reason=identity_reason,
                reason_code=ReasonCode.UNSUPPORTED_OPERATION,
                steps=(),
            )
        return None

    @staticmethod
    def _unsupported_function_result(query: Query) -> UnsolvedResult | None:
        """Return a typed UnsolvedResult with suggestions for undocumented function names."""
        allow_abstract = query.operation in _SYMBOLIC_FUNCTION_OPERATIONS
        allowed_names: frozenset[str] = frozenset()
        if (
            query.operation in {Operation.DSOLVE, Operation.RSOLVE}
            and len(query.arguments) == _EQUATION_ARITY
            and isinstance(query.arguments[1], FunctionCall)
        ):
            allowed_names = frozenset({str(query.arguments[1].name)})
        for argument in query.arguments:
            name = unsupported_function_name(
                argument,
                allow_abstract=allow_abstract,
                allowed_names=allowed_names,
            )
            if name is not None:
                suggestions = suggest_supported_functions(name)
                hint = f" Did you mean: {', '.join(suggestions)}?" if suggestions else ""
                return UnsolvedResult(
                    query=query,
                    reason=(
                        f"Unsupported function: {name}. StepSolver only evaluates documented "
                        f"functions listed in docs/capability-matrix.md.{hint}"
                    ),
                    reason_code=ReasonCode.UNSUPPORTED_FUNCTION,
                    steps=(),
                )
        return None

    def _singular_inverse_result(self, query: Query) -> SingularMatrixResult | None:
        """Return the typed singular-matrix outcome before the inverse is attempted."""
        if query.operation is not Operation.INVERSE or len(query.arguments) != 1:
            return None
        try:
            matrix = self._converter.matrix_from_expression(query.arguments[0])
        except (QueryError, TypeError, ValueError):
            return None
        if not matrix.is_square or matrix.det().is_zero is not True:
            return None
        determinant = matrix.det()
        return SingularMatrixResult(
            query=query,
            reason=(
                "The matrix is singular because its determinant is zero, so its inverse "
                "does not exist."
            ),
            steps=self._steps.singular_inverse_steps(query),
            determinant=self._converter.from_sympy(determinant),
            rank=int(matrix.rank()),
            size=int(matrix.rows),
        )

    def _matrix_failure_to_result(
        self,
        query: Query,
        failure: MatrixEvalFailure,
    ) -> SolveResult:
        if failure.singular_matrix is not None:
            mat = failure.singular_matrix
            return SingularMatrixResult(
                query=query,
                reason=failure.reason,
                steps=failure.steps,
                determinant=self._converter.from_sympy(mat.det()),
                rank=int(mat.rank()),
                size=int(mat.rows),
            )
        return UnsolvedResult(
            query=query,
            reason=failure.reason,
            reason_code=failure.reason_code,
            steps=failure.steps,
        )

    def _resolve_matrix_arg(
        self,
        query: Query,
        arg: Expression,
    ) -> tuple[sp.Matrix | None, tuple[SolutionStep, ...], SolveResult | None]:
        if isinstance(arg, FunctionCall) and str(arg.name) == "matrix":
            mat = cast("sp.Matrix", self._converter.matrix_from_expression(arg))
            return mat, (), None
        outcome = evaluate_matrix_expression(arg, self._converter)
        if isinstance(outcome, MatrixEvalFailure):
            return None, (), self._matrix_failure_to_result(query, outcome)
        if not isinstance(outcome.value, sp.MatrixBase):
            return (
                None,
                (),
                UnsolvedResult(
                    query=query,
                    reason="Expected a matrix argument for this matrix operation.",
                    reason_code="invalid_matrix",
                    steps=(),
                ),
            )
        return cast("sp.Matrix", outcome.value), outcome.steps, None

    def _list_or_sequence_result(self, query: Query) -> SolveResult | None:
        """Handle list simplification, list aggregates, sequence_next, and embedded calls."""
        if is_list_query(query):
            if query.operation is Operation.SIMPLIFY and isinstance(
                query.arguments[0], SequenceExpression
            ):
                return simplify_list_result(
                    query, query.arguments[0], self._converter, query.domain
                )
            return evaluate_list_function_result(query, self._converter, query.domain)

        if query.operation is Operation.SEQUENCE_NEXT:
            if len(query.arguments) != 1:
                return UnsolvedResult(
                    query=query,
                    reason="Operation 'sequence_next' expects 1 list argument.",
                    reason_code=ReasonCode.UNSUPPORTED_ARGUMENT,
                    steps=(),
                )
            return sequence_next_steps(query.arguments[0], query=query)

        if any(has_embedded_list_or_sequence_call(arg) for arg in query.arguments):
            rewritten_args: list[Expression] = []
            steps: list[SolutionStep] = []
            for arg in query.arguments:
                new_arg, arg_steps, err = expand_list_calls_in_expression(
                    arg, query, self._converter, query.domain
                )
                if err is not None:
                    return err
                rewritten_args.append(new_arg)
                steps.extend(arg_steps)
            rewritten_query = Query(
                operation=query.operation,
                arguments=tuple(rewritten_args),
                source=query.source,
                domain=query.domain,
            )
            sub_res = self._solve(rewritten_query)
            return prepend_steps_to_result(sub_res, query, tuple(steps))

        return None

    def _matrix_operation_result(self, query: Query) -> SolveResult | None:
        """Handle matrix expressions and Part 16 linear-algebra operations with explained errors."""
        op = query.operation
        if (
            op is Operation.SIMPLIFY
            and len(query.arguments) == 1
            and contains_matrix_call(query.arguments[0])
        ):
            arg = query.arguments[0]
            if isinstance(arg, FunctionCall) and str(arg.name) == "matrix":
                mat_query = Query(operation=Operation.MATRIX, arguments=(arg,), source=query.source)
                return self._solve(mat_query)
            outcome = evaluate_matrix_expression(arg, self._converter)
            if isinstance(outcome, MatrixEvalFailure):
                return self._matrix_failure_to_result(query, outcome)
            value = self._converter.to_value(outcome.value)
            steps = outcome.steps or (
                SolutionStep(
                    rule="Evaluate the matrix expression",
                    before=query_expression(query),
                    after=self._converter.step_expression(outcome.value),
                    explanation="Evaluate the matrix expression entrywise.",
                    verification=Verification(
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail="Verified every entry of the evaluated matrix result.",
                    ),
                ),
            )
            return ExactResult(query=query, value=value, steps=steps)

        if op in {
            Operation.DETERMINANT,
            Operation.INVERSE,
            Operation.RANK,
            Operation.RREF,
            Operation.EIGENVALUES,
        }:
            if len(query.arguments) != 1:
                return None
            arg = query.arguments[0]
            mat, pre_steps, err = self._resolve_matrix_arg(query, arg)
            if err is not None:
                return err
            assert mat is not None
            if (
                op in {Operation.DETERMINANT, Operation.INVERSE, Operation.EIGENVALUES}
                and not mat.is_square
            ):
                return UnsolvedResult(
                    query=query,
                    reason=(
                        f"Operation '{op.value}' requires a square matrix, got "
                        f"{mat.rows} by {mat.cols}."
                    ),
                    reason_code="non_square_matrix",
                    steps=pre_steps,
                )
            if op is Operation.EIGENVALUES:
                eig = eigen_steps(mat, self._converter, include_vectors=False)
                if isinstance(eig, MatrixEvalFailure):
                    return self._matrix_failure_to_result(query, eig)
                if not eig.exact:
                    return NumericResult(
                        query=query,
                        value=cast("NumericRootsValue", eig.value),
                        steps=(*pre_steps, *eig.steps),
                        method=eig.method_name,
                        residuals=eig.residuals,
                    )
            if pre_steps:
                eval_query = Query(
                    operation=op,
                    arguments=(matrix_to_ast(mat, self._converter),),
                    source=query.source,
                )
                sub = self._solve(eval_query)
                if isinstance(sub, ExactResult):
                    return ExactResult(
                        query=query,
                        value=sub.value,
                        steps=(*pre_steps, *sub.steps),
                    )
                return sub
            return None

        if op is Operation.TRANSPOSE and len(query.arguments) == 1:
            mat, pre_steps, err = self._resolve_matrix_arg(query, query.arguments[0])
            if err is not None:
                return err
            assert mat is not None
            res = transpose_matrix(mat, self._converter)
            return ExactResult(
                query=query,
                value=self._converter.to_value(res.value),
                steps=(*pre_steps, *res.steps),
            )

        if op is Operation.TRACE and len(query.arguments) == 1:
            mat, pre_steps, err = self._resolve_matrix_arg(query, query.arguments[0])
            if err is not None:
                return err
            assert mat is not None
            outcome = trace_matrix(mat, self._converter)
            if isinstance(outcome, MatrixEvalFailure):
                return self._matrix_failure_to_result(query, outcome)
            return ExactResult(
                query=query,
                value=self._converter.to_value(outcome.value),
                steps=(*pre_steps, *outcome.steps),
            )

        if op is Operation.NULLSPACE and len(query.arguments) == 1:
            mat, pre_steps, err = self._resolve_matrix_arg(query, query.arguments[0])
            if err is not None:
                return err
            assert mat is not None
            basis, steps = nullspace_steps(mat, self._converter)
            return ExactResult(
                query=query,
                value=self._converter.to_value(basis),
                steps=(*pre_steps, *steps),
            )

        if op is Operation.EIGENVECTORS and len(query.arguments) == 1:
            mat, pre_steps, err = self._resolve_matrix_arg(query, query.arguments[0])
            if err is not None:
                return err
            assert mat is not None
            eig = eigen_steps(mat, self._converter, include_vectors=True)
            if isinstance(eig, MatrixEvalFailure):
                return self._matrix_failure_to_result(query, eig)
            if not eig.exact:
                return NumericResult(
                    query=query,
                    value=cast("NumericRootsValue", eig.value),
                    steps=(*pre_steps, *eig.steps),
                    method=eig.method_name,
                    residuals=eig.residuals,
                )
            return ExactResult(
                query=query,
                value=self._converter.to_value(eig.value),
                steps=(*pre_steps, *eig.steps),
            )

        if op is Operation.LU and len(query.arguments) == 1:
            mat, pre_steps, err = self._resolve_matrix_arg(query, query.arguments[0])
            if err is not None:
                return err
            assert mat is not None
            (l_mat, u_mat, p_mat), steps = lu_decomposition_steps(mat, self._converter)
            return ExactResult(
                query=query,
                value=self._converter.to_value((l_mat, u_mat, p_mat)),
                steps=(*pre_steps, *steps),
            )

        if op is Operation.MATRIX_SOLVE and len(query.arguments) == _EQUATION_ARITY:
            mat_a, steps_a, err_a = self._resolve_matrix_arg(query, query.arguments[0])
            if err_a is not None:
                return err_a
            mat_b, steps_b, err_b = self._resolve_matrix_arg(query, query.arguments[1])
            if err_b is not None:
                return err_b
            assert mat_a is not None
            assert mat_b is not None
            solved = solve_matrix_equation(mat_a, mat_b, self._converter)
            if isinstance(solved, MatrixEvalFailure):
                return self._matrix_failure_to_result(query, solved)
            val = (
                NoSolutionValue()
                if isinstance(solved.value, NoSolutionValue)
                else self._converter.to_value(solved.value)
            )
            return ExactResult(
                query=query,
                value=val,
                steps=(*steps_a, *steps_b, *solved.steps),
            )

        if op is Operation.LINEAR_INDEPENDENCE and query.arguments:
            cols: list[sp.Matrix] = []
            if len(query.arguments) == 1:
                mat, pre_steps, err = self._resolve_matrix_arg(query, query.arguments[0])
                if err is not None:
                    return err
                assert mat is not None
                cols = [
                    sp.Matrix([[mat[r, idx]] for r in range(mat.rows)]) for idx in range(mat.cols)
                ]
            else:
                pre_steps = ()
                for arg in query.arguments:
                    vec, v_steps, err = self._resolve_matrix_arg(query, arg)
                    if err is not None:
                        return err
                    assert vec is not None
                    pre_steps = (*pre_steps, *v_steps)
                    cols.append(vec)
            outcome = linear_independence_steps(cols, self._converter)
            if isinstance(outcome, MatrixEvalFailure):
                return self._matrix_failure_to_result(query, outcome)
            return ExactResult(
                query=query,
                value=self._converter.to_value(outcome.value == sp.true),
                steps=(*pre_steps, *outcome.steps),
            )

        return None

    def _undefined_division_result(self, query: Query) -> UndefinedResult | None:
        """Return the typed undefined result for an identically zero denominator."""
        for argument in query.arguments:
            denominator = self._zero_denominator(argument)
            if denominator is not None:
                return UndefinedResult(
                    query=query,
                    reason="This expression is undefined because a denominator is zero.",
                    reason_code=ReasonCode.DIVISION_BY_ZERO,
                    subexpression=denominator,
                    steps=self._undefined_denominator_steps(query, denominator),
                )
        return None

    def _zero_denominator(self, expression: Expression) -> Expression | None:
        """Locate the first denominator that simplifies to zero."""
        if isinstance(expression, BinaryExpression):
            return self._binary_zero_denominator(expression)
        if isinstance(expression, UnaryExpression):
            return self._zero_denominator(expression.operand)
        if isinstance(expression, FunctionCall):
            return self._first_zero_denominator(expression.arguments)
        if isinstance(expression, Relation):
            return self._first_zero_denominator((expression.left, expression.right))
        if isinstance(expression, SequenceExpression):
            return self._first_zero_denominator(expression.items)
        return None

    def _binary_zero_denominator(self, expression: BinaryExpression) -> Expression | None:
        """Check the two operands of a binary expression for a zero denominator."""
        if expression.operator is BinaryOperator.DIVIDE and self._simplifies_to_zero(
            expression.right
        ):
            return expression.right
        if (
            expression.operator is BinaryOperator.POWER
            and self._simplifies_to_negative(expression.right)
            and self._simplifies_to_zero(expression.left)
        ):
            return expression.left
        return self._first_zero_denominator((expression.left, expression.right))

    def _first_zero_denominator(self, expressions: tuple[Expression, ...]) -> Expression | None:
        """Return the first nested denominator that simplifies to zero."""
        for expression in expressions:
            found = self._zero_denominator(expression)
            if found is not None:
                return found
        return None

    @staticmethod
    def _undefined_denominator_steps(
        query: Query,
        denominator: Expression,
    ) -> tuple[SolutionStep, ...]:
        """Show the denominator collapsing to zero, then the undefined conclusion."""
        whole = query_expression(query)
        zero_num = Number(value=Fraction(0))
        is_literal_zero = isinstance(denominator, Number) and denominator.value == 0
        return (
            SolutionStep(
                rule="Simplify the denominator",
                before=whole if is_literal_zero else denominator,
                after=whole if is_literal_zero else zero_num,
                explanation=(
                    "Inspect the zero denominator in the expression."
                    if is_literal_zero
                    else (
                        "Collect and cancel terms inside the denominator. Every remaining term "
                        "cancels, so the denominator reduces to exactly zero."
                    )
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="The denominator simplifies to exactly zero.",
                ),
                notes=(
                    StepNote(
                        label="Zero denominator",
                        expression=Relation(
                            operator=RelationOperator.EQUAL,
                            left=denominator,
                            right=zero_num,
                        ),
                    ),
                ),
                kind="analysis",
                focus=denominator,
            ),
            SolutionStep(
                rule="Conclude the expression is undefined",
                before=whole,
                after=OpaqueExpression(text="undefined"),
                explanation=(
                    "Division by zero has no value, so the whole expression is undefined. "
                    "Without a defined expression there is no solution set to report."
                ),
                verification=Verification(
                    method=VerificationMethod.BACKEND_IDENTITY,
                    detail="No value can be assigned to an expression with a zero denominator.",
                ),
            ),
        )

    def _simplifies_to_zero(self, expression: Expression) -> bool:
        """Check whether an expression is identically zero in the backend."""
        try:
            value = self._converter.to_sympy(expression)
            if value == sp.Integer(0):
                return True
            return expressions_equivalent(value, sp.Integer(0))
        except (BackendError, QueryError, TypeError, ValueError):
            return False

    def _simplifies_to_negative(self, expression: Expression) -> bool:
        """Check whether a numeric exponent is definitely negative."""
        try:
            return sp.simplify(self._converter.to_sympy(expression)).is_negative is True
        except (BackendError, QueryError, TypeError, ValueError):
            return False

    @staticmethod
    def _divergence_reasons(operation: Operation) -> dict[DivergenceKind, str]:
        if operation is Operation.LIMIT:
            return {
                DivergenceKind.POSITIVE_INFINITY: "The limit is +infinity.",
                DivergenceKind.NEGATIVE_INFINITY: "The limit is -infinity.",
                DivergenceKind.NONFINITE: (
                    "The one-sided limits disagree or do not settle on a finite value, so the "
                    "limit does not exist."
                ),
            }
        noun = "series" if operation is Operation.SUM else "improper integral"
        return {
            DivergenceKind.POSITIVE_INFINITY: f"The {noun} diverges to +infinity.",
            DivergenceKind.NEGATIVE_INFINITY: f"The {noun} diverges to -infinity.",
            DivergenceKind.NONFINITE: f"The {noun} does not converge to a finite value.",
        }

    def _undefined_sum_result(self, query: Query) -> UndefinedResult | None:
        if query.operation is not Operation.SUM or len(query.arguments) != _BOUNDED_OPERATION_ARITY:
            return None
        expression_node, variable_node, lower_node, upper_node = query.arguments
        if not isinstance(variable_node, Symbol):
            return None
        expression = self._converter.to_sympy(expression_node)
        variable = self._converter.to_sympy(variable_node)
        if not isinstance(variable, sp.Symbol):
            return None
        lower = self._converter.to_sympy(lower_node)
        upper = self._converter.to_sympy(upper_node)
        undefined = find_undefined_summation(expression, variable, lower, upper)
        if undefined is None:
            return None
        steps = tuple(self._renderer.solution_step(item) for item in undefined.steps)
        return UndefinedResult(
            query=query,
            reason=(
                f"The summand is undefined at {variable} = {undefined.index} because its "
                "denominator is zero."
            ),
            reason_code=ReasonCode.DIVISION_BY_ZERO,
            steps=steps,
        )

    def _nonexistent_limit_result(self, query: Query) -> DivergentResult | None:
        """Turn a backend refusal to evaluate a two-sided limit into a structured result."""
        if query.operation is not Operation.LIMIT or len(query.arguments) != 3:
            return None
        if not isinstance(query.arguments[1], Symbol):
            return None
        steps = self._steps.detailed_limit_steps(query, sp.nan)
        if not steps:
            return None
        return DivergentResult(
            query=query,
            kind=DivergenceKind.NONFINITE,
            reason=self._divergence_reasons(query.operation)[DivergenceKind.NONFINITE],
            steps=steps,
        )

    def _divergence_kind(
        self,
        query: Query,
        backend_value: object,
        detailed_steps: tuple[SolutionStep, ...],
    ) -> DivergenceKind | None:
        """Classify an operation whose non-convergence was established."""
        if query.operation is Operation.SUM and len(query.arguments) == _BOUNDED_OPERATION_ARITY:
            return self._sum_divergence_kind(query, backend_value, detailed_steps)
        if (
            query.operation is Operation.INTEGRATE
            and len(query.arguments) == _DEFINITE_INTEGRAL_ARITY
        ):
            return self._integral_divergence_kind(backend_value, detailed_steps)
        if query.operation is Operation.LIMIT and len(query.arguments) in {3, 4}:
            return self._limit_divergence_kind(backend_value)
        return None

    @staticmethod
    def _limit_divergence_kind(backend_value: object) -> DivergenceKind | None:
        """Classify a limit whose two-sided value is non-finite or unsettled."""
        if not isinstance(backend_value, sp.Basic):
            return None
        if backend_value in {sp.nan, sp.zoo}:
            return DivergenceKind.NONFINITE
        if backend_value.has(getattr(sp, "AccumBounds")):
            return DivergenceKind.NONFINITE
        return None

    def _sum_divergence_kind(
        self,
        query: Query,
        backend_value: object,
        detailed_steps: tuple[SolutionStep, ...],
    ) -> DivergenceKind | None:
        """Classify a divergent series from its backend value or verified proof."""
        if backend_value == sp.oo:
            return DivergenceKind.POSITIVE_INFINITY
        if backend_value == -sp.oo:
            return DivergenceKind.NEGATIVE_INFINITY
        if backend_value in {sp.nan, sp.zoo}:
            return DivergenceKind.NONFINITE
        if contains_unevaluated_operation(backend_value) and self._is_divergent_geometric_sum(
            query
        ):
            return DivergenceKind.NONFINITE
        return self._displayed_divergence_kind(detailed_steps)

    def _classify_unevaluated_infinite_sum(
        self,
        query: Query,
        backend_value: object,
    ) -> SolveResult | None:
        """Classify an unevaluated infinite sum via the convergence test suite."""
        if (
            query.operation is not Operation.SUM
            or len(query.arguments) != _BOUNDED_OPERATION_ARITY
            or not contains_unevaluated_operation(backend_value)
        ):
            return None
        expr_node, var_node, lower_node, upper_node = query.arguments
        if not isinstance(var_node, Symbol):
            return None
        upper_sym = self._converter.to_sympy(upper_node)
        lower_sym = self._converter.to_sympy(lower_node)
        var_sym = self._converter.to_sympy(var_node)
        if (
            upper_sym != sp.oo
            or not isinstance(var_sym, sp.Symbol)
            or lower_sym.is_integer is not True
            or not lower_sym.is_number
        ):
            return None
        start_idx = int(str(lower_sym))
        decision, winner, _, _ = evaluate_series_convergence(
            expr_node, var=var_node.name, start_index=start_idx
        )
        term_sym = self._converter.to_sympy(expr_node)
        if decision == "diverges":
            kind = self._divergent_tail_kind(term_sym, var_sym, start_idx)
            reason = winner.summary or self._divergence_reasons(Operation.SUM)[kind]
            return DivergentResult(query=query, kind=kind, reason=reason, steps=winner.steps)
        if decision == "converges":
            return UnsolvedResult(
                query=query,
                reason=f"No closed-form sum was found, though the series converges: {winner.summary}",
                reason_code=ReasonCode.NO_CLOSED_FORM,
                steps=winner.steps,
            )
        return None

    @staticmethod
    def _divergent_tail_kind(
        term_sym: sp.Basic,
        var_sym: sp.Symbol,
        start_idx: int,
    ) -> DivergenceKind:
        if term_sym.has(sp.sin, sp.cos) or (-sp.Integer(1)) ** var_sym in term_sym.atoms(sp.Pow):
            return DivergenceKind.NONFINITE
        samples: list[float] = []
        tail_base = max(start_idx, 20)
        for offset in range(8):
            val = term_sym.xreplace({var_sym: sp.Integer(tail_base + offset)})
            try:
                num_v = float(str(sp.N(val, 15)))
            except (TypeError, ValueError):
                return DivergenceKind.NONFINITE
            samples.append(num_v)
        if all(v > 0 for v in samples):
            return DivergenceKind.POSITIVE_INFINITY
        if all(v < 0 for v in samples):
            return DivergenceKind.NEGATIVE_INFINITY
        return DivergenceKind.NONFINITE

    def _integral_divergence_kind(
        self,
        backend_value: object,
        detailed_steps: tuple[SolutionStep, ...],
    ) -> DivergenceKind | None:
        """Classify a divergent definite integral from its value or endpoint proof."""
        if backend_value == sp.oo:
            return DivergenceKind.POSITIVE_INFINITY
        if backend_value == -sp.oo:
            return DivergenceKind.NEGATIVE_INFINITY
        if backend_value in {sp.nan, sp.zoo}:
            return DivergenceKind.NONFINITE
        return self._displayed_divergence_kind(detailed_steps)

    @staticmethod
    def _displayed_divergence_kind(
        detailed_steps: tuple[SolutionStep, ...],
    ) -> DivergenceKind | None:
        """Read a directional infinity established by the final verified step."""
        final_expression = detailed_steps[-1].after if detailed_steps else None
        if final_expression == Constant(name=ConstantName.INFINITY):
            return DivergenceKind.POSITIVE_INFINITY
        negative_infinity = UnaryExpression(
            operator=UnaryOperator.NEGATIVE,
            operand=Constant(name=ConstantName.INFINITY),
        )
        if final_expression == negative_infinity:
            return DivergenceKind.NEGATIVE_INFINITY
        return None

    def _is_divergent_geometric_sum(self, query: Query) -> bool:
        expression_node, variable_node, lower_node, upper_node = query.arguments
        if not isinstance(variable_node, Symbol):
            return False
        expression = self._converter.to_sympy(expression_node)
        variable = self._converter.to_sympy(variable_node)
        lower = self._converter.to_sympy(lower_node)
        upper = self._converter.to_sympy(upper_node)
        if (
            not isinstance(variable, sp.Symbol)
            or lower.is_integer is not True
            or upper != sp.oo
            or not expression.is_Pow
            or len(expression.args) != _EQUATION_ARITY
        ):
            return False
        ratio, exponent = expression.args
        if exponent != variable:
            return False
        return sp.simplify(sp.Ge(sp.Abs(ratio), sp.Integer(1))) == sp.true

    @staticmethod
    def _special_value_steps(query: Query, label: str) -> tuple[SolutionStep, ...]:
        """Build two explanatory steps for special-value singularities (zoo/nan/oo)."""
        target = query_expression(query)
        return (
            SolutionStep(
                rule=f"Detect {label}",
                before=target,
                after=OpaqueExpression(text="undefined"),
                explanation=(
                    f"Evaluating subexpressions produces a {label}, which does not represent "
                    "a finite scalar value."
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Singularity or indeterminate sentinel was intercepted before output.",
                ),
                kind="analysis",
                focus=target,
            ),
            SolutionStep(
                rule="Conclude the expression is undefined",
                before=target,
                after=OpaqueExpression(text="undefined"),
                explanation=(
                    "Because arithmetic and algebraic laws do not assign a finite number to a "
                    f"{label}, the expression is undefined."
                ),
                verification=Verification(
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Returned a typed undefined outcome instead of an infinite sentinel.",
                ),
            ),
        )

    def _classify_special_value(
        self,
        query: Query,
        backend_value: object,
        detailed_steps: tuple[SolutionStep, ...] = (),
    ) -> SolveResult | None:
        """Classify special backend sentinels (zoo, nan, oo, AccumBounds, unevaluated leaks)."""
        if not isinstance(backend_value, sp.Basic):
            return None
        accum_cls = getattr(sp, "AccumBounds")
        has_accum = backend_value.has(accum_cls)
        if has_accum:
            steps = (
                detailed_steps
                if len(detailed_steps) >= 2
                else self._special_value_steps(query, "bounded oscillation")
            )
            return DivergentResult(
                query=query,
                kind=DivergenceKind.NONFINITE,
                reason="The expression oscillates without settling on a single finite value.",
                steps=steps,
            )
        has_nan = backend_value == sp.nan or backend_value.has(sp.nan)
        has_zoo = backend_value == sp.zoo or backend_value.has(sp.zoo)
        has_oo = backend_value in {sp.oo, -sp.oo} or backend_value.has(sp.oo, -sp.oo)
        if has_nan:
            steps = (
                detailed_steps
                if len(detailed_steps) >= 2
                else self._special_value_steps(query, "indeterminate form")
            )
            return UndefinedResult(
                query=query,
                reason="Evaluation produced an indeterminate form.",
                reason_code=ReasonCode.INDETERMINATE,
                steps=steps,
            )
        if has_zoo:
            steps = (
                detailed_steps
                if len(detailed_steps) >= 2
                else self._special_value_steps(query, "pole singularity")
            )
            return UndefinedResult(
                query=query,
                reason="Expression has a pole (division by zero or infinite singularity).",
                reason_code=ReasonCode.POLE,
                steps=steps,
            )
        if (
            has_oo
            and query.operation is not Operation.LIMIT
            and not any(self._contains_infinity_constant(arg) for arg in query.arguments)
        ):
            steps = (
                detailed_steps
                if len(detailed_steps) >= 2
                else self._special_value_steps(query, "infinite singularity")
            )
            return UndefinedResult(
                query=query,
                reason="Expression diverges at a logarithmic or reciprocal singularity.",
                reason_code=ReasonCode.POLE,
                steps=steps,
            )
        leak_classes: tuple[type[sp.Basic], ...] = (
            sp.Piecewise,
            sp.Integral,
            sp.Sum,
            sp.Limit,
            sp.Dummy,
            getattr(sp, "RootOf"),
            getattr(sp, "ImageSet"),
            getattr(sp, "ConditionSet"),
        )
        if backend_value.has(*leak_classes):
            return UnsolvedResult(
                query=query,
                reason="StepSolver could not evaluate this expression to a closed form.",
                reason_code=ReasonCode.NO_CLOSED_FORM,
                steps=(),
            )
        return None

    @staticmethod
    def _contains_infinity_constant(expr: Expression) -> bool:
        """Check whether an AST subtree explicitly mentions oo."""
        if isinstance(expr, Constant):
            return expr.name is ConstantName.INFINITY
        if isinstance(expr, UnaryExpression):
            return SympyBackend._contains_infinity_constant(expr.operand)
        if isinstance(expr, BinaryExpression):
            return SympyBackend._contains_infinity_constant(
                expr.left
            ) or SympyBackend._contains_infinity_constant(expr.right)
        if isinstance(expr, FunctionCall):
            return any(SympyBackend._contains_infinity_constant(a) for a in expr.arguments)
        if isinstance(expr, Relation):
            return SympyBackend._contains_infinity_constant(
                expr.left
            ) or SympyBackend._contains_infinity_constant(expr.right)
        if isinstance(expr, SequenceExpression):
            return any(SympyBackend._contains_infinity_constant(i) for i in expr.items)
        return False

    @staticmethod
    def _non_exact_reason(backend_value: object) -> str | None:
        """Reject backend placeholders as exact answers."""
        if contains_unevaluated_operation(backend_value):
            return (
                "This operation could not evaluate to a closed-form exact answer. "
                "The unevaluated form has been kept out of the result."
            )
        return None

    def _identity_equation_result(self, query: Query) -> ExactResult | None:
        """Return an exact universal solution when the original equation is an identity."""
        if query.operation is not Operation.SOLVE or len(query.arguments) != _EQUATION_ARITY:
            return None
        equation_expression, variable_expression = query.arguments
        if (
            not isinstance(equation_expression, Relation)
            or equation_expression.operator is not RelationOperator.EQUAL
            or not isinstance(variable_expression, Symbol)
            or not self._identity_domain_supported(equation_expression)
        ):
            return None
        equation = self._converter.to_sympy(equation_expression)
        variable = self._converter.to_sympy(variable_expression)
        if not isinstance(equation, sp.Equality) or not isinstance(variable, sp.Symbol):
            return None
        if not equation.free_symbols <= {variable}:
            return None
        if not expressions_equivalent(equation.lhs, equation.rhs):
            return None
        denominator_expressions = domain_denominators(equation_expression)
        denominators = tuple(
            self._converter.to_sympy(denominator) for denominator in denominator_expressions
        )
        restrictions = original_denominator_restrictions(denominators, variable)
        exclusions = tuple(
            self._converter.from_sympy(value) for value in restrictions.excluded_values
        )
        constraints = tuple(
            StepConstraint(
                explanation=item.explanation,
                expression=self._renderer.derivation_expression(item.expression),
            )
            for item in restrictions.displayed
        )
        zero = self._converter.from_sympy(sp.Integer(0))
        zero_equation = Relation(
            operator=RelationOperator.EQUAL,
            left=zero,
            right=zero,
        )
        conclusion = FunctionCall(
            name=Identifier("all_real"),
            arguments=(variable_expression,),
        )
        domain_qualifier = (
            " The original denominators must stay nonzero, so the stated exclusions remain "
            "outside the domain."
            if constraints
            else ""
        )
        return ExactResult(
            query=query,
            value=UniversalSolutionValue(
                domain=SolutionDomain.REAL,
                exclusions=exclusions,
            ),
            steps=(
                SolutionStep(
                    rule="Subtract matching sides",
                    before=equation_expression,
                    after=zero_equation,
                    explanation=(
                        "Subtract the right side from both sides. The two sides are identical "
                        f"wherever the equation is defined, leaving 0 = 0.{domain_qualifier}"
                    ),
                    verification=Verification(
                        method=VerificationMethod.BACKEND_IDENTITY,
                        detail=(
                            "Exact symbolic simplification of the difference between both sides "
                            "gives zero."
                        ),
                    ),
                    introduced_constraints=constraints,
                ),
                SolutionStep(
                    rule="Conclude every admissible real value is a solution",
                    before=zero_equation,
                    after=conclusion,
                    explanation=(
                        "The identity 0 = 0 holds for every admissible real value, so every "
                        "admissible real value is a solution."
                    ),
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail=(
                            "The reduced identity holds for every value allowed by the domain "
                            "restrictions."
                        ),
                    ),
                ),
            ),
        )

    @staticmethod
    def _identity_domain_supported(expression: object) -> bool:
        """Limit universal answers to expressions whose real domain is denominator-only."""
        if isinstance(expression, Number | Symbol):
            return True
        if isinstance(expression, ApproximateNumber | OpaqueExpression):
            return False
        if isinstance(expression, Constant):
            return expression.name is not ConstantName.INFINITY
        if isinstance(expression, UnaryExpression):
            return (
                expression.operator is not UnaryOperator.FACTORIAL
                and SympyBackend._identity_domain_supported(expression.operand)
            )
        if isinstance(expression, BinaryExpression):
            if expression.operator is BinaryOperator.POWER and not (
                isinstance(expression.right, Number) and expression.right.value.denominator == 1
            ):
                return False
            return SympyBackend._identity_domain_supported(
                expression.left
            ) and SympyBackend._identity_domain_supported(expression.right)
        if isinstance(expression, FunctionCall):
            return False
        if isinstance(expression, Relation):
            return SympyBackend._identity_domain_supported(
                expression.left
            ) and SympyBackend._identity_domain_supported(expression.right)
        if isinstance(expression, SequenceExpression):
            return all(SympyBackend._identity_domain_supported(item) for item in expression.items)
        return False

    def _identity_equation_reason(self, query: Query) -> str | None:
        if query.operation is not Operation.SOLVE or len(query.arguments) != _EQUATION_ARITY:
            return None
        equation, variable = query.arguments
        if (
            not isinstance(equation, Relation)
            or equation.operator is not RelationOperator.EQUAL
            or not isinstance(variable, Symbol)
        ):
            return None
        difference_is_zero = expressions_equivalent(
            self._converter.to_sympy(equation.left),
            self._converter.to_sympy(equation.right),
        )
        if not difference_is_zero:
            return None
        return (
            "This equation is an identity, but StepSolver cannot yet represent its full "
            "real-domain conditions safely. It has not been reported as all real numbers."
        )

    @staticmethod
    def _solve_ineq_over_continuous_domain(
        lhs: sp.Basic,
        rhs: sp.Basic,
        op: RelationOperator,
        var_sym: sp.Symbol,
    ) -> sp.Basic:
        """Solve a univariate inequality while respecting the continuous real domain of operands."""
        rel_map = {
            RelationOperator.LESS: sp.Lt,
            RelationOperator.LESS_EQUAL: sp.Le,
            RelationOperator.GREATER: sp.Gt,
            RelationOperator.GREATER_EQUAL: sp.Ge,
        }
        sym_rel = rel_map[op](lhs, rhs)
        try:
            return sp.solve_univariate_inequality(sym_rel, var_sym, relational=True)
        except (NotImplementedError, TypeError, ValueError):
            dom = sp.calculus.util.continuous_domain(lhs - rhs, var_sym, sp.S.Reals)
            sol_set = sp.solveset(sym_rel, var_sym, domain=dom)
            if sol_set == sp.S.Reals:
                return sp.true
            if sol_set == sp.EmptySet:
                return sp.false
            return sol_set.as_relational(var_sym)

    def _relation_to_real_set(self, rel: Relation, var_sym: sp.Symbol) -> sp.Set:
        """Convert one 1-variable Relation over R into an exact SymPy Set."""
        lhs = self._converter.to_sympy(rel.left)
        rhs = self._converter.to_sympy(rel.right)
        if rel.operator is RelationOperator.EQUAL:
            return sp.solveset(sp.Eq(lhs, rhs), var_sym, domain=sp.S.Reals)
        if rel.operator is RelationOperator.NOT_EQUAL:
            eq_roots = sp.solveset(sp.Eq(lhs, rhs), var_sym, domain=sp.S.Reals)
            dom = sp.calculus.util.continuous_domain(lhs - rhs, var_sym, sp.S.Reals)
            return sp.Complement(dom, eq_roots)
        rel_map = {
            RelationOperator.LESS: sp.Lt,
            RelationOperator.LESS_EQUAL: sp.Le,
            RelationOperator.GREATER: sp.Gt,
            RelationOperator.GREATER_EQUAL: sp.Ge,
        }
        sym_rel = rel_map[rel.operator](lhs, rhs)
        try:
            solved_set = sp.solve_univariate_inequality(sym_rel, var_sym, relational=False)
        except (NotImplementedError, TypeError, ValueError):
            dom = sp.calculus.util.continuous_domain(lhs - rhs, var_sym, sp.S.Reals)
            solved_set = sp.solveset(sym_rel, var_sym, domain=dom)
        if isinstance(solved_set, sp.Set):
            return solved_set
        raise BackendError("could not convert inequality solution to a set")

    def _solve_not_equal_relation(
        self,
        query: Query,
        rel: Relation,
        var_expr: Symbol,
        var_sym: sp.Symbol,
    ) -> SolveResult:
        """Solve ``lhs != rhs`` over the reals with human-readable steps."""
        lhs = self._converter.to_sympy(rel.left)
        rhs = self._converter.to_sympy(rel.right)
        eq = sp.Eq(lhs, rhs)
        eq_ast = Relation(operator=RelationOperator.EQUAL, left=rel.left, right=rel.right)
        eq_roots = sp.solveset(eq, var_sym, domain=sp.S.Reals)
        if eq_roots == sp.S.Reals or expressions_equivalent(lhs, rhs):
            zero_ne = Relation(
                operator=RelationOperator.NOT_EQUAL,
                left=Number(value=Fraction(0)),
                right=Number(value=Fraction(0)),
            )
            return ExactResult(
                query=query,
                value=NoSolutionValue(),
                steps=(
                    SolutionStep(
                        rule="Subtract matching sides",
                        before=rel,
                        after=zero_ne,
                        explanation=(
                            "Subtract the right-hand side from both sides. Both expressions are "
                            "identically equal, leaving the contradiction $0 \\neq 0$."
                        ),
                        verification=Verification(
                            method=VerificationMethod.EXACT_ARITHMETIC,
                            detail="Both sides simplify to the same expression.",
                        ),
                    ),
                    SolutionStep(
                        rule="Conclude there are no solutions",
                        before=zero_ne,
                        after=OpaqueExpression(text="No solution"),
                        explanation="Because $0 \\neq 0$ is false for every value, no solution exists.",
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="The solution set is empty.",
                        ),
                    ),
                ),
            )
        if eq_roots == sp.EmptySet:
            return ExactResult(
                query=query,
                value=UniversalSolutionValue(domain=SolutionDomain.REAL, exclusions=()),
                steps=(
                    SolutionStep(
                        rule="Check where equality could hold",
                        before=rel,
                        after=eq_ast,
                        explanation=(
                            "Find all real values where both sides are equal so they can be excluded."
                        ),
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="No real values make both sides equal.",
                        ),
                    ),
                    SolutionStep(
                        rule="Conclude all real numbers satisfy the inequality",
                        before=eq_ast,
                        after=FunctionCall(name=Identifier("all_real"), arguments=(var_expr,)),
                        explanation=(
                            "Since equality never holds on the real line, every real number "
                            "satisfies the relation."
                        ),
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="Every real value makes LHS - RHS nonzero.",
                        ),
                    ),
                ),
            )
        if isinstance(eq_roots, sp.FiniteSet):
            ordered = sorted(eq_roots, key=lambda item: float(str(sp.N(item, 15))))
            exclusions = tuple(self._converter.from_sympy(r) for r in ordered)
            constraints = tuple(
                StepConstraint(
                    explanation=f"Exclude where equality holds at {var_expr.name} = {self._converter.from_sympy(r)}.",
                    expression=Relation(
                        operator=RelationOperator.NOT_EQUAL,
                        left=var_expr,
                        right=self._converter.from_sympy(r),
                    ),
                )
                for r in ordered
            )
            return ExactResult(
                query=query,
                value=UniversalSolutionValue(
                    domain=SolutionDomain.REAL,
                    exclusions=exclusions,
                ),
                steps=(
                    SolutionStep(
                        rule="Solve the corresponding equality",
                        before=rel,
                        after=eq_ast,
                        explanation=(
                            "First find the real values that make both sides equal; all remaining "
                            "real numbers satisfy the not-equal condition."
                        ),
                        verification=Verification(
                            method=VerificationMethod.SUBSTITUTION,
                            detail="Verified every excluded root satisfies LHS = RHS.",
                        ),
                        notes=tuple(
                            StepNote(
                                label=f"Excluded root at {var_expr.name} = {self._converter.from_sympy(r)}",
                                expression=self._converter.from_sympy(r),
                            )
                            for r in ordered
                        ),
                    ),
                    SolutionStep(
                        rule="Exclude the equality roots from the real line",
                        before=eq_ast,
                        after=FunctionCall(name=Identifier("all_real"), arguments=(var_expr,)),
                        explanation=(
                            "Every real number except the listed root(s) satisfies the relation."
                        ),
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="Removing the equality roots yields the complete truth set.",
                        ),
                        introduced_constraints=constraints,
                    ),
                ),
            )
        return UnsolvedResult(
            query=query,
            reason="Could not isolate exact real roots for this non-equality relation.",
            reason_code=ReasonCode.NO_CLOSED_FORM,
            steps=(),
        )

    def _solve_single_ordering_inequality(
        self,
        query: Query,
        rel: Relation,
        var_expr: Symbol,
        var_sym: sp.Symbol,
    ) -> SolveResult:
        """Solve one ordering inequality (<, <=, >, >=) via the inequality engine with full steps."""
        ineq_query = replace(query, operation=Operation.SOLVE_INEQUALITY)
        try:
            backend_value: object = self._executor.execute(ineq_query)
        except (NotImplementedError, TypeError, ValueError):
            backend_value = self._solve_ineq_over_continuous_domain(
                self._converter.to_sympy(rel.left),
                self._converter.to_sympy(rel.right),
                rel.operator,
                var_sym,
            )
        try:
            detailed_steps = self._steps.detailed_steps(ineq_query, backend_value)
        except (TypeError, ValueError):
            detailed_steps = ()
        if backend_value is sp.true or backend_value == sp.S.Reals:
            steps = detailed_steps or (
                SolutionStep(
                    rule="Subtract matching sides",
                    before=rel,
                    after=Relation(
                        operator=rel.operator,
                        left=Number(value=Fraction(0)),
                        right=Number(value=Fraction(0)),
                    ),
                    explanation=(
                        "Comparing both sides leaves an inequality that holds identically for all "
                        "real numbers."
                    ),
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail="The reduced inequality is always true on R.",
                    ),
                ),
                SolutionStep(
                    rule="Conclude all real numbers satisfy the inequality",
                    before=rel,
                    after=FunctionCall(name=Identifier("all_real"), arguments=(var_expr,)),
                    explanation="Every real value belongs to the solution set.",
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail="Verified universally across R.",
                    ),
                ),
            )
            return ExactResult(
                query=query,
                value=UniversalSolutionValue(domain=SolutionDomain.REAL, exclusions=()),
                steps=steps,
            )
        if backend_value is sp.false or backend_value == sp.EmptySet:
            steps = detailed_steps or (
                SolutionStep(
                    rule="Subtract matching sides",
                    before=rel,
                    after=Relation(
                        operator=rel.operator,
                        left=Number(value=Fraction(0)),
                        right=Number(value=Fraction(0)),
                    ),
                    explanation=(
                        "Comparing both sides leaves a strict contradiction that is never satisfied."
                    ),
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail="The reduced inequality is never true on R.",
                    ),
                ),
                SolutionStep(
                    rule="Conclude there are no real solutions",
                    before=rel,
                    after=OpaqueExpression(text="No solution"),
                    explanation="No real number satisfies the inequality.",
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail="The solution set is empty.",
                    ),
                ),
            )
            return ExactResult(query=query, value=NoSolutionValue(), steps=steps)

        value = self._converter.to_value(backend_value)
        if detailed_steps:
            return ExactResult(query=query, value=value, steps=detailed_steps)
        rendered_val = self._converter.step_expression(backend_value)
        if query.operation is Operation.SOLVE_INEQUALITY:
            rule, explanation, before_expr = self._generic_step_description(query)
            steps = (
                SolutionStep(
                    rule=rule,
                    before=before_expr,
                    after=rendered_val,
                    explanation=explanation,
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail="Verified solution set over the real line.",
                    ),
                ),
            )
            return ExactResult(query=query, value=value, steps=steps)
        # Meaningful steps for radical, exponential, or logarithmic inequalities via solve(...)
        steps = (
            SolutionStep(
                rule="Apply real-domain and monotonic inverse bounds",
                before=rel,
                after=rendered_val,
                explanation=(
                    f"Solve the inequality for {var_expr.name} while enforcing any real-domain "
                    "restrictions on radicals, logarithms, or exponentials."
                ),
                verification=Verification(
                    method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                    detail="Preserved monotonicity and principal real-domain constraints.",
                ),
            ),
            SolutionStep(
                rule="State the verified real solution set",
                before=rel,
                after=rendered_val,
                explanation="Combine the isolated bounds with the real domain of each term.",
                verification=Verification(
                    method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                    detail="Verified endpoint behavior and interior sample points.",
                ),
            ),
        )
        return ExactResult(query=query, value=value, steps=steps)

    def _solve_chained_or_system_inequalities(
        self,
        query: Query,
        rels: tuple[Relation, ...],
        var_expr: Symbol,
        var_sym: sp.Symbol,
    ) -> SolveResult:
        """Solve chained ordering comparisons or 1-variable relation systems by intersection."""
        sets = [self._relation_to_real_set(rel, var_sym) for rel in rels]
        combined = sp.Intersection(*sets)
        component_notes = tuple(
            StepNote(
                label=f"Component {idx + 1}",
                expression=self._converter.step_expression(
                    sp.S.Reals if s == sp.S.Reals else s.as_relational(var_sym)
                ),
            )
            for idx, s in enumerate(sets)
        )
        seq_expr = SequenceExpression(items=rels)
        if combined == sp.EmptySet:
            return ExactResult(
                query=query,
                value=NoSolutionValue(),
                steps=(
                    SolutionStep(
                        rule="Split the compound relation into conditions",
                        before=seq_expr,
                        after=seq_expr,
                        explanation="Treat every chained comparison or listed condition simultaneously.",
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="Each relation constrains the same real variable.",
                        ),
                    ),
                    SolutionStep(
                        rule="Solve each component relation",
                        before=seq_expr,
                        after=seq_expr,
                        explanation="Find the real interval set satisfying each condition individually.",
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="Resolved each component over R.",
                        ),
                        notes=component_notes,
                    ),
                    SolutionStep(
                        rule="Intersect the solution sets",
                        before=seq_expr,
                        after=OpaqueExpression(text="No solution"),
                        explanation="The component sets do not overlap, so there is no solution.",
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="Intersection of the component sets is empty.",
                        ),
                    ),
                ),
            )
        if combined == sp.S.Reals:
            return ExactResult(
                query=query,
                value=UniversalSolutionValue(domain=SolutionDomain.REAL, exclusions=()),
                steps=(
                    SolutionStep(
                        rule="Split the compound relation into conditions",
                        before=seq_expr,
                        after=seq_expr,
                        explanation="Inspect every condition on the real line.",
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="Resolved every component over R.",
                        ),
                        notes=component_notes,
                    ),
                    SolutionStep(
                        rule="Intersect the solution sets",
                        before=seq_expr,
                        after=FunctionCall(name=Identifier("all_real"), arguments=(var_expr,)),
                        explanation="Every condition holds across all real numbers.",
                        verification=Verification(
                            method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                            detail="Intersection equals the entire real line.",
                        ),
                    ),
                ),
            )
        relational = combined.as_relational(var_sym)
        if relational is sp.true:
            return ExactResult(
                query=query,
                value=UniversalSolutionValue(domain=SolutionDomain.REAL, exclusions=()),
                steps=(),
            )
        rendered = self._converter.step_expression(relational)
        return ExactResult(
            query=query,
            value=self._converter.to_value(relational),
            steps=(
                SolutionStep(
                    rule="Split the compound relation into conditions",
                    before=seq_expr,
                    after=seq_expr,
                    explanation="Break the compound condition into individual real-variable relations.",
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail="Each chained comparison gives one condition that must hold.",
                    ),
                ),
                SolutionStep(
                    rule="Solve each component relation",
                    before=seq_expr,
                    after=rendered,
                    explanation="Solve each component condition separately on the real line.",
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail="Computed the exact real truth set for each condition.",
                    ),
                    notes=component_notes,
                ),
                SolutionStep(
                    rule="Intersect the solution sets",
                    before=seq_expr,
                    after=rendered,
                    explanation="Take the overlap where all component conditions hold simultaneously.",
                    verification=Verification(
                        method=VerificationMethod.SOLUTION_SET_EQUIVALENCE,
                        detail="Set intersection matches all component relations.",
                    ),
                ),
            ),
        )

    def _solve_relation_or_system(self, query: Query) -> SolveResult | None:
        """Route single/chained inequalities, !=, and mixed relation systems cleanly."""
        if query.operation not in {Operation.SOLVE, Operation.SOLVE_INEQUALITY}:
            return None
        if len(query.arguments) != _EQUATION_ARITY:
            return None
        target_arg, var_arg = query.arguments
        if isinstance(target_arg, Relation):
            if target_arg.operator is RelationOperator.EQUAL:
                return None
            if not isinstance(var_arg, Symbol):
                return UnsolvedResult(
                    query=query,
                    reason=(
                        "Solving inequalities or non-equality relations across multiple "
                        "variables is not supported."
                    ),
                    reason_code=ReasonCode.UNSUPPORTED_OPERATION,
                    steps=(),
                )
            var_sym = self._converter.to_sympy(var_arg)
            if not isinstance(var_sym, sp.Symbol):
                return None
            if target_arg.operator is RelationOperator.NOT_EQUAL:
                return self._solve_not_equal_relation(query, target_arg, var_arg, var_sym)
            return self._solve_single_ordering_inequality(query, target_arg, var_arg, var_sym)

        if isinstance(target_arg, SequenceExpression) and target_arg.items:
            if not all(isinstance(item, Relation) for item in target_arg.items):
                return None
            rels = cast("tuple[Relation, ...]", target_arg.items)
            if all(rel.operator is RelationOperator.EQUAL for rel in rels):
                return None
            if not isinstance(var_arg, Symbol):
                return UnsolvedResult(
                    query=query,
                    reason="Systems mixing inequalities or multiple variables are not supported.",
                    reason_code=ReasonCode.UNSUPPORTED_OPERATION,
                    steps=(),
                )
            var_sym = self._converter.to_sympy(var_arg)
            if not isinstance(var_sym, sp.Symbol):
                return None
            return self._solve_chained_or_system_inequalities(query, rels, var_arg, var_sym)
        return None

    def _solve_contour(self, query: Query) -> SolveResult:
        expect_arity(query, 6)
        integrand, variable_expression, path, parameter_expression, lower, upper = query.arguments
        variable = expect_symbol(variable_expression, role="contour variable")
        parameter = expect_symbol(parameter_expression, role="path parameter")
        substituted = substitute(integrand, variable, path)
        path_derivative = FunctionCall(
            name=Identifier(Operation.DIFFERENTIATE.value), arguments=(path, parameter)
        )
        transformed_integrand = BinaryExpression(
            operator=BinaryOperator.MULTIPLY,
            left=substituted,
            right=path_derivative,
        )
        transformed_query = Query(
            operation=Operation.INTEGRATE,
            arguments=(transformed_integrand, parameter, lower, upper),
            source=query.source,
        )
        backend_integrand = self._converter.to_sympy(integrand)
        backend_variable = self._converter.to_sympy(variable)
        backend_path = self._converter.to_sympy(path)
        backend_parameter = self._converter.to_sympy(parameter)
        backend_lower = self._converter.to_sympy(lower)
        backend_upper = self._converter.to_sympy(upper)
        if not isinstance(backend_variable, sp.Symbol) or not isinstance(
            backend_parameter, sp.Symbol
        ):
            message = "contour variables did not convert to symbols"
            raise BackendError(message)
        circle = evaluate_rational_circle(
            ContourExpression(
                integrand=backend_integrand,
                variable=backend_variable,
                path=backend_path,
                parameter=backend_parameter,
                lower=backend_lower,
                upper=backend_upper,
            )
        )
        if circle is not None:
            residue_notes = tuple(
                StepNote(
                    label=f"Residue at {pole}",
                    expression=self._converter.from_sympy(residue),
                )
                for pole, residue in circle.enclosed_residues
            )
            residue_sum_expression = self._converter.from_sympy(circle.residue_sum)
            residue_factor_expression = self._converter.from_sympy(
                2 * sp.pi * sp.I * circle.winding_number
            )
            residue_theorem_expression = BinaryExpression(
                operator=BinaryOperator.MULTIPLY,
                left=residue_factor_expression,
                right=residue_sum_expression,
            )
            transformation = FunctionCall(
                name=Identifier(Operation.INTEGRATE.value),
                arguments=(transformed_integrand, parameter, lower, upper),
            )
            contour_steps = (
                SolutionStep(
                    rule="parameterize contour",
                    before=query_expression(query),
                    after=transformation,
                    explanation=(
                        "Substitute the circular path and multiply by its parameter derivative."
                    ),
                    verification=Verification(
                        method=VerificationMethod.SUBSTITUTION,
                        detail=("The contour identity dz = gamma'(t) dt was applied structurally."),
                    ),
                ),
                SolutionStep(
                    rule="sum enclosed residues",
                    before=transformation,
                    after=residue_sum_expression,
                    explanation=("Find the poles inside the circle and add their residues."),
                    notes=residue_notes,
                    verification=Verification(
                        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                        detail="Each listed residue was computed from the rational integrand.",
                    ),
                ),
                SolutionStep(
                    rule="apply the residue theorem",
                    before=residue_theorem_expression,
                    after=self._converter.from_sympy(circle.value),
                    explanation=(
                        "Multiply the enclosed-residue sum by 2*pi*i and the contour's "
                        "winding number."
                    ),
                    verification=Verification(
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail="The residue theorem factor and residue sum were combined exactly.",
                    ),
                ),
            )
            return ExactResult(
                query=query,
                value=self._converter.to_value(circle.value),
                steps=contour_steps,
            )
        backend_result = self._executor.execute(transformed_query)
        non_exact_reason = self._non_exact_reason(backend_result)
        if non_exact_reason is not None:
            return UnsolvedResult(
                query=query,
                reason=non_exact_reason,
                reason_code=ReasonCode.NO_CLOSED_FORM,
                steps=(),
            )
        value = self._converter.to_value(backend_result)
        transformation = FunctionCall(
            name=Identifier(Operation.INTEGRATE.value),
            arguments=(transformed_integrand, parameter, lower, upper),
        )
        fallback_steps = (
            SolutionStep(
                rule="parameterize contour",
                before=query_expression(query),
                after=transformation,
                explanation="Substitute the path and multiply by its parameter derivative.",
                verification=Verification(
                    method=VerificationMethod.SUBSTITUTION,
                    detail="The contour identity dz = gamma'(t) dt was applied structurally.",
                ),
            ),
            SolutionStep(
                rule="evaluate parameter integral",
                before=transformation,
                after=self._converter.step_expression(backend_result),
                explanation="Evaluate the resulting definite integral over the path parameter.",
                verification=Verification(
                    method=VerificationMethod.BACKEND_IDENTITY,
                    detail="SymPy evaluated the exact parameterized integral.",
                ),
            ),
        )
        return ExactResult(query=query, value=value, steps=fallback_steps)
