"""Fix Prompt 1 - Issue 1 tests: strict REAL domain enforcement (written test-first)."""

from __future__ import annotations

import random

import mpmath as mp
import pytest
import sympy as sp

from stepsolver import (
    ExactResult,
    NoSolutionValue,
    ReasonCode,
    ScalarValue,
    SequenceValue,
    SolutionDomain,
    Solver,
    UndefinedResult,
)
from stepsolver.results import InlineMath
from stepsolver.sympy_conversion import SympyConverter

_SEED = 20261206
_MIN_PEDAGOGY_STEPS = 3
_LEAF_PROB = 0.35
_ORACLE_TOL = 1e-9


def _to_sympy(res: ExactResult) -> sp.Basic:
    assert isinstance(res.value, ScalarValue)
    return SympyConverter().to_sympy(res.value.expression)


def _assert_real_undefined_pedagogy(res: object) -> None:
    assert isinstance(res, UndefinedResult)
    assert res.reason_code in {
        ReasonCode.DOMAIN_VIOLATION,
        ReasonCode.POLE,
        ReasonCode.DIVISION_BY_ZERO,
        ReasonCode.INDETERMINATE,
    }
    assert len(res.steps) >= _MIN_PEDAGOGY_STEPS
    has_inline_math = any(
        any(isinstance(part, InlineMath) for part in step.explanation_parts) for step in res.steps
    )
    assert has_inline_math
    assert any(step.notes for step in res.steps)
    full_text = (res.reason + " " + " ".join(s.explanation for s in res.steps)).lower()
    assert "symbolic backend" not in full_text


@pytest.mark.parametrize(
    "query",
    [
        "simplify(asin(2))",
        "simplify(acosh(1/2))",
        "simplify(log(-5))",
        "simplify(sqrt(-4))",
        "simplify(atanh(2))",
        "simplify(acos(-3/2))",
    ],
)
def test_reproduce_dm07_to_dm12_under_real_domain(query: str) -> None:
    """DM07-DM12 under domain='real' return UndefinedResult with >=3 steps & InlineMath."""
    res = Solver().solve(query, domain="real")
    _assert_real_undefined_pedagogy(res)
    assert res.to_payload()["status"] == "undefined"

    # Under domain='complex', all 6 remain ExactResult (complex parity)
    cx = Solver().solve(query, domain="complex")
    assert isinstance(cx, ExactResult)


@pytest.mark.parametrize(
    "query",
    [
        "simplify(sqrt(-9))",
        "simplify((-4)^(1/2))",
        "simplify((-1)^(3/4))",
        "simplify(root(-16, 4))",
        "simplify(root(-9, 2))",
        "simplify(sqrt(-1)^2)",
        "simplify((-2)^(1/2) * (-2)^(1/2))",
        "simplify(log(-1))",
        "simplify(ln(-pi))",
        "simplify(log(-2, 10))",
        "simplify(log(2, -3))",
        "simplify(asin(-2))",
        "simplify(asin(3/2))",
        "simplify(acos(2))",
        "simplify(acos(-5/4))",
        "simplify(acosh(0))",
        "simplify(acosh(-1))",
        "simplify(atanh(1))",
        "simplify(atanh(-1))",
        "simplify(atanh(3))",
        "simplify(asech(2))",
        "simplify(asech(-1))",
        "simplify(asech(0))",
        "simplify(acoth(0))",
        "simplify(acoth(1/2))",
        "simplify(acoth(-1))",
        "simplify(2 + 3*i)",
        "simplify(exp(i*pi))",
        "simplify(0^0)",
    ],
)
def test_real_domain_forbids_nonreal_values_and_complex_intermediates(query: str) -> None:
    """Every domain-violating or non-real intermediate fails cleanly in domain='real'."""
    res = Solver().solve(query, domain=SolutionDomain.REAL)
    _assert_real_undefined_pedagogy(res)


@pytest.mark.parametrize(
    ("query", "expected_val"),
    [
        ("simplify((-8)^(1/3))", -2),
        ("simplify((-27)^(2/3))", 9),
        ("simplify((-32)^(1/5))", -2),
        ("simplify(root(-8, 3))", -2),
        ("simplify(sqrt(0))", 0),
        ("simplify(asin(1))", sp.pi / 2),
        ("simplify(asin(-1))", -sp.pi / 2),
        ("simplify(acos(1))", 0),
        ("simplify(acos(-1))", sp.pi),
        ("simplify(acosh(1))", 0),
        ("simplify(asech(1))", 0),
        ("simplify(atanh(0))", 0),
        ("simplify(log(1))", 0),
        ("simplify(ln(e))", 1),
        ("simplify(abs(-5))", 5),
    ],
)
def test_defined_real_domain_controls_including_odd_roots(
    query: str,
    expected_val: object,
) -> None:
    """Real odd-denominator roots and boundary domain values remain exact in domain='real'."""
    res = Solver().solve(query, domain="real")
    assert isinstance(res, ExactResult)
    val = _to_sympy(res)
    assert sp.simplify(val - sp.sympify(expected_val)) == sp.Integer(0)


def test_real_domain_across_calculus_and_equation_operations() -> None:
    """REAL enforcement spans limit, sum, product, definite integrate, and solve."""
    lim_neg = Solver().solve("limit(sqrt(x), x, -4)", domain="real")
    _assert_real_undefined_pedagogy(lim_neg)

    lim_left = Solver().solve("limit(sqrt(x), x, 0, left)", domain="real")
    _assert_real_undefined_pedagogy(lim_left)

    lim_right = Solver().solve("limit(sqrt(x), x, 0, right)", domain="real")
    assert isinstance(lim_right, ExactResult)

    sum_neg = Solver().solve("sum(sqrt(k), k, -2, 2)", domain="real")
    _assert_real_undefined_pedagogy(sum_neg)

    prod_neg = Solver().solve("product(log(k), k, -1, 2)", domain="real")
    _assert_real_undefined_pedagogy(prod_neg)

    int_neg = Solver().solve("integrate(sqrt(-1 - x^2), x, 0, 1)", domain="real")
    _assert_real_undefined_pedagogy(int_neg)

    eq_no_root = Solver().solve("solve(x^2 + 4 = 0, x)", domain="real")
    assert isinstance(eq_no_root, ExactResult)
    assert isinstance(eq_no_root.value, NoSolutionValue)


def test_omitted_domain_defaults_pinned_explicitly() -> None:
    """Omitting domain preserves documented defaults (solve over C, scalar simplify allows C)."""
    poly = Solver().solve("solve(x^2 + 4 = 0, x)")
    assert isinstance(poly, ExactResult)
    assert isinstance(poly.value, SequenceValue)

    cx_scalar = Solver().solve("simplify(sqrt(-9))")
    assert isinstance(cx_scalar, ExactResult)

    real_scalar = Solver().solve("simplify(sqrt(-9))", domain="real")
    assert isinstance(real_scalar, UndefinedResult)


def _eval_binary_oracle(
    op_kind: str,
    l_s: str,
    r_s: str,
    l_v: complex | None,
    r_v: complex | None,
) -> tuple[str, float | complex | None]:
    sym_map = {"add": "+", "sub": "-", "mul": "*", "div": "/"}
    expr = f"({l_s}) {sym_map[op_kind]} ({r_s})"
    if l_v is None or r_v is None:
        return expr, None
    with mp.workdps(60):
        if op_kind == "div":
            val: float | complex | None = None if abs(r_v) < mp.mpf("1e-30") else l_v / r_v
        elif op_kind == "add":
            val = l_v + r_v
        elif op_kind == "sub":
            val = l_v - r_v
        else:
            val = l_v * r_v
    return expr, val


def _eval_unary_oracle(
    op_kind: str,
    a_s: str,
    a_v: complex | None,
) -> tuple[str, float | complex | None]:
    if a_v is None or abs(mp.im(a_v)) > mp.mpf("1e-25"):
        prefix = "root" if op_kind == "cbrt" else op_kind
        return (f"root({a_s}, 3)" if op_kind == "cbrt" else f"{prefix}({a_s})"), None
    with mp.workdps(60):
        x_re = mp.re(a_v)
        val: float | complex | None = None
        if op_kind == "cbrt":
            val = -((-x_re) ** (mp.mpf(1) / 3)) if x_re < 0 else x_re ** (mp.mpf(1) / 3)
            return f"root({a_s}, 3)", val
        if op_kind == "sqrt" and x_re >= 0:
            val = mp.sqrt(x_re)
        elif op_kind == "log" and x_re > mp.mpf("1e-25"):
            val = mp.log(x_re)
        elif op_kind == "asin" and abs(x_re) <= 1:
            val = mp.asin(x_re)
        elif op_kind == "acos" and abs(x_re) <= 1:
            val = mp.acos(x_re)
        elif op_kind == "acosh" and x_re >= 1:
            val = mp.acosh(x_re)
        elif op_kind == "atanh" and abs(x_re) < 1 - mp.mpf("1e-25"):
            val = mp.atanh(x_re)
        return f"{op_kind}({a_s})", val


def _build_real_tree(rng: random.Random, depth: int) -> tuple[str, float | complex | None]:
    if depth <= 0 or rng.random() < _LEAF_PROB:
        choice = rng.choice([-4, -2, -1, 0, 1, 2, 3, 4])
        return str(choice), mp.mpc(choice)
    op_kind = rng.choice(
        ["add", "sub", "mul", "div", "sqrt", "log", "asin", "acos", "acosh", "atanh", "cbrt"]
    )
    if op_kind in {"add", "sub", "mul", "div"}:
        l_s, l_v = _build_real_tree(rng, depth - 1)
        r_s, r_v = _build_real_tree(rng, depth - 1)
        return _eval_binary_oracle(op_kind, l_s, r_s, l_v, r_v)
    a_s, a_v = _build_real_tree(rng, depth - 1)
    return _eval_unary_oracle(op_kind, a_s, a_v)


def test_seeded_random_ast_real_domain_oracle() -> None:
    """Property test: 120 random constant AST trees compared against independent mpmath oracle."""
    rng = random.Random(_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    for _ in range(120):
        expr_str, oracle_val = _build_real_tree(rng, 2)
        res = Solver().solve(f"simplify({expr_str})", domain="real")
        if oracle_val is None:
            assert isinstance(res, UndefinedResult), f"Expected Undefined for {expr_str}, got {res}"
        else:
            assert isinstance(res, ExactResult), f"Expected Exact for {expr_str}, got {res}"
            sym_val = complex(str(_to_sympy(res).evalf()))
            assert abs(sym_val.real - float(mp.re(oracle_val))) < _ORACLE_TOL
            assert abs(sym_val.imag) < _ORACLE_TOL


_ISSUE1_HELD_OUT_PROBES: list[tuple[str, str, type]] = [
    ("simplify(sqrt(-100))", "real", UndefinedResult),
    ("simplify(sqrt(-100))", "complex", ExactResult),
    ("simplify(asin(-1.5))", "real", UndefinedResult),
    ("simplify(acos(1.25))", "real", UndefinedResult),
    ("simplify(acosh(-2))", "real", UndefinedResult),
    ("simplify(atanh(-3))", "real", UndefinedResult),
    ("simplify(asech(3/2))", "real", UndefinedResult),
    ("simplify(acoth(1/3))", "real", UndefinedResult),
    ("simplify(log(-e))", "real", UndefinedResult),
    ("simplify(ln(-10))", "real", UndefinedResult),
    ("simplify((-1)^(1/2))", "real", UndefinedResult),
    ("simplify((-16)^(1/4))", "real", UndefinedResult),
    ("simplify(root(-64, 6))", "real", UndefinedResult),
    ("simplify((-64)^(1/3))", "real", ExactResult),
    ("simplify(root(-125, 3))", "real", ExactResult),
    ("simplify(sqrt(sqrt(4) - 5))", "real", UndefinedResult),
    ("simplify(log(cos(pi)))", "real", UndefinedResult),
    ("simplify(asin(1 + sin(pi/2)))", "real", UndefinedResult),
    ("simplify(acos(-1))", "real", ExactResult),
    ("limit(log(x), x, -2)", "real", UndefinedResult),
    ("sum(acos(k), k, 0, 2)", "real", UndefinedResult),
]


@pytest.mark.parametrize(("query", "dom", "expected_cls"), _ISSUE1_HELD_OUT_PROBES)
def test_issue1_held_out_probes(query: str, dom: str, expected_cls: type) -> None:
    """21 held-out probes written before implementation."""
    res = Solver().solve(query, domain=dom)
    assert isinstance(res, expected_cls)
