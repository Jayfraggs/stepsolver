"""Tests for Part 20: Calculus I derivatives, limits (all indeterminate forms), tangents, critical points, and continuity."""

from __future__ import annotations

import random
from fractions import Fraction

import pytest
import sympy as sp

from stepsolver import (
    DivergentResult,
    ExactResult,
    MappingValue,
    ScalarValue,
    SequenceValue,
    Solver,
    UnsolvedResult,
)
from stepsolver.ast import Symbol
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
    return Solver()


def test_seeded_derivatives_rules_trig_hyperbolic_any_base_and_higher_order(solver: Solver) -> None:
    """Seeded derivative families across trig, inverse trig, hyperbolic, any-base a^u, chain, and higher order."""
    rng = random.Random(2026)
    x_sym = sp.Symbol("x", real=True)
    # Seeded coefficient/shift polynomial & chain families
    for _ in range(5):
        a = rng.randint(1, 5)
        b = rng.randint(1, 5)
        c = rng.randint(-4, 4)
        expr_str = f"{a}*x^3 + ({c})*x + {b}*sin({a}*x + 1)"
        res = solver.differentiate(expr_str)
        assert isinstance(res, ExactResult)
        assert res.steps
        assert all(s.rule != "Compute exact result" for s in res.steps)
        expected = sp.diff(a * x_sym**3 + c * x_sym + b * sp.sin(a * x_sym + 1), x_sym)
        assert sp.simplify(_to_sym(res.value) - expected) == _ZERO

    # Trig / inverse trig / hyperbolic / a^u rules + higher order
    elementary_cases = (
        ("sec(2*x)", sp.Integer(2) * sp.sec(2 * x_sym) * sp.tan(2 * x_sym)),
        ("csc(x)", -sp.csc(x_sym) * sp.cot(x_sym)),
        ("cot(x)", -(1 + sp.cot(x_sym) ** 2)),
        ("asec(x)", sp.diff(sp.asec(x_sym), x_sym)),
        ("sech(x)", -sp.sech(x_sym) * sp.tanh(x_sym)),
        ("coth(x)", -1 / sp.sinh(x_sym) ** 2),
        ("acosh(x)", 1 / (sp.sqrt(x_sym - 1) * sp.sqrt(x_sym + 1))),
        ("atanh(x)", 1 / (1 - x_sym**2)),
        ("2^(3*x)", 3 * (sp.Integer(2) ** (3 * x_sym)) * sp.log(sp.Integer(2))),
    )
    for expr_str, expected in elementary_cases:
        res = solver.differentiate(expr_str)
        assert isinstance(res, ExactResult)
        assert res.steps
        assert all(s.rule != "Compute exact result" for s in res.steps)
        assert sp.simplify(_to_sym(res.value) - expected) == _ZERO

    higher = solver.differentiate("x^4 + sin(x)", order=3)
    assert isinstance(higher, ExactResult)
    assert sp.simplify(_to_sym(higher.value) - (24 * x_sym - sp.cos(x_sym))) == _ZERO


def test_limit_definition_logarithmic_and_implicit_differentiation(solver: Solver) -> None:
    """Verify selectable differentiation methods and implicit dy/dx."""
    # Limit definition
    lim_def = solver.differentiate("3*x^2 - 2*x + 5", method="limit_definition")
    assert isinstance(lim_def, ExactResult)
    assert len(lim_def.steps) == 3
    x_sym = sp.Symbol("x", real=True)
    assert sp.simplify(_to_sym(lim_def.value) - (6 * x_sym - 2)) == _ZERO

    # Logarithmic differentiation on x^x and product powers
    log_diff = solver.differentiate("x^x", method="logarithmic")
    assert isinstance(log_diff, ExactResult)
    assert len(log_diff.steps) == 3
    assert sp.simplify(_to_sym(log_diff.value) - (x_sym**x_sym * (sp.log(x_sym) + 1))) == _ZERO

    # Implicit differentiation: circle x^2 + y^2 = 25 at (3, 4) -> slope -3/4
    imp = solver.implicit_differentiate("x^2 + y^2 = 25", point=(3, 4))
    assert isinstance(imp, ExactResult)
    assert isinstance(imp.value, MappingValue)
    assert sp.simplify(_to_sym(_map_get(imp.value, "slope")) - sp.Rational(-3, 4)) == _ZERO

    # Symbolic implicit dy/dx without point: x*y + y^3 = 1 -> -y / (x + 3*y^2)
    imp_sym = solver.implicit_differentiate("x*y + y^3 = 1")
    assert isinstance(imp_sym, ExactResult)
    y_sym = sp.Symbol("y", real=True)
    assert sp.simplify(_to_sym(imp_sym.value) + y_sym / (x_sym + 3 * y_sym**2)) == _ZERO

    # Vertical tangent / dF/dy = 0
    vert = solver.implicit_differentiate("x^2 + y^2 = 25", point=(5, 0))
    assert isinstance(vert, UnsolvedResult)
    assert vert.reason_code == "undefined"


def test_tangent_normal_lines_and_critical_points(solver: Solver) -> None:
    """Verify tangent/normal equations, Part 13 analysis_ref linking, and critical point classification."""
    tn = solver.tangent_and_normal("x^3 - 3*x", 2)
    assert isinstance(tn, ExactResult)
    assert isinstance(tn.value, MappingValue)
    x_sym = sp.Symbol("x", real=True)
    assert sp.simplify(_to_sym(_map_get(tn.value, "y0")) - 2) == _ZERO
    assert sp.simplify(_to_sym(_map_get(tn.value, "slope")) - 9) == _ZERO
    assert sp.simplify(_to_sym(_map_get(tn.value, "tangent")) - (9 * (x_sym - 2) + 2)) == _ZERO
    assert (
        sp.simplify(_to_sym(_map_get(tn.value, "normal")) - (-sp.Rational(1, 9) * (x_sym - 2) + 2))
        == _ZERO
    )
    ref_val = str(_to_sym(_map_get(tn.value, "analysis_ref")))
    assert "tangent-at-2" in ref_val

    # Horizontal tangent gives vertical normal x = x0
    tn_flat = solver.tangent_and_normal("x^2 - 4*x + 5", 2)
    assert isinstance(tn_flat, ExactResult)
    assert isinstance(tn_flat.value, MappingValue)
    assert _to_sym(_map_get(tn_flat.value, "slope")) == _ZERO
    assert _to_sym(_map_get(tn_flat.value, "normal")) == sp.Integer(2)

    # Non-differentiable corner
    corner = solver.tangent_and_normal("abs(x)", 0)
    assert isinstance(corner, UnsolvedResult)
    assert corner.reason_code == "undefined"

    # Critical points on x^3 - 3*x: x=-1 (local_maximum), x=1 (local_minimum)
    cp = solver.critical_points("x^3 - 3*x")
    assert isinstance(cp, ExactResult)
    assert isinstance(cp.value, MappingValue)
    pts_seq = _map_get(cp.value, "critical_points")
    cls_seq = _map_get(cp.value, "classifications")
    assert isinstance(pts_seq, SequenceValue)
    assert isinstance(cls_seq, SequenceValue)
    mapped = {
        _to_sym(p): str(_to_sym(c)) for p, c in zip(pts_seq.items, cls_seq.items, strict=True)
    }
    assert mapped == {sp.Integer(-1): "local_maximum", sp.Integer(1): "local_minimum"}


def test_limits_all_indeterminate_forms_preconditions_squeeze_and_continuity(
    solver: Solver,
) -> None:
    """Test direct substitution, factoring, conjugate, squeeze, all 7 L'Hopital forms, and continuity."""
    # Direct & algebraic & conjugate & special limits with Richardson check in details
    limit_cases = (
        ("(x^2 + 3*x)/(x + 1)", 1, None, sp.Integer(2)),
        ("(x^2 - 9)/(x - 3)", 3, None, sp.Integer(6)),
        ("(sqrt(x + 4) - 2)/x", 0, None, sp.Rational(1, 4)),
        ("sin(5*x)/x", 0, None, sp.Integer(5)),
        ("(exp(3*x) - 1)/x", 0, None, sp.Integer(3)),
        ("cos(2*x)/x", "oo", None, sp.Integer(0)),
        ("log(x)/x", "oo", None, sp.Integer(0)),
        ("x*log(x)", 0, "+", sp.Integer(0)),
        ("1/sin(x) - 1/x", 0, None, sp.Integer(0)),
        ("(1 + x)^(1/x)", 0, "+", sp.E),
        ("x^x", 0, "+", sp.Integer(1)),
        ("(exp(x) + x)^(1/x)", "oo", None, sp.E),
        ("x^(1/x)", "oo", None, sp.Integer(1)),
        ("(3*x^2 + 1)/(x^2 - 4)", "-oo", None, sp.Integer(3)),
    )
    for expr_str, pt, direction, expected in limit_cases:
        res = solver.calculus_limit(expr_str, pt, direction=direction)
        assert isinstance(res, ExactResult), f"{expr_str} at {pt} gave {res}"
        assert res.steps
        assert all(s.rule != "Compute exact result" for s in res.steps)
        assert sp.simplify(_to_sym(res.value) - expected) == _ZERO

    # Verify explicit Richardson extrapolation sanity check note is labelled as check, not proof
    chk_res = solver.calculus_limit("(exp(3*x) - 1)/x", 0, require_lhopital=True)
    assert isinstance(chk_res, ExactResult)
    assert "not proof" in chk_res.steps[-1].verification.detail

    # L'Hopital precondition negative tests: non-indeterminate & oscillating derivative ratio
    not_indet = solver.calculus_limit("(x + 2)/(x + 5)", 1, require_lhopital=True)
    assert isinstance(not_indet, UnsolvedResult)
    assert not_indet.reason_code == "precondition_failed"
    osc_ratio = solver.calculus_limit("(x + sin(x))/x", "oo", require_lhopital=True)
    assert isinstance(osc_ratio, UnsolvedResult)
    assert osc_ratio.reason_code == "precondition_failed"

    # Infinite limit & non-existent two-sided limit (left != right)
    inf_lim = solver.calculus_limit("1/(x - 2)", 2, direction="+")
    assert isinstance(inf_lim, DivergentResult)
    dne_lim = solver.calculus_limit("abs(x)/x", 0)
    assert isinstance(dne_lim, UnsolvedResult)
    assert dne_lim.reason_code == "undefined"

    # Continuity checks: continuous, removable, infinite, jump
    c_ok = solver.check_continuity("x^2 + 1", 2)
    assert isinstance(c_ok, ExactResult)
    assert isinstance(c_ok.value, MappingValue)
    assert str(_to_sym(_map_get(c_ok.value, "classification"))) == "continuous"

    c_rem = solver.check_continuity("(x^2 - 1)/(x - 1)", 1)
    assert isinstance(c_rem, ExactResult)
    assert isinstance(c_rem.value, MappingValue)
    assert str(_to_sym(_map_get(c_rem.value, "classification"))) == "removable_discontinuity"

    c_inf = solver.check_continuity("1/(x - 1)^2", 1)
    assert isinstance(c_inf, DivergentResult)

    c_jump = solver.check_continuity("abs(x)/x", 0)
    assert isinstance(c_jump, UnsolvedResult)
    assert c_jump.reason_code == "undefined"


def test_part20_edge_and_error_branches(solver: Solver) -> None:
    """Exercise error/unsupported/singular branches cleanly."""
    assert isinstance(solver.differentiate("x^2", order=0), UnsolvedResult)
    assert isinstance(
        solver.differentiate("x^2", order=2, method="limit_definition"), UnsolvedResult
    )
    assert isinstance(solver.differentiate("x^2", order=2, method="logarithmic"), UnsolvedResult)
    assert isinstance(solver.differentiate("x^2", method="unknown"), UnsolvedResult)
    assert isinstance(solver.implicit_differentiate("x^2 - 4"), UnsolvedResult)
    assert isinstance(solver.tangent_and_normal("1/x", 0), UnsolvedResult)
    assert isinstance(solver.critical_points("x^(2/3)"), ExactResult)
    assert isinstance(solver.calculus_limit("-1/(x - 1)", 1, direction="+"), DivergentResult)
    assert isinstance(solver.calculus_limit("sin(x)", "oo"), UnsolvedResult)
    assert isinstance(solver.calculus_limit("1/sin(x) - 1/x", 0, direction="+"), ExactResult)
    assert isinstance(solver.calculus_limit("1/sin(x) - 1/x", 0, direction="-"), ExactResult)
    assert isinstance(solver.tangent_and_normal("x^2", Fraction(1, 2)), ExactResult)
    assert isinstance(solver.tangent_and_normal("x^2", 0.5), ExactResult)
    assert isinstance(solver.critical_points("x^3"), ExactResult)
    assert isinstance(solver.differentiate("x*sec(2*x)", order=2), ExactResult)
