"""Part 23 Descriptive Statistics, Correlation/Regression, Elementary Probability, Distributions, and Z/T Inference."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from fractions import Fraction
from typing import cast

import mpmath as mp
import sympy as sp

from stepsolver.ast import (
    ApproximateNumber,
    Expression,
    Identifier,
    Operation,
    Query,
    Symbol,
)
from stepsolver.derivation.calculus import (
    high_prec_float as _high_prec_float,
)
from stepsolver.derivation.calculus import (
    is_zero as _is_zero,
)
from stepsolver.derivation.calculus import (
    make_step as _step,
)
from stepsolver.derivation.calculus import (
    parse_point as _parse_point,
)
from stepsolver.derivation.calculus import (
    scalar_val as _scalar_val,
)
from stepsolver.results import (
    ExactResult,
    MappingEntry,
    MappingValue,
    MathValue,
    ScalarValue,
    SequenceValue,
    SolutionStep,
    SolveResult,
    UnsolvedResult,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

NumberIn = float | Fraction
_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)


def _dummy_stat_query(source: str, *args: Expression) -> Query:
    return Query(operation=Operation.SIMPLIFY, arguments=args, source=source)


def _mapping(pairs: Sequence[tuple[str, MathValue]]) -> MappingValue:
    return MappingValue(
        entries=tuple(MappingEntry(key=Symbol(name=Identifier(k)), value=v) for k, v in pairs)
    )


def _to_sym_nums(values: Sequence[NumberIn], converter: SympyConverter) -> list[sp.Basic]:
    return [_parse_point(v, converter)[1] for v in values]


def _quantile_sorted(sorted_vals: list[sp.Basic], p: float, method: str) -> sp.Basic:
    """Compute percentile p in [0, 100] on sorted SymPy numbers ('inclusive' linear or 'exclusive' hinges)."""
    n = len(sorted_vals)
    if n == 1:
        return sorted_vals[0]
    if method == "inclusive":
        pos = Fraction(str(p)) / 100 * (n - 1)
        lo = math.floor(pos)
        hi = math.ceil(pos)
        frac_w = sp.Rational(pos.numerator - lo * pos.denominator, pos.denominator)
        return sp.simplify(sorted_vals[lo] + frac_w * (sorted_vals[hi] - sorted_vals[lo]))
    # Exclusive quartile / percentile (hinge method on lower/upper halves excluding median when odd)
    mid = n // 2
    if abs(p - 50.0) < 1e-12:
        if n % 2 == 1:
            return sorted_vals[mid]
        return sp.simplify((sorted_vals[mid - 1] + sorted_vals[mid]) / 2)
    if abs(p - 25.0) < 1e-12:
        lower_half = sorted_vals[:mid]
        m = len(lower_half)
        return (
            lower_half[m // 2]
            if m % 2 == 1
            else sp.simplify((lower_half[m // 2 - 1] + lower_half[m // 2]) / 2)
        )
    if abs(p - 75.0) < 1e-12:
        upper_half = sorted_vals[mid + (n % 2) :]
        m = len(upper_half)
        return (
            upper_half[m // 2]
            if m % 2 == 1
            else sp.simplify((upper_half[m // 2 - 1] + upper_half[m // 2]) / 2)
        )
    pos_ex = Fraction(str(p)) / 100 * (n + 1) - 1
    if pos_ex <= 0:
        return sorted_vals[0]
    if pos_ex >= n - 1:
        return sorted_vals[-1]
    lo = math.floor(pos_ex)
    hi = math.ceil(pos_ex)
    frac_w = sp.Rational(pos_ex.numerator - lo * pos_ex.denominator, pos_ex.denominator)
    return sp.simplify(sorted_vals[lo] + frac_w * (sorted_vals[hi] - sorted_vals[lo]))


def descriptive_stats_steps(
    data: Sequence[NumberIn],
    *,
    sample: bool = True,
    quartile_method: str = "exclusive",
    percentile: float | None = None,
    bins: int = 5,
    weights: Sequence[NumberIn] | None = None,
) -> SolveResult:
    """Compute full descriptive stats, quartiles (exclusive/inclusive), outliers, histogram bins, box-plot, and z-scores."""
    converter = SympyConverter()
    query = _dummy_stat_query("descriptive_stats")
    n = len(data)
    if n == 0:
        return UnsolvedResult(
            query=query,
            reason="Empty dataset: cannot compute mean, quartiles, or dispersion (division by zero).",
            reason_code="undefined",
            steps=(),
        )
    if quartile_method not in {"exclusive", "inclusive"}:
        return UnsolvedResult(
            query=query,
            reason=f"Unknown quartile method {quartile_method!r}; expected 'exclusive' or 'inclusive'.",
            reason_code="unsupported",
            steps=(),
        )

    sym_vals = _to_sym_nums(data, converter)
    pairs_sorted = sorted(
        [(v, _high_prec_float(v)) for v in sym_vals],
        key=lambda item: item[1] if item[1] is not None else 0.0,
    )
    if any(pf is None for _, pf in pairs_sorted):
        return UnsolvedResult(
            query=query,
            reason="Non-real or infinite value present in statistical dataset.",
            reason_code="undefined",
            steps=(),
        )
    sorted_vals = [v for v, _ in pairs_sorted]
    sorted_floats = [cast("float", pf) for _, pf in pairs_sorted]

    mean_sym = sp.simplify(sum(sym_vals, _ZERO) / sp.Integer(n))
    median_sym = _quantile_sorted(sorted_vals, 50.0, "inclusive")
    q1_sym = _quantile_sorted(sorted_vals, 25.0, quartile_method)
    q3_sym = _quantile_sorted(sorted_vals, 75.0, quartile_method)
    iqr_sym = sp.simplify(q3_sym - q1_sym)
    min_sym, max_sym = sorted_vals[0], sorted_vals[-1]
    range_sym = sp.simplify(max_sym - min_sym)

    # Modes & frequency table
    counts = Counter(sorted_vals)
    max_freq = max(counts.values())
    modes = [val for val, c in counts.items() if c == max_freq]
    freq_entries = [
        _mapping(
            [
                ("value", _scalar_val(val, converter)),
                ("count", _scalar_val(sp.Integer(c), converter)),
            ]
        )
        for val, c in counts.items()
    ]

    # Outliers via 1.5*IQR fences
    lo_fence = sp.simplify(q1_sym - sp.Rational(3, 2) * iqr_sym)
    hi_fence = sp.simplify(q3_sym + sp.Rational(3, 2) * iqr_sym)
    lo_ff = _high_prec_float(lo_fence) or 0.0
    hi_ff = _high_prec_float(hi_fence) or 0.0
    outliers = [
        v
        for v, vf in zip(sorted_vals, sorted_floats, strict=True)
        if vf < lo_ff - 1e-12 or vf > hi_ff + 1e-12
    ]
    inliers = [
        v
        for v, vf in zip(sorted_vals, sorted_floats, strict=True)
        if lo_ff - 1e-12 <= vf <= hi_ff + 1e-12
    ]
    w_low = inliers[0] if inliers else min_sym
    w_high = inliers[-1] if inliers else max_sym

    # Variance & SD (population vs sample)
    ss_sym = sp.simplify(sum(((v - mean_sym) ** 2 for v in sym_vals), _ZERO))
    if sample and n < 2:
        return UnsolvedResult(
            query=query,
            reason="Sample variance/SD requires n >= 2 (denominator n - 1 = 0 divides by zero).",
            reason_code="undefined",
            steps=(),
        )
    denom = sp.Integer(n - 1 if sample else n)
    var_sym = sp.simplify(ss_sym / denom)
    sd_sym = sp.simplify(sp.sqrt(var_sym))

    steps: list[SolutionStep] = [
        _step(
            rule="stats.center_and_spread",
            before=Symbol(name=Identifier(f"n={n}")),
            after=converter.from_sympy(mean_sym),
            explanation=(
                f"Sort n={n} observations; compute mean = {mean_sym}, median = {median_sym}, "
                f"and {('sample (n-1)' if sample else 'population (n)')} variance = {var_sym}."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Mode(s) (freq={max_freq}): {modes}; range = {range_sym}.",
        ),
        _step(
            rule="stats.quartiles_and_outliers",
            before=converter.from_sympy(median_sym),
            after=converter.from_sympy(iqr_sym),
            explanation=(
                f"Compute quartiles using {quartile_method} method: Q1={q1_sym}, Median={median_sym}, Q3={q3_sym}; "
                f"IQR={iqr_sym} and 1.5*IQR fences=[{lo_fence}, {hi_fence}]."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Outliers count={len(outliers)}, whiskers=[{w_low}, {w_high}].",
        ),
    ]

    entries: list[tuple[str, MathValue]] = [
        ("n", _scalar_val(sp.Integer(n), converter)),
        (
            "variance_mode",
            ScalarValue(expression=Symbol(name=Identifier("sample" if sample else "population"))),
        ),
        ("quartile_method", ScalarValue(expression=Symbol(name=Identifier(quartile_method)))),
        ("mean", _scalar_val(mean_sym, converter)),
        ("median", _scalar_val(median_sym, converter)),
        ("modes", SequenceValue(items=tuple(_scalar_val(m, converter) for m in modes))),
        ("range", _scalar_val(range_sym, converter)),
        ("q1", _scalar_val(q1_sym, converter)),
        ("q3", _scalar_val(q3_sym, converter)),
        ("iqr", _scalar_val(iqr_sym, converter)),
        ("outliers", SequenceValue(items=tuple(_scalar_val(o, converter) for o in outliers))),
        (
            "five_number_summary",
            SequenceValue(
                items=tuple(
                    _scalar_val(x, converter)
                    for x in (min_sym, q1_sym, median_sym, q3_sym, max_sym)
                )
            ),
        ),
        ("variance", _scalar_val(var_sym, converter)),
        ("std_dev", _scalar_val(sd_sym, converter)),
        ("frequency_table", SequenceValue(items=tuple(freq_entries))),
        (
            "box_plot",
            _mapping(
                [
                    ("min", _scalar_val(min_sym, converter)),
                    ("whisker_low", _scalar_val(w_low, converter)),
                    ("q1", _scalar_val(q1_sym, converter)),
                    ("median", _scalar_val(median_sym, converter)),
                    ("q3", _scalar_val(q3_sym, converter)),
                    ("whisker_high", _scalar_val(w_high, converter)),
                    ("max", _scalar_val(max_sym, converter)),
                ]
            ),
        ),
    ]

    # Z-scores (requires nonzero SD)
    if not _is_zero(sd_sym):
        z_scores = [sp.simplify((v - mean_sym) / sd_sym) for v in sym_vals]
        entries.append(
            ("z_scores", SequenceValue(items=tuple(_scalar_val(z, converter) for z in z_scores)))
        )

    # Optional percentile & weighted mean & histogram bins
    if percentile is not None:
        if not (0.0 <= percentile <= 100.0):
            return UnsolvedResult(
                query=query,
                reason="Percentile must lie in [0, 100].",
                reason_code="unsupported",
                steps=(),
            )
        p_val = _quantile_sorted(sorted_vals, percentile, quartile_method)
        entries.append(("percentile_value", _scalar_val(p_val, converter)))

    if weights is not None:
        if len(weights) != n:
            return UnsolvedResult(
                query=query,
                reason="Weights length must match data length.",
                reason_code="unsupported",
                steps=(),
            )
        w_syms = _to_sym_nums(weights, converter)
        w_sum = sp.simplify(sum(w_syms, _ZERO))
        if _is_zero(w_sum):
            return UnsolvedResult(
                query=query,
                reason="Sum of weights is zero; weighted mean is undefined.",
                reason_code="undefined",
                steps=(),
            )
        w_mean = sp.simplify(
            sum((x * w for x, w in zip(sym_vals, w_syms, strict=True)), _ZERO) / w_sum
        )
        entries.append(("weighted_mean", _scalar_val(w_mean, converter)))

    if bins >= 1:
        lo_x, hi_x = sorted_floats[0], sorted_floats[-1]
        width = (hi_x - lo_x) / bins if hi_x > lo_x else 1.0
        bin_items: list[MathValue] = []
        for b_i in range(bins):
            b_lo = lo_x + b_i * width
            b_hi = lo_x + (b_i + 1) * width if b_i < bins - 1 else hi_x + 1e-12
            cnt = sum(
                1
                for vf in sorted_floats
                if (b_lo - 1e-12 <= vf < b_hi) or (b_i == bins - 1 and vf <= hi_x + 1e-12)
            )
            bin_items.append(
                _mapping(
                    [
                        ("start", ScalarValue(expression=ApproximateNumber(text=f"{b_lo:.6g}"))),
                        (
                            "end",
                            ScalarValue(
                                expression=ApproximateNumber(text=f"{lo_x + (b_i + 1) * width:.6g}")
                            ),
                        ),
                        ("count", _scalar_val(sp.Integer(cnt), converter)),
                    ]
                )
            )
        entries.append(("histogram_bins", SequenceValue(items=tuple(bin_items))))

    return ExactResult(query=query, value=_mapping(entries), steps=tuple(steps))


def regression_correlation_steps(xs: Sequence[NumberIn], ys: Sequence[NumberIn]) -> SolveResult:
    """Compute Pearson correlation r and OLS least-squares line y_hat = slope * x + intercept."""
    converter = SympyConverter()
    query = _dummy_stat_query("linear_regression")
    if len(xs) != len(ys) or len(xs) < 2:
        return UnsolvedResult(
            query=query,
            reason="Regression and correlation require paired sequences of length n >= 2.",
            reason_code="undefined",
            steps=(),
        )
    x_syms = _to_sym_nums(xs, converter)
    y_syms = _to_sym_nums(ys, converter)
    n_sym = sp.Integer(len(xs))
    mx = sp.simplify(sum(x_syms, _ZERO) / n_sym)
    my = sp.simplify(sum(y_syms, _ZERO) / n_sym)
    sxx = sp.simplify(sum(((xi - mx) ** 2 for xi in x_syms), _ZERO))
    syy = sp.simplify(sum(((yi - my) ** 2 for yi in y_syms), _ZERO))
    sxy = sp.simplify(
        sum(((xi - mx) * (yi - my) for xi, yi in zip(x_syms, y_syms, strict=True)), _ZERO)
    )
    if _is_zero(sxx):
        return UnsolvedResult(
            query=query,
            reason="Zero variance in x (S_xx = 0): regression slope and correlation are undefined.",
            reason_code="undefined",
            steps=(),
        )
    slope = sp.simplify(sxy / sxx)
    intercept = sp.simplify(my - slope * mx)
    r_val = _ZERO if _is_zero(syy) else sp.simplify(sxy / sp.sqrt(sxx * syy))
    x_sym = sp.Symbol("x", real=True)
    line_expr = sp.simplify(slope * x_sym + intercept)

    steps = (
        _step(
            rule="stats.sums_of_squares",
            before=Symbol(name=Identifier("pairs")),
            after=converter.from_sympy(slope),
            explanation=f"Compute means x_bar={mx}, y_bar={my}, S_xx={sxx}, S_yy={syy}, S_xy={sxy}; slope m = S_xy/S_xx = {slope}.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Intercept b = y_bar - m*x_bar = {intercept}.",
        ),
        _step(
            rule="stats.ols_and_correlation",
            before=converter.from_sympy(slope),
            after=converter.from_sympy(line_expr),
            explanation=f"Least-squares line y_hat = {line_expr}, Pearson r = {r_val}.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"r^2 = {sp.simplify(r_val**2)}.",
        ),
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("slope", _scalar_val(slope, converter)),
                ("intercept", _scalar_val(intercept, converter)),
                ("line", _scalar_val(line_expr, converter)),
                ("correlation", _scalar_val(r_val, converter)),
                ("r_squared", _scalar_val(sp.simplify(r_val**2), converter)),
            ]
        ),
        steps=steps,
    )


def probability_steps(
    operation: str,
    *,
    p_a: NumberIn | None = None,
    p_b: NumberIn | None = None,
    p_a_and_b: NumberIn | None = None,
    priors: Sequence[NumberIn] | None = None,
    likelihoods: Sequence[NumberIn] | None = None,
    target_index: int = 0,
    favorable: int | None = None,
    total: int | None = None,
) -> SolveResult:
    """Compute basic probability, complement, union, conditional, independence check, or Bayes rule."""
    converter = SympyConverter()
    query = _dummy_stat_query(f"probability({operation})")

    def _p(v: NumberIn | None, name: str) -> sp.Basic | None:
        if v is None:
            return None
        sym_v = _parse_point(v, converter)[1]
        fv = _high_prec_float(sym_v)
        if fv is None or not (-1e-12 <= fv <= 1.0 + 1e-12):
            return None
        return sym_v

    norm_op = operation.strip().lower()
    res: sp.Basic
    if norm_op == "basic":
        if favorable is None or total is None or total <= 0 or favorable < 0 or favorable > total:
            return UnsolvedResult(
                query=query,
                reason="Basic probability requires 0 <= favorable <= total with total > 0.",
                reason_code="undefined",
                steps=(),
            )
        res = sp.Rational(favorable, total)
        expl = f"Divide favorable outcomes ({favorable}) by total sample space size ({total})."
    elif norm_op == "complement":
        pa = _p(p_a, "p_a")
        if pa is None:
            return UnsolvedResult(
                query=query,
                reason="Invalid or missing probability P(A).",
                reason_code="undefined",
                steps=(),
            )
        res = sp.simplify(_ONE - pa)
        expl = f"Compute P(A^c) = 1 - P(A) = 1 - {pa}."
    elif norm_op == "union":
        pa, pb, pab = (
            _p(p_a, "p_a"),
            _p(p_b, "p_b"),
            _p(p_a_and_b if p_a_and_b is not None else 0, "p_a_and_b"),
        )
        if pa is None or pb is None or pab is None:
            return UnsolvedResult(
                query=query,
                reason="Invalid probabilities in union.",
                reason_code="undefined",
                steps=(),
            )
        res = sp.simplify(pa + pb - pab)
        expl = f"Apply inclusion-exclusion P(A U B) = P(A) + P(B) - P(A n B) = {pa} + {pb} - {pab}."
    elif norm_op == "conditional":
        pab, pb = _p(p_a_and_b, "p_a_and_b"), _p(p_b, "p_b")
        if pab is None or pb is None or _is_zero(pb):
            return UnsolvedResult(
                query=query,
                reason="Conditional probability P(A | B) requires 0 < P(B) <= 1 (division by P(B) = 0 undefined).",
                reason_code="undefined",
                steps=(),
            )
        res = sp.simplify(pab / pb)
        expl = f"Compute P(A | B) = P(A n B) / P(B) = {pab} / {pb}."
    elif norm_op == "independence":
        pa, pb, pab = _p(p_a, "p_a"), _p(p_b, "p_b"), _p(p_a_and_b, "p_a_and_b")
        if pa is None or pb is None or pab is None:
            return UnsolvedResult(
                query=query,
                reason="Independence test requires P(A), P(B), and P(A n B).",
                reason_code="undefined",
                steps=(),
            )
        indep = _is_zero(pab - pa * pb)
        step = _step(
            rule="probability.independence_check",
            before=converter.from_sympy(pab),
            after=Symbol(name=Identifier("true" if indep else "false")),
            explanation=f"Compare P(A n B) = {pab} against P(A)*P(B) = {sp.simplify(pa * pb)}.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Events are {'independent' if indep else 'dependent'}.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    (
                        "independent",
                        ScalarValue(
                            expression=Symbol(name=Identifier("true" if indep else "false"))
                        ),
                    ),
                    ("product", _scalar_val(sp.simplify(pa * pb), converter)),
                ]
            ),
            steps=(step,),
        )
    elif norm_op == "bayes":
        if (
            priors is None
            or likelihoods is None
            or len(priors) != len(likelihoods)
            or not (0 <= target_index < len(priors))
        ):
            return UnsolvedResult(
                query=query,
                reason="Bayes rule requires equal-length priors & likelihoods and valid target_index.",
                reason_code="unsupported",
                steps=(),
            )
        pr_s = _to_sym_nums(priors, converter)
        lk_s = _to_sym_nums(likelihoods, converter)
        evidence = sp.simplify(sum((p * l_v for p, l_v in zip(pr_s, lk_s, strict=True)), _ZERO))
        if _is_zero(evidence):
            return UnsolvedResult(
                query=query,
                reason="Total evidence probability P(E) = 0 in Bayes denominator.",
                reason_code="undefined",
                steps=(),
            )
        res = sp.simplify((pr_s[target_index] * lk_s[target_index]) / evidence)
        expl = f"Compute posterior P(H_{target_index}|E) = (P(H_{target_index})*P(E|H_{target_index})) / sum P(H_i)*P(E|H_i)."
    else:
        return UnsolvedResult(
            query=query,
            reason=f"Unknown probability operation {operation!r}.",
            reason_code="unsupported",
            steps=(),
        )

    step = _step(
        rule=f"probability.{norm_op}",
        before=Symbol(name=Identifier(norm_op)),
        after=converter.from_sympy(res),
        explanation=expl,
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Exact probability = {res}.",
    )
    return ExactResult(query=query, value=_scalar_val(res, converter), steps=(step,))


def discrete_distribution_steps(
    outcomes: Sequence[NumberIn],
    probabilities: Sequence[NumberIn],
) -> SolveResult:
    """Compute E[X], E[X^2], Var(X), and sigma_X for a finite discrete probability distribution."""
    converter = SympyConverter()
    query = _dummy_stat_query("discrete_distribution")
    if len(outcomes) == 0 or len(outcomes) != len(probabilities):
        return UnsolvedResult(
            query=query,
            reason="Outcomes and probabilities must be non-empty and equal length.",
            reason_code="undefined",
            steps=(),
        )
    xs = _to_sym_nums(outcomes, converter)
    ps = _to_sym_nums(probabilities, converter)
    p_sum = sp.simplify(sum(ps, _ZERO))
    if not _is_zero(p_sum - _ONE) or any((_high_prec_float(p) or -1.0) < -1e-12 for p in ps):
        return UnsolvedResult(
            query=query,
            reason=f"Probabilities must be non-negative and sum to 1 (got sum = {p_sum}).",
            reason_code="undefined",
            steps=(),
        )
    ex = sp.simplify(sum((x * p for x, p in zip(xs, ps, strict=True)), _ZERO))
    ex2 = sp.simplify(sum((x**2 * p for x, p in zip(xs, ps, strict=True)), _ZERO))
    var_x = sp.simplify(ex2 - ex**2)
    sd_x = sp.simplify(sp.sqrt(var_x))
    step = _step(
        rule="probability.discrete_moments",
        before=Symbol(name=Identifier("PMF")),
        after=converter.from_sympy(ex),
        explanation=f"Compute E[X] = sum x_i p_i = {ex}, E[X^2] = {ex2}, Var(X) = E[X^2] - (E[X])^2 = {var_x}.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"sigma_X = {sd_x}.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("expected_value", _scalar_val(ex, converter)),
                ("variance", _scalar_val(var_x, converter)),
                ("std_dev", _scalar_val(sd_x, converter)),
            ]
        ),
        steps=(step,),
    )


def distribution_steps(
    family: str,
    *,
    kind: str = "pmf",
    x_val: NumberIn = 0,
    n: int = 1,
    p: NumberIn = Fraction(1, 2),
    lam: NumberIn = 1,
    mu: NumberIn = 0,
    sigma: NumberIn = 1,
) -> SolveResult:
    """Evaluate binomial, geometric, Poisson, or normal PMF/PDF & CDF with exact formulas."""
    converter = SympyConverter()
    fam = family.strip().lower()
    knd = kind.strip().lower()
    query = _dummy_stat_query(f"{fam}.{knd}")
    x_sym = _parse_point(x_val, converter)[1]
    p_sym = _parse_point(p, converter)[1]

    if fam == "binomial":
        p_f = _high_prec_float(p_sym)
        if n < 0 or p_f is None or not (0.0 <= p_f <= 1.0):
            return UnsolvedResult(
                query=query,
                reason="Binomial requires n >= 0 and p in [0, 1].",
                reason_code="undefined",
                steps=(),
            )
        k_int = int(_high_prec_float(x_sym) or 0)
        if knd == "pmf":
            val = (
                sp.simplify(
                    sp.binomial(sp.Integer(n), sp.Integer(k_int))
                    * p_sym**k_int
                    * (_ONE - p_sym) ** (n - k_int)
                )
                if 0 <= k_int <= n
                else _ZERO
            )
        else:
            val = sp.simplify(
                sum(
                    (
                        sp.binomial(sp.Integer(n), sp.Integer(j))
                        * p_sym**j
                        * (_ONE - p_sym) ** (n - j)
                        for j in range(min(k_int, n) + 1)
                    ),
                    _ZERO,
                )
            )
    elif fam == "geometric":
        p_f = _high_prec_float(p_sym)
        if p_f is None or not (0.0 < p_f <= 1.0):
            return UnsolvedResult(
                query=query,
                reason="Geometric requires p in (0, 1].",
                reason_code="undefined",
                steps=(),
            )
        k_int = int(_high_prec_float(x_sym) or 0)
        val = (
            _ZERO
            if k_int < 1
            else (
                sp.simplify(p_sym * (_ONE - p_sym) ** (k_int - 1))
                if knd == "pmf"
                else sp.simplify(_ONE - (_ONE - p_sym) ** k_int)
            )
        )
    elif fam == "poisson":
        lam_sym = _parse_point(lam, converter)[1]
        if (_high_prec_float(lam_sym) or -1.0) <= 0.0:
            return UnsolvedResult(
                query=query,
                reason="Poisson requires lambda > 0.",
                reason_code="undefined",
                steps=(),
            )
        k_int = int(_high_prec_float(x_sym) or 0)
        if knd == "pmf":
            val = (
                _ZERO
                if k_int < 0
                else sp.simplify(
                    lam_sym**k_int * sp.exp(-lam_sym) / sp.factorial(sp.Integer(k_int))
                )
            )
        else:
            val = (
                _ZERO
                if k_int < 0
                else sp.simplify(
                    sum(
                        (
                            lam_sym**j * sp.exp(-lam_sym) / sp.factorial(sp.Integer(j))
                            for j in range(k_int + 1)
                        ),
                        _ZERO,
                    )
                )
            )
    elif fam == "normal":
        mu_s = _parse_point(mu, converter)[1]
        sig_s = _parse_point(sigma, converter)[1]
        if (_high_prec_float(sig_s) or 0.0) <= 0.0:
            return UnsolvedResult(
                query=query,
                reason="Normal distribution requires sigma > 0.",
                reason_code="undefined",
                steps=(),
            )
        z = sp.simplify((x_sym - mu_s) / sig_s)
        if knd == "pdf":
            val = sp.simplify(sp.exp(-(z**2) / 2) / (sig_s * sp.sqrt(2 * sp.pi)))
        else:
            val = sp.simplify((_ONE + sp.erf(z / sp.sqrt(sp.Integer(2)))) / 2)
    else:
        return UnsolvedResult(
            query=query,
            reason=f"Unknown distribution family {family!r}.",
            reason_code="unsupported",
            steps=(),
        )

    step = _step(
        rule=f"distribution.{fam}_{knd}",
        before=Symbol(name=Identifier(f"{fam}({knd})")),
        after=converter.from_sympy(val),
        explanation=f"Evaluate {fam} {knd.upper()} using its closed-form expression.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Exact expression = {val}.",
    )
    return ExactResult(query=query, value=_scalar_val(val, converter), steps=(step,))


def confidence_interval_z_t_steps(
    sample_mean: NumberIn,
    std_dev: NumberIn,
    n: int,
    *,
    confidence: float = 0.95,
    null_mean: NumberIn | None = None,
    use_t: bool = False,
) -> SolveResult:
    """Compute 1-sample z/t confidence interval and optional hypothesis test p-value via mpmath."""
    converter = SympyConverter()
    query = _dummy_stat_query("inference_z_t")
    if n < 1 or (use_t and n < 2) or not (0.0 < confidence < 1.0):
        return UnsolvedResult(
            query=query,
            reason="Invalid sample size or confidence level.",
            reason_code="undefined",
            steps=(),
        )
    xbar_f = _high_prec_float(_parse_point(sample_mean, converter)[1])
    sd_f = _high_prec_float(_parse_point(std_dev, converter)[1])
    if xbar_f is None or sd_f is None or sd_f <= 0.0:
        return UnsolvedResult(
            query=query,
            reason="Standard deviation must be positive.",
            reason_code="undefined",
            steps=(),
        )

    se = sd_f / math.sqrt(n)
    alpha = 1.0 - confidence
    if not use_t:
        # Invert Phi(z) = 1 - alpha/2 using mpmath erfinv
        crit = float(mp.sqrt(2) * mp.erfinv(1.0 - alpha))
        stat_label = "z"
    else:
        df = n - 1

        def _t_cdf(t_v: float) -> float:
            x_b = df / (df + t_v * t_v)
            reg_beta = float(mp.betainc(df / 2.0, 0.5, 0.0, x_b, regularized=True))
            return 1.0 - 0.5 * reg_beta if t_v >= 0.0 else 0.5 * reg_beta

        crit = float(
            mp.findroot(lambda tv: _t_cdf(float(cast("float", tv))) - (1.0 - alpha / 2.0), 2.0)
        )
        stat_label = "t"

    margin = crit * se
    lo, hi = xbar_f - margin, xbar_f + margin
    entries: list[tuple[str, MathValue]] = [
        ("statistic_type", ScalarValue(expression=Symbol(name=Identifier(stat_label)))),
        ("critical_value", ScalarValue(expression=ApproximateNumber(text=f"{crit:.10g}"))),
        ("margin_of_error", ScalarValue(expression=ApproximateNumber(text=f"{margin:.10g}"))),
        ("lower", ScalarValue(expression=ApproximateNumber(text=f"{lo:.10g}"))),
        ("upper", ScalarValue(expression=ApproximateNumber(text=f"{hi:.10g}"))),
    ]

    p_detail = ""
    if null_mean is not None:
        mu0_f = _high_prec_float(_parse_point(null_mean, converter)[1]) or 0.0
        test_stat = (xbar_f - mu0_f) / se
        if not use_t:
            p_val = float(mp.erfc(abs(test_stat) / mp.sqrt(2)))
        else:
            df = n - 1
            x_b = df / (df + test_stat * test_stat)
            p_val = float(mp.betainc(df / 2.0, 0.5, 0.0, x_b, regularized=True))
        entries.append(
            ("test_statistic", ScalarValue(expression=ApproximateNumber(text=f"{test_stat:.10g}")))
        )
        entries.append(
            ("p_value_two_sided", ScalarValue(expression=ApproximateNumber(text=f"{p_val:.10g}")))
        )
        p_detail = f" Hypothesis test: {stat_label}={test_stat:.6g}, two-sided p={p_val:.6g}."

    step = _step(
        rule=f"stats.inference_{stat_label}",
        before=ApproximateNumber(text=f"{xbar_f:.6g}"),
        after=ApproximateNumber(text=f"{margin:.6g}"),
        explanation=f"Compute {confidence * 100:.1f}% {stat_label}-interval x_bar +/- {stat_label}* SE with SE={se:.6g}.{p_detail}",
        method=VerificationMethod.NUMERIC_SAMPLING,
        detail=f"[{lo:.6g}, {hi:.6g}].",
    )
    return ExactResult(query=query, value=_mapping(entries), steps=(step,))
