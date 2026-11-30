import pytest

from stepsolver import (
    FindingStatus,
    FunctionAnalysis,
    Solver,
    format_expression,
)


@pytest.fixture
def solver() -> Solver:
    return Solver()


def test_function_analysis_returns_typed_findings(solver: Solver) -> None:
    analysis = solver.analyze_function("x^2-4")
    assert isinstance(analysis, FunctionAnalysis)
    kinds = {finding.kind for finding in analysis.findings}
    assert "domain" in kinds
    assert "roots" in kinds


def test_function_evaluation_and_composition(solver: Solver) -> None:
    evaluated = solver.evaluate_function("x^2", 3)
    assert format_expression(evaluated) == "9"
    composed = solver.compose_functions("x^2", "x+1")
    rendered = format_expression(composed)
    assert "x + 1" in rendered or "(x + 1)" in rendered


def test_cli_analyze_dispatches(capsys: pytest.CaptureFixture[str]) -> None:
    from stepsolver.cli import main

    assert main(["analyze", "x^2-4"]) == 0
    output = capsys.readouterr().out
    assert "domain: exact:" in output
    assert "roots: exact:" in output


def test_inverse_is_restricted_or_unresolved(solver: Solver) -> None:
    inverse = solver.inverse_function("x^2")
    assert inverse.status in {
        FindingStatus.unresolved,
        FindingStatus.approximate,
        FindingStatus.exact,
    }
