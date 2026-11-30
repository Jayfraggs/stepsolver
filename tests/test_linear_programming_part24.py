"""Tests for Part 24 Linear Programming: graphical solver, two-phase Bland's simplex, scenes, and Part 08 methods."""

from __future__ import annotations

import random
from fractions import Fraction

import pytest

from stepsolver import (
    ExactResult,
    MethodRegistry,
    Solver,
    UnsolvedResult,
    Viewport,
    format_value,
    graph_scene_from_json,
    graph_scene_json,
    graph_scene_svg,
    parse,
)
from stepsolver.ast import Number, Symbol
from stepsolver.derivation.linear_programming import (
    LinearConstraint,
    LinearProgramSpec,
    LPSense,
    lp_feasible_scene,
    lp_graphical_steps,
    lp_simplex_steps,
    make_lp_query,
    normalize_lp_spec,
)
from stepsolver.results import MappingValue, ScalarValue, SequenceValue


def _extract_mapping(result: ExactResult) -> dict[str, object]:
    assert isinstance(result.value, MappingValue)
    out: dict[str, object] = {}
    for entry in result.value.entries:
        assert isinstance(entry.key, Symbol)
        key = str(entry.key.name)
        out[key] = entry.value
    return out


def _as_fraction(val: object) -> Fraction:
    assert isinstance(val, ScalarValue)
    assert isinstance(val.expression, Number)
    return val.expression.value


def _brute_force_2d_oracle(
    sense: str,
    c: tuple[Fraction, Fraction],
    constraints: list[tuple[tuple[Fraction, Fraction], str, Fraction]],
    non_neg: tuple[bool, bool] = (True, True),
) -> tuple[str, Fraction | None, set[tuple[Fraction, Fraction]]]:
    """Independent reference oracle: brute-force intersect all half-plane pairs + ray check."""
    # Convert all inequalities to a*x + b*y <= rhs
    planes: list[tuple[Fraction, Fraction, Fraction]] = []
    for (a, b), op, rhs in constraints:
        if op in ("<=", "="):
            planes.append((a, b, rhs))
        if op in (">=", "="):
            planes.append((-a, -b, -rhs))
    if non_neg[0]:
        planes.append((Fraction(-1), Fraction(0), Fraction(0)))
    if non_neg[1]:
        planes.append((Fraction(0), Fraction(-1), Fraction(0)))

    pts: set[tuple[Fraction, Fraction]] = set()
    for i in range(len(planes)):
        a1, b1, c1 = planes[i]
        for j in range(i + 1, len(planes)):
            a2, b2, c2 = planes[j]
            det = a1 * b2 - a2 * b1
            if det == 0:
                continue
            vx = (c1 * b2 - c2 * b1) / det
            vy = (a1 * c2 - a2 * c1) / det
            if all(pa * vx + pb * vy <= pc for pa, pb, pc in planes):
                pts.add((vx, vy))

    if not pts:
        return "infeasible", None, set()

    # Check extreme rays along rotated constraint normals.
    sign = Fraction(1) if sense == "max" else Fraction(-1)
    for pa, pb, _ in planes:
        for dx, dy in ((-pb, pa), (pb, -pa)):
            if (dx != 0 or dy != 0) and all(qa * dx + qb * dy <= 0 for qa, qb, _ in planes):
                if sign * (c[0] * dx + c[1] * dy) > 0:
                    return "unbounded", None, set()

    vals = {pt: c[0] * pt[0] + c[1] * pt[1] for pt in pts}
    best = max(vals.values()) if sense == "max" else min(vals.values())
    opt_pts = {pt for pt, val in vals.items() if val == best}
    return "optimal", best, opt_pts


def test_textbook_2d_lp_graphical_and_simplex_agree() -> None:
    solver = Solver()
    # max 3x + 2y s.t. x + y <= 4, 2x + y <= 6, x,y >= 0 -> optimal (2, 2), z* = 10
    res_g = solver.solve_lp(
        "max",
        "3*x + 2*y",
        ["x + y <= 4", "2*x + y <= 6"],
        method="graphical",
    )
    res_s = solver.solve_lp(
        "max",
        [3, 2],
        [([1, 1], "<=", 4), ([2, 1], "<=", 6)],
        variables=("x", "y"),
        method="simplex",
    )
    assert isinstance(res_g, ExactResult)
    assert isinstance(res_s, ExactResult)
    assert format_value(res_g.value) == format_value(res_s.value)

    mg = _extract_mapping(res_g)
    assert _as_fraction(mg["x"]) == Fraction(2)
    assert _as_fraction(mg["y"]) == Fraction(2)
    assert _as_fraction(mg["objective_value"]) == Fraction(10)
    assert [step.rule for step in res_g.steps] == [
        "lp.graphical_half_planes",
        "lp.feasible_vertices",
        "lp.vertex_evaluation",
    ]
    assert any(step.rule == "lp.simplex_phase2_pivot" for step in res_s.steps)
    assert res_s.steps[-1].rule == "lp.simplex_optimal"


def test_minimization_two_phase_simplex_ge_and_eq_and_negative_rhs() -> None:
    solver = Solver()
    # min 4x + 5y s.t. -x - 2y <= -6 (i.e. x + 2y >= 6), 3x + y >= 6, x,y >= 0
    # Optimum at (6/5, 12/5), z* = 84/5
    constraints = [
        LinearConstraint(
            coefficients=(Fraction(-1), Fraction(-2)), operator="<=", rhs=Fraction(-6)
        ),
        LinearConstraint(coefficients=(Fraction(3), Fraction(1)), operator=">=", rhs=Fraction(6)),
    ]
    res_g = solver.solve_lp("min", [4, 5], constraints, method="graphical")
    res_s = solver.solve_lp("min", [4, 5], constraints, method="simplex")
    assert isinstance(res_g, ExactResult)
    assert isinstance(res_s, ExactResult)
    assert format_value(res_g.value) == format_value(res_s.value)

    m = _extract_mapping(res_s)
    assert _as_fraction(m["x"]) == Fraction(6, 5)
    assert _as_fraction(m["y"]) == Fraction(12, 5)
    assert _as_fraction(m["objective_value"]) == Fraction(84, 5)
    assert any(step.rule == "lp.simplex_phase1_pivot" for step in res_s.steps)


def test_3d_lp_with_equality_and_redundant_row_and_graphical_guard() -> None:
    solver = Solver()
    # min x1 + 2*x2 + 3*x3
    # s.t. x1 + x2 + x3 = 6
    #      2*x1 + 2*x2 + 2*x3 = 12 (redundant equality testing Phase 1 cleanup)
    #      x1 >= 1, x2 <= 3, x1,x2,x3 >= 0
    # Best: put weight on cheapest x1: x2 = 0, x3 = 0, x1 = 6 -> z* = 6
    constraints = [
        ([1, 1, 1], "=", 6),
        ([2, 2, 2], "=", 12),
        ([1, 0, 0], ">=", 1),
        ([0, 1, 0], "<=", 3),
    ]
    res_s = solver.solve_lp("min", [1, 2, 3], constraints, method="simplex")
    assert isinstance(res_s, ExactResult)
    m = _extract_mapping(res_s)
    assert _as_fraction(m["x1"]) == Fraction(6)
    assert _as_fraction(m["x2"]) == Fraction(0)
    assert _as_fraction(m["x3"]) == Fraction(0)
    assert _as_fraction(m["objective_value"]) == Fraction(6)

    # 3D graphical method rejects cleanly with unsupported
    res_g = solver.solve_lp("min", [1, 2, 3], constraints, method="graphical")
    assert isinstance(res_g, UnsolvedResult)
    assert res_g.reason_code == "unsupported"


def test_free_variable_and_zero_constraints_cases() -> None:
    solver = Solver()
    # min x - 2*y with x free, y >= 0, x >= -3, x + y <= 5 -> max y=8 at x=-3? Wait: x >= -3, y >= 0, x + y <= 5 ->
    # min x - 2*y at (-3, 8) -> z = -3 - 16 = -19.
    res = solver.solve_lp(
        "min",
        [1, -2],
        [([1, 0], ">=", -3), ([1, 1], "<=", 5)],
        non_negative=(False, True),
        method="simplex",
    )
    assert isinstance(res, ExactResult)
    m = _extract_mapping(res)
    assert _as_fraction(m["x"]) == Fraction(-3)
    assert _as_fraction(m["y"]) == Fraction(8)
    assert _as_fraction(m["objective_value"]) == Fraction(-19)

    # Zero constraints bounded at origin: max -x - 2*y s.t. x,y >= 0
    res_zero = solver.solve_lp("max", [-1, -2], [], method="simplex")
    assert isinstance(res_zero, ExactResult)
    mz = _extract_mapping(res_zero)
    assert _as_fraction(mz["objective_value"]) == Fraction(0)

    # Zero constraints unbounded: max x - y s.t. x,y >= 0
    res_unb = solver.solve_lp("max", [1, -1], [], method="simplex")
    assert isinstance(res_unb, UnsolvedResult)
    assert res_unb.reason_code == "unbounded"


def test_infeasible_lp_honest_outcome_and_empty_scene() -> None:
    solver = Solver()
    constraints = ["x + y <= 2", "x + y >= 5"]
    res_g = solver.solve_lp("max", "x + y", constraints, method="graphical")
    res_s = solver.solve_lp("max", "x + y", constraints, method="simplex")
    assert isinstance(res_g, UnsolvedResult)
    assert res_g.reason_code == "infeasible"
    assert isinstance(res_s, UnsolvedResult)
    assert res_s.reason_code == "infeasible"
    assert res_g.steps
    assert res_s.steps

    scene = solver.graph_feasible_region("max", "x + y", constraints)
    assert scene.scene_kind == "region"
    assert len(scene.regions) == 1
    assert scene.regions[0].is_empty is True
    assert scene.regions[0].polygons == ()


def test_unbounded_lp_and_unbounded_feasible_with_finite_optimum() -> None:
    solver = Solver()
    # Unbounded maximization: x - y <= 2, y >= 0, max x + y
    res_g = solver.solve_lp("max", "x + y", ["x - y <= 2"], method="graphical")
    res_s = solver.solve_lp("max", "x + y", ["x - y <= 2"], method="simplex")
    assert isinstance(res_g, UnsolvedResult)
    assert res_g.reason_code == "unbounded"
    assert isinstance(res_s, UnsolvedResult)
    assert res_s.reason_code == "unbounded"

    # Unbounded feasible region with FINITE minimum: min 2*x + 3*y s.t. x + y >= 4, x,y >= 0 -> (4, 0), z*=8
    fin_g = solver.solve_lp("min", "2*x + 3*y", ["x + y >= 4"], method="graphical")
    fin_s = solver.solve_lp("min", "2*x + 3*y", ["x + y >= 4"], method="simplex")
    assert isinstance(fin_g, ExactResult)
    assert isinstance(fin_s, ExactResult)
    assert format_value(fin_g.value) == format_value(fin_s.value)
    assert _as_fraction(_extract_mapping(fin_g)["objective_value"]) == Fraction(8)

    scene = solver.graph_feasible_region("min", "2*x + 3*y", ["x + y >= 4"])
    assert scene.regions[0].is_empty is False
    assert scene.regions[0].is_bounded is False


def test_multiple_optima_optimal_edge_and_optimal_ray() -> None:
    solver = Solver()
    # Objective 2*x + 4*y parallel to x + 2*y <= 6
    # Additional bounds: x <= 4, y <= 2 -> optimal edge between (2, 2) and (4, 1), z* = 12
    constraints = ["x + 2*y <= 6", "x <= 4", "y <= 2"]
    res_g = solver.solve_lp("max", "2*x + 4*y", constraints, method="graphical")
    res_s = solver.solve_lp("max", "2*x + 4*y", constraints, method="simplex")
    assert isinstance(res_g, ExactResult)
    assert isinstance(res_s, ExactResult)
    assert format_value(res_g.value) == format_value(res_s.value)

    m = _extract_mapping(res_g)
    assert _as_fraction(m["objective_value"]) == Fraction(12)
    status_val = m["status"]
    assert isinstance(status_val, ScalarValue)
    assert isinstance(status_val.expression, Symbol)
    assert str(status_val.expression.name) == "multiple_optima"
    edge_pts = m["optimal_vertices"]
    assert isinstance(edge_pts, SequenceValue)
    assert len(edge_pts.items) == 2

    # Multiple optima along an unbounded optimal ray: min x + y s.t. x + y >= 2, x,y >= 0
    ray_g = solver.solve_lp("min", "x + y", ["x + y >= 2"], method="graphical")
    ray_s = solver.solve_lp("min", "x + y", ["x + y >= 2"], method="simplex")
    assert isinstance(ray_g, ExactResult)
    assert isinstance(ray_s, ExactResult)
    assert format_value(ray_g.value) == format_value(ray_s.value)


def test_degenerate_vertices_and_blands_rule_termination() -> None:
    solver = Solver()
    # Degenerate vertex at (2, 2): x + y <= 4, x <= 2, y <= 2, 3*x + y <= 8 all meet at (2, 2)
    constraints = ["x + y <= 4", "x <= 2", "y <= 2", "3*x + y <= 8"]
    res_g = solver.solve_lp("max", "x + y", constraints, method="graphical")
    res_s = solver.solve_lp("max", "x + y", constraints, method="simplex")
    assert isinstance(res_g, ExactResult)
    assert isinstance(res_s, ExactResult)
    assert format_value(res_g.value) == format_value(res_s.value)
    assert any(note.label == "degenerate_vertices" for step in res_g.steps for note in step.notes)

    # Classic Beale cycling example (Bland's rule prevents infinite loop and reaches exact optimum)
    beale_c = [Fraction(3, 4), Fraction(-20), Fraction(1, 2), Fraction(-6)]
    beale_rows = [
        ([Fraction(1, 4), Fraction(-8), Fraction(-1), Fraction(9)], "<=", Fraction(0)),
        ([Fraction(1, 2), Fraction(-12), Fraction(-1, 2), Fraction(3)], "<=", Fraction(0)),
        ([Fraction(0), Fraction(0), Fraction(1), Fraction(0)], "<=", Fraction(1)),
    ]
    res_beale = solver.solve_lp("max", beale_c, beale_rows, method="simplex")
    assert isinstance(res_beale, ExactResult)
    mb = _extract_mapping(res_beale)
    assert _as_fraction(mb["objective_value"]) == Fraction(5, 4)
    assert any("degenerate pivot" in step.explanation for step in res_beale.steps)


def test_integer_programming_returns_unsupported() -> None:
    solver = Solver()
    res = solver.solve_lp("max", "3*x + 2*y", ["x + y <= 4"], integer=True)
    assert isinstance(res, UnsolvedResult)
    assert res.reason_code == "unsupported"
    assert res.steps
    assert res.steps[0].rule == "lp.integer_unsupported"


def test_random_2d_feasible_problems_against_oracle_and_simplex() -> None:
    rng = random.Random(20261129)
    solver = Solver()
    tested_feasible = 0
    for _ in range(30):
        # Construct guaranteed non-empty feasible polygon around (0, 0) via positive rhs <= constraints,
        # occasionally adding a valid >= cut that still preserves a feasible interior.
        sense: LPSense = "max" if rng.randrange(2) == 0 else "min"
        c0 = Fraction(rng.randint(-5, 6))
        c1 = Fraction(rng.randint(-5, 6))
        if c0 == 0 and c1 == 0:
            c0 = Fraction(2)
        constraints: list[tuple[tuple[Fraction, Fraction], str, Fraction]] = []
        for _k in range(rng.randint(2, 5)):
            a = Fraction(rng.randint(-2, 5))
            b = Fraction(rng.randint(-2, 5))
            if a == 0 and b == 0:
                a = Fraction(1)
            # Pick rhs >= max(0, a + b) so (1, 1) is always strictly/weakly feasible!
            val_at_11 = a + b
            rhs = max(Fraction(0), val_at_11) + Fraction(rng.randint(1, 5))
            constraints.append(((a, b), "<=", rhs))
        # Optional >= constraint satisfied at (1, 1)
        if rng.random() < 0.4:
            ga = Fraction(rng.randint(1, 3))
            gb = Fraction(rng.randint(1, 3))
            grhs = Fraction(rng.randint(1, int(ga + gb)))
            constraints.append(((ga, gb), ">=", grhs))

        oracle_status, oracle_val, oracle_pts = _brute_force_2d_oracle(sense, (c0, c1), constraints)
        res_g = solver.solve_lp(sense, [c0, c1], constraints, method="graphical")
        res_s = solver.solve_lp(sense, [c0, c1], constraints, method="simplex")

        if oracle_status == "unbounded":
            assert isinstance(res_g, UnsolvedResult)
            assert res_g.reason_code == "unbounded"
            assert isinstance(res_s, UnsolvedResult)
            assert res_s.reason_code == "unbounded"
        else:
            assert oracle_status == "optimal"
            assert oracle_val is not None
            assert isinstance(res_g, ExactResult)
            assert isinstance(res_s, ExactResult)
            assert format_value(res_g.value) == format_value(res_s.value)
            m = _extract_mapping(res_g)
            assert _as_fraction(m["objective_value"]) == oracle_val
            sol_pt = (_as_fraction(m["x"]), _as_fraction(m["y"]))
            assert sol_pt in oracle_pts
            tested_feasible += 1
    assert tested_feasible >= 15


def test_part08_method_registry_registration_and_cross_validation() -> None:
    registry = MethodRegistry.with_defaults()

    # 2-variable LP supports both lp-graphical and lp-simplex and cross-validates cleanly
    spec_2d = normalize_lp_spec("max", [5, 4], [([6, 4], "<=", 24), ([1, 2], "<=", 6)])
    q2 = make_lp_query(spec_2d)
    titles_2d = {m.id for m in registry.applicable_methods(q2)}
    assert {"lp-graphical", "lp-simplex"}.issubset(titles_2d)
    derivations = registry.cross_validate(q2)
    lp_derivs = [d for d in derivations if d.method_id.startswith("lp-")]
    assert len(lp_derivs) == 2
    assert isinstance(lp_derivs[0].result, ExactResult)
    assert isinstance(lp_derivs[1].result, ExactResult)
    assert format_value(lp_derivs[0].result.value) == format_value(lp_derivs[1].result.value)

    # 3-variable LP supports lp-simplex ONLY (lp-graphical does not apply)
    spec_3d = normalize_lp_spec("max", [1, 2, 3], [([1, 1, 1], "<=", 5)])
    q3 = make_lp_query(spec_3d)
    titles_3d = {m.id for m in registry.applicable_methods(q3)}
    assert "lp-simplex" in titles_3d
    assert "lp-graphical" not in titles_3d

    # Integer spec is rejected by both methods in MethodRegistry
    spec_int = LinearProgramSpec(
        sense="max",
        objective=(Fraction(1), Fraction(1)),
        constraints=(
            LinearConstraint(
                coefficients=(Fraction(1), Fraction(1)), operator="<=", rhs=Fraction(2)
            ),
        ),
        variables=("x", "y"),
        non_negative=(True, True),
        integer=True,
    )
    res_int_g = lp_graphical_steps(spec_int)
    res_int_s = lp_simplex_steps(spec_int)
    assert isinstance(res_int_g, UnsolvedResult)
    assert isinstance(res_int_s, UnsolvedResult)
    assert res_int_g.reason_code == "unsupported"
    assert res_int_s.reason_code == "unsupported"

    # Non-LP query is unaffected
    q_non = parse("solve(x^2 - 5*x + 6 = 0, x)")
    assert not any(m.id.startswith("lp-") for m in registry.applicable_methods(q_non))


def test_lp_feasible_scene_serialization_and_svg() -> None:
    solver = Solver()
    scene = solver.graph_feasible_region(
        "max",
        "3*x + 2*y",
        ["x + y <= 4", "2*x + y <= 6"],
    )
    assert scene.scene_kind == "region"
    assert len(scene.regions) == 1
    region = scene.regions[0]
    assert region.is_empty is False
    assert region.is_bounded is True
    assert set(region.exact_vertices) == {("0", "0"), ("3", "0"), ("2", "2"), ("0", "4")}
    assert any(
        m.kind == "extremum"
        and m.analysis_ref == "optimal"
        and abs(m.x - 2.0) < 1e-12
        and abs(m.y - 2.0) < 1e-12
        for m in scene.markers
    )

    payload = graph_scene_json(scene)
    assert graph_scene_from_json(payload) == scene
    svg = graph_scene_svg(scene)
    assert "<polygon" in svg
    assert "<polyline" in svg

    explicit_vp = lp_feasible_scene(
        "max",
        "x + y",
        ["x <= 2", "y <= 2"],
        viewport=Viewport(x_min=-1.0, x_max=4.0, y_min=-1.0, y_max=4.0),
    )
    assert explicit_vp.viewport.x_max == pytest.approx(4.0)


def test_lp_auto_dispatch_parallel_slab_and_validation_errors() -> None:
    solver = Solver()
    # Auto dispatch picks graphical for 2D and simplex for 3D
    res_2d = solver.solve_lp("max", [1.5, 2.5], [([1.0, 1.0], "<=", "4.0")], method="auto")
    assert isinstance(res_2d, ExactResult)
    res_3d = solver.solve_lp("max", [1, 2, 3], [([1, 1, 1], "<=", 5)], method="auto")
    assert isinstance(res_3d, ExactResult)

    # Constant plane 0*x + 0*y <= -1 -> immediate infeasible
    res_const_inf = solver.solve_lp(
        "max",
        [1, 1],
        [([0, 0], "<=", -1)],
        non_negative=False,
        method="graphical",
    )
    assert isinstance(res_const_inf, UnsolvedResult)
    assert res_const_inf.reason_code == "infeasible"

    # Parallel-only feasible strip 1 <= x <= 3 with non_negative=False (min x = 1)
    res_slab = solver.solve_lp(
        "min",
        [1, 0],
        [([1, 0], ">=", 1), ([1, 0], "<=", 3)],
        non_negative=False,
        method="graphical",
    )
    assert isinstance(res_slab, ExactResult)
    assert _as_fraction(_extract_mapping(res_slab)["objective_value"]) == Fraction(1)

    # Empty constraint sequence in graphical mode is unbounded for non-zero objective
    res_empty_c = solver.solve_lp("max", [1, 1], [], non_negative=False, method="graphical")
    assert isinstance(res_empty_c, UnsolvedResult)
    assert res_empty_c.reason_code == "unbounded"

    with pytest.raises(ValueError, match="dimension"):
        solver.solve_lp("max", [1, 2], [([1, 2, 3], "<=", 4)])
    with pytest.raises(ValueError, match="linear"):
        solver.solve_lp("max", "x^2 + y", ["x + y <= 1"])
    with pytest.raises(ValueError, match="strict"):
        solver.solve_lp("max", "x + y", ["x + y < 2"])
    with pytest.raises(ValueError, match="unsupported LP constraint operator"):
        solver.solve_lp("max", [1, 1], [([1, 1], "<", 2)])
