"""Command-line interface for StepSolver."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

from stepsolver.ast import SolutionDomain
from stepsolver.errors import LimitError, ParseError, QueryError, StepSolverError
from stepsolver.formatter import format_ascii
from stepsolver.learning import PracticeTopic, practice
from stepsolver.presentation import function_analysis_payload, preview_payload, solve_payload
from stepsolver.results import (
    DivergentResult,
    ExactResult,
    NumericResult,
    SingularMatrixResult,
    SolveOptions,
    SolveResult,
    UndefinedResult,
)
from stepsolver.schemas import error_payload
from stepsolver.solver import Solver

if TYPE_CHECKING:
    from collections.abc import Sequence

_SUBCOMMANDS = frozenset(
    {"solve", "explain", "preview", "analyze", "graph", "convert", "practice", "bench"}
)
_ERROR_EXIT_CODE = 2


def _add_common_solve_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--result-only", action="store_true", help="Return answer-only output without steps."
    )
    parser.add_argument("--domain", choices=["real", "complex"], default=None)
    parser.add_argument("--angle", choices=["radians", "degrees"], default="radians")
    parser.add_argument("--precision", type=int, default=None)
    parser.add_argument("--time-budget", type=int, default=None, dest="time_budget_ms")
    parser.add_argument("--audit", action="store_true", help="Run step quality audit diagnostics.")
    parser.add_argument("--json", action="store_true", help="Emit versioned JSON payload.")


def _options_from_args(args: argparse.Namespace) -> SolveOptions:
    dom_val = getattr(args, "domain", None)
    dom = (
        SolutionDomain.REAL
        if dom_val == "real"
        else (SolutionDomain.COMPLEX if dom_val == "complex" else None)
    )
    angle_val = str(getattr(args, "angle", "radians")).upper()
    return SolveOptions(
        mode="RESULT_ONLY" if getattr(args, "result_only", False) else "FULL",
        domain=dom,
        angle_mode="DEGREES" if angle_val == "DEGREES" else "RADIANS",
        precision=getattr(args, "precision", None),
        time_budget_ms=getattr(args, "time_budget_ms", None),
    )


def _exit_code_for_result(result: SolveResult) -> int:
    if isinstance(result, (ExactResult, NumericResult)):
        return 0
    if isinstance(result, (DivergentResult, UndefinedResult, SingularMatrixResult)):
        return 1
    return 1


def _emit_error(
    code: str,
    message: str,
    *,
    as_json: bool,
    position: int | None = None,
) -> int:
    if as_json:
        print(json.dumps(error_payload(code, message, position=position), allow_nan=False))
    else:
        print(f"Error: {message}", file=sys.stderr)
    return _ERROR_EXIT_CODE


def _error_code_for_exception(exc: Exception) -> str:
    if isinstance(exc, ParseError):
        return "parse_error"
    if isinstance(exc, QueryError):
        return "query_error"
    if isinstance(exc, LimitError):
        return "limit_error"
    return "error"


def _error_position_for_exception(exc: Exception) -> int | None:
    return exc.position if isinstance(exc, ParseError) else None


def _run_solve_like(
    subcmd: str,
    query_src: str | None,
    opts: SolveOptions,
    *,
    as_json: bool,
    audit: bool = False,
) -> int:
    source = query_src if query_src is not None else sys.stdin.read().strip()
    solver = Solver()
    try:
        result = (
            solver.explain(source, options=opts)
            if subcmd == "explain"
            else solver.solve(source, options=opts)
        )
    except (StepSolverError, ValueError) as exc:
        return _emit_error(
            _error_code_for_exception(exc),
            str(exc),
            as_json=as_json,
            position=_error_position_for_exception(exc),
        )

    if subcmd == "preview" or opts.mode == "RESULT_ONLY":
        prev = preview_payload(result)
        text = (
            json.dumps(prev.as_dict(), allow_nan=False)
            if as_json
            else (
                format_ascii(result)
                if subcmd != "preview"
                else (prev.result_latex or format_ascii(result))
            )
        )
        print(text)
        return _exit_code_for_result(result)

    if as_json:
        payload_dict = solve_payload(result).as_dict()
        if audit:
            from stepsolver.step_audit import audit_result  # ruff: ignore[import-outside-top-level]

            payload_dict["audit"] = audit_result(result).as_dict()
        print(json.dumps(payload_dict, allow_nan=False))
    else:
        print(format_ascii(result))
        if audit:
            from stepsolver.step_audit import audit_result  # ruff: ignore[import-outside-top-level]

            report = audit_result(result)
            status_lbl = "PASS" if report.passed else "FAIL"
            print(f"Audit: {status_lbl} ({report.step_count} steps)")
            for issue in report.issues:
                print(f"  - [{issue.code}] {issue.message}")
    return _exit_code_for_result(result)


def _run_analyze(expression: str, opts: SolveOptions, *, as_json: bool) -> int:
    try:
        analysis = Solver().analyze_function(expression, options=opts)
    except (StepSolverError, ValueError) as exc:
        return _emit_error(_error_code_for_exception(exc), str(exc), as_json=as_json)
    if as_json:
        print(json.dumps(function_analysis_payload(analysis), allow_nan=False))
    else:
        for finding in analysis.findings:
            print(f"{finding.kind}: {finding.status.value}: {finding.value}")
    return 0


def _run_graph(expression: str, svg_path: str | None, opts: SolveOptions, *, as_json: bool) -> int:
    from stepsolver.graph import Viewport, graph_scene_svg  # ruff: ignore[import-outside-top-level]

    try:
        scene = Solver().graph(
            expression, Viewport(x_min=-10, x_max=10, y_min=-10, y_max=10), options=opts
        )
        svg = graph_scene_svg(scene) if svg_path is not None else None
    except (OSError, StepSolverError, ValueError) as exc:
        return _emit_error(
            _error_code_for_exception(exc),
            str(exc),
            as_json=as_json,
            position=_error_position_for_exception(exc),
        )
    if svg_path is not None and svg is not None:
        try:
            Path(svg_path).write_text(svg, encoding="utf-8")
        except OSError as exc:
            return _emit_error("io_error", str(exc), as_json=as_json)
    if as_json or svg_path is None:
        print(json.dumps(scene.to_payload(), allow_nan=False))
    else:
        print(svg_path)
    return 0


def _run_convert(source: str, target_unit: str, opts: SolveOptions, *, as_json: bool) -> int:
    try:
        conv = Solver().convert(source, target_unit, options=opts)
    except (StepSolverError, ValueError) as exc:
        return _emit_error(
            _error_code_for_exception(exc),
            str(exc),
            as_json=as_json,
            position=_error_position_for_exception(exc),
        )
    if as_json:
        print(json.dumps(conv.to_payload(), allow_nan=False))
    else:
        print(f"{conv.exact_value} {conv.target_unit}")
    return 0


def _run_practice(args: argparse.Namespace, opts: SolveOptions) -> int:
    as_json = bool(args.json)
    try:
        prob = practice(
            cast("PracticeTopic", args.topic),
            difficulty=cast("Literal['easy', 'medium', 'hard']", args.difficulty),
            seed=args.seed,
            options=opts,
        )
    except (StepSolverError, TimeoutError, ValueError) as exc:
        return _emit_error(
            _error_code_for_exception(exc),
            str(exc),
            as_json=as_json,
            position=_error_position_for_exception(exc),
        )
    if as_json:
        print(json.dumps(prob.to_payload(), allow_nan=False))
    else:
        print(f"{prob.prompt} -> {prob.answer_ascii}")
    return 0


def _build_subcommand_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stepsolver", description="StepSolver CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd in ("solve", "explain", "preview"):
        p_solve = sub.add_parser(cmd)
        p_solve.add_argument("query", nargs="?")
        _add_common_solve_flags(p_solve)

    p_an = sub.add_parser("analyze")
    p_an.add_argument("expression")
    _add_common_solve_flags(p_an)

    p_gr = sub.add_parser("graph")
    p_gr.add_argument("--svg", default=None)
    p_gr.add_argument("expression")
    _add_common_solve_flags(p_gr)

    p_cv = sub.add_parser("convert")
    p_cv.add_argument("source")
    p_cv.add_argument("target_unit")
    _add_common_solve_flags(p_cv)

    p_pr = sub.add_parser("practice")
    p_pr.add_argument("--topic", default="linear_equation")
    p_pr.add_argument("--difficulty", choices=["easy", "medium", "hard"], default="medium")
    p_pr.add_argument("--seed", type=int, default=None)
    _add_common_solve_flags(p_pr)

    return parser


def _dispatch_subcommand(args: argparse.Namespace) -> int:
    opts = _options_from_args(args)
    as_json = bool(args.json)
    audit = bool(getattr(args, "audit", False))
    cmd = str(args.command)
    if cmd in {"solve", "explain", "preview"}:
        return _run_solve_like(cmd, args.query, opts, as_json=as_json, audit=audit)
    if cmd == "analyze":
        return _run_analyze(args.expression, opts, as_json=as_json)
    if cmd == "graph":
        return _run_graph(args.expression, args.svg, opts, as_json=as_json)
    if cmd == "convert":
        return _run_convert(args.source, args.target_unit, opts, as_json=as_json)
    return _run_practice(args, opts)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the StepSolver command-line interface cleanly across all subcommands."""
    raw_argv = list(argv) if argv is not None else sys.argv[1:]
    if raw_argv and raw_argv[0] == "bench":
        import stepsolver.benchmark  # ruff: ignore[import-outside-top-level]

        return stepsolver.benchmark.main(raw_argv[1:])

    if raw_argv and raw_argv[0] in _SUBCOMMANDS:
        try:
            args = _build_subcommand_parser().parse_args(raw_argv)
        except SystemExit as exc:
            return int(exc.code) if isinstance(exc.code, int) else _ERROR_EXIT_CODE
        return _dispatch_subcommand(args)

    p_default = argparse.ArgumentParser(prog="stepsolver")
    p_default.add_argument("query", nargs="?")
    _add_common_solve_flags(p_default)
    try:
        args = p_default.parse_args(raw_argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else _ERROR_EXIT_CODE
    return _run_solve_like(
        "solve",
        args.query,
        _options_from_args(args),
        as_json=bool(args.json),
        audit=bool(getattr(args, "audit", False)),
    )


if __name__ == "__main__":
    raise SystemExit(main())
