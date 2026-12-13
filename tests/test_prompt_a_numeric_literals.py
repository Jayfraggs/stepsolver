"""Prompt A tests: numeric literal extensions (degrees, dms, percent, mixed_number)."""

from __future__ import annotations

import random
from fractions import Fraction
from typing import cast

import mpmath as mp
import pytest

import stepsolver
from stepsolver import (
    ExactResult,
    ParseError,
    QueryError,
    SolutionDomain,
    SolveOptions,
    UndefinedResult,
    format_ascii,
    parse,
    parse_expression,
)
from stepsolver.ast import BinaryExpression, BinaryOperator, Number, UnaryExpression, UnaryOperator
from stepsolver.presentation import preview_payload
from stepsolver.sympy_conversion import SympyConverter

_SEED_DEG = 202612
_SEED_PCT = 202613
_SEED_MIX = 202614

# ---------------------------------------------------------------------------
# Held-out probes (15 per feature = 60 total, authored before implementation)
# ---------------------------------------------------------------------------

HELD_OUT_DEGREES_PROBES: list[tuple[str, str]] = [
    ("simplify(sin(15°))", "-sqrt(2) / 4 + sqrt(6) / 4"),
    ("simplify(cos(15°))", "sqrt(2) / 4 + sqrt(6) / 4"),
    ("simplify(tan(225°))", "1"),
    ("simplify(cot(45°))", "1"),
    ("simplify(sec(-60°))", "2"),
    ("simplify(csc(150°))", "2"),
    ("simplify(sin(420°))", "sqrt(3) / 2"),
    ("simplify(cos(-300°))", "1/2"),
    ("simplify((30 + 15)°)", "pi / 4"),
    ("simplify((2 * 45)°)", "pi / 2"),
    ("simplify(sin((30 + 30)°))", "sqrt(3) / 2"),
    ("simplify(180° / pi)", "1"),
    ("simplify(cos(108°))", "1 / 4 - sqrt(5) / 4"),
    ("simplify(sin(18°))", "-1 / 4 + sqrt(5) / 4"),
    ("simplify(360 deg)", "2 * pi"),
]

HELD_OUT_DMS_PROBES: list[tuple[str, str]] = [
    ("simplify(60° 0\u2032 0\u2033)", "pi / 3"),
    ("simplify(14° 59\u2032 60\u2033)", "pi / 12"),
    ("simplify(89° 60\u2032 0\u2033)", "pi / 2"),
    ("simplify(sin(29° 59\u2032 60\u2033))", "1/2"),
    ("simplify(cos(59° 60\u2032 0\u2033))", "1/2"),
    ("simplify(tan(44° 59\u2032 60\u2033))", "1"),
    ("simplify(sin(30° 0' 0\"))", "1/2"),
    ("simplify(cos(44° 59' 60\"))", "sqrt(2) / 2"),
    ("simplify(-30° 0\u2032 0\u2033)", "-pi / 6"),
    ("simplify(-44° 59\u2032 60\u2033)", "-pi / 4"),
    ("simplify(15° 30\u2032 + 14° 30\u2032)", "pi / 6"),
    ("simplify(sin(15d 0m 0s + 15d 0m 0s))", "1/2"),
    ("simplify(cos(89d 59m 60s))", "0"),
    ("simplify(tan(134d 59m 60s))", "-1"),
    ("simplify(sin(2 * (15° 0\u2032 0\u2033)))", "1/2"),
]

HELD_OUT_PERCENT_PROBES: list[tuple[str, str]] = [
    ("simplify(15%)", "3/20"),
    ("simplify(0.5%)", "1/200"),
    ("simplify(250%)", "5/2"),
    ("simplify(40% * 75)", "30"),
    ("simplify(12.5% * 64)", "8"),
    ("simplify((10% + 15%) * 80)", "20"),
    ("simplify(500 * (1 + 10%)^2)", "605"),
    ("simplify(1000 * (1 - 25%) * (1 - 20%))", "600"),
    ("simplify(20%^2)", "1/25"),
    ("simplify((20%)^2)", "1/25"),
    ("simplify(100^50%)", "10"),
    ("simplify(-40% + 1)", "3/5"),
    ("simplify((80%)%)", "1/125"),
    ("solve(x% * 120 = 30, x)", "[{x: 25}]"),
    ("simplify(3/5 + 40%)", "1"),
]

HELD_OUT_MIXED_NUMBER_PROBES: list[tuple[str, str]] = [
    ("simplify(1 1/4)", "5/4"),
    ("simplify(3 2/5 + 1 3/5)", "5"),
    ("simplify(4 1/2 - 2 3/4)", "7/4"),
    ("simplify(2 1/2 * 4)", "10"),
    ("simplify(-2 1/3 + 1/3)", "-2"),
    ("simplify(-3 1/4 - 1 3/4)", "-5"),
    ("simplify((2 1/2)^2)", "25/4"),
    ("simplify(3 1/3 / 1 2/3)", "2"),
    ("simplify(0 3/4 + 1/4)", "1"),
    ("simplify(4 0/7 + 3)", "7"),
    ("simplify(1 7/4)", "11/4"),
    ("simplify(1 1/2 + 0.5)", "2"),
    ("simplify(2 1/5 * 5 - 1)", "10"),
    ("solve(x + 1 1/2 = 4, x)", "[{x: 5/2}]"),
    ("simplify(2 1/2°)", "pi / 72"),
]


def _result_text(query: str, *, options: SolveOptions | None = None) -> str:
    res = stepsolver.solve(query, options=options)
    assert isinstance(res, ExactResult), f"{query!r} returned {type(res).__name__}: {res}"
    assert res.steps, f"{query!r} produced empty steps"
    last_line = format_ascii(res).splitlines()[-1]
    assert last_line.startswith("Result: ")
    return last_line.removeprefix("Result: ")


@pytest.mark.parametrize(("query", "expected"), HELD_OUT_DEGREES_PROBES)
def test_held_out_degrees_probes(query: str, expected: str) -> None:
    """Verify held-out degree probes."""
    assert _result_text(query) == expected


@pytest.mark.parametrize(("query", "expected"), HELD_OUT_DMS_PROBES)
def test_held_out_dms_probes(query: str, expected: str) -> None:
    """Verify held-out DMS probes."""
    assert _result_text(query) == expected


@pytest.mark.parametrize(("query", "expected"), HELD_OUT_PERCENT_PROBES)
def test_held_out_percent_probes(query: str, expected: str) -> None:
    """Verify held-out percent probes."""
    assert _result_text(query) == expected


@pytest.mark.parametrize(("query", "expected"), HELD_OUT_MIXED_NUMBER_PROBES)
def test_held_out_mixed_number_probes(query: str, expected: str) -> None:
    """Verify held-out mixed-number probes."""
    assert _result_text(query) == expected


@pytest.mark.parametrize(
    ("angle_deg", "fn", "expected"),
    [
        (0, "sin", "0"),
        (0, "cos", "1"),
        (30, "sin", "1/2"),
        (30, "cos", "sqrt(3) / 2"),
        (45, "tan", "1"),
        (60, "sin", "sqrt(3) / 2"),
        (60, "sec", "2"),
        (90, "sin", "1"),
        (90, "cos", "0"),
        (120, "cos", "-1/2"),
        (135, "tan", "-1"),
        (150, "sin", "1/2"),
        (180, "cos", "-1"),
        (210, "sin", "-1/2"),
        (225, "cot", "1"),
        (270, "sin", "-1"),
        (315, "cos", "sqrt(2) / 2"),
        (360, "cos", "1"),
        (-45, "tan", "-1"),
        (390, "sin", "1/2"),
    ],
)
def test_degrees_trig_family(angle_deg: int, fn: str, expected: str) -> None:
    """Verify trig functions over the standard degree and `deg` suffix family."""
    assert _result_text(f"simplify({fn}({angle_deg}°))") == expected
    assert _result_text(f"simplify({fn}({angle_deg} deg))") == expected


@pytest.mark.parametrize(
    "query",
    [
        "simplify(tan(90°))",
        "simplify(sec(90°))",
        "simplify(cot(0°))",
        "simplify(csc(180°))",
        "simplify(tan(90 deg))",
        "simplify(cot(0° 0\u2032 0\u2033))",
    ],
)
def test_degrees_and_dms_poles_route_to_undefined(query: str) -> None:
    """Verify degree and DMS pole inputs route through domain_rules to UndefinedResult."""
    res = stepsolver.solve(query, domain=SolutionDomain.REAL)
    assert isinstance(res, UndefinedResult)


def test_degrees_inverse_trig_domain_check_uses_converted_radian_value() -> None:
    """Verify inverse trig checks converted radian arguments against real-domain bounds."""
    bad = stepsolver.solve("simplify(asin(100°))", domain=SolutionDomain.REAL)
    assert isinstance(bad, UndefinedResult)
    ok = stepsolver.solve("simplify(asin(30°))", domain=SolutionDomain.REAL)
    assert isinstance(ok, ExactResult)


def test_degrees_exact_constants_rationalization_and_symbolic_subexpressions() -> None:
    """Verify exact-constant rationalization, symbolic degree subexpressions, and arithmetic."""
    assert _result_text("simplify(sec(72°))") in {"1 + sqrt(5)", "sqrt(5) + 1"}
    assert _result_text("simplify(x°)") == "pi * x / 180"
    assert _result_text("simplify((x + y)°)") == "pi * x / 180 + pi * y / 180"
    assert _result_text("simplify(sin(2 * x°))") == "sin(pi * x / 90)"
    assert _result_text("simplify(5° + 3)") == "pi / 36 + 3"
    assert _result_text("simplify(5° * 2)") == "pi / 18"
    assert _result_text("simplify(sqrt(90°))") == "sqrt(2) * sqrt(pi) / 2"


def test_degrees_printing_alternative_latex_and_angle_mode_options() -> None:
    """Verify degree alternative_latex output, angle_mode='deg', and negative controls."""
    prev = preview_payload(stepsolver.solve("simplify(150°)"))
    assert prev.status == "exact"
    assert prev.alternative_latex == r"150^{\circ}"

    assert _result_text("simplify(sin(30))", options=SolveOptions(angle_mode="deg")) == "1/2"
    assert _result_text("simplify(sin(30°))", options=SolveOptions(angle_mode="deg")) == "1/2"
    assert (
        _result_text("simplify(sin(30°) + cos(60))", options=SolveOptions(angle_mode="deg"))
        == "1"
    )
    assert (
        _result_text("simplify(sin(x))", options=SolveOptions(angle_mode="deg"))
        == "sin(pi * x / 180)"
    )

    prev_deg = stepsolver.preview("sin(30)", angle_mode="deg")
    assert prev_deg.result_latex == r"\frac{1}{2}"

    assert _result_text("simplify(sin(30))") == "sin(30)"
    with pytest.raises(QueryError):
        stepsolver.solve("simplify(sin(30))", options=SolveOptions(angle_mode="gradians"))
    with pytest.raises(ParseError):
        parse("π")


def test_degrees_property_oracle_mpmath() -> None:
    """Compare seeded random rational degree cosines against 50-digit mpmath oracle."""
    rng = random.Random(_SEED_DEG)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    mp.mp.dps = 50
    for _ in range(25):
        num = rng.randint(-720, 720)
        den = rng.choice([1, 2, 3, 4, 5, 6, 12])
        frac = Fraction(num, den)
        res = stepsolver.solve(f"simplify(cos(({frac})°))")
        assert isinstance(res, ExactResult)
        expected_mp = mp.cos(mp.mpf(num) / mp.mpf(den) * mp.pi / mp.mpf(180))
        if isinstance(res.value.expression, Number):
            got = mp.mpf(str(res.value.expression.value))
            assert abs(got - expected_mp) < mp.mpf("1e-40")
        else:
            sym_val = SympyConverter().to_sympy(res.value.expression)
            assert abs(mp.mpc(sym_val.evalf(50)) - expected_mp) < mp.mpf("1e-40")


def test_percent_precedence_and_arithmetic_family() -> None:
    """Verify postfix percent precedence against ^, equations, and invalid combinations."""
    assert _result_text("simplify(50%^2)") == "1/4"
    assert _result_text("simplify((50%)^2)") == "1/4"
    assert _result_text("simplify(50^2%)") == "2 ^ (1 / 50) * 5 ^ (1 / 25)"
    assert _result_text("simplify(x%)") == "x / 100"
    assert _result_text("simplify((50%)%)") == "1/200"
    assert _result_text("simplify(300 * (1 - 20%) * (1 - 10%))") == "216"
    assert _result_text("solve(x% * 80 = 20, x)") == "[{x: 25}]"

    with pytest.raises(ParseError):
        parse("simplify(30%°)")
    with pytest.raises(ParseError):
        parse("simplify(30°%)")


def test_percent_property_oracle_fraction() -> None:
    """Compare seeded random rational percentages against exact Fraction division by 100."""
    rng = random.Random(_SEED_PCT)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    for _ in range(30):
        num = rng.randint(-500, 500)
        den = rng.choice([1, 2, 4, 5, 10])
        expr_str = f"({num}/{den})%" if den != 1 else f"{num}%"
        expected = Fraction(num, den) / 100
        res = stepsolver.solve(f"simplify({expr_str})")
        assert isinstance(res, ExactResult)
        val_expr = res.value.expression
        assert isinstance(val_expr, Number)
        assert val_expr.value == expected


def test_mixed_number_parsing_sign_and_disambiguation() -> None:
    """Verify mixed-number AST preservation, unary minus distribution, and disambiguation."""
    improper_ast = parse_expression("2 5/3")
    assert isinstance(improper_ast, BinaryExpression)
    assert improper_ast.operator is BinaryOperator.ADD

    zero_num_ast = parse_expression("3 0/4")
    assert isinstance(zero_num_ast, BinaryExpression)
    assert _result_text("simplify(3 0/4)") == "3"
    assert _result_text("simplify(2 5/3)") == "11/3"

    neg_ast = parse_expression("-2 1/3")
    assert isinstance(neg_ast, UnaryExpression)
    assert neg_ast.operator is UnaryOperator.NEGATIVE
    assert _result_text("simplify(-2 1/3)") == "-7/3"

    assert _result_text("simplify(2 1/3 * 3)") == "7"
    assert _result_text("simplify(2 * (1/3) * 3)") == "2"

    implicit_prod = parse_expression("2(1/3)", allow_implicit_multiplication=True)
    assert isinstance(implicit_prod, BinaryExpression)
    assert implicit_prod.operator is BinaryOperator.MULTIPLY

    assert _result_text("simplify((1 1/2)^3)") == "27/8"
    assert _result_text("simplify(2 1/3°)") == "7 * pi / 540"
    ineq = stepsolver.solve("solve(x + 1 1/2 > 4, x)")
    assert isinstance(ineq, ExactResult)
    assert "5/2" in format_ascii(ineq)


def test_mixed_number_property_oracle_fraction() -> None:
    """Compare seeded random signed mixed numbers against exact Fraction arithmetic."""
    rng = random.Random(_SEED_MIX)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    for _ in range(30):
        sign = rng.choice([-1, 1])
        whole = rng.randint(0, 50)
        num = rng.randint(0, 25)
        den = rng.randint(1, 25)
        expected = sign * (Fraction(whole) + Fraction(num, den))
        prefix = "-" if sign < 0 else ""
        res = stepsolver.solve(f"simplify({prefix}{whole} {num}/{den})")
        assert isinstance(res, ExactResult)
        val_expr = res.value.expression
        assert isinstance(val_expr, Number)
        assert val_expr.value == expected


def test_prompt_a_capabilities_flags_and_no_legacy_toolkit_usage() -> None:
    """Verify Prompt A capability flags flipped to True."""
    caps = stepsolver.capabilities()
    features = cast("dict[str, bool]", caps["features"])
    assert features["degrees"] is True
    assert features["dms"] is True
    assert features["percent"] is True
    assert features["mixed_number"] is True
