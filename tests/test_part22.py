"""Tests for Part 22: Power series, Taylor, ODEs + Euler/RK4, parametric and polar calculus."""

from __future__ import annotations

import math

import pytest
import sympy as sp

from stepsolver import (
    DivergentResult,
    ExactResult,
    GraphScene,
    MappingValue,
    ScalarValue,
    SequenceValue,
    Solver,
    UnsolvedResult,
    Viewport,
)
from stepsolver.ast import ApproximateNumber, Symbol
from stepsolver.derivation.parametric_polar import polar_plot_scene
from stepsolver.derivation.power_series import KNOWN_MACLAURIN_SERIES
from stepsolver.results import MathValue
from stepsolver.sympy_conversion import SympyConverter

_CONV = SympyConverter()
_ZERO = sp.Integer(0)


def _to_sym(val: MathValue) -> sp.Basic:
    assert isinstance(val, ScalarValue)
    return _CONV.to_sympy(val.expression).xreplace(
        {sp.Symbol("E", real=True): sp.E, sp.Symbol("E"): sp.E}
    )


def _map_get(mv: MappingValue, key: str) -> MathValue:
    for entry in mv.entries:
        if isinstance(entry.key, Symbol) and entry.key.name == key:
            return entry.value
    raise KeyError(key)


@pytest.fixture
def solver() -> Solver:
    """Create a fresh Solver instance for Part 22 tests."""
    return Solver()


def test_taylor_maclaurin_coefficients_endpoints_and_operations(solver: Solver) -> None:
    """Verify known series library, Taylor coefficients vs derivatives, Lagrange bound, convergence intervals, and term-by-term ops."""
    assert {"exp", "sin", "cos", "geometric", "ln1p", "atan", "binomial"} <= set(
        KNOWN_MACLAURIN_SERIES
    )
    x_sym = sp.Symbol("x", real=True)

    # Maclaurin for exp(x), sin(x), and shifted Taylor at center=1 for log(x) + Lagrange bound
    t_exp = solver.taylor_series("exp(x)", order=4, bound_point=1)
    assert isinstance(t_exp, ExactResult)
    assert isinstance(t_exp.value, MappingValue)
    assert _to_sym(_map_get(t_exp.value, "polynomial")) is not None
    expected_exp = 1 + x_sym + x_sym**2 / 2 + x_sym**3 / 6 + x_sym**4 / 24
    assert sp.simplify(_to_sym(_map_get(t_exp.value, "polynomial")) - expected_exp) == _ZERO
    coeffs = _map_get(t_exp.value, "coefficients")
    assert isinstance(coeffs, SequenceValue)
    assert len(coeffs.items) == 5
    rem = _map_get(t_exp.value, "lagrange_remainder_bound")
    assert isinstance(rem, ScalarValue)

    t_log = solver.taylor_series("log(x)", center=1, order=3)
    assert isinstance(t_log, ExactResult)
    assert isinstance(t_log.value, MappingValue)
    expected_log = (x_sym - 1) - (x_sym - 1) ** 2 / 2 + (x_sym - 1) ** 3 / 3
    assert sp.simplify(_to_sym(_map_get(t_log.value, "polynomial")) - expected_log) == _ZERO

    # Radius & interval of convergence with endpoint classification (all 4 interval shapes!)
    conv_inf = solver.power_series_convergence("1 / factorial(n)")
    assert isinstance(conv_inf, ExactResult)
    assert isinstance(conv_inf.value, MappingValue)
    assert str(
        getattr(cast_sym := _map_get(conv_inf.value, "interval"), "expression", "")
    )  # (-oo, oo)
    assert isinstance(cast_sym, ScalarValue)
    assert isinstance(cast_sym.expression, Symbol)
    assert cast_sym.expression.name == "(-oo, oo)"

    conv_zero = solver.power_series_convergence("factorial(n)")
    assert isinstance(conv_zero, ExactResult)
    assert isinstance(conv_zero.value, MappingValue)
    z_int = _map_get(conv_zero.value, "interval")
    assert isinstance(z_int, ScalarValue)
    assert isinstance(z_int.expression, Symbol)
    assert z_int.expression.name == "{0}"

    # 1 / n => (-1)^n / n at -1 converges, 1/n at +1 diverges -> [-1, 1)
    conv_half = solver.power_series_convergence("1 / n")
    assert isinstance(conv_half, ExactResult)
    assert isinstance(conv_half.value, MappingValue)
    h_int = _map_get(conv_half.value, "interval")
    assert isinstance(h_int, ScalarValue)
    assert isinstance(h_int.expression, Symbol)
    assert h_int.expression.name == "[-1, 1)"

    # 1 / n^2 => converges at both -1 and +1 -> [-1, 1]
    conv_closed = solver.power_series_convergence("1 / n^2")
    assert isinstance(conv_closed, ExactResult)
    assert isinstance(conv_closed.value, MappingValue)
    c_int = _map_get(conv_closed.value, "interval")
    assert isinstance(c_int, ScalarValue)
    assert isinstance(c_int.expression, Symbol)
    assert c_int.expression.name == "[-1, 1]"

    # Term-by-term substitution, differentiation, and integration
    s_sub = solver.power_series_operation("1 / (1 - x)", op="substitute", sub_expr="-x^2", order=4)
    assert isinstance(s_sub, ExactResult)
    assert sp.simplify(_to_sym(s_sub.value) - (1 - x_sym**2 + x_sym**4)) == _ZERO

    s_dif = solver.power_series_operation("sin(x)", op="differentiate", order=5)
    assert isinstance(s_dif, ExactResult)
    assert sp.simplify(_to_sym(s_dif.value) - (1 - x_sym**2 / 2 + x_sym**4 / 24)) == _ZERO

    s_int = solver.power_series_operation("cos(x)", op="integrate", order=4)
    assert isinstance(s_int, ExactResult)
    assert sp.simplify(_to_sym(s_int.value) - (x_sym - x_sym**3 / 6 + x_sym**5 / 120)) == _ZERO


def test_odes_analytic_ivp_numeric_order_and_direction_field(solver: Solver) -> None:
    """Verify 1st/2nd-order ODEs, IVPs solved exactly, Euler/RK4 convergence order, and Part 15 direction fields."""
    x_sym = sp.Symbol("x", real=True)
    # 1st-order: separable, linear, exact, homogeneous, Bernoulli
    ode_cases = (
        "y' = x * y",
        "y' + 2*y = exp(-x)",
        "2*x*y + (x^2 + 1)*y' = 0",
        "y' = (x + y)/x",
        "y' + y = y^2",
        "y'' - 3*y' + 2*y = 0",
        "y'' - 4*y' + 4*y = 0",
        "y'' + y = 0",
        "y'' + y = cos(2*x)",
    )
    for ode_str in ode_cases:
        res = solver.solve_ode(ode_str)
        assert isinstance(res, ExactResult), f"ODE failed: {ode_str} -> {res}"
        assert res.steps
        assert any(s.rule == "ode.verify_substitution" for s in res.steps)

    # Unsupported nonlinear 2nd-order ODE
    unsup = solver.solve_ode("y'' + sin(y) = 0")
    assert isinstance(unsup, UnsolvedResult)
    assert unsup.reason_code == "unsupported"

    # IVPs: 1st-order y(0)=2 -> 2*e^(3x); 2nd-order y(0)=1, y'(0)=0 for y'' + y = 0 -> cos(x)
    ivp1 = solver.solve_ode_ivp("y' - 3*y = 0", [(0, 2)])
    assert isinstance(ivp1, ExactResult)
    assert sp.simplify(_to_sym(ivp1.value) - 2 * sp.exp(3 * x_sym)) == _ZERO

    ivp2 = solver.solve_ode_ivp("y'' + y = 0", [(0, 1), (0, 0)])
    assert isinstance(ivp2, ExactResult)
    assert sp.simplify(_to_sym(ivp2.value) - sp.cos(x_sym)) == _ZERO

    # Numerical Euler & RK4 labelled approximate, plus convergence order O(h) vs O(h^4)
    # Solve y' = y, y(0) = 1 at x = 1 => exact y(1) = e
    exact_e = math.e
    eul_coarse = solver.solve_ode_numeric("y", 0.0, 1.0, 1.0, 0.2, method="euler")
    eul_fine = solver.solve_ode_numeric("y", 0.0, 1.0, 1.0, 0.1, method="euler")
    assert isinstance(eul_coarse, ExactResult)
    assert isinstance(eul_fine, ExactResult)
    assert isinstance(eul_coarse.value, MappingValue)
    assert isinstance(eul_fine.value, MappingValue)
    assert isinstance(_map_get(eul_coarse.value, "status"), ScalarValue)
    assert "approximate" in eul_coarse.steps[0].verification.detail
    fy_ec = _map_get(eul_coarse.value, "final_y")
    fy_ef = _map_get(eul_fine.value, "final_y")
    assert isinstance(fy_ec, ScalarValue)
    assert isinstance(fy_ec.expression, ApproximateNumber)
    assert isinstance(fy_ef, ScalarValue)
    assert isinstance(fy_ef.expression, ApproximateNumber)
    err_ec = abs(float(fy_ec.expression.text) - exact_e)
    err_ef = abs(float(fy_ef.expression.text) - exact_e)
    assert err_ec / err_ef > 1.7  # ~2x reduction for O(h)

    rk4_res = solver.solve_ode_numeric("y", 0.0, 1.0, 1.0, 0.1, method="rk4")
    assert isinstance(rk4_res, ExactResult)
    assert isinstance(rk4_res.value, MappingValue)
    fy_rk4 = _map_get(rk4_res.value, "final_y")
    assert isinstance(fy_rk4, ScalarValue)
    assert isinstance(fy_rk4.expression, ApproximateNumber)
    assert abs(float(fy_rk4.expression.text) - exact_e) < 1e-5

    # Part 15 direction field integration
    df_scene = solver.graph_direction_field(
        "y' = x - y", Viewport(x_min=-2, x_max=2, y_min=-2, y_max=2), rows=5, cols=5
    )
    assert df_scene.direction_field is not None
    assert len(df_scene.direction_field.vectors) == 25


def test_parametric_polar_and_parameterizations(solver: Solver) -> None:
    """Verify parametric derivatives, tangent lines, arc length, polar slope/area/arc length, and parameterizations."""
    t_sym = sp.Symbol("t", real=True)
    th_sym = sp.Symbol("theta", real=True)

    # Parametric parabola (t, t^2): dy/dx = 2*t, d^2y/dx^2 = 2, tangent at t=1 -> 2*(x-1)+1 = 2x-1
    p_res = solver.parametric_calculus("t", "t^2", t0=1)
    assert isinstance(p_res, ExactResult)
    assert isinstance(p_res.value, MappingValue)
    assert sp.simplify(_to_sym(_map_get(p_res.value, "dy_dx")) - 2 * t_sym) == _ZERO
    assert sp.simplify(_to_sym(_map_get(p_res.value, "d2y_dx2")) - 2) == _ZERO
    assert sp.simplify(_to_sym(_map_get(p_res.value, "slope")) - 2) == _ZERO

    # Circle parametric arc length (3*cos(t), 3*sin(t)) over [0, 2*pi] -> 6*pi
    p_arc = solver.parametric_calculus("3*cos(t)", "3*sin(t)", t_range=(0, "2*pi"))
    assert isinstance(p_arc, ExactResult)
    assert isinstance(p_arc.value, MappingValue)
    assert sp.simplify(_to_sym(_map_get(p_arc.value, "arc_length")) - 6 * sp.pi) == _ZERO

    # Polar circle r = 4: area over [0, 2*pi] = 16*pi, arc_length = 8*pi, slope dy/dx = -cos/sin
    pol = solver.polar_calculus("4", theta0="pi/4", theta_range=(0, "2*pi"))
    assert isinstance(pol, ExactResult)
    assert isinstance(pol.value, MappingValue)
    assert sp.simplify(_to_sym(_map_get(pol.value, "area")) - 16 * sp.pi) == _ZERO
    assert sp.simplify(_to_sym(_map_get(pol.value, "arc_length")) - 8 * sp.pi) == _ZERO
    assert sp.simplify(_to_sym(_map_get(pol.value, "slope_at_theta0")) + 1) == _ZERO
    assert (
        sp.simplify(_to_sym(_map_get(pol.value, "dy_dx")) + sp.cos(th_sym) / sp.sin(th_sym))
        == _ZERO
    )

    # Curve parameterizations + Part 15 plot
    for c_res, c_scene in (
        solver.parameterize_curve("line", x0=1, y0=2, x1=4, y1=8),
        solver.parameterize_curve("circle", x0=1, y0=-1, radius=3),
        solver.parameterize_curve("ellipse", a=4, b=2),
        solver.parameterize_curve("function", expression="x^2 + 1"),
    ):
        assert isinstance(c_res, ExactResult)
        assert isinstance(c_scene, GraphScene)
        assert len(c_scene.series) == 1

    ps = polar_plot_scene("1 + cos(theta)")
    assert isinstance(ps, GraphScene)
    assert len(ps.series) == 1


def test_part22_edge_and_error_branches(solver: Solver) -> None:
    """Exercise error/unsupported/vertical branches cleanly."""
    assert isinstance(solver.taylor_series("exp(x)", order=-1), UnsolvedResult)
    assert isinstance(solver.taylor_series("log(x)", center=0), UnsolvedResult)
    assert isinstance(solver.power_series_convergence("(-1)^n"), ExactResult)
    assert isinstance(solver.power_series_convergence("sin(n)"), ExactResult)
    assert isinstance(
        solver.power_series_operation("exp(x)", op="substitute", sub_expr=None), UnsolvedResult
    )
    assert isinstance(solver.power_series_operation("exp(x)", op="bad"), UnsolvedResult)
    assert isinstance(solver.solve_ode("x^2 + 1"), UnsolvedResult)
    assert isinstance(solver.solve_ode("dsolve(y(x))"), UnsolvedResult)
    assert isinstance(solver.solve_ode_ivp("x^2 + 1", [(0, 1)]), UnsolvedResult)
    assert isinstance(solver.solve_ode_ivp("y' - y = 0", [(0, 1), (0, 2)]), UnsolvedResult)
    assert isinstance(solver.solve_ode_ivp("y'' + y = 0", [(0, 1), (0, 0), (1, 1)]), UnsolvedResult)
    assert isinstance(solver.solve_ode_numeric("y", 0, 1, 0, 0.1), UnsolvedResult)
    assert isinstance(solver.solve_ode_numeric("1/y", 0, 0, 1, 0.1), UnsolvedResult)
    assert isinstance(solver.parametric_calculus("5", "t"), UnsolvedResult)
    assert isinstance(solver.parametric_calculus("cos(t)", "sin(t)", t0=0), UnsolvedResult)
    assert isinstance(solver.parametric_calculus("t", "2*t", t_range=(0, 1)), ExactResult)
    assert isinstance(solver.polar_calculus("2", theta0=0), UnsolvedResult)
    assert isinstance(
        solver.polar_calculus("sin(theta)", theta_range=(0, "pi")),
        (DivergentResult, UnsolvedResult, ExactResult),
    )
    with pytest.raises(ValueError, match="Unknown parameterization"):
        solver.parameterize_curve("spiral")
    with pytest.raises(ValueError, match="Function parameterization"):
        solver.parameterize_curve("function")
