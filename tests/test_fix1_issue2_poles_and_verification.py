"""Fix Prompt 1 - Issue 2 tests: poles, special values, interval verification (test-first)."""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING, cast

import mpmath as mp
import pytest
import sympy as sp

from stepsolver import (
    DivergenceKind,
    DivergentResult,
    ExactResult,
    ReasonCode,
    ScalarValue,
    Solver,
    UndefinedResult,
    format_expression,
)
from stepsolver.sympy_conversion import SympyConverter

if TYPE_CHECKING:
    from collections.abc import Callable

_SEED = 20261205
_IMAG_TOL = 1e-12
_MIN_POLE_STEPS = 2


def _to_sympy_scalar(res: ExactResult) -> sp.Basic:
    assert isinstance(res.value, ScalarValue)
    return SympyConverter().to_sympy(res.value.expression)


def _mp_callable(expr: sp.Basic, sym: sp.Symbol) -> Callable[[float], float | complex]:
    return cast("Callable[[float], float | complex]", sp.lambdify(sym, expr, modules="mpmath"))


def _eval_complex(expr: sp.Basic) -> complex:
    return complex(str(expr.evalf()))


def _assert_no_backend_leakage(res: object) -> None:
    payload_text = str(getattr(res, "reason", "") or "")
    for step in getattr(res, "steps", ()):
        payload_text += " " + step.rule + " " + step.explanation
        if step.verification is not None:
            payload_text += " " + step.verification.detail
    assert "symbolic backend" not in payload_text.lower()
    assert "zoo" not in payload_text.lower()


@pytest.mark.parametrize(
    "query",
    [
        "simplify(tan(pi/2))",
        "simplify(sec(pi/2))",
        "simplify(cot(0))",
        "simplify(csc(pi))",
        "simplify(factorial(-3))",
    ],
)
def test_reproduce_dm03_to_dm06_and_dm13_are_undefined_with_steps(query: str) -> None:
    """DM03-DM06 and DM13 produce UndefinedResult with >= 2 explanatory steps."""
    res = Solver().solve(query)
    assert isinstance(res, UndefinedResult)
    assert res.reason_code in {
        ReasonCode.POLE,
        ReasonCode.DIVISION_BY_ZERO,
        ReasonCode.DOMAIN_VIOLATION,
    }
    assert len(res.steps) >= _MIN_POLE_STEPS
    assert res.to_payload()["status"] == "undefined"
    _assert_no_backend_leakage(res)


def test_reproduce_in12_verifies_on_valid_intervals() -> None:
    """IN12: integrate(1/(x*sqrt(x^2-1)), x) verifies cleanly with interval note."""
    res = Solver().solve("integrate(1/(x*sqrt(x^2 - 1)), x)")
    assert isinstance(res, ExactResult)
    assert len(res.steps) >= 1
    _assert_no_backend_leakage(res)
    # Check mpmath numerical derivative oracle on both valid real components: x > 1 and x < -1
    sym_anti = _to_sympy_scalar(res)
    x_sym = sp.Symbol("x", real=True)
    f_anti = _mp_callable(sym_anti, x_sym)
    with mp.workdps(50):
        for pt in (-3.5, -1.75, 1.5, 2.25, 5.0):
            x_mp = mp.mpf(str(pt))
            expected = 1 / (x_mp * mp.sqrt(x_mp**2 - 1))
            deriv = mp.diff(f_anti, x_mp)
            assert abs(deriv - expected) < mp.mpf("1e-25")


@pytest.mark.parametrize(
    "query",
    [
        "simplify(tan(3*pi/2))",
        "simplify(tan(-pi/2))",
        "simplify(tan(5*pi/2))",
        "simplify(sec(-3*pi/2))",
        "simplify(cot(2*pi))",
        "simplify(cot(-pi))",
        "simplify(csc(-2*pi))",
        "simplify(csc(0))",
        "simplify(1/(sin(pi/2) - 1))",
        "simplify(1/(cos(0) - 1))",
        "simplify(1/ln(1))",
        "simplify(1/(e^0 - 1))",
        "simplify(1/(sqrt(4) - 2))",
        "simplify(factorial(-1))",
        "simplify(factorial(-5))",
        "simplify(0^(-1))",
        "simplify(0^(-3))",
        "simplify(tan(pi/2)^2 + 1)",
        "simplify(log(0))",
        "simplify(ln(0))",
    ],
)
def test_pole_generalization_matrix_returns_undefined_never_zoo(query: str) -> None:
    """Trig poles, hidden zero denominators, negative factorials, log(0) return UndefinedResult."""
    res = Solver().solve(query)
    assert isinstance(res, UndefinedResult)
    assert res.reason_code in {
        ReasonCode.POLE,
        ReasonCode.DIVISION_BY_ZERO,
        ReasonCode.DOMAIN_VIOLATION,
    }
    assert len(res.steps) >= _MIN_POLE_STEPS
    assert "zoo" not in format_expression(res.query.arguments[0]).lower()
    _assert_no_backend_leakage(res)


@pytest.mark.parametrize(
    ("query", "expected_exact"),
    [
        ("simplify(tan(pi/4))", 1),
        ("simplify(sec(0))", 1),
        ("simplify(cot(pi/4))", 1),
        ("simplify(csc(pi/2))", 1),
        ("simplify(tan(0))", 0),
        ("simplify(sec(pi))", -1),
        ("simplify(cot(pi/2))", 0),
        ("simplify(csc(pi/6))", 2),
        ("simplify(factorial(0))", 1),
        ("simplify(factorial(5))", 120),
        ("simplify(1/(sin(pi/2) + 1))", sp.Rational(1, 2)),
    ],
)
def test_defined_near_pole_controls_stay_exact(query: str, expected_exact: object) -> None:
    """Near-pole but defined points remain ExactResult without false positives."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult)
    val = _to_sympy_scalar(res)
    assert sp.simplify(val - sp.sympify(expected_exact)) == sp.Integer(0)


def test_special_value_classifier_handles_limits_vs_direct_poles() -> None:
    """Limits at poles diverge appropriately while direct evaluation returns UndefinedResult."""
    lim_tan = Solver().solve("limit(tan(x), x, pi/2)")
    assert isinstance(lim_tan, DivergentResult)
    assert lim_tan.kind is DivergenceKind.NONFINITE

    lim_inv_sq = Solver().solve("limit(1/x^2, x, 0)")
    lim_ascii = lim_inv_sq.to_payload().get("formatted_ascii")
    assert (
        isinstance(lim_inv_sq, DivergentResult)
        and lim_inv_sq.kind is DivergenceKind.POSITIVE_INFINITY
    ) or (
        isinstance(lim_inv_sq, ExactResult)
        and isinstance(lim_ascii, str)
        and lim_ascii.endswith("Result: oo")
    )

    lim_osc = Solver().solve("limit(sin(1/x), x, 0)")
    assert isinstance(lim_osc, DivergentResult)
    assert lim_osc.kind is DivergenceKind.NONFINITE


@pytest.mark.parametrize(
    ("integrand", "valid_samples"),
    [
        ("1/(x*sqrt(x^2 - 1))", (-2.5, -1.5, 1.4, 3.0)),
        ("1/sqrt(x^2 - 1)", (1.3, 2.0, 4.5)),
        ("1/(x^2 - 4)", (-3.5, -1.0, 0.5, 3.2)),
        ("1/(x*(x - 1))", (-2.0, 0.3, 0.7, 2.5)),
        ("sec(x)^2", (-0.8, 0.0, 0.6, 1.1)),
        ("tan(x)", (-0.7, 0.0, 0.5, 1.0)),
        ("csc(x)*cot(x)", (0.4, 1.2, 2.2)),
        ("1/sqrt(1 - x^2)", (-0.7, -0.2, 0.3, 0.8)),
    ],
)
def test_antiderivative_verification_oracle_on_real_intervals(
    integrand: str,
    valid_samples: tuple[float, ...],
) -> None:
    """Antiderivatives verify cleanly away from poles/branch points and match mp.diff."""
    res = Solver().solve(f"integrate({integrand}, x)")
    assert isinstance(res, ExactResult)
    _assert_no_backend_leakage(res)

    converter = SympyConverter()
    sym_int = converter.to_sympy(Solver().solve(f"simplify({integrand})").query.arguments[0])
    sym_anti = _to_sympy_scalar(res)
    x_sym = sp.Symbol("x", real=True)
    f_orig = _mp_callable(sym_int, x_sym)
    f_anti = _mp_callable(sym_anti, x_sym)

    with mp.workdps(50):
        for pt in valid_samples:
            x_mp = mp.mpf(str(pt))
            deriv = mp.diff(f_anti, x_mp)
            expected = f_orig(x_mp)
            # Some SymPy forms match real part or shift constant on real intervals; check real match
            assert abs(mp.re(deriv) - mp.re(expected)) < mp.mpf("1e-20")
            assert abs(mp.im(deriv)) < mp.mpf("1e-20")


def test_seeded_zero_identity_pole_property_fuzz() -> None:
    """Property test: tricky zero expressions in denominators or trig poles -> UndefinedResult."""
    rng = random.Random(_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    zero_identities = [
        "sin(pi/6) - 1/2",
        "cos(pi/3) - 1/2",
        "sqrt(2)^2 - 2",
        "ln(e^3) - 3",
        "sin(pi/4)^2 + cos(pi/4)^2 - 1",
        "log(10, 10) - 1",
        "abs(-3) - 3",
        "(1/2 + 1/3) - 5/6",
    ]
    for _ in range(40):
        z = rng.choice(zero_identities)
        k = rng.randint(-3, 3)
        odd_pi_half = f"({2 * k + 1})*pi/2 + ({z})"
        for expr in (
            f"simplify(1/({z}))",
            f"simplify(tan({odd_pi_half}))",
            f"simplify(sec({odd_pi_half}))",
            f"simplify(cot({k}*pi + ({z})))",
        ):
            res = Solver().solve(expr)
            assert isinstance(res, UndefinedResult), (
                f"Expected UndefinedResult for {expr}, got {res}"
            )

    # Negative controls: close but genuinely nonzero
    for nonzero_expr in (
        "simplify(1/(sin(pi/6) - 1/3))",
        "simplify(tan(pi/2 - 1/1000))",
        "simplify(cot(1/1000))",
        "simplify(csc(pi - 1/1000))",
    ):
        res = Solver().solve(nonzero_expr)
        assert isinstance(res, ExactResult), f"False-positive undefined on {nonzero_expr}: {res}"
        val = _eval_complex(_to_sympy_scalar(res))
        assert math.isfinite(val.real)
        assert abs(val.imag) < _IMAG_TOL


_ISSUE2_HELD_OUT_PROBES: list[tuple[str, type]] = [
    ("simplify(tan(7*pi/2))", UndefinedResult),
    ("simplify(sec(-5*pi/2))", UndefinedResult),
    ("simplify(cot(-3*pi))", UndefinedResult),
    ("simplify(csc(4*pi))", UndefinedResult),
    ("simplify(factorial(-2))", UndefinedResult),
    ("simplify(factorial(-10))", UndefinedResult),
    ("simplify(1/(tan(pi/4) - 1))", UndefinedResult),
    ("simplify(1/(cos(pi) + 1))", UndefinedResult),
    ("simplify(1/(sin(0)))", UndefinedResult),
    ("simplify(sec(pi/2) * cos(pi/2))", UndefinedResult),
    ("simplify(tan(pi/2) - tan(pi/2))", UndefinedResult),
    ("simplify(log(1/0))", UndefinedResult),
    ("simplify(0^(-1/2))", UndefinedResult),
    ("simplify(tan(pi/3))", ExactResult),
    ("simplify(sec(pi/3))", ExactResult),
    ("simplify(cot(pi/6))", ExactResult),
    ("simplify(csc(pi/4))", ExactResult),
    ("simplify(factorial(4))", ExactResult),
    ("integrate(1/(x*sqrt(4*x^2 - 1)), x)", ExactResult),
    ("integrate(1/((x - 2)*(x + 3)), x)", ExactResult),
    ("limit(cot(x), x, 0)", DivergentResult),
]


@pytest.mark.parametrize(("query", "expected_cls"), _ISSUE2_HELD_OUT_PROBES)
def test_issue2_held_out_probes(query: str, expected_cls: type) -> None:
    """21 held-out probes written before implementation."""
    res = Solver().solve(query)
    assert isinstance(res, expected_cls)
    _assert_no_backend_leakage(res)
