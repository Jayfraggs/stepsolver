import pytest

from stepsolver import (
    AngleInfo,
    TriangleSolution,
    Solver,
)


@pytest.fixture
def solver() -> Solver:
    return Solver()


def test_degree_conversion_reference_and_quadrant(solver: Solver) -> None:
    angle = solver.angle_info(210, "degrees")
    assert isinstance(angle, AngleInfo)
    assert angle.quadrant == "III"
    assert angle.reference_degrees == 30
    assert angle.coterminal_degrees == 210


def test_special_angle_exact_values(solver: Solver) -> None:
    assert str(solver.trig_exact("sin", 30, "degrees")).strip() == "1/2"
    assert str(solver.trig_exact("cos", 60, "degrees")).strip() == "1/2"


def test_triangle_validation_and_area(solver: Solver) -> None:
    triangle = solver.solve_triangle(sides={"a": 3, "b": 4, "C_degrees": 90})
    assert isinstance(triangle, TriangleSolution)
    assert triangle.valid
    assert triangle.area == pytest.approx(6.0)


def test_ssa_returns_ambiguous_branches(solver: Solver) -> None:
    triangles = solver.solve_ssa(a=10, b=12, angle_a_degrees=30)
    assert len(triangles) == 2
