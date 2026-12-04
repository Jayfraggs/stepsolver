"""Fix Prompt 2 - Issue 5 tests: exact constant normalizer, trig/hyperbolic, radicals."""

from __future__ import annotations

import random
from fractions import Fraction

import mpmath as mp
import pytest
import sympy as sp

from stepsolver import ExactResult, ScalarValue, Solver, UndefinedResult
from stepsolver.results import InlineMath
from stepsolver.sympy_conversion import SympyConverter

_SEED = 20261205
_RANDOM_TRIALS = 45
_ORACLE_DPS = 40
_CLOSE_TOL = 1e-30


def _to_sympy_val(res: ExactResult) -> sp.Basic:
    assert isinstance(res.value, ScalarValue)
    return SympyConverter().to_sympy(res.value.expression).doit()


_PAIR_ARITY = 2


def _has_radical_denominator(expr: sp.Basic) -> bool:
    _, den = sp.fraction(sp.together(expr))
    return any(
        isinstance(atom.args[1], sp.Rational) and atom.args[1].q != 1
        for atom in den.atoms(sp.Pow)
        if len(atom.args) == _PAIR_ARITY
    )


@pytest.mark.parametrize(
    ("query", "expected_sym"),
    [
        ("simplify(sec(pi/12))", "sqrt(6) - sqrt(2)"),
        ("simplify(csc(pi/12))", "sqrt(2) + sqrt(6)"),
        ("simplify(sec(pi/8))", "sqrt(4 - 2*sqrt(2))"),
        ("simplify(csc(pi/8))", "sqrt(4 + 2*sqrt(2))"),
        ("simplify(1/(sqrt(3) + 1))", "(sqrt(3) - 1)/2"),
        ("simplify(atan(1) + atan(2) + atan(3))", "pi"),
        ("simplify(atan(1/2) + atan(1/3))", "pi/4"),
        ("simplify(4*atan(1/5) - atan(1/239))", "pi/4"),
        ("simplify(cos(2*atan(1/2)))", "3/5"),
        ("simplify(sin(2*atan(1/2)))", "4/5"),
        ("simplify(sin(2*acos(3/5)))", "24/25"),
        ("simplify(tan(atan(1/2) + atan(1/3)))", "1"),
        ("simplify(cos(asin(3/5)))", "4/5"),
    ],
)
def test_reproduce_trig_rationalization_and_arctan_sums(query: str, expected_sym: str) -> None:
    """Issue 5 reproduce: denominator-rationalized trig, trig(inv_trig), and arctan sums."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Failed {query}: {res}"
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_sym)
    assert not _has_radical_denominator(actual), f"Radical remained in denominator of {actual}"
    assert sp.simplify(actual - expected) == sp.Integer(0)
    assert len(res.steps) >= 1
    assert all(
        s.rule not in {"Compute exact result", "Apply algebraic identities"} for s in res.steps
    )


@pytest.mark.parametrize(
    ("query", "expected_sym"),
    [
        ("simplify(sinh(log(2)))", "3/4"),
        ("simplify(cosh(log(2)))", "5/4"),
        ("simplify(-1 + cosh(log(2)))", "1/4"),
        ("simplify(tanh(log(3)))", "4/5"),
        ("simplify(sech(log(2)))", "4/5"),
        ("simplify(csch(log(2)))", "4/3"),
        ("simplify(coth(log(2)))", "5/3"),
        ("simplify(cosh(2*log(3)))", "41/9"),
        ("simplify(asinh(3/4))", "log(2)"),
        ("simplify(acosh(5/4))", "log(2)"),
        ("simplify(atanh(1/3))", "log(2)/2"),
        ("simplify(acoth(2))", "log(3)/2"),
        ("simplify(asech(3/5))", "log(3)"),
        ("simplify(acsch(4/3))", "log(2)"),
        ("simplify(asinh(1))", "log(1 + sqrt(2))"),
        ("simplify(sqrt(3 + 2*sqrt(2)))", "1 + sqrt(2)"),
        ("simplify(sqrt(5 + 2*sqrt(6)))", "sqrt(2) + sqrt(3)"),
        ("simplify(sqrt(7 - 4*sqrt(3)))", "2 - sqrt(3)"),
    ],
)
def test_reproduce_hyperbolic_and_denesting_normalizer(query: str, expected_sym: str) -> None:
    """Issue 5 reproduce: hyperbolic(log), inverse hyperbolic -> log, and radical denesting."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Failed {query}: {res}"
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_sym)
    assert sp.simplify(actual - expected) == sp.Integer(0)
    assert not actual.has(sp.sinh, sp.cosh, sp.tanh, sp.asinh, sp.acosh, sp.atanh)
    assert len(res.steps) >= 1
    assert any(
        isinstance(part, InlineMath) or bool(s.explanation)
        for s in res.steps
        for part in s.explanation_parts
    )


_MP_HYP_ORACLE = {
    "sinh": mp.sinh,
    "cosh": mp.cosh,
    "tanh": mp.tanh,
    "sech": mp.sech,
    "csch": mp.csch,
    "coth": mp.coth,
}


def test_seeded_random_hyperbolic_property_against_mpmath_oracle() -> None:
    """Property test: random hyperbolic(log) and inv-hyperbolic values match mpmath."""
    rng = random.Random(_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    solver = Solver()
    hyp_names = ("sinh", "cosh", "tanh", "sech", "csch", "coth")
    for _ in range(_RANDOM_TRIALS):
        num = rng.randint(2, 9)
        den = rng.randint(1, num - 1)
        r = Fraction(num, den)
        fn = rng.choice(hyp_names)
        res = solver.solve(f"simplify({fn}(log({r})))")
        assert isinstance(res, ExactResult), f"Failed {fn}(log({r})): {res}"
        val_sym = _to_sympy_val(res)
        assert not val_sym.has(sp.sinh, sp.cosh, sp.tanh, sp.sech, sp.csch, sp.coth)
        with mp.workdps(_ORACLE_DPS):
            num_val = float(complex(str(val_sym.evalf(_ORACLE_DPS))).real)
            x_mp = mp.log(mp.mpf(num) / den)
            assert abs(num_val - float(_MP_HYP_ORACLE[fn](x_mp))) < _CLOSE_TOL

        res_asinh = solver.solve(f"simplify(asinh({(r - 1 / r) / 2}))")
        assert isinstance(res_asinh, ExactResult)
        asinh_sym = _to_sympy_val(res_asinh)
        assert not asinh_sym.has(sp.asinh)
        assert sp.simplify(asinh_sym - sp.log(sp.Rational(r.numerator, r.denominator))) == 0


def test_exact_constants_negative_controls() -> None:
    """Non-reducible inputs stay symbolic cleanly; real domain violations return UndefinedResult."""
    solver = Solver()
    irred = solver.solve("simplify(sinh(sqrt(2)))")
    assert isinstance(irred, ExactResult)
    assert _to_sympy_val(irred).has(sp.sinh)

    for domain_bad in ("simplify(acosh(1/2))", "simplify(atanh(2))", "simplify(asech(3/2))"):
        bad_res = solver.solve(domain_bad, domain="real")
        assert isinstance(bad_res, UndefinedResult)


# >= 20 held-out probes written BEFORE implementing Issue 5
_ISSUE5_HELD_OUT_PROBES: list[tuple[str, str]] = [
    ("simplify(sec(5*pi/12))", "sqrt(2) + sqrt(6)"),
    ("simplify(csc(5*pi/12))", "sqrt(6) - sqrt(2)"),
    ("simplify(cot(pi/8))", "1 + sqrt(2)"),
    ("simplify(tan(pi/8))", "sqrt(2) - 1"),
    ("simplify(atan(1/3) + atan(1/2))", "pi/4"),
    ("simplify(atan(2) + atan(3))", "3*pi/4"),
    ("simplify(cos(atan(3/4)))", "4/5"),
    ("simplify(sin(atan(3/4)))", "3/5"),
    ("simplify(tan(2*atan(1/3)))", "3/4"),
    ("simplify(cos(2*asin(3/5)))", "7/25"),
    ("simplify(sinh(log(5)))", "12/5"),
    ("simplify(cosh(log(5)))", "13/5"),
    ("simplify(tanh(log(5)))", "12/13"),
    ("simplify(coth(log(3)))", "5/4"),
    ("simplify(sech(log(3)))", "3/5"),
    ("simplify(csch(log(3)))", "3/4"),
    ("simplify(sinh(-log(4)))", "-15/8"),
    ("simplify(asinh(4/3))", "log(3)"),
    ("simplify(acosh(13/5))", "log(5)"),
    ("simplify(atanh(3/5))", "log(2)"),
    ("simplify(sqrt(8 + 2*sqrt(15)))", "sqrt(3) + sqrt(5)"),
    ("simplify(1/(sqrt(5) - 2))", "sqrt(5) + 2"),
]


@pytest.mark.parametrize(("query", "expected_sym"), _ISSUE5_HELD_OUT_PROBES)
def test_issue5_held_out_probes(query: str, expected_sym: str) -> None:
    """22 held-out probes written before implementing Issue 5."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Held-out probe failed for {query}: {res}"
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_sym)
    assert not _has_radical_denominator(actual)
    assert sp.simplify(actual - expected) == sp.Integer(0)
    assert len(res.steps) >= 1
