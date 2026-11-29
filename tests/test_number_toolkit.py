from fractions import Fraction

from stepsolver import Number, NumberLinePoint, NumberLinePoints, Solver


def test_number_line_points_are_exposed_for_quantity_data() -> None:
    solver = Solver()
    points = solver.number_line("1/2", "3/4")

    assert isinstance(points, NumberLinePoints)
    assert len(points.points) == 2
    assert points.points[0].label == "1/2"
    assert points.points[1].label == "3/4"
    assert points.points[0].value == Number(value=Fraction(1, 2))
    assert points.points[1].value == Number(value=Fraction(3, 4))

    assert isinstance(points.points[0], NumberLinePoint)
