"""Tests for Part 21: Calculus II indefinite, definite, improper integrals, applications, and area shading."""

from __future__ import annotations

import random
from fractions import Fraction

import pytest
import sympy as sp

from stepsolver import (
    DivergentResult,
    ExactResult,
    GraphScene,
    ScalarValue,
    Solver,
    UnsolvedResult,
    solve_payload,
)
from stepsolver.derivation.integrals import INTEGRATION_TECHNIQUE_ORDER
from stepsolver.parser import parse_expression
from stepsolver.results import ExplanationCompleteness, MathValue
from stepsolver.sympy_conversion import SympyConverter

_CONV = SympyConverter()
_ZERO = sp.Integer(0)


def _to_sym(val: MathValue) -> sp.Basic:
    assert isinstance(val, ScalarValue)
    return _CONV.to_sympy(val.expression).xreplace(
        {sp.Symbol("E", real=True): sp.E, sp.Symbol("E"): sp.E}
    )


@pytest.fixture
def solver() -> Solver:
    """Create a fresh Solver instance for Part 21 tests."""
    return Solver()


def test_seeded_indefinite_techniques_and_verification(solver: Solver) -> None:
    """Verify deterministic integration techniques, +C, and symbolic differentiation across seeded families."""
    assert INTEGRATION_TECHNIQUE_ORDER[0] == "elementary"
    rng = random.Random(2121)
    x_sym = sp.Symbol("x", real=True)
    c_sym = sp.Symbol("C")

    # Seeded power + trig + exponential linear combinations
    for _ in range(4):
        a = rng.randint(1, 5)
        b = rng.randint(2, 6)
        expr_str = f"{a}*x^2 + {b}*cos({a}*x)"
        res = solver.integrate_indefinite(expr_str)
        assert isinstance(res, ExactResult)
        assert res.steps
        assert "+ C" in res.steps[-1].explanation or "C" in str(_to_sym(res.value))
        antideriv = _to_sym(res.value).subs(c_sym, _ZERO)
        assert (
            sp.simplify(sp.diff(antideriv, x_sym) - (a * x_sym**2 + b * sp.cos(a * x_sym))) == _ZERO
        )

    # Named technique selection & verification
    technique_cases = (
        ("elementary", "1/(1 + x^2)", "elementary"),
        ("u_substitution", "2*x*exp(x^2)", "u_substitution"),
        ("trigonometric_integral", "sin(x)^3 * cos(x)^2", "trigonometric_integral"),
        ("trig_substitution", "sqrt(9 - x^2)", "trig_substitution"),
        ("completing_the_square", "1/(x^2 + 4*x + 8)", "completing_the_square"),
        ("partial_fractions", "(2*x + 3)/(x^2 - 1)", "partial_fractions"),
        ("integration_by_parts", "x*exp(x)", "integration_by_parts"),
        ("rational_radical", "x/sqrt(x + 1)", "rational_radical"),
    )
    for req_method, expr_str, expected_tag in technique_cases:
        res = solver.integrate_indefinite(expr_str, method=req_method)
        assert isinstance(res, ExactResult), f"{expr_str} failed"
        assert res.steps
        assert expected_tag in res.steps[-1].verification.detail
        antideriv = _to_sym(res.value).subs(c_sym, _ZERO)
        integrand = _CONV.to_sympy(parse_expression(expr_str))
        assert sp.simplify(sp.diff(antideriv, x_sym) - integrand) == _ZERO


def test_non_elementary_integrals_honesty(solver: Solver) -> None:
    """Non-elementary integrals must return unsupported or special function with answer_only completeness."""
    unsup = solver.integrate_indefinite("exp(-x^2)")
    assert isinstance(unsup, UnsolvedResult)
    assert unsup.reason_code == "unsupported"

    uneval = solver.integrate_indefinite("exp(sin(x))", allow_special=True)
    assert isinstance(uneval, UnsolvedResult)
    assert uneval.reason_code == "unsupported"

    special = solver.integrate_indefinite("exp(-x^2)", allow_special=True)
    assert isinstance(special, ExactResult)
    assert special.steps == ()
    assert solve_payload(special).explanation_completeness == ExplanationCompleteness.answer_only

    # Explicit method selection exercising completing-the-square & definite FTC fallback branches
    csq = solver.integrate_indefinite("(x + 1)/(x^2 + 2*x + 5)", method="completing_the_square")
    assert isinstance(csq, ExactResult)
    assert csq.steps

    pf_res = solver.integrate_indefinite("1/((x + 1)*(x + 2))", method="partial_fractions")
    assert isinstance(pf_res, ExactResult)
    assert pf_res.steps

    ftc_extra = solver.integrate_definite("atan(x)", 0, 1)
    assert isinstance(ftc_extra, ExactResult)
    assert sp.simplify(_to_sym(ftc_extra.value) - (sp.pi / 4 - sp.log(sp.Integer(2)) / 2)) == _ZERO


def test_definite_symmetry_improper_classification_and_mpmath_check(solver: Solver) -> None:
    """Verify FTC, even/odd symmetry, improper classification (convergent & divergent), and mpmath quadrature."""
    # Odd symmetry [-3, 3]
    odd_res = solver.integrate_definite("x^3 * cos(x)", -3, 3)
    assert isinstance(odd_res, ExactResult)
    assert _to_sym(odd_res.value) == _ZERO
    assert odd_res.steps[0].rule == "integral.odd_symmetry"

    # Even symmetry [-2, 2] with mpmath check
    even_res = solver.integrate_definite("x^2", -2, 2)
    assert isinstance(even_res, ExactResult)
    assert _to_sym(even_res.value) == sp.Rational(16, 3)
    assert "mpmath quadrature" in even_res.steps[-1].verification.detail

    # Convergent & divergent improper integrals (infinite bounds, endpoint pole, interior pole)
    imp_conv = solver.integrate_definite("1/x^2", 1, "oo")
    assert isinstance(imp_conv, ExactResult)
    assert _to_sym(imp_conv.value) == sp.Integer(1)

    imp_conv_neg = solver.integrate_definite("-exp(x)", "-oo", 0)
    assert isinstance(imp_conv_neg, ExactResult)
    assert _to_sym(imp_conv_neg.value) == sp.Integer(-1)

    imp_endpoint = solver.integrate_definite("1/sqrt(x)", 0, 4)
    assert isinstance(imp_endpoint, ExactResult)
    assert _to_sym(imp_endpoint.value) == sp.Integer(4)

    imp_div_pos = solver.integrate_definite("1/x", 1, "oo")
    assert isinstance(imp_div_pos, DivergentResult)

    imp_div_neg = solver.integrate_definite("-1/x", 1, "oo")
    assert isinstance(imp_div_neg, DivergentResult)

    imp_osc = solver.integrate_definite("cos(x)", 0, "oo")
    assert isinstance(imp_osc, DivergentResult)

    imp_interior = solver.integrate_definite("1/(x - 1)^2", 0, 2)
    assert isinstance(imp_interior, DivergentResult)


def test_area_between_curves_crossings_shading_average_arc_and_volume(solver: Solver) -> None:
    """Test multiple crossings in area between curves, Part 15 shading, average value, arc length, and volume."""
    # Area between sin(x) and 0 over [0, 2*pi] crosses at pi -> integral = 4 (NOT 0!)
    area_sin = solver.area_between_curves("sin(x)", "0", 0, "2*pi")
    assert isinstance(area_sin, ExactResult)
    assert sp.simplify(_to_sym(area_sin.value) - 4) == _ZERO

    # Area between x^3 - x and 0 over [-1, 1] crosses at 0 -> total = 1/2
    area_poly = solver.area_between_curves("x^3 - x", "0", -1, 1)
    assert isinstance(area_poly, ExactResult)
    assert sp.simplify(_to_sym(area_poly.value) - sp.Rational(1, 2)) == _ZERO

    # Part 15 GraphScene shading data
    scene = solver.area_shading_scene("x^2", 0, 2, g_expression="x")
    assert isinstance(scene, GraphScene)
    assert len(scene.regions) == 1
    assert len(scene.regions[0].polygons) == 1
    assert len(scene.regions[0].polygons[0]) >= 20

    # Average value of x^2 on [0, 3] = 3
    avg = solver.average_value("x^2", 0, 3)
    assert isinstance(avg, ExactResult)
    assert _to_sym(avg.value) == sp.Integer(3)

    # Arc length of line 3*x + 4 on [0, 2] = 2 * sqrt(10)
    arc = solver.arc_length("3*x + 4", 0, 2)
    assert isinstance(arc, ExactResult)
    assert sp.simplify(_to_sym(arc.value) - 2 * sp.sqrt(sp.Integer(10))) == _ZERO

    # Volume of revolution: disk & shell methods
    vol_disk = solver.volume_of_revolution("x", 0, 2, method="disk_washer")
    assert isinstance(vol_disk, ExactResult)
    assert sp.simplify(_to_sym(vol_disk.value) - sp.Rational(8, 3) * sp.pi) == _ZERO

    vol_shell = solver.volume_of_revolution("x", 0, 2, method="shell")
    assert isinstance(vol_shell, ExactResult)
    assert sp.simplify(_to_sym(vol_shell.value) - sp.Rational(16, 3) * sp.pi) == _ZERO


def test_part21_edge_and_error_branches(solver: Solver) -> None:
    """Exercise error/unsupported branches cleanly."""
    assert isinstance(solver.integrate_indefinite("x^2", method="unknown"), UnsolvedResult)
    assert isinstance(solver.integrate_definite("exp(sin(x))", 0, 1), UnsolvedResult)
    assert isinstance(solver.integrate_definite("exp(-x^2)", 0, 1), ExactResult)
    assert isinstance(solver.area_between_curves("x", "0", 2, 1), UnsolvedResult)
    assert isinstance(solver.average_value("x", Fraction(1, 2), 0.5), UnsolvedResult)
    assert isinstance(solver.average_value("1/x", 1, "oo"), DivergentResult)
    assert isinstance(solver.arc_length("sin(x)", 0, 1), UnsolvedResult)
    assert isinstance(solver.volume_of_revolution("x", 0, 1, method="unknown"), UnsolvedResult)
    assert isinstance(
        solver.volume_of_revolution("0", 1, 2, g_expression="x", method="shell"), ExactResult
    )
    with pytest.raises(ValueError, match="finite ordered bounds"):
        solver.area_shading_scene("x", 2, 1)
