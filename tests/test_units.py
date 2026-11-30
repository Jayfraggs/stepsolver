from fractions import Fraction

import pytest

from stepsolver import Solver


def test_convert_speed_between_metric_units() -> None:
    result = Solver().convert("5 km/h", "m/s")

    assert result.exact_value == Fraction(25, 18)
    assert result.target_unit == "m/s"
    assert result.decimal_value == pytest.approx(1.3888888888888888)
    assert result.steps
