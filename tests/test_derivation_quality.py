"""Fix Prompt 3 - Issue 10 tests: substantive derivations, focus/kind metadata, and step audit (test-first)."""

from __future__ import annotations

import json
import math
import random

import mpmath as mp
import pytest
import sympy as sp

from stepsolver import (
    ExactResult,
    NoSolutionValue,
    Number,
    ScalarValue,
    SolutionStep,
    Solver,
    UndefinedResult,
    Verification,
    VerificationMethod,
    parse_expression,
    solve_payload,
)
from stepsolver.cli import main as cli_main
from stepsolver.step_audit import BANNED_STEP_RULES, StepAuditReport, audit_result
from stepsolver.sympy_conversion import SympyConverter

_BANNED_PHRASES = ("symbolic backend", "computer algebra")


def _assert_quality_exact(
    query: str, *, domain: str | None = None, min_steps: int = 1
) -> ExactResult:
    res = Solver().solve(query, domain=domain)
    assert isinstance(res, ExactResult), f"Expected ExactResult for {query}, got {res}"
    assert len(res.steps) >= min_steps, f"Too few steps ({len(res.steps)}) for {query}"
    report = audit_result(res)
    assert isinstance(report, StepAuditReport)
    assert report.passed, f"Step audit failed for {query}: {report.issues}"
    for st in res.steps:
        assert st.rule not in BANNED_STEP_RULES, f"Banned rule {st.rule!r} on {query}"
        for phrase in _BANNED_PHRASES:
            assert phrase not in st.explanation.lower(), (
                f"Banned phrase in {query}: {st.explanation}"
            )
    return res


# ---------------------------------------------------------------------------
# 1. Step Audit Unit Checks (Positive & Negative Controls)
# ---------------------------------------------------------------------------


def test_step_audit_flags_banned_rules_and_degenerate_steps() -> None:
    expr_x = parse_expression("x")
    expr_1 = parse_expression("1")
    for bad_rule in (
        "Compute exact result",
        "Verify the exact result",
        "Apply algebraic identities",
        "Check exact equivalence",
    ):
        bad_step = SolutionStep(
            rule=bad_rule,
            before=expr_x,
            after=expr_1,
            explanation="Simplified.",
            verification=Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Verified.",
            ),
        )
        res = ExactResult(
            query=Solver().solve("simplify(x)").query,
            value=ScalarValue(expression=expr_1),
            steps=(bad_step,),
        )
        rep = audit_result(res)
        assert not rep.passed
        assert any(issue.code == "banned_rule" for issue in rep.issues)

    # Degenerate before == after without kind="analysis"
    deg_step = SolutionStep(
        rule="Rewrite expression",
        before=expr_x,
        after=expr_x,
        explanation="Kept the expression.",
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Identity check.",
        ),
    )
    deg_res = ExactResult(
        query=Solver().solve("simplify(x)").query,
        value=ScalarValue(expression=expr_x),
        steps=(deg_step,),
    )
    rep_deg = audit_result(deg_res)
    assert not rep_deg.passed
    assert any(issue.code == "degenerate_transformation" for issue in rep_deg.issues)

    # Valid analysis step with kind="analysis" and focus passes audit
    analysis_step = SolutionStep(
        rule="Identify the zero denominator",
        before=parse_expression("1 / 0"),
        after=parse_expression("1 / 0"),
        explanation="Inspect the denominator of the quotient.",
        verification=Verification(
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Denominator equals zero.",
        ),
        kind="analysis",
        focus=parse_expression("0"),
    )
    good_res = ExactResult(
        query=Solver().solve("simplify(x)").query,
        value=ScalarValue(expression=expr_x),
        steps=(analysis_step,),
    )
    assert audit_result(good_res).passed


# ---------------------------------------------------------------------------
# 2. Whole-Expression Undefined Focus & Kind="analysis"
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("query", ["simplify(1/0)", "simplify(0/0)", "simplify(0^(-1))"])
def test_undefined_steps_expose_focus_and_analysis_kind(query: str) -> None:
    res = Solver().solve(query)
    assert isinstance(res, UndefinedResult)
    assert len(res.steps) >= 1
    report = audit_result(res)
    assert report.passed, f"Audit failed for {query}: {report.issues}"
    assert any(st.focus is not None and st.kind == "analysis" for st in res.steps)
    payload_obj = solve_payload(res)
    assert any(st.kind == "analysis" and st.focus_ascii for st in payload_obj.steps)


# ---------------------------------------------------------------------------
# 3. Exact Trig, Inverse-Trig, Reciprocal & Symbolic Identity Families
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "expected_str"),
    [
        ("simplify(sec(pi/3))", "2"),
        ("simplify(csc(7*pi/6))", "-2"),
        ("simplify(cot(5*pi/4))", "1"),
        ("simplify(cot(pi/12))", "sqrt(3) + 2"),
        ("simplify(acot(1))", "pi/4"),
        ("simplify(asec(2))", "pi/3"),
        ("simplify(acsc(2))", "pi/6"),
    ],
)
def test_reciprocal_and_inverse_reciprocal_trig_special_values(
    query: str, expected_str: str
) -> None:
    res = _assert_quality_exact(query, min_steps=2)
    assert isinstance(res.value, ScalarValue)
    conv = SympyConverter()
    actual = conv.to_sympy(res.value.expression)
    expected = sp.sympify(expected_str)
    assert sp.simplify(actual - expected) == sp.Integer(0)


@pytest.mark.parametrize(
    ("query", "expected_expr"),
    [
        ("simplify(sec(x)^2 - tan(x)^2)", "1"),
        ("simplify(csc(x)^2 - cot(x)^2)", "1"),
        ("simplify(cot(x)*sin(x))", "cos(x)"),
        ("simplify(sec(x)*cot(x))", "csc(x)"),
        ("simplify(cosh(x)^2 - sinh(x)^2)", "1"),
        ("simplify(sinh(2*x) - 2*sinh(x)*cosh(x))", "0"),
        ("simplify(sech(x)^2 + tanh(x)^2)", "1"),
        ("simplify(coth(x)^2 - csch(x)^2)", "1"),
        ("simplify(sinh(asinh(x)))", "x"),
        ("simplify(cosh(asinh(x)))", "sqrt(x^2 + 1)"),
        ("simplify(cos(asin(x)))", "sqrt(1 - x^2)"),
    ],
)
def test_trig_and_hyperbolic_identities_have_substantive_derivations(
    query: str,
    expected_expr: str,
) -> None:
    res = _assert_quality_exact(query, min_steps=1)
    assert isinstance(res.value, ScalarValue)
    conv = SympyConverter()
    x = sp.Symbol("x", real=True)
    actual = conv.to_sympy(res.value.expression)
    expected = sp.sympify(expected_expr.replace("^", "**"), locals={"x": x})
    assert sp.simplify(actual - expected) == sp.Integer(0)


# ---------------------------------------------------------------------------
# 4. Combinatorics, Factorial Ratios, & Signed Arithmetic
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "expected_expr"),
    [
        ("simplify(factorial(7)/factorial(5))", "42"),
        ("simplify(factorial(0))", "1"),
        ("simplify(binomial(10, 3) + binomial(10, 4) - binomial(11, 4))", "0"),
        ("simplify(factorial(10)/(factorial(3)*factorial(7)))", "120"),
        ("simplify(permutations(7, 3)/combinations(7, 3))", "6"),
        ("simplify(factorial(20)/factorial(18))", "380"),
        ("simplify(factorial(x + 2)/factorial(x))", "(x + 1)*(x + 2)"),
        ("simplify(binomial(x + 1, 2) - binomial(x, 2))", "x"),
        ("simplify(binomial(x, 2) + binomial(x, 3) - binomial(x + 1, 3))", "0"),
    ],
)
def test_combinatorics_and_factorial_identities_replace_generic_steps(
    query: str,
    expected_expr: str,
) -> None:
    res = _assert_quality_exact(query, min_steps=1)
    assert isinstance(res.value, ScalarValue)
    conv = SympyConverter()
    x = sp.Symbol("x", real=True)
    actual = conv.to_sympy(res.value.expression)
    expected = sp.sympify(expected_expr, locals={"x": x})
    assert sp.simplify(actual - expected) == sp.Integer(0)


# ---------------------------------------------------------------------------
# 5. Symbolic Sums, Products, Limits & Complex/Sign/Domain Equations
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "expected_val_str"),
    [
        ("sum(k^2, k, 1, n)", "n*(n + 1)*(2*n + 1)/6"),
        ("sum(k^3, k, 1, n)", "(n*(n + 1)/2)^2"),
        ("sum(2^k, k, 0, n)", "2^(n + 1) - 1"),
        ("sum(1/(k*(k + 1)), k, 1, n)", "n/(n + 1)"),
        ("sum(2*k - 1, k, 1, n)", "n^2"),
        ("sum(k*2^k, k, 1, n)", "2*(n*2^n - 2^n + 1)"),
        ("sum(1/(2^k*k), k, 1, oo)", "log(2)"),
    ],
)
def test_symbolic_sums_have_classroom_derivations_without_fallback(
    query: str,
    expected_val_str: str,
) -> None:
    res = _assert_quality_exact(query, min_steps=1)
    assert isinstance(res.value, ScalarValue)
    n = sp.Symbol("n", real=True)
    conv = SympyConverter()
    actual = conv.to_sympy(res.value.expression)
    expected = sp.sympify(expected_val_str.replace("^", "**"), locals={"n": n})
    assert sp.simplify(actual - expected) == sp.Integer(0)


@pytest.mark.parametrize(
    ("query", "expected_val_str"),
    [
        ("product(k, k, 1, 5)", "120"),
        ("product(2*k - 1, k, 1, 6)", "10395"),
        ("product(1 + 1/k, k, 1, n)", "n + 1"),
        ("product(1 - 1/k^2, k, 2, n)", "(n + 1)/(2*n)"),
    ],
)
def test_products_have_step_by_step_derivations(query: str, expected_val_str: str) -> None:
    res = _assert_quality_exact(query, min_steps=1)
    assert isinstance(res.value, ScalarValue)
    n = sp.Symbol("n", real=True)
    conv = SympyConverter()
    actual = conv.to_sympy(res.value.expression)
    expected = sp.sympify(expected_val_str.replace("^", "**"), locals={"n": n})
    assert sp.simplify(actual - expected) == sp.Integer(0)


@pytest.mark.parametrize(
    ("query", "expected_val_str"),
    [
        ("limit(sqrt(x^2 + x + 1) - x, x, oo)", "1/2"),
        ("limit(x*sin(1/x), x, oo)", "1"),
        ("limit(x^2*exp(-x), x, oo)", "0"),
        ("limit(log(x)/x^(1/3), x, oo)", "0"),
        ("limit(atan(x), x, -oo)", "-pi/2"),
        ("limit(tanh(x), x, oo)", "1"),
        ("limit(x*cot(x), x, 0)", "1"),
        ("limit(csc(x) - 1/x, x, 0)", "0"),
        ("limit((2^x - 3^x)/x, x, 0)", "log(2/3)"),
        ("limit((exp(x) - exp(-x))/(exp(x) + exp(-x)), x, -oo)", "-1"),
    ],
)
def test_standard_limits_replace_check_exact_equivalence(query: str, expected_val_str: str) -> None:
    res = _assert_quality_exact(query, min_steps=1)
    assert isinstance(res.value, ScalarValue)
    conv = SympyConverter()
    actual = conv.to_sympy(res.value.expression)
    expected = sp.sympify(expected_val_str)
    assert sp.simplify(actual - expected) == sp.Integer(0)


def test_complex_modulus_euler_sign_and_domain_contradictions_have_steps() -> None:
    _assert_quality_exact("simplify(abs(5 + 12*i))")
    _assert_quality_exact("simplify(abs((1 + i)/(1 - i)))")
    _assert_quality_exact("simplify(sqrt(-4)*sqrt(-9))", domain="complex")
    _assert_quality_exact("simplify(e^(i*pi) + 1)", domain="complex")
    _assert_quality_exact("simplify(sign(-3)*sign(-2)*sign(5))")
    _assert_quality_exact("simplify(abs(x)^2 - x^2)")
    _assert_quality_exact("simplify(sqrt(x^2) - abs(x))", domain="real")
    _assert_quality_exact("simplify(sqrt(1/4 + 1/9))")
    _assert_quality_exact("solve(x^2 - 2*i*x - 1 = 0, x)", domain="complex")

    for contradiction in ("solve(2^x = -4, x)", "solve(sin(x)^2 + cos(x)^2 = 2, x)"):
        res = Solver().solve(contradiction, domain="real")
        assert isinstance(res, ExactResult)
        assert isinstance(res.value, NoSolutionValue)
        assert audit_result(res).passed, f"Audit failed for {contradiction}"


# ---------------------------------------------------------------------------
# 6. CLI --audit Flag Verification
# ---------------------------------------------------------------------------


def test_cli_audit_flag_emits_audit_report(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli_main(["solve", "factor(x^2 - 9)", "--audit", "--json"])
    assert rc == 0
    obj = json.loads(capsys.readouterr().out)
    assert "audit" in obj
    assert obj["audit"]["passed"] is True
    assert obj["audit"]["issues"] == []

    rc2 = cli_main(["solve", "factor(x^2 - 9)", "--audit"])
    assert rc2 == 0
    out2 = capsys.readouterr().out
    assert "Audit: PASS" in out2


# ---------------------------------------------------------------------------
# 7. Seeded Random Family Verification & Held-Out Probes (>= 20)
# ---------------------------------------------------------------------------


def test_seeded_factorial_ratio_and_sum_oracle_quality() -> None:
    rng = random.Random(20261010)
    for _ in range(8):
        b = rng.randint(2, 12)
        gap = rng.randint(1, 3)
        a = b + gap
        res = _assert_quality_exact(f"simplify(factorial({a})/factorial({b}))")
        assert isinstance(res.value, ScalarValue)
        assert isinstance(res.value.expression, Number)
        assert int(str(res.value.expression.value)) == math.factorial(a) // math.factorial(b)

    # Seeded Mercator series x^k / k for rational r in (0, 1) -> -log(1 - r)
    with mp.workdps(40):
        for num, den in ((1, 3), (1, 4), (2, 5)):
            res_m = _assert_quality_exact(f"sum(({num}/{den})^k / k, k, 1, oo)")
            assert isinstance(res_m.value, ScalarValue)
            conv = SympyConverter()
            val = complex(str(sp.N(conv.to_sympy(res_m.value.expression), 30)))
            oracle = -math.log(1.0 - num / den)
            assert abs(val - oracle) < 1e-12


HELD_OUT_ISSUE10_PROBES: tuple[tuple[str, str | None], ...] = (
    ("simplify(sec(pi/4))", None),
    ("simplify(csc(pi/3))", None),
    ("simplify(cot(pi/6))", None),
    ("simplify(acot(sqrt(3)))", None),
    ("simplify(asec(sqrt(2)))", None),
    ("simplify(sin(x)^2 + cos(x)^2)", None),
    ("simplify(1 + tan(x)^2 - sec(x)^2)", None),
    ("simplify(cosh(x)*sech(x))", None),
    ("simplify(tanh(x)*coth(x))", None),
    ("simplify(cos(atan(x)))", None),
    ("simplify(factorial(9)/factorial(7))", None),
    ("simplify(factorial(n + 1)/factorial(n))", None),
    ("simplify(abs(3 - 4*i))", None),
    ("simplify(sqrt(-16)*sqrt(-25))", "complex"),
    ("sum(k, k, 1, n)", None),
    ("sum((1/3)^k, k, 0, n)", None),
    ("product(k, k, 1, 6)", None),
    ("product(1 + 1/(k + 1), k, 1, n)", None),
    ("limit(sqrt(x^2 + 4*x) - x, x, oo)", None),
    ("limit(x*exp(-x), x, oo)", None),
    ("limit(atan(x), x, oo)", None),
    ("limit((3^x - 1)/x, x, 0)", None),
)


@pytest.mark.parametrize(("query", "domain"), HELD_OUT_ISSUE10_PROBES)
def test_held_out_issue10_probes_pass_step_audit(query: str, domain: str | None) -> None:
    _assert_quality_exact(query, domain=domain, min_steps=1)
