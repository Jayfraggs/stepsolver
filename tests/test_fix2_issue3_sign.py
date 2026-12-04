"""Fix Prompt 2 - Issue 3 tests: sign/sgn function, certified constants, and calculus."""

from __future__ import annotations

import random

import mpmath as mp
import pytest
import sympy as sp

from stepsolver import (
    DivergentResult,
    ExactResult,
    Number,
    ReasonCode,
    ScalarValue,
    SequenceValue,
    Solver,
    UndefinedResult,
    UnsolvedResult,
    format_ascii,
    format_latex,
)
from stepsolver.ast import OpaqueExpression
from stepsolver.results import InlineMath
from stepsolver.sympy_conversion import SympyConverter

_SEED = 20261203
_RANDOM_CASE_COUNT = 60
_MIN_STEPS = 2
_ORACLE_DPS = 80
_IMAG_ZERO_TOL = 1e-30


def _to_sympy_val(res: ExactResult) -> sp.Basic:
    assert isinstance(res.value, ScalarValue)
    return SympyConverter().to_sympy(res.value.expression).doit()


@pytest.mark.parametrize(
    ("query", "expected_str"),
    [
        ("simplify(sign(5))", "1"),
        ("simplify(sign(-5))", "-1"),
        ("simplify(sign(0))", "0"),
        ("simplify(sgn(-7))", "-1"),
        ("simplify(sgn(0))", "0"),
        ("simplify(sign(pi - 3))", "1"),
        ("simplify(sign(sqrt(2) - 3/2))", "-1"),
        ("simplify(sign(pi - 355/113))", "-1"),
        ("simplify(sign(sqrt(8) - 2*sqrt(2)))", "0"),
        ("simplify(sign(sqrt(3 + 2*sqrt(2)) - 1 - sqrt(2)))", "0"),
        ("simplify(sign(sin(1) + cos(1) - sqrt(2)))", "-1"),
        ("simplify(sign(x^2 + 1))", "1"),
        ("simplify(sign(exp(x)))", "1"),
        ("simplify(sign(x) * abs(x))", "x"),
        ("simplify(abs(-5))", "5"),
    ],
)
def test_reproduce_sign_simplification_cases(query: str, expected_str: str) -> None:
    """Issue 3 reproduce: real sign/sgn constants and symbolic sign identities."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Expected ExactResult for {query}, got {res}"
    x_sym = sp.Symbol("x", real=True)
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_str.replace("^", "**"), locals={"x": x_sym})
    assert sp.simplify(actual - expected) == sp.Integer(0)
    assert len(res.steps) >= 1
    assert all(
        s.rule not in {"Compute exact result", "Apply algebraic identities"} for s in res.steps
    )


@pytest.mark.parametrize(
    ("query", "expected_sym"),
    [
        ("simplify(sign(3 + 4*i))", "3/5 + 4*I/5"),
        ("simplify(sign(2*i))", "I"),
        ("simplify(sign(-5*i))", "-I"),
        ("simplify(sign(0))", "0"),
        ("simplify(sign(1 + i))", "(1 + I)/sqrt(2)"),
    ],
)
def test_sign_complex_domain_unit_direction(query: str, expected_sym: str) -> None:
    """In complex domain (and on explicit complex numbers), sign(z) = z / |z|."""
    res = Solver().solve(query, domain="complex")
    assert isinstance(res, ExactResult), f"Expected ExactResult for {query}, got {res}"
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_sym)
    assert sp.simplify(actual - expected) == sp.Integer(0)


@pytest.mark.parametrize(
    ("query", "expected_val"),
    [
        ("simplify(sign(sin(pi/6) - 1/2))", 0),
        ("simplify(sign(cos(pi/3) - 1/2))", 0),
        ("simplify(sign(e - 2718/1000))", 1),
        ("simplify(sign(log(2) - 7/10))", -1),
        ("simplify(sign(sqrt(5) - sqrt(2) - sqrt(3)))", -1),
        ("simplify(sign(pi^2 - 10))", -1),
        ("simplify(sign(e^pi - pi^e))", 1),
    ],
)
def test_certified_constant_sign_traps(query: str, expected_val: int) -> None:
    """Certified algebraic and interval comparison resolves exact zero and near-zero constants."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Expected ExactResult for {query}, got {res}"
    assert isinstance(res.value, ScalarValue)
    assert isinstance(res.value.expression, Number)
    assert int(res.value.expression.value) == expected_val
    assert len(res.steps) >= 1


@pytest.mark.parametrize(
    ("query", "expected_str"),
    [
        ("simplify(sign(x^2 + cos(x)^2 + 1))", "1"),
        ("simplify(sign(cosh(x)))", "1"),
        ("simplify(sign(-x^4 - 2*x^2 - 3))", "-1"),
        ("simplify(sign(exp(x) + x^2 + 1))", "1"),
        ("simplify(sign(sign(x)))", "sign(x)"),
        ("simplify(sign(-x) + sign(x))", "0"),
        ("simplify(sign(x)^3 - sign(x))", "0"),
        ("simplify(abs(x) * sign(x))", "x"),
        ("simplify(sign(x^2 + 1)^2)", "1"),
    ],
)
def test_symbolic_positivity_and_sign_algebra(query: str, expected_str: str) -> None:
    """Symbolic positivity and sign idempotence/oddness laws simplify cleanly."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Expected ExactResult for {query}, got {res}"
    x_sym = sp.Symbol("x", real=True)
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_str.replace("^", "**"), locals={"x": x_sym})
    assert sp.simplify(actual - expected) == sp.Integer(0)


def test_sign_calculus_derivatives_integrals_limits_and_sums() -> None:
    """Differentiation, integration, limits, and sums involving sign work without DiracDelta."""
    solver = Solver()

    # Derivatives -> 0 with nonzero-argument constraint and no DiracDelta
    for d_query, must_mention in (
        ("diff(sign(x), x)", "0"),
        ("diff(sign(x^2 - 1), x)", "0"),
        ("diff(sign(3*x - 5), x)", "0"),
    ):
        d_res = solver.solve(d_query)
        assert isinstance(d_res, ExactResult), f"Failed {d_query}: {d_res}"
        assert isinstance(d_res.value, ScalarValue)
        assert _to_sympy_val(d_res) == sp.Integer(0)
        ascii_out = format_ascii(d_res)
        assert "DiracDelta" not in ascii_out
        assert must_mention in ascii_out
        assert len(d_res.steps) >= 1
        assert d_res.steps[-1].introduced_constraints

    # Indefinite integrals involving sign
    int1 = solver.solve("integrate(sign(x), x)")
    assert isinstance(int1, ExactResult)
    x_sym = sp.Symbol("x", real=True)
    c_sym = sp.Symbol("C", real=True)
    assert sp.simplify(_to_sympy_val(int1) - c_sym - sp.Abs(x_sym)) == sp.Integer(0)
    assert len(int1.steps) >= _MIN_STEPS

    int2 = solver.solve("integrate(x * sign(x), x)")
    assert isinstance(int2, ExactResult)
    assert sp.simplify(_to_sympy_val(int2) - c_sym - x_sym * sp.Abs(x_sym) / 2) == sp.Integer(0)
    assert len(int2.steps) >= _MIN_STEPS

    int3 = solver.solve("integrate(sign(2*x - 4), x)")
    assert isinstance(int3, ExactResult)
    assert sp.simplify(_to_sympy_val(int3) - c_sym - sp.Abs(x_sym - 2)) == sp.Integer(0)

    # Definite integrals splitting at interior sign/abs roots
    for q_def, target_val in (
        ("integrate(sign(x), x, -2, 3)", "1"),
        ("integrate(sign(x - 1), x, 0, 4)", "2"),
        ("integrate(x * sign(x), x, -2, 2)", "4"),
        ("integrate(x^2 * sign(x), x, -2, 2)", "0"),
        ("integrate(abs(x - 1), x, 0, 3)", "5/2"),
    ):
        r_def = solver.solve(q_def)
        assert isinstance(r_def, ExactResult), f"Failed {q_def}: {r_def}"
        assert sp.simplify(_to_sympy_val(r_def) - sp.sympify(target_val)) == sp.Integer(0)
        assert len(r_def.steps) >= _MIN_STEPS

    # Limits
    r_pos = solver.solve("limit(sign(x), x, 0, right)")
    assert isinstance(r_pos, ExactResult)
    assert _to_sympy_val(r_pos) == sp.Integer(1)

    r_neg = solver.solve("limit(sign(x), x, 0, left)")
    assert isinstance(r_neg, ExactResult)
    assert _to_sympy_val(r_neg) == sp.Integer(-1)

    r_two = solver.solve("limit(sign(x), x, 0)")
    assert isinstance(r_two, DivergentResult)

    # Sums
    s_res = solver.solve("sum(sign(k), k, -3, 3)")
    assert isinstance(s_res, ExactResult)
    assert _to_sympy_val(s_res) == sp.Integer(0)


def test_sign_equations_and_inequalities_case_split() -> None:
    """Equations and inequalities with sign resolve via {g > 0, g = 0, g < 0} case splitting."""
    solver = Solver()

    eq0 = solver.solve("solve(sign(x - 2) = 0, x)")
    assert isinstance(eq0, ExactResult)
    assert isinstance(eq0.value, SequenceValue)
    assert "2" in format_ascii(eq0)

    eq_prod = solver.solve("solve((x - 1) * sign(x + 2) = 0, x)")
    assert isinstance(eq_prod, ExactResult)
    assert isinstance(eq_prod.value, SequenceValue)
    eq_prod_ascii = format_ascii(eq_prod)
    assert "-2" in eq_prod_ascii
    assert "1" in eq_prod_ascii

    ineq1 = solver.solve("solve_inequality(sign(x - 2) > 0, x)")
    assert isinstance(ineq1, ExactResult)
    assert isinstance(ineq1.value, ScalarValue)
    rel1 = _to_sympy_val(ineq1)
    assert isinstance(rel1, sp.Rel)
    assert rel1.as_set() == sp.Interval.open(2, sp.oo)
    assert len(ineq1.steps) >= _MIN_STEPS

    ineq2 = solver.solve("solve_inequality(sign(x - 2)*(x + 1) > 0, x)")
    assert isinstance(ineq2, ExactResult)
    assert isinstance(ineq2.value, ScalarValue)
    x_sym = sp.Symbol("x", real=True)
    expr2 = ineq2.value.expression
    sol2_sym = (
        sp.sympify(expr2.text, locals={"x": x_sym})
        if isinstance(expr2, OpaqueExpression)
        else _to_sympy_val(ineq2)
    )
    expected_set = sp.Union(sp.Interval.open(-sp.oo, -1), sp.Interval.open(2, sp.oo))
    assert sol2_sym.as_set() == expected_set
    assert len(ineq2.steps) >= _MIN_STEPS

    ineq3 = solver.solve("solve_inequality(sign(x) >= 0, x)")
    assert isinstance(ineq3, ExactResult)
    assert isinstance(ineq3.value, ScalarValue)
    sol3_sym = _to_sympy_val(ineq3)
    assert sol3_sym.as_set() == sp.Interval(0, sp.oo)


def _random_sign_case(rng: random.Random) -> tuple[str, sp.Basic]:
    atoms = ("pi", "e", "sqrt(2)", "sqrt(3)", "sqrt(5)", "log(2)")
    c1, c2 = rng.choice((-5, -3, -2, -1, 1, 2, 3, 5)), rng.choice((-5, -3, -2, -1, 1, 2, 3, 5))
    q_den = rng.choice((1, 2, 3, 5, 7))
    name1, name2 = rng.choice(atoms), rng.choice(atoms)
    shift = rng.randint(-4, 4)
    expr_str = f"({c1}/{q_den})*{name1} + ({c2}/{q_den})*{name2} - ({shift})"
    sym_full = sp.sympify(
        f"({c1}/{q_den})*{name1.replace('e', 'E')} + ({c2}/{q_den})*{name2.replace('e', 'E')}",
        locals={"pi": sp.pi, "E": sp.E},
    ) - sp.Integer(shift)
    return expr_str, sym_full


def test_seeded_random_constant_sign_property_against_mpmath_oracle() -> None:
    """Property test: 60 random constant expressions match 80-digit mpmath oracle."""
    rng = random.Random(_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    solver = Solver()
    for _idx in range(_RANDOM_CASE_COUNT):
        expr_str, sym_full = _random_sign_case(rng)
        res = solver.solve(f"simplify(sign({expr_str}))")
        assert isinstance(res, ExactResult), f"Failed sign({expr_str}): {res}"
        with mp.workdps(_ORACLE_DPS):
            num_val = complex(str(sym_full.evalf(_ORACLE_DPS)))
            if abs(num_val.real) < _IMAG_ZERO_TOL:
                continue
            expected_sign = 1 if num_val.real > 0 else -1
        assert isinstance(res.value, ScalarValue)
        assert isinstance(res.value.expression, Number)
        assert int(res.value.expression.value) == expected_sign

    diff_abs = solver.solve("diff(abs(x), x)")
    assert isinstance(diff_abs, ExactResult)
    latex_expr = format_latex(diff_abs.steps[-1].after)
    assert r"\operatorname{sgn}" in latex_expr or "sgn" in latex_expr


def test_sign_negative_controls() -> None:
    """Complex argument in real domain is rejected; wrong arity fails cleanly."""
    solver = Solver()
    real_res = solver.solve("simplify(sign(3 + 4*i))", domain="real")
    assert isinstance(real_res, UndefinedResult)

    # Default domain on explicit complex number evaluates z/|z|
    auto_res = solver.solve("simplify(sign(3 + 4*i))")
    assert isinstance(auto_res, ExactResult)
    diff_complex = sp.simplify(
        _to_sympy_val(auto_res) - sp.Rational(3, 5) - sp.Rational(4, 5) * sp.I
    )
    assert diff_complex == sp.Integer(0)

    for bad_q in ("simplify(sign(1, 2))", "simplify(sign())"):
        res = solver.solve(bad_q)
        assert isinstance(res, UnsolvedResult)
        assert res.reason_code == ReasonCode.UNSUPPORTED_ARGUMENT


# >= 20 held-out probes written BEFORE implementing Issue 3
_ISSUE3_HELD_OUT_PROBES: list[tuple[str, str, str | None]] = [
    ("simplify(sign(42))", "1", None),
    ("simplify(sign(-42))", "-1", None),
    ("simplify(sgn(19))", "1", None),
    ("simplify(sgn(-1/3))", "-1", None),
    ("simplify(sign(pi - 314159/100000))", "1", None),
    ("simplify(sign(22/7 - pi))", "1", None),
    ("simplify(sign(sqrt(12) - 2*sqrt(3)))", "0", None),
    ("simplify(sign(log(e) - 1))", "0", None),
    ("simplify(sign(sin(pi/4) - sqrt(2)/2))", "0", None),
    ("simplify(sign(cosh(x) + x^2))", "1", None),
    ("simplify(sign(-exp(x) - 1))", "-1", None),
    ("simplify(sign(1 + i))", "sqrt(2)/2 + sqrt(2)*I/2", "complex"),
    ("simplify(sign(-3 - 4*i))", "-3/5 - 4*I/5", "complex"),
    ("diff(sign(5*x + 2), x)", "0", None),
    ("integrate(sign(x), x, -4, 1)", "-3", None),
    ("integrate(sign(x - 2), x, 0, 5)", "1", None),
    ("integrate(abs(x + 1), x, -3, 1)", "4", None),
    ("limit(sign(x - 3), x, 3, right)", "1", None),
    ("limit(sign(x - 3), x, 3, left)", "-1", None),
    ("sum(sign(k), k, -4, 6)", "2", None),
    ("sum(sign(k - 2), k, 0, 5)", "1", None),
    ("solve_inequality(sign(x + 3) > 0, x)", "x > -3", None),
]


@pytest.mark.parametrize(("query", "expected_sym", "domain"), _ISSUE3_HELD_OUT_PROBES)
def test_issue3_held_out_probes(query: str, expected_sym: str, domain: str | None) -> None:
    """22 held-out probes written before implementing Issue 3."""
    res = Solver().solve(query, domain=domain)
    assert isinstance(res, ExactResult), f"Held-out probe failed for {query}: {res}"
    x_sym = sp.Symbol("x", real=True)
    actual = _to_sympy_val(res)
    expected = sp.sympify(expected_sym.replace("^", "**"), locals={"x": x_sym})
    if isinstance(actual, sp.Rel) or isinstance(expected, sp.Rel):
        assert actual.as_set() == expected.as_set()
    else:
        assert sp.simplify(actual - expected) == sp.Integer(0)
    assert any(
        isinstance(part, InlineMath) or bool(s.explanation)
        for s in res.steps
        for part in s.explanation_parts
    ) or all(bool(s.explanation) for s in res.steps)
