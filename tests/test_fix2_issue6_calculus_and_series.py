"""Fix Prompt 2 - Issue 6 tests: integral parity, parametric/CTS integrals, and series tests."""

from __future__ import annotations

import random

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
    UnsolvedResult,
)
from stepsolver.derivation.series_convergence import (
    test_series_convergence as assess_series_convergence,
)
from stepsolver.results import InlineMath
from stepsolver.sympy_conversion import SympyConverter
from stepsolver.sympy_support import differentiates_on_real_intervals

_SEED = 20261206
_RANDOM_TRIALS = 24
_QUAD_TOL = 1e-9
_PAIR_ARITY = 2


def _sym_antiderivative(res: ExactResult) -> sp.Basic:
    assert isinstance(res.value, ScalarValue)
    return SympyConverter().to_sympy(res.value.expression).doit()


@pytest.mark.parametrize(
    ("query", "probe_range"),
    [
        ("integrate(sec(x)^2, x)", (0.1, 0.7)),
        ("integrate(csc(x)^2, x)", (0.3, 1.1)),
        ("integrate(sec(x)*tan(x), x)", (0.1, 0.7)),
        ("integrate(csc(x)*cot(x), x)", (0.3, 1.1)),
        ("integrate(sec(x), x)", (0.1, 0.7)),
        ("integrate(csc(x), x)", (0.3, 1.1)),
        ("integrate(cot(x), x)", (0.3, 1.1)),
        ("integrate(sech(x)^2, x)", (0.1, 0.9)),
        ("integrate(csch(x)^2, x)", (0.2, 1.0)),
        ("integrate(sech(x)*tanh(x), x)", (0.1, 0.9)),
        ("integrate(csch(x)*coth(x), x)", (0.2, 1.0)),
        ("integrate(tanh(x), x)", (0.1, 0.9)),
        ("integrate(coth(x), x)", (0.2, 1.0)),
        ("integrate(sech(x), x)", (0.1, 0.9)),
        ("integrate(csch(x), x)", (0.2, 1.0)),
        ("integrate(sech(3*x - 1)^2, x)", (0.4, 0.8)),
        ("integrate(csch(2*x + 1)^2, x)", (0.2, 0.9)),
        ("integrate(sech(2*x)*tanh(2*x), x)", (0.1, 0.7)),
        ("integrate(csch(3*x)*coth(3*x), x)", (0.2, 0.8)),
        ("integrate(tanh(2*x - 1), x)", (0.6, 1.2)),
        ("integrate(coth(2*x + 1), x)", (0.2, 0.8)),
        ("integrate(asinh(x), x)", (0.1, 1.2)),
        ("integrate(acosh(x), x)", (1.2, 2.4)),
        ("integrate(atanh(x), x)", (0.1, 0.7)),
    ],
)
def test_integral_table_parity_trig_and_hyperbolic(
    query: str,
    probe_range: tuple[float, float],
) -> None:
    """Issue 6a: every trig reciprocal, hyperbolic, and inverse hyperbolic integrand solves."""
    solver = Solver()
    res = solver.solve(query)
    assert isinstance(res, ExactResult), f"Failed {query}: {res}"
    assert len(res.steps) >= 1
    assert all(
        s.rule not in {"Compute exact result", "Verify the antiderivative by differentiation"}
        for s in res.steps
    ), f"Opaque fallback step on {query}: {[s.rule for s in res.steps]}"
    anti = _sym_antiderivative(res)
    x_sym = sp.Symbol("x", real=True)
    integrand_sym = SympyConverter().to_sympy(res.query.arguments[0]).doit()
    lo, hi = probe_range
    mid = (lo + hi) / 2
    c_sym = sp.Symbol("C", real=True)
    with mp.workdps(30):
        f_num = sp.lambdify(x_sym, integrand_sym, modules=["mpmath"])
        f_anti = sp.lambdify(x_sym, anti.subs(c_sym, 0), modules=["mpmath"])
        if not differentiates_on_real_intervals(anti, integrand_sym, x_sym):
            assert abs(complex(mp.diff(f_anti, mid) - f_num(mid))) < _QUAD_TOL
        expected_def = complex(mp.quad(f_num, [lo, hi])).real
        actual_def = complex(f_anti(hi) - f_anti(lo)).real
        assert abs(actual_def - expected_def) < _QUAD_TOL


@pytest.mark.parametrize(
    ("query", "a_sub"),
    [
        ("integrate(1/(x^2 + a^2), x)", 3),
        ("integrate(1/(a^2 + x^2), x)", 5),
        ("integrate(1/(x^2 - a^2), x)", 4),
        ("integrate(1/sqrt(a^2 - x^2), x)", 4),
        ("integrate(1/(x^2 + 2*x + 5), x)", None),
        ("integrate(1/(4*x^2 + 4*x + 5), x)", None),
        ("integrate(1/sqrt(5 - 4*x - x^2), x)", None),
        ("integrate(1/sqrt(x^2 + 2*x + 5), x)", None),
    ],
)
def test_parametric_and_completing_the_square_integrals(
    query: str,
    a_sub: int | None,
) -> None:
    """Issue 6a: parametric-a and completing-the-square inverse-trig/hyperbolic integrals."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Failed {query}: {res}"
    assert len(res.steps) >= _PAIR_ARITY
    assert all(
        s.rule not in {"Compute exact result", "Verify the antiderivative by differentiation"}
        for s in res.steps
    ), f"Fallback rule on {query}: {[s.rule for s in res.steps]}"
    anti = _sym_antiderivative(res)
    x_sym = sp.Symbol("x", real=True)
    integrand_sym = SympyConverter().to_sympy(res.query.arguments[0]).doit()
    if a_sub is not None:
        a_sym = sp.Symbol("a", real=True)
        anti_eval = anti.subs(a_sym, sp.Integer(a_sub))
        integrand_eval = integrand_sym.subs(a_sym, sp.Integer(a_sub))
        assert differentiates_on_real_intervals(anti_eval, integrand_eval, x_sym)
    else:
        assert differentiates_on_real_intervals(anti, integrand_sym, x_sym)


@pytest.mark.parametrize(
    ("query", "expected_kind"),
    [
        ("sum(1/sqrt(k), k, 1, oo)", DivergenceKind.POSITIVE_INFINITY),
        ("sum(1/k, k, 1, oo)", DivergenceKind.POSITIVE_INFINITY),
        ("sum(1/k^(2/3), k, 1, oo)", DivergenceKind.POSITIVE_INFINITY),
        ("sum(k/(k^2 + 1), k, 1, oo)", DivergenceKind.POSITIVE_INFINITY),
        ("sum(1/(k*log(k)), k, 2, oo)", DivergenceKind.POSITIVE_INFINITY),
        ("sum(k^2/(k^2 + 1), k, 1, oo)", DivergenceKind.POSITIVE_INFINITY),
        ("sum(factorial(k)/2^k, k, 1, oo)", DivergenceKind.POSITIVE_INFINITY),
        ("sum(-1/sqrt(k), k, 1, oo)", DivergenceKind.NEGATIVE_INFINITY),
        ("sum((-1)^k, k, 1, oo)", DivergenceKind.NONFINITE),
    ],
)
def test_divergent_series_classification_and_sq19(
    query: str,
    expected_kind: DivergenceKind,
) -> None:
    """Issue 6b / SQ19: non-closed-form divergent series return DivergentResult with steps."""
    res = Solver().solve(query)
    assert isinstance(res, DivergentResult), f"Expected DivergentResult for {query}, got {res}"
    assert res.kind is expected_kind
    assert len(res.steps) >= 1


def _check_quad_agreement(solver: Solver, query: str, lo: float, hi: float) -> None:
    res = solver.solve(query)
    assert isinstance(res, ExactResult), f"Property failed for {query}: {res}"
    anti = _sym_antiderivative(res)
    x_sym = sp.Symbol("x", real=True)
    c_sym = sp.Symbol("C", real=True)
    integrand = SympyConverter().to_sympy(res.query.arguments[0]).doit()
    with mp.workdps(25):
        f_num = sp.lambdify(x_sym, integrand, modules=["mpmath"])
        f_anti = sp.lambdify(x_sym, anti.subs(c_sym, 0), modules=["mpmath"])
        expected_val = complex(mp.quad(f_num, [lo, hi])).real
        actual_val = complex(f_anti(hi) - f_anti(lo)).real
        assert abs(actual_val - expected_val) < _QUAD_TOL


def test_seeded_random_integrals_against_mpmath_quadrature() -> None:
    """Property test: random linear/completing-square integrals match mpmath quadrature."""
    rng = random.Random(_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    solver = Solver()
    for _ in range(_RANDOM_TRIALS):
        a_coef = rng.randint(1, 4)
        shift = rng.randint(-3, 3)
        radius = rng.randint(2, 5)
        kind = rng.choice(("sech2", "csch2", "cts_atan", "cts_asin"))
        if kind == "sech2":
            _check_quad_agreement(solver, f"integrate(sech({a_coef}*x + {shift})^2, x)", 0.1, 0.6)
        elif kind == "csch2":
            _check_quad_agreement(solver, f"integrate(csch({a_coef}*x + 1)^2, x)", 0.2, 0.7)
        elif kind == "cts_atan":
            _check_quad_agreement(
                solver, f"integrate(1/((x + {shift})^2 + {radius**2}), x)", 0.0, 1.0
            )
        else:
            _check_quad_agreement(solver, f"integrate(1/sqrt({radius**2} - x^2), x)", -0.5, 0.5)


def test_issue6_negative_controls() -> None:
    """Non-elementary integrals stay unsolved; convergent sums without closed form cite proof."""
    solver = Solver()
    unsolved_int = solver.solve("integrate(x^x, x)")
    assert isinstance(unsolved_int, UnsolvedResult)
    assert unsolved_int.reason_code is ReasonCode.NO_CLOSED_FORM

    for conv_no_cf in (
        "sum(1/(k^3 + k + 1), k, 1, oo)",
        "sum(1/(k*log(k)^2), k, 2, oo)",
        "sum((-1)^k/sqrt(k), k, 1, oo)",
    ):
        res = solver.solve(conv_no_cf)
        assert isinstance(res, UnsolvedResult), f"Expected UnsolvedResult for {conv_no_cf}: {res}"
        assert res.reason_code is ReasonCode.NO_CLOSED_FORM
        assert "converg" in res.reason.lower()
        assert len(res.steps) >= 1


_ISSUE6_HELD_OUT_INTEGRALS: list[tuple[str, tuple[float, float]]] = [
    ("integrate(3*sech(2*x)^2, x)", (0.1, 0.7)),
    ("integrate(4*csch(x + 1)^2, x)", (0.2, 0.9)),
    ("integrate(5*sech(x)*tanh(x), x)", (0.1, 0.8)),
    ("integrate(2*csch(x)*coth(x), x)", (0.2, 0.9)),
    ("integrate(sech(4*x + 1), x)", (0.1, 0.5)),
    ("integrate(csch(2*x + 3), x)", (0.1, 0.6)),
    ("integrate(tanh(3*x), x)", (0.1, 0.6)),
    ("integrate(coth(2*x + 1), x)", (0.2, 0.7)),
    ("integrate(sec(2*x)^2, x)", (0.1, 0.4)),
    ("integrate(csc(2*x)^2, x)", (0.3, 0.6)),
    ("integrate(sec(3*x)*tan(3*x), x)", (0.1, 0.3)),
    ("integrate(csc(2*x)*cot(2*x), x)", (0.3, 0.6)),
    ("integrate(cot(3*x), x)", (0.2, 0.5)),
    ("integrate(1/(x^2 + 6*x + 13), x)", (-2.0, 0.0)),
    ("integrate(1/(x^2 - 4*x + 13), x)", (0.0, 2.0)),
    ("integrate(1/sqrt(7 + 6*x - x^2), x)", (0.0, 2.0)),
    ("integrate(1/sqrt(x^2 + 4*x + 13), x)", (0.0, 2.0)),
    ("integrate(1/(x^2 + 9), x)", (0.0, 3.0)),
    ("integrate(1/sqrt(16 - x^2), x)", (0.0, 2.0)),
    ("integrate(1/sqrt(x^2 + 9), x)", (0.0, 2.0)),
]

_ISSUE6_HELD_OUT_SERIES: list[tuple[str, str]] = [
    ("1/n^(3/2)", "converges"),
    ("1/n^(1/3)", "diverges"),
    ("1/(n*log(n))", "diverges"),
    ("1/(n*log(n)^2)", "converges"),
    ("1/(n*log(n)^(3/2))", "converges"),
    ("1/(n*log(n)^(1/2))", "diverges"),
    ("n/(n^2 + 3)", "diverges"),
    ("n/(n^3 + 2)", "converges"),
    ("(3*n + 1)/(n^2 + 4*n + 5)", "diverges"),
    ("(3*n + 1)/(n^3 + 4*n + 5)", "converges"),
    ("n^3 / 2^n", "converges"),
    ("3^n / n^4", "diverges"),
    ("2^n / factorial(n)", "converges"),
    ("factorial(n) / 5^n", "diverges"),
    ("(n / (3*n + 1))^n", "converges"),
    ("(4*n / (3*n + 1))^n", "diverges"),
    ("(-1)^n / sqrt(n)", "converges"),
    ("(-1)^n / log(n + 1)", "converges"),
    ("(-1)^n * n / (2*n + 1)", "diverges"),
    ("1 / (sqrt(n) + 1)", "diverges"),
]


@pytest.mark.parametrize(("query", "probe_range"), _ISSUE6_HELD_OUT_INTEGRALS)
def test_issue6_held_out_integrals(query: str, probe_range: tuple[float, float]) -> None:
    """20 held-out indefinite integral probes covering trig, hyp, and CTS families."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Held-out integral failed {query}: {res}"
    assert len(res.steps) >= 1
    assert any(
        bool(s.explanation) or any(isinstance(part, InlineMath) for part in s.explanation_parts)
        for s in res.steps
    )
    lo, hi = probe_range
    _check_quad_agreement(Solver(), query, lo, hi)


@pytest.mark.parametrize(("term", "expected_decision"), _ISSUE6_HELD_OUT_SERIES)
def test_issue6_held_out_series(term: str, expected_decision: str) -> None:
    """20 held-out series probes covering Bertrand log-p, asymptotic comparison, ratio, and root."""
    start_idx = 2 if "log(" in term else 1
    decision, winner, _, _ = assess_series_convergence(term, var="n", start_index=start_idx)
    assert decision == expected_decision, f"Series {term}: got {decision} ({winner.summary})"
    assert len(winner.steps) >= 1
