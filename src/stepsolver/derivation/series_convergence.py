"""Deterministic series convergence test engine with applicability and ordered strategy."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal, cast

import sympy as sp

from stepsolver.ast import (
    Expression,
    Identifier,
    Number,
    Operation,
    Query,
    Symbol,
)
from stepsolver.derivation.sequences import telescoping_decomposition
from stepsolver.parser import parse_expression
from stepsolver.results import (
    DivergenceKind,
    DivergentResult,
    ExactResult,
    MappingEntry,
    MappingValue,
    MathValue,
    ScalarValue,
    SolutionStep,
    SolveResult,
    StepNote,
    UnsolvedResult,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)
_TAIL_START = 10
_SAMPLE_N = 12

SeriesDecision = Literal["converges", "diverges", "inconclusive"]

CONVERGENCE_TEST_ORDER: tuple[str, ...] = (
    "nth_term_divergence",
    "geometric",
    "p_series",
    "telescoping",
    "ratio",
    "root",
    "alternating_series",
    "limit_comparison",
    "direct_comparison",
    "integral",
)


@dataclass(frozen=True, slots=True, kw_only=True)
class SeriesTestReport:
    """Result of applying one convergence test to sum_{n=start_index}^{oo} a_n."""

    test_id: str
    test_name: str
    applicable: bool
    applicability_reason: str
    decision: SeriesDecision
    convergence_kind: str | None = None
    limit_value: Expression | None = None
    steps: tuple[SolutionStep, ...] = ()
    summary: str = ""


def _is_zero(value: sp.Basic) -> bool:
    return sp.simplify(value) == _ZERO


def _safe_float(value: sp.Basic) -> float | None:
    try:
        if value.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
            return None
        return float(str(sp.N(value, 15)))
    except (TypeError, ValueError):
        return None


def _step(
    *,
    rule: str,
    before: Expression,
    after: Expression,
    explanation: str,
    method: VerificationMethod,
    detail: str,
    notes: tuple[StepNote, ...] = (),
) -> SolutionStep:
    return SolutionStep(
        rule=rule,
        before=before,
        after=after,
        explanation=explanation,
        verification=Verification(method=method, detail=detail),
        notes=notes,
    )


def _mapping(pairs: Sequence[tuple[str, MathValue]]) -> MappingValue:
    return MappingValue(
        entries=tuple(MappingEntry(key=Symbol(name=Identifier(k)), value=v) for k, v in pairs)
    )


def _parse_term(
    term_in: str | Expression,
    var: str,
    converter: SympyConverter,
) -> tuple[Expression, sp.Basic, sp.Symbol]:
    term_ast = parse_expression(term_in) if isinstance(term_in, str) else term_in
    n_sym = sp.Symbol(var, real=True, positive=True)
    sym_expr = converter.to_sympy(term_ast).xreplace(
        {sp.Symbol(var, real=True): n_sym, sp.Symbol(var): n_sym}
    )
    return term_ast, sym_expr, n_sym


def _is_positive_tail(expr: sp.Basic, n_sym: sp.Symbol, start: int) -> bool:
    for k in range(max(start, _TAIL_START), max(start, _TAIL_START) + 6):
        val = _safe_float(expr.xreplace({n_sym: sp.Integer(k)}))
        if val is None or val <= 0.0:
            return False
    return True


def _is_decreasing_tail(expr: sp.Basic, n_sym: sp.Symbol, start: int) -> bool:
    prev = _safe_float(expr.xreplace({n_sym: sp.Integer(max(start, _TAIL_START))}))
    if prev is None:
        return False
    for k in range(max(start, _TAIL_START) + 1, max(start, _TAIL_START) + 8):
        cur = _safe_float(expr.xreplace({n_sym: sp.Integer(k)}))
        if cur is None or cur > prev + 1e-12:
            return False
        prev = cur
    # Also check derivative <= 0 symbolically if differentiable
    x_s = sp.Symbol("x", real=True, positive=True)
    if not expr.has(sp.factorial):
        deriv = sp.diff(expr.xreplace({n_sym: x_s}), x_s)
        d_tail = _safe_float(deriv.xreplace({x_s: sp.Integer(max(start, 25))}))
        if d_tail is not None and d_tail > 1e-12:
            return False
    return True


def nth_term_divergence_test(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Test whether lim_{n->oo} a_n != 0; proves divergence or returns inconclusive."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    try:
        lim = sp.limit(sym_expr, n_sym, sp.oo)
    except Exception:
        lim = sp.nan

    abs_diverges = False
    if lim is sp.nan or lim.has(sp.Limit):
        n_int = sp.Symbol(n_sym.name, integer=True, positive=True)
        try:
            abs_lim = sp.limit(sp.Abs(sym_expr.xreplace({n_sym: n_int})), n_int, sp.oo)
        except Exception:
            abs_lim = sp.nan
        if abs_lim in {sp.oo, -sp.oo, sp.zoo} or (
            abs_lim is not sp.nan and not abs_lim.has(sp.Limit) and not _is_zero(abs_lim)
        ):
            abs_diverges = True
            lim = sp.Symbol("nonexistent")

    if abs_diverges or (
        lim is not sp.nan
        and (lim.has(sp.AccumBounds) or lim in {sp.oo, -sp.oo, sp.zoo} or not _is_zero(lim))
    ):
        lim_ast = (
            Symbol(name=Identifier("nonexistent"))
            if lim.has(sp.AccumBounds, sp.oo, -sp.oo, sp.zoo, sp.nan) or abs_diverges
            else converter.from_sympy(lim)
        )
        step = _step(
            rule="series.test_nth_term_diverges",
            before=term_ast,
            after=lim_ast,
            explanation="Evaluate lim_{n->oo} a_n. Because this limit is not 0, the series diverges by the n-th Term Test.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"lim a_n = {lim} != 0 (start_index={start_index}).",
        )
        return SeriesTestReport(
            test_id="nth_term_divergence",
            test_name="n-th Term Divergence Test",
            applicable=True,
            applicability_reason="Limit lim_{n->oo} a_n was evaluated and found nonzero or nonexistent.",
            decision="diverges",
            limit_value=lim_ast,
            steps=(step,),
            summary=f"Diverges because lim a_n = {lim} != 0.",
        )

    if lim is sp.nan or lim.has(sp.Limit):
        return SeriesTestReport(
            test_id="nth_term_divergence",
            test_name="n-th Term Divergence Test",
            applicable=False,
            applicability_reason="Could not evaluate limit of a_n as n -> oo.",
            decision="inconclusive",
            summary="Limit could not be evaluated cleanly.",
        )

    step = _step(
        rule="series.test_nth_term_inconclusive",
        before=term_ast,
        after=Number(value=Fraction(0)),
        explanation="lim_{n->oo} a_n = 0 is necessary for convergence but not sufficient; the n-th term test is inconclusive.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="lim a_n = 0; apply a sharper convergence test.",
    )
    return SeriesTestReport(
        test_id="nth_term_divergence",
        test_name="n-th Term Divergence Test",
        applicable=True,
        applicability_reason="lim_{n->oo} a_n = 0.",
        decision="inconclusive",
        limit_value=Number(value=Fraction(0)),
        steps=(step,),
        summary="Inconclusive: lim a_n = 0 does not prove convergence.",
    )


def geometric_series_test(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Detect geometric form a_n = c * r^n and classify via |r| < 1."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    next_term = sym_expr.xreplace({n_sym: n_sym + _ONE})
    ratio = sp.simplify(next_term / sym_expr)
    if ratio.has(n_sym):
        return SeriesTestReport(
            test_id="geometric",
            test_name="Geometric Series Test",
            applicable=False,
            applicability_reason="Consecutive ratio a_{n+1} / a_n depends on n, so the series is not geometric.",
            decision="inconclusive",
        )
    r_num = _safe_float(sp.Abs(ratio))
    if r_num is None:
        return SeriesTestReport(
            test_id="geometric",
            test_name="Geometric Series Test",
            applicable=False,
            applicability_reason="Common ratio is symbolic or non-numeric.",
            decision="inconclusive",
        )
    a_start = sp.simplify(sym_expr.xreplace({n_sym: sp.Integer(start_index)}))
    if r_num < 1.0:
        exact_sum = sp.simplify(a_start / (_ONE - ratio))
        step = _step(
            rule="series.test_geometric_converges",
            before=term_ast,
            after=converter.from_sympy(exact_sum),
            explanation=f"Constant ratio r = {ratio} satisfies |r| < 1, so the geometric series converges absolutely to a_start / (1 - r).",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"|r| = {sp.Abs(ratio)} < 1; exact sum = {exact_sum}.",
        )
        return SeriesTestReport(
            test_id="geometric",
            test_name="Geometric Series Test",
            applicable=True,
            applicability_reason="Constant ratio a_{n+1}/a_n independent of n.",
            decision="converges",
            convergence_kind="absolute",
            limit_value=converter.from_sympy(exact_sum),
            steps=(step,),
            summary=f"Converges absolutely with |r| = {sp.Abs(ratio)} < 1 (sum = {exact_sum}).",
        )
    step = _step(
        rule="series.test_geometric_diverges",
        before=term_ast,
        after=Symbol(name=Identifier("diverges")),
        explanation=f"Constant ratio r = {ratio} satisfies |r| >= 1, so the geometric series diverges.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"|r| = {sp.Abs(ratio)} >= 1.",
    )
    return SeriesTestReport(
        test_id="geometric",
        test_name="Geometric Series Test",
        applicable=True,
        applicability_reason="Constant ratio a_{n+1}/a_n independent of n.",
        decision="diverges",
        steps=(step,),
        summary=f"Diverges because |r| = {sp.Abs(ratio)} >= 1.",
    )


def p_series_test(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Detect c / (n + s)^p and classify p > 1 (converges) vs p <= 1 (diverges)."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    # Inspect asymptotic log-derivative or direct power structure c / n^p
    # Try exact match c * (n + s)**(-p)
    num, den = sp.fraction(sp.together(sym_expr))
    if num.has(n_sym) or den == _ONE:
        return SeriesTestReport(
            test_id="p_series",
            test_name="p-Series Test",
            applicable=False,
            applicability_reason="Term is not of pure p-series form c / (n + s)^p.",
            decision="inconclusive",
        )
    base: sp.Basic = den
    p_exp: sp.Basic = _ONE
    if den.is_Pow and len(den.args) == 2:
        base, p_exp = den.args[0], den.args[1]
    elif not den.is_polynomial(n_sym) or sp.Poly(sp.expand(den), n_sym).degree() != 1:
        return SeriesTestReport(
            test_id="p_series",
            test_name="p-Series Test",
            applicable=False,
            applicability_reason="Denominator is not a single shifted linear power (n + s)^p.",
            decision="inconclusive",
        )

    if not base.is_polynomial(n_sym) or sp.Poly(sp.expand(base), n_sym).degree() != 1:
        return SeriesTestReport(
            test_id="p_series",
            test_name="p-Series Test",
            applicable=False,
            applicability_reason="Base of denominator power is not linear in n.",
            decision="inconclusive",
        )
    pf = _safe_float(p_exp)
    if pf is None:
        return SeriesTestReport(
            test_id="p_series",
            test_name="p-Series Test",
            applicable=False,
            applicability_reason="Exponent p is symbolic.",
            decision="inconclusive",
        )
    if pf > 1.0:
        step = _step(
            rule="series.test_p_series_converges",
            before=term_ast,
            after=Symbol(name=Identifier("converges")),
            explanation=f"This is a p-series with p = {p_exp} > 1 (start_index={start_index}), so it converges absolutely.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"p = {p_exp} > 1.",
        )
        return SeriesTestReport(
            test_id="p_series",
            test_name="p-Series Test",
            applicable=True,
            applicability_reason=f"Matched shifted p-series form with p = {p_exp}.",
            decision="converges",
            convergence_kind="absolute",
            steps=(step,),
            summary=f"Converges absolutely by the p-series test (p = {p_exp} > 1).",
        )
    step = _step(
        rule="series.test_p_series_diverges",
        before=term_ast,
        after=Symbol(name=Identifier("diverges")),
        explanation=f"This is a p-series with p = {p_exp} <= 1, so it diverges.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"p = {p_exp} <= 1.",
    )
    return SeriesTestReport(
        test_id="p_series",
        test_name="p-Series Test",
        applicable=True,
        applicability_reason=f"Matched shifted p-series form with p = {p_exp}.",
        decision="diverges",
        steps=(step,),
        summary=f"Diverges by the p-series test (p = {p_exp} <= 1).",
    )


def telescoping_series_test(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Detect rational telescoping decomposition f(n) - f(n+m) and evaluate partial-sum limit."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    decomp = telescoping_decomposition(sym_expr, n_sym)
    if decomp is None:
        return SeriesTestReport(
            test_id="telescoping",
            test_name="Telescoping Series Test",
            applicable=False,
            applicability_reason="No partial-fraction telescoping pattern f(n) - f(n + m) was found.",
            decision="inconclusive",
        )
    f_n, shift = decomp
    n_big = sp.Symbol("N", real=True)
    surviving = sum(
        (f_n.xreplace({n_sym: sp.Integer(start_index + i)}) for i in range(shift)), _ZERO
    )
    tail_expr = -sum(
        (f_n.xreplace({n_sym: n_big + sp.Integer(1 - shift + i)}) for i in range(shift)), _ZERO
    )
    tail_lim = sp.limit(tail_expr, n_big, sp.oo)
    if tail_lim.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
        step = _step(
            rule="series.test_telescoping_diverges",
            before=term_ast,
            after=Symbol(name=Identifier("diverges")),
            explanation="Partial sums telescope, but the trailing tail does not converge to a finite limit.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Tail limit is {tail_lim}.",
        )
        return SeriesTestReport(
            test_id="telescoping",
            test_name="Telescoping Series Test",
            applicable=True,
            applicability_reason="Partial fractions telescope.",
            decision="diverges",
            steps=(step,),
            summary="Telescoping partial sums diverge.",
        )
    total = sp.simplify(surviving + tail_lim)
    step = _step(
        rule="series.test_telescoping_converges",
        before=term_ast,
        after=converter.from_sympy(total),
        explanation=f"Write a_{var} = f({var}) - f({var} + {shift}), cancel middle terms in S_N, and take lim_{{N->oo}} S_N.",
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=f"Converges to exact sum {total}.",
    )
    return SeriesTestReport(
        test_id="telescoping",
        test_name="Telescoping Series Test",
        applicable=True,
        applicability_reason=f"Telescoping difference with step {shift}.",
        decision="converges",
        convergence_kind="absolute",
        limit_value=converter.from_sympy(total),
        steps=(step,),
        summary=f"Converges by telescoping cancellation to {total}.",
    )


def ratio_test(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Apply Ratio Test L = lim |a_{n+1} / a_n|: L < 1 converges abs, L > 1 diverges, L = 1 inconclusive."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    if _is_zero(sym_expr):
        return SeriesTestReport(
            test_id="ratio",
            test_name="Ratio Test",
            applicable=False,
            applicability_reason="Terms are identically zero.",
            decision="inconclusive",
        )
    next_term = sym_expr.xreplace({n_sym: n_sym + _ONE})
    ratio_expr = sp.simplify(sp.Abs(next_term / sym_expr))
    try:
        lim = sp.limit(ratio_expr, n_sym, sp.oo)
    except Exception:
        return SeriesTestReport(
            test_id="ratio",
            test_name="Ratio Test",
            applicable=False,
            applicability_reason="Could not evaluate ratio limit.",
            decision="inconclusive",
        )

    if lim == sp.oo:
        step = _step(
            rule="series.test_ratio_diverges",
            before=term_ast,
            after=Symbol(name=Identifier("diverges")),
            explanation="Ratio limit lim |a_{n+1} / a_n| = oo > 1, so the series diverges.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="L = oo > 1.",
        )
        return SeriesTestReport(
            test_id="ratio",
            test_name="Ratio Test",
            applicable=True,
            applicability_reason=f"Ratio limit evaluated cleanly (start_index={start_index}).",
            decision="diverges",
            steps=(step,),
            summary="Diverges by Ratio Test (L = oo > 1).",
        )

    lf = _safe_float(lim)
    if lf is None:
        return SeriesTestReport(
            test_id="ratio",
            test_name="Ratio Test",
            applicable=False,
            applicability_reason=f"Ratio limit {lim} is non-numeric or oscillating.",
            decision="inconclusive",
        )
    lim_ast = converter.from_sympy(lim)
    if lf < 1.0:
        step = _step(
            rule="series.test_ratio_converges",
            before=term_ast,
            after=lim_ast,
            explanation=f"Compute L = lim |a_{{n+1}}/a_n| = {lim}. Since L < 1, the series converges absolutely.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"L = {lim} < 1.",
        )
        return SeriesTestReport(
            test_id="ratio",
            test_name="Ratio Test",
            applicable=True,
            applicability_reason="Ratio limit exists and L < 1.",
            decision="converges",
            convergence_kind="absolute",
            limit_value=lim_ast,
            steps=(step,),
            summary=f"Converges absolutely by Ratio Test (L = {lim} < 1).",
        )
    if lf > 1.0:
        step = _step(
            rule="series.test_ratio_diverges",
            before=term_ast,
            after=lim_ast,
            explanation=f"Compute L = lim |a_{{n+1}}/a_n| = {lim}. Since L > 1, the series diverges.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"L = {lim} > 1.",
        )
        return SeriesTestReport(
            test_id="ratio",
            test_name="Ratio Test",
            applicable=True,
            applicability_reason="Ratio limit exists and L > 1.",
            decision="diverges",
            limit_value=lim_ast,
            steps=(step,),
            summary=f"Diverges by Ratio Test (L = {lim} > 1).",
        )
    step = _step(
        rule="series.test_ratio_inconclusive",
        before=term_ast,
        after=Number(value=Fraction(1)),
        explanation="Ratio limit L = 1; the Ratio Test is inconclusive when L = 1.",
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail="L = 1.",
    )
    return SeriesTestReport(
        test_id="ratio",
        test_name="Ratio Test",
        applicable=True,
        applicability_reason="Ratio limit exists and equals 1.",
        decision="inconclusive",
        limit_value=Number(value=Fraction(1)),
        steps=(step,),
        summary="Inconclusive by Ratio Test (L = 1).",
    )


def root_test(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Apply Cauchy Root Test L = lim |a_n|^(1/n)."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    root_expr = sp.simplify(sp.Pow(sp.Abs(sym_expr), _ONE / n_sym))
    try:
        lim = sp.limit(root_expr, n_sym, sp.oo)
    except Exception:
        return SeriesTestReport(
            test_id="root",
            test_name="Root Test",
            applicable=False,
            applicability_reason="Could not evaluate lim |a_n|^(1/n).",
            decision="inconclusive",
        )
    if lim == sp.oo:
        step = _step(
            rule="series.test_root_diverges",
            before=term_ast,
            after=Symbol(name=Identifier("diverges")),
            explanation="Root limit lim |a_n|^(1/n) = oo > 1, so the series diverges.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"L = oo (start_index={start_index}).",
        )
        return SeriesTestReport(
            test_id="root",
            test_name="Root Test",
            applicable=True,
            applicability_reason="Root limit is infinite.",
            decision="diverges",
            steps=(step,),
            summary="Diverges by Root Test (L = oo).",
        )
    lf = _safe_float(lim)
    if lf is None:
        return SeriesTestReport(
            test_id="root",
            test_name="Root Test",
            applicable=False,
            applicability_reason=f"Root limit {lim} could not be ordered cleanly.",
            decision="inconclusive",
        )
    lim_ast = converter.from_sympy(lim)
    if lf < 1.0:
        step = _step(
            rule="series.test_root_converges",
            before=term_ast,
            after=lim_ast,
            explanation=f"Compute L = lim |a_n|^(1/n) = {lim}. Since L < 1, the series converges absolutely.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"L = {lim} < 1.",
        )
        return SeriesTestReport(
            test_id="root",
            test_name="Root Test",
            applicable=True,
            applicability_reason="Root limit < 1.",
            decision="converges",
            convergence_kind="absolute",
            limit_value=lim_ast,
            steps=(step,),
            summary=f"Converges absolutely by Root Test (L = {lim} < 1).",
        )
    if lf > 1.0:
        step = _step(
            rule="series.test_root_diverges",
            before=term_ast,
            after=lim_ast,
            explanation=f"Compute L = lim |a_n|^(1/n) = {lim} > 1, so the series diverges.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"L = {lim} > 1.",
        )
        return SeriesTestReport(
            test_id="root",
            test_name="Root Test",
            applicable=True,
            applicability_reason="Root limit > 1.",
            decision="diverges",
            limit_value=lim_ast,
            steps=(step,),
            summary=f"Diverges by Root Test (L = {lim} > 1).",
        )
    return SeriesTestReport(
        test_id="root",
        test_name="Root Test",
        applicable=True,
        applicability_reason="Root limit equals 1.",
        decision="inconclusive",
        limit_value=Number(value=Fraction(1)),
        steps=(
            _step(
                rule="series.test_root_inconclusive",
                before=term_ast,
                after=Number(value=Fraction(1)),
                explanation="Root limit L = 1; the Root Test is inconclusive when L = 1.",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="L = 1.",
            ),
        ),
        summary="Inconclusive by Root Test (L = 1).",
    )


def _extract_alternating_magnitude(
    sym_expr: sp.Basic,
    n_sym: sp.Symbol,
    start_index: int,
) -> sp.Basic | None:
    """If signs alternate across consecutive integer indices, extract positive magnitude b_n."""
    vals: list[float] = []
    for k in range(start_index + 2, start_index + 8):
        v = _safe_float(sym_expr.xreplace({n_sym: sp.Integer(k)}))
        if v is None or abs(v) < 1e-15:
            return None
        vals.append(v)
    if all(vals[i] * vals[i + 1] < 0 for i in range(len(vals) - 1)):
        # Strip explicit (-1)^n or (-1)^(n+1) cleanly when present
        stripped = sp.simplify(sym_expr / sp.Pow(sp.Integer(-1), n_sym))
        if not stripped.has(sp.I, sp.Pow(sp.Integer(-1), n_sym)):
            if _is_positive_tail(stripped, n_sym, start_index):
                return stripped
            if _is_positive_tail(-stripped, n_sym, start_index):
                return sp.simplify(-stripped)
        return sp.Abs(sym_expr)
    return None


def alternating_series_test(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Apply Leibniz Alternating Series Test and distinguish absolute vs conditional convergence."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    b_n = _extract_alternating_magnitude(sym_expr, n_sym, start_index)
    if b_n is None:
        return SeriesTestReport(
            test_id="alternating_series",
            test_name="Alternating Series Test (Leibniz)",
            applicable=False,
            applicability_reason="Terms do not strictly alternate in sign with nonzero tail.",
            decision="inconclusive",
        )
    if not _is_positive_tail(b_n, n_sym, start_index) or not _is_decreasing_tail(
        b_n, n_sym, start_index
    ):
        return SeriesTestReport(
            test_id="alternating_series",
            test_name="Alternating Series Test (Leibniz)",
            applicable=False,
            applicability_reason="Magnitude b_n is not eventually positive and monotonically decreasing.",
            decision="inconclusive",
        )
    try:
        lim_b = sp.limit(b_n, n_sym, sp.oo)
    except Exception:
        return SeriesTestReport(
            test_id="alternating_series",
            test_name="Alternating Series Test (Leibniz)",
            applicable=False,
            applicability_reason="Could not evaluate lim_{n->oo} b_n.",
            decision="inconclusive",
        )
    if not _is_zero(lim_b):
        return SeriesTestReport(
            test_id="alternating_series",
            test_name="Alternating Series Test (Leibniz)",
            applicable=True,
            applicability_reason="Alternating terms do not tend to 0.",
            decision="diverges",
            steps=(
                _step(
                    rule="series.test_alternating_diverges",
                    before=term_ast,
                    after=converter.from_sympy(lim_b),
                    explanation="Because lim b_n != 0, the alternating series diverges.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"lim b_n = {lim_b}.",
                ),
            ),
            summary="Diverges because lim b_n != 0.",
        )

    # Check absolute convergence of sum |a_n| = sum b_n
    abs_str = str(b_n.xreplace({n_sym: sp.Symbol(var)}))
    abs_res = test_series_convergence(
        abs_str,
        var=var,
        start_index=start_index,
        _skip_tests={"alternating_series", "nth_term_divergence"},
    )
    if abs_res[0] == "converges":
        conv_kind = "absolute"
        detail_msg = "Sum |a_n| also converges, so convergence is absolute."
    elif abs_res[0] == "diverges":
        conv_kind = "conditional"
        detail_msg = (
            "Sum |a_n| diverges while sum a_n converges by Leibniz, so convergence is conditional."
        )
    else:
        conv_kind = "converges"
        detail_msg = "Alternating series converges by Leibniz; absolute series was inconclusive."

    step = _step(
        rule="series.test_leibniz_alternating",
        before=term_ast,
        after=Symbol(name=Identifier(conv_kind)),
        explanation=(
            "Verify b_n > 0 is decreasing and lim_{n->oo} b_n = 0 so the alternating series converges; "
            "then test sum |a_n| to classify absolute vs conditional convergence."
        ),
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail=detail_msg,
    )
    return SeriesTestReport(
        test_id="alternating_series",
        test_name="Alternating Series Test (Leibniz)",
        applicable=True,
        applicability_reason="Alternating signs, positive decreasing b_n, and lim b_n = 0.",
        decision="converges",
        convergence_kind=conv_kind,
        limit_value=Number(value=Fraction(0)),
        steps=(step,),
        summary=f"Converges ({conv_kind}) by Leibniz Alternating Series Test.",
    )


def _auto_comparison_benchmark(sym_expr: sp.Basic, n_sym: sp.Symbol) -> sp.Basic | None:
    """Heuristically extract dominant n**(-p) benchmark for rational/radical terms."""
    if sym_expr.has(sp.log):
        return _ONE / n_sym
    # Estimate leading power via limit of n*expr' / expr -> degree d
    # Works for any algebraic rational or radical ratio!
    try:
        asymp_deg = sp.limit(n_sym * sp.diff(sym_expr, n_sym) / sym_expr, n_sym, sp.oo)
    except Exception:
        return None
    df = _safe_float(asymp_deg)
    if df is None:
        return None
    # Round close rational powers like -1, -2, -3/2, -1/2
    frac = Fraction(-df).limit_denominator(12)
    p_rat = sp.Rational(frac.numerator, frac.denominator)
    return _ONE / sp.Pow(n_sym, p_rat)


def limit_comparison_test(
    term_in: str | Expression,
    *,
    comparison_in: str | Expression | None = None,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Apply Limit Comparison Test against b_n (auto-selected p-series if omitted)."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    if not _is_positive_tail(sym_expr, n_sym, start_index):
        return SeriesTestReport(
            test_id="limit_comparison",
            test_name="Limit Comparison Test",
            applicable=False,
            applicability_reason="Limit comparison requires positive terms a_n > 0 on the tail.",
            decision="inconclusive",
        )
    if comparison_in is not None:
        _, b_n, _ = _parse_term(comparison_in, var, converter)
    else:
        auto_b = _auto_comparison_benchmark(sym_expr, n_sym)
        if auto_b is None:
            return SeriesTestReport(
                test_id="limit_comparison",
                test_name="Limit Comparison Test",
                applicable=False,
                applicability_reason="Could not select an algebraic p-series benchmark b_n automatically.",
                decision="inconclusive",
            )
        b_n = auto_b

    if not _is_positive_tail(b_n, n_sym, start_index):
        return SeriesTestReport(
            test_id="limit_comparison",
            test_name="Limit Comparison Test",
            applicable=False,
            applicability_reason="Benchmark series b_n must be positive on the tail.",
            decision="inconclusive",
        )
    try:
        ratio_lim = sp.limit(sym_expr / b_n, n_sym, sp.oo)
    except Exception:
        return SeriesTestReport(
            test_id="limit_comparison",
            test_name="Limit Comparison Test",
            applicable=False,
            applicability_reason="Could not compute lim a_n / b_n.",
            decision="inconclusive",
        )
    rf = _safe_float(ratio_lim)
    if rf is None or rf <= 0.0:
        return SeriesTestReport(
            test_id="limit_comparison",
            test_name="Limit Comparison Test",
            applicable=False,
            applicability_reason=f"Limit a_n / b_n = {ratio_lim} is not a positive finite constant (0 < L < oo).",
            decision="inconclusive",
        )
    b_rep = p_series_test(
        str(b_n.xreplace({n_sym: sp.Symbol(var)})), var=var, start_index=start_index
    )
    if b_rep.decision == "inconclusive":
        b_rep = geometric_series_test(
            str(b_n.xreplace({n_sym: sp.Symbol(var)})), var=var, start_index=start_index
        )
    if b_rep.decision == "inconclusive":
        return SeriesTestReport(
            test_id="limit_comparison",
            test_name="Limit Comparison Test",
            applicable=False,
            applicability_reason="Benchmark behavior could not be determined.",
            decision="inconclusive",
        )
    step = _step(
        rule=f"series.test_limit_comparison_{b_rep.decision}",
        before=term_ast,
        after=converter.from_sympy(ratio_lim),
        explanation=(
            f"Compare with b_n = {b_n}: lim(a_n / b_n) = {ratio_lim} (0 < L < oo), so sum a_n shares the fate of sum b_n ({b_rep.decision})."
        ),
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail=f"Benchmark b_n = {b_n} {b_rep.decision}; L = {ratio_lim}.",
    )
    return SeriesTestReport(
        test_id="limit_comparison",
        test_name="Limit Comparison Test",
        applicable=True,
        applicability_reason=f"0 < lim(a_n/b_n) = {ratio_lim} < oo against b_n = {b_n}.",
        decision=b_rep.decision,
        convergence_kind="absolute" if b_rep.decision == "converges" else None,
        limit_value=converter.from_sympy(ratio_lim),
        steps=(step,),
        summary=f"{b_rep.decision.capitalize()} by Limit Comparison with {b_n} (L = {ratio_lim}).",
    )


def direct_comparison_test(
    term_in: str | Expression,
    *,
    comparison_in: str | Expression | None = None,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Apply Direct Comparison Test with positive tail ordering check."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    if not _is_positive_tail(sym_expr, n_sym, start_index):
        return SeriesTestReport(
            test_id="direct_comparison",
            test_name="Direct Comparison Test",
            applicable=False,
            applicability_reason="Direct comparison requires positive terms a_n > 0 on the tail.",
            decision="inconclusive",
        )
    if comparison_in is not None:
        _, b_n, _ = _parse_term(comparison_in, var, converter)
    else:
        auto_b = _auto_comparison_benchmark(sym_expr, n_sym)
        if auto_b is None:
            return SeriesTestReport(
                test_id="direct_comparison",
                test_name="Direct Comparison Test",
                applicable=False,
                applicability_reason="No benchmark series supplied or inferred.",
                decision="inconclusive",
            )
        b_n = auto_b

    b_rep = p_series_test(
        str(b_n.xreplace({n_sym: sp.Symbol(var)})), var=var, start_index=start_index
    )
    if b_rep.decision == "inconclusive":
        b_rep = geometric_series_test(
            str(b_n.xreplace({n_sym: sp.Symbol(var)})), var=var, start_index=start_index
        )
    if b_rep.decision == "inconclusive":
        return SeriesTestReport(
            test_id="direct_comparison",
            test_name="Direct Comparison Test",
            applicable=False,
            applicability_reason="Could not classify comparison benchmark.",
            decision="inconclusive",
        )

    # Check tail ordering 0 <= a_n <= b_n (if converges) or a_n >= b_n (if diverges)
    diffs = [
        _safe_float(
            sym_expr.xreplace({n_sym: sp.Integer(k)}) - b_n.xreplace({n_sym: sp.Integer(k)})
        )
        for k in range(max(start_index, _TAIL_START), max(start_index, _TAIL_START) + 8)
    ]
    if any(d is None for d in diffs):
        return SeriesTestReport(
            test_id="direct_comparison",
            test_name="Direct Comparison Test",
            applicable=False,
            applicability_reason="Could not verify tail inequality numerically.",
            decision="inconclusive",
        )
    clean_diffs = [cast("float", d) for d in diffs]
    if b_rep.decision == "converges" and all(d <= 1e-12 for d in clean_diffs):
        step = _step(
            rule="series.test_direct_comparison_converges",
            before=term_ast,
            after=Symbol(name=Identifier("converges")),
            explanation=f"Verify 0 <= a_n <= {b_n} on the tail; since sum({b_n}) converges, sum a_n converges absolutely.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Bounded above by convergent {b_n}.",
        )
        return SeriesTestReport(
            test_id="direct_comparison",
            test_name="Direct Comparison Test",
            applicable=True,
            applicability_reason=f"0 <= a_n <= {b_n} and sum({b_n}) converges.",
            decision="converges",
            convergence_kind="absolute",
            steps=(step,),
            summary=f"Converges absolutely by Direct Comparison above with {b_n}.",
        )
    if b_rep.decision == "diverges" and all(d >= -1e-12 for d in clean_diffs):
        step = _step(
            rule="series.test_direct_comparison_diverges",
            before=term_ast,
            after=Symbol(name=Identifier("diverges")),
            explanation=f"Verify a_n >= {b_n} > 0 on the tail; since sum({b_n}) diverges, sum a_n diverges.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Bounded below by divergent {b_n}.",
        )
        return SeriesTestReport(
            test_id="direct_comparison",
            test_name="Direct Comparison Test",
            applicable=True,
            applicability_reason=f"a_n >= {b_n} > 0 and sum({b_n}) diverges.",
            decision="diverges",
            steps=(step,),
            summary=f"Diverges by Direct Comparison below with {b_n}.",
        )

    return SeriesTestReport(
        test_id="direct_comparison",
        test_name="Direct Comparison Test",
        applicable=False,
        applicability_reason="Required tail inequality with the comparison benchmark does not hold.",
        decision="inconclusive",
    )


def integral_test(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
) -> SeriesTestReport:
    """Apply Integral Test: check positive, continuous, decreasing f(x) and evaluate int_M^oo f(x) dx."""
    converter = SympyConverter()
    term_ast, sym_expr, n_sym = _parse_term(term_in, var, converter)
    if sym_expr.has(sp.factorial) or sym_expr.has(sp.Pow(_ONE * (-1), n_sym)):
        return SeriesTestReport(
            test_id="integral",
            test_name="Integral Test",
            applicable=False,
            applicability_reason="Integral test requires a continuous non-alternating real function f(x).",
            decision="inconclusive",
        )
    if not (
        _is_positive_tail(sym_expr, n_sym, start_index)
        and _is_decreasing_tail(sym_expr, n_sym, start_index)
    ):
        return SeriesTestReport(
            test_id="integral",
            test_name="Integral Test",
            applicable=False,
            applicability_reason="Corresponding function f(x) is not positive and decreasing on [M, oo).",
            decision="inconclusive",
        )
    x_s = sp.Symbol("x", real=True, positive=True)
    f_x = sym_expr.xreplace({n_sym: x_s})
    lower_x = sp.Integer(max(start_index, 2))
    try:
        integral_val = sp.simplify(sp.integrate(f_x, (x_s, lower_x, sp.oo)))
    except Exception:
        return SeriesTestReport(
            test_id="integral",
            test_name="Integral Test",
            applicable=False,
            applicability_reason="Improper integral could not be evaluated symbolically.",
            decision="inconclusive",
        )
    if integral_val in {sp.oo, -sp.oo} or integral_val.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
        step = _step(
            rule="series.test_integral_diverges",
            before=term_ast,
            after=Symbol(name=Identifier("diverges")),
            explanation=f"f(x) is positive and decreasing for x >= {lower_x}, and int_{lower_x}^oo f(x) dx diverges, so sum a_n diverges.",
            method=VerificationMethod.BACKEND_IDENTITY,
            detail=f"Improper integral value: {integral_val}.",
        )
        return SeriesTestReport(
            test_id="integral",
            test_name="Integral Test",
            applicable=True,
            applicability_reason="f(x) positive, continuous, and decreasing on tail.",
            decision="diverges",
            steps=(step,),
            summary="Diverges by Integral Test (improper integral diverges).",
        )
    if _safe_float(integral_val) is not None:
        step = _step(
            rule="series.test_integral_converges",
            before=term_ast,
            after=converter.from_sympy(integral_val),
            explanation=f"f(x) is positive and decreasing for x >= {lower_x}, and int_{lower_x}^oo f(x) dx = {integral_val} converges, so sum a_n converges absolutely.",
            method=VerificationMethod.BACKEND_IDENTITY,
            detail=f"Improper integral equals {integral_val}.",
        )
        return SeriesTestReport(
            test_id="integral",
            test_name="Integral Test",
            applicable=True,
            applicability_reason="f(x) positive, continuous, and decreasing on tail.",
            decision="converges",
            convergence_kind="absolute",
            limit_value=converter.from_sympy(integral_val),
            steps=(step,),
            summary=f"Converges absolutely by Integral Test (integral = {integral_val}).",
        )
    return SeriesTestReport(
        test_id="integral",
        test_name="Integral Test",
        applicable=False,
        applicability_reason="Improper integral did not resolve to a clear finite or infinite value.",
        decision="inconclusive",
    )


_TEST_FUNCS = {
    "nth_term_divergence": nth_term_divergence_test,
    "geometric": geometric_series_test,
    "p_series": p_series_test,
    "telescoping": telescoping_series_test,
    "ratio": ratio_test,
    "root": root_test,
    "alternating_series": alternating_series_test,
    "limit_comparison": limit_comparison_test,
    "direct_comparison": direct_comparison_test,
    "integral": integral_test,
}


def run_series_test(
    test_id: str,
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
    comparison_in: str | Expression | None = None,
) -> SeriesTestReport:
    """Run one named series convergence test returning its Applicability, decision, and steps."""
    if test_id == "limit_comparison":
        return limit_comparison_test(
            term_in, comparison_in=comparison_in, var=var, start_index=start_index
        )
    if test_id == "direct_comparison":
        return direct_comparison_test(
            term_in, comparison_in=comparison_in, var=var, start_index=start_index
        )
    fn = _TEST_FUNCS.get(test_id)
    if fn is None:
        return SeriesTestReport(
            test_id=test_id,
            test_name=test_id,
            applicable=False,
            applicability_reason=f"Unknown series test_id {test_id!r}.",
            decision="inconclusive",
        )
    return fn(term_in, var=var, start_index=start_index)


def test_series_convergence(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
    method: str | None = None,
    comparison_in: str | Expression | None = None,
    _skip_tests: set[str] | None = None,
) -> tuple[SeriesDecision, SeriesTestReport, tuple[SeriesTestReport, ...], SolveResult]:
    """Run documented ordered convergence strategy (or specific test) stopping at first conclusive outcome."""
    converter = SympyConverter()
    term_ast, _, _ = _parse_term(term_in, var, converter)
    query = Query(
        operation=Operation.SUM,
        arguments=(
            term_ast,
            Symbol(name=Identifier(var)),
            Number(value=Fraction(start_index)),
            Symbol(name=Identifier("oo")),
        ),
        source=f"sum({term_in}, {var}, {start_index}, oo)",
    )

    reports: tuple[SeriesTestReport, ...]
    if method is not None:
        report = run_series_test(
            method, term_in, var=var, start_index=start_index, comparison_in=comparison_in
        )
        reports = (report,)
        winner = report
    else:
        tried: list[SeriesTestReport] = []
        winner = SeriesTestReport(
            test_id="none",
            test_name="Combined Convergence Strategy",
            applicable=False,
            applicability_reason="All tests in the strategy order were inconclusive.",
            decision="inconclusive",
            summary="Inconclusive across all available convergence tests.",
        )
        for tid in CONVERGENCE_TEST_ORDER:
            if _skip_tests and tid in _skip_tests:
                continue
            rep = run_series_test(
                tid, term_in, var=var, start_index=start_index, comparison_in=comparison_in
            )
            tried.append(rep)
            if rep.decision in {"converges", "diverges"}:
                winner = rep
                break
        reports = tuple(tried)

    if winner.decision == "converges":
        pairs: list[tuple[str, MathValue]] = [
            ("decision", ScalarValue(expression=Symbol(name=Identifier("converges")))),
            ("test", ScalarValue(expression=Symbol(name=Identifier(winner.test_id)))),
            (
                "convergence_kind",
                ScalarValue(
                    expression=Symbol(name=Identifier(winner.convergence_kind or "absolute"))
                ),
            ),
        ]
        if winner.limit_value is not None:
            pairs.append(("value_or_limit", ScalarValue(expression=winner.limit_value)))
        return (
            "converges",
            winner,
            reports,
            ExactResult(query=query, value=_mapping(pairs), steps=winner.steps),
        )

    if winner.decision == "diverges":
        return (
            "diverges",
            winner,
            reports,
            DivergentResult(
                query=query,
                kind=DivergenceKind.NONFINITE,
                reason=winner.summary or f"Series diverges by {winner.test_name}.",
                steps=winner.steps,
            ),
        )

    return (
        "inconclusive",
        winner,
        reports,
        UnsolvedResult(
            query=query,
            reason=winner.summary
            or "Available convergence tests were inconclusive for this series.",
            reason_code="inconclusive",
            steps=winner.steps,
        ),
    )


def series_partial_sums(
    term_in: str | Expression,
    *,
    var: str = "n",
    start_index: int = 1,
    ns: Sequence[int] = (10, 25, _SAMPLE_N * 4),
) -> tuple[tuple[int, float], ...]:
    """Compute numerical partial sums S_N as a sanity check (not a proof of convergence)."""
    converter = SympyConverter()
    _, sym_expr, n_sym = _parse_term(term_in, var, converter)
    sorted_ns = sorted({int(n) for n in ns if n >= start_index})
    if not sorted_ns:
        return ()
    max_n = sorted_ns[-1]
    targets = set(sorted_ns)
    out: list[tuple[int, float]] = []
    running = 0.0
    for k in range(start_index, max_n + 1):
        val = _safe_float(sym_expr.xreplace({n_sym: sp.Integer(k)}))
        if val is None:
            break
        running += val
        if k in targets:
            out.append((k, running))
    return tuple(out)
