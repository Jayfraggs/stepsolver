import pytest

from stepsolver import (
    ComplexNumber,
    ExactResult,
    NoSolutionValue,
    SequenceValue,
    SolutionDomain,
    Solver,
    format_expression,
)


@pytest.fixture
def solver() -> Solver:
    return Solver()


def test_complex_rectangular_parts_and_conjugate(solver: Solver) -> None:
    value = solver.complex_number("3+4*i")
    assert isinstance(value, ComplexNumber)
    assert format_expression(value.real) == "3"
    assert format_expression(value.imaginary) == "4"
    assert format_expression(solver.complex_conjugate("3+4*i").expression) == "3 - 4 * i"


def test_complex_modulus_and_principal_argument(solver: Solver) -> None:
    value = solver.complex_number("3+4*i")
    assert format_expression(solver.complex_modulus(value)) == "5"
    assert format_expression(solver.complex_argument(value)).startswith("atan")


def test_complex_polar_and_nth_roots(solver: Solver) -> None:
    polar = solver.complex_polar("1+i")
    assert polar.modulus == "sqrt(2)"
    assert polar.angle_expression == "pi / 4"

    roots = solver.complex_nth_roots("1", 4)
    assert len(roots.values) == 4


def test_real_and_complex_quadratic_domains(solver: Solver) -> None:
    real = solver.solve("solve(x^2 + 4 = 0, x)", domain=SolutionDomain.REAL)
    assert isinstance(real, ExactResult)
    assert isinstance(real.value, NoSolutionValue)

    complex = solver.solve("solve(x^2 + 4 = 0, x)", domain=SolutionDomain.COMPLEX)
    assert isinstance(complex, ExactResult)
    assert isinstance(complex.value, SequenceValue)
