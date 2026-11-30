"""Tests for Part 25 Visual Learning Scenes: schema, exactness, consistency, gating, determinism, and SVG."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

import pytest

from stepsolver import (
    AlgebraTile,
    AlgebraTilesScene,
    ExactResult,
    SolveOptions,
    Solver,
    UnsolvedResult,
    algebra_tiles_scene,
    build_step_animation,
    equation_balance_scene,
    fraction_bar_scene,
    geometry_construction_scene,
    graph_transformation_scene,
    number_line_visual_scene,
    parse,
    parse_expression,
    scenes_for_result,
    solve_payload,
    verify_algebra_tiles_consistency,
    verify_step_animation_integrity,
    visual_scene_from_json,
    visual_scene_json,
    visual_scene_svg,
)
from stepsolver.ast import Identifier, Symbol
from stepsolver.results import ScalarValue, SolutionStep, Verification, VerificationMethod


def test_fraction_bar_scene_exactness_and_roundtrip() -> None:
    # Equivalent fractions: 2/3 = 4/6
    eq_scene = fraction_bar_scene("2/3", operation="equivalent", scale=2)
    assert eq_scene.version == 1
    assert len(eq_scene.bars) == 2
    for bar in eq_scene.bars:
        active_width = sum(s.width for s in bar.segments if s.role != "neutral")
        assert abs(active_width - float(Fraction(2, 3))) < 1e-12

    # Common denominator + add + subtract + divide
    cd_scene = fraction_bar_scene("1/3", "1/4", operation="common_denominator")
    assert cd_scene.result_fraction == "4/12, 3/12"
    add_scene = fraction_bar_scene("1/3", "1/4", operation="add")
    assert add_scene.result_fraction == "7/12"
    assert add_scene.number_line is not None
    sub_scene = fraction_bar_scene("1/2", "1/3", operation="subtract")
    assert sub_scene.result_fraction == "1/6"
    div_scene = fraction_bar_scene("3/4", "1/2", operation="divide")
    assert div_scene.result_fraction == "3/2"

    # Multiply: 2D unit-square area exactness: (2/3) * (3/4) = 6/12 = 1/2
    mul_scene = fraction_bar_scene("2/3", "3/4", operation="multiply")
    assert mul_scene.result_fraction == "1/2"
    shaded_area = sum(
        c.width * c.height for c in mul_scene.area_cells if c.role in ("highlight", "negative")
    )
    assert abs(shaded_area - 0.5) < 1e-12

    # Fraction to decimal on number line
    dec_scene = fraction_bar_scene("3/8", operation="decimal")
    assert dec_scene.decimal_value == pytest.approx(0.375)
    assert dec_scene.number_line is not None
    assert dec_scene.number_line.markers[0].x == pytest.approx(0.375)

    for scene in (eq_scene, cd_scene, add_scene, sub_scene, mul_scene, div_scene, dec_scene):
        j1 = visual_scene_json(scene)
        j2 = visual_scene_json(scene)
        assert j1 == j2
        assert visual_scene_from_json(j1) == scene
        svg = visual_scene_svg(scene)
        assert svg.startswith("<svg")
        assert svg.endswith("</svg>")
        assert "<rect" in svg


def test_algebra_tiles_symbolic_consistency_and_modes() -> None:
    rep = algebra_tiles_scene("2*x^2 - 3*x + 4", mode="represent")
    assert (rep.x2_count, rep.x_count, rep.unit_count) == (2, -3, 4)
    assert verify_algebra_tiles_consistency(rep)

    # Factoring as rectangle/area model
    fact_pos = algebra_tiles_scene("x^2 + 5*x + 6", mode="factor_rectangle")
    assert fact_pos.factor_width in ("x+2", "x+3")
    assert fact_pos.factor_height in ("x+2", "x+3")
    assert fact_pos.factor_width != fact_pos.factor_height
    assert verify_algebra_tiles_consistency(fact_pos)

    fact_mixed = algebra_tiles_scene("2*x^2 + x - 3", mode="factor_rectangle")
    assert verify_algebra_tiles_consistency(fact_mixed)

    # Completing the square (both remainder > 0 and zero-pair compensation < 0)
    cts1 = algebra_tiles_scene("x^2 + 6*x + 5", mode="complete_the_square")
    assert cts1.completed_square == "(x + 3)^2 - 4"
    assert cts1.added_zero_pairs == 4
    assert verify_algebra_tiles_consistency(cts1)

    cts2 = algebra_tiles_scene("x^2 - 4*x + 7", mode="complete_the_square")
    assert cts2.completed_square == "(x - 2)^2 + 3"
    assert verify_algebra_tiles_consistency(cts2)

    for scene in (rep, fact_pos, fact_mixed, cts1, cts2):
        raw = visual_scene_json(scene)
        assert visual_scene_from_json(raw) == scene
        assert "<rect" in visual_scene_svg(scene)

    # Consistency check rejects tampered tile counts
    with pytest.raises(ValueError, match="do not match expression"):
        AlgebraTilesScene(
            mode="represent",
            variable="x",
            expression="x^2 + 2*x + 1",
            x2_count=1,
            x_count=2,
            unit_count=1,
            tiles=(
                AlgebraTile(tile_type="x2", role="positive", x=0.0, y=0.0, width=2.0, height=2.0),
                AlgebraTile(tile_type="x", role="positive", x=2.0, y=0.0, width=1.0, height=2.0),
                AlgebraTile(tile_type="1", role="positive", x=3.0, y=0.0, width=1.0, height=1.0),
            ),
        )


def test_equation_balance_graph_transformation_geometry_and_number_line() -> None:
    solver = Solver()
    res = solver.solve("solve(2*x + 3 = 11, x)")
    assert isinstance(res, ExactResult)
    bal = equation_balance_scene(res)
    assert bal is not None
    assert bal.variable == "x"
    assert len(bal.states) >= 2
    assert all(st.tilt == 0.0 for st in bal.states)
    assert visual_scene_from_json(visual_scene_json(bal)) == bal
    assert "<line" in visual_scene_svg(bal)

    bal_str = equation_balance_scene("3*x - 2 = 10")
    assert bal_str is not None
    assert len(bal_str.states) == 1

    # Graph transformation scene from Part 15
    gt = graph_transformation_scene(
        "x^2",
        shift_x=2.0,
        shift_y=1.0,
        scale_y=2.0,
        reflect_x=True,
        frames=4,
    )
    assert gt.scene_kind == "graph_transformation"
    assert len(gt.keyframes) == 4
    assert gt.static_end_frame == gt.keyframes[-1].scene
    assert visual_scene_from_json(visual_scene_json(gt)) == gt
    assert "<polyline" in visual_scene_svg(gt)

    # Geometry construction scene from Part 18
    gc = geometry_construction_scene("triangle_sss", sides=(3.0, 4.0, 5.0))
    assert gc.scene_kind == "geometry_construction"
    assert gc.construction == gc.geometry_scene.construction
    assert visual_scene_from_json(visual_scene_json(gc)) == gc
    assert "<line" in visual_scene_svg(gc)

    gc_rect = geometry_construction_scene("rectangle", width=4.0, height=2.0)
    gc_poly = geometry_construction_scene("regular_polygon", n=6, side_length=1.5)
    gc_circ = geometry_construction_scene("circle", radius=2.5)
    assert (
        len(gc_rect.construction) >= 1
    )
    assert (
        len(gc_poly.construction) >= 1
    )
    assert (
        len(gc_circ.construction) >= 1
    )

    # NumberLineScene: comparisons, intervals, and inequalities
    nl_cmp = number_line_visual_scene("3/4 > 2/3")
    nl_iv = number_line_visual_scene("[1, 5)")
    nl_ineq = number_line_visual_scene("2*x - 1 <= 5")
    for nl in (nl_cmp, nl_iv, nl_ineq):
        assert visual_scene_from_json(visual_scene_json(nl)) == nl
        assert "<circle" in visual_scene_svg(nl)


def test_step_animation_1_to_1_integrity_and_unsupported_guard() -> None:
    solver = Solver()
    res = solver.solve("solve(2*x + 3 = 11, x)")
    assert isinstance(res, ExactResult)
    anim = build_step_animation(res)
    assert anim is not None
    assert verify_step_animation_integrity(anim, res)
    assert len(anim.keyframes) == len(res.steps)
    for kf in anim.keyframes:
        assert kf.static_end_state.label.startswith(f"Step {kf.step_number}:")
        assert 0.0 <= kf.t <= 1.0
    assert visual_scene_from_json(visual_scene_json(anim)) == anim
    assert "<text" in visual_scene_svg(anim)

    # Unsupported / opaque steps must produce NO animation rather than misleading frames
    q = parse("solve(x = 1, x)")
    unsolved = UnsolvedResult(query=q, reason="unsupported", reason_code="unsupported", steps=())
    assert build_step_animation(unsolved) is None

    opaque_res = ExactResult(
        query=q,
        value=ScalarValue(expression=parse_expression("1")),
        steps=(
            SolutionStep(
                rule="backend_solve",
                before=parse_expression("x = 1"),
                after=Symbol(name=Identifier("1")),
                explanation="Opaque backend fallback.",
                verification=Verification(
                    method=VerificationMethod.BACKEND_IDENTITY, detail="test"
                ),
            ),
        ),
    )
    assert build_step_animation(opaque_res) is None
    tampered_anim = replace(anim, keyframes=anim.keyframes[:-1])
    assert not verify_step_animation_integrity(tampered_anim, res)


def test_include_scenes_gating_and_no_color_or_pixel_fields() -> None:
    solver = Solver()

    # Default & RESULT_ONLY emit NO scenes
    default_res = solver.solve("solve(2*x + 3 = 11, x)")
    assert isinstance(default_res, ExactResult)
    assert default_res.scenes == ()
    assert solve_payload(default_res).scenes == ()

    ro_res = solver.solve("solve(2*x + 3 = 11, x)", options=SolveOptions(mode="RESULT_ONLY"))
    assert isinstance(ro_res, ExactResult)
    assert ro_res.scenes == ()
    assert solver.preview("solve(2*x + 3 = 11, x)").as_dict().get("scenes") is None

    # include_scenes=True enables scenes on Solver.solve (both FULL and RESULT_ONLY) and solve_payload
    with_scenes = solver.solve("solve(2*x + 3 = 11, x)", options=SolveOptions(include_scenes=True))
    assert isinstance(with_scenes, ExactResult)
    assert {getattr(s, "scene_kind", "number_line") for s in with_scenes.scenes} == {
        "equation_balance",
        "step_animation",
    }
    payload = solve_payload(with_scenes)
    assert len(payload.scenes) == 2

    ro_with_scenes = solver.solve(
        "simplify(1/3 + 1/4)",
        options=SolveOptions(mode="RESULT_ONLY", include_scenes=True),
    )
    assert isinstance(ro_with_scenes, ExactResult)
    assert any(
        getattr(s, "scene_kind", "number_line") == "fraction_bar" for s in ro_with_scenes.scenes
    )

    fact_scenes = scenes_for_result(solver.solve("factor(x^2 + 5*x + 6)"))
    assert any(getattr(s, "scene_kind", "number_line") == "algebra_tiles" for s in fact_scenes)

    # Ensure JSON scene payloads contain semantic roles & relative coords, never colors/px
    for scene in (*with_scenes.scenes, *fact_scenes):
        raw_json = visual_scene_json(scene)
        assert "color" not in raw_json.lower()
        assert "px" not in raw_json.lower()

    # Lazy solve_payload(default_res, include_scenes=True) generates scenes without mutating result
    lazy_payload = solve_payload(default_res, include_scenes=True)
    assert len(lazy_payload.scenes) == 2


def test_scenes_edge_and_error_branches() -> None:
    nl_inf = number_line_visual_scene("(-oo, 3]")
    assert nl_inf.intervals[0].start is None
    assert nl_inf.intervals[0].end == pytest.approx(3.0)
    assert "<circle" in visual_scene_svg(nl_inf)

    # Zero-pair / constant polynomial & negative fraction multiply
    rep_neg = algebra_tiles_scene("-x^2 + 0*x - 2", mode="represent")
    assert verify_algebra_tiles_consistency(rep_neg)
    neg_mul = fraction_bar_scene("-2/3", "3/5", operation="multiply")
    assert neg_mul.result_fraction == "-2/5"

    with pytest.raises(ValueError, match="requires a right fraction"):
        fraction_bar_scene("1/2", operation="add")
    with pytest.raises(ValueError, match="division by zero"):
        fraction_bar_scene("1/2", "0", operation="divide")
    with pytest.raises(ValueError, match="degree <= 2"):
        algebra_tiles_scene("x^3 + 1")
    with pytest.raises(ValueError, match="integer coefficients"):
        algebra_tiles_scene("1/2 * x^2 + 1")
    with pytest.raises(ValueError, match="negative discriminant"):
        algebra_tiles_scene("x^2 + 1", mode="factor_rectangle")
    with pytest.raises(ValueError, match="even|integer k"):
        algebra_tiles_scene("x^2 + 3*x + 1", mode="complete_the_square")
    with pytest.raises(ValueError, match="3 side lengths"):
        geometry_construction_scene("triangle_sss", sides=(3.0, 4.0))
    with pytest.raises(ValueError, match="unknown visual scene_kind"):
        visual_scene_from_json('{"scene_kind":"unknown_kind"}')
