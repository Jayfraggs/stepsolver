"""Tests for Part 23: Descriptive statistics, correlation/regression, probability, distributions, and z/t inference."""

from __future__ import annotations

import math
import random
import statistics
from fractions import Fraction
from typing import cast

import pytest
import sympy as sp

from stepsolver import (
    ExactResult,
    MappingValue,
    ScalarValue,
    SequenceValue,
    Solver,
    UnsolvedResult,
)
from stepsolver.ast import ApproximateNumber, Symbol
from stepsolver.results import MathValue
from stepsolver.sympy_conversion import SympyConverter

_CONV = SympyConverter()
_ZERO = sp.Integer(0)


def _to_sym(val: MathValue) -> sp.Basic:
    assert isinstance(val, ScalarValue)
    return _CONV.to_sympy(val.expression).xreplace(
        {sp.Symbol("E", real=True): sp.E, sp.Symbol("E"): sp.E}
    )


def _to_float(val: MathValue) -> float:
    assert isinstance(val, ScalarValue)
    if isinstance(val.expression, ApproximateNumber):
        return float(val.expression.text)
    return float(complex(cast("complex", sp.N(_to_sym(val), 20))).real)


def _map_get(mv: MappingValue, key: str) -> MathValue:
    for entry in mv.entries:
        if isinstance(entry.key, Symbol) and entry.key.name == key:
            return entry.value
    raise KeyError(key)


@pytest.fixture
def solver() -> Solver:
    """Create a fresh Solver instance for Part 23 tests."""
    return Solver()


def test_descriptive_stats_vs_python_statistics_and_edge_cases(solver: Solver) -> None:
    """Compare descriptive stats against statistics/fractions oracles on seeded, even/odd, ties, all-equal, and n=1 data."""
    rng = random.Random(2323)
    for size in (7, 8):
        raw = [rng.randint(-10, 20) for _ in range(size)]
        res_sample = solver.descriptive_stats(raw, sample=True, quartile_method="exclusive")
        res_pop = solver.descriptive_stats(
            raw, sample=False, quartile_method="inclusive", percentile=40.0
        )
        assert isinstance(res_sample, ExactResult)
        assert isinstance(res_sample.value, MappingValue)
        assert isinstance(res_pop, ExactResult)
        assert isinstance(res_pop.value, MappingValue)
        assert math.isclose(
            _to_float(_map_get(res_sample.value, "mean")), statistics.mean(raw), rel_tol=1e-12
        )
        assert math.isclose(
            _to_float(_map_get(res_sample.value, "median")), statistics.median(raw), rel_tol=1e-12
        )
        assert math.isclose(
            _to_float(_map_get(res_sample.value, "variance")),
            statistics.variance(raw),
            rel_tol=1e-12,
        )
        assert math.isclose(
            _to_float(_map_get(res_sample.value, "std_dev")), statistics.stdev(raw), rel_tol=1e-12
        )
        assert math.isclose(
            _to_float(_map_get(res_pop.value, "variance")), statistics.pvariance(raw), rel_tol=1e-12
        )
        assert math.isclose(
            _to_float(_map_get(res_pop.value, "std_dev")), statistics.pstdev(raw), rel_tol=1e-12
        )

    # Known outlier + five-number summary + multimodal ties + weighted mean + z-scores + bins + box plot
    data_out = [1, 2, 2, 3, 4, 4, 5, 25]
    out_res = solver.descriptive_stats(
        data_out,
        sample=True,
        quartile_method="exclusive",
        weights=[1, 1, 1, 1, 1, 1, 1, 3],
        bins=4,
    )
    assert isinstance(out_res, ExactResult)
    assert isinstance(out_res.value, MappingValue)
    assert _to_sym(_map_get(out_res.value, "q1")) == sp.Integer(2)
    assert _to_sym(_map_get(out_res.value, "q3")) == sp.Rational(9, 2)
    assert _to_sym(_map_get(out_res.value, "iqr")) == sp.Rational(5, 2)
    outliers_seq = _map_get(out_res.value, "outliers")
    assert isinstance(outliers_seq, SequenceValue)
    assert [_to_sym(x) for x in outliers_seq.items] == [sp.Integer(25)]
    modes_seq = _map_get(out_res.value, "modes")
    assert isinstance(modes_seq, SequenceValue)
    assert {_to_sym(m) for m in modes_seq.items} == {sp.Integer(2), sp.Integer(4)}
    assert isinstance(_map_get(out_res.value, "weighted_mean"), ScalarValue)
    assert isinstance(_map_get(out_res.value, "z_scores"), SequenceValue)
    assert isinstance(_map_get(out_res.value, "box_plot"), MappingValue)
    assert isinstance(_map_get(out_res.value, "histogram_bins"), SequenceValue)

    # Edge cases: all-equal (no z_scores division by zero), n=1 population vs n=1 sample (undefined!)
    all_eq = solver.descriptive_stats([5, 5, 5], sample=False)
    assert isinstance(all_eq, ExactResult)
    assert isinstance(all_eq.value, MappingValue)
    assert _to_sym(_map_get(all_eq.value, "variance")) == _ZERO

    n1_pop = solver.descriptive_stats([7], sample=False)
    assert isinstance(n1_pop, ExactResult)
    assert isinstance(n1_pop.value, MappingValue)
    assert _to_sym(_map_get(n1_pop.value, "mean")) == sp.Integer(7)

    n1_sample = solver.descriptive_stats([7], sample=True)
    assert isinstance(n1_sample, UnsolvedResult)
    assert n1_sample.reason_code == "undefined"

    empty = solver.descriptive_stats([])
    assert isinstance(empty, UnsolvedResult)
    assert empty.reason_code == "undefined"


def test_regression_correlation_probability_distributions_and_inference(solver: Solver) -> None:
    """Verify OLS regression, Pearson r, probability/Bayes, distributions, and z/t confidence intervals."""
    # Exact linear data y = 2x + 1 -> slope=2, intercept=1, r=1
    reg = solver.regression_correlation([1, 2, 3, 4], [3, 5, 7, 9])
    assert isinstance(reg, ExactResult)
    assert isinstance(reg.value, MappingValue)
    assert _to_sym(_map_get(reg.value, "slope")) == sp.Integer(2)
    assert _to_sym(_map_get(reg.value, "intercept")) == sp.Integer(1)
    assert _to_sym(_map_get(reg.value, "correlation")) == sp.Integer(1)

    # Counting reuse (Part 09) + probability rules + Bayes textbook medical-test example
    assert solver.combinations(6, 2) == 15
    assert solver.permutations(5, 2) == 20

    assert _to_sym(
        cast_exact(solver.probability("basic", favorable=3, total=12)).value
    ) == sp.Rational(1, 4)
    assert _to_sym(
        cast_exact(solver.probability("complement", p_a=Fraction(3, 10))).value
    ) == sp.Rational(7, 10)
    assert _to_sym(
        cast_exact(solver.probability("union", p_a=0.5, p_b=0.4, p_a_and_b=0.2)).value
    ) == sp.Rational(7, 10)
    assert _to_sym(
        cast_exact(
            solver.probability("conditional", p_a_and_b=Fraction(1, 6), p_b=Fraction(1, 2))
        ).value
    ) == sp.Rational(1, 3)

    indep = cast_exact(solver.probability("independence", p_a=0.5, p_b=0.4, p_a_and_b=0.2))
    assert isinstance(indep.value, MappingValue)
    ind_flag = _map_get(indep.value, "independent")
    assert isinstance(ind_flag, ScalarValue)
    assert isinstance(ind_flag.expression, Symbol)
    assert ind_flag.expression.name == "true"

    # Bayes: disease prior [0.01, 0.99], sensitivity 0.99, false positive 0.05 -> 99 / 5049 = 1 / 51
    bayes = cast_exact(
        solver.probability(
            "bayes",
            priors=[Fraction(1, 100), Fraction(99, 100)],
            likelihoods=[Fraction(99, 100), Fraction(5, 100)],
            target_index=0,
        )
    )
    assert _to_sym(bayes.value) == sp.Rational(99, 99 + 99 * 5)

    # Discrete RV moments: fair die -> E[X] = 7/2, Var(X) = 35/12
    die = solver.discrete_distribution([1, 2, 3, 4, 5, 6], [Fraction(1, 6)] * 6)
    assert isinstance(die, ExactResult)
    assert isinstance(die.value, MappingValue)
    assert _to_sym(_map_get(die.value, "expected_value")) == sp.Rational(7, 2)
    assert _to_sym(_map_get(die.value, "variance")) == sp.Rational(35, 12)

    # Named distributions: Binomial, Geometric, Poisson, Normal (PDF + erf CDF)
    b_pmf = cast_exact(solver.distribution("binomial", kind="pmf", n=4, x_val=2, p=Fraction(1, 2)))
    assert _to_sym(b_pmf.value) == sp.Rational(3, 8)
    assert _to_sym(
        cast_exact(
            solver.distribution("binomial", kind="cdf", n=3, x_val=1, p=Fraction(1, 2))
        ).value
    ) == sp.Rational(1, 2)
    assert _to_sym(
        cast_exact(solver.distribution("geometric", kind="pmf", x_val=3, p=Fraction(1, 2))).value
    ) == sp.Rational(1, 8)
    assert _to_sym(
        cast_exact(solver.distribution("geometric", kind="cdf", x_val=2, p=Fraction(1, 2))).value
    ) == sp.Rational(3, 4)
    assert (
        sp.simplify(
            _to_sym(cast_exact(solver.distribution("poisson", kind="pmf", x_val=2, lam=3)).value)
            - sp.Rational(9, 2) * sp.exp(sp.Integer(-3))
        )
        == _ZERO
    )
    assert (
        _to_float(cast_exact(solver.distribution("poisson", kind="cdf", x_val=1, lam=2)).value)
        > 0.4
    )
    assert (
        _to_float(
            cast_exact(solver.distribution("normal", kind="pdf", x_val=0, mu=0, sigma=1)).value
        )
        > 0.39
    )
    assert _to_sym(
        cast_exact(solver.distribution("normal", kind="cdf", x_val=0, mu=0, sigma=1)).value
    ) == sp.Rational(1, 2)
    norm_1 = cast_exact(solver.distribution("normal", kind="cdf", x_val=1, mu=0, sigma=1))
    assert math.isclose(_to_float(norm_1.value), 0.841344746, rel_tol=1e-6)
    assert isinstance(
        solver.descriptive_stats([10, 20, 30, 40], percentile=60.0, quartile_method="exclusive"),
        ExactResult,
    )

    # Z & t confidence intervals + hypothesis test
    ci_z = cast_exact(
        solver.confidence_interval_z_t(
            100.0, 15.0, 25, confidence=0.95, null_mean=100.0, use_t=False
        )
    )
    assert isinstance(ci_z.value, MappingValue)
    assert math.isclose(
        _to_float(_map_get(ci_z.value, "critical_value")), 1.9599639845, rel_tol=1e-6
    )
    assert math.isclose(_to_float(_map_get(ci_z.value, "p_value_two_sided")), 1.0, rel_tol=1e-9)

    ci_t = cast_exact(
        solver.confidence_interval_z_t(10.0, 2.0, 16, confidence=0.95, null_mean=9.0, use_t=True)
    )
    assert isinstance(ci_t.value, MappingValue)
    assert math.isclose(_to_float(_map_get(ci_t.value, "critical_value")), 2.1314495, rel_tol=1e-5)
    assert _to_float(_map_get(ci_t.value, "p_value_two_sided")) < 0.1


def cast_exact(res: object) -> ExactResult:
    """Assert and narrow SolveResult to ExactResult for concise test helpers."""
    assert isinstance(res, ExactResult), f"Expected ExactResult, got {res}"
    return res


def test_part23_edge_and_error_branches(solver: Solver) -> None:
    """Exercise undefined/unsupported statistical and probability boundary checks."""
    assert isinstance(solver.descriptive_stats([1, 2], quartile_method="bad"), UnsolvedResult)
    assert isinstance(solver.descriptive_stats([1, 2], percentile=120.0), UnsolvedResult)
    assert isinstance(solver.descriptive_stats([1, 2], weights=[1]), UnsolvedResult)
    assert isinstance(solver.descriptive_stats([1, 2], weights=[1, -1]), UnsolvedResult)
    assert isinstance(solver.regression_correlation([1], [2]), UnsolvedResult)
    assert isinstance(solver.regression_correlation([3, 3, 3], [1, 2, 3]), UnsolvedResult)
    assert isinstance(solver.probability("conditional", p_a_and_b=0.2, p_b=0.0), UnsolvedResult)
    assert isinstance(solver.probability("basic", favorable=5, total=3), UnsolvedResult)
    assert isinstance(solver.probability("complement", p_a=1.5), UnsolvedResult)
    assert isinstance(solver.probability("union", p_a=None, p_b=0.2), UnsolvedResult)
    assert isinstance(solver.probability("independence", p_a=0.5, p_b=None), UnsolvedResult)
    assert isinstance(
        solver.probability("bayes", priors=[0.5], likelihoods=[0.0], target_index=0), UnsolvedResult
    )
    assert isinstance(solver.probability("unknown"), UnsolvedResult)
    assert isinstance(solver.discrete_distribution([1, 2], [0.2, 0.3]), UnsolvedResult)
    assert isinstance(solver.distribution("binomial", p=2.0), UnsolvedResult)
    assert isinstance(solver.distribution("geometric", p=0.0), UnsolvedResult)
    assert isinstance(solver.distribution("poisson", lam=0.0), UnsolvedResult)
    assert isinstance(solver.distribution("normal", sigma=0.0), UnsolvedResult)
    assert isinstance(solver.distribution("weibull"), UnsolvedResult)
    assert isinstance(solver.confidence_interval_z_t(0, 1, 1, use_t=True), UnsolvedResult)
    assert isinstance(solver.confidence_interval_z_t(0, -1, 10), UnsolvedResult)
