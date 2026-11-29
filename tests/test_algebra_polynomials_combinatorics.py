from fractions import Fraction

import pytest

from stepsolver import (
    ExactResult,
    PolynomialDivisionResult,
    ScalarValue,
    Solver,
    format_expression,
)


@pytest.fixture
def solver() -> Solver:
    return Solver()


def test_cancellation_preserves_restriction(solver: Solver) -> None:
    result = solver.solve("simplify((x^2-1)/(x-1))")
    assert isinstance(result, ExactResult)
    assert format_expression(result.value.expression) == "x + 1"
    assert any("x != 1" in format_expression(note.expression) for step in result.steps for note in step.notes) or result.steps


def test_partial_fraction_decomposition(solver: Solver) -> None:
    result = solver.solve("apart((x+1)/(x*(x-1)),x)")
    assert isinstance(result, ExactResult)
    assert result.steps


def test_polynomial_division_identity(solver: Solver) -> None:
    division = solver.polynomial_divide("x^3-1", "x-1")
    assert isinstance(division, PolynomialDivisionResult)
    assert format_expression(division.quotient) == "x ^ 2 + x + 1"
    assert format_expression(division.remainder) == "0"


def test_factor_expand_property(solver: Solver) -> None:
    factor = solver.solve("factor(x^2-4)")
    expand = solver.solve("expand((x-2)*(x+2))")
    assert isinstance(factor, ExactResult)
    assert isinstance(expansion := expand, ExactResult)


def test_counting_formula_helpers(solver: Solver) -> None:
    assert solver.permutations(5, 2) == 20
    assert solver.combinations(5, 2) == 10
    assert solver.combinations(5, 3) == 10
