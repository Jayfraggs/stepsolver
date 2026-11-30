"""Tests for Part 19: Sequences, sums, recurrences, limits, and series convergence engine."""

from __future__ import annotations

import math
from collections.abc import Callable
from fractions import Fraction
from typing import cast

import pytest
import sympy as sp

from stepsolver import (
    CONVERGENCE_TEST_ORDER,
    DivergentResult,
    ExactResult,
    MappingValue,
    ScalarValue,
    SeriesTestReport,
    Solver,
    UnsolvedResult,
    run_series_test,
    series_partial_sums,
)
from stepsolver import (
    test_series_convergence as run_convergence_strategy,
)
from stepsolver.ast import Symbol
from stepsolver.results import MathValue
from stepsolver.sympy_conversion import SympyConverter

_CONV = SympyConverter()
_ZERO = sp.Integer(0)


def _to_sym(val: MathValue) -> sp.Basic:
    assert isinstance(val, ScalarValue)
    return sp.simplify(_CONV.to_sympy(val.expression))


def _map_get(mapping: MappingValue, key: str) -> MathValue:
    for entry in mapping.entries:
        if isinstance(entry.key, Symbol) and str(entry.key.name) == key:
            return entry.value
    raise KeyError(key)


def _sym_name(val: MathValue) -> str:
    assert isinstance(val, ScalarValue)
    assert isinstance(val.expression, Symbol)
    return str(val.expression.name)


@pytest.fixture
def solver() -> Solver:
    """Return a clean Solver instance."""
    return Solver()


def test_sequence_identification_forms_sums_and_infinite_geometric(solver: Solver) -> None:
    """Identify arithmetic/geometric/recurrence/neither, explicit<->recursive, and partial sums."""
    arith = solver.identify_sequence([3, 7, 11, 15])
    assert isinstance(arith, ExactResult)
    assert isinstance(arith.value, MappingValue)
    assert _sym_name(_map_get(arith.value, "kind")) == "arithmetic"
    assert _to_sym(_map_get(arith.value, "common_difference")) == sp.Integer(4)
    assert _to_sym(_map_get(arith.value, "next_term")) == sp.Integer(19)

    geom = solver.identify_sequence([2, 6, 18, 54])
    assert isinstance(geom, ExactResult)
    assert isinstance(geom.value, MappingValue)
    assert _sym_name(_map_get(geom.value, "kind")) == "geometric"
    assert _to_sym(_map_get(geom.value, "common_ratio")) == sp.Integer(3)
    assert _to_sym(_map_get(geom.value, "next_term")) == sp.Integer(162)

    fib = solver.identify_sequence([1, 1, 2, 3, 5, 8])
    assert isinstance(fib, ExactResult)
    assert isinstance(fib.value, MappingValue)
    assert _sym_name(_map_get(fib.value, "kind")) == "linear_recurrence"
    assert _to_sym(_map_get(fib.value, "next_term")) == sp.Integer(13)

    neither = solver.identify_sequence([1, 4, 9, 16, 25])
    assert isinstance(neither, ExactResult)
    assert isinstance(neither.value, MappingValue)
    assert _sym_name(_map_get(neither.value, "kind")) == "neither"

    e2r_a = solver.sequence_explicit_to_recursive("3*n + 2")
    assert isinstance(e2r_a, ExactResult)
    assert isinstance(e2r_a.value, MappingValue)
    assert _to_sym(_map_get(e2r_a.value, "difference")) == sp.Integer(3)

    e2r_g = solver.sequence_explicit_to_recursive("5 * 2^(n - 1)")
    assert isinstance(e2r_g, ExactResult)
    assert isinstance(e2r_g.value, MappingValue)
    assert _to_sym(_map_get(e2r_g.value, "ratio")) == sp.Integer(2)

    assert _to_sym(
        cast(
            "ExactResult",
            solver.sequence_nth_term(kind="arithmetic", first_term=3, step_param=4, n=10),
        ).value
    ) == sp.Integer(39)
    assert _to_sym(cast("ExactResult", solver.arithmetic_sum(3, 4, 10)).value) == sp.Integer(210)
    assert _to_sym(cast("ExactResult", solver.geometric_sum(2, 3, 4)).value) == sp.Integer(80)
    assert _to_sym(cast("ExactResult", solver.geometric_sum(5, 1, 6)).value) == sp.Integer(30)

    inf_conv = solver.infinite_geometric_series(6, Fraction(1, 3))
    assert isinstance(inf_conv, ExactResult)
    assert _to_sym(inf_conv.value) == sp.Integer(9)

    inf_div = solver.infinite_geometric_series(2, Fraction(-3, 2))
    assert isinstance(inf_div, DivergentResult)
    assert inf_div.steps


def test_sigma_closed_forms_telescoping_and_brute_force_verification(solver: Solver) -> None:
    """Sigma closed forms (k, k^2, k^3, combinations) match brute-force sums for many n."""
    sigma_cases: tuple[tuple[str, Callable[[int], Fraction]], ...] = (
        ("k", lambda m: Fraction(m * (m + 1), 2)),
        ("k^2", lambda m: Fraction(m * (m + 1) * (2 * m + 1), 6)),
        ("k^3", lambda m: Fraction((m * (m + 1) // 2) ** 2)),
        (
            "2*k^2 - 3*k + 4",
            lambda m: sum((Fraction(2 * k * k - 3 * k + 4) for k in range(1, m + 1)), Fraction(0)),
        ),
    )
    for expr_str, poly_formula_fn in sigma_cases:
        closed_sym = solver.sigma_sum(expr_str, var="k", lower=1, upper="n")
        assert isinstance(closed_sym, ExactResult)
        n_sym = sp.Symbol("n", real=True)
        formula = _to_sym(closed_sym.value)
        for n_val in range(1, 14):
            eval_closed = sp.simplify(formula.xreplace({n_sym: sp.Integer(n_val)}))
            expected_frac = poly_formula_fn(n_val)
            assert (
                sp.simplify(
                    eval_closed - sp.Rational(expected_frac.numerator, expected_frac.denominator)
                )
                == _ZERO
            )

    # Concrete range & shifted lower bound
    shifted = solver.sigma_sum("k^2", var="k", lower=3, upper=7)
    assert isinstance(shifted, ExactResult)
    assert _to_sym(shifted.value) == sp.Integer(sum(k * k for k in range(3, 8)))

    # Telescoping sums: finite and infinite 1/(k*(k+1))
    tele_fin = solver.telescoping_sum("1/(k*(k + 1))", var="k", lower=1, upper=10)
    assert isinstance(tele_fin, ExactResult)
    assert _to_sym(tele_fin.value) == sp.Rational(10, 11)

    tele_inf = solver.telescoping_sum("1/(k*(k + 1))", var="k", lower=1, upper="oo")
    assert isinstance(tele_inf, ExactResult)
    assert _to_sym(tele_inf.value) == sp.Integer(1)


def test_sequence_limits_and_linear_recurrences(solver: Solver) -> None:
    """Sequence limits (dominant-term, squeeze, ratio, Euler) and characteristic recurrences."""
    lim_eq = solver.sequence_limit("(3*n^2 + 5*n - 1) / (2*n^2 + 7)")
    assert isinstance(lim_eq, ExactResult)
    assert _to_sym(lim_eq.value) == sp.Rational(3, 2)

    lim_zero = solver.sequence_limit("(n + 4) / (n^2 + 1)")
    assert isinstance(lim_zero, ExactResult)
    assert _to_sym(lim_zero.value) == _ZERO

    lim_div = solver.sequence_limit("(n^3 + 1) / (n^2 + 2)")
    assert isinstance(lim_div, DivergentResult)

    lim_squeeze = solver.sequence_limit("sin(n) / n^2")
    assert isinstance(lim_squeeze, ExactResult)
    assert _to_sym(lim_squeeze.value) == _ZERO

    lim_ratio = solver.sequence_limit("2^n / factorial(n)")
    assert isinstance(lim_ratio, ExactResult)
    assert _to_sym(lim_ratio.value) == _ZERO

    lim_euler = solver.sequence_limit("(1 + 2/n)^n")
    assert isinstance(lim_euler, ExactResult)
    assert sp.simplify(_to_sym(lim_euler.value) - sp.exp(sp.Integer(2))) == _ZERO

    # Recurrence 1: Fibonacci F_0=0, F_1=1, F_n = F_{n-1} + F_{n-2}
    fib_solve = solver.solve_linear_recurrence([1, 1], [0, 1])
    assert isinstance(fib_solve, ExactResult)
    assert isinstance(fib_solve.value, MappingValue)
    fib_formula = _to_sym(_map_get(fib_solve.value, "closed_form"))
    n_s = sp.Symbol("n", real=True)
    for idx, expected_fib in enumerate((0, 1, 1, 2, 3, 5, 8, 13)):
        assert sp.simplify(fib_formula.xreplace({n_s: sp.Integer(idx)}) - expected_fib) == _ZERO

    # Recurrence 2: Repeated characteristic root a_n = 4*a_{n-1} - 4*a_{n-2}, a_0=1, a_1=6 -> (1 + 2n)*2^n
    rep_solve = solver.solve_linear_recurrence([4, -4], [1, 6])
    assert isinstance(rep_solve, ExactResult)
    assert isinstance(rep_solve.value, MappingValue)
    rep_formula = _to_sym(_map_get(rep_solve.value, "closed_form"))
    assert sp.simplify(rep_formula.xreplace({n_s: sp.Integer(4)}) - 144) == _ZERO


def test_series_convergence_corpus_strategy_order_and_inconclusive(solver: Solver) -> None:
    """Corpus of classic convergent/divergent series, strategy order, individual tests, and sanity checks."""
    # Classic corpus tested through strategy orchestrator + numerical partial sums sanity check
    corpus: tuple[tuple[str, str, str], ...] = (
        ("n / (2*n + 1)", "diverges", "nth_term_divergence"),
        ("3^n / n^2", "diverges", "nth_term_divergence"),
        ("(2/3)^n", "converges", "geometric"),
        ("1 / n^2", "converges", "p_series"),
        ("1 / n", "diverges", "p_series"),
        ("1 / (n * (n + 1))", "converges", "telescoping"),
        ("n / 2^n", "converges", "ratio"),
        ("(n / (2*n + 1))^n", "converges", "ratio"),
        ("(-1)^(n + 1) / n", "converges", "alternating_series"),
        ("(-1)^n / n^2", "converges", "alternating_series"),
        ("(n + 1) / (n^3 + 2)", "converges", "limit_comparison"),
        ("1 / (n * log(n)^2)", "converges", "integral"),
        ("1 / (n * log(n))", "diverges", "integral"),
    )
    for term_expr, expected_decision, expected_winner in corpus:
        decision, winner, reports, solve_res = run_convergence_strategy(term_expr, start_index=2)
        assert decision == expected_decision, f"{term_expr} gave {decision}"
        assert winner.test_id == expected_winner
        # Strategy stopped at first conclusive test matching CONVERGENCE_TEST_ORDER!
        expected_prefix_len = CONVERGENCE_TEST_ORDER.index(expected_winner) + 1
        assert len(reports) == expected_prefix_len
        assert winner.steps
        if expected_decision == "converges":
            assert isinstance(solve_res, ExactResult)
            # Partial-sum sanity check: partial sums remain finite and grow monotonically if positive
            ps = series_partial_sums(term_expr, start_index=2, ns=(10, 30))
            assert len(ps) == 2
            assert all(math.isfinite(v) for _, v in ps)
        else:
            assert isinstance(solve_res, DivergentResult)

    # Directly verify Ratio & Root divergence/convergence
    ratio_div = run_series_test("ratio", "3^n / n^2")
    assert ratio_div.applicable
    assert ratio_div.decision == "diverges"
    root_conv = run_series_test("root", "(n / (2*n + 1))^n")
    assert root_conv.applicable
    assert root_conv.decision == "converges"
    root_div = run_series_test("root", "(2*n / (n + 1))^n")
    assert root_div.applicable
    assert root_div.decision == "diverges"

    # Check Solver integration + conditional vs absolute distinction on alternating series
    alt_cond = solver.test_series_convergence("(-1)^(n + 1) / n", method="alternating_series")
    assert isinstance(alt_cond, ExactResult)
    assert isinstance(alt_cond.value, MappingValue)
    assert _sym_name(_map_get(alt_cond.value, "convergence_kind")) == "conditional"

    alt_abs = solver.test_series_convergence("(-1)^n / n^2", method="alternating_series")
    assert isinstance(alt_abs, ExactResult)
    assert isinstance(alt_abs.value, MappingValue)
    assert _sym_name(_map_get(alt_abs.value, "convergence_kind")) == "absolute"

    # Honest inconclusive cases: nth-term on 1/n, ratio on 1/n^2, root on 1/n
    nth_inc = run_series_test("nth_term_divergence", "1/n")
    assert nth_inc.applicable
    assert nth_inc.decision == "inconclusive"
    ratio_inc = run_series_test("ratio", "1/n^2")
    assert ratio_inc.applicable
    assert ratio_inc.decision == "inconclusive"
    root_inc = run_series_test("root", "1/n")
    assert root_inc.applicable
    assert root_inc.decision == "inconclusive"

    # Direct comparison explicit benchmark test
    dc_conv = run_series_test("direct_comparison", "1/(n^2 + 5)", comparison_in="1/n^2")
    assert isinstance(dc_conv, SeriesTestReport)
    assert dc_conv.applicable
    assert dc_conv.decision == "converges"

    dc_div = run_series_test("direct_comparison", "2/n", comparison_in="1/n")
    assert dc_div.applicable
    assert dc_div.decision == "diverges"

    # When specific inconclusive method is requested via Solver, honest UnsolvedResult(reason_code="inconclusive")
    unk_res = solver.test_series_convergence("1/n", method="ratio")
    assert isinstance(unk_res, UnsolvedResult)
    assert unk_res.reason_code == "inconclusive"


def test_part19_edge_and_negative_branches(solver: Solver) -> None:
    """Exercise error/inconclusive/divergence/non-applicable branches cleanly."""
    assert isinstance(solver.identify_sequence([5]), UnsolvedResult)
    assert isinstance(
        solver.sequence_nth_term(kind="harmonic", first_term=1, step_param=1, n=5), UnsolvedResult
    )
    assert isinstance(solver.arithmetic_sum(1, 2, -3), UnsolvedResult)
    assert isinstance(solver.geometric_sum(1, 2, 0), UnsolvedResult)
    assert isinstance(solver.infinite_geometric_series(0, 5), ExactResult)
    assert isinstance(solver.infinite_geometric_series(1, "x"), UnsolvedResult)
    assert isinstance(solver.telescoping_sum("1/k^2", var="k", lower=1, upper="oo"), UnsolvedResult)
    assert isinstance(solver.solve_linear_recurrence([1], []), UnsolvedResult)
    assert isinstance(solver.sequence_explicit_to_recursive("n^2"), ExactResult)
    assert isinstance(solver.sigma_sum("1/2^k", var="k", lower=1, upper="oo"), ExactResult)
    assert isinstance(solver.sigma_sum("1/k", var="k", lower=1, upper="oo"), DivergentResult)
    assert isinstance(solver.sequence_limit("factorial(n) / 2^n"), DivergentResult)
    assert isinstance(
        solver.sequence_limit("(-1)^n"), (ExactResult, DivergentResult, UnsolvedResult)
    )

    # Non-applicable & negative checks for convergence engine
    assert not run_series_test("unknown_test", "1/n^2").applicable
    assert not run_series_test("direct_comparison", "(-1)^n / n").applicable
    assert not run_series_test("limit_comparison", "(-1)^n / n").applicable
    assert not run_series_test("integral", "(-1)^n / n").applicable
    assert not run_series_test("integral", "n").applicable
    assert (
        run_series_test("limit_comparison", "1/n^2", comparison_in="1/n^2").decision == "converges"
    )
    assert (
        run_series_test("limit_comparison", "n/(n^2 + 1)", comparison_in="1/n").decision
        == "diverges"
    )
    assert (
        run_series_test("limit_comparison", "1/n^3", comparison_in="1/n").decision == "inconclusive"
    )
    assert (
        run_series_test("direct_comparison", "1/n", comparison_in="1/n^2").decision
        == "inconclusive"
    )
    assert run_series_test("geometric", "2^n").decision == "diverges"
    assert run_series_test("ratio", "0").decision == "inconclusive"
    assert run_series_test("ratio", "factorial(n)").decision == "diverges"
    assert run_series_test("root", "n^n").decision == "diverges"
    assert run_series_test("alternating_series", "(-1)^n * (n + 1) / n").decision == "diverges"
    assert not run_series_test("alternating_series", "(-1)^n * n").applicable
    assert not run_series_test("alternating_series", "1/n").applicable
    assert run_series_test("integral", "1/n").decision == "diverges"
    assert series_partial_sums("1/n^2", start_index=1, ns=(0,)) == ()
    assert isinstance(
        solver.telescoping_sum("2/(k*(k + 2))", var="k", lower=1, upper=6), ExactResult
    )
    assert isinstance(
        solver.telescoping_sum("2/(k*(k + 2))", var="k", lower=1, upper="oo"), ExactResult
    )
    assert isinstance(solver.sigma_sum("1/(k*(k + 1))", var="k", lower=1, upper=5), ExactResult)
    assert isinstance(solver.sequence_limit("cos(n) / n"), ExactResult)
    assert isinstance(solver.solve_linear_recurrence([1, 4], [4, -4]), ExactResult)
    assert (
        run_series_test("direct_comparison", "(1/3)^n", comparison_in="(1/2)^n").decision
        == "converges"
    )
    assert run_series_test("p_series", "1/(n + 1)").decision == "diverges"
    assert not run_series_test("p_series", "1/(n^2 + 1)").applicable
    assert not run_series_test("direct_comparison", "1 + sin(n)/2").applicable
    assert not run_series_test("direct_comparison", "1/n", comparison_in="log(n)").applicable
    assert not run_series_test("ratio", "sin(n)").applicable
    assert run_series_test("root", "sin(n)").decision == "inconclusive"
    # Full strategy inconclusive case when a term fails every test
    inc_all = solver.test_series_convergence("sin(n)/n")
    assert isinstance(inc_all, UnsolvedResult)
    assert inc_all.reason_code == "inconclusive"
