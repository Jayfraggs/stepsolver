"""Command-line interface for StepSolver."""

import argparse
import sys
from collections.abc import Sequence

from stepsolver.errors import StepSolverError
from stepsolver.formatter import format_ascii
from stepsolver.results import UnsolvedResult
from stepsolver.solver import Solver


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stepsolver",
        description="Solve an ASCII mathematical query with verified steps.",
    )
    parser.add_argument(
        "query",
        nargs="?",
        help="query such as 'integrate(sin(x), x, 0, pi)'; stdin is used when omitted",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the StepSolver command-line interface."""
    raw_argv = list(argv) if argv is not None else sys.argv[1:]
    if raw_argv and raw_argv[0] == "analyze":
        if len(raw_argv) != 2:
            print("Error: analyze requires one expression", file=sys.stderr)
            return 2
        try:
            analysis = Solver().analyze_function(raw_argv[1])
        except StepSolverError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 2
        for finding in analysis.findings:
            print(f"{finding.kind}: {finding.status.value}: {finding.value}")
        return 0

    if raw_argv and raw_argv[0] == "graph":
        if len(raw_argv) < 4 or raw_argv[1] != "--svg":
            print("Error: graph syntax is 'graph --svg out.svg expression'", file=sys.stderr)
            return 2
        output_path = raw_argv[2]
        expression = raw_argv[3]
        try:
            from stepsolver.graph import Viewport, graph_scene, graph_scene_svg

            viewport = Viewport(x_min=-10, x_max=10, y_min=-10, y_max=10)
            scene = graph_scene(expression, viewport)
            svg = graph_scene_svg(scene)
            with open(output_path, "w", encoding="utf-8") as output:
                output.write(svg)
        except (OSError, StepSolverError, ValueError) as error:
            print(f"Error: {error}", file=sys.stderr)
            return 2
        print(output_path)
        return 0

    arguments = _build_parser().parse_args(raw_argv)
    source = arguments.query
    if source is None:
        source = sys.stdin.read().strip()
    try:
        result = Solver().solve(source)
    except StepSolverError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(format_ascii(result))
    return 1 if isinstance(result, UnsolvedResult) else 0


if __name__ == "__main__":
    raise SystemExit(main())
