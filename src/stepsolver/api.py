"""Top-level functional public entrypoints for StepSolver."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, get_args

from stepsolver.ast import Expression
from stepsolver.formatter import format_ascii
from stepsolver.latex import format_latex_expression, format_latex_value
from stepsolver.presentation import PreviewPayload, solve_payload
from stepsolver.results import (
    DivergentResult,
    ExactResult,
    FunctionAnalysis,
    MathValue,
    NumericResult,
    SingularMatrixResult,
    SolveOptions,
    SolveResult,
    UndefinedResult,
    UnitConversionResult,
    UnsolvedResult,
)
from stepsolver.solver import Solver

if TYPE_CHECKING:
    from collections.abc import Mapping

    from stepsolver.ast import Query, SolutionDomain
    from stepsolver.graph import GraphScene, Viewport

_EXPRESSION_TYPES: tuple[type, ...] = tuple(get_args(Expression.__value__))


def solve(
    problem: str | Query,
    *,
    domain: SolutionDomain | str | None = None,
    options: SolveOptions | None = None,
) -> SolveResult:
    """Solve ASCII math or a parsed Query with verified steps using default Solver."""
    return Solver().solve(problem, domain=domain, options=options)


def preview(
    problem: str | Query,
    *,
    domain: SolutionDomain | str | None = None,
    angle_mode: str | None = None,
    options: SolveOptions | None = None,
) -> PreviewPayload:
    """Return a result-only preview payload without constructing step derivations."""
    return Solver().preview(problem, domain=domain, angle_mode=angle_mode, options=options)


def explain(
    problem_or_result: str | Query | SolveResult,
    *,
    method: str | None = None,
    options: SolveOptions | None = None,
) -> SolveResult:
    """Produce a full worked derivation, optionally targeting one named method."""
    return Solver().explain(problem_or_result, method=method, options=options)


def analyze_function(
    expression: str | Expression,
    *,
    options: SolveOptions | None = None,
) -> FunctionAnalysis:
    """Analyze real or complex domain and roots of a function expression."""
    return Solver().analyze_function(expression, options=options)


def graph(
    expression_or_list: str | list[str],
    viewport: Viewport | None = None,
    *,
    parameters: Mapping[str, float] | None = None,
    options: SolveOptions | None = None,
) -> GraphScene:
    """Build a renderer-neutral GraphScene for one or more expressions or relations."""
    return Solver().graph(
        expression_or_list,
        viewport,
        parameters=parameters,
        options=options,
    )


def convert(
    source: str,
    target_unit: str,
    *,
    options: SolveOptions | None = None,
) -> UnitConversionResult:
    """Convert an exact quantity to a target unit with step-by-step rational reasoning."""
    return Solver().convert(source, target_unit, options=options)


def format_latex(target: Expression | MathValue | SolveResult) -> str:
    """Render an Expression, MathValue, or SolveResult into LaTeX."""
    if isinstance(target, _EXPRESSION_TYPES):
        return format_latex_expression(cast("Expression", target))
    if isinstance(
        target,
        (
            ExactResult,
            NumericResult,
            DivergentResult,
            UndefinedResult,
            SingularMatrixResult,
            UnsolvedResult,
        ),
    ):
        payload = solve_payload(target)
        return payload.result_latex if payload.result_latex is not None else format_ascii(target)
    return format_latex_value(cast("MathValue", target))


def clear_caches() -> None:
    """Clear internal engine LRU caches cleanly for memory-bounded embedding."""
    from stepsolver.derivation.equations_support import (  # ruff: ignore[import-outside-top-level]
        solution_set,
    )

    solution_set.cache_clear()
