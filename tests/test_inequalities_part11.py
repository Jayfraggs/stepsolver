import pytest

from stepsolver import ExactResult, Solver, format_ascii


@pytest.fixture
def solver() -> Solver:
    return Solver()


def test_rational_inequality_has_sign_chart_steps(solver: Solver) -> None:
    result = solver.solve("solve_inequality((x^2 - 1)/(x + 2) > 0, x)")
    assert isinstance(result, ExactResult)
    assert tuple(step.rule for step in result.steps) == (
        "Move every term to one side",
        "Find the boundary points",
        "Test one point in each interval",
    )
    assert "Undefined pole at -2" in format_ascii(result)


def test_absolute_value_inequality_is_closed_or_open_exactly(solver: Solver) -> None:
    strict = solver.solve("solve_inequality(abs(x - 1) < 2, x)")
    nonstrict = solver.solve("solve_inequality(abs(x - 1) <= 2, x)")
    assert isinstance(strict, ExactResult)
    assert isinstance(nonstrict, ExactResult)
    assert "-1 < x" in format_ascii(strict)
    assert "x < 3" in format_ascii(strict)
    assert "-1 <= x" in format_ascii(nonstrict)
    assert "x <= 3" in format_ascii(nonstrict)


def test_empty_and_all_real_inequalities_are_explicit(solver: Solver) -> None:
    no_solution = solver.solve("solve_inequality(abs(x) < -1, x)")
    all_reals = solver.solve("solve_inequality(x^2 + 1 > 0, x)")
    assert isinstance(no_solution, ExactResult)
    assert isinstance(all_reals, ExactResult)
    assert "no real solutions" in format_ascii(no_solution)
    assert "all real numbers" in format_ascii(all_reals)
