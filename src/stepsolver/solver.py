"""Public solver orchestration."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from math import isfinite, pi
from typing import TYPE_CHECKING, Literal, cast

import sympy as sp

from stepsolver.ast import (
    ApproximateNumber,
    BinaryExpression,
    BinaryOperator,
    Expression,
    FunctionCall,
    Identifier,
    Number,
    OpaqueExpression,
    Operation,
    Query,
    SequenceExpression,
    SolutionDomain,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.backend import SymbolicBackend
from stepsolver.derivation.function_defs import solve_rows_impl, split_top_level_semicolons
from stepsolver.errors import QueryError
from stepsolver.formatter import format_expression
from stepsolver.parser import _normalize_angle_mode, apply_angle_mode, parse, parse_expression
from stepsolver.perf import (
    DEFAULT_STAGE_TIME_BUDGET_MS,
    SoftTimeoutError,
    soft_time_budget,
    solve_cache_get,
    solve_cache_put,
)
from stepsolver.presentation import MatrixPayload, PreviewPayload, matrix_payload, preview_payload
from stepsolver.results import (
    AngleInfo,
    ComplexNumber,
    ComplexRootsValue,
    ConversionStep,
    DivergentResult,
    EmptySolutionSet,
    ExactResult,
    Finding,
    FindingStatus,
    FiniteSolutionSet,
    FunctionAnalysis,
    IntervalSolutionSet,
    MappingValue,
    MatrixValue,
    NoSolutionValue,
    NumberLinePoint,
    NumberLinePoints,
    NumericResult,
    NumericRootsValue,
    ParametricSolutionSet,
    PolarComplexNumber,
    PolynomialDivisionResult,
    ReasonCode,
    ScalarValue,
    SequenceValue,
    SingularMatrixResult,
    SolutionSet,
    SolveOptions,
    SolveResult,
    TriangleSolution,
    UndefinedResult,
    UnitConversionResult,
    UniversalSolutionSet,
    UniversalSolutionValue,
    UnsolvedResult,
)
from stepsolver.sympy_backend import SympyBackend
from stepsolver.sympy_conversion import SympyConverter

if TYPE_CHECKING:
    from stepsolver.derivation.linear_programming import (
        LinearConstraint,
        LinearProgramSpec,
        LPSense,
        NumberLike,
    )
    from stepsolver.graph import (
        ConicInfo,
        GraphScene,
        QuadricInfo,
        SurfaceGrid,
        Viewport,
    )
    from stepsolver.graph_curves import PiecewiseBranch
    from stepsolver.graph_params import (
        CompiledParametricGraph,
        GraphKeyframe,
        ParameterSet,
        ScenePair,
    )
    from stepsolver.learning import (
        DifficultyTier,
        HintLevel,
        HintResponse,
        PracticeProblem,
        PracticeTopic,
        StepCheckResult,
    )

_MAX_INPUT_CHARS = 8_192
_MAX_NESTING_DEPTH = 200


def _exceeds_direct_limits(source: str) -> str | None:
    """Return a user-readable reason if a non-empty string violates size or nesting caps."""
    if not source.strip():
        return None
    if len(source) > _MAX_INPUT_CHARS:
        return (
            f"Input exceeds the {_MAX_INPUT_CHARS}-character complexity limit "
            f"(got {len(source)} characters)."
        )
    depth = 0
    for ch in source:
        if ch in "([{":
            depth += 1
            if depth > _MAX_NESTING_DEPTH:
                return f"Input exceeds the {_MAX_NESTING_DEPTH}-level nesting depth limit."
        elif ch in ")]}":
            depth = max(0, depth - 1)
    return None


def _limit_exceeded_result(source: str, reason: str) -> UnsolvedResult:
    """Construct a typed UnsolvedResult when size or nesting limits are exceeded."""
    query = Query(
        operation=Operation.SIMPLIFY,
        arguments=(OpaqueExpression(text=source[:120]),),
        source=source,
    )
    return UnsolvedResult(
        query=query,
        reason=reason,
        reason_code=ReasonCode.LIMIT_EXCEEDED,
        steps=(),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class Solver:
    """Parse and solve StepSolver queries through a symbolic backend."""

    backend: SymbolicBackend = field(default_factory=SympyBackend)

    def solve_rows(
        self,
        rows: Sequence[str | Query],
        *,
        domain: SolutionDomain | str | None = None,
        options: SolveOptions | None = None,
    ) -> SolveResult:
        """Solve a sequence of related rows (definitions, recurrences, or equations)."""
        eff_angle_mode = _normalize_angle_mode(
            options.angle_mode if options is not None else None
        )
        eff_domain = (
            domain if domain is not None else (options.domain if options is not None else None)
        )
        requested = self._coerce_domain(eff_domain) if eff_domain is not None else None
        budget_ms = options.time_budget_ms if options is not None else None
        if budget_ms is not None and budget_ms <= 0:
            return UnsolvedResult(
                query=Query(operation=Operation.SIMPLIFY, arguments=(), source="; ".join(str(r) for r in rows)),
                reason="Solve skipped because caller time budget is non-positive.",
                steps=(),
                reason_code="time_budget_exceeded",
            )
        return solve_rows_impl(
            rows,
            solver=self,
            converter=SympyConverter(),
            domain=requested,
            options=options,
            angle_mode=eff_angle_mode,
        )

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
        t0 = time.perf_counter()
        eff_angle_mode = _normalize_angle_mode(
            options.angle_mode if options is not None else None
        )
        if isinstance(problem, str):
            limit_reason = _exceeds_direct_limits(problem)
            if limit_reason is not None:
                return _limit_exceeded_result(problem, limit_reason)
            parts = split_top_level_semicolons(problem)
            if len(parts) > 1:
                return self.solve_rows(parts, domain=domain, options=options)
            try:
                query = parse(problem, angle_mode=eff_angle_mode)
            except RecursionError:
                return _limit_exceeded_result(problem, "Input exceeds the parser recursion limit.")
        else:
            query = (
                replace(
                    problem,
                    arguments=tuple(
                        apply_angle_mode(arg, eff_angle_mode) for arg in problem.arguments
                    ),
                )
                if eff_angle_mode == "deg"
                else problem
            )
        eff_domain = (
            domain if domain is not None else (options.domain if options is not None else None)
        )
        requested = self._coerce_domain(eff_domain) if eff_domain is not None else None
        if requested is not None:
            if query.domain is not None and query.domain is not requested:
                raise QueryError("domain conflicts with the domain already recorded on the query")
            if query.domain is None:
                query = replace(query, domain=requested)
        budget_ms = options.time_budget_ms if options is not None else None
        if budget_ms is not None and budget_ms <= 0:
            return UnsolvedResult(
                query=query,
                reason="Solve skipped because caller time budget is non-positive.",
                steps=(),
                reason_code="time_budget_exceeded",
            )
        is_default_sympy = isinstance(self.backend, SympyBackend) and type(self.backend) is SympyBackend
        opts_key = (
            (
                options.mode,
                options.domain.value if options.domain is not None else None,
                eff_angle_mode,
                options.precision,
                options.include_alternatives,
                options.include_graph,
                options.include_scenes,
            )
            if options is not None
            else None
        )
        cache_key: tuple[object, ...] | None = None
        if is_default_sympy:
            q_key: object = (
                (problem, requested.value if requested is not None else None, eff_angle_mode)
                if isinstance(problem, str)
                else (
                    query.operation.value,
                    query.arguments,
                    query.domain.value if query.domain is not None else None,
                    query.source,
                    eff_angle_mode,
                )
            )
            cache_key = (q_key, opts_key)
            cached = solve_cache_get(cache_key)
            if cached is not None:
                return cast("SolveResult", cached)

        effective_budget_ms = budget_ms if budget_ms is not None else DEFAULT_STAGE_TIME_BUDGET_MS
        try:
            with soft_time_budget(effective_budget_ms):
                result = self.backend.solve(query)
                if budget_ms is not None and (time.perf_counter() - t0) * 1000.0 > budget_ms:
                    return UnsolvedResult(
                        query=query,
                        reason="Solve exceeded caller time budget.",
                        steps=(),
                        reason_code="time_budget_exceeded",
                    )
                if options is not None and options.mode == "RESULT_ONLY":
                    if options.include_scenes and isinstance(result, ExactResult):
                        from stepsolver.scenes import scenes_for_result

                        result = replace(result, scenes=scenes_for_result(result))
                    if cache_key is not None:
                        solve_cache_put(cache_key, result)
                    return result
                if isinstance(result, ExactResult):
                    from stepsolver.methods import MethodRegistry

                    alternatives = MethodRegistry.with_defaults().applicable_methods(query)
                    solution_set = self._solution_set(result)
                    scenes_tuple = ()
                    if options is not None and options.include_scenes:
                        from stepsolver.scenes import scenes_for_result

                        scenes_tuple = scenes_for_result(result)
                    result = replace(
                        result,
                        alternative_methods=alternatives,
                        solution_set=solution_set,
                        scenes=scenes_tuple,
                    )
                if cache_key is not None:
                    solve_cache_put(cache_key, result)
                return result
        except SoftTimeoutError:
            return UnsolvedResult(
                query=query,
                reason="Symbolic computation exceeded the soft time budget.",
                steps=(),
                reason_code=ReasonCode.TIMEOUT,
            )

    def preview(
        self,
        problem: str | Query,
        *,
        domain: SolutionDomain | str | None = None,
        angle_mode: str | None = None,
        options: SolveOptions | None = None,
    ) -> PreviewPayload:
        """Return the answer-only preview without building any step objects."""
        if angle_mode is not None:
            normalized_arg = _normalize_angle_mode(angle_mode)
            if options is not None:
                normalized_opt = _normalize_angle_mode(options.angle_mode)
                if options.angle_mode != "RADIANS" and normalized_opt != normalized_arg:
                    raise QueryError("angle_mode conflicts with options.angle_mode")
                eff_opts = replace(options, mode="RESULT_ONLY", angle_mode=normalized_arg)
            else:
                eff_opts = SolveOptions(mode="RESULT_ONLY", angle_mode=normalized_arg)
        else:
            eff_opts = (
                replace(options, mode="RESULT_ONLY")
                if options is not None
                else SolveOptions(mode="RESULT_ONLY")
            )
        result = self.solve(problem, domain=domain, options=eff_opts)
        return preview_payload(result)

    def explain(
        self,
        problem_or_result: str | Query | SolveResult,
        *,
        method: str | None = None,
        options: SolveOptions | None = None,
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

            if isinstance(problem_or_result, str):
                limit_reason = _exceeds_direct_limits(problem_or_result)
                if limit_reason is not None:
                    return _limit_exceeded_result(problem_or_result, limit_reason)
                try:
                    query = parse(problem_or_result)
                except RecursionError:
                    return _limit_exceeded_result(
                        problem_or_result, "Input exceeds the parser recursion limit."
                    )
            else:
                query = problem_or_result
            derivation = MethodRegistry.with_defaults().derive(query, method)
            return derivation.result
        return self.solve(problem_or_result, options=options)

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
    def _parse_unit_expression(
        cls, unit_text: str
    ) -> tuple[Fraction, tuple[tuple[str, int], ...], str]:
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
                if "/" in chunk:
                    target = numerator if piece == chunk.split("/")[0] else denominator
                else:
                    target = numerator
                target.append((name, exponent))
        dimension: dict[str, int] = {}
        factor = Fraction(1)
        for section, items in (("num", numerator), ("den", denominator)):
            for name, exponent in items:
                unit_factor, kind = registry[name]
                factor *= unit_factor**exponent if section == "num" else 1 / (unit_factor**exponent)
                dimension[kind] = dimension.get(kind, 0) + (
                    exponent if section == "num" else -exponent
                )
        if not dimension:
            raise QueryError("unit conversion requires at least one unit dimension")
        signature = tuple(sorted(dimension.items()))
        return factor, signature, next(iter(dimension.keys()))

    def convert(
        self,
        source: str,
        target_unit: str,
        *,
        options: SolveOptions | None = None,
    ) -> UnitConversionResult:
        """Convert an exact numeric quantity into a target unit with step-by-step rational logic."""
        quantity_text, source_unit = (
            source.strip().split(None, 1) if " " in source.strip() else (source.strip(), "")
        )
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
        decimal_val = float(exact_value)
        if options is not None and options.precision is not None:
            decimal_val = round(decimal_val, max(0, options.precision))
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
            decimal_value=decimal_val,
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
        complex_value = (
            self.complex_number(value.expression)
            if isinstance(value, ComplexNumber)
            else self.complex_number(value)
        )
        converter = SympyConverter()
        backend_value = converter.to_sympy(complex_value.expression)
        return converter.from_sympy(sp.Abs(backend_value))

    def complex_argument(self, value: str | Expression | ComplexNumber) -> Expression:
        """Return the principal argument in radians, with a branch in (-pi, pi]."""
        complex_value = (
            self.complex_number(value.expression)
            if isinstance(value, ComplexNumber)
            else self.complex_number(value)
        )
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

    def polynomial_divide(
        self, dividend: str | Expression, divisor: str | Expression
    ) -> PolynomialDivisionResult:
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
            normalized = float(degrees * 180.0 / pi)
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
            angle = float(degrees * 180.0 / pi)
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

    def solve_ssa(
        self, *, a: float, b: float, angle_a_degrees: float
    ) -> tuple[TriangleSolution, ...]:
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

    def analyze_function(
        self,
        expression: str | Expression,
        *,
        options: SolveOptions | None = None,
    ) -> FunctionAnalysis:
        """Conservatively analyze domain and roots using exact SymPy operations."""
        parsed = parse_expression(expression) if isinstance(expression, str) else expression
        converter = SympyConverter()
        backend_expression = converter.to_sympy(parsed)
        use_complex = options is not None and options.domain is SolutionDomain.COMPLEX
        variable = next(iter(backend_expression.free_symbols), sp.Symbol("x", real=not use_complex))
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
                analysis_ref="domain-complex" if use_complex else "domain-real",
                value="Complexes" if use_complex else domain,
            ),
            Finding(
                kind="roots",
                status=FindingStatus.exact if isinstance(roots, list) else FindingStatus.unresolved,
                analysis_ref="roots-complex" if use_complex else "roots-real",
                value=roots_value,
            ),
        )
        return FunctionAnalysis(expression=parsed, findings=findings)

    def evaluate_function(
        self, expression: str | Expression, point: int | float | Fraction | str
    ) -> Expression:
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
        return converter.from_sympy(
            sp.simplify(outer_backend.subs(outer_symbols[0], inner_backend))
        )

    def inverse_function(self, expression: str | Expression) -> Finding:
        """Try an exact symbolic inverse and never fabricate it for noninvertible input."""
        parsed = parse_expression(expression) if isinstance(expression, str) else expression
        converter = SympyConverter()
        backend_expression = converter.to_sympy(parsed)
        symbols = tuple(backend_expression.free_symbols)
        if len(symbols) != 1:
            return Finding(
                kind="inverse",
                status=FindingStatus.unresolved,
                analysis_ref="inverse-exact",
                value=None,
            )
        variable = symbols[0]
        output = sp.Symbol("y", real=True)
        solutions = sp.solve(sp.Eq(backend_expression, output), variable)
        if len(solutions) == 1:
            return Finding(
                kind="inverse",
                status=FindingStatus.exact,
                analysis_ref="inverse-exact",
                value=converter.from_sympy(solutions[0]),
            )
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
        if (
            isinstance(value, ScalarValue)
            and result.query.operation is Operation.SOLVE_INEQUALITY
        ):
            interval_set = Solver._inequality_interval_set(
                value.expression, result.query, domain
            )
            if interval_set is not None:
                return interval_set
        if isinstance(value, MappingValue):
            return ParametricSolutionSet(
                parameters=tuple(str(entry.key) for entry in value.entries),
                mappings=(value,),
                domain=domain,
            )
        if isinstance(value, NumericRootsValue):
            return FiniteSolutionSet(values=value.roots, domain=SolutionDomain.REAL)
        return None

    @staticmethod
    def _inequality_interval_set(
        expression: Expression,
        query: Query,
        domain: SolutionDomain,
    ) -> IntervalSolutionSet | None:
        """Convert a univariate inequality relation expression into IntervalSolutionSet."""
        import sympy as sp

        from stepsolver.ast import OpaqueExpression, Relation
        from stepsolver.formatter import format_expression
        from stepsolver.parser import parse_expression
        from stepsolver.sympy_conversion import SympyConverter

        var_name: str | None = None
        if len(query.arguments) >= 2 and isinstance(query.arguments[1], Symbol):
            var_name = query.arguments[1].name
        conv = SympyConverter()
        sym_expr: object | None = None
        if isinstance(expression, Relation):
            sym_expr = conv.to_sympy(expression)
        elif isinstance(expression, OpaqueExpression):
            text = expression.text.strip()
            try:
                loc = {var_name: sp.Symbol(var_name, real=True)} if var_name else {}
                sym_expr = sp.sympify(text.replace("^", "**"), locals=loc)
            except (sp.SympifyError, TypeError, ValueError):
                try:
                    sym_expr = conv.to_sympy(parse_expression(text))
                except Exception:
                    sym_expr = None
        if sym_expr is None:
            return None
        as_set_fn = getattr(sym_expr, "as_set", None)
        if not callable(as_set_fn):
            return None
        try:
            sol_set = as_set_fn()
        except (NotImplementedError, TypeError, ValueError):
            return None
        if not isinstance(sol_set, sp.Set):
            return None
        parts = list(sol_set.args) if isinstance(sol_set, sp.Union) else [sol_set]
        intervals: list[str] = []
        for part in parts:
            if isinstance(part, sp.Interval):
                lb = "(" if part.left_open else "["
                rb = ")" if part.right_open else "]"
                start_s = "-oo" if part.start == -sp.oo else format_expression(conv.from_sympy(part.start))
                end_s = "oo" if part.end == sp.oo else format_expression(conv.from_sympy(part.end))
                intervals.append(f"{lb}{start_s}, {end_s}{rb}")
            elif isinstance(part, sp.FiniteSet) and part.args:
                pts = ", ".join(format_expression(conv.from_sympy(a)) for a in part.args)
                intervals.append(f"{{{pts}}}")
            else:
                return None
        return IntervalSolutionSet(intervals=tuple(intervals), domain=domain)

    def graph(
        self,
        expression_or_list: str | list[str],
        viewport: Viewport | None = None,
        *,
        parameters: Mapping[str, float] | None = None,
        options: SolveOptions | None = None,
    ) -> GraphScene:
        """Build a renderer-neutral graph scene from expressions, relations, or inequalities."""
        from stepsolver.graph import Viewport as ViewportCls
        from stepsolver.graph import graph_scene

        _ = options
        vp = viewport or ViewportCls(x_min=-10.0, x_max=10.0, y_min=-10.0, y_max=10.0)
        return graph_scene(expression_or_list, vp, parameters=parameters)

    def graph_implicit(
        self,
        relation_or_expr: str | Expression | list[str],
        viewport: Viewport,
        *,
        parameters: Mapping[str, float] | None = None,
    ) -> GraphScene:
        """Graph one or more implicit 2D relations using adaptive marching squares."""
        from stepsolver.graph_implicit import graph_implicit

        return graph_implicit(relation_or_expr, viewport, parameters=parameters)

    def graph_region(
        self,
        inequalities: str | Expression | Sequence[str | Expression],
        viewport: Viewport,
    ) -> GraphScene:
        """Graph 1-variable inequalities on a number line or 2D inequality regions/systems."""
        from stepsolver.graph_regions import graph_region

        return graph_region(inequalities, viewport)

    def graph_number_line(
        self,
        inequalities: str | Expression | Sequence[str | Expression],
        viewport: Viewport | None = None,
        *,
        variable: str = "x",
    ) -> GraphScene:
        """Graph 1-variable inequality intervals on a 1D number line."""
        from stepsolver.graph_regions import graph_number_line

        return graph_number_line(inequalities, viewport, variable=variable)

    def graph_piecewise(
        self,
        branches: Sequence[PiecewiseBranch | tuple[str, str]],
        viewport: Viewport,
        *,
        variable: str = "x",
    ) -> GraphScene:
        """Graph a piecewise function with per-interval series and endpoint markers."""
        from stepsolver.graph_curves import graph_piecewise

        return graph_piecewise(branches, viewport, variable=variable)

    def graph_parametric(
        self,
        x_expr: str | Expression,
        y_expr: str | Expression,
        t_min: float,
        t_max: float,
        viewport: Viewport | None = None,
        *,
        parameter: str = "t",
        parameters: Mapping[str, float] | None = None,
    ) -> GraphScene:
        """Graph an adaptive parametric curve (x(t), y(t)) over [t_min, t_max]."""
        from stepsolver.graph_curves import graph_parametric

        return graph_parametric(
            x_expr,
            y_expr,
            t_min,
            t_max,
            viewport,
            parameter=parameter,
            parameters=parameters,
        )

    def graph_polar(
        self,
        r_expr: str | Expression,
        theta_min: float = 0.0,
        theta_max: float = 2.0 * pi,
        viewport: Viewport | None = None,
        *,
        parameter: str = "theta",
        parameters: Mapping[str, float] | None = None,
    ) -> GraphScene:
        """Graph an adaptive polar curve r = f(theta) over [theta_min, theta_max]."""
        from stepsolver.graph_curves import graph_polar

        return graph_polar(
            r_expr,
            theta_min,
            theta_max,
            viewport,
            parameter=parameter,
            parameters=parameters,
        )

    def analyze_conic(self, equation_or_coeffs: str | Expression | Sequence[float]) -> ConicInfo:
        """Identify a conic section from its general quadratic equation or coefficients."""
        from stepsolver.graph_conics import analyze_conic

        return analyze_conic(equation_or_coeffs)

    def graph_conic(
        self,
        equation_or_coeffs: str | Expression | Sequence[float],
        viewport: Viewport | None = None,
    ) -> GraphScene:
        """Identify a conic and generate its analytic curve, markers, and asymptotes."""
        from stepsolver.graph_conics import graph_conic

        return graph_conic(equation_or_coeffs, viewport)

    def compile_parametric_graph(
        self,
        expression: str | Expression,
        viewport: Viewport,
        *,
        variable: str = "x",
        samples: int = 201,
    ) -> CompiledParametricGraph:
        """Compile a parameterized function once for fast slider recomputation."""
        from stepsolver.graph_params import compile_parametric_graph

        return compile_parametric_graph(expression, viewport, variable=variable, samples=samples)

    def graph_scene_pair(
        self,
        expression_or_compiled: str | CompiledParametricGraph,
        before_params: ParameterSet | Mapping[str, float],
        after_params: ParameterSet | Mapping[str, float],
        viewport: Viewport,
        *,
        transformation: str = "parameter_change",
    ) -> ScenePair:
        """Generate a before/after GraphScene pair for parameter or transformation changes."""
        from stepsolver.graph_params import parametric_scene_pair

        return parametric_scene_pair(
            expression_or_compiled,
            before_params,
            after_params,
            viewport,
            transformation=transformation,
        )

    def graph_keyframes(
        self,
        expression_or_compiled: str | CompiledParametricGraph,
        before_params: ParameterSet | Mapping[str, float],
        after_params: ParameterSet | Mapping[str, float],
        viewport: Viewport,
        *,
        frames: int = 5,
        transformation: str = "parameter_interpolation",
    ) -> tuple[GraphKeyframe, ...]:
        """Generate ordered keyframes interpolating between two parameter states."""
        from stepsolver.graph_params import parametric_keyframes

        return parametric_keyframes(
            expression_or_compiled,
            before_params,
            after_params,
            viewport,
            frames=frames,
            transformation=transformation,
        )

    def graph_transformation_keyframes(
        self,
        base_expression: str,
        viewport: Viewport,
        *,
        shift_x: float = 0.0,
        shift_y: float = 0.0,
        scale_x: float = 1.0,
        scale_y: float = 1.0,
        reflect_x: bool = False,
        reflect_y: bool = False,
        frames: int = 5,
    ) -> tuple[GraphKeyframe, ...]:
        """Generate shift/stretch/reflection transformation keyframes."""
        from stepsolver.graph_params import transformation_keyframes

        return transformation_keyframes(
            base_expression,
            viewport,
            shift_x=shift_x,
            shift_y=shift_y,
            scale_x=scale_x,
            scale_y=scale_y,
            reflect_x=reflect_x,
            reflect_y=reflect_y,
            frames=frames,
        )

    def graph_direction_field(
        self,
        ode_expression: str | Expression,
        viewport: Viewport,
        *,
        rows: int = 15,
        cols: int = 15,
        parameters: Mapping[str, float] | None = None,
    ) -> GraphScene:
        """Build a slope direction-field scene for a first-order ODE dy/dx = f(x, y)."""
        from stepsolver.graph_curves import graph_direction_field

        return graph_direction_field(
            ode_expression, viewport, rows=rows, cols=cols, parameters=parameters
        )

    def sample_surface_grid(
        self,
        expression: str | Expression,
        *,
        x_range: tuple[float, float] = (-5.0, 5.0),
        y_range: tuple[float, float] = (-5.0, 5.0),
        nx: int = 21,
        ny: int = 21,
    ) -> SurfaceGrid:
        """Sample a 3D surface grid z = f(x, y)."""
        from stepsolver.graph_stretch import sample_surface_grid

        return sample_surface_grid(expression, x_range=x_range, y_range=y_range, nx=nx, ny=ny)

    def classify_quadric(self, equation: str | Expression) -> QuadricInfo:
        """Classify a 3D quadric surface as structured data."""
        from stepsolver.graph_stretch import classify_quadric

        return classify_quadric(equation)

    def graph_complex_plane(
        self,
        points: Sequence[complex | tuple[float, float]],
        viewport: Viewport | None = None,
        *,
        show_modulus_circles: bool = False,
        connect_polygon: bool = False,
    ) -> GraphScene:
        """Build an Argand complex-plane GraphScene."""
        from stepsolver.graph_stretch import graph_complex_plane

        return graph_complex_plane(
            points,
            viewport,
            show_modulus_circles=show_modulus_circles,
            connect_polygon=connect_polygon,
        )

    def graph_svg(self, scene: GraphScene) -> str:
        """Export a deterministic reference SVG graph."""
        from stepsolver.graph import graph_scene_svg

        return graph_scene_svg(scene)

    def graph_json(self, scene: GraphScene) -> str:
        """Export a deterministic versioned JSON graph definition."""
        from stepsolver.graph import graph_scene_json

        return graph_scene_json(scene)

    def graph_from_json(self, document: str) -> GraphScene:
        """Import a versioned graph scene JSON document."""
        from stepsolver.graph import graph_scene_from_json

        return graph_scene_from_json(document)

    @staticmethod
    def _coerce_matrix_ast(
        matrix_input: str
        | Expression
        | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> Expression:
        if isinstance(matrix_input, str):
            parsed = parse_expression(matrix_input)
            if isinstance(parsed, FunctionCall) and str(parsed.name) == "matrix":
                return parsed
            return parsed
        if isinstance(matrix_input, Sequence):
            rows_ast: list[Expression] = []
            for row in matrix_input:
                cols_ast: list[Expression] = []
                for entry in row:
                    if isinstance(entry, bool):
                        raise QueryError("matrix entries cannot be booleans")
                    if isinstance(entry, int):
                        cols_ast.append(Number(value=Fraction(entry)))
                    elif isinstance(entry, Fraction):
                        cols_ast.append(Number(value=entry))
                    elif isinstance(entry, float):
                        if not isfinite(entry):
                            raise QueryError("matrix entries must be finite")
                        cols_ast.append(ApproximateNumber(text=repr(entry)))
                    elif isinstance(entry, str):
                        cols_ast.append(parse_expression(entry))
                    else:
                        cols_ast.append(entry)
                rows_ast.append(SequenceExpression(items=tuple(cols_ast)))
            return FunctionCall(
                name=Identifier("matrix"),
                arguments=(SequenceExpression(items=tuple(rows_ast)),),
            )
        return matrix_input

    @staticmethod
    def _coerce_scalar_ast(scalar: int | float | Fraction | str | Expression) -> Expression:
        if isinstance(scalar, bool):
            raise QueryError("scalar cannot be boolean")
        if isinstance(scalar, int):
            return Number(value=Fraction(scalar))
        if isinstance(scalar, Fraction):
            return Number(value=scalar)
        if isinstance(scalar, float):
            if not isfinite(scalar):
                raise QueryError("scalar must be finite")
            return ApproximateNumber(text=repr(scalar))
        if isinstance(scalar, str):
            return parse_expression(scalar)
        return scalar

    def matrix_add(
        self,
        left: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
        right: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Add two matrices with dimension checks and entrywise steps."""
        expr = BinaryExpression(
            operator=BinaryOperator.ADD,
            left=self._coerce_matrix_ast(left),
            right=self._coerce_matrix_ast(right),
        )
        return self.solve(
            Query(operation=Operation.SIMPLIFY, arguments=(expr,), source="matrix_add")
        )

    def matrix_subtract(
        self,
        left: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
        right: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Subtract two matrices with dimension checks and entrywise steps."""
        expr = BinaryExpression(
            operator=BinaryOperator.SUBTRACT,
            left=self._coerce_matrix_ast(left),
            right=self._coerce_matrix_ast(right),
        )
        return self.solve(
            Query(operation=Operation.SIMPLIFY, arguments=(expr,), source="matrix_subtract")
        )

    def matrix_scale(
        self,
        scalar: int | float | Fraction | str | Expression,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Multiply a matrix by an exact or approximate scalar."""
        expr = BinaryExpression(
            operator=BinaryOperator.MULTIPLY,
            left=self._coerce_scalar_ast(scalar),
            right=self._coerce_matrix_ast(matrix),
        )
        return self.solve(
            Query(operation=Operation.SIMPLIFY, arguments=(expr,), source="matrix_scale")
        )

    def matrix_multiply(
        self,
        left: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
        right: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Multiply two matrices showing row-by-column dot products."""
        expr = BinaryExpression(
            operator=BinaryOperator.MULTIPLY,
            left=self._coerce_matrix_ast(left),
            right=self._coerce_matrix_ast(right),
        )
        return self.solve(
            Query(operation=Operation.SIMPLIFY, arguments=(expr,), source="matrix_multiply")
        )

    def matrix_transpose(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Compute the matrix transpose with steps."""
        mat_ast = self._coerce_matrix_ast(matrix)
        return self.solve(
            Query(operation=Operation.TRANSPOSE, arguments=(mat_ast,), source="transpose")
        )

    def matrix_power(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
        exponent: int,
    ) -> SolveResult:
        """Raise a square matrix to an integer power with explained steps."""
        expr = BinaryExpression(
            operator=BinaryOperator.POWER,
            left=self._coerce_matrix_ast(matrix),
            right=Number(value=Fraction(exponent)),
        )
        return self.solve(
            Query(operation=Operation.SIMPLIFY, arguments=(expr,), source="matrix_power")
        )

    def matrix_trace(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Compute the trace of a square matrix with diagonal sum steps."""
        mat_ast = self._coerce_matrix_ast(matrix)
        return self.solve(Query(operation=Operation.TRACE, arguments=(mat_ast,), source="trace"))

    def matrix_det(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
        *,
        method: str | None = None,
    ) -> SolveResult:
        """Compute the determinant (cofactor expansion or row reduction)."""
        mat_ast = self._coerce_matrix_ast(matrix)
        query = Query(operation=Operation.DETERMINANT, arguments=(mat_ast,), source="det")
        if method is not None:
            return self.explain(query, method=method)
        return self.solve(query)

    def matrix_inverse(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
        *,
        method: str | None = None,
    ) -> SolveResult:
        """Compute the matrix inverse (adjugate or Gauss-Jordan) or return SingularMatrixResult."""
        mat_ast = self._coerce_matrix_ast(matrix)
        query = Query(operation=Operation.INVERSE, arguments=(mat_ast,), source="inverse")
        if method is not None:
            return self.explain(query, method=method)
        return self.solve(query)

    def matrix_rank(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Compute matrix rank via RREF pivot counting."""
        mat_ast = self._coerce_matrix_ast(matrix)
        return self.solve(Query(operation=Operation.RANK, arguments=(mat_ast,), source="rank"))

    def matrix_rref(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Compute reduced row echelon form with elementary row operation steps."""
        mat_ast = self._coerce_matrix_ast(matrix)
        return self.solve(Query(operation=Operation.RREF, arguments=(mat_ast,), source="rref"))

    def matrix_nullspace(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Compute an exact nullspace basis and verify A * v = 0."""
        mat_ast = self._coerce_matrix_ast(matrix)
        return self.solve(
            Query(operation=Operation.NULLSPACE, arguments=(mat_ast,), source="nullspace")
        )

    def matrix_eigenvalues(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
        *,
        approximate: bool = False,
    ) -> SolveResult:
        """Compute eigenvalues via the characteristic polynomial (exact or labelled approximate)."""
        mat_ast = self._coerce_matrix_ast(matrix)
        query = Query(operation=Operation.EIGENVALUES, arguments=(mat_ast,), source="eigenvalues")
        if not approximate:
            return self.solve(query)
        from stepsolver.derivation.matrix_algebra import MatrixEvalFailure
        from stepsolver.derivation.matrix_decompositions import eigen_steps

        converter = SympyConverter()
        sym_mat = cast("sp.Matrix", converter.matrix_from_expression(mat_ast))
        eig = eigen_steps(sym_mat, converter, include_vectors=False, approximate=True)
        if isinstance(eig, MatrixEvalFailure):
            return UnsolvedResult(
                query=query, reason=eig.reason, reason_code=eig.reason_code, steps=()
            )
        return NumericResult(
            query=query,
            value=cast("NumericRootsValue", eig.value),
            steps=eig.steps,
            method=eig.method_name,
            residuals=eig.residuals,
        )

    def matrix_eigenvectors(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Compute eigenvalues and verified eigenspace basis vectors."""
        mat_ast = self._coerce_matrix_ast(matrix)
        return self.solve(
            Query(operation=Operation.EIGENVECTORS, arguments=(mat_ast,), source="eigenvectors")
        )

    def matrix_solve_equation(
        self,
        a_matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
        b_matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Solve the matrix equation A * X = B."""
        a_ast = self._coerce_matrix_ast(a_matrix)
        b_ast = self._coerce_matrix_ast(b_matrix)
        return self.solve(
            Query(operation=Operation.MATRIX_SOLVE, arguments=(a_ast, b_ast), source="matrix_solve")
        )

    def matrix_lu(
        self,
        matrix: str | Expression | Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Compute P * A = L * U decomposition with exact verification."""
        mat_ast = self._coerce_matrix_ast(matrix)
        return self.solve(Query(operation=Operation.LU, arguments=(mat_ast,), source="lu"))

    def matrix_linear_independence(
        self,
        vectors: Sequence[Sequence[int | float | Fraction | str | Expression]] | str | Expression,
    ) -> SolveResult:
        """Check linear independence of column vectors (or matrix columns)."""
        if isinstance(vectors, str) or not isinstance(vectors, Sequence):
            mat_ast = self._coerce_matrix_ast(vectors)
            return self.solve(
                Query(
                    operation=Operation.LINEAR_INDEPENDENCE,
                    arguments=(mat_ast,),
                    source="linear_independence",
                )
            )
        assert isinstance(vectors, Sequence)
        # Convert sequence of vectors into a matrix whose columns are the vectors.
        vec_list = list(vectors)
        if not vec_list:
            return UnsolvedResult(
                query=Query(
                    operation=Operation.LINEAR_INDEPENDENCE,
                    arguments=(),
                    source="linear_independence",
                ),
                reason="Linear independence requires at least one vector.",
                reason_code="invalid_arity",
                steps=(),
            )
        dim = len(vec_list[0])
        if any(len(v) != dim for v in vec_list):
            return UnsolvedResult(
                query=Query(
                    operation=Operation.LINEAR_INDEPENDENCE,
                    arguments=(),
                    source="linear_independence",
                ),
                reason="All vectors must have the same dimension.",
                reason_code="dimension_mismatch",
                steps=(),
            )
        rows = [[vec_list[c][r] for c in range(len(vec_list))] for r in range(dim)]
        mat_ast = self._coerce_matrix_ast(rows)
        return self.solve(
            Query(
                operation=Operation.LINEAR_INDEPENDENCE,
                arguments=(mat_ast,),
                source="linear_independence",
            )
        )

    def matrix_in_span(
        self,
        target: Sequence[int | float | Fraction | str | Expression],
        basis_vectors: Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Check whether target vector lies in the span of basis_vectors."""
        from stepsolver.derivation.matrix_algebra import MatrixEvalFailure
        from stepsolver.derivation.matrix_decompositions import span_check_steps

        converter = SympyConverter()
        query = Query(operation=Operation.LINEAR_INDEPENDENCE, arguments=(), source="in_span")
        target_ast = self._coerce_matrix_ast([[entry] for entry in target])
        target_mat = cast("sp.Matrix", converter.matrix_from_expression(target_ast))
        basis_mats = [
            cast(
                "sp.Matrix",
                converter.matrix_from_expression(
                    self._coerce_matrix_ast([[entry] for entry in vec])
                ),
            )
            for vec in basis_vectors
        ]
        outcome = span_check_steps(target_mat, basis_mats, converter)
        if isinstance(outcome, MatrixEvalFailure):
            return UnsolvedResult(
                query=query,
                reason=outcome.reason,
                reason_code=outcome.reason_code,
                steps=outcome.steps,
            )
        return ExactResult(
            query=query,
            value=converter.to_value(outcome.value == sp.true),
            steps=outcome.steps,
        )

    def solve_linear_system_matrix(
        self,
        equations: Sequence[str],
        variables: Sequence[str],
        *,
        method: str = "gauss-jordan",
    ) -> SolveResult:
        """Solve a linear equation system using Gauss-Jordan or Cramer's rule."""
        method_id = method if method.startswith("system-") else f"system-{method}"
        eq_ast = SequenceExpression(items=tuple(parse_expression(eq) for eq in equations))
        var_ast = SequenceExpression(items=tuple(Symbol(name=Identifier(v)) for v in variables))
        query = Query(
            operation=Operation.SOLVE,
            arguments=(eq_ast, var_ast),
            source=f"solve([{', '.join(equations)}], [{', '.join(variables)}])",
        )
        return self.explain(query, method=method_id)

    def matrix_payload(self, value: MatrixValue | ExactResult) -> MatrixPayload:
        """Return structured rows/columns + ASCII/LaTeX payload for a matrix result."""
        return matrix_payload(value)

    def vector_add(
        self,
        u: Sequence[int | float | Fraction | str | Expression],
        v: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Add two vectors componentwise with steps."""
        from stepsolver.derivation.vectors import vector_add_steps

        return vector_add_steps(u, v)

    def vector_subtract(
        self,
        u: Sequence[int | float | Fraction | str | Expression],
        v: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Subtract two vectors componentwise (u - v) with steps."""
        from stepsolver.derivation.vectors import vector_subtract_steps

        return vector_subtract_steps(u, v)

    def vector_scale(
        self,
        scalar: int | float | Fraction | str | Expression,
        u: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Multiply a vector by a scalar with steps."""
        from stepsolver.derivation.vectors import vector_scale_steps

        return vector_scale_steps(scalar, u)

    def vector_components(
        self,
        p: Sequence[int | float | Fraction | str | Expression],
        q: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute displacement vector PQ = Q - P with steps."""
        from stepsolver.derivation.vectors import vector_components_steps

        return vector_components_steps(p, q)

    def vector_linear_combination(
        self,
        target: Sequence[int | float | Fraction | str | Expression],
        basis: Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Solve target = sum(a_i * u_i) for exact scalar coefficients."""
        from stepsolver.derivation.vectors import vector_linear_combination_steps

        return vector_linear_combination_steps(target, basis)

    def vector_magnitude(
        self,
        v: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute exact Euclidean norm |v| with steps."""
        from stepsolver.derivation.vectors import vector_magnitude_steps

        return vector_magnitude_steps(v)

    def vector_unit(
        self,
        v: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute exact unit vector v / |v| with steps."""
        from stepsolver.derivation.vectors import vector_unit_steps

        return vector_unit_steps(v)

    def vector_dot(
        self,
        u: Sequence[int | float | Fraction | str | Expression],
        v: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute dot product u . v with steps."""
        from stepsolver.derivation.vectors import vector_dot_steps

        return vector_dot_steps(u, v)

    def vector_cross(
        self,
        u: Sequence[int | float | Fraction | str | Expression],
        v: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute 3D cross product u x v with orthogonality verification."""
        from stepsolver.derivation.vectors import vector_cross_steps

        return vector_cross_steps(u, v)

    def vector_scalar_triple(
        self,
        u: Sequence[int | float | Fraction | str | Expression],
        v: Sequence[int | float | Fraction | str | Expression],
        w: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute 3D scalar triple product u . (v x w) with steps."""
        from stepsolver.derivation.vectors import vector_scalar_triple_steps

        return vector_scalar_triple_steps(u, v, w)

    def vector_angle(
        self,
        u: Sequence[int | float | Fraction | str | Expression],
        v: Sequence[int | float | Fraction | str | Expression],
        *,
        degrees: bool = False,
    ) -> SolveResult:
        """Compute exact angle between vectors u and v in radians or degrees."""
        from stepsolver.derivation.vectors import vector_angle_steps

        return vector_angle_steps(u, v, degrees=degrees)

    def vector_projection(
        self,
        u: Sequence[int | float | Fraction | str | Expression],
        v: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute orthogonal projection proj_v(u) and rejection u - proj_v(u)."""
        from stepsolver.derivation.vectors import vector_projection_steps

        return vector_projection_steps(u, v)

    def vector_relation(
        self,
        u: Sequence[int | float | Fraction | str | Expression],
        v: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Check whether two vectors are orthogonal, parallel, or equal."""
        from stepsolver.derivation.vectors import vector_relation_steps

        return vector_relation_steps(u, v)

    def vector_direction_cosines(
        self,
        v: Sequence[int | float | Fraction | str | Expression],
        *,
        degrees: bool = False,
    ) -> SolveResult:
        """Compute direction cosines and direction angles of a vector."""
        from stepsolver.derivation.vectors import vector_direction_cosines_steps

        return vector_direction_cosines_steps(v, degrees=degrees)

    def vector_line(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        direction: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Construct parametric, symmetric, and Cartesian forms for a 2D/3D vector line."""
        from stepsolver.derivation.vectors import vector_line_equations_steps

        return vector_line_equations_steps(point, direction)

    def vector_point_line_distance(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        line_point: Sequence[int | float | Fraction | str | Expression],
        direction: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute exact distance from point to 2D/3D vector line."""
        from stepsolver.derivation.vectors import vector_point_line_distance_steps

        return vector_point_line_distance_steps(point, line_point, direction)

    def vector_line_relation(
        self,
        p1: Sequence[int | float | Fraction | str | Expression],
        d1: Sequence[int | float | Fraction | str | Expression],
        p2: Sequence[int | float | Fraction | str | Expression],
        d2: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Classify two 2D/3D lines as coincident, parallel, intersecting, or skew."""
        from stepsolver.derivation.vectors import vector_line_relation_steps

        return vector_line_relation_steps(p1, d1, p2, d2)

    def plane_from_points(
        self,
        p1: Sequence[int | float | Fraction | str | Expression],
        p2: Sequence[int | float | Fraction | str | Expression],
        p3: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Construct Cartesian plane equation from three 3D points."""
        from stepsolver.derivation.vectors import plane_from_points_steps

        return plane_from_points_steps(p1, p2, p3)

    def point_plane_distance(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        plane_point: Sequence[int | float | Fraction | str | Expression],
        normal: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute exact distance from a 3D point to a plane."""
        from stepsolver.derivation.vectors import point_plane_distance_steps

        return point_plane_distance_steps(point, plane_point, normal)

    def point_distance(
        self,
        p1: Sequence[int | float | Fraction | str | Expression],
        p2: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute exact Euclidean distance between two points."""
        from stepsolver.derivation.coord_geometry import point_distance_steps

        return point_distance_steps(p1, p2)

    def midpoint(
        self,
        p1: Sequence[int | float | Fraction | str | Expression],
        p2: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute midpoint of two points with steps."""
        from stepsolver.derivation.coord_geometry import midpoint_steps

        return midpoint_steps(p1, p2)

    def section_point(
        self,
        p1: Sequence[int | float | Fraction | str | Expression],
        p2: Sequence[int | float | Fraction | str | Expression],
        m: int | float | Fraction | str | Expression,
        n: int | float | Fraction | str | Expression,
        *,
        internal: bool = True,
    ) -> SolveResult:
        """Apply internal or external section formula in ratio m:n."""
        from stepsolver.derivation.coord_geometry import section_formula_steps

        return section_formula_steps(p1, p2, m, n, internal=internal)

    def line_slope(
        self,
        p1: Sequence[int | float | Fraction | str | Expression],
        p2: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Compute slope of line through two 2D points."""
        from stepsolver.derivation.coord_geometry import line_slope_steps

        return line_slope_steps(p1, p2)

    def convert_line_form(
        self,
        line: str
        | Expression
        | tuple[
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
        ],
        target_form: str,
        *,
        reference_point: Sequence[int | float | Fraction | str | Expression] | None = None,
    ) -> SolveResult:
        """Convert any 2D line equation to a target standard form."""
        from stepsolver.derivation.coord_geometry import convert_line_form_steps

        return convert_line_form_steps(line, target_form, reference_point=reference_point)

    def line_from_points(
        self,
        p1: Sequence[int | float | Fraction | str | Expression],
        p2: Sequence[int | float | Fraction | str | Expression],
        *,
        form: str = "slope_intercept",
    ) -> SolveResult:
        """Construct a 2D line through two points in a specified form."""
        from stepsolver.derivation.coord_geometry import line_from_points_steps

        return line_from_points_steps(p1, p2, form=form)

    def line_from_point_slope(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        slope: int | float | Fraction | str | Expression,
        *,
        form: str = "slope_intercept",
    ) -> SolveResult:
        """Construct a 2D line from point and slope in a specified form."""
        from stepsolver.derivation.coord_geometry import line_from_point_slope_steps

        return line_from_point_slope_steps(point, slope, form=form)

    def parallel_perpendicular_line(
        self,
        line: str
        | Expression
        | tuple[
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
        ],
        through_point: Sequence[int | float | Fraction | str | Expression],
        *,
        perpendicular: bool = False,
        form: str = "slope_intercept",
    ) -> SolveResult:
        """Construct a parallel or perpendicular line through through_point."""
        from stepsolver.derivation.coord_geometry import parallel_perpendicular_line_steps

        return parallel_perpendicular_line_steps(
            line, through_point, perpendicular=perpendicular, form=form
        )

    def line_intersection_2d(
        self,
        line1: str
        | Expression
        | tuple[
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
        ],
        line2: str
        | Expression
        | tuple[
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
        ],
    ) -> SolveResult:
        """Intersect two 2D lines with parallel/coincident handling."""
        from stepsolver.derivation.coord_geometry import line_intersection_steps

        return line_intersection_steps(line1, line2)

    def point_line_distance_2d(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        line: str
        | Expression
        | tuple[
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
        ],
    ) -> SolveResult:
        """Compute exact distance from a 2D point to a 2D line."""
        from stepsolver.derivation.coord_geometry import point_line_distance_2d_steps

        return point_line_distance_2d_steps(point, line)

    def triangle_area_shoelace(
        self,
        points: Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Compute polygon/triangle area using the exact shoelace formula."""
        from stepsolver.derivation.coord_geometry import triangle_area_shoelace_steps

        return triangle_area_shoelace_steps(points)

    def points_collinear(
        self,
        points: Sequence[Sequence[int | float | Fraction | str | Expression]],
    ) -> SolveResult:
        """Check whether points are collinear in 2D or 3D."""
        from stepsolver.derivation.coord_geometry import points_collinear_steps

        return points_collinear_steps(points)

    def circle_to_general(
        self,
        center: Sequence[int | float | Fraction | str | Expression],
        radius: int | float | Fraction | str | Expression,
    ) -> SolveResult:
        """Convert center-radius circle form to general quadratic equation."""
        from stepsolver.derivation.coord_geometry import circle_to_general_steps

        return circle_to_general_steps(center, radius)

    def circle_to_center_radius(
        self,
        equation_or_coeffs: str
        | Expression
        | tuple[
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
        ],
    ) -> SolveResult:
        """Complete the square to convert general circle equation to center-radius form."""
        from stepsolver.derivation.coord_geometry import circle_to_center_radius_steps

        return circle_to_center_radius_steps(equation_or_coeffs)

    def circle_line_intersection(
        self,
        center: Sequence[int | float | Fraction | str | Expression],
        radius: int | float | Fraction | str | Expression,
        line: str
        | Expression
        | tuple[
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
        ],
    ) -> SolveResult:
        """Find intersection points between a circle and a 2D line."""
        from stepsolver.derivation.coord_geometry import circle_line_intersection_steps

        return circle_line_intersection_steps(center, radius, line)

    def circle_tangent(
        self,
        center: Sequence[int | float | Fraction | str | Expression],
        radius: int | float | Fraction | str | Expression,
        point: Sequence[int | float | Fraction | str | Expression],
    ) -> SolveResult:
        """Find tangent line(s) to a circle at a boundary point or from an exterior point."""
        from stepsolver.derivation.coord_geometry import circle_tangent_steps

        return circle_tangent_steps(center, radius, point)

    def identify_conic_with_steps(
        self,
        equation_or_coeffs: str | Expression | Sequence[float],
    ) -> tuple[ConicInfo, ExactResult]:
        """Classify a conic using Part 15 analyze_conic and return step derivation."""
        from stepsolver.derivation.coord_geometry import identify_conic_steps

        return identify_conic_steps(equation_or_coeffs)

    def cartesian_to_polar(
        self,
        x: int | float | Fraction | str | Expression,
        y: int | float | Fraction | str | Expression,
        *,
        degrees: bool = False,
    ) -> SolveResult:
        """Convert Cartesian (x, y) to polar (r, theta)."""
        from stepsolver.derivation.coord_geometry import cartesian_to_polar_steps

        return cartesian_to_polar_steps(x, y, degrees=degrees)

    def polar_to_cartesian(
        self,
        r: int | float | Fraction | str | Expression,
        theta: int | float | Fraction | str | Expression,
        *,
        degrees: bool = False,
    ) -> SolveResult:
        """Convert polar (r, theta) to Cartesian (x, y)."""
        from stepsolver.derivation.coord_geometry import polar_to_cartesian_steps

        return polar_to_cartesian_steps(r, theta, degrees=degrees)

    def cartesian_to_cylindrical(
        self,
        x: int | float | Fraction | str | Expression,
        y: int | float | Fraction | str | Expression,
        z: int | float | Fraction | str | Expression,
        *,
        degrees: bool = False,
    ) -> SolveResult:
        """Convert Cartesian (x, y, z) to cylindrical (r, theta, z)."""
        from stepsolver.derivation.coord_geometry import cartesian_to_cylindrical_steps

        return cartesian_to_cylindrical_steps(x, y, z, degrees=degrees)

    def cylindrical_to_cartesian(
        self,
        r: int | float | Fraction | str | Expression,
        theta: int | float | Fraction | str | Expression,
        z: int | float | Fraction | str | Expression,
        *,
        degrees: bool = False,
    ) -> SolveResult:
        """Convert cylindrical (r, theta, z) to Cartesian (x, y, z)."""
        from stepsolver.derivation.coord_geometry import cylindrical_to_cartesian_steps

        return cylindrical_to_cartesian_steps(r, theta, z, degrees=degrees)

    def cartesian_to_spherical(
        self,
        x: int | float | Fraction | str | Expression,
        y: int | float | Fraction | str | Expression,
        z: int | float | Fraction | str | Expression,
        *,
        degrees: bool = False,
    ) -> SolveResult:
        """Convert Cartesian (x, y, z) to spherical (rho, theta, phi)."""
        from stepsolver.derivation.coord_geometry import cartesian_to_spherical_steps

        return cartesian_to_spherical_steps(x, y, z, degrees=degrees)

    def spherical_to_cartesian(
        self,
        rho: int | float | Fraction | str | Expression,
        theta: int | float | Fraction | str | Expression,
        phi: int | float | Fraction | str | Expression,
        *,
        degrees: bool = False,
    ) -> SolveResult:
        """Convert spherical (rho, theta, phi) to Cartesian (x, y, z)."""
        from stepsolver.derivation.coord_geometry import spherical_to_cartesian_steps

        return spherical_to_cartesian_steps(rho, theta, phi, degrees=degrees)

    def translate_point(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        dx: int | float | Fraction | str | Expression,
        dy: int | float | Fraction | str | Expression,
    ) -> SolveResult:
        """Translate a 2D point by (dx, dy)."""
        from stepsolver.derivation.coord_geometry import translate_point_steps

        return translate_point_steps(point, dx, dy)

    def rotate_point(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        angle: int | float | Fraction | str | Expression,
        *,
        center: Sequence[int | float | Fraction | str | Expression] = (0, 0),
        degrees: bool = True,
    ) -> SolveResult:
        """Rotate a 2D point around center."""
        from stepsolver.derivation.coord_geometry import rotate_point_steps

        return rotate_point_steps(point, angle, center_in=center, degrees=degrees)

    def reflect_point(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        mirror: str
        | Expression
        | tuple[
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
            int | float | Fraction | str | Expression,
        ],
    ) -> SolveResult:
        """Reflect a 2D point across an axis, origin, or line."""
        from stepsolver.derivation.coord_geometry import reflect_point_steps

        return reflect_point_steps(point, mirror)

    def dilate_point(
        self,
        point: Sequence[int | float | Fraction | str | Expression],
        scale: int | float | Fraction | str | Expression,
        *,
        center: Sequence[int | float | Fraction | str | Expression] = (0, 0),
    ) -> SolveResult:
        """Dilate a 2D point by scale around center."""
        from stepsolver.derivation.coord_geometry import dilate_point_steps

        return dilate_point_steps(point, scale, center_in=center)

    def graph_vectors(
        self,
        vectors: Sequence[Sequence[float]],
        viewport: Viewport | None = None,
        *,
        tails: Sequence[Sequence[float]] | None = None,
        labels: Sequence[str] | None = None,
        show_components: bool = False,
    ) -> GraphScene:
        """Build a drawable GraphScene showing 2D or 3D vectors."""
        from stepsolver.graph_vectors import graph_vectors

        return graph_vectors(
            vectors,
            viewport,
            tails=tails,
            labels=labels,
            show_components=show_components,
        )

    def graph_vector_projection(
        self,
        u: Sequence[float],
        v: Sequence[float],
        viewport: Viewport | None = None,
    ) -> GraphScene:
        """Build a drawable GraphScene showing u, v, proj_v(u), and rejection."""
        from stepsolver.graph_vectors import graph_vector_projection

        return graph_vector_projection(u, v, viewport)

    def graph_coordinate_geometry(
        self,
        *,
        points: Sequence[tuple[float, float]] = (),
        lines: Sequence[tuple[tuple[float, float], tuple[float, float]]] = (),
        circles: Sequence[tuple[tuple[float, float], float]] = (),
        segments: Sequence[tuple[tuple[float, float], tuple[float, float]]] = (),
        viewport: Viewport | None = None,
    ) -> GraphScene:
        """Build a drawable GraphScene for lines, circles, segments, and points."""
        from stepsolver.graph_vectors import graph_coordinate_geometry

        return graph_coordinate_geometry(
            points=points,
            lines=lines,
            circles=circles,
            segments=segments,
            viewport=viewport,
        )

    def geometry_formulas(self) -> tuple[object, ...]:
        """Return all registered Part 18 geometry formulas."""
        from stepsolver.derivation.geometry_formulas import list_geometry_formulas

        return list_geometry_formulas()

    def classify_shape(
        self,
        shape_family: str,
        *,
        sides: Sequence[int | float | Fraction | str | Expression] | None = None,
        angles_deg: Sequence[int | float | Fraction | str | Expression] | None = None,
        vertices: Sequence[Sequence[int | float | Fraction | str | Expression]] | None = None,
    ) -> SolveResult:
        """Classify a triangle or quadrilateral with explained geometric reason."""
        from stepsolver.derivation.geometry_formulas import classify_shape_steps

        return classify_shape_steps(
            shape_family, sides=sides, angles_deg=angles_deg, vertices=vertices
        )

    def plane_figure(
        self,
        shape: str,
        *,
        a: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        b: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        c: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        b1: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        b2: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        base: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        height: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        width: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        side: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        d1: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        d2: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        angle_deg: int | float | Fraction | str | Expression | None = None,
        n_sides: int | None = None,
        vertices: Sequence[Sequence[int | float | Fraction | str | Expression]] | None = None,
        unit: str | None = None,
    ) -> SolveResult:
        """Compute exact & decimal perimeter and area for plane figures."""
        from stepsolver.derivation.geometry_formulas import plane_figure_steps

        return plane_figure_steps(
            shape,
            a=a,
            b=b,
            c=c,
            b1=b1,
            b2=b2,
            base=base,
            height=height,
            width=width,
            side=side,
            d1=d1,
            d2=d2,
            angle_deg=angle_deg,
            n_sides=n_sides,
            vertices=vertices,
            unit=unit,
        )

    def circle_measures(
        self,
        radius: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str],
        *,
        central_angle_deg: int | float | Fraction | str | Expression | None = None,
        unit: str | None = None,
    ) -> SolveResult:
        """Compute circumference, area, arc length, sector, chord, and segment measures."""
        from stepsolver.derivation.geometry_formulas import circle_measures_steps

        return circle_measures_steps(radius, central_angle_deg=central_angle_deg, unit=unit)

    def right_triangle(
        self,
        *,
        a: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        b: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        c: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        unit: str | None = None,
    ) -> SolveResult:
        """Solve a right triangle via the Pythagorean theorem."""
        from stepsolver.derivation.geometry_formulas import right_triangle_steps

        return right_triangle_steps(a=a, b=b, c=c, unit=unit)

    def special_triangle(
        self,
        kind: str,
        *,
        given_part: str,
        value: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str],
        unit: str | None = None,
    ) -> SolveResult:
        """Solve a 30-60-90 or 45-45-90 special right triangle."""
        from stepsolver.derivation.geometry_formulas import special_triangle_steps

        return special_triangle_steps(kind, given_part=given_part, value=value, unit=unit)

    def similar_triangles(
        self,
        sides1: Sequence[int | float | Fraction | str | Expression],
        sides2: Sequence[int | float | Fraction | str | Expression] | None = None,
        *,
        scale_factor: int | float | Fraction | str | Expression | None = None,
    ) -> SolveResult:
        """Scale or check SSS similarity and return linear/area/volume ratios."""
        from stepsolver.derivation.geometry_formulas import similar_triangles_steps

        return similar_triangles_steps(sides1, sides2, scale_factor=scale_factor)

    def solid_geometry(
        self,
        solid: str,
        *,
        radius: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        height: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        length: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        width: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        side: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        base_area: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        base_perimeter: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        slant_height: int
        | float
        | Fraction
        | str
        | Expression
        | tuple[int | float | Fraction | str | Expression, str]
        | None = None,
        unit: str | None = None,
    ) -> SolveResult:
        """Compute exact & decimal volume and surface area for 3D solids."""
        from stepsolver.derivation.geometry_formulas import solid_geometry_steps

        return solid_geometry_steps(
            solid,
            radius=radius,
            height=height,
            length=length,
            width=width,
            side=side,
            base_area=base_area,
            base_perimeter=base_perimeter,
            slant_height=slant_height,
            unit=unit,
        )

    def composite_solid(self, components: Sequence[Mapping[str, object]]) -> SolveResult:
        """Compute net volume across additive/subtractive 3D solid components."""
        from stepsolver.derivation.geometry_formulas import composite_solid_steps

        return composite_solid_steps(components)

    def solve_geometry_unknown(
        self,
        formula_id: str,
        known_values: Mapping[str, int | float | Fraction | str | Expression],
        unknown_var: str,
        target_value: int | float | Fraction | str | Expression,
    ) -> SolveResult:
        """Solve for an unknown geometric dimension from a formula equation."""
        from stepsolver.derivation.geometry_formulas import solve_geometry_unknown_steps

        return solve_geometry_unknown_steps(formula_id, known_values, unknown_var, target_value)

    def prove_geometry(self, statement: str) -> UnsolvedResult:
        """Explicitly return unsupported for out-of-scope geometry proofs."""
        from stepsolver.derivation.geometry_formulas import geometry_proof_unsupported

        return geometry_proof_unsupported(statement)

    def construct_triangle_scene(
        self,
        a: float,
        b: float,
        c: float,
        *,
        labels: tuple[str, str, str] = ("A", "B", "C"),
        viewport: Viewport | None = None,
    ) -> GraphScene:
        """Construct a deterministic SSS triangle diagram with animation steps."""
        from stepsolver.graph_geometry import construct_triangle_sss_scene

        return construct_triangle_sss_scene(a, b, c, labels=labels, viewport=viewport)

    def construct_rectangle_scene(
        self,
        width: float,
        height: float,
        *,
        viewport: Viewport | None = None,
    ) -> GraphScene:
        """Construct a deterministic rectangle diagram with ordered steps."""
        from stepsolver.graph_geometry import construct_rectangle_scene

        return construct_rectangle_scene(width, height, viewport=viewport)

    def construct_circle_scene(
        self,
        radius: float,
        *,
        central_angle_deg: float | None = None,
        viewport: Viewport | None = None,
    ) -> GraphScene:
        """Construct a deterministic circle/sector/chord diagram."""
        from stepsolver.graph_geometry import construct_circle_scene

        return construct_circle_scene(
            radius, central_angle_deg=central_angle_deg, viewport=viewport
        )

    def construct_regular_polygon_scene(
        self,
        n_sides: int,
        side: float,
        *,
        viewport: Viewport | None = None,
    ) -> GraphScene:
        """Construct a deterministic regular polygon diagram."""
        from stepsolver.graph_geometry import construct_regular_polygon_scene

        return construct_regular_polygon_scene(n_sides, side, viewport=viewport)

    def identify_sequence(
        self,
        terms: Sequence[int | float | Fraction | str | Expression],
        *,
        var: str = "n",
        start_index: int = 1,
    ) -> SolveResult:
        """Identify arithmetic, geometric, linear recurrence, or neither from listed terms."""
        from stepsolver.derivation.sequences import identify_sequence_steps

        return identify_sequence_steps(terms, var=var, start_index=start_index)

    def sequence_explicit_to_recursive(
        self,
        formula: str | Expression,
        *,
        var: str = "n",
        start_index: int = 1,
    ) -> SolveResult:
        """Convert an explicit sequence formula a_n into base case and recurrence."""
        from stepsolver.derivation.sequences import sequence_explicit_to_recursive_steps

        return sequence_explicit_to_recursive_steps(formula, var=var, start_index=start_index)

    def sequence_nth_term(
        self,
        *,
        kind: str,
        first_term: int | float | Fraction | str | Expression,
        step_param: int | float | Fraction | str | Expression,
        n: int | float | Fraction | str | Expression,
        start_index: int = 1,
    ) -> SolveResult:
        """Compute exact n-th term for arithmetic or geometric sequence."""
        from stepsolver.derivation.sequences import sequence_nth_term_steps

        return sequence_nth_term_steps(
            kind=kind,
            first_term=first_term,
            step_param=step_param,
            n=n,
            start_index=start_index,
        )

    def arithmetic_sum(
        self,
        first_term: int | float | Fraction | str | Expression,
        diff: int | float | Fraction | str | Expression,
        n: int | float | Fraction | str | Expression,
    ) -> SolveResult:
        """Compute finite arithmetic partial sum S_n."""
        from stepsolver.derivation.sequences import arithmetic_sum_steps

        return arithmetic_sum_steps(first_term, diff, n)

    def geometric_sum(
        self,
        first_term: int | float | Fraction | str | Expression,
        ratio: int | float | Fraction | str | Expression,
        n: int | float | Fraction | str | Expression,
    ) -> SolveResult:
        """Compute finite geometric partial sum S_n."""
        from stepsolver.derivation.sequences import geometric_sum_steps

        return geometric_sum_steps(first_term, ratio, n)

    def infinite_geometric_series(
        self,
        first_term: int | float | Fraction | str | Expression,
        ratio: int | float | Fraction | str | Expression,
    ) -> SolveResult:
        """Evaluate infinite geometric series with explicit |r| < 1 check."""
        from stepsolver.derivation.sequences import infinite_geometric_series_steps

        return infinite_geometric_series_steps(first_term, ratio)

    def sigma_sum(
        self,
        expression: str | Expression,
        *,
        var: str = "k",
        lower: int | float | Fraction | str | Expression = 1,
        upper: int | float | Fraction | str | Expression = "n",
    ) -> SolveResult:
        """Evaluate sigma summation closed forms (k, k^2, k^3, telescoping, or general)."""
        from stepsolver.derivation.sequences import sigma_sum_steps

        return sigma_sum_steps(expression, var=var, lower=lower, upper=upper)

    def telescoping_sum(
        self,
        expression: str | Expression,
        *,
        var: str = "k",
        lower: int | float | Fraction | str | Expression = 1,
        upper: int | float | Fraction | str | Expression = "oo",
    ) -> SolveResult:
        """Evaluate finite or infinite telescoping sum with middle-term cancellation."""
        from stepsolver.derivation.sequences import telescoping_sum_steps

        return telescoping_sum_steps(expression, var=var, lower=lower, upper=upper)

    def sequence_limit(
        self,
        expression: str | Expression,
        *,
        var: str = "n",
    ) -> SolveResult:
        """Evaluate lim_{n->oo} a_n reusing dominant-term, squeeze, ratio, and limit engine."""
        from stepsolver.derivation.sequences import sequence_limit_steps

        return sequence_limit_steps(expression, var=var)

    def solve_linear_recurrence(
        self,
        coefficients: Sequence[int | float | Fraction | str | Expression],
        initial_terms: Sequence[int | float | Fraction | str | Expression],
        *,
        var: str = "n",
        start_index: int = 0,
    ) -> SolveResult:
        """Solve constant-coefficient linear recurrence via characteristic equation."""
        from stepsolver.derivation.sequences import linear_recurrence_solve_steps

        return linear_recurrence_solve_steps(
            coefficients,
            initial_terms,
            var=var,
            start_index=start_index,
        )

    def test_series_convergence(
        self,
        term: str | Expression,
        *,
        var: str = "n",
        start_index: int = 1,
        method: str | None = None,
        comparison: str | Expression | None = None,
    ) -> SolveResult:
        """Run deterministic series convergence tests in documented strategy order (or specific test)."""
        from stepsolver.derivation.series_convergence import test_series_convergence

        _, _, _, solve_res = test_series_convergence(
            term,
            var=var,
            start_index=start_index,
            method=method,
            comparison_in=comparison,
        )
        return solve_res

    def differentiate(
        self,
        expression: str | Expression,
        *,
        var: str = "x",
        order: int = 1,
        method: str = "rules",
    ) -> SolveResult:
        """Differentiate using rules, limit definition, or logarithmic differentiation."""
        from stepsolver.derivation.calculus import differentiate_steps

        return differentiate_steps(expression, var=var, order=order, method=method, solver=self)

    def implicit_differentiate(
        self,
        equation_or_expression: str | Expression,
        *,
        x_var: str = "x",
        y_var: str = "y",
        point: tuple[int | float | Fraction | str, int | float | Fraction | str] | None = None,
    ) -> SolveResult:
        """Compute dy/dx implicitly for F(x, y) = G(x, y) or F(x, y) = 0."""
        from stepsolver.derivation.calculus import implicit_differentiation_steps

        return implicit_differentiation_steps(
            equation_or_expression, x_var=x_var, y_var=y_var, point=point
        )

    def tangent_and_normal(
        self,
        expression: str | Expression,
        point: int | float | Fraction | str | Expression,
        *,
        var: str = "x",
    ) -> SolveResult:
        """Compute tangent & normal lines at x0 linking Part 13 FunctionAnalysis."""
        from stepsolver.derivation.calculus import tangent_normal_lines_steps

        return tangent_normal_lines_steps(expression, point, var=var, solver=self)

    def critical_points(
        self,
        expression: str | Expression,
        *,
        var: str = "x",
    ) -> SolveResult:
        """Find and classify real critical points of f(x) via first & second derivatives."""
        from stepsolver.derivation.calculus import critical_points_steps

        return critical_points_steps(expression, var=var)

    def calculus_limit(
        self,
        expression: str | Expression,
        point: int | float | Fraction | str | Expression,
        *,
        var: str = "x",
        direction: str | None = None,
        require_lhopital: bool = False,
    ) -> SolveResult:
        """Evaluate Calculus I limits with indeterminate-form L'Hopital & Richardson sanity check."""
        from stepsolver.derivation.calculus import calculus_limit_steps

        return calculus_limit_steps(
            expression,
            point,
            var=var,
            direction=direction,
            require_lhopital=require_lhopital,
        )

    def check_continuity(
        self,
        expression: str | Expression,
        point: float | Fraction | str | Expression,
        *,
        var: str = "x",
    ) -> SolveResult:
        """Verify continuity at x0 and classify removable, jump, or infinite discontinuities."""
        from stepsolver.derivation.calculus import continuity_check_steps

        return continuity_check_steps(expression, point, var=var)

    def integrate_indefinite(
        self,
        expression: str | Expression,
        *,
        var: str = "x",
        method: str | None = None,
        allow_special: bool = False,
    ) -> SolveResult:
        """Compute indefinite integral + C using deterministic integration techniques."""
        from stepsolver.derivation.integrals import indefinite_integral_steps

        return indefinite_integral_steps(
            expression, var=var, method=method, allow_special=allow_special, solver=self
        )

    def integrate_definite(
        self,
        expression: str | Expression,
        lower: float | Fraction | str | Expression,
        upper: float | Fraction | str | Expression,
        *,
        var: str = "x",
    ) -> SolveResult:
        """Compute definite or improper integral with FTC, symmetry, and mpmath quadrature check."""
        from stepsolver.derivation.integrals import definite_integral_steps

        return definite_integral_steps(expression, lower, upper, var=var)

    def area_between_curves(
        self,
        f_expression: str | Expression,
        g_expression: str | Expression,
        lower: float | Fraction | str | Expression,
        upper: float | Fraction | str | Expression,
        *,
        var: str = "x",
    ) -> SolveResult:
        """Compute exact area between f and g over [lower, upper] splitting at crossings."""
        from stepsolver.derivation.integrals import area_between_curves_steps

        return area_between_curves_steps(f_expression, g_expression, lower, upper, var=var)

    def area_shading_scene(
        self,
        f_expression: str | Expression,
        lower: float | Fraction | str | Expression,
        upper: float | Fraction | str | Expression,
        *,
        g_expression: str | Expression = "0",
        var: str = "x",
        n_sample: int = 40,
    ) -> GraphScene:
        """Build Part 15 GraphScene shading the area between f and g over [lower, upper]."""
        from stepsolver.derivation.integrals import build_area_shading_scene

        return build_area_shading_scene(
            f_expression, lower, upper, g_expr=g_expression, var=var, n_sample=n_sample
        )

    def average_value(
        self,
        expression: str | Expression,
        lower: float | Fraction | str | Expression,
        upper: float | Fraction | str | Expression,
        *,
        var: str = "x",
    ) -> SolveResult:
        """Compute average value of f on [lower, upper]."""
        from stepsolver.derivation.integrals import average_value_steps

        return average_value_steps(expression, lower, upper, var=var)

    def arc_length(
        self,
        expression: str | Expression,
        lower: float | Fraction | str | Expression,
        upper: float | Fraction | str | Expression,
        *,
        var: str = "x",
    ) -> SolveResult:
        """Compute exact arc length of y = f(x) over [lower, upper]."""
        from stepsolver.derivation.integrals import arc_length_steps

        return arc_length_steps(expression, lower, upper, var=var)

    def volume_of_revolution(
        self,
        expression: str | Expression,
        lower: float | Fraction | str | Expression,
        upper: float | Fraction | str | Expression,
        *,
        g_expression: str | Expression = "0",
        var: str = "x",
        axis_value: float | Fraction | str | Expression = 0,
        method: str = "disk_washer",
    ) -> SolveResult:
        """Compute volume of revolution by disk/washer or cylindrical shell method."""
        from stepsolver.derivation.integrals import volume_of_revolution_steps

        return volume_of_revolution_steps(
            expression,
            lower,
            upper,
            g_expression=g_expression,
            var=var,
            axis_value=axis_value,
            method=method,
        )

    def taylor_series(
        self,
        expression: str | Expression,
        *,
        var: str = "x",
        center: float | Fraction | str | Expression = 0,
        order: int = 5,
        bound_point: float | Fraction | str | Expression | None = None,
    ) -> SolveResult:
        """Build Taylor/Maclaurin polynomial via derivative table with optional Lagrange remainder."""
        from stepsolver.derivation.power_series import taylor_series_steps

        return taylor_series_steps(
            expression, var=var, center=center, order=order, bound_point=bound_point
        )

    def power_series_convergence(
        self,
        coeff_expr: str | Expression,
        *,
        n_var: str = "n",
        center: float | Fraction | str | Expression = 0,
    ) -> SolveResult:
        """Compute radius & interval of convergence testing both endpoints via Part 19."""
        from stepsolver.derivation.power_series import power_series_convergence_steps

        return power_series_convergence_steps(coeff_expr, n_var=n_var, center=center)

    def power_series_operation(
        self,
        expression: str | Expression,
        *,
        op: str = "substitute",
        sub_expr: str | Expression | None = None,
        var: str = "x",
        order: int = 6,
    ) -> SolveResult:
        """Perform term-by-term substitution, differentiation, or integration on a series."""
        from stepsolver.derivation.power_series import power_series_operation_steps

        return power_series_operation_steps(
            expression, op=op, sub_expr=sub_expr, var=var, order=order
        )

    def solve_ode(
        self,
        ode: str | Expression,
        *,
        func_name: str = "y",
        var: str = "x",
    ) -> SolveResult:
        """Solve 1st/2nd-order ODE with classification, steps, and checkodesol verification."""
        from stepsolver.derivation.odes import solve_ode_steps

        return solve_ode_steps(ode, func_name=func_name, var=var)

    def solve_ode_ivp(
        self,
        ode: str | Expression,
        initial_conditions: Sequence[tuple[float | Fraction | str, float | Fraction | str]],
        *,
        func_name: str = "y",
        var: str = "x",
    ) -> SolveResult:
        """Solve an ODE initial-value problem for exact constants C1[, C2]."""
        from stepsolver.derivation.odes import solve_ode_ivp_steps

        return solve_ode_ivp_steps(ode, initial_conditions, func_name=func_name, var=var)

    def solve_ode_numeric(
        self,
        rhs_expr: str | Expression,
        x0: float,
        y0: float,
        x_end: float,
        step_size: float,
        *,
        method: str = "rk4",
        x_var: str = "x",
        y_var: str = "y",
    ) -> SolveResult:
        """Numerically approximate ODE y' = f(x, y) via Euler or RK4, labelled approximate."""
        from stepsolver.derivation.odes import euler_rk4_steps

        return euler_rk4_steps(
            rhs_expr, x0, y0, x_end, step_size, method=method, x_var=x_var, y_var=y_var
        )

    def parametric_calculus(
        self,
        x_expr: str | Expression,
        y_expr: str | Expression,
        *,
        t_var: str = "t",
        t0: float | Fraction | str | Expression | None = None,
        t_range: tuple[float | Fraction | str, float | Fraction | str] | None = None,
    ) -> SolveResult:
        """Compute parametric dy/dx, d^2y/dx^2, tangent line, and arc length."""
        from stepsolver.derivation.parametric_polar import parametric_calculus_steps

        return parametric_calculus_steps(x_expr, y_expr, t_var=t_var, t0=t0, t_range=t_range)

    def polar_calculus(
        self,
        r_expr: str | Expression,
        *,
        theta_var: str = "theta",
        theta0: float | Fraction | str | Expression | None = None,
        theta_range: tuple[float | Fraction | str, float | Fraction | str] | None = None,
    ) -> SolveResult:
        """Compute polar dy/dx slope, polar area (1/2) int r^2, and polar arc length."""
        from stepsolver.derivation.parametric_polar import polar_calculus_steps

        return polar_calculus_steps(
            r_expr, theta_var=theta_var, theta0=theta0, theta_range=theta_range
        )

    def parameterize_curve(
        self,
        kind: str,
        *,
        x0: float | Fraction | str = 0,
        y0: float | Fraction | str = 0,
        x1: float | Fraction | str = 1,
        y1: float | Fraction | str = 1,
        radius: float | Fraction | str = 1,
        a: float | Fraction | str = 2,
        b: float | Fraction | str = 1,
        expression: str | Expression | None = None,
        t_var: str = "t",
        t_range: tuple[float, float] | None = None,
    ) -> tuple[SolveResult, GraphScene]:
        """Parameterize line, circle, ellipse, or function graph and plot via Part 15."""
        from stepsolver.derivation.parametric_polar import parameterize_curve_steps

        return parameterize_curve_steps(
            kind,
            x0=x0,
            y0=y0,
            x1=x1,
            y1=y1,
            radius=radius,
            a=a,
            b=b,
            expression=expression,
            t_var=t_var,
            t_range=t_range,
        )

    def descriptive_stats(
        self,
        data: Sequence[float | Fraction],
        *,
        sample: bool = True,
        quartile_method: str = "exclusive",
        percentile: float | None = None,
        bins: int = 5,
        weights: Sequence[float | Fraction] | None = None,
    ) -> SolveResult:
        """Compute descriptive statistics, quartiles, outliers, histogram bins, box plot, and z-scores."""
        from stepsolver.derivation.statistics_prob import descriptive_stats_steps

        return descriptive_stats_steps(
            data,
            sample=sample,
            quartile_method=quartile_method,
            percentile=percentile,
            bins=bins,
            weights=weights,
        )

    def regression_correlation(
        self,
        xs: Sequence[float | Fraction],
        ys: Sequence[float | Fraction],
    ) -> SolveResult:
        """Compute Pearson correlation r and OLS least-squares regression line y_hat = m*x + b."""
        from stepsolver.derivation.statistics_prob import regression_correlation_steps

        return regression_correlation_steps(xs, ys)

    def probability(
        self,
        operation: str,
        *,
        p_a: float | Fraction | None = None,
        p_b: float | Fraction | None = None,
        p_a_and_b: float | Fraction | None = None,
        priors: Sequence[float | Fraction] | None = None,
        likelihoods: Sequence[float | Fraction] | None = None,
        target_index: int = 0,
        favorable: int | None = None,
        total: int | None = None,
    ) -> SolveResult:
        """Compute basic, complement, union, conditional probability, independence test, or Bayes rule."""
        from stepsolver.derivation.statistics_prob import probability_steps

        return probability_steps(
            operation,
            p_a=p_a,
            p_b=p_b,
            p_a_and_b=p_a_and_b,
            priors=priors,
            likelihoods=likelihoods,
            target_index=target_index,
            favorable=favorable,
            total=total,
        )

    def discrete_distribution(
        self,
        outcomes: Sequence[float | Fraction],
        probabilities: Sequence[float | Fraction],
    ) -> SolveResult:
        """Compute expected value, variance, and standard deviation of a discrete distribution."""
        from stepsolver.derivation.statistics_prob import discrete_distribution_steps

        return discrete_distribution_steps(outcomes, probabilities)

    def distribution(
        self,
        family: str,
        *,
        kind: str = "pmf",
        x_val: float | Fraction = 0,
        n: int = 1,
        p: float | Fraction = Fraction(1, 2),
        lam: float | Fraction = 1,
        mu: float | Fraction = 0,
        sigma: float | Fraction = 1,
    ) -> SolveResult:
        """Evaluate binomial, geometric, Poisson, or normal PMF/PDF and CDF."""
        from stepsolver.derivation.statistics_prob import distribution_steps

        return distribution_steps(
            family, kind=kind, x_val=x_val, n=n, p=p, lam=lam, mu=mu, sigma=sigma
        )

    def confidence_interval_z_t(
        self,
        sample_mean: float | Fraction,
        std_dev: float | Fraction,
        n: int,
        *,
        confidence: float = 0.95,
        null_mean: float | Fraction | None = None,
        use_t: bool = False,
    ) -> SolveResult:
        """Compute deterministic 1-sample z/t confidence interval and optional p-value."""
        from stepsolver.derivation.statistics_prob import confidence_interval_z_t_steps

        return confidence_interval_z_t_steps(
            sample_mean, std_dev, n, confidence=confidence, null_mean=null_mean, use_t=use_t
        )

    def solve_lp(
        self,
        spec_or_sense: "LinearProgramSpec | LPSense",
        objective: "Sequence[NumberLike] | str | Expression | None" = None,
        constraints: "Sequence[LinearConstraint | tuple[Sequence[NumberLike], str, NumberLike] | str | Expression]" = (),
        *,
        variables: "Sequence[str] | None" = None,
        non_negative: "bool | Sequence[bool]" = True,
        integer: bool = False,
        method: Literal["auto", "graphical", "simplex"] = "auto",
    ) -> SolveResult:
        """Solve a linear program via 2-variable graphical method or Two-Phase Bland's simplex."""
        from stepsolver.derivation.linear_programming import solve_lp_steps

        return solve_lp_steps(
            spec_or_sense,
            objective,
            constraints,
            variables=variables,
            non_negative=non_negative,
            integer=integer,
            method=method,
        )

    def graph_feasible_region(
        self,
        spec_or_sense: "LinearProgramSpec | LPSense",
        objective: "Sequence[NumberLike] | str | Expression | None" = None,
        constraints: "Sequence[LinearConstraint | tuple[Sequence[NumberLike], str, NumberLike] | str | Expression]" = (),
        *,
        variables: "Sequence[str] | None" = None,
        non_negative: "bool | Sequence[bool]" = True,
        viewport: "Viewport | None" = None,
    ) -> GraphScene:
        """Build a Part 15 GraphScene highlighting a 2D LP feasible region and optimum."""
        from stepsolver.derivation.linear_programming import lp_feasible_scene

        return lp_feasible_scene(
            spec_or_sense,
            objective,
            constraints,
            variables=variables,
            non_negative=non_negative,
            viewport=viewport,
        )

    def hint(
        self,
        problem: str,
        *,
        step_number: int = 1,
        level: "HintLevel" = 1,
        misconception: str | None = None,
        problem_family: str | None = None,
    ) -> "HintResponse":
        """Return a 3-level contextual hint without revealing the final answer before level 3."""
        from stepsolver.learning import hint as build_hint

        return build_hint(
            problem,
            step_number=step_number,
            level=level,
            misconception=misconception,
            problem_family=problem_family,
            solver=self,
        )

    def check_step(
        self,
        problem: str,
        previous: str,
        user_step: str,
    ) -> "StepCheckResult":
        """Check whether user_step preserves equivalence with previous and diagnose misconceptions."""
        from stepsolver.learning import check_step as run_check_step

        return run_check_step(problem, previous, user_step, solver=self)

    def practice(
        self,
        topic: "PracticeTopic" = "linear_equation",
        *,
        difficulty: "DifficultyTier" = "medium",
        seed: int | None = None,
    ) -> "PracticeProblem":
        """Generate one deterministic, non-degenerate, independently verified practice problem."""
        from stepsolver.learning import practice as generate_practice

        return generate_practice(topic, difficulty=difficulty, seed=seed, solver=self)
