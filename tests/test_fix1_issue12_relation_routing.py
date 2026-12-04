"""Fix Prompt 1 - Issue 12 tests: solve(<inequality>) & relation routing (test-first)."""

from __future__ import annotations

import math
import random
from contextlib import suppress

import mpmath as mp
import pytest
import sympy as sp

from stepsolver import (
    ExactResult,
    NoSolutionValue,
    ReasonCode,
    ScalarValue,
    Solver,
    UniversalSolutionValue,
    UnsolvedResult,
    format_ascii,
)
from stepsolver.errors import BackendError
from stepsolver.sympy_conversion import SympyConverter

_SEED = 20261207
_TOL = 1e-12


def _eval_truth_table_at(
    sol_res: ExactResult,
    var_name: str,
    x_val: float,
) -> bool:
    """Independent oracle checking whether x_val belongs to ExactResult's solution set."""
    if isinstance(sol_res.value, NoSolutionValue):
        return False
    if isinstance(sol_res.value, UniversalSolutionValue):
        for excl in sol_res.value.exclusions:
            excl_sym = SympyConverter().to_sympy(excl)
            if abs(complex(str(excl_sym.evalf())).real - x_val) < _TOL:
                return False
        return True
    assert isinstance(sol_res.value, ScalarValue)
    # Use raw SymPy / formatted expression text evaluated on x_val
    ascii_text = format_ascii(sol_res).split("Result:")[-1].strip()
    x_sym = sp.Symbol(var_name, real=True)
    # Check using SymPy parsing on formatted text or converter
    with suppress(BackendError, TypeError, ValueError, AttributeError, sp.SympifyError):
        sym_obj = SympyConverter().to_sympy(sol_res.value.expression)
        if not sym_obj.has(
            sp.Function("Ne"), sp.Function("Eq"), sp.Function("And"), sp.Function("Or")
        ):
            substituted = sym_obj.subs(x_sym, sp.nsimplify(x_val))
            return bool(substituted == sp.true or sp.simplify(substituted) == sp.true)
    # Handle SymPy And/Or/Ne/Eq expressions converted to AST/text
    parsed = sp.sympify(
        ascii_text.replace("^", "**"),
        locals={var_name: x_sym, "oo": sp.oo, "Eq": sp.Eq, "Ne": sp.Ne},
    )
    return bool(parsed.subs(x_sym, sp.nsimplify(x_val)) == sp.true)


@pytest.mark.parametrize(
    ("query", "true_pt", "false_pt"),
    [
        ("solve(x^2 - 4 > 0, x)", 3.0, 0.0),
        ("solve(x^2 + 1 > 0, x)", 0.0, None),
        ("solve((x^2 - 4)/(x + 1) >= 0, x)", 2.0, -3.0),
    ],
)
def test_reproduce_solve_inequalities_succeed_with_human_steps(
    query: str,
    true_pt: float,
    false_pt: float | None,
) -> None:
    """Issue 12 reproduce: solve(inequality, x) returns ExactResult with classroom steps."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult)
    assert len(res.steps) >= 1
    assert all(s.rule != "Compute exact result" for s in res.steps)
    assert _eval_truth_table_at(res, "x", true_pt)
    if false_pt is not None:
        assert not _eval_truth_table_at(res, "x", false_pt)


def _eval_rel_in_real_domain(sym_rel: sp.Rel, x_sym: sp.Symbol, pt_rat: sp.Basic) -> bool | None:
    """Return substituted relation truth value if both sides stay finite real, else None."""
    try:
        with mp.workdps(50):
            lhs_c = complex(str(sym_rel.lhs.subs(x_sym, pt_rat).evalf()))
            rhs_c = complex(str(sym_rel.rhs.subs(x_sym, pt_rat).evalf()))
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    if not (
        math.isfinite(lhs_c.real)
        and math.isfinite(rhs_c.real)
        and abs(lhs_c.imag) < _TOL
        and abs(rhs_c.imag) < _TOL
    ):
        return None
    return bool(sym_rel.subs(x_sym, pt_rat) == sp.true)


@pytest.mark.parametrize(
    ("ineq", "probe_points"),
    [
        ("2*x - 6 < 0", [-5.0, 0.0, 2.9, 3.0, 3.1, 10.0]),
        ("-3*x + 9 >= 0", [-4.0, 0.0, 3.0, 3.1, 8.0]),
        ("5*x + 2 <= 12", [-2.0, 2.0, 2.1]),
        ("x^2 - 9 <= 0", [-4.0, -3.0, 0.0, 3.0, 4.0]),
        ("x^2 + 5 < 0", [-3.0, 0.0, 3.0]),
        ("x^3 - x > 0", [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0]),
        ("(x - 1)/(x + 3) <= 0", [-4.0, -2.5, 0.0, 1.0, 2.0]),
        ("1/x > 2", [-1.0, 0.25, 0.5, 1.0]),
        ("abs(x - 1) < 2", [-2.0, -1.0, 0.0, 2.5, 3.0, 4.0]),
        ("abs(2*x + 1) >= 5", [-4.0, -3.0, -1.0, 1.0, 2.0, 3.0]),
        ("sqrt(x - 1) < 2", [0.0, 1.0, 2.0, 4.9, 5.0, 6.0]),
        ("exp(x) > 1", [-2.0, 0.0, 0.1, 3.0]),
        ("log(x) > 0", [0.25, 1.0, 1.5, 4.0]),
    ],
)
def test_solve_vs_solve_inequality_parity_and_truth_table(
    ineq: str,
    probe_points: list[float],
) -> None:
    """solve(rel, x) returns exact solution set matching independent truth evaluation."""
    res = Solver().solve(f"solve({ineq}, x)")
    assert isinstance(res, ExactResult)
    assert len(res.steps) >= 1

    # Compare against solve_inequality if no irrational/transcendental difference
    ineq_res = Solver().solve(f"solve_inequality({ineq}, x)")
    if isinstance(ineq_res, ExactResult):
        assert type(res.value) is type(ineq_res.value)

    # Verify independent point membership on dense probe grid
    x_sym = sp.Symbol("x", real=True)
    converter = SympyConverter()
    expr_ast = Solver().solve(f"solve({ineq}, x)").query.arguments[0]
    sym_rel = converter.to_sympy(expr_ast)
    for pt in probe_points:
        if sym_rel is sp.true:
            assert _eval_truth_table_at(res, "x", pt)
            continue
        if sym_rel is sp.false:
            assert not _eval_truth_table_at(res, "x", pt)
            continue
        assert isinstance(sym_rel, sp.Rel)
        expected_bool = _eval_rel_in_real_domain(sym_rel, x_sym, sp.Rational(str(pt)))
        if expected_bool is None:
            assert not _eval_truth_table_at(res, "x", pt)
        else:
            assert _eval_truth_table_at(res, "x", pt) == expected_bool


def test_identical_and_not_equal_relations_follow_resolution_a2() -> None:
    """Resolution A2 + != relation support."""
    le_self = Solver().solve("solve(x <= x, x)")
    assert isinstance(le_self, ExactResult)
    assert isinstance(le_self.value, UniversalSolutionValue)
    assert "all real numbers" in format_ascii(le_self).lower()

    ge_self = Solver().solve("solve(x >= x, x)")
    assert isinstance(ge_self, ExactResult)
    assert isinstance(ge_self.value, UniversalSolutionValue)

    lt_self = Solver().solve("solve(x < x, x)")
    assert isinstance(lt_self, ExactResult)
    assert isinstance(lt_self.value, NoSolutionValue)

    ne_self = Solver().solve("solve(x != x, x)")
    assert isinstance(ne_self, ExactResult)
    assert isinstance(ne_self.value, NoSolutionValue)
    assert "no solution" in format_ascii(ne_self).lower()

    ne_lin = Solver().solve("solve(x - 3 != 0, x)")
    assert isinstance(ne_lin, ExactResult)
    assert not _eval_truth_table_at(ne_lin, "x", 3.0)
    assert _eval_truth_table_at(ne_lin, "x", 2.0)
    assert _eval_truth_table_at(ne_lin, "x", 4.0)

    ne_quad = Solver().solve("solve(x^2 - 4 != 0, x)")
    assert isinstance(ne_quad, ExactResult)
    assert not _eval_truth_table_at(ne_quad, "x", -2.0)
    assert not _eval_truth_table_at(ne_quad, "x", 2.0)
    assert _eval_truth_table_at(ne_quad, "x", 0.0)

    ne_univ = Solver().solve("solve(x^2 + 1 != 0, x)")
    assert isinstance(ne_univ, ExactResult)
    assert isinstance(ne_univ.value, UniversalSolutionValue)


@pytest.mark.parametrize(
    ("query", "true_pts", "false_pts"),
    [
        ("solve(1 < x < 5, x)", [1.5, 3.0, 4.9], [0.0, 1.0, 5.0, 6.0]),
        ("solve(-2 <= 2*x + 4 <= 10, x)", [-3.0, 0.0, 3.0], [-3.5, 3.5]),
        ("solve(0 < x^2 - 1 <= 3, x)", [-2.0, -1.5, 1.5, 2.0], [-2.5, -1.0, 0.0, 1.0, 2.5]),
        ("solve(5 < x < 2, x)", [], [-1.0, 3.0, 6.0]),
        ("solve(1 < x <= 1, x)", [], [0.0, 1.0, 2.0]),
    ],
)
def test_chained_inequalities_solve_cleanly(
    query: str,
    true_pts: list[float],
    false_pts: list[float],
) -> None:
    """Chained inequalities (e.g. a < x <= b) solve cleanly and accurately."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult)
    assert len(res.steps) >= 1
    for pt in true_pts:
        assert _eval_truth_table_at(res, "x", pt)
    for pt in false_pts:
        assert not _eval_truth_table_at(res, "x", pt)


def test_multi_variable_mixed_relation_system_refused_honestly() -> None:
    """Multi-variable mixed relation systems return UnsolvedResult(unsupported_operation)."""
    res = Solver().solve("solve([x < 1, y = 2], [x, y])")
    assert isinstance(res, UnsolvedResult)
    assert res.reason_code == ReasonCode.UNSUPPORTED_OPERATION


def test_seeded_random_inequality_sign_chart_oracle() -> None:
    """Random polynomial inequalities match dense truth-table scan across [-6, 6]."""
    rng = random.Random(_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    grid = [i / 2.0 for i in range(-12, 13) if i not in {-6, -4, -2, 0, 2, 4, 6}]
    for _ in range(30):
        r1 = rng.choice([-3, -2, -1, 1, 2, 3])
        r2 = rng.choice([-3, -2, -1, 1, 2, 3])
        lead = rng.choice([-2, -1, 1, 2])
        op = rng.choice(["<", "<=", ">", ">="])
        lhs = f"({lead})*(x - ({r1}))*(x - ({r2}))"
        res = Solver().solve(f"solve({lhs} {op} 0, x)")
        assert isinstance(res, ExactResult)
        for pt in grid:
            val = lead * (pt - r1) * (pt - r2)
            expected = (
                val < 0
                if op == "<"
                else val <= 0
                if op == "<="
                else val > 0
                if op == ">"
                else val >= 0
            )
            assert _eval_truth_table_at(res, "x", pt) == expected


_ISSUE12_HELD_OUT_PROBES: list[tuple[str, type]] = [
    ("solve(3*x - 12 > 0, x)", ExactResult),
    ("solve(-2*x + 8 <= 0, x)", ExactResult),
    ("solve(x^2 - 16 < 0, x)", ExactResult),
    ("solve(x^2 + 2 >= 0, x)", ExactResult),
    ("solve(x^2 + 2 < 0, x)", ExactResult),
    ("solve((x - 2)/(x + 1) > 0, x)", ExactResult),
    ("solve((x + 3)/(x - 4) <= 0, x)", ExactResult),
    ("solve(abs(x + 2) <= 3, x)", ExactResult),
    ("solve(abs(3*x - 6) > 9, x)", ExactResult),
    ("solve(2 < 3*x - 1 <= 11, x)", ExactResult),
    ("solve(-1 <= x/2 < 4, x)", ExactResult),
    ("solve(10 < x < 3, x)", ExactResult),
    ("solve(x + 5 != 0, x)", ExactResult),
    ("solve(x^2 - 9 != 0, x)", ExactResult),
    ("solve(x^2 + 4 != 0, x)", ExactResult),
    ("solve(x > x, x)", ExactResult),
    ("solve(x >= x, x)", ExactResult),
    ("solve([x > 0, x < 4], x)", ExactResult),
    ("solve([x >= 2, y <= 1], [x, y])", UnsolvedResult),
    ("solve(x + 1 != y, [x, y])", UnsolvedResult),
]


@pytest.mark.parametrize(("query", "expected_cls"), _ISSUE12_HELD_OUT_PROBES)
def test_issue12_held_out_probes(query: str, expected_cls: type) -> None:
    """20 held-out relation routing probes written before implementation."""
    res = Solver().solve(query)
    assert isinstance(res, expected_cls)
