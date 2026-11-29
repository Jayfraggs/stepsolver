"""Public solver orchestration."""

from dataclasses import dataclass, field, replace
from fractions import Fraction
from math import isfinite

import sympy as sp

from stepsolver.ast import (
    ApproximateNumber,
    BinaryExpression,
    BinaryOperator,
    Expression,
    FunctionCall,
    Number,
    Operation,
    Query,
    SolutionDomain,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.backend import SymbolicBackend
from stepsolver.errors import QueryError
from stepsolver.formatter import format_expression
from stepsolver.graph import (
    GraphScene,
    Viewport,
    graph_scene,
    graph_scene_from_json,
    graph_scene_svg,
    graph_scene_json,
)
from stepsolver.parser import parse, parse_expression
from stepsolver.presentation import PreviewPayload, preview_payload
from stepsolver.results import (
    AngleInfo,
    ComplexNumber,
    ComplexRootsValue,
    ConversionStep,
    DivergentResult,
    EmptySolutionSet,
    ExactResult,
    FiniteSolutionSet,
    Finding,
    FindingStatus,
    FunctionAnalysis,
    MappingValue,
    NoSolutionValue,
    NumberLinePoint,
    NumberLinePoints,
    NumericResult,
    NumericRootsValue,
    ParametricSolutionSet,
    PolarComplexNumber,
    PolynomialDivisionResult,
    SequenceValue,
    SingularMatrixResult,
    SolutionSet,
    SolveOptions,
    SolveResult,
    TriangleSolution,
    UndefinedResult,
    UniversalSolutionSet,
    UniversalSolutionValue,
    UnitConversionResult,
    UnsolvedResult,
)
from stepsolver.sympy_backend import SympyBackend
from stepsolver.sympy_conversion import SympyConverter


@dataclass(frozen=True, slots=True, kw_only=True)
class Solver:
    """Parse and solve StepSolver queries through a symbolic backend."""

    backend: SymbolicBackend = field(default_factory=SympyBackend)

    def solve(
        self,
        problem: str | Query,
        *,
        domain: SolutionDomain | str | None = None,
        options: SolveOptions | None = None,
    ) -> SolveResult:
        """Solve source text or an already parsed query.

        ``domain`` optionally restricts an exact solve to real or complex values.
        Omitting it preserves the documented per-operation default.
        """
        query = parse(problem) if isinstance(problem, str) else problem
        requested = self._coerce_domain(domain) if domain is not None else None
        if requested is not None:
            if query.domain is not None and query.domain is not requested:
                raise QueryError("domain conflicts with the domain already recorded on the query")
            if query.domain is None:
                query = replace(query, domain=requested)
        if options is not None and options.mode == "RESULT_ONLY":
            return self.backend.solve(query)
        result = self.backend.solve(query)
        if isinstance(result, ExactResult):
            from stepsolver.methods import MethodRegistry

            alternatives = MethodRegistry.with_defaults().applicable_methods(query)
            solution_set = self._solution_set(result)
            return replace(
                result,
                alternative_methods=alternatives,
                solution_set=solution_set,
            )
        return result

    def preview(
        self,
        problem: str | Query,
        *,
        domain: SolutionDomain | str | None = None,
        angle_mode: str | None = None,
    ) -> PreviewPayload:
        """Return the answer-only preview without building any step objects."""
        query = parse(problem) if isinstance(problem, str) else problem
        requested = self._coerce_domain(domain) if domain is not None else None
        if requested is not None:
            if query.domain is not None and query.domain is not requested:
                raise QueryError("domain conflicts with the domain already recorded on the query")
            if query.domain is None:
                query = replace(query, domain=requested)
        result = self.backend.solve(query)
        return preview_payload(result)

    def explain(
        self,
        problem_or_result: str | Query | SolveResult,
        *,
        method: str | None = None,
    ) -> SolveResult:
        """Produce the full worked explanation, optionally for one named method route."""
        if isinstance(
            problem_or_result,
            (
                ExactResult,
                NumericResult,
                DivergentResult,
                UndefinedResult,
                SingularMatrixResult,
                UnsolvedResult,
            ),
        ):
            return problem_or_result
        if method is not None:
            from stepsolver.methods import MethodRegistry

            query = parse(problem_or_result) if isinstance(problem_or_result, str) else problem_or_result
            derivation = MethodRegistry.with_defaults().derive(query, method)
            return derivation.result
        result = self.solve(problem_or_result)
        return result

    @staticmethod
    def _coerce_domain(domain: SolutionDomain | str) -> SolutionDomain:
        """Validate a caller-supplied ambient domain."""
        if isinstance(domain, SolutionDomain):
            return domain
        try:
            return SolutionDomain(domain.strip().lower())
        except ValueError as error:
            raise QueryError("domain must be 'real' or 'complex'") from error

    @staticmethod
    def _exact_numeric_value(expression: Expression) -> Number:
        """Convert an exact AST expression into a rational Number when possible."""
        if isinstance(expression, Number):
            return expression
        if isinstance(expression, UnaryExpression):
            operand = Solver._exact_numeric_value(expression.operand)
            if expression.operator is UnaryOperator.NEGATIVE:
                return Number(value=-operand.value)
            if expression.operator is UnaryOperator.POSITIVE:
                return operand
            raise QueryError("number_line points must be exact numeric literals")
        if isinstance(expression, BinaryExpression):
            left = Solver._exact_numeric_value(expression.left)
            right = Solver._exact_numeric_value(expression.right)
            if expression.operator is BinaryOperator.ADD:
                return Number(value=left.value + right.value)
            if expression.operator is BinaryOperator.SUBTRACT:
                return Number(value=left.value - right.value)
            if expression.operator is BinaryOperator.MULTIPLY:
                return Number(value=left.value * right.value)
            if expression.operator is BinaryOperator.DIVIDE:
                if right.value == 0:
                    raise QueryError("number_line points must be finite exact numeric literals")
                return Number(value=left.value / right.value)
            if expression.operator is BinaryOperator.POWER:
                if right.value.denominator != 1:
                    raise QueryError("number_line points must be exact numeric literals")
                return Number(value=left.value ** int(right.value))
            raise QueryError("number_line points must be exact numeric literals")
        raise QueryError("number_line points must be exact numeric literals")

    def number_line(self, *values: str | Number | Fraction | int) -> NumberLinePoints:
        """Build exact number-line position data for a set of rational quantities."""
        points: list[NumberLinePoint] = []
        for raw in values:
            if isinstance(raw, Number):
                number = raw
            elif isinstance(raw, Fraction):
                number = Number(value=raw)
            elif isinstance(raw, int):
                number = Number(value=Fraction(raw))
            else:
                number = self._exact_numeric_value(parse_expression(raw))
            points.append(NumberLinePoint(label=format_expression(number), value=number))
        return NumberLinePoints(points=tuple(points))

    @staticmethod
    def _unit_registry() -> dict[str, tuple[Fraction, str]]:
        """Return a small exact conversion registry for the core metric and time units."""
        return {
            "m": (Fraction(1), "length"),
            "meter": (Fraction(1), "length"),
            "metre": (Fraction(1), "length"),
            "km": (Fraction(1000), "length"),
            "cm": (Fraction(1, 100), "length"),
            "mm": (Fraction(1, 1000), "length"),
            "in": (Fraction(254, 100), "length"),
            "ft": (Fraction(12, 1), "length"),
            "yd": (Fraction(3, 1), "length"),
            "mi": (Fraction(5280, 1), "length"),
            "s": (Fraction(1), "time"),
            "sec": (Fraction(1), "time"),
            "second": (Fraction(1), "time"),
            "min": (Fraction(60), "time"),
            "h": (Fraction(3600), "time"),
            "hr": (Fraction(3600), "time"),
            "day": (Fraction(86400), "time"),
            "g": (Fraction(1), "mass"),
            "kg": (Fraction(1000), "mass"),
            "mg": (Fraction(1, 1000), "mass"),
            "lb": (Fraction(45359237, 100000), "mass"),
            "oz": (Fraction(2834952313, 100000000), "mass"),
            "L": (Fraction(1), "volume"),
            "l": (Fraction(1), "volume"),
            "liter": (Fraction(1), "volume"),
            "litre": (Fraction(1), "volume"),
            "ml": (Fraction(1, 1000), "volume"),
            "gal": (Fraction(3785, 125), "volume"),
        }

    @classmethod
    def _parse_unit_expression(cls, unit_text: str) -> tuple[Fraction, tuple[tuple[str, int], ...], str]:
        """Parse a unit expression into a conversion factor and dimension signature."""
        normalized = unit_text.strip().replace(" ", "")
        if not normalized:
            raise QueryError("unit conversion requires a target unit")
        registry = cls._unit_registry()
        numerator: list[tuple[str, int]] = []
        denominator: list[tuple[str, int]] = []
        for chunk in normalized.split("*"):
            if not chunk:
                continue
            for piece in chunk.split("/"):
                if not piece:
                    continue
                if "^" in piece:
                    name, exponent_text = piece.split("^", 1)
                    try:
                        exponent = int(exponent_text)
                    except ValueError as error:
                        raise QueryError(f"invalid unit exponent in {piece!r}") from error
                else:
                    name, exponent = piece, 1
                if name not in registry:
                    raise QueryError(f"unsupported unit {name!r} in conversion")
                target = numerator if piece is chunk.split("/")[0] and "/" not in chunk else numerator
                if "/" in chunk:
                    if piece == chunk.split("/")[0]:
                        target = numerator
                    else:
                        target = denominator
                else:
                    target = numerator
                target.append((name, exponent))
        dimension: dict[str, int] = {}
        factor = Fraction(1)
        for section, items in (("num", numerator), ("den", denominator)):
            for name, exponent in items:
                unit_factor, kind = registry[name]
                factor *= unit_factor ** exponent if section == "num" else 1 / (unit_factor ** exponent)
                dimension[kind] = dimension.get(kind, 0) + (exponent if section == "num" else -exponent)
        if not dimension:
            raise QueryError("unit conversion requires at least one unit dimension")
        signature = tuple(sorted(dimension.items()))
        return factor, signature, next(iter(dimension.keys()))

    def convert(self, source: str, target_unit: str) -> UnitConversionResult:
        """Convert an exact numeric quantity into a target unit with step-by-step rational logic."""
        quantity_text, source_unit = source.strip().split(None, 1) if " " in source.strip() else (source.strip(), "")
        if not quantity_text or not source_unit:
            raise QueryError("conversion input must be a number and a unit, like '5 km/h'")
        try:
            quantity = Fraction(quantity_text)
        except ValueError as error:
            raise QueryError(f"invalid numeric quantity {quantity_text!r}") from error
        source_factor, source_dim, _ = self._parse_unit_expression(source_unit)
        target_factor, target_dim, _ = self._parse_unit_expression(target_unit)
        if source_dim != target_dim:
            raise QueryError(
                f"incompatible dimensions for conversion: {source_dim} and {target_dim}"
            )
        exact_value = quantity * (source_factor / target_factor)
        step = ConversionStep(
            before=f"{quantity} {source_unit}",
            after=f"{exact_value} {target_unit}",
            explanation=(
                f"Use the exact conversion factor {source_factor} / {target_factor} to convert "
                f"{source_unit} into {target_unit}."
            ),
        )
        return UnitConversionResult(
            source=f"{quantity} {source_unit}",
            target_unit=target_unit,
            exact_value=exact_value,
            decimal_value=float(exact_value),
            steps=(step,),
        )

    def nsolve(
        self,
        problem: str | Query,
        *,
        var: str | Symbol | None = None,
        guess: float | int | Fraction | str | None = None,
    ) -> SolveResult:
        """Find real roots numerically with a worked Newton derivation.

        ``problem`` may be an equation such as ``"cos(x) = x"`` or a residual
        expression such as ``"cos(x) - x"``.  A bare equation or residual needs
        an explicit ``var``; an ``nsolve(...)`` query supplies its own variable
        and optional guess.

        The initial guess may be an integer, float, exact fraction, or a short
        real numeric string.  With no guess, polynomial residuals use real-root
        isolation; a general transcendental residual is rejected with a reason
        instead of pretending that its root is unique or automatic.  The
        implementation solves over the real domain only, rejects non-real
        candidates, verifies each returned root by substitution, uses a
        residual tolerance of ``1e-12``, and bounds Newton's method to 50
        iterations.  Results display 15 significant digits.
        """
        return self.backend.solve(self._numeric_query(problem, var=var, guess=guess))

    def _numeric_query(
        self,
        problem: str | Query,
        *,
        var: str | Symbol | None,
        guess: float | int | Fraction | str | None,
    ) -> Query:
        """Build a first-class ``nsolve`` query from the convenience API."""
        if isinstance(problem, Query):
            if problem.operation is not Operation.NSOLVE:
                raise QueryError("nsolve expects a numeric query")
            if var is not None or guess is not None:
                raise QueryError("var and guess cannot accompany an nsolve query")
            return problem
        expression = parse_expression(problem)
        if isinstance(expression, FunctionCall) and str(expression.name) == Operation.NSOLVE.value:
            if var is not None or guess is not None:
                raise QueryError("var and guess cannot accompany an nsolve(...) input")
            return Query(
                operation=Operation.NSOLVE,
                arguments=expression.arguments,
                source=problem,
            )
        variable = self._numeric_variable(var)
        arguments: tuple[Expression, ...] = (expression, variable)
        if guess is not None:
            arguments = (*arguments, self._numeric_guess(guess))
        return Query(operation=Operation.NSOLVE, arguments=arguments, source=problem)

    @staticmethod
    def _numeric_variable(var: str | Symbol | None) -> Symbol:
        if var is None:
            raise QueryError("nsolve requires var='x' for a bare equation or residual")
        if isinstance(var, Symbol):
            return var
        candidate = parse_expression(var)
        if not isinstance(candidate, Symbol):
            raise QueryError("nsolve variable must be a single symbol")
        return candidate

    @staticmethod
    def _numeric_guess(guess: float | int | Fraction | str) -> Expression:
        if isinstance(guess, bool):
            raise QueryError("initial guess must be a real number, not a boolean")
        if isinstance(guess, int):
            return Number(value=Fraction(guess))
        if isinstance(guess, Fraction):
            return Number(value=guess)
        if isinstance(guess, float):
            if not isfinite(guess):
                raise QueryError("initial guess must be finite")
            return ApproximateNumber(text=repr(guess))
        return parse_expression(guess)

    def _exact_complex_value(self, expression: Expression) -> Number:
        """Convert an exact AST expression into a complex Number when possible."""
        if isinstance(expression, Number):
            return expression
        if isinstance(expression, UnaryExpression):
            operand = Solver._exact_complex_value(expression.operand)
            if expression.operator is UnaryOperator.NEGATIVE:
                return Number(value=-operand.value)
            if expression.operator is UnaryOperator.POSITIVE:
                return operand
            raise QueryError("number_line points must be exact numeric literals")
        if isinstance(expression, BinaryExpression):
            left = Solver._exact_complex_value(expression.left)
            right = Solver._exact_complex_value(expression.right)
            if expression.operator is BinaryOperator.ADD:
                return Number(value=left.value + right.value)
            if expression.operator is BinaryOperator.SUBTRACT:
                return Number(value=left.value - right.value)
            if expression.operator is BinaryOperator.MULTIPLY:
                return Number(value=left.value * right.value)
            if expression.operator is BinaryOperator.DIVIDE:
                if right.value == 0:
                    raise QueryError("number_line points must be finite exact numeric literals")
                return Number(value=left.value / right.value)
            if expression.operator is BinaryOperator.POWER:
                if right.value.denominator != 1:
                    raise QueryError("number_line points must be exact numeric literals")
                return Number(value=left.value ** int(right.value))
            raise QueryError("number_line points must be exact numeric literals")
        raise QueryError("number_line points must be exact numeric literals")

    def number_line_complex(self, *values: str | Number | Fraction | int) -> NumberLinePoints:
        """Build exact number-line position data for a set of complex quantities."""
        points: list[NumberLinePoint] = []
        for raw in values:
            if isinstance(raw, Number):
                number = raw
            elif isinstance(raw, Fraction):
                number = Number(value=raw)
            elif isinstance(raw, int):
                number = Number(value=Fraction(raw))
            else:
                number = self._exact_complex_value(parse_expression(raw))
            points.append(NumberLinePoint(label=format_expression(number), value=number))
        return NumberLinePoints(points=tuple(points))

    def nsolve_complex(
        self,
        problem: str | Query,
        *,
        var: str | Symbol | None = None,
        guess: complex | float | int | Fraction | str | None = None,
    ) -> SolveResult:
        """Find complex roots numerically with a worked Newton derivation.

        ``problem`` may be an equation such as ``"z**2 + 1 = 0"`` or a residual
        expression such as ``"z**2 + 1"``.  A bare equation or residual needs
        an explicit ``var``; an ``nsolve_complex(...)`` query supplies its own variable
        and optional guess.

        The initial guess may be an integer, float, exact fraction, or a short
        real numeric string.  With no guess, polynomial residuals use real-root
        isolation; a general transcendental residual is rejected with a reason
        instead of pretending that its root is unique or automatic.  The
        implementation solves over the complex domain, verifies each returned root
        by substitution, uses a residual tolerance of ``1e-12``, and bounds Newton's
        method to 50 iterations.  Results display 15 significant digits.
        """
        return self.backend.solve(self._numeric_query_complex(problem, var=var, guess=guess))

    def _numeric_query_complex(
        self,
        problem: str | Query,
        *,
        var: str | Symbol | None,
        guess: complex | float | int | Fraction | str | None,
    ) -> Query:
        """Build a first-class ``nsolve_complex`` query from the convenience API."""
        if isinstance(problem, Query):
            if problem.operation is not Operation.NSOLVE:
                raise QueryError("nsolve expects a numeric query")
            if var is not None or guess is not None:
                raise QueryError("var and guess cannot accompany an nsolve query")
            return problem
        expression = parse_expression(problem)
        if isinstance(expression, FunctionCall) and str(expression.name) == Operation.NSOLVE.value:
            if var is not None or guess is not None:
                raise QueryError("var and guess cannot accompany an nsolve(...) input")
            return Query(
                operation=Operation.NSOLVE,
                arguments=expression.arguments,
                source=problem,
            )
        variable = self._numeric_variable(var)
        arguments: tuple[Expression, ...] = (expression, variable)
        if guess is not None:
            arguments = (*arguments, self._numeric_guess_complex(guess))
        return Query(operation=Operation.NSOLVE, arguments=arguments, source=problem)

    @staticmethod
    def _numeric_guess_complex(guess: complex | float | int | Fraction | str) -> Expression:
        if isinstance(guess, bool):
            raise QueryError("initial guess must be a real number, not a boolean")
        if isinstance(guess, int):
            return Number(value=Fraction(guess))
        if isinstance(guess, Fraction):
            return Number(value=guess)
        if isinstance(guess, float):
            if not isfinite(guess):
                raise QueryError("initial guess must be finite")
            return ApproximateNumber(text=repr(guess))
        return parse_expression(guess)

    def complex_number(self, expression: str | Expression) -> ComplexNumber:
        """Convert an exact or symbolic expression into a rectangular complex value."""
        parsed = parse_expression(expression) if isinstance(expression, str) else expression
        converter = SympyConverter()
        backend_value = sp.sympify(converter.to_sympy(parsed))
        real = converter.from_sympy(sp.re(backend_value))
        imaginary = converter.from_sympy(sp.im(backend_value))
        return ComplexNumber(expression=parsed, real=real, imaginary=imaginary)

    def complex_conjugate(self, expression: str | Expression) -> ComplexNumber:
        """Return the exact complex conjugate of a rectangular expression."""
        parsed = parse_expression(expression) if isinstance(expression, str) else expression
        converter = SympyConverter()
        backend_value = converter.to_sympy(parsed)
        conjugate = sp.conjugate(backend_value)
        result_expression = converter.from_sympy(conjugate)
        real = converter.from_sympy(sp.re(conjugate))
        imaginary = converter.from_sympy(sp.im(conjugate))
        return ComplexNumber(expression=result_expression, real=real, imaginary=imaginary)

    def complex_modulus(self, value: str | Expression | ComplexNumber) -> Expression:
        """Return the exact modulus; the principal nonnegative square root is preserved symbolically."""
        complex_value = self.complex_number(value.expression) if isinstance(value, ComplexNumber) else self.complex_number(value)
        converter = SympyConverter()
        backend_value = converter.to_sympy(complex_value.expression)
        return converter.from_sympy(sp.Abs(backend_value))

    def complex_argument(self, value: str | Expression | ComplexNumber) -> Expression:
        """Return the principal argument in radians, with a branch in (-pi, pi]."""
        complex_value = self.complex_number(value.expression) if isinstance(value, ComplexNumber) else self.complex_number(value)
        converter = SympyConverter()
        backend_value = converter.to_sympy(complex_value.expression)
        return converter.from_sympy(sp.arg(backend_value))

    def complex_polar(self, value: str | Expression) -> PolarComplexNumber:
        """Return rectangular, modulus, and principal-angle forms without losing exact angles when possible."""
        rectangular = self.complex_number(value)
        modulus = format_expression(self.complex_modulus(rectangular))
        argument = self.complex_argument(rectangular)
        angle_expression = format_expression(argument)
        return PolarComplexNumber(
            rectangular=rectangular,
            modulus=modulus,
            angle_expression=angle_expression,
        )

    def complex_nth_roots(self, value: str | Expression, n: int) -> ComplexRootsValue:
        """Return all principal nth roots of a complex number."""
        if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
            raise QueryError("nth root index must be a positive integer")
        rectangular = self.complex_number(value)
        converter = SympyConverter()
        backend_value = converter.to_sympy(rectangular.expression)
        roots: list[ComplexNumber] = []
        for index in range(n):
            principal = sp.root(backend_value, n)
            root_value = sp.simplify(principal * sp.exp(2 * sp.pi * sp.I * index / n))
            root_expression = converter.from_sympy(sp.simplify(root_value))
            roots.append(
                ComplexNumber(
                    expression=root_expression,
                    real=converter.from_sympy(sp.re(root_value)),
                    imaginary=converter.from_sympy(sp.im(root_value)),
                )
            )
        return ComplexRootsValue(values=tuple(roots))

    def polynomial_divide(self, dividend: str | Expression, divisor: str | Expression) -> PolynomialDivisionResult:
        """Divide exact polynomials and return quotient and remainder."""
        dividend_expression = parse_expression(dividend) if isinstance(dividend, str) else dividend
        divisor_expression = parse_expression(divisor) if isinstance(divisor, str) else divisor
        converter = SympyConverter()
        dividend_sympy = converter.to_sympy(dividend_expression)
        divisor_sympy = converter.to_sympy(divisor_expression)
        if divisor_sympy == 0:
            raise QueryError("polynomial divisor cannot be zero")
        quotient_sympy, remainder_sympy = sp.div(dividend_sympy, divisor_sympy)
        return PolynomialDivisionResult(
            dividend=dividend_expression,
            divisor=divisor_expression,
            quotient=converter.from_sympy(quotient_sympy),
            remainder=converter.from_sympy(remainder_sympy),
        )

    def permutations(self, n: int, r: int) -> int:
        """Return exact permutations P(n,r) = n!/(n-r)! for nonnegative integers."""
        if isinstance(n, bool) or isinstance(r, bool) or n < 0 or r < 0 or r > n:
            raise QueryError("permutations require 0 <= r <= n")
        return int(sp.factorial(n) / sp.factorial(n - r))

    def combinations(self, n: int, r: int) -> int:
        """Return exact combinations C(n,r), also satisfying C(n,r)=C(n,n-r)."""
        if isinstance(n, bool) or isinstance(r, bool) or n < 0 or r < 0 or r > n:
            raise QueryError("combinations require 0 <= r <= n")
        return int(sp.binomial(n, r))

    def angle_info(self, degrees: float, unit: str = "degrees") -> AngleInfo:
        """Classify an angle, normalize it, and report reference/coterminal data."""
        normalized = float(degrees)
        if unit.lower() in {"radians", "rad"}:
            normalized = float(degrees * 180.0 / 3.141592653589793)
        elif unit.lower() not in {"degrees", "deg", "degree"}:
            raise QueryError("angle unit must be degrees or radians")
        coterminal = normalized % 360.0
        if coterminal == 0:
            classification, quadrant = "quadrantal", "I/II/III/IV boundary"
            reference = 0.0
        elif coterminal < 90:
            classification, quadrant, reference = "acute", "I", coterminal
        elif coterminal == 90:
            classification, quadrant, reference = "right", "II", 90.0
        elif coterminal < 180:
            classification, quadrant, reference = "obtuse", "II", 180.0 - coterminal
        elif coterminal == 180:
            classification, quadrant, reference = "straight", "III", 0.0
        elif coterminal < 270:
            classification, quadrant, reference = "reflex", "III", coterminal - 180.0
        else:
            classification, quadrant, reference = "reflex", "IV", 360.0 - coterminal
        radians = sp.Rational(int(normalized * 1000), 1000) * sp.pi / 180
        return AngleInfo(
            degrees=normalized,
            radians=str(radians),
            classification=classification,
            quadrant=quadrant,
            reference_degrees=reference,
            coterminal_degrees=coterminal,
        )

    def trig_exact(self, function: str, degrees: float, unit: str = "degrees") -> sp.Basic:
        """Return exact special-angle sine/cosine/tangent values when recognized."""
        angle = float(degrees)
        if unit.lower() in {"radians", "rad"}:
            angle = float(degrees * 180.0 / 3.141592653589793)
        radians = sp.Rational(int(angle), 180) * sp.pi
        trig = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan}.get(function.lower())
        if trig is None:
            raise QueryError("exact trig function must be sin, cos, or tan")
        return sp.simplify(trig(radians))

    def solve_triangle(self, sides: dict[str, float]) -> TriangleSolution:
        """Solve a simple side/angle-area triangle request and validate triangle inequality."""
        a = float(sides.get("a", 0))
        b = float(sides.get("b", 0))
        c = float(sides.get("c", 0))
        c_angle = float(sides.get("C_degrees", 0))
        if c_angle:
            c = (a * a + b * b - 2 * a * b * float(sp.cos(sp.rad(c_angle)))) ** 0.5
        valid = a > 0 and b > 0 and c > 0 and a + b > c and a + c > b and b + c > a
        area = None
        if valid:
            if c_angle:
                area = 0.5 * a * b * float(sp.sin(sp.rad(c_angle)))
            else:
                s = (a + b + c) / 2
                area = max(0.0, (s * (s - a) * (s - b) * (s - c)) ** 0.5)
        return TriangleSolution(valid=valid, sides=(a, b, c), area=area)

    def solve_ssa(self, *, a: float, b: float, angle_a_degrees: float) -> tuple[TriangleSolution, ...]:
        """Classify SSA ambiguity using the law of sines and report 0, 1, or 2 valid triangles."""
        if a <= 0 or b <= 0 or not 0 < angle_a_degrees < 180:
            return ()
        angle_a = sp.rad(angle_a_degrees)
        sin_b = b * sp.sin(angle_a) / a
        value = float(sp.Abs(sin_b))
        if value > 1:
            return ()
        if value == 1:
            candidates = (90.0,)
        else:
            base = float(sp.deg(sp.asin(sin_b)))
            candidates = (base, 180.0 - base)
        solutions: list[TriangleSolution] = []
        for angle_b in candidates:
            angle_c = 180.0 - angle_a_degrees - angle_b
            if angle_c <= 0:
                continue
            c = a * sp.sin(sp.rad(angle_c)) / sp.sin(angle_a)
            solution = TriangleSolution(
                valid=float(c) > 0,
                sides=(a, b, float(c)),
                angles_degrees=(angle_a_degrees, angle_b, angle_c),
                area=0.5 * a * b * float(sp.sin(sp.rad(angle_c))),
            )
            solutions.append(solution)
        return tuple(solutions)

    def analyze_function(self, expression: str | Expression) -> FunctionAnalysis:
        """Conservatively analyze domain and roots using exact SymPy operations."""
        parsed = parse_expression(expression) if isinstance(expression, str) else expression
        converter = SympyConverter()
        backend_expression = converter.to_sympy(parsed)
        variable = next(iter(backend_expression.free_symbols), sp.Symbol("x", real=True))
        domain = sp.calculus.util.continuous_domain(backend_expression, variable, sp.S.Reals)
        roots = sp.solve(sp.Eq(backend_expression, 0), variable, dict=True)
        roots_value = tuple(
            converter.from_sympy(sp.simplify(root[variable]))
            for root in roots
            if isinstance(root, dict) and variable in root
        )
        findings = (
            Finding(
                kind="domain",
                status=FindingStatus.exact,
                analysis_ref="domain-real",
                value=domain,
            ),
            Finding(
                kind="roots",
                status=FindingStatus.exact if isinstance(roots, list) else FindingStatus.unresolved,
                analysis_ref="roots-real",
                value=roots_value,
            ),
        )
        return FunctionAnalysis(expression=parsed, findings=findings)

    def evaluate_function(self, expression: str | Expression, point: int | float | Fraction | str) -> Expression:
        """Evaluate a function expression exactly or approximately at one real point."""
        parsed = parse_expression(expression) if isinstance(expression, str) else expression
        converter = SympyConverter()
        backend_expression = converter.to_sympy(parsed)
        symbols = tuple(backend_expression.free_symbols)
        if len(symbols) != 1:
            raise QueryError("function evaluation requires exactly one free variable")
        if isinstance(point, str):
            point_expression = parse_expression(point)
            point_value = converter.to_sympy(point_expression)
        elif isinstance(point, Fraction):
            point_value = sp.Rational(point.numerator, point.denominator)
        elif isinstance(point, float):
            point_value = sp.Float(point)
        else:
            point_value = sp.Integer(point)
        return converter.from_sympy(sp.simplify(backend_expression.subs(symbols[0], point_value)))

    def compose_functions(self, outer: str | Expression, inner: str | Expression) -> Expression:
        """Compose f(g(x)) using exact AST/SymPy conversion."""
        outer_expression = parse_expression(outer) if isinstance(outer, str) else outer
        inner_expression = parse_expression(inner) if isinstance(inner, str) else inner
        converter = SympyConverter()
        outer_backend = converter.to_sympy(outer_expression)
        inner_backend = converter.to_sympy(inner_expression)
        inner_symbols = tuple(inner_backend.free_symbols)
        outer_symbols = tuple(outer_backend.free_symbols)
        if len(inner_symbols) != 1 or len(outer_symbols) != 1:
            raise QueryError("composition requires one-variable functions")
        return converter.from_sympy(sp.simplify(outer_backend.subs(outer_symbols[0], inner_backend)))

    def inverse_function(self, expression: str | Expression) -> Finding:
        """Try an exact symbolic inverse and never fabricate it for noninvertible input."""
        parsed = parse_expression(expression) if isinstance(expression, str) else expression
        converter = SympyConverter()
        backend_expression = converter.to_sympy(parsed)
        symbols = tuple(backend_expression.free_symbols)
        if len(symbols) != 1:
            return Finding(kind="inverse", status=FindingStatus.unresolved, analysis_ref="inverse-exact", value=None)
        variable = symbols[0]
        output = sp.Symbol("y", real=True)
        solutions = sp.solve(sp.Eq(backend_expression, output), variable)
        if len(solutions) == 1:
            return Finding(kind="inverse", status=FindingStatus.exact, analysis_ref="inverse-exact", value=converter.from_sympy(solutions[0]))
        return Finding(
            kind="inverse",
            status=FindingStatus.unresolved,
            analysis_ref="inverse-branches",
            value=None,
        )

    @staticmethod
    def _solution_set(result: SolveResult) -> SolutionSet | None:
        """Create a typed solution-set overlay for an exact solve result."""
        if not isinstance(result, ExactResult):
            return None
        domain = result.query.domain or SolutionDomain.REAL
        value = result.value
        if isinstance(value, NoSolutionValue):
            return EmptySolutionSet(domain=domain)
        if isinstance(value, UniversalSolutionValue):
            return UniversalSolutionSet(domain=value.domain, exclusions=value.exclusions)
        if isinstance(value, SequenceValue):
            values: list[Expression | MappingValue] = []
            for item in value.items:
                if isinstance(item, MappingValue):
                    values.append(item)
                elif hasattr(item, "expression"):
                    values.append(item.expression)
            if values:
                return FiniteSolutionSet(values=tuple(values), domain=domain)
        if isinstance(value, MappingValue):
            return ParametricSolutionSet(parameters=tuple(str(entry.key) for entry in value.entries), mappings=(value,), domain=domain)
        if isinstance(value, NumericRootsValue):
            return FiniteSolutionSet(values=value.roots, domain=SolutionDomain.REAL)
        return None

    def graph(self, expression_or_list: str | list[str], viewport: Viewport) -> GraphScene:
        """Build a renderer-neutral graph scene from one or more expressions."""
        return graph_scene(expression_or_list, viewport)

    def graph_svg(self, scene: GraphScene) -> str:
        """Export a deterministic reference SVG graph."""
        return graph_scene_svg(scene)

    def graph_json(self, scene: GraphScene) -> str:
        """Export a deterministic versioned JSON graph definition."""
        return graph_scene_json(scene)

    def graph_from_json(self, document: str) -> GraphScene:
        """Import a versioned graph scene JSON document."""
        return graph_scene_from_json(document)
