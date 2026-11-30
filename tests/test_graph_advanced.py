"""Comprehensive tests for Part 15 advanced graph engine capabilities."""

from __future__ import annotations

import math
import random
import time
from fractions import Fraction

import pytest

from stepsolver import (
    GraphScene,
    LinearHalfPlane,
    ParameterSet,
    ParameterSpec,
    PiecewiseBranch,
    Solver,
    Viewport,
    clip_half_planes,
    point_in_region,
)
from stepsolver.graph_eval import compile_graph_expression

_DEFAULT_VP = Viewport(x_min=-6.0, x_max=6.0, y_min=-6.0, y_max=6.0)
_FAST_SLIDER_BUDGET_MS = 100.0
_TWO_BRANCHES = 2
_TOL_COARSE = 1e-6
_TOL_FINE = 1e-9
_MIN_ASTROID_POINTS = 100
_KEYFRAME_COUNT = 5
_TX_FRAME_COUNT = 4
_DF_VECTOR_COUNT = 64
_GRID_SIZE = 5
_FOUR_POINTS = 4


@pytest.fixture
def solver() -> Solver:
    """Provide a shared Solver instance for advanced graph tests."""
    return Solver()


def test_g10_one_variable_inequalities_on_number_line(solver: Solver) -> None:
    """G-10: 1-variable inequalities map to exact number-line intervals and endpoint markers."""
    gt_scene = solver.graph("x > 2", _DEFAULT_VP)
    assert gt_scene.scene_kind == "number_line"
    assert gt_scene.number_line is not None
    assert len(gt_scene.number_line.intervals) == 1
    interval = gt_scene.number_line.intervals[0]
    assert interval.start == pytest.approx(2.0)
    assert interval.end is None
    assert interval.start_closed is False
    assert any(m.kind == "open_endpoint" and m.x == pytest.approx(2.0) for m in gt_scene.markers)

    quad_scene = solver.graph_number_line("x^2 - 4 <= 0")
    assert quad_scene.number_line is not None
    assert len(quad_scene.number_line.intervals) == 1
    q_iv = quad_scene.number_line.intervals[0]
    assert q_iv.start == pytest.approx(-2.0)
    assert q_iv.end == pytest.approx(2.0)
    assert q_iv.start_closed is True
    assert q_iv.end_closed is True
    assert {m.kind for m in quad_scene.markers} == {"closed_endpoint"}

    rat_scene = solver.graph_number_line("(x^2 - 1)/(x + 2) > 0")
    assert rat_scene.number_line is not None
    assert len(rat_scene.number_line.intervals) == _TWO_BRANCHES
    assert all(m.kind == "open_endpoint" for m in rat_scene.markers)

    sys_scene = solver.graph(["x >= -1", "x < 3"], _DEFAULT_VP)
    assert sys_scene.scene_kind == "number_line"
    assert sys_scene.number_line is not None
    assert sys_scene.number_line.intervals[0].start == pytest.approx(-1.0)
    assert sys_scene.number_line.intervals[0].end == pytest.approx(3.0)
    assert sys_scene.number_line.intervals[0].start_closed is True
    assert sys_scene.number_line.intervals[0].end_closed is False


def test_g12_implicit_circle_and_hyperbola(solver: Solver) -> None:
    """G-12: implicit relations use adaptive marching squares without y=f(x) forcing."""
    circle = solver.graph("x^2 + y^2 = 9", Viewport(x_min=-5.0, x_max=5.0, y_min=-5.0, y_max=5.0))
    assert circle.scene_kind == "implicit"
    assert len(circle.series[0].segments) == 1
    loop = circle.series[0].segments[0]
    assert loop[0] == loop[-1]
    for x, y in loop:
        assert abs(x * x + y * y - 9.0) < _TOL_COARSE

    hyperbola = solver.graph(
        "x^2 - y^2 = 1", Viewport(x_min=-5.0, x_max=5.0, y_min=-5.0, y_max=5.0)
    )
    assert len(hyperbola.series[0].segments) == _TWO_BRANCHES
    left_branch, right_branch = sorted(
        hyperbola.series[0].segments,
        key=lambda seg: sum(pt[0] for pt in seg) / len(seg),
    )
    assert all(pt[0] <= -0.99 for pt in left_branch)
    assert all(pt[0] >= 0.99 for pt in right_branch)
    for seg in hyperbola.series[0].segments:
        for x, y in seg:
            assert abs(x * x - y * y - 1.0) < _TOL_COARSE

    parabola_x = solver.graph("x = y^2", Viewport(x_min=-1.0, x_max=5.0, y_min=-3.0, y_max=3.0))
    assert parabola_x.scene_kind == "implicit"
    assert parabola_x.series[0].segments
    for seg in parabola_x.series[0].segments:
        for x, y in seg:
            assert abs(x - y * y) < _TOL_COARSE


def test_implicit_pole_does_not_create_spurious_asymptote_segment(solver: Solver) -> None:
    """Implicit sampling should reject pole jumps like 1/x - y = 0 at x=0."""
    scene = solver.graph_implicit(
        "1/x - y = 0", Viewport(x_min=-4.0, x_max=4.0, y_min=-4.0, y_max=4.0)
    )
    for seg in scene.series[0].segments:
        xs = [pt[0] for pt in seg]
        assert not (min(xs) < -0.1 and max(xs) > 0.1)


def test_exact_half_plane_clipping_and_lp_vertices(solver: Solver) -> None:
    """Exact Fraction half-plane clipping computes LP feasible polygons and boundedness."""
    planes = (
        LinearHalfPlane(
            a=Fraction(1), b=Fraction(1), c=Fraction(4), strict=False, expression="x + y <= 4"
        ),
        LinearHalfPlane(
            a=Fraction(2), b=Fraction(1), c=Fraction(6), strict=False, expression="2*x + y <= 6"
        ),
        LinearHalfPlane(
            a=Fraction(-1), b=Fraction(0), c=Fraction(0), strict=False, expression="x >= 0"
        ),
        LinearHalfPlane(
            a=Fraction(0), b=Fraction(-1), c=Fraction(0), strict=False, expression="y >= 0"
        ),
    )
    clipped = clip_half_planes(planes, Viewport(x_min=-1.0, x_max=6.0, y_min=-1.0, y_max=6.0))
    assert clipped.is_bounded is True
    assert clipped.is_empty is False
    expected_verts = {
        (Fraction(0), Fraction(0)),
        (Fraction(3), Fraction(0)),
        (Fraction(2), Fraction(2)),
        (Fraction(0), Fraction(4)),
    }
    assert set(clipped.true_vertices) == expected_verts
    assert set(clipped.clipped_vertices) == expected_verts

    scene = solver.graph(
        ["x + y <= 4", "2*x + y <= 6", "x >= 0", "y >= 0"],
        Viewport(x_min=-1.0, x_max=6.0, y_min=-1.0, y_max=6.0),
    )
    assert scene.scene_kind == "region"
    assert scene.regions[0].is_bounded is True
    assert set(scene.regions[0].exact_vertices) == {
        ("0", "0"),
        ("3", "0"),
        ("2", "2"),
        ("0", "4"),
    }

    unbounded = solver.graph(
        ["x >= 1", "y >= 2"], Viewport(x_min=0.0, x_max=5.0, y_min=0.0, y_max=5.0)
    )
    assert unbounded.regions[0].is_bounded is False
    assert unbounded.regions[0].is_empty is False
    assert unbounded.regions[0].polygons

    infeasible = solver.graph(["x + y <= 1", "x + y >= 4"], _DEFAULT_VP)
    assert infeasible.regions[0].is_empty is True
    assert infeasible.regions[0].polygons == ()

    strict_empty = solver.graph(["x <= 1", "x > 1", "y >= 0"], _DEFAULT_VP)
    assert strict_empty.regions[0].is_empty is True


def test_region_boundary_styles_and_membership_sampling(solver: Solver) -> None:
    """2D inequality regions distinguish solid/dashed boundaries and pass seeded sampling."""
    system = ["x^2 + y^2 < 9", "y >= x"]
    vp = Viewport(x_min=-4.0, x_max=4.0, y_min=-4.0, y_max=4.0)
    scene = solver.graph(system, vp)
    assert scene.scene_kind == "region"
    assert scene.series[0].line_style == "dashed"
    assert scene.series[1].line_style == "solid"
    region = scene.regions[0]
    assert region.mask_grid is not None
    assert region.polygons

    mask = region.mask_grid
    dx = (mask.x_max - mask.x_min) / mask.cols
    dy = (mask.y_max - mask.y_min) / mask.rows
    inside_count = 0
    outside_count = 0
    for r_idx, row in enumerate(mask.cells):
        ym = mask.y_min + (r_idx + 0.5) * dy
        for c_idx, inside in enumerate(row):
            xm = mask.x_min + (c_idx + 0.5) * dx
            actual = point_in_region(system, xm, ym)
            assert actual is inside
            if inside:
                inside_count += 1
            else:
                outside_count += 1
    assert inside_count > 0
    assert outside_count > 0

    rng = random.Random(42)
    linear_sys = ["x + y <= 4", "x >= 0", "y >= 0"]
    lin_scene = solver.graph(linear_sys, Viewport(x_min=-1.0, x_max=5.0, y_min=-1.0, y_max=5.0))
    poly = lin_scene.regions[0].polygons[0]
    for _ in range(40):
        px = rng.uniform(-0.5, 4.5)
        py = rng.uniform(-0.5, 4.5)
        in_poly = _point_in_convex_polygon(px, py, poly)
        # Skip points directly on boundary within floating tolerance.
        if abs(px + py - 4.0) > _TOL_COARSE and abs(px) > _TOL_COARSE and abs(py) > _TOL_COARSE:
            assert in_poly is point_in_region(linear_sys, px, py)


def _point_in_convex_polygon(
    px: float,
    py: float,
    polygon: tuple[tuple[float, float], ...],
) -> bool:
    signs: set[int] = set()
    count = len(polygon)
    for idx in range(count):
        x1, y1 = polygon[idx]
        x2, y2 = polygon[(idx + 1) % count]
        cross = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
        if abs(cross) > _TOL_FINE:
            signs.add(1 if cross > 0 else -1)
    return len(signs) <= 1


def test_piecewise_functions_per_interval_and_endpoints(solver: Solver) -> None:
    """Piecewise functions emit per-interval series and accurate open/closed endpoint markers."""
    scene = solver.graph_piecewise(
        [
            PiecewiseBranch(expression="x^2", condition="x < 0"),
            PiecewiseBranch(expression="x + 1", condition="x >= 0"),
        ],
        Viewport(x_min=-3.0, x_max=3.0, y_min=-1.0, y_max=5.0),
    )
    assert scene.scene_kind == "piecewise"
    assert len(scene.series) == _TWO_BRANCHES
    assert all(s.kind == "piecewise" and s.segments for s in scene.series)
    marker_coords = {(round(m.x, 6), round(m.y, 6), m.kind) for m in scene.markers}
    assert (0.0, 0.0, "open_endpoint") in marker_coords
    assert (0.0, 1.0, "closed_endpoint") in marker_coords

    joined = solver.graph_piecewise(
        [("x", "x <= 0"), ("x^2", "x > 0")],
        Viewport(x_min=-2.0, x_max=2.0, y_min=-2.0, y_max=4.0),
    )
    assert {(round(m.x, 6), round(m.y, 6), m.kind) for m in joined.markers} == {
        (0.0, 0.0, "closed_endpoint")
    }

    parsed_pw = solver.graph(
        "piecewise((x, x < 1), (2 - x, x > 1))",
        Viewport(x_min=-2.0, x_max=4.0, y_min=-2.0, y_max=4.0),
    )
    assert parsed_pw.scene_kind == "piecewise"
    assert any(m.kind == "open_endpoint" and m.x == pytest.approx(1.0) for m in parsed_pw.markers)

    chained_pw = solver.graph_piecewise(
        [("x", "0 <= x <= 2"), ("0", "otherwise")],
        Viewport(x_min=-1.0, x_max=3.0, y_min=-1.0, y_max=3.0),
    )
    assert len(chained_pw.series) == _TWO_BRANCHES


def test_parametric_and_polar_curves_cusps_loops_and_ranges(solver: Solver) -> None:
    """Parametric and polar curves preserve explicit parameter ranges, loops, and cusps."""
    circle = solver.graph_parametric("3*cos(t)", "3*sin(t)", 0.0, 2.0 * math.pi)
    assert circle.scene_kind == "parametric"
    assert circle.series[0].parameter_range == pytest.approx((0.0, 2.0 * math.pi))
    pts = circle.series[0].segments[0]
    assert math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < _TOL_COARSE
    assert all(abs(math.hypot(x, y) - 3.0) < _TOL_FINE for x, y in pts)

    astroid = solver.graph_parametric("cos(t)^3", "sin(t)^3", 0.0, 2.0 * math.pi)
    assert len(astroid.series[0].segments) == 1
    assert len(astroid.series[0].segments[0]) > _MIN_ASTROID_POINTS

    lissajous = solver.graph_parametric("sin(2*t)", "sin(3*t)", 0.0, 2.0 * math.pi)
    assert len(lissajous.series[0].segments) == 1

    cardioid = solver.graph_polar("1 + cos(theta)", 0.0, 2.0 * math.pi)
    assert cardioid.scene_kind == "polar"
    assert cardioid.series[0].parameter_range == pytest.approx((0.0, 2.0 * math.pi))
    c_pts = cardioid.series[0].segments[0]
    assert math.hypot(c_pts[0][0] - c_pts[-1][0], c_pts[0][1] - c_pts[-1][1]) < _TOL_COARSE

    rose = solver.graph_polar("cos(2*theta)", 0.0, 2.0 * math.pi)
    assert len(rose.series[0].segments) == 1


@pytest.mark.parametrize(
    ("equation", "expected_kind", "expected_disc_sign", "expected_ecc"),
    [
        ("x^2 + y^2 - 4*x + 6*y - 3 = 0", "circle", -1, 0.0),
        ("x^2/9 + y^2/4 = 1", "ellipse", -1, math.sqrt(5.0) / 3.0),
        ("5*x^2 - 6*x*y + 5*y^2 - 8 = 0", "ellipse", -1, math.sqrt(3.0) / 2.0),
        ("x^2/4 - y^2/9 = 1", "hyperbola", 1, math.sqrt(13.0) / 2.0),
        ("x*y = 1", "hyperbola", 1, math.sqrt(2.0)),
        ("y = 2*x^2 - 4*x + 3", "parabola", 0, 1.0),
        ("x^2 + 2*x*y + y^2 - 4*x + 4*y = 0", "parabola", 0, 1.0),
        ("x^2 - y^2 = 0", "degenerate_lines", 1, None),
        ("x^2 - 4 = 0", "degenerate_lines", 0, None),
        ("x^2 + y^2 = 0", "degenerate_point", -1, None),
        ("x^2 + y^2 + 4 = 0", "degenerate_empty", -1, None),
    ],
)
def test_conic_identification_table(
    solver: Solver,
    equation: str,
    expected_kind: str,
    expected_disc_sign: int,
    expected_ecc: float | None,
) -> None:
    """Conics identify circles, aligned/rotated ellipses/hyperbolas/parabolas, and degenerates."""
    info = solver.analyze_conic(equation)
    assert info.kind == expected_kind
    if expected_disc_sign < 0:
        assert info.discriminant < 0.0
    elif expected_disc_sign > 0:
        assert info.discriminant > 0.0
    else:
        assert abs(info.discriminant) < _TOL_FINE
    if expected_ecc is None:
        assert info.eccentricity is None
    else:
        assert info.eccentricity == pytest.approx(expected_ecc, rel=1e-6)

    scene = solver.graph_conic(equation)
    assert scene.scene_kind == "conic"
    assert scene.conic == info
    if expected_kind == "hyperbola":
        assert len(info.asymptotes) == _TWO_BRANCHES
        assert any(ann.kind == "asymptote" for ann in scene.annotations)
        assert len(scene.series[0].segments) == _TWO_BRANCHES


def test_g13_parameter_sliders_vertex_tracking_and_latency(solver: Solver) -> None:
    """G-13: slider updates reuse compiled expression, track vertex (a, b), and stay fast."""
    vp = Viewport(x_min=-6.0, x_max=6.0, y_min=-6.0, y_max=10.0)
    compiled = solver.compile_parametric_graph("y = (x - a)^2 + b", vp)
    params = ParameterSet(
        specs=(
            ParameterSpec(name="a", value=1.0, min_value=-4.0, max_value=4.0, step=0.5),
            ParameterSpec(name="b", value=-2.0, min_value=-4.0, max_value=4.0, step=0.5),
        )
    )
    scene_initial = compiled.recompute(params)
    v_markers = [m for m in scene_initial.markers if m.kind == "vertex"]
    assert len(v_markers) == 1
    assert (v_markers[0].x, v_markers[0].y) == pytest.approx((1.0, -2.0))

    updated = params.with_values({"a": -2.5, "b": 3.0})
    scene_moved = compiled.recompute(updated)
    v_moved = next(m for m in scene_moved.markers if m.kind == "vertex")
    assert (v_moved.x, v_moved.y) == pytest.approx((-2.5, 3.0))

    sweep = params.sweep("a", steps=5)
    assert len(sweep) == _KEYFRAME_COUNT

    latencies_ms: list[float] = []
    for step_idx in range(50):
        a_val = -3.0 + 6.0 * (step_idx / 49.0)
        b_val = 2.0 - 4.0 * (step_idx / 49.0)
        t0 = time.perf_counter()
        _ = compiled.recompute({"a": a_val, "b": b_val})
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
    latencies_ms.sort()
    p95_ms = latencies_ms[int(0.95 * len(latencies_ms))]
    assert p95_ms < _FAST_SLIDER_BUDGET_MS

    pair = solver.graph_scene_pair(compiled, params, updated, vp, transformation="shift")
    assert pair.before == scene_initial
    assert pair.after == scene_moved

    keyframes = solver.graph_keyframes(compiled, params, updated, vp, frames=_KEYFRAME_COUNT)
    assert len(keyframes) == _KEYFRAME_COUNT
    assert keyframes[0].t == pytest.approx(0.0)
    assert keyframes[-1].t == pytest.approx(1.0)
    assert keyframes[-1].scene == scene_moved

    tx_frames = solver.graph_transformation_keyframes(
        "x^2", vp, shift_x=2.0, shift_y=1.0, frames=_TX_FRAME_COUNT
    )
    assert len(tx_frames) == _TX_FRAME_COUNT
    assert tx_frames[-1].transformation == "shift"


def test_direction_field_and_real_fractional_power_eval(solver: Solver) -> None:
    """Direction fields evaluate slopes over a grid; real fractional powers evaluate odd roots."""
    vp = Viewport(x_min=-3.0, x_max=3.0, y_min=-3.0, y_max=3.0)
    scene = solver.graph_direction_field("dy/dx = x - y", vp, rows=8, cols=8)
    assert scene.scene_kind == "direction_field"
    assert scene.direction_field is not None
    assert len(scene.direction_field.vectors) == _DF_VECTOR_COUNT
    for vec in scene.direction_field.vectors:
        assert vec.slope == pytest.approx(vec.x - vec.y)

    pole_field = solver.graph_direction_field("y' = -x/y", vp, rows=7, cols=7)
    assert pole_field.direction_field is not None
    assert any(vec.slope is None for vec in pole_field.direction_field.vectors)

    cube_root = compile_graph_expression("x^(2/3)")
    assert cube_root(-8.0) == pytest.approx(4.0)


def test_stretch_surface_quadric_and_complex_plane(solver: Solver) -> None:
    """Stretch helpers sample 3D surfaces, classify quadrics, and build complex-plane scenes."""
    grid = solver.sample_surface_grid(
        "z = x^2 + y^2", x_range=(-2.0, 2.0), y_range=(-2.0, 2.0), nx=_GRID_SIZE, ny=_GRID_SIZE
    )
    assert len(grid.z_values) == _GRID_SIZE
    assert grid.z_values[2][2] == pytest.approx(0.0)
    assert grid.z_values[0][0] == pytest.approx(8.0)

    assert solver.classify_quadric("x^2/4 + y^2/9 + z^2/16 = 1").kind == "ellipsoid"
    assert solver.classify_quadric("x^2 + y^2 - z^2 = 1").kind == "hyperboloid_one_sheet"
    assert solver.classify_quadric("x^2 - y^2 - z^2 = 1").kind == "hyperboloid_two_sheets"
    assert solver.classify_quadric("x^2 - y^2 - z = 0").kind == "hyperbolic_paraboloid"

    roots = [1 + 0j, 0 + 1j, -1 + 0j, 0 - 1j]
    cp = solver.graph_complex_plane(roots, show_modulus_circles=True, connect_polygon=True)
    assert cp.scene_kind == "complex_plane"
    assert len(cp.markers) == _FOUR_POINTS
    assert any(s.kind == "complex_modulus" for s in cp.series)


def test_all_advanced_scenes_round_trip_json_and_deterministic_svg(solver: Solver) -> None:
    """Every advanced GraphScene serializes to JSON, round-trips, and exports deterministic SVG."""
    vp = Viewport(x_min=-5.0, x_max=5.0, y_min=-5.0, y_max=5.0)
    scenes: list[GraphScene] = [
        solver.graph("x > 1", vp),
        solver.graph("x^2 + y^2 = 9", vp),
        solver.graph(["x + y <= 4", "x >= 0", "y >= 0"], vp),
        solver.graph(["x^2 + y^2 < 9", "y >= x"], vp),
        solver.graph_piecewise([("x^2", "x < 0"), ("x + 1", "x >= 0")], vp),
        solver.graph_parametric("cos(t)", "sin(t)", 0.0, 2.0 * math.pi, vp),
        solver.graph_polar("1 + cos(theta)", 0.0, 2.0 * math.pi, vp),
        solver.graph_conic("x^2/4 - y^2/9 = 1", vp),
        solver.graph_direction_field("x - y", vp, rows=5, cols=5),
        solver.graph_complex_plane([1 + 1j, -1 - 1j], vp, show_modulus_circles=True),
    ]
    for scene in scenes:
        doc1 = solver.graph_json(scene)
        doc2 = solver.graph_json(scene)
        assert doc1 == doc2
        assert "NaN" not in doc1
        assert "Infinity" not in doc1
        assert solver.graph_from_json(doc1) == scene
        svg1 = solver.graph_svg(scene)
        svg2 = solver.graph_svg(scene)
        assert svg1 == svg2
        assert svg1.startswith("<svg")
        assert svg1.endswith("</svg>")

    region_svg = solver.graph_svg(solver.graph(["x^2 + y^2 < 9", "y >= x"], vp))
    assert "<polygon" in region_svg
    assert 'stroke-dasharray="6,4"' in region_svg

    hyperbola_svg = solver.graph_svg(solver.graph_conic("x^2/4 - y^2/9 = 1", vp))
    assert 'stroke-dasharray="4,4"' in hyperbola_svg
