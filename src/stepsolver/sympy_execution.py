"""Dispatch StepSolver operations to SymPy."""

from collections.abc import Callable, Sequence
from fractions import Fraction
from typing import cast

import sympy as sp

from stepsolver.ast import (
    Operation,
    Query,
    SolutionDomain,
    Symbol,
)
from stepsolver.complex_rules import check_holomorphic_derivative, normalize_complex_expression
from stepsolver.errors import BackendError, QueryError
from stepsolver.exact_constants import normalize_exact_constants
from stepsolver.integrals_table import (
    exponential_hyperbolic_fallback,
    match_quadratic_cts_integral,
    match_table_integral,
)
from stepsolver.ode_classifier import solve_ode_fast
from stepsolver.perf import check_time_budget, staged_simplify
from stepsolver.sign_rules import (
    definite_integral_with_sign,
    differentiate_with_sign,
    integrate_with_sign,
    simplify_sign_expression,
    solve_with_sign,
)
from stepsolver.sympy_conversion import SympyConverter
from stepsolver.sympy_integrals import (
    match_inverse_secant_integral,
    match_partial_fraction_antiderivative,
    match_reciprocal_linear_integral,
    match_sine_square_root_integral,
)
from stepsolver.sympy_series import match_alternating_p_series, match_harmonic_sine_series
from stepsolver.sympy_support import (
    differentiates_on_real_intervals,
    expect_arity,
    expect_integer,
    expect_symbol,
    is_object_mapping,
    is_object_sequence,
    is_real_expression,
)

_SQRTDENEST = cast(
    "Callable[[sp.Basic], sp.Basic]",
    getattr(sp, "sqrtdenest"),  # ruff: ignore[get-attr-with-constant] - not in SymPy's public stubs
)

# Exact quintics are already slow but tractable; above this the backend may
# spend minutes in complex-root isolation for no additional teaching value.
_MAX_EXACT_POLYNOMIAL_DEGREE = 6
_MAX_FAST_FINITE_TERMS = 10_000


def _denest_numeric_radical(expression: sp.Basic) -> sp.Basic | None:
    """Return a denested value for a numeric square root, when it is safe."""
    if expression.free_symbols or expression.func is not sp.Pow or len(expression.args) != 2:
        return None
    radicand, exponent = expression.args
    if exponent != sp.Rational(1, 2):
        return None
    try:
        denested = _SQRTDENEST(expression)
    except (NotImplementedError, TypeError, ValueError):
        return None
    if denested == expression or denested.free_symbols:
        return None
    if sp.simplify(sp.Pow(denested, 2) - radicand) != sp.Integer(0):
        return None
    if denested.is_positive is not True:
        return None
    return denested


def simplify_expression(
    expression: sp.Basic,
    *,
    domain: SolutionDomain | None = None,
) -> sp.Basic:
    """Public wrapper around _simplify_expression for derivation modules."""
    return _simplify_expression(expression, domain=domain)


def _simplify_expression(
    expression: sp.Basic,
    *,
    domain: SolutionDomain | None = None,
) -> sp.Basic:
    """Simplify rational, radical, and sign expressions without expanding polynomials."""
    check_time_budget()
    if expression.has(sp.sign):
        expression = simplify_sign_expression(expression, domain=domain)
        if not expression.has(sp.sign, sp.I, sp.conjugate, sp.re, sp.im, sp.arg):
            normalized = normalize_exact_constants(expression)
            if normalized == expression and isinstance(normalized, sp.Expr):
                return staged_simplify(normalized, domain=domain)
            return normalized
        if not expression.has(sp.I, sp.conjugate, sp.re, sp.im, sp.arg):
            return expression
    if expression.has(sp.I, sp.conjugate, sp.re, sp.im, sp.arg):
        return normalize_complex_expression(expression, domain=domain)
    if isinstance(expression, sp.Expr):
        if (
            expression.free_symbols
            and expression.is_rational_function()
            and sp.denom(sp.together(expression)) != sp.Integer(1)
        ):
            return sp.cancel(expression)
        denested = _denest_numeric_radical(expression)
        if denested is not None:
            return denested
    normalized = normalize_exact_constants(expression)
    if normalized != expression:
        return normalized
    return staged_simplify(expression, domain=domain)


def _linear_argument_slope(argument: sp.Basic, variable: sp.Symbol) -> sp.Basic | None:
    """Return the constant slope of an argument that is linear in ``variable``."""
    if argument == variable:
        return sp.Integer(1)
    if not argument.has(variable):
        return None
    try:
        polynomial = sp.Poly(argument, variable)
    except (sp.PolynomialError, TypeError, ValueError):
        return None
    if polynomial.degree() != 1:
        return None
    slope = polynomial.coeff_monomial(variable)
    if slope.has(variable) or slope == sp.Integer(0):
        return None
    return slope


def _fast_basic_antiderivative(
    expression: sp.Basic,
    variable: sp.Symbol,
) -> sp.Basic | None:
    """Recognize a direct antiderivative without a symbolic integration search."""
    if expression.func in {sp.sin, sp.cos, sp.exp, sp.sinh, sp.cosh, sp.tan}:
        argument = expression.args[0] if len(expression.args) == 1 else None
        if isinstance(argument, sp.Basic):
            slope = _linear_argument_slope(argument, variable)
            if slope is not None:
                if expression.func is sp.sin:
                    return -sp.cos(argument) / slope
                if expression.func is sp.cos:
                    return sp.sin(argument) / slope
                if expression.func is sp.exp:
                    return sp.exp(argument) / slope
                if expression.func is sp.sinh:
                    return sp.cosh(argument) / slope
                if expression.func is sp.cosh:
                    return sp.sinh(argument) / slope
                if expression.func is sp.tan:
                    return -sp.log(sp.cos(argument)) / slope
    if expression.func is sp.Pow:
        arguments = list(expression.args)
        if len(arguments) == 2:
            base = arguments[0]
            exponent = arguments[1]
            slope = _linear_argument_slope(base, variable)
            if slope is not None and not exponent.has(variable) and exponent != sp.Integer(-1):
                return base ** (exponent + 1) / ((exponent + 1) * slope)
    return None


def _fast_antiderivative(
    integrand: sp.Basic,
    variable: sp.Symbol,
) -> sp.Basic | None:
    """Return a direct polynomial or elementary antiderivative when obvious."""
    if integrand.is_polynomial(variable):
        polynomial = sp.Poly(integrand, variable)
        terms: list[sp.Basic] = []
        for monomial, coefficient in polynomial.terms():
            exponent = monomial[0]
            terms.append(coefficient * variable ** (exponent + 1) / (exponent + 1))
        return sp.Add(*terms)
    coefficient, variable_part = integrand.as_independent(variable, as_Add=False)
    if coefficient.has(variable):
        return None
    direct = _fast_basic_antiderivative(variable_part, variable)
    if direct is None:
        return None
    return coefficient * direct


def _is_trigonometric_square(
    integrand: sp.Basic,
    variable: sp.Symbol,
) -> str | None:
    """Classify a sine or cosine square without simplifying unrelated expressions."""
    sine_square = sp.sin(variable) ** 2
    cosine_square = sp.cos(variable) ** 2
    if integrand == sine_square:
        return "sine"
    if integrand == cosine_square:
        return "cosine"
    # Equivalent forms such as 1 - cos(x)^2 are less common.  Only pay for
    # simplification when the expression can plausibly be such an identity.
    if integrand.func is not sp.Add and integrand.func is not sp.Pow:
        return None
    if integrand.has(sp.sin) and sp.simplify(integrand - sine_square) == sp.Integer(0):
        return "sine"
    if integrand.has(sp.cos) and sp.simplify(integrand - cosine_square) == sp.Integer(0):
        return "cosine"
    return None


def _evaluate_indefinite_integral(
    integrand: sp.Basic,
    variable: sp.Basic,
) -> sp.Basic:
    integration_constant = sp.Symbol("C")
    if isinstance(variable, sp.Symbol):
        if integrand.has(sp.sign):
            sign_anti = integrate_with_sign(integrand, variable)
            if sign_anti is not None:
                return sp.Add(sign_anti, integration_constant, evaluate=False)
        reciprocal_linear = match_reciprocal_linear_integral(integrand, variable)
        if reciprocal_linear is not None:
            return reciprocal_linear.result
        inverse_secant = match_inverse_secant_integral(integrand, variable)
        if inverse_secant is not None:
            return inverse_secant.result
        fast = _fast_antiderivative(integrand, variable)
        if fast is not None:
            return sp.Add(fast, integration_constant, evaluate=False)
        table_match = match_table_integral(integrand, variable)
        if table_match is not None:
            return table_match.result
        quadratic_match = match_quadratic_cts_integral(integrand, variable)
        if quadratic_match is not None:
            return quadratic_match.result
        if integrand.is_rational_function(variable):
            partial_fraction = match_partial_fraction_antiderivative(integrand, variable)
            if partial_fraction is not None and differentiates_on_real_intervals(
                partial_fraction.result,
                integrand,
                variable,
            ):
                return partial_fraction.result
    antiderivative = sp.integrate(integrand, variable)
    if isinstance(variable, sp.Symbol) and antiderivative.has(sp.RootSum, sp.Dummy):
        num_it, den_it = sp.fraction(sp.cancel(integrand))
        squared_inner = sp.simplify(den_it - 1)
        inner_u: sp.Basic | None = None
        factored_sq = sp.factor(squared_inner)
        if factored_sq.func is sp.exp and len(factored_sq.args) == 1:
            inner_u = sp.exp(factored_sq.args[0] / 2)
        elif (
            factored_sq.is_Pow
            and len(factored_sq.args) == 2
            and factored_sq.args[1].is_integer
            and (factored_sq.args[1] / 2).is_integer
        ):
            inner_u = factored_sq.args[0] ** (factored_sq.args[1] / 2)
        if inner_u is not None and sp.simplify(inner_u**2 - squared_inner) == sp.Integer(0):
            inner_deriv = sp.diff(inner_u, variable)
            if inner_deriv != sp.Integer(0):
                coeff_u = sp.simplify(num_it / inner_deriv)
                if not coeff_u.has(variable):
                    return sp.Add(coeff_u * sp.atan(inner_u), integration_constant, evaluate=False)
    if (
        isinstance(variable, sp.Symbol)
        and antiderivative.has(sp.Integral)
        and integrand.has(sp.sinh, sp.cosh, sp.tanh, sp.sech, sp.csch, sp.coth)
    ):
        exp_anti = exponential_hyperbolic_fallback(integrand, variable)
        if exp_anti is not None:
            return sp.Add(exp_anti, integration_constant, evaluate=False)
    if isinstance(variable, sp.Symbol):
        trigonometric_square = _is_trigonometric_square(integrand, variable)
        if trigonometric_square == "sine":
            return sp.Add(
                variable / 2,
                -sp.sin(2 * variable) / 4,
                integration_constant,
                evaluate=False,
            )
        if trigonometric_square == "cosine":
            return sp.Add(
                variable / 2,
                sp.sin(2 * variable) / 4,
                integration_constant,
                evaluate=False,
            )
        if integrand.is_rational_function(variable) and antiderivative.has(sp.log):
            partial_fraction = match_partial_fraction_antiderivative(integrand, variable)
            if partial_fraction is not None and differentiates_on_real_intervals(
                partial_fraction.result,
                integrand,
                variable,
            ):
                return partial_fraction.result
        if integrand.is_rational_function(variable) and not antiderivative.has(sp.log):
            decomposition = sp.apart(integrand, variable)
            terms = tuple(decomposition.as_ordered_terms())
            if str(decomposition) != str(integrand) and len(terms) > 1:
                return sp.Add(
                    *(sp.integrate(term, variable) for term in terms),
                    integration_constant,
                    evaluate=False,
                )
    return antiderivative + integration_constant


def _single_polynomial_target(
    equations: sp.Basic | Sequence[sp.Basic],
    symbols: tuple[sp.Basic, ...],
) -> tuple[sp.Equality, sp.Symbol] | None:
    """Return a lone equation that is polynomial in its only unknown, if it is one."""
    if len(symbols) != 1 or not isinstance(equations, sp.Equality):
        return None
    variable = symbols[0]
    if not isinstance(variable, sp.Symbol):
        return None
    difference = equations.lhs - equations.rhs
    if difference.free_symbols != {variable} or not difference.is_polynomial(variable):
        return None
    return equations, variable


def _solve_polynomial_over_complex_numbers(
    equation: sp.Equality,
    variable: sp.Symbol,
) -> list[dict[sp.Basic, sp.Basic]]:
    """Solve without the real-only assumption, then restore the caller's symbol."""
    complex_variable = sp.Symbol(variable.name)
    raw_solutions = sp.solve(
        equation.xreplace({variable: complex_variable}), complex_variable, dict=True
    )
    if not is_object_sequence(raw_solutions):
        return []
    solutions: list[dict[sp.Basic, sp.Basic]] = []
    for solution in raw_solutions:
        if not is_object_mapping(solution):
            return []
        root = solution.get(complex_variable)
        if not isinstance(root, sp.Basic):
            return []
        solutions.append({variable: root})
    return solutions


def _solution_is_real(solution: object) -> bool:
    """Return whether every value in a solved mapping is real-valued."""
    if not is_object_mapping(solution):
        return False
    return all(
        not isinstance(value, sp.Basic) or is_real_expression(value) for value in solution.values()
    )


def _solve_high_degree_polynomial(
    equation: sp.Equality,
    variable: sp.Symbol,
) -> list[dict[sp.Basic, sp.Basic]] | None:
    """Solve a large polynomial by factoring, or decline it explicitly.

    SymPy's exact solver builds ``ComplexRootOf`` objects for irreducible
    factors, and forcing decimal evaluation of those objects can stall for
    high degrees. Factoring first keeps common inputs such as ``(x + 1)^60``
    fast, while a genuinely high-degree irreducible factor is reported as a
    clear backend decline instead of an open-ended computation.
    """
    complex_variable = sp.Symbol(variable.name)
    difference = (equation.lhs - equation.rhs).xreplace({variable: complex_variable})
    try:
        polynomial = sp.Poly(difference, complex_variable)
    except (sp.PolynomialError, TypeError, ValueError):
        return None
    degree = polynomial.degree()
    if degree <= _MAX_EXACT_POLYNOMIAL_DEGREE:
        return None
    try:
        _, factors = sp.factor_list(difference, complex_variable)
        factor_degrees = [
            sp.Poly(factor, complex_variable).degree() for factor, _multiplicity in factors
        ]
    except (sp.PolynomialError, TypeError, ValueError) as error:
        message = f"The polynomial could not be factored safely: {error}"
        raise BackendError(message) from error
    largest = max(factor_degrees, default=0)
    if largest > _MAX_EXACT_POLYNOMIAL_DEGREE:
        message = (
            f"The polynomial has degree {degree} with an irreducible factor of degree "
            f"{largest}. Exact root isolation at that degree can stall, so StepSolver "
            "declines this input rather than returning a partial answer."
        )
        raise BackendError(message)
    solutions: list[dict[sp.Basic, sp.Basic]] = []
    seen: set[sp.Basic] = set()
    for factor, _multiplicity in factors:
        factor_solutions = sp.solve(sp.Eq(factor, 0), complex_variable, dict=True)
        if not is_object_sequence(factor_solutions):
            return None
        for solution in factor_solutions:
            if not is_object_mapping(solution):
                return None
            root = solution.get(complex_variable)
            if not isinstance(root, sp.Basic) or root in seen:
                continue
            seen.add(root)
            solutions.append({variable: root})
    return solutions


def _solve_equations(
    equations: sp.Basic | Sequence[sp.Basic],
    symbols: tuple[sp.Basic, ...],
    domain: SolutionDomain | None = None,
) -> object:
    """Solve equations, respecting the requested ambient domain."""
    items = (equations,) if isinstance(equations, sp.Basic) else tuple(equations)
    if any(isinstance(item, sp.Rel) and not isinstance(item, sp.Equality) for item in items):
        raise QueryError("unsupported operation: _solve_equations requires equality relations only")
    if (
        len(symbols) == 1
        and isinstance(equations, sp.Equality)
        and isinstance(symbols[0], sp.Symbol)
        and equations.has(sp.sign)
    ):
        sign_sols = solve_with_sign(equations, symbols[0], is_equation=True)
        if sign_sols is not None:
            return sign_sols
    polynomial_target = _single_polynomial_target(equations, symbols)
    if polynomial_target is not None:
        factored = _solve_high_degree_polynomial(*polynomial_target)
        if factored is not None:
            if domain is SolutionDomain.REAL:
                return [solution for solution in factored if _solution_is_real(solution)]
            return factored
        solutions = _solve_polynomial_over_complex_numbers(*polynomial_target)
        if domain is SolutionDomain.REAL:
            return [solution for solution in solutions if _solution_is_real(solution)]
        return solutions
    raw_solutions = sp.solve(equations, *symbols, dict=True)
    if not is_object_sequence(raw_solutions):
        return []
    filtered: list[object] = []
    for solution in raw_solutions:
        if not is_object_mapping(solution):
            return []
        if domain is SolutionDomain.COMPLEX or _solution_is_real(solution):
            filtered.append(solution)
    return filtered


def _evaluate_definite_integral(
    integrand: sp.Basic,
    variable: sp.Basic,
    lower: sp.Basic,
    upper: sp.Basic,
) -> sp.Basic:
    """Evaluate a definite integral, including independently verified special families."""
    if isinstance(variable, sp.Symbol):
        if integrand.has(sp.sign, sp.Abs):
            split = definite_integral_with_sign(integrand, variable, lower, upper)
            if split is not None:
                return split[0]
        sine_square_root = match_sine_square_root_integral(
            integrand,
            variable,
            lower,
            upper,
        )
        if sine_square_root is not None:
            return normalize_exact_constants(sine_square_root.value)
    return normalize_exact_constants(sp.integrate(integrand, (variable, lower, upper)))


class SympyExecutor:
    """Execute validated queries without handling presentation or pedagogy."""

    def __init__(self, converter: SympyConverter) -> None:
        """Use the supplied converter for query arguments and structured values."""
        self._converter = converter

    @staticmethod
    def _eval_fraction_ast(expr: sp.Basic, var: sp.Symbol, k_val: int) -> Fraction | None:
        """Evaluate an elementary rational/power/factorial expression in pure Python Fraction."""
        if expr == var:
            return Fraction(k_val)
        if isinstance(expr, sp.Integer):
            return Fraction(int(expr))
        if isinstance(expr, sp.Rational):
            return Fraction(int(expr.p), int(expr.q))
        if expr.is_Add:
            total = Fraction(0)
            for arg in expr.args:
                v = SympyExecutor._eval_fraction_ast(arg, var, k_val)
                if v is None:
                    return None
                total += v
            return total
        if expr.is_Mul:
            prod = Fraction(1)
            for arg in expr.args:
                v = SympyExecutor._eval_fraction_ast(arg, var, k_val)
                if v is None:
                    return None
                prod *= v
            return prod
        if expr.is_Pow and len(expr.args) == 2:
            base_v = SympyExecutor._eval_fraction_ast(expr.args[0], var, k_val)
            exp_v = SympyExecutor._eval_fraction_ast(expr.args[1], var, k_val)
            if base_v is None or exp_v is None or exp_v.denominator != 1:
                return None
            exp_i = int(exp_v.numerator)
            if abs(exp_i) > 10_000:
                return None
            if base_v == 0 and exp_i < 0:
                return None
            return base_v**exp_i
        if expr.func is sp.factorial and len(expr.args) == 1:
            from math import factorial

            arg_v = SympyExecutor._eval_fraction_ast(expr.args[0], var, k_val)
            if (
                arg_v is None
                or arg_v.denominator != 1
                or arg_v.numerator < 0
                or arg_v.numerator > 200
            ):
                return None
            return Fraction(factorial(int(arg_v.numerator)))
        if expr.func is sp.binomial and len(expr.args) == 2:
            from math import comb

            n_v = SympyExecutor._eval_fraction_ast(expr.args[0], var, k_val)
            r_v = SympyExecutor._eval_fraction_ast(expr.args[1], var, k_val)
            if (
                n_v is None
                or r_v is None
                or n_v.denominator != 1
                or r_v.denominator != 1
                or n_v.numerator < 0
                or r_v.numerator < 0
            ):
                return None
            return Fraction(comb(int(n_v.numerator), int(r_v.numerator)))
        return None

    @staticmethod
    def _faulhaber_from_one(power: int, n_expr: sp.Basic) -> sp.Basic:
        """Closed form for Sum_{k=1}^{n} k^power (0 <= power <= 6)."""
        if power == 0:
            return n_expr
        if power == 1:
            return n_expr * (n_expr + 1) / 2
        if power == 2:
            return n_expr * (n_expr + 1) * (2 * n_expr + 1) / 6
        if power == 3:
            return n_expr**2 * (n_expr + 1) ** 2 / 4
        if power == 4:
            return n_expr * (n_expr + 1) * (2 * n_expr + 1) * (3 * n_expr**2 + 3 * n_expr - 1) / 30
        if power == 5:
            return n_expr**2 * (n_expr + 1) ** 2 * (2 * n_expr**2 + 2 * n_expr - 1) / 12
        return (
            n_expr
            * (n_expr + 1)
            * (2 * n_expr + 1)
            * (3 * n_expr**4 + 6 * n_expr**3 - 3 * n_expr + 1)
            / 42
        )

    @staticmethod
    def _fast_polynomial_sum(
        expression: sp.Basic,
        variable: sp.Symbol,
        lower: sp.Basic,
        upper: sp.Basic,
    ) -> sp.Basic | None:
        if upper == sp.oo or lower == -sp.oo or not isinstance(lower, sp.Integer):
            return None
        if isinstance(upper, sp.Integer) and int(upper) < int(lower):
            return None
        if not (isinstance(upper, sp.Integer) or isinstance(upper, sp.Symbol)):
            return None
        try:
            poly = sp.Poly(expression, variable)
        except (sp.PolynomialError, TypeError, ValueError):
            return None
        degree = poly.degree()
        if degree > 6:
            return None
        low_i = int(lower)
        if any(c.has(variable) for c in poly.all_coeffs()):
            return None

        total: sp.Basic = sp.Integer(0)
        for (p,), coeff in poly.terms():
            if low_i == 1:
                term_sum = SympyExecutor._faulhaber_from_one(p, upper)
            elif low_i == 0:
                base_sum = SympyExecutor._faulhaber_from_one(p, upper)
                term_sum = base_sum + 1 if p == 0 else base_sum
            elif low_i > 1:
                term_sum = SympyExecutor._faulhaber_from_one(
                    p, upper
                ) - SympyExecutor._faulhaber_from_one(p, sp.Integer(low_i - 1))
            else:
                prefix = sum((sp.Integer(k) ** p for k in range(low_i, 1)), sp.Integer(0))
                term_sum = prefix + SympyExecutor._faulhaber_from_one(p, upper)
            total = total + coeff * term_sum
        return sp.cancel(total) if not total.free_symbols else sp.factor(total)

    @staticmethod
    def _fast_geometric_sum(
        expression: sp.Basic,
        variable: sp.Symbol,
        lower: sp.Basic,
        upper: sp.Basic,
    ) -> sp.Basic | None:
        if not isinstance(lower, sp.Integer):
            return None
        coeff, var_part = expression.as_independent(variable, as_Add=False)
        if coeff.has(variable) or not var_part.is_Pow or len(var_part.args) != 2:
            return None
        base, exponent = var_part.args
        if base.has(variable):
            return None
        exp_poly = exponent.as_poly(variable)
        if exp_poly is None or exp_poly.degree() != 1:
            return None
        slope = exp_poly.coeff_monomial(variable)
        shift = exp_poly.coeff_monomial(1)
        if slope == sp.Integer(0) or slope.has(variable) or shift.has(variable):
            return None
        ratio = base if slope == sp.Integer(1) else base**slope
        first = coeff * (base**shift) * (ratio**lower)
        if ratio == sp.Integer(1):
            if upper == sp.oo:
                return None
            if isinstance(upper, (sp.Integer, sp.Symbol)):
                return first * (upper - lower + 1)
            return None
        if upper == sp.oo:
            if ratio.is_real is True and ratio.is_number:
                mag = sp.Abs(ratio)
                if sp.Lt(mag, 1) is sp.true:
                    res = first / (1 - ratio)
                    return sp.cancel(res) if res.is_rational_function() else res
            return None
        if isinstance(upper, sp.Integer):
            n_terms = int(upper) - int(lower) + 1
            if n_terms < 0:
                return None
            # Pure rational fast evaluation in Python Fraction avoids big pow expansions
            r_frac = SympyExecutor._eval_fraction_ast(ratio, variable, 0)
            f_frac = SympyExecutor._eval_fraction_ast(first, variable, 0)
            if r_frac is not None and f_frac is not None and n_terms <= 2_000:
                val = f_frac * (Fraction(1) - r_frac**n_terms) / (Fraction(1) - r_frac)
                return sp.Rational(val.numerator, val.denominator)
            return sp.cancel(first * (1 - ratio**n_terms) / (1 - ratio))
        if isinstance(upper, sp.Symbol):
            return first * (1 - ratio ** (upper - lower + 1)) / (1 - ratio)
        return None

    @staticmethod
    def _fast_telescoping_sum(
        expression: sp.Basic,
        variable: sp.Symbol,
        lower: sp.Basic,
        upper: sp.Basic,
    ) -> sp.Basic | None:
        if not isinstance(lower, sp.Integer):
            return None
        if upper != sp.oo and not isinstance(upper, (sp.Integer, sp.Symbol)):
            return None
        if isinstance(upper, sp.Integer) and int(upper) < int(lower):
            return None
        if not expression.is_rational_function(variable):
            return None
        num, den = sp.fraction(sp.together(expression))
        if num.has(variable) or not den.has(variable):
            return None
        den_poly = den.as_poly(variable)
        if den_poly is None or den_poly.degree() != 2:
            return None
        part = sp.apart(expression, variable)
        if not part.is_Add or len(part.args) != 2:
            return None
        # Match c/(v + a) - c/(v + b)
        poles: list[tuple[sp.Basic, sp.Basic]] = []
        for term in part.args:
            tn, td = sp.fraction(term)
            if tn.has(variable):
                return None
            td_poly = td.as_poly(variable)
            if td_poly is None or td_poly.degree() != 1:
                return None
            lead = td_poly.coeff_monomial(variable)
            const = td_poly.coeff_monomial(1)
            weight = tn / lead
            root_shift = const / lead  # term is weight / (variable + root_shift)
            if weight.has(variable) or root_shift.has(variable):
                return None
            poles.append((weight, root_shift))
        (w1, s1), (w2, s2) = poles
        if w1 + w2 != sp.Integer(0):
            return None
        if sp.Gt(s1, s2) is sp.true:
            w1, s1, w2, s2 = w2, s2, w1, s1
        diff = s2 - s1
        if not isinstance(diff, sp.Integer) or int(diff) <= 0:
            return None
        shift = int(diff)
        # Ensure denominator nonzero on [lower, upper]
        if isinstance(lower + s1, sp.Number) and sp.Le(lower + s1, 0) is sp.true:
            return None
        boundary_head = sum((1 / (lower + s1 + j) for j in range(shift)), sp.Integer(0))
        if upper == sp.oo:
            return sp.cancel(w1 * boundary_head)
        boundary_tail = sum((1 / (upper + 1 + s1 + j) for j in range(shift)), sp.Integer(0))
        return sp.factor(w1 * (boundary_head - boundary_tail))

    @staticmethod
    def _match_binomial_sum(
        expression: sp.Basic,
        variable: sp.Symbol,
        lower: sp.Basic,
        upper: sp.Basic,
    ) -> sp.Basic | None:
        if lower != sp.Integer(0) or upper == sp.oo or not expression.has(sp.binomial):
            return None
        # Sum_{k=0}^{n} c * binomial(n, k) = c * 2^n
        direct = expression / sp.binomial(upper, variable)
        if not direct.has(variable, sp.binomial):
            return sp.cancel(direct * sp.Integer(2) ** upper)
        # Sum_{k=0}^{n} c * (-1)^k * binomial(n, k) = 0 for n >= 1 (1 for n = 0)
        alt_basis = (-sp.Integer(1)) ** variable * sp.binomial(upper, variable)
        alt_ratio = sp.cancel(expression / alt_basis)
        if not alt_ratio.has(variable, sp.binomial):
            if upper == sp.Integer(0):
                return alt_ratio
            return sp.Integer(0) if upper.is_nonnegative is not False else None
        # Sum_{k=0}^{n} c * k * binomial(n, k) = c * n * 2^(n - 1)
        weighted = sp.cancel(expression / (variable * sp.binomial(upper, variable)))
        if not weighted.has(variable, sp.binomial):
            if upper == sp.Integer(0):
                return sp.Integer(0)
            return sp.cancel(weighted * upper * sp.Integer(2) ** (upper - 1))
        return None

    def _evaluate_sum(self, query: Query) -> sp.Basic:
        """Evaluate a sum cleanly via O(1) closed-form, Fraction, or SymPy summation."""
        expect_arity(query, 4)
        expression = self._converter.to_sympy(query.arguments[0])
        variable = self._converter.to_sympy(query.arguments[1])
        lower = self._converter.to_sympy(query.arguments[2])
        upper = self._converter.to_sympy(query.arguments[3])
        if isinstance(variable, sp.Symbol):
            binomial_sum = self._match_binomial_sum(expression, variable, lower, upper)
            if binomial_sum is not None:
                return binomial_sum
            poly_sum = self._fast_polynomial_sum(expression, variable, lower, upper)
            if poly_sum is not None:
                return poly_sum
            geo_sum = self._fast_geometric_sum(expression, variable, lower, upper)
            if geo_sum is not None:
                return geo_sum
            tele_sum = self._fast_telescoping_sum(expression, variable, lower, upper)
            if tele_sum is not None:
                return tele_sum
            harmonic_sine = match_harmonic_sine_series(
                expression,
                variable,
                lower,
                upper,
            )
            if harmonic_sine is not None:
                return normalize_exact_constants(harmonic_sine.value)
            alternating = match_alternating_p_series(expression, variable, lower, upper)
            if alternating is not None:
                return normalize_exact_constants(alternating.value)
            if (
                isinstance(lower, sp.Integer)
                and isinstance(upper, sp.Integer)
                and 0 <= int(upper) - int(lower) <= _MAX_FAST_FINITE_TERMS
                and expression.free_symbols <= {variable}
            ):
                low_i, up_i = int(lower), int(upper)
                probe = self._eval_fraction_ast(expression, variable, low_i)
                if probe is not None:
                    acc: Fraction = probe
                    ok_sum = True
                    for k_val in range(low_i + 1, up_i + 1):
                        if k_val & 0xFF == 0:
                            check_time_budget()
                        term_v = self._eval_fraction_ast(expression, variable, k_val)
                        if term_v is None:
                            ok_sum = False
                            break
                        acc += term_v
                    if ok_sum:
                        return sp.Rational(acc.numerator, acc.denominator)
        return normalize_exact_constants(sp.summation(expression, (variable, lower, upper)))

    @staticmethod
    def _fast_rational_inequality(
        inequality: sp.Basic,
        variable: sp.Symbol,
    ) -> sp.Basic | None:
        """Fast sign-chart solver for rational/polynomial univariate inequalities."""
        if not isinstance(inequality, sp.Rel) or isinstance(
            inequality, (sp.Equality, sp.Unequality)
        ):
            return None
        diff = sp.together(inequality.lhs - inequality.rhs)
        if (
            diff.free_symbols != {variable}
            or diff.has(sp.I, sp.Float, sp.Abs, sp.sign)
            or not diff.is_rational_function(variable)
        ):
            return None
        num, den = sp.fraction(diff)
        num_poly = num.as_poly(variable)
        den_poly = den.as_poly(variable)
        if num_poly is None or den_poly is None:
            return None
        if num_poly.degree() > 8 or den_poly.degree() > 8:
            return None

        def _low_deg_real_roots(expr_poly: sp.Poly) -> list[sp.Basic] | None:
            if expr_poly.degree() == 0:
                return []
            _, factors = sp.factor_list(expr_poly.as_expr(), variable)
            roots: list[sp.Basic] = []
            for fac, _ in factors:
                f_poly = fac.as_poly(variable)
                if f_poly is None or f_poly.degree() > 2:
                    return None
                for r in cast("list[sp.Basic]", sp.solve(sp.Eq(fac, 0), variable)):
                    if r.is_real is True:
                        roots.append(r)
                    elif r.is_real is not False:
                        return None
            return roots

        zeros = _low_deg_real_roots(num_poly)
        poles = _low_deg_real_roots(den_poly)
        if zeros is None or poles is None:
            return None
        pole_set = set(poles)
        unique_bounds = sorted(
            set(zeros) | pole_set,
            key=lambda v: float(str(sp.N(v, 20))),
        )
        strict = inequality.rel_op in ("<", ">")
        want_pos = inequality.rel_op in (">", ">=")
        intervals: list[sp.Basic] = []
        points = [-sp.oo, *unique_bounds, sp.oo]
        for idx in range(len(points) - 1):
            lo, hi = points[idx], points[idx + 1]
            sample: sp.Basic
            if lo == -sp.oo and hi == sp.oo:
                sample = sp.Integer(0)
            elif lo == -sp.oo:
                sample = hi - 1
            elif hi == sp.oo:
                sample = lo + 1
            else:
                sample = (lo + hi) / 2
            val = diff.xreplace({variable: sample})
            is_pos = sp.Gt(val, 0) if want_pos else sp.Lt(val, 0)
            if is_pos is sp.true:
                intervals.append(sp.Interval.open(lo, hi))
        if not strict:
            for z in zeros:
                if z not in pole_set:
                    intervals.append(sp.FiniteSet(z))
        sol_set = sp.Union(*intervals) if intervals else sp.EmptySet
        return sol_set.as_relational(variable)

    def execute(self, query: Query) -> object:
        """Execute one validated query and return its backend-native result."""
        check_time_budget()
        operation = query.operation
        arguments = query.arguments
        complex_syms = query.domain is SolutionDomain.COMPLEX
        match operation:
            case Operation.SIMPLIFY:
                expect_arity(query, 1)
                return _simplify_expression(
                    self._converter.to_sympy(arguments[0], complex_symbols=complex_syms),
                    domain=query.domain,
                )
            case Operation.EXPAND:
                expect_arity(query, 1)
                return sp.expand(
                    self._converter.to_sympy(arguments[0], complex_symbols=complex_syms)
                )
            case Operation.FACTOR:
                expect_arity(query, 1)
                return sp.factor(
                    self._converter.to_sympy(arguments[0], complex_symbols=complex_syms)
                )
            case Operation.CANCEL:
                expect_arity(query, 1)
                return sp.cancel(
                    self._converter.to_sympy(arguments[0], complex_symbols=complex_syms)
                )
            case Operation.APART:
                expect_arity(query, 1, 2)
                variable = (
                    self._converter.to_sympy(arguments[1], complex_symbols=complex_syms)
                    if len(arguments) == 2
                    else None
                )
                return sp.apart(
                    self._converter.to_sympy(arguments[0], complex_symbols=complex_syms),
                    variable,
                )
            case Operation.SOLVE:
                expect_arity(query, 2)
                equations = self._converter.equations(arguments[0])
                symbols = self._converter.symbols(arguments[1])
                return _solve_equations(equations, symbols, query.domain)
            case Operation.NSOLVE:
                raise BackendError("numerical solves require the dedicated execution path")
            case Operation.SOLVE_INEQUALITY:
                expect_arity(query, 2)
                symbol = expect_symbol(arguments[1], role="inequality variable")
                backend_symbol = self._converter.to_sympy(symbol)
                if not isinstance(backend_symbol, sp.Symbol):
                    raise BackendError("symbol conversion did not produce a SymPy Symbol")
                inequality = self._converter.to_sympy(arguments[0])
                if inequality.has(sp.sign):
                    sign_ineq = solve_with_sign(inequality, backend_symbol, is_equation=False)
                    if sign_ineq is not None:
                        return sign_ineq
                fast_ineq = self._fast_rational_inequality(inequality, backend_symbol)
                if fast_ineq is not None:
                    return fast_ineq
                return sp.solve_univariate_inequality(inequality, backend_symbol)
            case Operation.DIFFERENTIATE:
                expect_arity(query, 2, 3)
                variable_symbol = expect_symbol(arguments[1], role="derivative variable")
                order = (
                    expect_integer(arguments[2], role="derivative order")
                    if len(arguments) == 3
                    else 1
                )
                var_sym = self._converter.to_sympy(variable_symbol, complex_symbols=complex_syms)
                target_expr = self._converter.to_sympy(arguments[0], complex_symbols=complex_syms)
                if isinstance(var_sym, sp.Symbol):
                    check_holomorphic_derivative(target_expr, var_sym, query.domain)
                    return differentiate_with_sign(target_expr, var_sym, order)
                return sp.diff(target_expr, var_sym, order)
            case Operation.INTEGRATE:
                expect_arity(query, 2, 4)
                integrand = self._converter.to_sympy(arguments[0])
                variable_symbol = expect_symbol(arguments[1], role="integration variable")
                variable = self._converter.to_sympy(variable_symbol)
                if len(arguments) == 2:
                    return _evaluate_indefinite_integral(integrand, variable)
                return _evaluate_definite_integral(
                    integrand,
                    variable,
                    self._converter.to_sympy(arguments[2]),
                    self._converter.to_sympy(arguments[3]),
                )
            case Operation.CONTOUR_INTEGRATE:
                raise BackendError("contour integrals require the dedicated execution path")
            case Operation.LIMIT:
                expect_arity(query, 3, 4)
                variable_symbol = expect_symbol(arguments[1], role="limit variable")
                direction = "+-"
                if len(arguments) == 4:
                    direction_expression = arguments[3]
                    if not isinstance(direction_expression, Symbol):
                        raise QueryError("limit direction must be left, right, or two_sided")
                    direction = {"left": "-", "right": "+", "two_sided": "+-"}.get(
                        direction_expression.name,
                        "",
                    )
                    if not direction:
                        raise QueryError("limit direction must be left, right, or two_sided")
                return normalize_exact_constants(
                    sp.limit(
                        self._converter.to_sympy(arguments[0]),
                        self._converter.to_sympy(variable_symbol),
                        self._converter.to_sympy(arguments[2]),
                        direction,
                    )
                )
            case Operation.SERIES:
                expect_arity(query, 4)
                variable_symbol = expect_symbol(arguments[1], role="series variable")
                return sp.series(
                    self._converter.to_sympy(arguments[0]),
                    self._converter.to_sympy(variable_symbol),
                    self._converter.to_sympy(arguments[2]),
                    expect_integer(arguments[3], role="series order"),
                )
            case Operation.SUM:
                return self._evaluate_sum(query)
            case Operation.PRODUCT:
                expect_arity(query, 4)
                variable_symbol = expect_symbol(arguments[1], role="product variable")
                p_expr = self._converter.to_sympy(arguments[0])
                p_var = self._converter.to_sympy(variable_symbol)
                p_low = self._converter.to_sympy(arguments[2])
                p_up = self._converter.to_sympy(arguments[3])
                if (
                    isinstance(p_var, sp.Symbol)
                    and isinstance(p_low, sp.Integer)
                    and isinstance(p_up, sp.Integer)
                    and 0 <= int(p_up) - int(p_low) <= _MAX_FAST_FINITE_TERMS
                    and p_expr.free_symbols <= {p_var}
                ):
                    low_i, up_i = int(p_low), int(p_up)
                    acc_p = Fraction(1)
                    ok_p = True
                    for k_val in range(low_i, up_i + 1):
                        term_v = self._eval_fraction_ast(p_expr, p_var, k_val)
                        if term_v is None:
                            ok_p = False
                            break
                        acc_p *= term_v
                    if ok_p:
                        return sp.Rational(acc_p.numerator, acc_p.denominator)
                raw_product = sp.product(p_expr, (p_var, p_low, p_up))
                if raw_product.has(
                    sp.RisingFactorial,
                    sp.FallingFactorial,
                    sp.gamma,
                    sp.factorial,
                ):
                    raw_product = sp.combsimp(raw_product)
                return normalize_exact_constants(raw_product)
            case Operation.MATRIX:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0])
            case Operation.DETERMINANT:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).det()
            case Operation.INVERSE:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).inv()
            case Operation.RANK:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).rank()
            case Operation.RREF:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).rref()
            case Operation.EIGENVALUES:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).eigenvals()
            case Operation.TRANSPOSE:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).T
            case Operation.TRACE:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).trace()
            case Operation.NULLSPACE:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).nullspace()
            case Operation.EIGENVECTORS:
                expect_arity(query, 1)
                return self._converter.matrix_from_expression(arguments[0]).eigenvects()
            case Operation.LU:
                expect_arity(query, 1)
                mat = self._converter.matrix_from_expression(arguments[0])
                l_mat, u_mat, swaps = mat.LUdecomposition()
                p_mat = sp.eye(mat.rows)
                for r1, r2 in swaps:
                    p_mat.row_swap(r1, r2)
                return (l_mat, u_mat, p_mat)
            case Operation.MATRIX_SOLVE:
                expect_arity(query, 2)
                mat_a = self._converter.matrix_from_expression(arguments[0])
                mat_b = self._converter.matrix_from_expression(arguments[1])
                return (mat_a, mat_b)
            case Operation.LINEAR_INDEPENDENCE:
                expect_arity(query, 1)
                mat = self._converter.matrix_from_expression(arguments[0])
                return mat.rank() == mat.cols
            case Operation.DSOLVE:
                expect_arity(query, 2)
                sol, _ = solve_ode_fast(
                    self._converter.to_sympy(arguments[0]),
                    self._converter.to_sympy(arguments[1]),
                )
                return sol
            case Operation.RSOLVE:
                expect_arity(query, 2)
                return sp.rsolve(
                    self._converter.to_sympy(arguments[0]), self._converter.to_sympy(arguments[1])
                )
            case Operation.LAPLACE:
                expect_arity(query, 3)
                return sp.laplace_transform(
                    self._converter.to_sympy(arguments[0]),
                    self._converter.to_sympy(arguments[1]),
                    self._converter.to_sympy(arguments[2]),
                    noconds=True,
                )
            case Operation.INVERSE_LAPLACE:
                expect_arity(query, 3)
                return sp.inverse_laplace_transform(
                    self._converter.to_sympy(arguments[0]),
                    self._converter.to_sympy(arguments[1]),
                    self._converter.to_sympy(arguments[2]),
                )
            case Operation.FOURIER:
                expect_arity(query, 3)
                return sp.fourier_transform(
                    self._converter.to_sympy(arguments[0]),
                    self._converter.to_sympy(arguments[1]),
                    self._converter.to_sympy(arguments[2]),
                )
            case Operation.INVERSE_FOURIER:
                expect_arity(query, 3)
                return sp.inverse_fourier_transform(
                    self._converter.to_sympy(arguments[0]),
                    self._converter.to_sympy(arguments[1]),
                    self._converter.to_sympy(arguments[2]),
                )
            case Operation.GCD:
                expect_arity(query, 2)
                return sp.gcd(
                    self._converter.to_sympy(arguments[0]), self._converter.to_sympy(arguments[1])
                )
            case Operation.LCM:
                expect_arity(query, 2)
                return sp.lcm(
                    self._converter.to_sympy(arguments[0]), self._converter.to_sympy(arguments[1])
                )
            case (
                Operation.MEAN
                | Operation.MEDIAN
                | Operation.MODE
                | Operation.MIN
                | Operation.MAX
                | Operation.SUM_LIST
                | Operation.SEQUENCE_NEXT
            ):
                msg = f"Operation '{operation.value}' must be evaluated via SympyBackend."
                raise BackendError(msg)
            case Operation.IS_PRIME:
                expect_arity(query, 1)
                return sp.isprime(expect_integer(arguments[0], role="primality input"))
            case Operation.PRIME_FACTORS:
                expect_arity(query, 1)
                return sp.factorint(expect_integer(arguments[0], role="factorization input"))
            case Operation.BINOMIAL | Operation.COMBINATIONS:
                expect_arity(query, 2)
                return sp.binomial(
                    self._converter.to_sympy(arguments[0]), self._converter.to_sympy(arguments[1])
                )
            case Operation.PERMUTATIONS:
                expect_arity(query, 2)
                n = self._converter.to_sympy(arguments[0])
                r = self._converter.to_sympy(arguments[1])
                if isinstance(n, sp.Integer) and isinstance(r, sp.Integer) and int(n) >= 0:
                    r_int = int(r)
                    if r_int < 0 or r_int > int(n):
                        return sp.Integer(0)
                return sp.ff(n, r)
            case Operation.NUMERIC:
                expect_arity(query, 1, 2)
                digits = (
                    expect_integer(arguments[1], role="precision") if len(arguments) == 2 else 15
                )
                return sp.N(self._converter.to_sympy(arguments[0]), digits)
