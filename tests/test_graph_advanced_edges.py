"""Edge-case, validation, and JSON round-trip tests for Part 15 graph modules."""

from __future__ import annotations

import math

import pytest

from stepsolver import (
    GraphScene,
    ParameterSet,
    ParameterSpec,
    Solver,
    Viewport,
    analyze_conic,
    classify_quadric,
    graph_conic,
    graph_number_line,
    graph_parametric,
    graph_piecewise,
    graph_polar,
    graph_region,
    graph_scene,
    graph_scene_from_json,
    graph_scene_json,
    parse_expression,
    point_in_region,
    sample_surface_grid,
)
from stepsolver.ast import (
    ApproximateNumber,
    Constant,
    ConstantName,
    Identifier,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.graph_eval import compile_graph_expression

_VP = Viewport(x_min=-5.0, x_max=5.0, y_min=-5.0, y_max=5.0)
_EXPECTED_TWO = 2
_EXPECTED_THREE = 3
_EXPECTED_FOUR = 4
_EXPECTED_FIVE = 5
_EXPECTED_NINE = 9


def test_graph_eval_extended_functions_and_errors() -> None:
    """Whitelisted AST evaluator handles binary functions, factorials, fractional powers, and errors."""
    assert compile_graph_expression("atan2(y, x)").evaluate({"x": 0.0, "y": 1.0}) == pytest.approx(
        math.pi / 2.0
    )
    assert compile_graph_expression("min(x, y) + max(x, y)").evaluate({"x": 2.0, "y": 5.0}) == 7.0
    assert compile_graph_expression("x!").evaluate({"x": 4.0}) == pytest.approx(24.0)
    assert compile_graph_expression("+x").evaluate({"x": 3.0}) == pytest.approx(3.0)
    assert compile_graph_expression("(-8)^(1/3)").evaluate({}) == pytest.approx(-2.0)
    assert compile_graph_expression("0^2").evaluate({}) == pytest.approx(0.0)
    assert compile_graph_expression("x^0").evaluate({"x": -3.0}) == pytest.approx(1.0)
    assert compile_graph_expression("x - 2 = 0").evaluate({"x": 5.0}) == pytest.approx(3.0)
    assert compile_graph_expression(ApproximateNumber(text="2.5")).evaluate({}) == pytest.approx(2.5)
    assert compile_graph_expression(
        UnaryExpression(operator=UnaryOperator.POSITIVE, operand=Symbol(name=Identifier("x")))
    ).evaluate({"x": 7.0}) == pytest.approx(7.0)

    c_eval = compile_graph_expression("z^2 + i - conj(z) + re(z) + im(z) + abs(z) + sin(z) + 2!")
    val = c_eval.evaluate_complex(1.0 + 2.0j)
    assert math.isfinite(val.real)
    assert math.isfinite(val.imag)
    assert compile_graph_expression(ApproximateNumber(text="1.5")).evaluate_complex(0j) == 1.5 + 0j
    assert compile_graph_expression("+a").evaluate_complex(0j, {"a": 4.0}) == 4.0 + 0j

    for bad_expr, bindings in [
        ("x", {}),
        ("(-1)^(1/2)", {}),
        ("(-1)^x", {"x": 0.5}),
        ("x!", {"x": -1.0}),
        ("foo(x)", {"x": 1.0}),
    ]:
        with pytest.raises(ValueError):
            compile_graph_expression(bad_expr).evaluate(bindings)

    with pytest.raises(ZeroDivisionError):
        compile_graph_expression("0^(-1)").evaluate({})
    with pytest.raises(ZeroDivisionError):
        compile_graph_expression("1/x").evaluate({"x": 0.0})
    with pytest.raises(ValueError):
        compile_graph_expression(Constant(name=ConstantName.INFINITY)).evaluate({})
    with pytest.raises(OverflowError):
        compile_graph_expression("exp(1000)").evaluate({})
    assert compile_graph_expression("(-8)^(-1/3)").evaluate({}) == pytest.approx(-0.5)
    assert compile_graph_expression("(-2)^(2/3)").evaluate({}) == pytest.approx(2.0 ** (2.0 / 3.0))
    assert compile_graph_expression("-z + cos(z) + exp(z)").evaluate_complex(0j) == pytest.approx(2.0 + 0j)
    with pytest.raises(ValueError):
        compile_graph_expression("y").evaluate_complex(1j)
    with pytest.raises(ZeroDivisionError):
        compile_graph_expression("1/z").evaluate_complex(0j)
    with pytest.raises(ValueError):
        compile_graph_expression("z!").evaluate_complex(1.5j)
    with pytest.raises(ValueError):
        compile_graph_expression(Constant(name=ConstantName.INFINITY)).evaluate_complex(0j)
    with pytest.raises(OverflowError):
        compile_graph_expression("exp(1000*z)").evaluate_complex(1.0 + 0j)
    with pytest.raises(ValueError):
        compile_graph_expression("foo(z)").evaluate_complex(1j)


def test_conic_coefficients_degenerate_and_validation() -> None:
    """Conic analyzer supports 6-tuple coefficients, degenerate parallel/empty, and validation."""
    circle = analyze_conic((1.0, 0.0, 1.0, 0.0, 0.0, -9.0))
    assert circle.kind == "circle"
    assert circle.center == pytest.approx((0.0, 0.0))

    empty_par = graph_conic("x^2 + 1 = 0", _VP)
    assert empty_par.conic is not None
    assert empty_par.conic.kind == "degenerate_empty"

    par_lines = graph_conic("y^2 - 4 = 0", _VP)
    assert par_lines.conic is not None
    assert par_lines.conic.kind == "degenerate_lines"
    assert len(par_lines.series[0].segments) == _EXPECTED_TWO

    y_parabola = graph_conic("x = y^2 - 2*y + 2")
    assert y_parabola.conic is not None
    assert y_parabola.conic.kind == "parabola"
    assert y_parabola.conic.vertices[0] == pytest.approx((1.0, 1.0))

    neg_parabola = graph_conic("-x^2 - y + 4 = 0", _VP)
    assert neg_parabola.conic is not None
    assert neg_parabola.conic.kind == "parabola"

    with pytest.raises(ValueError):
        analyze_conic((1.0, 0.0))
    with pytest.raises(ValueError):
        analyze_conic("x^2 + y^2 < 1")
    with pytest.raises(ValueError):
        analyze_conic("x^2 + z^2 = 1")
    with pytest.raises(ValueError):
        analyze_conic("x + y = 1")
    with pytest.raises(ValueError):
        analyze_conic("sin(x) + y^2 = 0")


def test_curves_piecewise_parametric_polar_and_ode_edges() -> None:
    """Exercise compound conditions, singletons, poles, clipping, and validation errors."""
    pw = graph_piecewise(
        [
            ("x + 1", "x < -1 or x > 2"),
            ("2", "x = 0"),
            ("-x", "x >= -1 and x <= 2"),
        ],
        _VP,
    )
    assert len(pw.series) == _EXPECTED_THREE

    with pytest.raises(ValueError):
        graph_piecewise([], _VP)
    with pytest.raises(ValueError):
        graph_piecewise([("x", "x + 1")], _VP)

    # Parametric with poles & viewport exit clipping
    tan_curve = graph_parametric("t", "tan(t)", -3.0, 3.0, _VP)
    assert len(tan_curve.series[0].segments) >= _EXPECTED_TWO

    # Polar with poles (1/theta) and negative r
    inv_polar = graph_polar("1/theta", -2.0, 2.0, _VP)
    assert inv_polar.series[0].segments

    with pytest.raises(ValueError):
        graph_parametric("t", "t", 2.0, 1.0)
    with pytest.raises(ValueError):
        graph_polar("1", 3.0, 1.0)

    solver = Solver()
    with pytest.raises(ValueError):
        solver.graph_direction_field("x - y", _VP, rows=0, cols=5)
    df_ast = solver.graph_direction_field(parse_expression("y = x + y"), _VP, rows=4, cols=4)
    assert df_ast.direction_field is not None


def test_regions_and_number_line_edge_cases() -> None:
    """Exercise degenerate half-planes, singleton number lines, and region error checks."""
    nl_eq = graph_number_line("x^2 = 4")
    assert nl_eq.number_line is not None
    assert len(nl_eq.number_line.intervals) == _EXPECTED_TWO

    nl_empty = graph_number_line("x^2 < -1", _VP)
    assert nl_empty.number_line is not None
    assert nl_empty.number_line.intervals == ()

    # Trivial tautology / contradiction linear constraints with a=0, b=0
    taut = graph_region(["0*x + 0*y <= 1", "x >= 0", "y >= 0"], _VP)
    assert taut.regions[0].is_empty is False
    contra = graph_region(["0*x + 0*y < 0", "x >= 0"], _VP)
    assert contra.regions[0].is_empty is True

    # Point-in-region checks on equality & undefined evaluation
    assert point_in_region("x + y = 3", 1.0, 2.0) is True
    assert point_in_region("x + y = 3", 1.0, 1.0) is False
    assert point_in_region("1/x > 0", 0.0, 0.0) is False
    assert point_in_region("x > 0", -1.0) is False
    assert point_in_region("x <= 2", 2.0) is True

    with pytest.raises(ValueError):
        graph_region([], _VP)
    with pytest.raises(ValueError):
        graph_region("x + y", _VP)


def test_parameter_set_keyframes_and_validation() -> None:
    """Exercise ParameterSet validation, sweeps, non-quadratic slider recompute, and keyframes."""
    ps = ParameterSet(
        specs=(ParameterSpec(name="k", value=0.0, min_value=-1.0, max_value=1.0, step=0.5),)
    )
    assert ps.get("k").value == 0.0
    assert len(ps.sweep("k")) == _EXPECTED_FIVE

    with pytest.raises(ValueError):
        ParameterSpec(name="", value=0.0, min_value=0.0, max_value=1.0)
    with pytest.raises(ValueError):
        ParameterSpec(name="a", value=0.0, min_value=0.0, max_value=1.0, step=0.0)
    with pytest.raises(ValueError):
        ParameterSpec(name="a", value=0.0, min_value=2.0, max_value=1.0)
    with pytest.raises(ValueError):
        ParameterSpec(name="a", value=5.0, min_value=0.0, max_value=1.0)
    with pytest.raises(ValueError):
        ParameterSet(
            specs=(
                ParameterSpec(name="a", value=0.0, min_value=-1.0, max_value=1.0),
                ParameterSpec(name="a", value=0.0, min_value=-1.0, max_value=1.0),
            )
        )
    with pytest.raises(KeyError):
        ps.get("missing")
    with pytest.raises(KeyError):
        ps.with_value("missing", 0.0)
    with pytest.raises(ValueError):
        ps.sweep("k", steps=1)

    solver = Solver()
    trig_compiled = solver.compile_parametric_graph("k / (x - 1)", _VP)
    trig_scene = trig_compiled.recompute({"k": 2.0})
    assert trig_scene.markers == ()
    assert len(trig_scene.series[0].segments) >= _EXPECTED_TWO

    assert solver.compile_parametric_graph("x^2 = y", _VP).recompute({}).series[0].segments
    with pytest.raises(ValueError):
        solver.compile_parametric_graph("y < x", _VP)
    with pytest.raises(ValueError):
        solver.graph_transformation_keyframes("x^2", _VP, frames=1)
    with pytest.raises(ValueError):
        solver.graph_keyframes("x^2", {}, {}, _VP, frames=1)

    tx = solver.graph_transformation_keyframes(
        "1/(x - 1)",
        _VP,
        shift_x=1.0,
        scale_x=2.0,
        scale_y=2.0,
        reflect_x=True,
        reflect_y=True,
        frames=3,
    )
    assert len(tx) == _EXPECTED_THREE
    assert tx[-1].transformation == "shift+stretch+reflect"


def test_stretch_cylinders_cone_surface_and_json_round_trip() -> None:
    """Exercise remaining quadric classes, surface grid errors, and full GraphScene JSON round-trip."""
    assert classify_quadric("x^2 + y^2 - z^2 = 0").kind == "elliptic_cone"
    assert classify_quadric("x^2 + y^2 - 4 = 0").kind == "elliptic_cylinder"
    assert classify_quadric("x^2 - y^2 - 4 = 0").kind == "hyperbolic_cylinder"
    assert classify_quadric("x^2 - z = 0").kind == "parabolic_cylinder"
    assert classify_quadric("x^2 + y^2 + z^2 + 4 = 0").kind == "degenerate_empty"
    assert classify_quadric("2*x^2 + 2*x*y + 2*y^2 + z^2 = 1").kind == "ellipsoid"
    assert classify_quadric("x^2 + y^2 - z = 0").kind == "elliptic_paraboloid"

    with pytest.raises(ValueError):
        classify_quadric("x + y + z = 1")
    with pytest.raises(ValueError):
        sample_surface_grid("x^2", nx=1, ny=5)
    with pytest.raises(ValueError):
        sample_surface_grid("x^2", x_range=(2.0, 1.0))
    with pytest.raises(ValueError):
        sample_surface_grid("x^2 = y^2")

    grid_rhs = sample_surface_grid("x^2 + y^2 = z", nx=3, ny=3)
    assert len(grid_rhs.z_values) == _EXPECTED_THREE

    grid = sample_surface_grid("1/x", x_range=(-1.0, 1.0), y_range=(-1.0, 1.0), nx=3, ny=3)
    assert grid.z_values[0][1] is None

    quad = classify_quadric("x^2 + y^2 + z^2 = 1")
    full_scene = GraphScene(
        version=1,
        viewport=_VP,
        series=(),
        markers=(),
        annotations=(),
        surface_grid=grid,
        quadric=quad,
    )
    assert graph_scene_from_json(graph_scene_json(full_scene)) == full_scene

    explicit_y = graph_scene("y = x^2", _VP)
    assert explicit_y.scene_kind == "function"
    assert explicit_y.series[0].segments

    with pytest.raises(ValueError):
        Viewport(x_min=2.0, x_max=1.0, y_min=0.0, y_max=1.0)
    with pytest.raises(ValueError):
        graph_scene([], _VP)
    with pytest.raises(ValueError):
        graph_scene_from_json('{"version": 99}')
