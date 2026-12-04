"""Fix Prompt 2 - Issue 4 tests: conjugate/re/im/arg, normal forms, and non-holomorphic checks."""

from __future__ import annotations

import math
import random
from fractions import Fraction

import mpmath as mp
import pytest
import sympy as sp

from stepsolver import (
    ExactResult,
    ReasonCode,
    ScalarValue,
    Solver,
    UndefinedResult,
    UnsolvedResult,
    format_latex,
    parse_expression,
)
from stepsolver.results import InlineMath
from stepsolver.sympy_conversion import SympyConverter

_SEED = 20261204
_PROPERTY_TRIALS = 50
_ORACLE_DPS = 50
_MIN_STEPS = 2
_ANGLE_TOL = 1e-12


def _to_sympy_val(res: ExactResult, *, complex_symbols: bool = False) -> sp.Basic:
    assert isinstance(res.value, ScalarValue)
    return SympyConverter().to_sympy(res.value.expression, complex_symbols=complex_symbols).doit()


@pytest.mark.parametrize(
    ("query", "expected_sym"),
    [
        ("simplify(conjugate(3 + 4*i))", "3 - 4*I"),
        ("simplify(conj(3 + 4*i))", "3 - 4*I"),
        ("simplify(conjugate(5))", "5"),
        ("simplify(conjugate(2*i))", "-2*I"),
        ("simplify(conjugate((1 + i)/(1 - i)))", "-I"),
        ("simplify(re(3 + 4*i))", "3"),
        ("simplify(real(3 + 4*i))", "3"),
        ("simplify(im(3 + 4*i))", "4"),
        ("simplify(imag(3 + 4*i))", "4"),
        ("simplify(re((1 + 2*i)/(3 - 4*i)))", "-1/5"),
        ("simplify(im((1 + 2*i)/(3 - 4*i)))", "2/5"),
        ("simplify((1 + 2*i)/(3 - 4*i))", "-1/5 + 2*I/5"),
        ("simplify((1 + i)^4)", "-4"),
        ("simplify(1/i)", "-I"),
    ],
)
def test_reproduce_complex_parts_and_normal_forms(query: str, expected_sym: str) -> None:
    """Issue 4 reproduce: conjugate, re, im, aliases, and a + b*i normal form."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Failed {query}: {res}"
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_sym)
    assert sp.simplify(actual - expected) == sp.Integer(0)
    assert len(res.steps) >= 1
    assert all(
        s.rule not in {"Compute exact result", "Apply algebraic identities"} for s in res.steps
    )


@pytest.mark.parametrize(
    ("query", "expected_sym"),
    [
        ("simplify(arg(5))", "0"),
        ("simplify(arg(-5))", "pi"),
        ("simplify(arg(3*i))", "pi/2"),
        ("simplify(arg(-3*i))", "-pi/2"),
        ("simplify(arg(1 + i))", "pi/4"),
        ("simplify(arg(-1 + i))", "3*pi/4"),
        ("simplify(arg(-1 - i))", "-3*pi/4"),
        ("simplify(arg(1 - i))", "-pi/4"),
        ("simplify(arg(sqrt(3) + i))", "pi/6"),
        ("simplify(arg(1 + sqrt(3)*i))", "pi/3"),
        ("simplify(arg(-sqrt(3) + i))", "5*pi/6"),
        ("simplify(arg(-1 - sqrt(3)*i))", "-2*pi/3"),
        ("simplify(arg(sqrt(3) - i))", "-pi/6"),
        ("simplify(arg(3 + 4*i))", "atan(4/3)"),
        ("simplify(arg(-3 + 4*i))", "pi - atan(4/3)"),
        ("simplify(arg(-3 - 4*i))", "-pi + atan(4/3)"),
        ("simplify(arg(3 - 4*i))", "-atan(4/3)"),
        ("simplify(arg(cos(pi/5) + i*sin(pi/5)))", "pi/5"),
        ("simplify(arg(cos(7*pi/4) + i*sin(7*pi/4)))", "-pi/4"),
    ],
)
def test_arg_all_quadrants_axes_and_exact_angles(query: str, expected_sym: str) -> None:
    """Principal argument arg(z) handles axes, all four quadrants, and exact rational-pi angles."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Failed {query}: {res}"
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_sym)
    assert sp.simplify(actual - expected) == sp.Integer(0)
    assert len(res.steps) >= _MIN_STEPS
    assert any(isinstance(part, InlineMath) for s in res.steps for part in s.explanation_parts)


def test_real_vs_complex_symbol_semantics() -> None:
    """Real domain assumes symbols in R; complex domain keeps conjugate/re/im symbolic."""
    solver = Solver()
    x_sym = sp.Symbol("x", real=True)
    y_sym = sp.Symbol("y", real=True)

    for q, exp_str, dom in (
        ("simplify(conjugate(x))", "x", "real"),
        ("simplify(re(x))", "x", "real"),
        ("simplify(im(x))", "0", "real"),
        ("simplify(arg(x^2 + 1))", "0", "real"),
        ("simplify(re(x + i*y))", "x", None),
        ("simplify(im(x + i*y))", "y", None),
        ("simplify(conjugate(x + i*y))", "x - I*y", None),
    ):
        res = solver.solve(q, domain=dom)
        assert isinstance(res, ExactResult), f"Real failed {q} (domain={dom}): {res}"
        expected = sp.sympify(exp_str.replace("^", "**"), locals={"x": x_sym, "y": y_sym})
        assert sp.simplify(_to_sympy_val(res) - expected) == sp.Integer(0)

    z_sym = sp.Symbol("z")
    for q_c, exp_c in (
        ("simplify(conjugate(conjugate(z)))", z_sym),
        ("simplify(re(conjugate(z)))", sp.re(z_sym)),
        ("simplify(im(conjugate(z)))", -sp.im(z_sym)),
        ("simplify(re(z) + i*im(z))", z_sym),
        ("simplify(conjugate(z))", sp.conjugate(z_sym)),
    ):
        c_res = solver.solve(q_c, domain="complex")
        assert isinstance(c_res, ExactResult)
        assert sp.simplify(_to_sympy_val(c_res, complex_symbols=True) - exp_c) == sp.Integer(0)

    conj_sum = solver.solve(
        "simplify(conjugate(z1 + z2) - conjugate(z1) - conjugate(z2))",
        domain="complex",
    )
    assert isinstance(conj_sum, ExactResult)
    assert sp.simplify(_to_sympy_val(conj_sum, complex_symbols=True)) == sp.Integer(0)

    for dq, d_exp in (("diff(re(x), x)", 1), ("diff(conjugate(x), x)", 1), ("diff(im(x), x)", 0)):
        d_res = solver.solve(dq, domain="real")
        assert isinstance(d_res, ExactResult)
        assert _to_sympy_val(d_res) == sp.Integer(d_exp)


def test_seeded_random_complex_parts_against_exact_and_mpmath_oracle() -> None:
    """Property test: 50 random Gaussian rationals match Fraction and 50-digit mpmath oracles."""
    rng = random.Random(_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    solver = Solver()
    for _ in range(_PROPERTY_TRIALS):
        a = Fraction(rng.randint(-7, 7), rng.choice((1, 2, 3, 5)))
        b = Fraction(rng.randint(-7, 7), rng.choice((1, 2, 3, 5)))
        if a == 0 and b == 0:
            a = Fraction(1, 2)
        z_str = f"({a}) + ({b})*i"

        res_conj = solver.solve(f"simplify(conjugate({z_str}))")
        assert isinstance(res_conj, ExactResult)
        val_conj = _to_sympy_val(res_conj)
        exp_conj = (
            sp.Rational(a.numerator, a.denominator) - sp.Rational(b.numerator, b.denominator) * sp.I
        )
        assert sp.simplify(val_conj - exp_conj) == 0

        res_re = solver.solve(f"simplify(re({z_str}))")
        assert isinstance(res_re, ExactResult)
        assert sp.simplify(_to_sympy_val(res_re) - sp.Rational(a.numerator, a.denominator)) == 0

        res_im = solver.solve(f"simplify(im({z_str}))")
        assert isinstance(res_im, ExactResult)
        assert sp.simplify(_to_sympy_val(res_im) - sp.Rational(b.numerator, b.denominator)) == 0

        res_arg = solver.solve(f"simplify(arg({z_str}))")
        assert isinstance(res_arg, ExactResult)
        arg_sym = _to_sympy_val(res_arg)
        with mp.workdps(_ORACLE_DPS):
            num_arg = float(complex(str(arg_sym.evalf(_ORACLE_DPS))).real)
            oracle_arg = math.atan2(float(b), float(a))
            if oracle_arg == -math.pi:
                oracle_arg = math.pi
            assert abs(num_arg - oracle_arg) < _ANGLE_TOL

    assert r"\overline" in format_latex(parse_expression("conjugate(z)"))
    assert r"\operatorname{Re}" in format_latex(parse_expression("re(z)"))
    assert r"\operatorname{Im}" in format_latex(parse_expression("im(z)"))
    assert r"\arg" in format_latex(parse_expression("arg(z)"))


def test_complex_parts_negative_controls() -> None:
    """arg(0) returns UndefinedResult; non-holomorphic derivatives return NON_HOLOMORPHIC."""
    solver = Solver()
    arg_zero = solver.solve("simplify(arg(0))")
    assert isinstance(arg_zero, UndefinedResult)

    for non_holo in (
        "diff(conjugate(z), z)",
        "diff(re(z), z)",
        "diff(im(z), z)",
        "diff(arg(z), z)",
    ):
        res = solver.solve(non_holo, domain="complex")
        assert isinstance(res, UnsolvedResult), f"Expected UnsolvedResult for {non_holo}, got {res}"
        assert res.reason_code == ReasonCode.NON_HOLOMORPHIC

    for bad_q in (
        "simplify(conjugate())",
        "simplify(re(1, 2))",
        "simplify(im())",
        "simplify(arg(1, 2))",
    ):
        bad_res = solver.solve(bad_q)
        assert isinstance(bad_res, UnsolvedResult)
        assert bad_res.reason_code == ReasonCode.UNSUPPORTED_ARGUMENT


# >= 20 held-out probes written BEFORE implementing Issue 4
_ISSUE4_HELD_OUT_PROBES: list[tuple[str, str, str | None]] = [
    ("simplify(conjugate(-7 + 2*i))", "-7 - 2*I", None),
    ("simplify(conj(1 - 9*i))", "1 + 9*I", None),
    ("simplify(re(-5 + 11*i))", "-5", None),
    ("simplify(im(-5 + 11*i))", "11", None),
    ("simplify(real(7))", "7", None),
    ("simplify(imag(7))", "0", None),
    ("simplify(re(6*i))", "0", None),
    ("simplify(im(6*i))", "6", None),
    ("simplify(arg(10))", "0", None),
    ("simplify(arg(-10))", "pi", None),
    ("simplify(arg(7*i))", "pi/2", None),
    ("simplify(arg(-7*i))", "-pi/2", None),
    ("simplify(arg(2 + 2*i))", "pi/4", None),
    ("simplify(arg(-2 + 2*i))", "3*pi/4", None),
    ("simplify(arg(-2 - 2*i))", "-3*pi/4", None),
    ("simplify(arg(2 - 2*i))", "-pi/4", None),
    ("simplify(arg(2*sqrt(3) + 2*i))", "pi/6", None),
    ("simplify(arg(5 + 12*i))", "atan(12/5)", None),
    ("simplify(conjugate(1/(2 + i)))", "2/5 + I/5", None),
    ("simplify((3 + i)/(1 - i))", "1 + 2*I", None),
    ("simplify(re(x + i*y))", "x", None),
    ("simplify(im(x + i*y))", "y", None),
]


@pytest.mark.parametrize(("query", "expected_sym", "domain"), _ISSUE4_HELD_OUT_PROBES)
def test_issue4_held_out_probes(query: str, expected_sym: str, domain: str | None) -> None:
    """22 held-out probes written before implementing Issue 4."""
    res = Solver().solve(query, domain=domain)
    assert isinstance(res, ExactResult), f"Held-out probe failed for {query}: {res}"
    x_sym = sp.Symbol("x", real=True)
    y_sym = sp.Symbol("y", real=True)
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_sym, locals={"x": x_sym, "y": y_sym})
    assert sp.simplify(actual - expected) == sp.Integer(0)
    assert len(res.steps) >= 1
