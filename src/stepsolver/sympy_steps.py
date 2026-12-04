"""Select and build detailed student-facing derivations."""

from __future__ import annotations

from fractions import Fraction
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
    SolutionDomain,
    Symbol,
    UnaryExpression,
)
from stepsolver.derivation.algebra import (
    describe_algebra_step,
    is_algebra_scalar,
    symbolic_denominators,
)
from stepsolver.results import (
    SolutionStep,
    StepConstraint,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter
from stepsolver.sympy_equivalence import expressions_equivalent
from stepsolver.sympy_rendering import SympyDerivationRenderer
from stepsolver.sympy_support import is_object_mapping, is_object_sequence

if TYPE_CHECKING:
    from stepsolver.derivation.model import BackendDerivationStep
    from stepsolver.sympy_equation_steps import SympyEquationStepBuilder
    from stepsolver.sympy_matrix_steps import SympyMatrixStepBuilder

_MIN_DERIVATIVE_ARGUMENTS = 2
_MAX_DERIVATIVE_ARGUMENTS = 3


def _derivative_order(query: Query) -> int | None:
    if len(query.arguments) == _MIN_DERIVATIVE_ARGUMENTS:
        return 1
    order_expression = query.arguments[2]
    if not isinstance(order_expression, Number):
        return None
    order = order_expression.value
    if order.denominator != 1 or order <= 0:
        return None
    return order.numerator


def _derive_indefinite_integral(
    integrand: sp.Basic,
    variable: sp.Symbol,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    from stepsolver.derivation.integrals_benchmark import derive_advanced_substitution_integral
    from stepsolver.derivation.integrals_elementary import (
        derive_basic_antiderivative,
        derive_constant_multiple_integral,
        derive_function_substitution_integral,
        derive_log_derivative_integral,
        derive_polynomial_sum_integral,
    )
    from stepsolver.derivation.integrals_reciprocal import derive_reciprocal_linear_integral
    from stepsolver.derivation.integrals_special import (
        derive_gaussian_antiderivative,
        derive_integration_by_parts,
        derive_inverse_hyperbolic_integral,
        derive_partial_fraction_integral,
        derive_polynomial_inverse_by_parts,
        derive_shifted_semicircle_integral,
        derive_square_root_rational_integral,
        derive_trigonometric_power_integral,
    )
    from stepsolver.derivation.integrals_structural import (
        derive_cyclic_exponential_trig_integral,
        derive_inverse_function_by_parts,
        derive_inverse_tangent_substitution,
        derive_trig_power_substitution,
    )
    from stepsolver.derivation.reciprocal_quadratic import derive_reciprocal_quadratic_integral

    if integrand.is_polynomial(variable) and len(integrand.as_ordered_terms()) > 1:
        polynomial_sum = derive_polynomial_sum_integral(integrand, variable, result)
        if polynomial_sum:
            return polynomial_sum
    strategies = (
        derive_basic_antiderivative,
        derive_reciprocal_linear_integral,
        derive_log_derivative_integral,
        derive_polynomial_sum_integral,
        derive_constant_multiple_integral,
        derive_function_substitution_integral,
        derive_trig_power_substitution,
        derive_inverse_tangent_substitution,
        derive_square_root_rational_integral,
        derive_shifted_semicircle_integral,
        derive_inverse_hyperbolic_integral,
        derive_trigonometric_power_integral,
        derive_inverse_function_by_parts,
        derive_cyclic_exponential_trig_integral,
        derive_polynomial_inverse_by_parts,
        derive_integration_by_parts,
        derive_advanced_substitution_integral,
        derive_gaussian_antiderivative,
        derive_reciprocal_quadratic_integral,
        derive_partial_fraction_integral,
    )
    for strategy in strategies:
        derivation = strategy(integrand, variable, result)
        if derivation:
            return derivation
    return ()


derive_indefinite_integral = _derive_indefinite_integral


def domain_denominators(expression: Expression) -> tuple[Expression, ...]:
    """Collect denominator expressions whose zeros are outside the input domain."""
    if isinstance(expression, BinaryExpression):
        nested = domain_denominators(expression.left) + domain_denominators(expression.right)
        if expression.operator is BinaryOperator.DIVIDE:
            return (expression.right, *nested)
        if (
            expression.operator is BinaryOperator.POWER
            and isinstance(expression.right, Number)
            and expression.right.value < 0
        ):
            return (expression.left, *nested)
        return nested
    if isinstance(expression, Relation):
        return domain_denominators(expression.left) + domain_denominators(expression.right)
    if isinstance(expression, SequenceExpression):
        return tuple(
            denominator for item in expression.items for denominator in domain_denominators(item)
        )
    return ()


def _derive_definite_integral(
    integrand: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    from stepsolver.derivation.definite_integrals import (
        derive_definite_integral,
        derive_dirichlet_integral,
        derive_improper_integral,
    )

    derivation = derive_dirichlet_integral(
        integrand,
        variable,
        lower,
        upper,
        result,
    )
    if derivation:
        return derivation
    derivation = derive_improper_integral(integrand, variable, lower, upper, result)
    if derivation:
        return derivation
    return derive_definite_integral(integrand, variable, lower, upper, result)


class SympyStepBuilder:
    """Choose a derivation strategy and convert it to public solution steps."""

    def __init__(self, converter: SympyConverter, renderer: SympyDerivationRenderer) -> None:
        """Use shared conversion and rendering collaborators."""
        self._converter = converter
        self._renderer = renderer
        self._matrix_steps_cached: SympyMatrixStepBuilder | None = None
        self._equation_steps_cached: SympyEquationStepBuilder | None = None

    @property
    def _matrix_steps(self) -> SympyMatrixStepBuilder:
        if self._matrix_steps_cached is None:
            from stepsolver.sympy_matrix_steps import SympyMatrixStepBuilder

            self._matrix_steps_cached = SympyMatrixStepBuilder(self._converter)
        return self._matrix_steps_cached

    @property
    def _equation_steps(self) -> SympyEquationStepBuilder:
        if self._equation_steps_cached is None:
            from stepsolver.sympy_equation_steps import SympyEquationStepBuilder

            self._equation_steps_cached = SympyEquationStepBuilder(self._converter)
        return self._equation_steps_cached

    def detailed_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Choose detailed steps for a supported operation family."""
        match query.operation:
            case (
                Operation.SIMPLIFY
                | Operation.EXPAND
                | Operation.FACTOR
                | Operation.CANCEL
                | Operation.APART
            ):
                steps = self.detailed_algebra_steps(query, backend_value)
            case Operation.SOLVE:
                steps = self.detailed_equation_steps(query, backend_value)
            case Operation.DIFFERENTIATE:
                steps = self.detailed_derivative_steps(query, backend_value)
            case Operation.INTEGRATE:
                steps = self.detailed_integral_steps(query, backend_value)
            case Operation.LIMIT:
                steps = self.detailed_limit_steps(query, backend_value)
            case Operation.SERIES:
                steps = self.detailed_series_steps(query, backend_value)
            case Operation.SUM:
                steps = self.detailed_sum_steps(query, backend_value)
            case Operation.PRODUCT:
                steps = self.detailed_product_steps(query, backend_value)
            case _:
                steps = self._detailed_secondary_steps(query, backend_value)
        return steps

    def _detailed_secondary_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        match query.operation:
            case (
                Operation.MATRIX
                | Operation.DETERMINANT
                | Operation.INVERSE
                | Operation.RANK
                | Operation.RREF
                | Operation.EIGENVALUES
                | Operation.TRANSPOSE
                | Operation.TRACE
                | Operation.NULLSPACE
                | Operation.EIGENVECTORS
                | Operation.LU
                | Operation.MATRIX_SOLVE
                | Operation.LINEAR_INDEPENDENCE
            ):
                return self._matrix_steps.steps(query, backend_value)
            case Operation.DSOLVE | Operation.RSOLVE | Operation.SOLVE_INEQUALITY:
                return self._equation_steps.steps(query, backend_value)
            case Operation.BINOMIAL | Operation.COMBINATIONS | Operation.PERMUTATIONS:
                return self._combinatorics_steps(query, backend_value)
            case _:
                return ()

    def _combinatorics_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        if len(query.arguments) != 2 or not isinstance(backend_value, sp.Basic):
            return ()
        from stepsolver.derivation.combinatorics import derive_combinatorics_expression_steps

        call_ast = FunctionCall(
            name=Identifier(query.operation.value),
            arguments=query.arguments,
        )
        result_ast = self._converter.from_sympy(backend_value)
        return derive_combinatorics_expression_steps(call_ast, result_ast)

    def detailed_algebra_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Describe elementary algebra using the learner's original expression."""
        if len(query.arguments) not in {1, 2} or not isinstance(backend_value, sp.Basic):
            return ()
        original = query.arguments[0]
        if isinstance(original, Relation):
            return self._relation_algebra_steps(original, backend_value)
        if not is_algebra_scalar(original):
            return self._non_scalar_algebra_steps(
                query.operation,
                original,
                backend_value,
                domain=query.domain,
            )
        complex_syms = query.domain is SolutionDomain.COMPLEX
        backend_expression = self._converter.to_sympy(original, complex_symbols=complex_syms)
        if query.operation is Operation.SIMPLIFY:
            special = self._simplify_scalar_special_steps(
                original,
                backend_expression,
                backend_value,
                domain=query.domain,
            )
            if special:
                return special
        if not expressions_equivalent(backend_expression, backend_value):
            return ()
        description = describe_algebra_step(
            query.operation,
            original,
            backend_expression,
            backend_value,
        )
        constraints = (
            self._original_domain_constraints(original)
            if description.rule in {"Cancel common factors", "Decompose into partial fractions"}
            else ()
        )
        return (
            SolutionStep(
                rule=description.rule,
                before=original,
                after=self._converter.step_expression(backend_value),
                explanation=description.explanation,
                verification=Verification(
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail=(
                        "The expressions agree wherever the original denominators are nonzero."
                        if constraints
                        else "Simplifying the difference between both expressions gives zero."
                    ),
                ),
                introduced_constraints=constraints,
            ),
        )

    def _ast_special_tags(self, node: Expression) -> set[str]:
        tags: set[str] = set()
        stack: list[Expression] = [node]
        while stack:
            cur = stack.pop()
            if isinstance(cur, FunctionCall):
                tags.add(f"fn:{cur.name}")
                stack.extend(cur.arguments)
            elif isinstance(cur, BinaryExpression):
                if cur.operator is BinaryOperator.POWER:
                    tags.add("pow")
                stack.append(cur.left)
                stack.append(cur.right)
            elif isinstance(cur, Symbol):
                if str(cur.name) in {"i", "I"}:
                    tags.add("imag")
            elif isinstance(cur, UnaryExpression):
                if str(cur.operator) == "UnaryOperator.FACTORIAL":
                    tags.add("fact")
                stack.append(cur.operand)
            elif isinstance(cur, Relation):
                stack.append(cur.left)
                stack.append(cur.right)
            elif isinstance(cur, SequenceExpression):
                stack.extend(cur.items)
        return tags

    def _simplify_scalar_special_steps(
        self,
        original: Expression,
        backend_expression: sp.Basic,
        backend_value: sp.Basic,
        *,
        domain: SolutionDomain | None = None,
    ) -> tuple[SolutionStep, ...]:
        tags = self._ast_special_tags(original)
        if backend_expression.has(sp.factorial, sp.gamma, sp.binomial, sp.ff) or (
            "fact" in tags
            or any(
                f"fn:{n}" in tags
                for n in (
                    "factorial",
                    "gamma",
                    "binomial",
                    "combinations",
                    "nCr",
                    "ncr",
                    "choose",
                    "permutations",
                    "nPr",
                    "npr",
                )
            )
        ):
            from stepsolver.derivation.combinatorics import derive_combinatorics_expression_steps

            comb_steps = derive_combinatorics_expression_steps(
                original, self._converter.from_sympy(backend_value)
            )
            if comb_steps:
                return comb_steps
        if backend_expression.has(sp.sign, sp.Abs) or any(
            f"fn:{n}" in tags for n in ("sign", "sgn", "abs", "Abs")
        ):
            from stepsolver.derivation.sign import derive_sign_or_abs_simplify_steps

            sign_steps = derive_sign_or_abs_simplify_steps(
                original,
                backend_expression,
                backend_value,
                self._converter.from_sympy(backend_value),
                domain=domain,
                converter=self._converter,
            )
            if sign_steps:
                return sign_steps
        if backend_expression.has(sp.I, sp.conjugate, sp.re, sp.im, sp.arg) or (
            "imag" in tags
            or any(
                f"fn:{n}" in tags for n in ("conjugate", "conj", "re", "real", "im", "imag", "arg")
            )
        ):
            from stepsolver.derivation.complex_parts import derive_complex_parts_simplify_steps

            complex_steps = derive_complex_parts_simplify_steps(
                original,
                backend_expression,
                self._converter.from_sympy(backend_value),
                domain=domain,
                converter=self._converter,
            )
            if complex_steps:
                return complex_steps
        if not backend_expression.free_symbols and (
            backend_expression.has(
                sp.Pow,
                sp.sin,
                sp.cos,
                sp.tan,
                sp.sec,
                sp.csc,
                sp.cot,
                sp.asin,
                sp.acos,
                sp.atan,
                sp.asec,
                sp.acsc,
                sp.acot,
                sp.sinh,
                sp.cosh,
                sp.tanh,
                sp.sech,
                sp.csch,
                sp.coth,
                sp.asinh,
                sp.acosh,
                sp.atanh,
                sp.acoth,
                sp.asech,
                sp.acsch,
            )
            or "pow" in tags
            or any(
                f"fn:{n}" in tags
                for n in (
                    "sqrt",
                    "root",
                    "sin",
                    "cos",
                    "tan",
                    "sec",
                    "csc",
                    "cot",
                    "asin",
                    "acos",
                    "atan",
                    "asec",
                    "acsc",
                    "acot",
                    "arcsin",
                    "arccos",
                    "arctan",
                    "arcsec",
                    "arccsc",
                    "arccot",
                    "sinh",
                    "cosh",
                    "tanh",
                    "sech",
                    "csch",
                    "coth",
                    "asinh",
                    "acosh",
                    "atanh",
                    "acoth",
                    "asech",
                    "acsch",
                    "arcsinh",
                    "arccosh",
                    "arctanh",
                    "arccoth",
                    "arcsech",
                    "arccsch",
                )
            )
        ):
            from stepsolver.derivation.exact_constants import derive_exact_constant_steps

            exact_const_steps = derive_exact_constant_steps(
                original,
                backend_expression,
                backend_value,
                self._converter.from_sympy(backend_value),
                converter=self._converter,
            )
            if exact_const_steps:
                return exact_const_steps
        if backend_expression.has(sp.Pow):
            from stepsolver.derivation.radicals import derive_radical_denesting

            denesting = derive_radical_denesting(backend_expression, backend_value)
            if denesting:
                return tuple(self._renderer.solution_step(item) for item in denesting)
        from stepsolver.derivation.trig_identities import derive_trig_and_identity_steps

        identity_steps = derive_trig_and_identity_steps(
            original,
            backend_expression,
            backend_value,
            self._converter.from_sympy(backend_value),
            domain=domain,
            converter=self._converter,
        )
        if identity_steps:
            return identity_steps
        return ()

    def _non_scalar_algebra_steps(
        self,
        operation: Operation,
        original: Expression,
        backend_value: sp.Basic,
        *,
        domain: SolutionDomain | None = None,
    ) -> tuple[SolutionStep, ...]:
        if operation is Operation.SIMPLIFY:
            from stepsolver.derivation.combinatorics import derive_combinatorics_expression_steps
            from stepsolver.derivation.complex_parts import derive_complex_parts_simplify_steps

            comb = derive_combinatorics_expression_steps(
                original, self._converter.from_sympy(backend_value)
            )
            if comb:
                return comb
            return derive_complex_parts_simplify_steps(
                original,
                self._converter.to_sympy(
                    original, complex_symbols=(domain is SolutionDomain.COMPLEX)
                ),
                self._converter.from_sympy(backend_value),
                domain=domain,
                converter=self._converter,
            )
        return ()

    def _relation_algebra_steps(
        self,
        original: Relation,
        backend_value: sp.Basic,
    ) -> tuple[SolutionStep, ...]:
        backend_expression = self._converter.to_sympy(original)
        if sp.simplify(backend_expression) != sp.simplify(backend_value):
            return ()
        return (
            SolutionStep(
                rule="Evaluate relation",
                before=original,
                after=self._converter.step_expression(backend_value),
                explanation=("Simplify both sides of the relation and evaluate whether it holds."),
                verification=Verification(
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail=(
                        "Simplifying the relation produces an equivalent relation or truth value."
                    ),
                ),
            ),
        )

    def singular_inverse_steps(self, query: Query) -> tuple[SolutionStep, ...]:
        """Return explanatory steps for a square matrix with zero determinant."""
        return self._matrix_steps.singular_inverse_steps(query)

    def integration_domain_constraints(
        self,
        integrand: Expression,
    ) -> tuple[StepConstraint, ...]:
        """Report real exclusions that keep the integrand's original denominators nonzero."""
        if not is_algebra_scalar(integrand):
            return ()
        return self._original_domain_constraints(integrand)

    def _original_domain_constraints(
        self,
        expression: Expression,
    ) -> tuple[StepConstraint, ...]:
        """Report real exclusions derived from the original denominators."""
        restrictions: list[Expression] = []
        for denominator in symbolic_denominators(expression):
            for restriction in self._denominator_restrictions(denominator):
                if restriction not in restrictions:
                    restrictions.append(restriction)
        return tuple(
            StepConstraint(
                explanation="An original denominator cannot equal zero.",
                expression=restriction,
            )
            for restriction in restrictions
        )

    def _denominator_restrictions(self, denominator: Expression) -> tuple[Expression, ...]:
        """Return real-valued exclusions for one denominator factor."""
        backend = self._converter.to_sympy(denominator)
        symbols = tuple(backend.free_symbols)
        if len(symbols) == 1:
            variable = symbols[0]
            if backend.is_polynomial(variable):
                try:
                    roots = sp.real_roots(backend)
                except (NotImplementedError, sp.PolynomialError, TypeError, ValueError):
                    roots = None
                if roots is not None:
                    real_roots = sorted(set(roots), key=str)
                    if not real_roots:
                        return ()
                    variable_expression = self._converter.from_sympy(variable)
                    return tuple(
                        Relation(
                            operator=RelationOperator.NOT_EQUAL,
                            left=variable_expression,
                            right=self._converter.from_sympy(root),
                        )
                        for root in real_roots
                    )
        return (
            Relation(
                operator=RelationOperator.NOT_EQUAL,
                left=denominator,
                right=Number(value=Fraction(0)),
            ),
        )

    def detailed_sum_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Build human-readable steps for common finite and infinite sums."""
        if len(query.arguments) != 4 or not isinstance(backend_value, sp.Basic):
            return ()
        expression_node, variable_node, lower_node, upper_node = query.arguments
        if not isinstance(variable_node, Symbol):
            return ()
        from stepsolver.derivation.combinatorics import derive_binomial_sum_steps
        from stepsolver.derivation.sums import derive_sum

        expression = self._converter.to_sympy(expression_node)
        variable = self._converter.to_sympy(variable_node)
        lower = self._converter.to_sympy(lower_node)
        upper = self._converter.to_sympy(upper_node)
        if not isinstance(variable, sp.Symbol):
            return ()
        try:
            derivation = derive_sum(expression, variable, lower, upper, backend_value)
        except (sp.PolynomialError, TypeError, ValueError):
            derivation = ()
        if derivation:
            return tuple(self._renderer.solution_step(item) for item in derivation)
        return derive_binomial_sum_steps(
            expression_node,
            variable_ast=variable_node,
            lower_ast=lower_node,
            upper_ast=upper_node,
            expression_sym=expression,
            variable_sym=variable,
            lower_sym=lower,
            upper_sym=upper,
            result_ast=self._converter.from_sympy(backend_value),
        )

    def detailed_product_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Build human-readable steps for finite and symbolic indexed products."""
        if len(query.arguments) != 4 or not isinstance(backend_value, sp.Basic):
            return ()
        expression_node, variable_node, lower_node, upper_node = query.arguments
        if not isinstance(variable_node, Symbol):
            return ()
        from stepsolver.derivation.products import derive_product

        expression = self._converter.to_sympy(expression_node)
        variable = self._converter.to_sympy(variable_node)
        lower = self._converter.to_sympy(lower_node)
        upper = self._converter.to_sympy(upper_node)
        if not isinstance(variable, sp.Symbol):
            return ()
        try:
            derivation = derive_product(expression, variable, lower, upper, backend_value)
        except (sp.PolynomialError, TypeError, ValueError):
            derivation = ()
        return tuple(self._renderer.solution_step(item) for item in derivation)

    def detailed_limit_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Build detailed steps for a limit query when a strategy matches."""
        if len(query.arguments) not in {3, 4} or not isinstance(backend_value, sp.Basic):
            return ()
        expression_node, variable_node, point_node = query.arguments[:3]
        if not isinstance(variable_node, Symbol):
            return ()
        from stepsolver.derivation.limits import derive_limit

        expression = self._converter.to_sympy(expression_node)
        variable = self._converter.to_sympy(variable_node)
        point = self._converter.to_sympy(point_node)
        if not isinstance(variable, sp.Symbol):
            return ()
        direction: str | None = None
        if len(query.arguments) == 4 and isinstance(query.arguments[3], Symbol):
            direction = {"left": "-", "right": "+"}.get(query.arguments[3].name)
        try:
            derivation = derive_limit(
                expression,
                variable,
                point,
                direction,
                backend_value,
            )
        except (sp.PolynomialError, TypeError, ValueError):
            return ()
        return tuple(self._renderer.solution_step(item) for item in derivation)

    def detailed_series_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Build Taylor or Maclaurin steps from derivative values at the center."""
        if len(query.arguments) != 4 or not isinstance(backend_value, sp.Basic):
            return ()
        expression_node, variable_node, point_node, order_node = query.arguments
        if not isinstance(variable_node, Symbol):
            return ()
        from stepsolver.derivation.series import derive_series

        expression = self._converter.to_sympy(expression_node)
        variable = self._converter.to_sympy(variable_node)
        point = self._converter.to_sympy(point_node)
        order = self._converter.to_sympy(order_node)
        if not isinstance(variable, sp.Symbol) or not isinstance(order, sp.Integer):
            return ()
        try:
            derivation = derive_series(expression, variable, point, int(order), backend_value)
        except (sp.PolynomialError, TypeError, ValueError):
            return ()
        return tuple(self._renderer.solution_step(item) for item in derivation)

    def detailed_equation_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Build detailed steps for a polynomial equation when possible."""
        if len(query.arguments) != 2:
            return ()
        equation_expression, variable_expression = query.arguments
        if isinstance(equation_expression, SequenceExpression) and isinstance(
            variable_expression, SequenceExpression
        ):
            return self.detailed_system_steps(
                equation_expression,
                variable_expression,
                backend_value,
            )
        if not isinstance(equation_expression, Relation) or not isinstance(
            variable_expression,
            Symbol,
        ):
            return ()
        complex_syms = query.domain is SolutionDomain.COMPLEX
        equation = self._converter.to_sympy(equation_expression, complex_symbols=complex_syms)
        variable = self._converter.to_sympy(variable_expression, complex_symbols=complex_syms)
        if not isinstance(equation, sp.Equality) or not isinstance(variable, sp.Symbol):
            return ()
        roots = self.solution_roots(backend_value, variable)
        if equation.has(sp.sign):
            sign_eq_steps = self._detailed_sign_equation_steps(
                equation, variable, roots, equation_expression, variable_expression
            )
            if sign_eq_steps:
                return sign_eq_steps
        try:
            derivation = self._equation_derivation(
                equation,
                variable,
                roots,
                equation_expression,
                real_only=query.domain is SolutionDomain.REAL,
            )
        except (sp.PolynomialError, TypeError, ValueError):
            derivation = ()
        return tuple(self._renderer.solution_step(item) for item in derivation)

    def _detailed_sign_equation_steps(
        self,
        equation: sp.Equality,
        variable: sp.Symbol,
        roots: tuple[sp.Basic, ...],
        equation_expression: Relation,
        variable_expression: Symbol,
    ) -> tuple[SolutionStep, ...]:
        from stepsolver.derivation.sign import derive_sign_case_split_steps

        root_seq = (
            SequenceExpression(
                items=tuple(
                    Relation(
                        operator=RelationOperator.EQUAL,
                        left=variable_expression,
                        right=self._converter.from_sympy(root),
                    )
                    for root in roots
                )
            )
            if roots
            else self._converter.from_sympy(sp.Integer(0))
        )
        return derive_sign_case_split_steps(
            equation,
            variable,
            converter=self._converter,
            is_equation=True,
            source_before=equation_expression,
            result_ast=root_seq,
        )

    def _equation_derivation(
        self,
        equation: sp.Equality,
        variable: sp.Symbol,
        roots: tuple[sp.Basic, ...],
        equation_expression: Relation,
        *,
        real_only: bool = False,
    ) -> tuple[BackendDerivationStep, ...]:
        """Choose the most specific equation derivation before the polynomial fallback."""
        from stepsolver.derivation.equations import derive_polynomial_equation
        from stepsolver.derivation.equations_absolute import derive_absolute_value_equation
        from stepsolver.derivation.equations_exponential_logarithmic import (
            derive_exponential_logarithmic_equation,
        )
        from stepsolver.derivation.equations_radical import derive_radical_equation
        from stepsolver.derivation.transcendental_equations import derive_transcendental_equation

        derivation = derive_transcendental_equation(equation, variable, roots)
        if derivation:
            return derivation
        derivation = derive_radical_equation(equation, variable, roots)
        if derivation:
            return derivation
        derivation = derive_absolute_value_equation(equation, variable, roots)
        if derivation:
            return derivation
        derivation = derive_exponential_logarithmic_equation(equation, variable, roots)
        if derivation:
            return derivation
        denominators = tuple(
            self._converter.to_sympy(item) for item in domain_denominators(equation_expression)
        )
        return derive_polynomial_equation(
            equation,
            variable,
            roots,
            denominators,
            real_only=real_only,
        )

    def detailed_system_steps(
        self,
        equations: SequenceExpression,
        variables: SequenceExpression,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Build elimination and back-substitution steps for a linear system."""
        if len(equations.items) < 2 or len(variables.items) < 2:
            return ()
        if not all(isinstance(item, Relation) for item in equations.items) or not all(
            isinstance(item, Symbol) for item in variables.items
        ):
            return ()
        system_equations = tuple(self._converter.to_sympy(item) for item in equations.items)
        system_variables = tuple(self._converter.to_sympy(item) for item in variables.items)
        if not all(isinstance(item, sp.Equality) for item in system_equations):
            return ()
        if not all(isinstance(item, sp.Symbol) for item in system_variables):
            return ()
        from stepsolver.derivation.systems import (
            derive_linear_system,
            derive_nonlinear_two_by_two_system,
        )

        derivation = derive_linear_system(
            cast("tuple[sp.Equality, ...]", system_equations),
            cast("tuple[sp.Symbol, ...]", system_variables),
            backend_value,
        )
        if not derivation and len(system_equations) == 2 and len(system_variables) == 2:
            derivation = derive_nonlinear_two_by_two_system(
                cast("tuple[sp.Equality, sp.Equality]", system_equations),
                cast("tuple[sp.Symbol, sp.Symbol]", system_variables),
                backend_value,
            )
        return tuple(self._renderer.solution_step(item) for item in derivation)

    def detailed_derivative_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Build detailed steps for a supported derivative rule."""
        if len(query.arguments) not in {
            _MIN_DERIVATIVE_ARGUMENTS,
            _MAX_DERIVATIVE_ARGUMENTS,
        } or not isinstance(backend_value, sp.Basic):
            return ()
        expression_node, variable_node = query.arguments[:2]
        if not isinstance(variable_node, Symbol):
            return ()
        expression = self._converter.to_sympy(expression_node)
        variable = self._converter.to_sympy(variable_node)
        order = _derivative_order(query)
        if not isinstance(variable, sp.Symbol) or order is None:
            return ()
        if expression.has(sp.sign) and order == 1:
            from stepsolver.derivation.sign import derive_sign_derivative_steps

            sign_deriv = derive_sign_derivative_steps(
                expression, variable, backend_value, converter=self._converter
            )
            if sign_deriv:
                return sign_deriv
        from stepsolver.derivation.derivatives import derive_derivative

        try:
            derivation: tuple[BackendDerivationStep, ...] = ()
            current = expression
            for _index in range(order):
                differentiated = sp.diff(current, variable)
                derivation = (*derivation, *derive_derivative(current, variable, differentiated))
                current = differentiated
        except (sp.PolynomialError, TypeError, ValueError):
            derivation = ()
            current = backend_value + sp.Integer(1)
        if not expressions_equivalent(current, backend_value, variable=variable):
            derivation = ()
        return tuple(self._renderer.solution_step(item) for item in derivation)

    def detailed_integral_steps(
        self,
        query: Query,
        backend_value: object,
    ) -> tuple[SolutionStep, ...]:
        """Build detailed steps for a supported integral strategy."""
        if len(query.arguments) not in {2, 4} or not isinstance(backend_value, sp.Basic):
            return ()
        integrand_expression, variable_expression = query.arguments[:2]
        if not isinstance(variable_expression, Symbol):
            return ()
        integrand = self._converter.to_sympy(integrand_expression)
        variable = self._converter.to_sympy(variable_expression)
        if not isinstance(variable, sp.Symbol):
            return ()
        if len(query.arguments) == 2:
            return self._indefinite_integral_steps(integrand, variable, backend_value)
        lower = self._converter.to_sympy(query.arguments[2])
        upper = self._converter.to_sympy(query.arguments[3])
        return self._definite_integral_steps(integrand, variable, lower, upper, backend_value)

    def _indefinite_integral_steps(
        self,
        integrand: sp.Basic,
        variable: sp.Symbol,
        backend_value: sp.Basic,
    ) -> tuple[SolutionStep, ...]:
        if integrand.has(sp.sign):
            from stepsolver.derivation.sign import derive_sign_integral_steps

            sign_steps = derive_sign_integral_steps(
                integrand, variable, backend_value, converter=self._converter
            )
            if sign_steps:
                return sign_steps
        try:
            derivation = _derive_indefinite_integral(integrand, variable, backend_value)
        except (sp.PolynomialError, TypeError, ValueError):
            derivation = ()
        if derivation:
            return tuple(self._renderer.solution_step(item) for item in derivation)
        from stepsolver.derivation.integrals_table_and_quadratic import (
            derive_table_or_quadratic_integral_steps,
        )

        return derive_table_or_quadratic_integral_steps(
            integrand, variable, backend_value, converter=self._converter
        )

    def _definite_integral_steps(
        self,
        integrand: sp.Basic,
        variable: sp.Symbol,
        lower: sp.Basic,
        upper: sp.Basic,
        backend_value: sp.Basic,
    ) -> tuple[SolutionStep, ...]:
        if integrand.has(sp.sign, sp.Abs):
            from stepsolver.derivation.sign import derive_sign_definite_integral_steps

            split_steps = derive_sign_definite_integral_steps(
                integrand, variable, lower, upper, backend_value, converter=self._converter
            )
            if split_steps:
                return split_steps
        try:
            derivation = _derive_definite_integral(integrand, variable, lower, upper, backend_value)
        except (sp.PolynomialError, TypeError, ValueError):
            return ()
        return tuple(self._renderer.solution_step(item) for item in derivation)

    @staticmethod
    def solution_roots(
        backend_value: object,
        variable: sp.Symbol,
    ) -> tuple[sp.Basic, ...]:
        """Extract one target symbol's roots from SymPy solution mappings."""
        if not is_object_sequence(backend_value):
            return ()
        roots: list[sp.Basic] = []
        for solution in backend_value:
            if not is_object_mapping(solution):
                return ()
            root = solution.get(variable)
            if not isinstance(root, sp.Basic):
                return ()
            roots.append(root)
        return tuple(roots)
