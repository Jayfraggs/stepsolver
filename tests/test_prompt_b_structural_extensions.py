"""Prompt B tests: structural extensions (function_def, list, sequence, solve_rows)."""

from __future__ import annotations

import math
import random
import statistics
from fractions import Fraction
from typing import cast

import pytest

import stepsolver
from stepsolver import (
    ExactResult,
    Number,
    QueryError,
    ReasonCode,
    ScalarValue,
    Solver,
    UndefinedResult,
    UnsolvedResult,
    format_ascii,
    solve_rows,
)
from stepsolver.presentation import solve_payload
from stepsolver.sympy_conversion import SympyConverter

_SEED_FN = 202621
_SEED_LIST = 202622
_SEED_SEQ = 202623

# ---------------------------------------------------------------------------
# Held-out probes (15 per feature = 45 total, authored before implementation)
# ---------------------------------------------------------------------------

HELD_OUT_FUNCTION_DEF_PROBES: list[tuple[tuple[str, ...], str]] = [
    (("f(x) = 2*x + 5", "f(3)"), "11"),
    (("f(x, y) = 3*x - 2*y", "f(5, 4)"), "7"),
    (("f(x) = x^2 - 1", "g(x) = x + 3", "f(g(1))"), "15"),
    (("f(x) = x^2 - 1", "g(x) = x + 3", "g(f(1))"), "3"),
    (("f(x) = x + 2", "g(x) = 3*x", "h(x) = f(g(x)) - g(f(x))", "h(5)"), "-4"),
    (("f(x) = (x + 1)^2", "f(x - 1)"), "x ^ 2"),
    (("f(x, y) = x^2 + y", "g(t) = f(t, t + 1)", "g(3)"), "13"),
    (("f(x) = x^2", "g(x) = x + 1", "f(2) * g(3) - g(2) * f(3)"), "-11"),
    (("p(x) = x^3 - x", "p(2) + p(-2)"), "0"),
    (("f(a, b, c) = a*b + c", "f(2, 5, 7)"), "17"),
    (("f(x) = 3*x - 1", "g(x) = (x + 1)/3", "f(g(10))"), "10"),
    (("f(x) = 3*x - 1", "g(x) = (x + 1)/3", "g(f(10))"), "10"),
    (("f(x) = x^2", "f(1/2) + f(3/2)"), "5/2"),
    (("f(x) = sin(x)^2 + cos(x)^2", "f(1)"), "1"),
    (("f(x) = 2*x - 4", "solve(f(x) = 10, x)"), "[{x: 7}]"),
]

HELD_OUT_LIST_PROBES: list[tuple[str, str]] = [
    ("simplify([10, 20, 30])", "[10, 20, 30]"),
    ("simplify([2 + 3, 4 * 5])", "[5, 20]"),
    ("gcd([24, 36, 60])", "12"),
    ("gcd(24, 36, 60)", "12"),
    ("lcm([4, 6, 10])", "60"),
    ("lcm(4, 6, 10)", "60"),
    ("mean([10, 20, 30, 40])", "25"),
    ("mean(2, 4, 9)", "5"),
    ("median([9, 1, 5, 3])", "4"),
    ("median([7, 2, 11])", "7"),
    ("mode([4, 1, 4, 2, 4])", "4"),
    ("min([8, -3, 5, 0])", "-3"),
    ("max([8, -3, 5, 0])", "8"),
    ("sum_list([1, 2, 3, 4, 5])", "15"),
    ("sum([1/2, 1/3, 1/6])", "1"),
]

HELD_OUT_SEQUENCE_PROBES: list[tuple[tuple[str, ...], str]] = [
    (("sequence_next([3, 6, 9, 12])",), "15"),
    (("sequence_next([2, 6, 18, 54])",), "162"),
    (("a(n) = 4*n - 1", "a(1)"), "3"),
    (("a(n) = 4*n - 1", "a(12)"), "47"),
    (("a(n) = 3 * 2^(n - 1)", "a(5)"), "48"),
    (("a(n) = n^2", "sum(a(n), n, 1, 5)"), "55"),
    (("a(1) = 2", "a(n) = a(n - 1) + 5", "a(1)"), "2"),
    (("a(1) = 2", "a(n) = a(n - 1) + 5", "a(6)"), "27"),
    (("a(1) = 1", "a(n) = 3*a(n - 1)", "a(4)"), "27"),
    (("a(1) = 1", "a(n) = 2*a(n - 1) + 1", "a(5)"), "31"),
    (("a(1) = 1", "a(2) = 1", "a(n) = a(n - 1) + a(n - 2)", "a(7)"), "13"),
    (("a(1) = 1", "a(2) = 1", "a(n) = a(n - 1) + a(n - 2)", "a(8)"), "21"),
    (("a(1) = 3", "a(n) = a(n - 1) + 2", "a(n)"), "2 * n + 1"),
    (("a(n) = (-1)^n * n", "a(4)"), "4"),
    (("a(n) = 2*n + 1", "sum(a(n), n, 1, 10)"), "120"),
]


def _rows_result_text(rows: tuple[str, ...]) -> str:
    res = solve_rows(rows) if len(rows) != 1 else stepsolver.solve(rows[0])
    assert isinstance(res, ExactResult), f"{rows!r} returned {type(res).__name__}: {res}"
    assert res.steps, f"{rows!r} returned empty steps"
    last_line = format_ascii(res).splitlines()[-1]
    assert last_line.startswith("Result: ")
    return last_line.removeprefix("Result: ")


def _single_result_text(query: str) -> str:
    res = stepsolver.solve(query)
    assert isinstance(res, ExactResult), f"{query!r} returned {type(res).__name__}: {res}"
    assert res.steps, f"{query!r} returned empty steps"
    last_line = format_ascii(res).splitlines()[-1]
    assert last_line.startswith("Result: ")
    return last_line.removeprefix("Result: ")


@pytest.mark.parametrize(("rows", "expected"), HELD_OUT_FUNCTION_DEF_PROBES)
def test_held_out_function_def_probes(rows: tuple[str, ...], expected: str) -> None:
    """Verify held-out function_def multi-row probes."""
    assert _rows_result_text(rows) == expected


@pytest.mark.parametrize(("query", "expected"), HELD_OUT_LIST_PROBES)
def test_held_out_list_probes(query: str, expected: str) -> None:
    """Verify held-out list probes."""
    assert _single_result_text(query) == expected


@pytest.mark.parametrize(("rows", "expected"), HELD_OUT_SEQUENCE_PROBES)
def test_held_out_sequence_probes(rows: tuple[str, ...], expected: str) -> None:
    """Verify held-out sequence probes."""
    assert _rows_result_text(rows) == expected


def test_solve_rows_public_api_scoping_and_equation_system() -> None:
    """Verify solve_rows public API, multi-equation systems, and QueryError on empty input."""
    with pytest.raises(QueryError):
        solve_rows([])

    sys_res = solve_rows(["x + y = 3", "x - y = 1"])
    assert isinstance(sys_res, ExactResult)
    assert "2" in format_ascii(sys_res)
    assert "1" in format_ascii(sys_res)

    fn_eq_res = solve_rows(["f(x) = x^2", "f(x) = 9"])
    assert isinstance(fn_eq_res, ExactResult)
    assert "-3" in format_ascii(fn_eq_res)
    assert "3" in format_ascii(fn_eq_res)


def test_function_def_generalization_matrix_and_rejections() -> None:
    """Verify composition order, nested definitions, removable singularity, and row rejections."""
    assert _rows_result_text(("f(x) = x^2 + 3*x", "f(4)")) == "28"
    assert _rows_result_text(("f(x, y) = x^2 + y^2", "f(3, 4)")) == "25"
    assert _rows_result_text(("f(x) = x^2 + 1", "g(x) = 2*x - 3", "f(g(2))")) == "2"
    assert _rows_result_text(("f(x) = x^2 + 1", "g(x) = 2*x - 3", "g(f(2))")) == "7"
    assert _rows_result_text(("f(x) = 2*x + 1", "g(x) = f(f(x))", "g(1)")) == "7"
    assert _rows_result_text(("f(x) = x^2", "f(x + 1) - f(x)")) == "2 * x + 1"

    pole_res = solve_rows(["f(x) = 1/x", "f(0)"])
    assert isinstance(pole_res, UndefinedResult)

    removable_res = solve_rows(["f(x) = (x^2 - 1)/(x - 1)", "f(1)"])
    assert isinstance(removable_res, UndefinedResult)

    # Rejections with row_index
    for bad_rows, expected_row in [
        (["g(x) = f(x)", "f(x) = x + 1", "g(2)"], 0),
        (["f(x) = f(x) + 1", "f(2)"], 0),
        (["sin(x) = x", "sin(1)"], 0),
        (["f(x, y) = x + y", "f(3)"], 1),
        (["f(x) = x + 1", "2 + 3", "f(4)"], 1),
    ]:
        bad = solve_rows(bad_rows)
        assert isinstance(bad, UnsolvedResult), f"Expected UnsolvedResult for {bad_rows!r}"
        assert bad.reason_code == ReasonCode.INVALID_INPUT
        assert bad.row_index == expected_row
        payload = solve_payload(bad)
        assert payload.row_index == expected_row


def test_function_def_property_oracle_fraction() -> None:
    """Compare random two-function polynomial compositions against direct Python Fraction eval."""
    rng = random.Random(_SEED_FN)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    for _ in range(20):
        a1, b1, c1 = rng.randint(-4, 4), rng.randint(-4, 4), rng.randint(-4, 4)
        a2, b2 = rng.randint(-4, 4), rng.randint(-4, 4)
        x0 = Fraction(rng.randint(-5, 5), rng.choice([1, 2, 3]))
        res = solve_rows(
            [
                f"f(x) = {a1}*x^2 + ({b1})*x + ({c1})",
                f"g(x) = {a2}*x + ({b2})",
                f"f(g({x0}))",
            ]
        )
        assert isinstance(res, ExactResult)
        assert isinstance(res.value, ScalarValue)
        g_val = Fraction(a2) * x0 + Fraction(b2)
        expected = Fraction(a1) * g_val * g_val + Fraction(b1) * g_val + Fraction(c1)
        val_expr = res.value.expression
        assert isinstance(val_expr, Number)
        assert val_expr.value == expected


def test_list_generalization_matrix_limits_and_matrix_delegation() -> None:
    """Verify list functions across sizes 2..64, symbolic support, 65-item cap, and 2D matrix."""
    solver = Solver()
    # 64-item max works
    items_64 = list(range(1, 65))
    res_64 = solver.solve(f"sum({items_64})")
    assert isinstance(res_64, ExactResult)
    assert isinstance(res_64.value, ScalarValue)
    assert isinstance(res_64.value.expression, Number)
    assert res_64.value.expression.value == sum(items_64)

    # 65 items exceeds sequence_items=64 -> limit_exceeded
    items_65 = list(range(1, 66))
    over_list = solver.solve(f"simplify({items_65})")
    assert isinstance(over_list, UnsolvedResult)
    assert over_list.reason_code == ReasonCode.LIMIT_EXCEEDED

    over_mean = solver.solve(f"mean({items_65})")
    assert isinstance(over_mean, UnsolvedResult)
    assert over_mean.reason_code == ReasonCode.LIMIT_EXCEEDED

    # Symbolic mean works; symbolic gcd rejected cleanly
    assert _single_result_text("mean(x, y)") == "x / 2 + y / 2"
    sym_gcd = solver.solve("gcd(x, y)")
    assert isinstance(sym_gcd, UnsolvedResult)

    # Bare 2D nested list delegates to matrix path
    mat_res = solver.solve("simplify([[1, 2], [3, 4]])")
    assert isinstance(mat_res, ExactResult)
    assert "[[1, 2], [3, 4]]" in format_ascii(mat_res)


def test_list_property_oracle_python_stdlib() -> None:
    """Compare random integer lists through gcd/lcm/mean/median against Python stdlib."""
    rng = random.Random(_SEED_LIST)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    solver = Solver()
    for _ in range(25):
        length = rng.randint(2, 10)
        nums = [rng.randint(1, 40) for _ in range(length)]
        signed = [rng.randint(-30, 30) for _ in range(length)]
        lit_pos = str(nums)
        lit_signed = str(signed)

        gcd_res = solver.solve(f"gcd({lit_pos})")
        assert isinstance(gcd_res, ExactResult)
        assert isinstance(gcd_res.value, ScalarValue)
        assert isinstance(gcd_res.value.expression, Number)
        assert gcd_res.value.expression.value == math.gcd(*nums)

        lcm_res = solver.solve(f"lcm({lit_pos})")
        assert isinstance(lcm_res, ExactResult)
        assert isinstance(lcm_res.value, ScalarValue)
        assert isinstance(lcm_res.value.expression, Number)
        assert lcm_res.value.expression.value == math.lcm(*nums)

        mean_res = solver.solve(f"mean({lit_signed})")
        assert isinstance(mean_res, ExactResult)
        assert isinstance(mean_res.value, ScalarValue)
        assert isinstance(mean_res.value.expression, Number)
        assert mean_res.value.expression.value == statistics.mean(Fraction(v) for v in signed)

        med_res = solver.solve(f"median({lit_signed})")
        assert isinstance(med_res, ExactResult)
        assert isinstance(med_res.value, ScalarValue)
        assert isinstance(med_res.value.expression, Number)
        assert med_res.value.expression.value == statistics.median(Fraction(v) for v in signed)


def test_sequence_generalization_matrix_and_oracle() -> None:
    """Verify arithmetic, geometric, linear recurrences, non-closed-form, and bounds."""
    assert _rows_result_text(("a(n) = 3*n - 2", "a(100)")) == "298"
    assert _rows_result_text(("a(n) = 2*3^n", "a(4)")) == "162"
    assert _rows_result_text(("a(1) = 1", "a(n) = 2*a(n - 1) + 1", "a(n)")) == "2 ^ n - 1"

    # Non-linear recurrence with no closed form returns UnsolvedResult(no_closed_form) honestly
    no_cf = solve_rows(["a(1) = 1", "a(n) = a(n - 1)^2 + 1", "a(n)"])
    assert isinstance(no_cf, UnsolvedResult)
    assert no_cf.reason_code == ReasonCode.NO_CLOSED_FORM

    # Out-of-range or non-positive-integer index when sequence starts at n=1
    bad_idx = solve_rows(["a(1) = 1", "a(n) = 2*a(n - 1) + 1", "a(0)"])
    assert isinstance(bad_idx, UnsolvedResult)
    assert bad_idx.reason_code == ReasonCode.INVALID_INPUT

    # Property oracle: check closed-form recurrence formulas at random indices vs direct iteration
    rng = random.Random(_SEED_SEQ)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    converter = SympyConverter()
    for _ in range(10):
        c = rng.randint(2, 4)
        b = rng.randint(-3, 5)
        a1 = rng.randint(1, 5)
        closed_res = solve_rows([f"a(1) = {a1}", f"a(n) = {c}*a(n - 1) + ({b})", "a(n)"])
        assert isinstance(closed_res, ExactResult)
        assert isinstance(closed_res.value, ScalarValue)
        sym_formula = converter.to_sympy(closed_res.value.expression)
        n_sym = next(iter(sym_formula.free_symbols))
        terms = {1: Fraction(a1)}
        for k in range(2, 11):
            terms[k] = c * terms[k - 1] + b
        for k in (1, 2, 5, 8, 10):
            assert sym_formula.subs(n_sym, k) == terms[k]

    # Over-cap recurrence concrete term -> limit_exceeded
    over_cap = solve_rows(["a(1) = 1", "a(n) = a(n - 1)^2 + 1", "a(10001)"])
    assert isinstance(over_cap, UnsolvedResult)
    assert over_cap.reason_code == ReasonCode.LIMIT_EXCEEDED

    # Nonlinear concrete iteration beyond 1st step and degree-mode function definitions
    nonlin_4 = solve_rows(["w(1) = 2", "w(n) = w(n - 1)^2 - 1", "w(4)"])
    assert isinstance(nonlin_4, ExactResult)
    assert isinstance(nonlin_4.value, ScalarValue)
    assert isinstance(nonlin_4.value.expression, Number)
    expected_w4 = 63
    assert nonlin_4.value.expression.value == expected_w4

    deg_res = solve_rows(
        ["f(theta) = 2*sin(theta)", "f(30)"],
        options=stepsolver.SolveOptions(angle_mode="deg"),
    )
    assert isinstance(deg_res, ExactResult)
    assert isinstance(deg_res.value, ScalarValue)
    assert isinstance(deg_res.value.expression, Number)
    assert deg_res.value.expression.value == 1


def test_prompt_b_capabilities_flags() -> None:
    """Verify all 41 capability flags are True after Prompt B."""
    caps = stepsolver.capabilities()
    features = cast("dict[str, bool]", caps["features"])
    assert features["function_def"] is True
    assert features["list"] is True
    assert features["sequence"] is True
    assert all(features.values())
