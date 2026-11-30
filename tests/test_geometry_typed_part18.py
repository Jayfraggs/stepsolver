"""Tests for Part 18: Geometry from typed givens, formula registry, solids, unknowns, and GeometryScene."""

from __future__ import annotations

import math
from collections.abc import Callable

import pytest
import sympy as sp

from stepsolver import (
    ExactResult,
    GeometryFormula,
    GeometryScene,
    GraphScene,
    MappingValue,
    ScalarValue,
    Solver,
    SolveResult,
    UnsolvedResult,
    get_geometry_formula,
    graph_scene_from_json,
    graph_scene_json,
    graph_scene_svg,
    list_geometry_formulas,
)
from stepsolver.ast import Symbol
from stepsolver.results import MathValue
from stepsolver.sympy_conversion import SympyConverter

_CONV = SympyConverter()
_ZERO = sp.Integer(0)


def _to_sym(val: MathValue) -> sp.Basic:
    assert isinstance(val, ScalarValue)
    return sp.simplify(_CONV.to_sympy(val.expression))


def _to_float(val: MathValue) -> float:
    return float(str(sp.N(_to_sym(val), 15)))


def _map_get(mapping: MappingValue, key: str) -> MathValue:
    for entry in mapping.entries:
        if isinstance(entry.key, Symbol) and str(entry.key.name) == key:
            return entry.value
    raise KeyError(key)


def _sym_name(val: MathValue) -> str:
    assert isinstance(val, ScalarValue)
    assert isinstance(val.expression, Symbol)
    return str(val.expression.name)


@pytest.fixture
def solver() -> Solver:
    """Return a clean Solver instance."""
    return Solver()


def test_formula_registry_and_shape_classification(solver: Solver) -> None:
    """Formula registry metadata and triangle/quadrilateral classifications with reasons."""
    formulas = list_geometry_formulas()
    assert len(formulas) >= 25
    assert isinstance(solver.geometry_formulas(), tuple)
    assert isinstance(get_geometry_formula("triangle.area_heron"), GeometryFormula)
    assert get_geometry_formula("nonexistent") is None

    t_right = solver.classify_shape("triangle", sides=[3, 4, 5])
    assert isinstance(t_right, ExactResult)
    assert isinstance(t_right.value, MappingValue)
    assert _sym_name(_map_get(t_right.value, "classification")) == "scalene_right_triangle"
    assert t_right.steps
    assert "equals sum of squares" in t_right.steps[0].explanation

    t_eq = solver.classify_shape("triangle", sides=[5, 5, 5])
    assert isinstance(t_eq, ExactResult)
    assert isinstance(t_eq.value, MappingValue)
    assert _sym_name(_map_get(t_eq.value, "side_class")) == "equilateral"

    t_obt = solver.classify_shape("triangle", sides=[2, 3, 4], angles_deg=[30, 45, 105])
    assert isinstance(t_obt, ExactResult)
    assert isinstance(t_obt.value, MappingValue)
    assert _sym_name(_map_get(t_obt.value, "angle_class")) == "obtuse"

    t_iso_acute = solver.classify_shape("triangle", sides=[5, 5, 6], angles_deg=[53, 53, 74])
    assert isinstance(t_iso_acute, ExactResult)
    assert isinstance(t_iso_acute.value, MappingValue)
    assert _sym_name(_map_get(t_iso_acute.value, "classification")) == "isosceles_acute_triangle"

    quad_cases = (
        ([[0, 0], [2, 0], [2, 2], [0, 2]], "square"),
        ([[0, 0], [4, 0], [4, 2], [0, 2]], "rectangle"),
        ([[0, 0], [5, 0], [8, 4], [3, 4]], "rhombus"),
        ([[0, 0], [4, 0], [5, 2], [1, 2]], "parallelogram"),
        ([[0, 0], [4, 0], [3, 2], [1, 2]], "isosceles_trapezoid"),
        ([[0, 0], [5, 0], [4, 2], [2, 2]], "trapezoid"),
        ([[0, 0], [2, 1], [0, 4], [-2, 1]], "kite"),
        ([[0, 0], [4, 0], [5, 3], [1, 4]], "general_quadrilateral"),
    )
    for verts, expected_q in quad_cases:
        q_res = solver.classify_shape("quadrilateral", vertices=verts)
        assert isinstance(q_res, ExactResult)
        assert isinstance(q_res.value, MappingValue)
        assert _sym_name(_map_get(q_res.value, "classification")) == expected_q
        assert q_res.steps


def test_plane_figures_circles_and_unit_awareness(solver: Solver) -> None:
    """Plane figures, circle measures, heterogeneous units, and independent numeric checks."""
    # Triangles: Heron, SAS, base-height, equilateral
    heron = solver.plane_figure("triangle", a=13, b=14, c=15)
    assert isinstance(heron, ExactResult)
    assert isinstance(heron.value, MappingValue)
    assert _to_sym(_map_get(heron.value, "area")) == sp.Integer(84)
    assert _to_sym(_map_get(heron.value, "perimeter")) == sp.Integer(42)
    assert len(heron.steps) == 3

    sas = solver.plane_figure("triangle", a=6, b=8, angle_deg=30)
    assert isinstance(sas, ExactResult)
    assert isinstance(sas.value, MappingValue)
    assert _to_sym(_map_get(sas.value, "area")) == sp.Integer(12)

    bh = solver.plane_figure("triangle", base=10, height=7)
    assert isinstance(bh, ExactResult)
    assert isinstance(bh.value, MappingValue)
    assert _to_sym(_map_get(bh.value, "area")) == sp.Integer(35)

    eq = solver.plane_figure("triangle", side=4)
    assert isinstance(eq, ExactResult)
    assert isinstance(eq.value, MappingValue)
    assert _to_float(_map_get(eq.value, "area")) == pytest.approx(4.0 * math.sqrt(3.0))

    # Unit awareness: 2 m by 50 cm rectangle -> 2 m * 0.5 m = 1 m^2
    rect_u = solver.plane_figure("rectangle", width=(2, "m"), height="50 cm")
    assert isinstance(rect_u, ExactResult)
    assert isinstance(rect_u.value, MappingValue)
    assert _to_sym(_map_get(rect_u.value, "area")) == sp.Integer(1)
    assert _sym_name(_map_get(rect_u.value, "area_unit")) == "m^2"

    sq = solver.plane_figure("square", side=6)
    assert isinstance(sq, ExactResult)
    assert isinstance(sq.value, MappingValue)
    assert _to_sym(_map_get(sq.value, "area")) == sp.Integer(36)

    para = solver.plane_figure("parallelogram", base=7, height=4, side=5)
    assert isinstance(para, ExactResult)
    assert isinstance(para.value, MappingValue)
    assert _to_sym(_map_get(para.value, "area")) == sp.Integer(28)
    assert _to_sym(_map_get(para.value, "perimeter")) == sp.Integer(24)

    rhom = solver.plane_figure("rhombus", d1=6, d2=8)
    assert isinstance(rhom, ExactResult)
    assert isinstance(rhom.value, MappingValue)
    assert _to_sym(_map_get(rhom.value, "area")) == sp.Integer(24)
    assert _to_sym(_map_get(rhom.value, "perimeter")) == sp.Integer(20)

    trap = solver.plane_figure("trapezoid", b1=5, b2=9, height=4)
    assert isinstance(trap, ExactResult)
    assert isinstance(trap.value, MappingValue)
    assert _to_sym(_map_get(trap.value, "area")) == sp.Integer(28)

    reg6 = solver.plane_figure("regular_polygon", n_sides=6, side=2)
    assert isinstance(reg6, ExactResult)
    assert isinstance(reg6.value, MappingValue)
    assert _to_float(_map_get(reg6.value, "area")) == pytest.approx(6.0 * math.sqrt(3.0))

    poly = solver.plane_figure("polygon", vertices=[[0, 0], [3, 0], [3, 4], [0, 4]])
    assert isinstance(poly, ExactResult)
    assert isinstance(poly.value, MappingValue)
    assert _to_sym(_map_get(poly.value, "area")) == sp.Integer(12)
    assert _to_sym(_map_get(poly.value, "perimeter")) == sp.Integer(14)

    # Circle measures vs numeric math
    circ = solver.circle_measures(6, central_angle_deg=90, unit="cm")
    assert isinstance(circ, ExactResult)
    assert isinstance(circ.value, MappingValue)
    assert _to_float(_map_get(circ.value, "circumference")) == pytest.approx(2.0 * math.pi * 6.0)
    assert _to_float(_map_get(circ.value, "area")) == pytest.approx(math.pi * 36.0)
    assert _to_float(_map_get(circ.value, "arc_length")) == pytest.approx(3.0 * math.pi)
    assert _to_float(_map_get(circ.value, "sector_area")) == pytest.approx(9.0 * math.pi)
    assert _to_float(_map_get(circ.value, "chord_length")) == pytest.approx(6.0 * math.sqrt(2.0))
    assert _to_float(_map_get(circ.value, "segment_area")) == pytest.approx(
        0.5 * 36.0 * (math.pi / 2.0 - 1.0)
    )


def test_right_special_similar_and_part12_triangles(solver: Solver) -> None:
    """Pythagoras, 30-60-90, 45-45-90, similar triangles, and Part 12 triangle solving."""
    pyth = solver.right_triangle(a=5, c=13)
    assert isinstance(pyth, ExactResult)
    assert isinstance(pyth.value, MappingValue)
    assert _to_sym(_map_get(pyth.value, "b")) == sp.Integer(12)
    assert _to_sym(_map_get(pyth.value, "area")) == sp.Integer(30)

    pyth_hyp = solver.right_triangle(a=6, b=8)
    assert isinstance(pyth_hyp, ExactResult)
    assert isinstance(pyth_hyp.value, MappingValue)
    assert _to_sym(_map_get(pyth_hyp.value, "c")) == sp.Integer(10)

    t45 = solver.special_triangle("45-45-90", given_part="hypotenuse", value=6)
    assert isinstance(t45, ExactResult)
    assert isinstance(t45.value, MappingValue)
    assert _to_float(_map_get(t45.value, "a")) == pytest.approx(6.0 / math.sqrt(2.0))

    t30 = solver.special_triangle("30-60-90", given_part="long_leg", value="3*sqrt(3)")
    assert isinstance(t30, ExactResult)
    assert isinstance(t30.value, MappingValue)
    assert _to_sym(_map_get(t30.value, "a")) == sp.Integer(3)
    assert _to_sym(_map_get(t30.value, "c")) == sp.Integer(6)

    t30_short = solver.special_triangle("30-60-90", given_part="short_leg", value=4)
    assert isinstance(t30_short, ExactResult)
    assert isinstance(t30_short.value, MappingValue)
    assert _to_sym(_map_get(t30_short.value, "c")) == sp.Integer(8)

    sim_scale = solver.similar_triangles([3, 4, 5], scale_factor=3)
    assert isinstance(sim_scale, ExactResult)
    assert isinstance(sim_scale.value, MappingValue)
    assert _to_sym(_map_get(sim_scale.value, "area_ratio")) == sp.Integer(9)
    assert _to_sym(_map_get(sim_scale.value, "volume_ratio")) == sp.Integer(27)

    sim_check = solver.similar_triangles([3, 4, 5], [10, 6, 8])
    assert isinstance(sim_check, ExactResult)
    assert isinstance(sim_check.value, MappingValue)
    assert _sym_name(_map_get(sim_check.value, "similar")) == "true"
    assert _to_sym(_map_get(sim_check.value, "scale_factor")) == sp.Integer(2)

    # Full triangle solving via Part 12
    tri12 = solver.solve_triangle(sides={"a": 5, "b": 12, "C_degrees": 90})
    assert tri12.valid
    assert tri12.area == pytest.approx(30.0)


def test_solids_composite_unknown_solving_and_proof_boundary(solver: Solver) -> None:
    """Solids, composite solids, Part 10 unknown solving, and out-of-scope proof rejection."""
    cube = solver.solid_geometry("cube", side=4, unit="cm")
    assert isinstance(cube, ExactResult)
    assert isinstance(cube.value, MappingValue)
    assert _to_sym(_map_get(cube.value, "volume")) == sp.Integer(64)
    assert _to_sym(_map_get(cube.value, "surface_area")) == sp.Integer(96)

    prism = solver.solid_geometry("rectangular_prism", length=2, width=3, height=5)
    assert isinstance(prism, ExactResult)
    assert isinstance(prism.value, MappingValue)
    assert _to_sym(_map_get(prism.value, "volume")) == sp.Integer(30)
    assert _to_sym(_map_get(prism.value, "surface_area")) == sp.Integer(62)

    gen_prism = solver.solid_geometry("prism", base_area=12, base_perimeter=16, height=5)
    assert isinstance(gen_prism, ExactResult)
    assert isinstance(gen_prism.value, MappingValue)
    assert _to_sym(_map_get(gen_prism.value, "volume")) == sp.Integer(60)
    assert _to_sym(_map_get(gen_prism.value, "surface_area")) == sp.Integer(104)

    cyl = solver.solid_geometry("cylinder", radius=3, height=7)
    assert isinstance(cyl, ExactResult)
    assert isinstance(cyl.value, MappingValue)
    assert _to_float(_map_get(cyl.value, "volume")) == pytest.approx(math.pi * 9.0 * 7.0)
    assert _to_float(_map_get(cyl.value, "surface_area")) == pytest.approx(2.0 * math.pi * 3.0 * (7.0 + 3.0))

    cone = solver.solid_geometry("cone", radius=3, height=4)
    assert isinstance(cone, ExactResult)
    assert isinstance(cone.value, MappingValue)
    assert _to_sym(_map_get(cone.value, "slant_height")) == sp.Integer(5)
    assert _to_float(_map_get(cone.value, "volume")) == pytest.approx(math.pi * 12.0)

    pyr = solver.solid_geometry("pyramid", side=6, height=4)
    assert isinstance(pyr, ExactResult)
    assert isinstance(pyr.value, MappingValue)
    assert _to_sym(_map_get(pyr.value, "volume")) == sp.Integer(48)

    sph = solver.solid_geometry("sphere", radius=3)
    assert isinstance(sph, ExactResult)
    assert isinstance(sph.value, MappingValue)
    assert _to_float(_map_get(sph.value, "volume")) == pytest.approx(4.0 / 3.0 * math.pi * 27.0)
    assert _to_float(_map_get(sph.value, "surface_area")) == pytest.approx(4.0 * math.pi * 9.0)

    hemi = solver.solid_geometry("hemisphere", radius=3)
    assert isinstance(hemi, ExactResult)
    assert isinstance(hemi.value, MappingValue)
    assert _to_float(_map_get(hemi.value, "surface_area")) == pytest.approx(3.0 * math.pi * 9.0)

    # Composite silo: cylinder + hemisphere minus cylindrical bore
    comp = solver.composite_solid(
        [
            {"operation": "add", "solid": "cylinder", "radius": 3, "height": 5},
            {"operation": "add", "solid": "hemisphere", "radius": 3},
            {"operation": "subtract", "solid": "cylinder", "radius": 1, "height": 5},
        ]
    )
    assert isinstance(comp, ExactResult)
    assert isinstance(comp.value, MappingValue)
    expected_v = math.pi * 9.0 * 5.0 + (2.0 / 3.0) * math.pi * 27.0 - math.pi * 1.0 * 5.0
    assert _to_float(_map_get(comp.value, "volume")) == pytest.approx(expected_v)

    # Solve unknown from given area / volume via Part 10
    unk_w = solver.solve_geometry_unknown("rectangle.area", {"h": 5}, "w", 35)
    assert isinstance(unk_w, ExactResult)
    assert isinstance(unk_w.value, ScalarValue)
    assert _to_sym(unk_w.value) == sp.Integer(7)

    unk_r = solver.solve_geometry_unknown("circle.area", {}, "r", "25*pi")
    assert isinstance(unk_r, ExactResult)
    assert isinstance(unk_r.value, ScalarValue)
    assert _to_sym(unk_r.value) == sp.Integer(5)

    unk_h = solver.solve_geometry_unknown("cylinder.volume", {"r": 2}, "h", "24*pi")
    assert isinstance(unk_h, ExactResult)
    assert isinstance(unk_h.value, ScalarValue)
    assert _to_sym(unk_h.value) == sp.Integer(6)

    # Out-of-scope geometry proof returns UnsolvedResult(reason_code="unsupported")
    proof = solver.prove_geometry("Prove that base angles of an isosceles triangle are congruent")
    assert isinstance(proof, UnsolvedResult)
    assert proof.reason_code == "unsupported"


def test_geometry_scene_construction_consistency_and_round_trip(solver: Solver) -> None:
    """Constructed GeometryScene segments/angles match givens and round-trip JSON & SVG."""
    tri_scene = solver.construct_triangle_scene(3.0, 4.0, 5.0)
    assert isinstance(tri_scene, GraphScene)
    assert isinstance(tri_scene.geometry_scene, GeometryScene)
    gs = tri_scene.geometry_scene
    assert len(gs.points) == 3
    assert len(gs.segments) == 3
    assert [step.step_index for step in gs.construction] == [1, 2, 3, 4, 5]

    # Constructed segment lengths match SSS givens (c=AB=5, a=BC=3, b=AC=4)
    dists = sorted(
        math.hypot(seg.p2[0] - seg.p1[0], seg.p2[1] - seg.p1[1]) for seg in gs.segments
    )
    assert dists == pytest.approx([3.0, 4.0, 5.0])
    assert any(mark.is_right_angle for mark in gs.angle_marks)

    assert graph_scene_from_json(graph_scene_json(tri_scene)) == tri_scene
    svg = graph_scene_svg(tri_scene)
    assert "<line " in svg
    assert "<circle " in svg

    rect_scene = solver.construct_rectangle_scene(6.0, 4.0)
    assert rect_scene.geometry_scene is not None
    assert sum(1 for m in rect_scene.geometry_scene.angle_marks if m.is_right_angle) == 4
    assert graph_scene_from_json(graph_scene_json(rect_scene)) == rect_scene

    circ_scene = solver.construct_circle_scene(5.0, central_angle_deg=90.0)
    assert circ_scene.geometry_scene is not None
    assert any(m.is_right_angle for m in circ_scene.geometry_scene.angle_marks)
    assert "<polyline " in graph_scene_svg(circ_scene)
    assert graph_scene_from_json(graph_scene_json(circ_scene)) == circ_scene

    hex_scene = solver.construct_regular_polygon_scene(6, 2.0)
    assert hex_scene.geometry_scene is not None
    assert len(hex_scene.geometry_scene.segments) == 6
    assert graph_scene_from_json(graph_scene_json(hex_scene)) == hex_scene


def test_part18_invalid_givens_negatives_and_edge_cases(solver: Solver) -> None:
    """Negative lengths, invalid triangles, bad angles, incompatible units, and scene errors."""
    invalid_calls: tuple[Callable[[], SolveResult], ...] = (
        lambda: solver.classify_shape("triangle", sides=[1, 2, 10]),
        lambda: solver.classify_shape("triangle", sides=[1, 2]),
        lambda: solver.classify_shape("triangle", angles_deg=[50, 60, 80]),
        lambda: solver.classify_shape("triangle", angles_deg=[50, 60]),
        lambda: solver.classify_shape("quadrilateral", vertices=[[0, 0], [1, 0]]),
        lambda: solver.classify_shape("quadrilateral", vertices=[[0, 0], [0, 0], [1, 0], [1, 1]]),
        lambda: solver.classify_shape("pentagon"),
        lambda: solver.plane_figure("triangle", a=1, b=2, c=5),
        lambda: solver.plane_figure("triangle", a=-3, b=4, c=5),
        lambda: solver.plane_figure("triangle", a=3, b=4, angle_deg=200),
        lambda: solver.plane_figure("rectangle", width=(2, "kg"), height=5),
        lambda: solver.plane_figure("rectangle", width=(2, "m"), height=(5, "unknown_unit")),
        lambda: solver.plane_figure("regular_polygon", n_sides=2, side=4),
        lambda: solver.circle_measures(5, central_angle_deg=400),
        lambda: solver.right_triangle(a=3),
        lambda: solver.right_triangle(a=10, c=5),
        lambda: solver.special_triangle("45-45-90", given_part="invalid", value=5),
        lambda: solver.special_triangle("30-60-90", given_part="invalid", value=5),
        lambda: solver.special_triangle("20-70-90", given_part="a", value=5),
        lambda: solver.similar_triangles([3, 4, 5], scale_factor=-2),
        lambda: solver.similar_triangles([3, 4, 5], [1, 2, 10]),
        lambda: solver.similar_triangles([3, 4, 5]),
        lambda: solver.solid_geometry("sphere", radius=-1),
        lambda: solver.solid_geometry("prism", base_area=-5, height=3),
        lambda: solver.solid_geometry("unknown_solid"),
        lambda: solver.composite_solid([]),
        lambda: solver.composite_solid(
            [
                {"operation": "add", "solid": "cube", "side": 2},
                {"operation": "subtract", "solid": "cube", "side": 5},
            ]
        ),
        lambda: solver.solve_geometry_unknown("bad.id", {}, "r", 10),
        lambda: solver.solve_geometry_unknown("circle.area", {}, "bad_var", 10),
        lambda: solver.solve_geometry_unknown("square.area", {}, "s", -4),
    )
    for fn in invalid_calls:
        assert isinstance(fn(), UnsolvedResult)

    # Also exercise SequenceValue multi-root positive filter in unknown solving, kite, angles-only, and SSS false
    sq_unk = solver.solve_geometry_unknown("square.area", {}, "s", 25)
    assert isinstance(sq_unk, ExactResult)
    assert isinstance(sq_unk.value, ScalarValue)
    assert _to_sym(sq_unk.value) == sp.Integer(5)

    assert isinstance(solver.classify_shape("triangle", angles_deg=[30, 60, 90]), ExactResult)
    assert isinstance(solver.classify_shape("triangle", angles_deg=[20, 40, 120]), ExactResult)
    assert isinstance(solver.classify_shape("triangle", sides=[2, 3, 4]), ExactResult)
    assert isinstance(solver.plane_figure("kite", d1=6, d2=8), ExactResult)
    assert isinstance(solver.similar_triangles([3, 4, 5], [5, 6, 7]), ExactResult)
    assert isinstance(solver.special_triangle("45-45-90", given_part="leg", value=5), ExactResult)
    assert isinstance(solver.solid_geometry("pyramid", base_area=12, height=5), ExactResult)
    assert isinstance(solver.special_triangle("30-60-90", given_part="hypotenuse", value=10), ExactResult)

    extra_bad_fns: tuple[Callable[[], SolveResult], ...] = (
        lambda: solver.classify_shape("quadrilateral", vertices=[[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]]),
        lambda: solver.plane_figure("polygon", vertices=[[0, 0], [1, 0]]),
        lambda: solver.plane_figure("polygon", vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]]),
        lambda: solver.plane_figure("unknown_plane"),
        lambda: solver.solid_geometry("pyramid", base_area=-5, height=3),
        lambda: solver.solid_geometry("prism", base_area=10, base_perimeter=(12, "unknown"), height=4),
        lambda: solver.composite_solid([{"solid": "sphere", "radius": -2}]),
    )
    for extra_bad in extra_bad_fns:
        assert isinstance(extra_bad(), UnsolvedResult)

    with pytest.raises(ValueError):
        solver.construct_triangle_scene(1.0, 2.0, 10.0)
    with pytest.raises(ValueError):
        solver.construct_rectangle_scene(-2.0, 3.0)
    with pytest.raises(ValueError):
        solver.construct_circle_scene(5.0, central_angle_deg=0.0)
    with pytest.raises(ValueError):
        solver.construct_regular_polygon_scene(2, 3.0)
