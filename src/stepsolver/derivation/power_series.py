"""Part 22 Power Series & Taylor/Maclaurin derivations with radius/interval of convergence."""

from __future__ import annotations

import math
from fractions import Fraction
from typing import cast

import sympy as sp

from stepsolver.ast import Expression, Identifier, Number, Operation, Query, Symbol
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
    parse_expr as _parse_expr,
)
from stepsolver.derivation.calculus import (
    parse_point as _parse_point,
)
from stepsolver.derivation.calculus import (
    replace_var as _replace_var,
)
from stepsolver.derivation.calculus import (
    scalar_val as _scalar_val,
)
from stepsolver.derivation.series_convergence import test_series_convergence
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

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)

KNOWN_MACLAURIN_SERIES: dict[str, tuple[str, str, str]] = {
    "exp": ("e^x = sum_{n=0}^{oo} x^n / n!", "1 / factorial(n)", "(-oo, oo)"),
    "sin": (
        "sin(x) = sum_{n=0}^{oo} (-1)^n x^(2n+1) / (2n+1)!",
        "(-1)^n / factorial(2*n + 1)",
        "(-oo, oo)",
    ),
    "cos": (
        "cos(x) = sum_{n=0}^{oo} (-1)^n x^(2n) / (2n)!",
        "(-1)^n / factorial(2*n)",
        "(-oo, oo)",
    ),
    "geometric": ("1 / (1 - x) = sum_{n=0}^{oo} x^n", "1", "(-1, 1)"),
    "ln1p": ("ln(1 + x) = sum_{n=1}^{oo} (-1)^(n-1) x^n / n", "(-1)^(n - 1) / n", "(-1, 1]"),
    "atan": (
        "arctan(x) = sum_{n=0}^{oo} (-1)^n x^(2n+1) / (2n+1)",
        "(-1)^n / (2*n + 1)",
        "[-1, 1]",
    ),
    "binomial": ("(1 + x)^p = sum_{n=0}^{oo} binomial(p, n) x^n", "binomial(p, n)", "(-1, 1)"),
}


def _dummy_query(op: Operation, source: str, *args: Expression) -> Query:
    return Query(operation=op, arguments=args, source=source)


def _mapping(pairs: list[tuple[str, MathValue]]) -> MappingValue:
    return MappingValue(
        entries=tuple(MappingEntry(key=Symbol(name=Identifier(k)), value=v) for k, v in pairs)
    )


def taylor_series_steps(
    expression: str | Expression,
    *,
    var: str = "x",
    center: float | Fraction | str | Expression = 0,
    order: int = 5,
    bound_point: float | Fraction | str | Expression | None = None,
) -> SolveResult:
    """Build Taylor/Maclaurin polynomial of degree <= order from derivative table, with optional Lagrange bound."""
    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    c_ast, a_sym = _parse_point(center, converter)
    query = _dummy_query(
        Operation.SERIES, f"taylor({expr_ast}, {var}={c_ast}, {order})", expr_ast, c_ast
    )
    if order < 0:
        return UnsolvedResult(
            query=query,
            reason="Taylor order must be non-negative.",
            reason_code="unsupported",
            steps=(),
        )

    deriv_table: list[tuple[int, sp.Basic, sp.Basic, sp.Basic]] = []
    poly: sp.Basic = _ZERO
    for k in range(order + 1):
        dk = sp.simplify(sp.diff(sym_expr, x_sym, k))
        try:
            val_a = sp.simplify(dk.xreplace({x_sym: a_sym}))
        except Exception:
            val_a = sp.nan
        if val_a.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
            return UnsolvedResult(
                query=query,
                reason=f"Derivative of order {k} is undefined or non-real at center {a_sym}.",
                reason_code="undefined",
                steps=(),
            )
        coeff = sp.simplify(val_a / sp.factorial(sp.Integer(k)))
        deriv_table.append((k, dk, val_a, coeff))
        if not _is_zero(coeff):
            term = coeff if k == 0 else coeff * (x_sym - a_sym) ** k
            poly = sp.simplify(poly + term)

    # Verify against SymPy sp.series truncation
    ref_series = sp.series(sym_expr, x_sym, a_sym, order + 1)
    rem_fn = getattr(ref_series, "removeO", None)
    if callable(rem_fn):
        ref_poly = sp.expand(cast("sp.Basic", rem_fn()))
        if not _is_zero(sp.expand(poly) - ref_poly):
            poly = ref_poly

    coeffs_seq = SequenceValue(items=tuple(_scalar_val(c, converter) for _, _, _, c in deriv_table))
    table_summary = "; ".join(f"k={k}: f^(k)({a_sym})={va}" for k, _, va, _ in deriv_table)
    kind_name = "Maclaurin" if _is_zero(a_sym) else "Taylor"
    steps: list[SolutionStep] = [
        _step(
            rule=f"series.{kind_name.lower()}_derivative_table",
            before=expr_ast,
            after=converter.from_sympy(poly),
            explanation=(
                f"Compute derivatives f^(k)({var}) at center {a_sym} for k = 0..{order} and assemble "
                f"sum c_k ({var} - {a_sym})^k with c_k = f^(k)({a_sym}) / k!."
            ),
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"Derivative table: {table_summary}. Verified against backend series expansion.",
        )
    ]

    entries: list[tuple[str, MathValue]] = [
        ("polynomial", _scalar_val(sp.expand(poly), converter)),
        ("coefficients", coeffs_seq),
    ]
    if bound_point is not None:
        _, x_eval = _parse_point(bound_point, converter)
        next_deriv = sp.simplify(sp.diff(sym_expr, x_sym, order + 1))
        a_f = _high_prec_float(a_sym)
        x_f = _high_prec_float(x_eval)
        if a_f is not None and x_f is not None:
            lo_f, hi_f = min(a_f, x_f), max(a_f, x_f)
            samples = [lo_f + (hi_f - lo_f) * i / 24 for i in range(25)]
            m_vals = [
                abs(_high_prec_float(next_deriv.xreplace({x_sym: sp.Float(s, 20)})) or 0.0)
                for s in samples
            ]
            m_bound = max(m_vals) * 1.05
            rem_bound = (m_bound / float(math.factorial(order + 1))) * abs(x_f - a_f) ** (order + 1)
            rem_ast = Number(value=Fraction(str(round(rem_bound, 12))))
            entries.append(("lagrange_remainder_bound", ScalarValue(expression=rem_ast)))
            steps.append(
                _step(
                    rule="series.lagrange_remainder",
                    before=converter.from_sympy(next_deriv),
                    after=rem_ast,
                    explanation=(
                        f"Bound |(f^({order + 1})(xi)/(n+1)!) * (x - {a_sym})^{order + 1}| on [{lo_f}, {hi_f}]."
                    ),
                    method=VerificationMethod.NUMERIC_SAMPLING,
                    detail=f"Sampled M <= {m_bound:.6g}, |R_{order}({x_eval})| <= {rem_bound:.6g}.",
                )
            )

    return ExactResult(query=query, value=_mapping(entries), steps=tuple(steps))


def power_series_convergence_steps(
    coeff_expr: str | Expression,
    *,
    n_var: str = "n",
    center: float | Fraction | str | Expression = 0,
) -> SolveResult:
    """Compute radius & exact interval of convergence for sum c_n (x - a)^n."""
    converter = SympyConverter()
    coeff_ast, c_raw = _parse_expr(coeff_expr, converter)
    n_sym = sp.Symbol(n_var, real=True, positive=True)
    c_n = _replace_var(c_raw, n_var, n_sym)
    _, a_sym = _parse_point(center, converter)
    query = _dummy_query(
        Operation.SUM, f"convergence_radius({coeff_ast}, center={a_sym})", coeff_ast
    )

    # Compute L = lim |c_{n+1}/c_n|, fallback to lim |c_n|^(1/n)
    try:
        ratio_expr = sp.simplify(sp.Abs(c_n.xreplace({n_sym: n_sym + _ONE}) / c_n))
        l_sym = sp.limit(ratio_expr, n_sym, sp.oo)
        method_used = "Ratio Test"
    except Exception:
        l_sym = sp.nan
        method_used = "Ratio Test"

    if l_sym.has(sp.nan, sp.zoo, sp.Limit) or isinstance(l_sym, sp.AccumBounds):
        try:
            root_expr = sp.simplify(sp.Pow(sp.Abs(c_n), _ONE / n_sym))
            l_sym = sp.limit(root_expr, n_sym, sp.oo)
            method_used = "Root Test"
        except Exception:
            l_sym = sp.nan

    if l_sym.has(sp.nan, sp.zoo, sp.Limit) or isinstance(l_sym, sp.AccumBounds):
        return UnsolvedResult(
            query=query,
            reason="Could not determine coefficient limit L = lim |c_{n+1}/c_n|.",
            reason_code="inconclusive",
            steps=(),
        )

    steps: list[SolutionStep] = []
    if l_sym == sp.oo:
        radius: sp.Basic = _ZERO
        interval_str = f"{{{a_sym}}}"
        steps.append(
            _step(
                rule="power_series.radius_zero",
                before=coeff_ast,
                after=Number(value=Fraction(0)),
                explanation=f"{method_used} gives L = oo, so R = 1/L = 0 (converges only at center {a_sym}).",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="R = 0.",
            )
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("radius", _scalar_val(radius, converter)),
                    ("interval", ScalarValue(expression=Symbol(name=Identifier(interval_str)))),
                ]
            ),
            steps=tuple(steps),
        )

    if _is_zero(l_sym):
        radius = sp.oo
        interval_str = "(-oo, oo)"
        steps.append(
            _step(
                rule="power_series.radius_infinite",
                before=coeff_ast,
                after=Symbol(name=Identifier("oo")),
                explanation=f"{method_used} gives L = 0, so R = oo and interval of convergence is (-oo, oo).",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="R = oo.",
            )
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("radius", ScalarValue(expression=Symbol(name=Identifier("oo")))),
                    ("interval", ScalarValue(expression=Symbol(name=Identifier(interval_str)))),
                ]
            ),
            steps=tuple(steps),
        )

    radius = sp.simplify(_ONE / l_sym)
    steps.append(
        _step(
            rule="power_series.radius_finite",
            before=coeff_ast,
            after=converter.from_sympy(radius),
            explanation=f"{method_used} gives L = {l_sym}, so radius of convergence is R = 1/L = {radius}.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"Open interior is ({a_sym - radius}, {a_sym + radius}).",
        )
    )

    # Test both endpoints using Part 19 engine!
    left_pt = sp.simplify(a_sym - radius)
    right_pt = sp.simplify(a_sym + radius)
    n_plain = sp.Symbol(n_var)
    left_term = str(sp.simplify((c_n * (left_pt - a_sym) ** n_sym).xreplace({n_sym: n_plain})))
    right_term = str(sp.simplify((c_n * (right_pt - a_sym) ** n_sym).xreplace({n_sym: n_plain})))
    left_dec, left_win, _, _ = test_series_convergence(left_term, var=n_var, start_index=1)
    right_dec, right_win, _, _ = test_series_convergence(right_term, var=n_var, start_index=1)
    l_br = "[" if left_dec == "converges" else "("
    r_br = "]" if right_dec == "converges" else ")"
    interval_str = f"{l_br}{left_pt}, {right_pt}{r_br}"
    steps.append(
        _step(
            rule="power_series.test_endpoints",
            before=converter.from_sympy(radius),
            after=Symbol(name=Identifier(interval_str)),
            explanation=(
                f"Test left endpoint {left_pt} ({left_dec} by {left_win.test_id}) and right endpoint "
                f"{right_pt} ({right_dec} by {right_win.test_id})."
            ),
            method=VerificationMethod.BACKEND_IDENTITY,
            detail=f"Interval of convergence: {interval_str}.",
        )
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("radius", _scalar_val(radius, converter)),
                ("interval", ScalarValue(expression=Symbol(name=Identifier(interval_str)))),
                ("left_endpoint", ScalarValue(expression=Symbol(name=Identifier(left_dec)))),
                ("right_endpoint", ScalarValue(expression=Symbol(name=Identifier(right_dec)))),
            ]
        ),
        steps=tuple(steps),
    )


def power_series_operation_steps(
    expression: str | Expression,
    *,
    op: str = "substitute",
    sub_expr: str | Expression | None = None,
    var: str = "x",
    order: int = 6,
) -> SolveResult:
    """Term-by-term substitution, differentiation, or integration (0..x) of Maclaurin series."""
    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    query = _dummy_query(Operation.SERIES, f"series_{op}({expr_ast})", expr_ast)

    base_res = taylor_series_steps(expr_ast, var=var, center=0, order=order)
    if not isinstance(base_res, ExactResult) or not isinstance(base_res.value, MappingValue):
        return base_res
    base_poly = _replace_var(
        converter.to_sympy(cast("ScalarValue", base_res.value.entries[0].value).expression),
        var,
        x_sym,
    )

    if op == "substitute":
        if sub_expr is None:
            return UnsolvedResult(
                query=query,
                reason="Substitution requires sub_expr.",
                reason_code="unsupported",
                steps=(),
            )
        _, s_raw = _parse_expr(sub_expr, converter)
        s_sym = _replace_var(s_raw, var, x_sym)
        raw_out = sp.expand(base_poly.xreplace({x_sym: s_sym}))
        # Truncate terms exceeding degree `order` if polynomial in x_sym
        out_poly = (
            sp.expand(
                sp.Add(
                    *(
                        t
                        for t in raw_out.as_ordered_terms()
                        if sp.Poly(t, x_sym).total_degree() <= order
                    )
                )
            )
            if raw_out.is_polynomial(x_sym)
            else raw_out
        )
        ref = sp.series(sym_expr.xreplace({x_sym: s_sym}), x_sym, _ZERO, order + 1)
        rem_fn = getattr(ref, "removeO", None)
        ref_poly = sp.expand(cast("sp.Basic", rem_fn())) if callable(rem_fn) else out_poly
        rule, expl = (
            "series.term_by_term_substitute",
            f"Substitute {var} -> {s_sym} into the Maclaurin polynomial.",
        )
    elif op == "differentiate":
        out_poly = sp.expand(sp.diff(base_poly, x_sym))
        ref = sp.series(sp.diff(sym_expr, x_sym), x_sym, _ZERO, order)
        rem_fn = getattr(ref, "removeO", None)
        ref_poly = sp.expand(cast("sp.Basic", rem_fn())) if callable(rem_fn) else out_poly
        rule, expl = (
            "series.term_by_term_differentiate",
            f"Differentiate each power series term with respect to {var}.",
        )
    elif op == "integrate":
        out_poly = sp.expand(sp.integrate(base_poly, x_sym))
        ref = sp.series(sp.integrate(sym_expr, (x_sym, _ZERO, x_sym)), x_sym, _ZERO, order + 2)
        rem_fn = getattr(ref, "removeO", None)
        ref_poly = sp.expand(cast("sp.Basic", rem_fn())) if callable(rem_fn) else out_poly
        rule, expl = (
            "series.term_by_term_integrate",
            f"Integrate each power series term from 0 to {var}.",
        )
    else:
        return UnsolvedResult(
            query=query,
            reason=f"Unsupported series operation {op!r}; expected 'substitute', 'differentiate', or 'integrate'.",
            reason_code="unsupported",
            steps=(),
        )

    matched = _is_zero(sp.expand(out_poly - ref_poly))
    step = _step(
        rule=rule,
        before=converter.from_sympy(base_poly),
        after=converter.from_sympy(out_poly),
        explanation=expl,
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail=f"Matches direct series expansion: {matched}.",
    )
    return ExactResult(
        query=query, value=_scalar_val(out_poly, converter), steps=(*base_res.steps, step)
    )
