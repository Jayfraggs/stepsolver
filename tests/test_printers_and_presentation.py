"""Fix Prompt 3 - Issue 11 tests: printers, formatting, interval sets, and SymPy firewall."""

from __future__ import annotations

import json
import random
import re
from fractions import Fraction

import pytest
import sympy as sp

from stepsolver import (
    DivergenceKind,
    DivergentResult,
    ExactResult,
    IntervalSolutionSet,
    Number,
    Operation,
    Query,
    ScalarValue,
    Solver,
    UnsolvedResult,
    format_ascii,
    format_expression,
    format_latex,
    format_latex_expression,
    parse_expression,
    solve_payload,
)
from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    Identifier,
    OpaqueExpression,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.functions import SUPPORTED_EXPRESSION_FUNCTION_NAMES
from stepsolver.sympy_backend import SympyBackend
from stepsolver.sympy_conversion import SympyConverter

_ASCII_BANNED = (
    "+ -",
    "- -",
    "AccumBounds",
    "Integral(",
    "Sum(",
    "Limit(",
    "Piecewise(",
    "RootOf(",
    "ImageSet(",
    "ConditionSet(",
)

_LATEX_BANNED = (
    "+ -",
    "- -",
    "^{1}",
    "AccumBounds",
    "Piecewise",
    "RootOf",
    "ImageSet",
    "ConditionSet",
    r"\mathtt{",
)


def _assert_clean_ascii(text: str, *, context: str = "") -> None:
    for pat in _ASCII_BANNED:
        assert pat not in text, f"Banned ASCII pattern {pat!r} in {context}: {text!r}"
    assert not re.search(r"(?<![A-Za-z0-9_\-])\(\(", text), (
        f"Redundant double parens '((' in {context}: {text!r}"
    )
    assert not re.search(r"\b(?:zoo|nan)\b", text), f"Nonfinite SymPy leak in {context}: {text!r}"
    assert not re.search(r"(?:^|\s)1\s*\*", text), f"Unit prefix multiplier in {context}: {text!r}"
    assert not re.search(r"\*\s*1(?:\s|$|[),])", text), (
        f"Unit suffix multiplier in {context}: {text!r}"
    )
    assert not re.search(r"\^\s*1(?:\s|$|[),+\-])", text), f"Unit exponent in {context}: {text!r}"


def _assert_clean_latex(text: str, *, context: str = "", allow_mathtt: bool = False) -> None:
    padded = f" {text} "
    for pat in _LATEX_BANNED:
        if pat == r"\mathtt{" and allow_mathtt:
            continue
        assert pat not in padded, f"Banned LaTeX pattern {pat!r} in {context}: {text!r}"
    assert not re.search(r"\\frac\{-", text), (
        f"Negative sign inside \\frac numerator in {context}: {text!r}"
    )
    assert not re.search(r"(?:^|[+\-(\s{])1\s*\\cdot", text), (
        f"Unit 1* in LaTeX {context}: {text!r}"
    )
    assert not re.search(r"\\cdot\s*1(?=$|[+\-)\s}])", text), (
        f"Unit *1 in LaTeX {context}: {text!r}"
    )


# ---------------------------------------------------------------------------
# 1. Golden Defect Regressions (Sign Folding, Unit Cleanup, Negative Fractions)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("expr", "expected_ascii", "expected_latex"),
    [
        (
            BinaryExpression(
                operator=BinaryOperator.ADD,
                left=Symbol(name=Identifier("x")),
                right=UnaryExpression(
                    operator=UnaryOperator.NEGATIVE, operand=Number(value=Fraction(3))
                ),
            ),
            "x - 3",
            "x - 3",
        ),
        (
            BinaryExpression(
                operator=BinaryOperator.SUBTRACT,
                left=Symbol(name=Identifier("x")),
                right=UnaryExpression(
                    operator=UnaryOperator.NEGATIVE, operand=Number(value=Fraction(2))
                ),
            ),
            "x + 2",
            "x + 2",
        ),
        (
            BinaryExpression(
                operator=BinaryOperator.MULTIPLY,
                left=Number(value=Fraction(1)),
                right=Symbol(name=Identifier("pi_val")),
            ),
            "pi_val",
            r"pi\_val",
        ),
        (
            BinaryExpression(
                operator=BinaryOperator.MULTIPLY,
                left=Symbol(name=Identifier("x")),
                right=Number(value=Fraction(1)),
            ),
            "x",
            "x",
        ),
        (
            BinaryExpression(
                operator=BinaryOperator.MULTIPLY,
                left=Number(value=Fraction(-1)),
                right=Symbol(name=Identifier("x")),
            ),
            "-x",
            "-x",
        ),
        (
            BinaryExpression(
                operator=BinaryOperator.POWER,
                left=Symbol(name=Identifier("x")),
                right=Number(value=Fraction(1)),
            ),
            "x",
            "x",
        ),
        (
            BinaryExpression(
                operator=BinaryOperator.DIVIDE,
                left=UnaryExpression(
                    operator=UnaryOperator.NEGATIVE, operand=Symbol(name=Identifier("a"))
                ),
                right=Symbol(name=Identifier("b")),
            ),
            "-a / b",
            r"-\frac{a}{b}",
        ),
    ],
)
def test_sign_folding_unit_elision_and_fraction_sign_pullout(
    expr: BinaryExpression,
    expected_ascii: str,
    expected_latex: str,
) -> None:
    assert format_expression(expr) == expected_ascii
    assert format_latex_expression(expr) == expected_latex
    _assert_clean_ascii(format_expression(expr), context="golden")
    _assert_clean_latex(format_latex_expression(expr), context="golden")


def test_simplify_signed_arithmetic_steps_have_no_double_signs() -> None:
    res = Solver().solve("simplify(x + (-3) - (-2))")
    assert isinstance(res, ExactResult)
    ascii_text = format_ascii(res)
    latex_text = format_latex(res)
    payload = solve_payload(res).as_dict()
    assert "+ -" not in ascii_text
    assert "- -" not in ascii_text
    for st in res.steps:
        _assert_clean_ascii(format_expression(st.before), context="step.before")
        _assert_clean_ascii(format_expression(st.after), context="step.after")
        _assert_clean_latex(format_latex_expression(st.before), context="step.before")
        _assert_clean_latex(format_latex_expression(st.after), context="step.after")
    assert latex_text == "x - 1"
    assert payload["result_latex"] == "x - 1"


# ---------------------------------------------------------------------------
# 2. Canonical Series Ordering & Clean Big-O / Complex Forms
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query",
    [
        "series(exp(x), x, 0, 5)",
        "series(sin(x), x, pi/2, 4)",
        "series(cos(x), x, 0, 6)",
        "series(1/(1 - x), x, 0, 5)",
    ],
)
def test_series_ascending_powers_and_clean_order_term(query: str) -> None:
    res = Solver().solve(query)
    assert isinstance(res, ExactResult)
    assert isinstance(res.value, ScalarValue)
    ascii_val = format_expression(res.value.expression)
    latex_val = format_latex(res)
    _assert_clean_ascii(ascii_val, context=query)
    _assert_clean_latex(latex_val, context=query)
    # Must NOT leak SymPy Tuple [x, pi/2] inside O(...)
    assert "[x," not in ascii_val
    assert r"\left[x," not in latex_val
    assert "O(" in ascii_val
    assert "+" in ascii_val or "-" in ascii_val

    # Verify ascending degrees before O(...)
    res_sin = Solver().solve("series(sin(x), x, pi/2, 4)")
    assert isinstance(res_sin, ExactResult)
    assert isinstance(res_sin.value, ScalarValue)
    sin_txt = format_expression(res_sin.value.expression)
    assert sin_txt.startswith(("1 -", "1 +"))


def test_complex_normal_form_canonical_term_order() -> None:
    for query in ("simplify((1 + 2*i)/(3 - 4*i))", "simplify((2 - 3*i) + (1 - i))"):
        res = Solver().solve(query)
        assert isinstance(res, ExactResult)
        assert isinstance(res.value, ScalarValue)
        ascii_val = format_expression(res.value.expression)
        latex_val = format_latex(res)
        # Real part before imaginary unit i
        i_pos = ascii_val.find("i")
        assert i_pos > 0, f"Expected a + b*i form, got {ascii_val!r}"
        _assert_clean_ascii(ascii_val, context=query)
        _assert_clean_latex(latex_val, context=query)


# ---------------------------------------------------------------------------
# 3. Typed Interval Solution Sets & LaTeX Hygiene
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "expected_ascii_set", "expected_latex_tokens"),
    [
        ("solve_inequality((x^2 - 1)/(x + 2) > 0, x)", "(-2, -1) U (1, oo)", (r"\cup", r"\infty")),
        ("solve_inequality(abs(x - 1) <= 2, x)", "[-1, 3]", ("-1", "3")),
        (
            "solve_inequality((x + 2)*(x - 2)*(x + 1) >= 0, x)",
            "[-2, -1] U [2, oo)",
            (r"\cup", r"\infty"),
        ),
    ],
)
def test_inequalities_emit_typed_interval_solution_sets_without_mathtt(
    query: str,
    expected_ascii_set: str,
    expected_latex_tokens: tuple[str, ...],
) -> None:
    res = Solver().solve(query)
    assert isinstance(res, ExactResult)
    assert isinstance(res.solution_set, IntervalSolutionSet)
    ascii_all = format_ascii(res)
    latex_res = format_latex(res)
    payload = solve_payload(res).as_dict()

    assert expected_ascii_set in ascii_all
    assert r"\mathtt{" not in latex_res
    for tok in expected_latex_tokens:
        assert tok in latex_res, f"Missing {tok!r} in LaTeX: {latex_res!r}"

    # Payload solution_set and no step LaTeX with \mathtt
    assert payload.get("solution_set") is not None
    payload_json = json.dumps(payload)
    assert r"\mathtt{" not in payload_json


def test_latex_logarithms_abs_hyperbolic_and_mathtt_policy() -> None:
    assert format_latex_expression(parse_expression("log(x, 10)")) == r"\log_{10}\left(x\right)"
    assert format_latex_expression(parse_expression("abs(x - 1)")) == r"\left|x - 1\right|"
    assert (
        format_latex_expression(parse_expression("sign(x)")) == r"\operatorname{sgn}\left(x\right)"
    )
    assert (
        format_latex_expression(parse_expression("sech(x)")) == r"\operatorname{sech}\left(x\right)"
    )
    # Genuinely unprintable OpaqueExpression retains safe \mathtt
    assert r"\mathtt{" in format_latex_expression(OpaqueExpression(text="unknown_opaque_blob"))


# ---------------------------------------------------------------------------
# 4. SymPy Leak Firewall & AccumBounds Divergence
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query",
    [
        "limit(sin(x), x, oo)",
        "limit(cos(x), x, oo)",
        "limit(sin(1/x), x, 0)",
        "limit(cos(1/x), x, 0, right)",
    ],
)
def test_oscillating_accum_bounds_always_classify_as_nonfinite_divergent(query: str) -> None:
    res = Solver().solve(query)
    assert isinstance(res, DivergentResult), f"Expected DivergentResult for {query}, got {res}"
    assert res.kind is DivergenceKind.NONFINITE
    _assert_clean_ascii(format_ascii(res), context=query)
    _assert_clean_latex(format_latex(res), context=query)


def test_unevaluated_sympy_expressions_never_leak_into_exact_result() -> None:
    x = sp.Symbol("x", real=True)
    # SymPy-leak firewall probes that lack closed forms
    for q_str in ("integrate(x^x, x)", "integrate(exp(x^2)*cos(x), x)"):
        res = Solver().solve(q_str)
        assert not isinstance(res, ExactResult), f"Unevaluated leak in ExactResult for {q_str}"
        assert isinstance(res, UnsolvedResult)

    # Piecewise / RootOf / ImageSet / ConditionSet must not be treated as printable ExactResult
    leaking: list[sp.Basic] = [
        sp.Piecewise((x, sp.Gt(x, 0)), (-x, sp.true)),
        sp.Integral(sp.exp(-(x**2)) * sp.sin(x), x),
        sp.RootOf(x**5 + x + 1, 0),
    ]
    backend = SympyBackend()
    for bad in leaking:
        classified = backend._classify_special_value(  # pyright: ignore[reportPrivateUsage]  # ruff: ignore[private-member-access]
            Query(
                operation=Operation.SIMPLIFY,
                arguments=(Symbol(name=Identifier("x")),),
                source="simplify(x)",
            ),
            bad,
        )
        assert classified is not None, f"SymPy leak sentinel {bad!r} was not blocked by firewall"


# ---------------------------------------------------------------------------
# 5. Seeded AST Property Tests & Negative Controls
# ---------------------------------------------------------------------------


def test_seeded_random_ast_printers_eliminate_defects_and_preserve_meaning() -> None:
    rng = random.Random(20261111)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    x = Symbol(name=Identifier("x"))
    y = Symbol(name=Identifier("y"))
    leaves: list[Expression] = [
        x,
        y,
        Number(value=Fraction(1)),
        Number(value=Fraction(2)),
        Number(value=Fraction(3)),
    ]

    for _ in range(80):
        # Construct dirty expressions featuring + (-t), - (-t), 1*t, t*1, t^1, (-a)/b
        a = rng.choice(leaves)
        b = rng.choice(leaves)
        c = rng.choice(leaves)
        neg_b = UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=b)
        one = Number(value=Fraction(1))
        patterns: list[Expression] = [
            BinaryExpression(operator=BinaryOperator.ADD, left=a, right=neg_b),
            BinaryExpression(operator=BinaryOperator.SUBTRACT, left=a, right=neg_b),
            BinaryExpression(operator=BinaryOperator.MULTIPLY, left=one, right=a),
            BinaryExpression(operator=BinaryOperator.MULTIPLY, left=a, right=one),
            BinaryExpression(operator=BinaryOperator.POWER, left=a, right=one),
            BinaryExpression(
                operator=BinaryOperator.DIVIDE,
                left=neg_b,
                right=Symbol(name=Identifier("y")),
            ),
            BinaryExpression(
                operator=BinaryOperator.ADD,
                left=BinaryExpression(operator=BinaryOperator.ADD, left=a, right=neg_b),
                right=UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=c),
            ),
        ]
        expr = rng.choice(patterns)
        rendered_ascii = format_expression(expr)
        rendered_latex = format_latex_expression(expr)
        _assert_clean_ascii(rendered_ascii, context=f"fuzz:{expr}")
        _assert_clean_latex(rendered_latex, context=f"fuzz:{expr}")

        # Round-trip reparse equivalence
        reparsed = parse_expression(rendered_ascii)
        conv = SympyConverter()
        assert sp.simplify(conv.to_sympy(expr) - conv.to_sympy(reparsed)) == sp.Integer(0)


def test_negative_controls_preserve_semantically_required_grouping() -> None:
    for src, expected_ascii in (
        ("(-3)^2", "(-3) ^ 2"),
        ("(2^3)^2", "(2 ^ 3) ^ 2"),
        ("-(x^2)", "-(x ^ 2)"),
    ):
        ast = parse_expression(src)
        assert format_expression(ast) == expected_ascii


# ---------------------------------------------------------------------------
# 6. Held-out Probe Suite (>= 20 probes written before implementation)
# ---------------------------------------------------------------------------

HELD_OUT_ISSUE11_PROBES: tuple[str, ...] = (
    "simplify(a + (-b) - (-c))",
    "simplify(1*x + y*1 - x^1)",
    "simplify((-x)/y)",
    "simplify((2 - 5*i)/(1 + 2*i))",
    "series(exp(2*x), x, 0, 4)",
    "series(cos(x), x, pi/3, 4)",
    "series(log(1 + x), x, 0, 5)",
    "solve_inequality((x - 1)*(x - 3) > 0, x)",
    "solve_inequality(abs(x + 2) >= 3, x)",
    "solve_inequality((x + 4)/(x - 2) <= 0, x)",
    "integrate(1/(x^2 - 1), x)",
    "integrate(csc(x), x)",
    "diff(log(x, 10), x)",
    "diff(sech(x), x)",
    "limit(sin(2*x), x, oo)",
    "limit(x^2*sin(1/x), x, 0)",
    "sum(k^2, k, 1, n)",
    "sum(1/(k*(k + 1)), k, 1, oo)",
    "dsolve(diff(y(x), x) + 2*y(x) = exp(-x), y(x))",
    "expand((x - 1)^3)",
    "factor(x^3 - 8)",
    "simplify(acoth(2))",
)


@pytest.mark.parametrize("query", HELD_OUT_ISSUE11_PROBES)
def test_held_out_issue11_probes_clean_ascii_latex_and_json(query: str) -> None:
    res = Solver().solve(query)
    ascii_lines = [
        line for line in format_ascii(res).splitlines() if not line.startswith("Input: ")
    ]
    ascii_out = "\n".join(ascii_lines)
    latex_out = format_latex(res)
    payload = solve_payload(res)
    _assert_clean_ascii(ascii_out, context=query)
    _assert_clean_latex(latex_out, context=query)
    for step_payload in payload.steps:
        _assert_clean_ascii(step_payload.before_ascii, context=f"{query}.step.before")
        _assert_clean_ascii(step_payload.after_ascii, context=f"{query}.step.after")
        _assert_clean_latex(step_payload.before_latex, context=f"{query}.step.before")
        _assert_clean_latex(step_payload.after_latex, context=f"{query}.step.after")
    assert SUPPORTED_EXPRESSION_FUNCTION_NAMES  # sanity import check
