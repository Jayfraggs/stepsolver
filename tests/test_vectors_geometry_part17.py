"""Comprehensive tests for Part 17: Vectors, Coordinate Geometry, and Scene Data."""

from __future__ import annotations

import random
from collections.abc import Callable
from fractions import Fraction
from typing import cast

import pytest
import sympy as sp

from stepsolver import (
    BooleanValue,
    ExactResult,
    GraphScene,
    MappingValue,
    NoSolutionValue,
    ScalarValue,
    SequenceValue,
    Solver,
    SolveResult,
    UndefinedResult,
    UniversalSolutionValue,
    UnsolvedResult,
    VectorSceneData,
    graph_scene_from_json,
    graph_scene_json,
    graph_scene_svg,
)
from stepsolver.ast import Symbol
from stepsolver.results import MathValue
from stepsolver.sympy_conversion import SympyConverter

_TWO = 2
_THREE = 3
_FOUR = 4
_ZERO = sp.Integer(0)
_CONV = SympyConverter()


def _to_sympy_val(val: MathValue) -> sp.Basic:
    assert isinstance(val, ScalarValue)
    return sp.simplify(_CONV.to_sympy(val.expression))


def _vec_sympy(res: ExactResult) -> list[sp.Basic]:
    assert isinstance(res.value, SequenceValue)
    return [_to_sympy_val(item) for item in res.value.items]


def _sym_name(val: MathValue) -> str:
    assert isinstance(val, ScalarValue)
    assert isinstance(val.expression, Symbol)
    return str(val.expression.name)


def _map_get(mapping: MappingValue, key: str) -> MathValue:
    for entry in mapping.entries:
        if isinstance(entry.key, Symbol) and str(entry.key.name) == key:
            return entry.value
    raise KeyError(key)


@pytest.fixture
def solver() -> Solver:
    """Return a clean Solver instance."""
    return Solver()


def test_vector_arithmetic_components_linear_combinations_and_norms(solver: Solver) -> None:
    """Vector arithmetic, PQ components, linear combinations, magnitude, and normalization."""
    add_res = solver.vector_add([1, Fraction(1, 2), -2], [3, Fraction(3, 2), 5])
    assert isinstance(add_res, ExactResult)
    assert add_res.steps
    assert _vec_sympy(add_res) == [sp.Integer(4), sp.Integer(2), sp.Integer(3)]

    sub_res = solver.vector_subtract([5, 1], [2, 4])
    assert isinstance(sub_res, ExactResult)
    assert _vec_sympy(sub_res) == [sp.Integer(3), sp.Integer(-3)]

    scale_res = solver.vector_scale(Fraction(2, 3), [3, -6, 9])
    assert isinstance(scale_res, ExactResult)
    assert _vec_sympy(scale_res) == [sp.Integer(2), sp.Integer(-4), sp.Integer(6)]

    comp_res = solver.vector_components([1, 2, 3], [4, 0, 5])
    assert isinstance(comp_res, ExactResult)
    assert _vec_sympy(comp_res) == [sp.Integer(3), sp.Integer(-2), sp.Integer(2)]

    lc_res = solver.vector_linear_combination([7, 4], [[1, 2], [3, -1]])
    assert isinstance(lc_res, ExactResult)
    assert lc_res.steps
    assert _vec_sympy(lc_res) == [sp.Rational(19, 7), sp.Rational(10, 7)]

    lc_none = solver.vector_linear_combination([1, 0, 1], [[1, 0, 0], [0, 1, 0]])
    assert isinstance(lc_none, ExactResult)
    assert isinstance(lc_none.value, NoSolutionValue)

    mag_res = solver.vector_magnitude([3, 4])
    assert isinstance(mag_res, ExactResult)
    assert isinstance(mag_res.value, ScalarValue)
    assert _to_sympy_val(mag_res.value) == sp.Integer(5)

    unit_res = solver.vector_unit([3, 4])
    assert isinstance(unit_res, ExactResult)
    assert _vec_sympy(unit_res) == [sp.Rational(3, 5), sp.Rational(4, 5)]


def test_vector_products_angles_projections_relations_and_cosines(solver: Solver) -> None:
    """Dot, cross, scalar triple product, exact angles, projections, relations, direction cosines."""
    dot_res = solver.vector_dot([1, -2, 3], [4, 5, -1])
    assert isinstance(dot_res, ExactResult)
    assert isinstance(dot_res.value, ScalarValue)
    assert _to_sympy_val(dot_res.value) == sp.Integer(-9)

    cross_res = solver.vector_cross([1, 2, 3], [4, 5, 6])
    assert isinstance(cross_res, ExactResult)
    assert _vec_sympy(cross_res) == [sp.Integer(-3), sp.Integer(6), sp.Integer(-3)]

    stp_res = solver.vector_scalar_triple([1, 0, 0], [0, 2, 0], [0, 0, 3])
    assert isinstance(stp_res, ExactResult)
    assert isinstance(stp_res.value, ScalarValue)
    assert _to_sympy_val(stp_res.value) == sp.Integer(6)

    ang_deg = solver.vector_angle([1, 0], [1, "sqrt(3)"], degrees=True)
    assert isinstance(ang_deg, ExactResult)
    assert isinstance(ang_deg.value, ScalarValue)
    assert _to_sympy_val(ang_deg.value) == sp.Integer(60)

    ang_rad = solver.vector_angle([1, 0], [0, 1], degrees=False)
    assert isinstance(ang_rad, ExactResult)
    assert isinstance(ang_rad.value, ScalarValue)
    assert sp.simplify(_to_sympy_val(ang_rad.value) - sp.pi / 2) == _ZERO

    proj_res = solver.vector_projection([3, 4], [1, 0])
    assert isinstance(proj_res, ExactResult)
    assert isinstance(proj_res.value, MappingValue)
    proj_vec = cast("SequenceValue", _map_get(proj_res.value, "projection"))
    rej_vec = cast("SequenceValue", _map_get(proj_res.value, "rejection"))
    assert [_to_sympy_val(x) for x in proj_vec.items] == [sp.Integer(3), _ZERO]
    assert [_to_sympy_val(x) for x in rej_vec.items] == [_ZERO, sp.Integer(4)]

    orth_rel = solver.vector_relation([2, -1], [1, 2])
    assert isinstance(orth_rel, ExactResult)
    assert isinstance(orth_rel.value, MappingValue)
    assert _sym_name(_map_get(orth_rel.value, "orthogonal")) == "true"

    par_rel = solver.vector_relation([2, -4, 6], [-1, 2, -3])
    assert isinstance(par_rel, ExactResult)
    assert isinstance(par_rel.value, MappingValue)
    assert _sym_name(_map_get(par_rel.value, "parallel")) == "true"
    assert _to_sympy_val(_map_get(par_rel.value, "parallel_scalar")) == sp.Integer(-2)

    cos_res = solver.vector_direction_cosines([1, 1, 1], degrees=False)
    assert isinstance(cos_res, ExactResult)
    assert isinstance(cos_res.value, MappingValue)
    cosines = cast("SequenceValue", _map_get(cos_res.value, "cosines"))
    sq_sum = sum((_to_sympy_val(c) ** 2 for c in cosines.items), _ZERO)
    assert sp.simplify(sq_sum - 1) == _ZERO


def test_vector_lines_planes_and_3d_relations(solver: Solver) -> None:
    """2D/3D vector line equations, line-line relations, point-line distance, and 3D planes."""
    line2 = solver.vector_line([1, 2], [3, 4])
    assert isinstance(line2, ExactResult)
    assert isinstance(line2.value, MappingValue)
    assert _map_get(line2.value, "cartesian") is not None

    line3 = solver.vector_line([1, 0, -1], [2, 0, 3])
    assert isinstance(line3, ExactResult)
    assert isinstance(line3.value, MappingValue)
    sym_forms = cast("SequenceValue", _map_get(line3.value, "symmetric"))
    assert len(sym_forms.items) == _THREE

    pl_dist = solver.vector_point_line_distance([0, 0, 1], [0, 0, 0], [1, 0, 0])
    assert isinstance(pl_dist, ExactResult)
    assert isinstance(pl_dist.value, MappingValue)
    assert _to_sympy_val(_map_get(pl_dist.value, "distance")) == sp.Integer(1)

    inter_rel = solver.vector_line_relation([0, 0, 0], [1, 1, 0], [2, 0, 0], [0, 1, 0])
    assert isinstance(inter_rel, ExactResult)
    assert isinstance(inter_rel.value, MappingValue)
    assert _sym_name(_map_get(inter_rel.value, "relation")) == "intersecting"
    pt = cast("SequenceValue", _map_get(inter_rel.value, "intersection"))
    assert [_to_sympy_val(x) for x in pt.items] == [sp.Integer(2), sp.Integer(2), sp.Integer(0)]

    skew_rel = solver.vector_line_relation([0, 0, 0], [1, 0, 0], [0, 0, 3], [0, 1, 0])
    assert isinstance(skew_rel, ExactResult)
    assert isinstance(skew_rel.value, MappingValue)
    assert _sym_name(_map_get(skew_rel.value, "relation")) == "skew"
    assert _to_sympy_val(_map_get(skew_rel.value, "distance")) == sp.Integer(3)

    coinc_rel = solver.vector_line_relation([0, 0], [1, 2], [2, 4], [2, 4])
    assert isinstance(coinc_rel, ExactResult)
    assert isinstance(coinc_rel.value, MappingValue)
    assert _sym_name(_map_get(coinc_rel.value, "relation")) == "coincident"

    par_lines = solver.vector_line_relation([0, 0], [1, 0], [0, 5], [2, 0])
    assert isinstance(par_lines, ExactResult)
    assert isinstance(par_lines.value, MappingValue)
    assert _sym_name(_map_get(par_lines.value, "relation")) == "parallel"
    assert _to_sympy_val(_map_get(par_lines.value, "distance")) == sp.Integer(5)

    plane = solver.plane_from_points([1, 0, 0], [0, 1, 0], [0, 0, 1])
    assert isinstance(plane, ExactResult)
    assert isinstance(plane.value, MappingValue)
    assert _map_get(plane.value, "equation") is not None

    p_plane = solver.point_plane_distance([2, 2, 2], [1, 0, 0], [1, 1, 1])
    assert isinstance(p_plane, ExactResult)
    assert isinstance(p_plane.value, MappingValue)
    assert sp.simplify(_to_sympy_val(_map_get(p_plane.value, "distance")) - 5 / sp.sqrt(sp.Integer(3))) == _ZERO


def test_vector_property_identities_and_degenerate_cases(solver: Solver) -> None:
    """Property checks on random 3D vectors and degenerate/error handling."""
    rng = random.Random(1701)
    for _ in range(10):
        u = [rng.randint(-5, 5) for _ in range(_THREE)]
        v = [rng.randint(-5, 5) for _ in range(_THREE)]
        if u == [0, 0, 0]:
            u = [1, 2, -1]
        if v == [0, 0, 0]:
            v = [2, -1, 3]

        cross_res = solver.vector_cross(u, v)
        assert isinstance(cross_res, ExactResult)
        w = _vec_sympy(cross_res)
        # u . (u x v) = 0 and |u x v|^2 + (u . v)^2 = |u|^2 * |v|^2
        dot_uw = sum((sp.Integer(u[i]) * w[i] for i in range(_THREE)), _ZERO)
        assert sp.simplify(dot_uw) == _ZERO

        dot_uv = _to_sympy_val(cast("ScalarValue", cast("ExactResult", solver.vector_dot(u, v)).value))
        cross_sq = sum((c * c for c in w), _ZERO)
        u_sq = sum((sp.Integer(x * x) for x in u), _ZERO)
        v_sq = sum((sp.Integer(x * x) for x in v), _ZERO)
        assert sp.simplify(cross_sq + dot_uv**2 - u_sq * v_sq) == _ZERO

        # Projection orthogonality: rej . v = 0
        proj_res = solver.vector_projection(u, v)
        assert isinstance(proj_res, ExactResult)
        assert isinstance(proj_res.value, MappingValue)
        rej = [_to_sympy_val(x) for x in cast("SequenceValue", _map_get(proj_res.value, "rejection")).items]
        assert sp.simplify(sum((rej[i] * sp.Integer(v[i]) for i in range(_THREE)), _ZERO)) == _ZERO

    # Degenerate zero vector & dimension mismatches
    for zero_res in (
        solver.vector_unit([0, 0, 0]),
        solver.vector_angle([0, 0], [1, 2]),
        solver.vector_projection([1, 2], [0, 0]),
        solver.vector_direction_cosines([0, 0, 0]),
        solver.vector_line([1, 2], [0, 0]),
        solver.point_plane_distance([1, 2, 3], [0, 0, 0], [0, 0, 0]),
    ):
        assert isinstance(zero_res, UnsolvedResult)
        assert zero_res.reason_code == "zero_vector"

    dim_err = solver.vector_cross([1, 2], [3, 4])
    assert isinstance(dim_err, UnsolvedResult)
    assert dim_err.reason_code == "dimension_mismatch"

    collinear_plane = solver.plane_from_points([0, 0, 0], [1, 1, 1], [2, 2, 2])
    assert isinstance(collinear_plane, UnsolvedResult)
    assert collinear_plane.reason_code == "collinear_points"


def test_coordinate_geometry_points_lines_shoelace_and_collinearity(solver: Solver) -> None:
    """Distance, midpoint, section, slopes, all line forms, intersections, shoelace, collinearity."""
    dist_res = solver.point_distance([1, 2], [4, 6])
    assert isinstance(dist_res, ExactResult)
    assert isinstance(dist_res.value, ScalarValue)
    assert _to_sympy_val(dist_res.value) == sp.Integer(5)

    mid_res = solver.midpoint([1, 2], [5, 8])
    assert isinstance(mid_res, ExactResult)
    assert _vec_sympy(mid_res) == [sp.Integer(3), sp.Integer(5)]

    sec_int = solver.section_point([0, 0], [6, 9], 1, 2, internal=True)
    assert isinstance(sec_int, ExactResult)
    assert _vec_sympy(sec_int) == [sp.Integer(2), sp.Integer(3)]

    sec_ext = solver.section_point([0, 0], [6, 9], 2, 1, internal=False)
    assert isinstance(sec_ext, ExactResult)
    assert _vec_sympy(sec_ext) == [sp.Integer(12), sp.Integer(18)]

    slope_res = solver.line_slope([1, 2], [3, 8])
    assert isinstance(slope_res, ExactResult)
    assert isinstance(slope_res.value, ScalarValue)
    assert _to_sympy_val(slope_res.value) == sp.Integer(3)

    vert_slope = solver.line_slope([2, 1], [2, 5])
    assert isinstance(vert_slope, UndefinedResult)

    # Line forms and conversions
    for form in ("slope_intercept", "point_slope", "two_point", "standard", "intercept", "parametric"):
        lf = solver.line_from_points([0, 2], [3, 0], form=form)
        assert isinstance(lf, ExactResult)
        assert lf.steps
        conv = solver.convert_line_form("2*x + 3*y - 6 = 0", form)
        assert isinstance(conv, ExactResult)

    perp = solver.parallel_perpendicular_line("y = 2*x + 1", [4, 1], perpendicular=True)
    assert isinstance(perp, ExactResult)
    assert isinstance(perp.value, ScalarValue)
    inter = solver.line_intersection_2d("y = 2*x + 1", perp.value.expression)
    assert isinstance(inter, ExactResult)
    pt = _vec_sympy(inter)
    # Cross check perpendicular point-line distance with direct distance
    direct_d = _to_sympy_val(
        cast("ScalarValue", cast("ExactResult", solver.point_distance([4, 1], [str(pt[0]), str(pt[1])])).value)
    )
    pl_d_res = solver.point_line_distance_2d([4, 1], "y = 2*x + 1")
    assert isinstance(pl_d_res, ExactResult)
    assert isinstance(pl_d_res.value, MappingValue)
    pl_d = _to_sympy_val(_map_get(pl_d_res.value, "distance"))
    assert sp.simplify(direct_d - pl_d) == _ZERO

    # Parallel & coincident intersections
    assert isinstance(cast("ExactResult", solver.line_intersection_2d("y = 2*x + 1", "y = 2*x + 5")).value, NoSolutionValue)
    assert isinstance(cast("ExactResult", solver.line_intersection_2d("y = 2*x + 1", "2*y - 4*x - 2 = 0")).value, UniversalSolutionValue)

    # Shoelace area vs distance * altitude / 2
    tri_area = solver.triangle_area_shoelace([[0, 0], [4, 0], [0, 3]])
    assert isinstance(tri_area, ExactResult)
    assert isinstance(tri_area.value, ScalarValue)
    assert _to_sympy_val(tri_area.value) == sp.Integer(6)

    col_true = solver.points_collinear([[0, 0], [2, 4], [-1, -2]])
    assert isinstance(col_true, ExactResult)
    assert col_true.value == BooleanValue(value=True)
    col_false = solver.points_collinear([[0, 0], [1, 0], [0, 1]])
    assert isinstance(col_false, ExactResult)
    assert col_false.value == BooleanValue(value=False)


def test_circles_tangents_conics_conversions_and_transformations(solver: Solver) -> None:
    """Circle forms, secant/tangent/disjoint intersections, tangents, conics, coords, transforms."""
    gen = solver.circle_to_general([3, -2], 5)
    assert isinstance(gen, ExactResult)
    assert isinstance(gen.value, MappingValue)
    eq_expr = cast("ScalarValue", _map_get(gen.value, "equation")).expression

    cr = solver.circle_to_center_radius(eq_expr)
    assert isinstance(cr, ExactResult)
    assert isinstance(cr.value, MappingValue)
    center = cast("SequenceValue", _map_get(cr.value, "center"))
    assert [_to_sympy_val(c) for c in center.items] == [sp.Integer(3), sp.Integer(-2)]
    assert _to_sympy_val(_map_get(cr.value, "radius")) == sp.Integer(5)

    empty_circle = solver.circle_to_center_radius("x^2 + y^2 + 4 = 0")
    assert isinstance(empty_circle, ExactResult)
    assert isinstance(empty_circle.value, NoSolutionValue)

    # Circle-line intersection: secant, tangent, disjoint
    sec = solver.circle_line_intersection([0, 0], 5, "y = 3")
    assert isinstance(sec, ExactResult)
    assert isinstance(sec.value, MappingValue)
    assert _sym_name(_map_get(sec.value, "relation")) == "secant"

    tan = solver.circle_line_intersection([0, 0], 5, "y = 5")
    assert isinstance(tan, ExactResult)
    assert isinstance(tan.value, MappingValue)
    assert _sym_name(_map_get(tan.value, "relation")) == "tangent"
    tan_pts = cast("SequenceValue", _map_get(tan.value, "points"))
    assert [_to_sympy_val(c) for c in cast("SequenceValue", tan_pts.items[0]).items] == [sp.Integer(0), sp.Integer(5)]

    disj = solver.circle_line_intersection([0, 0], 5, "y = 6")
    assert isinstance(disj, ExactResult)
    assert isinstance(disj.value, NoSolutionValue)

    # Circle tangents at boundary & from exterior point
    t_on = solver.circle_tangent([0, 0], 5, [3, 4])
    assert isinstance(t_on, ExactResult)
    assert isinstance(t_on.value, MappingValue)
    assert _sym_name(_map_get(t_on.value, "position")) == "on_circle"

    t_ext = solver.circle_tangent([0, 0], 1, [2, 0])
    assert isinstance(t_ext, ExactResult)
    assert isinstance(t_ext.value, MappingValue)
    assert len(cast("SequenceValue", _map_get(t_ext.value, "tangents")).items) == _TWO

    # Conic hook reusing Part 15
    conic_info, conic_res = solver.identify_conic_with_steps("x^2/9 + y^2/4 - 1 = 0")
    assert conic_info.kind == "ellipse"
    assert conic_res.steps

    # Coordinate-system conversions & round trips
    pol = solver.cartesian_to_polar(1, "sqrt(3)", degrees=True)
    assert isinstance(pol, ExactResult)
    assert isinstance(pol.value, MappingValue)
    r_val = _to_sympy_val(_map_get(pol.value, "r"))
    th_val = _to_sympy_val(_map_get(pol.value, "theta"))
    assert r_val == sp.Integer(2)
    assert th_val == sp.Integer(60)
    cart_back = solver.polar_to_cartesian(str(r_val), str(th_val), degrees=True)
    assert isinstance(cart_back, ExactResult)
    assert [sp.simplify(c) for c in _vec_sympy(cart_back)] == [sp.Integer(1), sp.sqrt(sp.Integer(3))]

    cyl = solver.cartesian_to_cylindrical(-1, 1, 5, degrees=True)
    assert isinstance(cyl, ExactResult)
    cyl_v = _vec_sympy(cyl)
    cart_cyl = solver.cylindrical_to_cartesian(str(cyl_v[0]), str(cyl_v[1]), str(cyl_v[2]), degrees=True)
    assert isinstance(cart_cyl, ExactResult)
    assert _vec_sympy(cart_cyl) == [sp.Integer(-1), sp.Integer(1), sp.Integer(5)]

    sph = solver.cartesian_to_spherical(0, 1, 1, degrees=True)
    assert isinstance(sph, ExactResult)
    sph_v = _vec_sympy(sph)
    cart_sph = solver.spherical_to_cartesian(str(sph_v[0]), str(sph_v[1]), str(sph_v[2]), degrees=True)
    assert isinstance(cart_sph, ExactResult)
    assert _vec_sympy(cart_sph) == [sp.Integer(0), sp.Integer(1), sp.Integer(1)]

    # 2D point transformations
    assert _vec_sympy(cast("ExactResult", solver.translate_point([2, 3], -1, 4))) == [sp.Integer(1), sp.Integer(7)]
    assert _vec_sympy(cast("ExactResult", solver.rotate_point([1, 0], 90))) == [sp.Integer(0), sp.Integer(1)]
    assert _vec_sympy(cast("ExactResult", solver.reflect_point([3, 5], "y=x"))) == [sp.Integer(5), sp.Integer(3)]
    assert _vec_sympy(cast("ExactResult", solver.dilate_point([3, 1], 2, center=[1, 1]))) == [sp.Integer(5), sp.Integer(1)]


def test_vector_and_geometry_scenes_round_trip_json_and_svg(solver: Solver) -> None:
    """Drawable vector scenes and coordinate-geometry scenes serialize cleanly to JSON and SVG."""
    v_scene = solver.graph_vectors([[3, 2], [-1, 4]], labels=["a", "b"], show_components=True)
    assert isinstance(v_scene, GraphScene)
    assert isinstance(v_scene.vector_scene, VectorSceneData)
    assert len(v_scene.vector_scene.arrows) == _TWO
    assert len(v_scene.vector_scene.components) == _FOUR

    proj_scene = solver.graph_vector_projection([3, 4], [4, 0])
    assert proj_scene.vector_scene is not None
    assert len(proj_scene.vector_scene.right_angle_markers) == 1
    decoded = graph_scene_from_json(graph_scene_json(proj_scene))
    assert decoded == proj_scene
    svg = graph_scene_svg(proj_scene)
    assert "<line " in svg
    assert "<circle " in svg

    geom_scene = solver.graph_coordinate_geometry(
        points=[(0.0, 5.0)],
        circles=[((0.0, 0.0), 5.0)],
        lines=[((-5.0, 5.0), (5.0, 5.0))],
        segments=[((0.0, 0.0), (0.0, 5.0))],
    )
    assert graph_scene_from_json(graph_scene_json(geom_scene)) == geom_scene
    assert "<polyline " in graph_scene_svg(geom_scene)


def test_part17_edge_cases_reflections_3d_scenes_and_errors(solver: Solver) -> None:
    """Cover reflections, line_from_point_slope, tuple circles, 3D vector scenes, and error branches."""
    # Reflections across x-axis, y-axis, origin, y=-x, and arbitrary line
    assert _vec_sympy(cast("ExactResult", solver.reflect_point([3, 4], "x_axis"))) == [sp.Integer(3), sp.Integer(-4)]
    assert _vec_sympy(cast("ExactResult", solver.reflect_point([3, 4], "y_axis"))) == [sp.Integer(-3), sp.Integer(4)]
    assert _vec_sympy(cast("ExactResult", solver.reflect_point([3, 4], "origin"))) == [sp.Integer(-3), sp.Integer(-4)]
    assert _vec_sympy(cast("ExactResult", solver.reflect_point([3, 4], "y=-x"))) == [sp.Integer(-4), sp.Integer(-3)]
    assert _vec_sympy(cast("ExactResult", solver.reflect_point([0, 2], "x + y - 4 = 0"))) == [sp.Integer(2), sp.Integer(4)]

    # Line forms with point-slope, parallel, reference points, vertical/intercept failures
    ps_line = solver.line_from_point_slope([1, 2], 3, form="standard")
    assert isinstance(ps_line, ExactResult)
    conv_ref = solver.convert_line_form("2*x - y = 0", "point_slope", reference_point=[1, 2])
    assert isinstance(conv_ref, ExactResult)
    par_line = solver.parallel_perpendicular_line("y = 3*x - 1", [0, 5], perpendicular=False)
    assert isinstance(par_line, ExactResult)
    vert_perp = solver.parallel_perpendicular_line("x = 2", [1, 4], perpendicular=True)
    assert isinstance(vert_perp, ExactResult)

    err_fns: tuple[Callable[[], SolveResult], ...] = (
        lambda: solver.convert_line_form("x = 3", "slope_intercept"),
        lambda: solver.convert_line_form("x = 3", "point_slope"),
        lambda: solver.convert_line_form("y = 2*x", "intercept"),
        lambda: solver.convert_line_form("y = x", "standard", reference_point=[1, 2]),
        lambda: solver.convert_line_form("y = x", "standard", reference_point=[1, 2, 3]),
        lambda: solver.line_from_points([1, 2], [1, 2]),
        lambda: solver.line_slope([1, 2], [1, 2]),
        lambda: solver.section_point([0, 0], [1, 1], 1, -1, internal=True),
        lambda: solver.point_distance([0, 0], [1, 2, 3]),
        lambda: solver.midpoint([0, 0], [1, 2, 3]),
        lambda: solver.triangle_area_shoelace([[0, 0], [1, 1]]),
        lambda: solver.triangle_area_shoelace([[0, 0], [1, 1], [2, 2, 2]]),
        lambda: solver.points_collinear([[0, 0]]),
        lambda: solver.points_collinear([[0, 0], [1, 1, 1]]),
        lambda: solver.circle_to_general([0, 0, 0], 5),
        lambda: solver.circle_to_general([0, 0], -3),
        lambda: solver.circle_to_center_radius("x^2 - y^2 = 1"),
        lambda: solver.circle_line_intersection([0, 0, 0], 5, "y = 1"),
        lambda: solver.circle_tangent([0, 0, 0], 5, [3, 4]),
        lambda: solver.circle_tangent([0, 0], 0, [0, 0]),
        lambda: solver.translate_point([1, 2, 3], 1, 1),
        lambda: solver.rotate_point([1, 2, 3], 90),
        lambda: solver.reflect_point([1, 2, 3], "x_axis"),
        lambda: solver.dilate_point([1, 2, 3], 2),
    )
    for fn in err_fns:
        assert isinstance(fn(), UnsolvedResult)

    # Interior point has no circle tangent; tuple circle (D, E, F) works cleanly; conic coeff input works
    assert isinstance(cast("ExactResult", solver.circle_tangent([0, 0], 5, [1, 1])).value, NoSolutionValue)
    assert isinstance(solver.circle_to_center_radius((-6, 4, -12)), ExactResult)
    assert solver.identify_conic_with_steps([1.0, 0.0, 1.0, 0.0, 0.0, -9.0])[0].kind == "circle"

    # Vector edge branches: 4D, dependent linear combination, symbolic angle, degree cosines, dim mismatches
    assert isinstance(solver.vector_direction_cosines([1, 1, 1], degrees=True), ExactResult)
    assert isinstance(solver.vector_angle(["a", 0], [0, "b"]), ExactResult)
    assert isinstance(solver.vector_relation([1, 2, 3, 4], [2, 4, 6, 8]), ExactResult)
    assert isinstance(solver.vector_linear_combination([2, 4], [[1, 2], [2, 4]]), ExactResult)
    assert isinstance(solver.vector_linear_combination([1, 2], []), UnsolvedResult)
    bad_v_fns: tuple[Callable[[], SolveResult], ...] = (
        lambda: solver.vector_add([1, 2], [1, 2, 3]),
        lambda: solver.vector_subtract([1, 2], [1, 2, 3]),
        lambda: solver.vector_components([1, 2], [1, 2, 3]),
        lambda: solver.vector_linear_combination([1, 2], [[1, 2, 3]]),
        lambda: solver.vector_dot([1, 2], [1, 2, 3]),
        lambda: solver.vector_scalar_triple([1, 2], [1, 2, 3], [1, 2, 3]),
        lambda: solver.vector_relation([1, 2], [1, 2, 3]),
        lambda: solver.vector_line([1, 2, 3, 4], [1, 0, 0, 0]),
        lambda: solver.vector_point_line_distance([1, 2], [0, 0, 0], [1, 0, 0]),
        lambda: solver.vector_line_relation([0, 0], [1, 0], [0, 0, 0], [1, 0, 0]),
        lambda: solver.plane_from_points([0, 0], [1, 0], [0, 1]),
        lambda: solver.point_plane_distance([0, 0], [0, 0, 0], [0, 0, 1]),
    )
    for bad_v in bad_v_fns:
        assert isinstance(bad_v(), UnsolvedResult)

    # 3D vector scene with components + invalid scene checks
    v3_scene = solver.graph_vectors([[1, 2, 3]], tails=[[0, 0, 0]], show_components=True)
    assert isinstance(v3_scene.vector_scene, VectorSceneData)
    assert len(v3_scene.vector_scene.components) == _THREE
    assert graph_scene_from_json(graph_scene_json(v3_scene)) == v3_scene

    with pytest.raises(ValueError):
        solver.graph_vectors([])
    with pytest.raises(ValueError):
        solver.graph_vector_projection([1, 2], [0, 0])
