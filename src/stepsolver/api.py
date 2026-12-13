"""Top-level functional public entrypoints for StepSolver (lazy subsystem imports)."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from stepsolver.ast import Expression, Query, SolutionDomain
    from stepsolver.graph import GraphScene, Viewport
    from stepsolver.presentation import PreviewPayload
    from stepsolver.results import (
        FunctionAnalysis,
        MathValue,
        SolveOptions,
        SolveResult,
        UnitConversionResult,
    )


def solve(
    problem: str | Query,
    *,
    domain: SolutionDomain | str | None = None,
    options: SolveOptions | None = None,
) -> SolveResult:
    """Solve ASCII math or a parsed Query with verified steps using default Solver."""
    from stepsolver.solver import Solver

    return Solver().solve(problem, domain=domain, options=options)


def solve_rows(
    rows: Sequence[str | Query],
    *,
    domain: SolutionDomain | str | None = None,
    options: SolveOptions | None = None,
) -> SolveResult:
    """Solve multiple related rows (definitions, recurrences, or equations)."""
    from stepsolver.solver import Solver

    return Solver().solve_rows(rows, domain=domain, options=options)


def preview(
    problem: str | Query,
    *,
    domain: SolutionDomain | str | None = None,
    angle_mode: str | None = None,
    options: SolveOptions | None = None,
) -> PreviewPayload:
    """Return a result-only preview payload without constructing step derivations."""
    from stepsolver.solver import Solver

    return Solver().preview(problem, domain=domain, angle_mode=angle_mode, options=options)


def explain(
    problem_or_result: str | Query | SolveResult,
    *,
    method: str | None = None,
    options: SolveOptions | None = None,
) -> SolveResult:
    """Produce a full worked derivation, optionally targeting one named method."""
    from stepsolver.solver import Solver

    return Solver().explain(problem_or_result, method=method, options=options)


def analyze_function(
    expression: str | Expression,
    *,
    options: SolveOptions | None = None,
) -> FunctionAnalysis:
    """Analyze real or complex domain and roots of a function expression."""
    from stepsolver.solver import Solver

    return Solver().analyze_function(expression, options=options)


def graph(
    expression_or_list: str | list[str],
    viewport: Viewport | None = None,
    *,
    parameters: Mapping[str, float] | None = None,
    options: SolveOptions | None = None,
) -> GraphScene:
    """Build a renderer-neutral GraphScene for one or more expressions or relations."""
    from stepsolver.solver import Solver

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
    from stepsolver.solver import Solver

    return Solver().convert(source, target_unit, options=options)


def format_latex(target: Expression | MathValue | SolveResult) -> str:
    """Render an Expression, MathValue, or SolveResult into LaTeX."""
    from typing import get_args

    from stepsolver.ast import Expression as ExpressionAlias
    from stepsolver.formatter import format_ascii
    from stepsolver.latex import format_latex_expression, format_latex_value
    from stepsolver.presentation import solve_payload
    from stepsolver.results import (
        DivergentResult,
        ExactResult,
        NumericResult,
        SingularMatrixResult,
        UndefinedResult,
        UnsolvedResult,
    )

    expr_types: tuple[type, ...] = tuple(get_args(ExpressionAlias.__value__))
    if isinstance(target, expr_types):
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
    from stepsolver.perf import clear_perf_caches

    clear_perf_caches()
    solution_set.cache_clear()
