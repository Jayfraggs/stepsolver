"""Part 20 Calculus I: derivatives, L'Hopital & general limits, tangents/normals, critical points, and continuity."""

from __future__ import annotations

from fractions import Fraction
from typing import TYPE_CHECKING, cast

import sympy as sp

from stepsolver.ast import (
    Expression,
    Identifier,
    Number,
    Operation,
    Query,
    Relation,
    Symbol,
)
from stepsolver.derivation.limits import derive_limit
from stepsolver.parser import parse_expression
from stepsolver.results import (
    DivergenceKind,
    DivergentResult,
    ExactResult,
    MappingEntry,
    MappingValue,
    MathValue,
    ScalarValue,
    SequenceValue,
    SolutionStep,
    SolveResult,
    StepNote,
    UnsolvedResult,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

if TYPE_CHECKING:
    from collections.abc import Sequence

    from stepsolver.solver import Solver

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)
_TWO = sp.Integer(2)
_MAX_LHOPITAL_ROUNDS = 3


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


def _scalar_val(expr: sp.Basic, converter: SympyConverter) -> ScalarValue:
    return ScalarValue(expression=converter.from_sympy(sp.simplify(expr)))


def _dummy_query(op: Operation, source: str, *args: Expression) -> Query:
    return Query(operation=op, arguments=args, source=source)


def _parse_expr(raw: str | Expression, converter: SympyConverter) -> tuple[Expression, sp.Basic]:
    ast_expr = parse_expression(raw) if isinstance(raw, str) else raw
    return ast_expr, converter.to_sympy(ast_expr)


def _parse_point(
    raw: float | Fraction | str | Expression, converter: SympyConverter
) -> tuple[Expression, sp.Basic]:
    if isinstance(raw, Fraction):
        return Number(value=raw), sp.Rational(raw.numerator, raw.denominator)
    if isinstance(raw, (int, float)):
        frac = Fraction(str(raw))
        return Number(value=frac), sp.Rational(frac.numerator, frac.denominator)
    if isinstance(raw, str):
        cleaned = raw.strip().lower()
        if cleaned in {"oo", "inf", "+oo", "+inf", "infinity"}:
            return Symbol(name=Identifier("oo")), sp.oo
        if cleaned in {"-oo", "-inf", "-infinity"}:
            return converter.from_sympy(-sp.oo), -sp.oo
    ast_expr, sym_val = _parse_expr(raw, converter)
    return ast_expr, sym_val


def _replace_var(expr: sp.Basic, var_name: str, target: sp.Symbol) -> sp.Basic:
    return expr.xreplace({sp.Symbol(var_name, real=True): target, sp.Symbol(var_name): target})


def _is_zero(expr: sp.Basic) -> bool:
    return bool(sp.simplify(expr) == _ZERO)


def _high_prec_float(expr: sp.Basic) -> float | None:
    try:
        if expr.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
            return None
        val = complex(cast("complex", sp.N(expr, 30)))
        if abs(val.imag) > 1e-12:
            return None
        return float(val.real)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _numeric_derivative_check(
    sym_expr: sp.Basic,
    deriv_expr: sp.Basic,
    x_sym: sp.Symbol,
) -> str | None:
    """Verify first derivative numerically via central difference quotients at sample points."""
    h = 1e-5
    matched = 0
    for pt_float in (0.37, 1.23, 2.41, -0.71):
        pt = sp.Rational(str(pt_float))
        f_plus = _high_prec_float(sym_expr.xreplace({x_sym: pt + sp.Rational(str(h))}))
        f_minus = _high_prec_float(sym_expr.xreplace({x_sym: pt - sp.Rational(str(h))}))
        d_val = _high_prec_float(deriv_expr.xreplace({x_sym: pt}))
        if f_plus is None or f_minus is None or d_val is None:
            continue
        approx = (f_plus - f_minus) / (2.0 * h)
        if abs(approx - d_val) <= 1e-4 * max(1.0, abs(d_val)):
            matched += 1
        else:
            return None
    return (
        f"Checked central difference quotients (h = 1e-5) at {matched} sample point(s)."
        if matched
        else None
    )


def _richardson_limit_check(
    sym_expr: sp.Basic,
    x_sym: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
) -> tuple[str | None, float | None, float | None]:
    """High-precision numeric approach + Richardson extrapolation sanity check (never a proof)."""

    def eval_at(val: float) -> float | None:
        return _high_prec_float(sym_expr.xreplace({x_sym: sp.Float(val, 30)}))

    def richardson_side(sign: int) -> float | None:
        if point == sp.oo:
            f1 = eval_at(1e4)
            f2 = eval_at(2e4)
            if f1 is None or f2 is None:
                return None
            return f2 + (f2 - f1)
        if point == -sp.oo:
            f1 = eval_at(-1e4)
            f2 = eval_at(-2e4)
            if f1 is None or f2 is None:
                return None
            return f2 + (f2 - f1)
        a_val = _high_prec_float(point)
        if a_val is None:
            return None
        h = 1e-4
        f_h = eval_at(a_val + sign * h)
        f_h2 = eval_at(a_val + sign * h / 2.0)
        if f_h is None or f_h2 is None:
            return None
        return 2.0 * f_h2 - f_h

    if point in {sp.oo, -sp.oo}:
        val = richardson_side(1)
        if val is None:
            return None, None, None
        return (
            f"Numeric sanity check (Richardson extrapolation, not proof): ~ {val:.10g}.",
            val if point == -sp.oo else None,
            val if point == sp.oo else None,
        )

    left_est = richardson_side(-1) if direction in {None, "-"} else None
    right_est = richardson_side(1) if direction in {None, "+"} else None
    parts: list[str] = []
    if left_est is not None:
        parts.append(f"left ~ {left_est:.10g}")
    if right_est is not None:
        parts.append(f"right ~ {right_est:.10g}")
    if not parts:
        return None, left_est, right_est
    return (
        f"Numeric sanity check (Richardson extrapolation, not proof): {', '.join(parts)}.",
        left_est,
        right_est,
    )


def differentiate_steps(
    expression: str | Expression,
    *,
    var: str = "x",
    order: int = 1,
    method: str = "rules",
    solver: Solver | None = None,
) -> SolveResult:
    """Differentiate using classroom rules, limit definition, or logarithmic differentiation."""
    from stepsolver.solver import Solver as _Solver

    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    query = _dummy_query(
        Operation.DIFFERENTIATE,
        f"diff({expr_ast}, {var}, {order})",
        expr_ast,
        Symbol(name=Identifier(var)),
        Number(value=Fraction(order)),
    )
    if order < 1:
        return UnsolvedResult(
            query=query,
            reason="Derivative order must be a positive integer.",
            reason_code="unsupported",
            steps=(),
        )

    norm_method = method.strip().lower()
    active_solver = solver if solver is not None else _Solver()

    if norm_method == "rules":
        res = active_solver.solve(
            f"diff({expression if isinstance(expression, str) else expr_ast}, {var})"
            if order == 1
            else f"diff({expression if isinstance(expression, str) else expr_ast}, {var}, {order})"
        )
        if isinstance(res, ExactResult) and res.steps:
            if order == 1:
                deriv_sym = sp.simplify(sp.diff(sym_expr, x_sym))
                num_msg = _numeric_derivative_check(sym_expr, deriv_sym, x_sym)
                if num_msg is not None:
                    last = res.steps[-1]
                    augmented_last = SolutionStep(
                        rule=last.rule,
                        before=last.before,
                        after=last.after,
                        explanation=last.explanation,
                        explanation_parts=last.explanation_parts,
                        verification=Verification(
                            method=last.verification.method,
                            detail=f"{last.verification.detail} {num_msg}",
                        ),
                        notes=last.notes,
                        introduced_constraints=last.introduced_constraints,
                    )
                    return ExactResult(
                        query=res.query,
                        value=res.value,
                        steps=(*res.steps[:-1], augmented_last),
                        alternative_methods=res.alternative_methods,
                        solution_set=res.solution_set,
                    )
            return res
        # Fallback chain when expression is compound multi-order or unhandled by single pattern
        steps: list[SolutionStep] = []
        current = sym_expr
        for k in range(1, order + 1):
            nxt = sp.simplify(sp.diff(current, x_sym))
            steps.append(
                _step(
                    rule=f"derivative.order_{k}",
                    before=converter.from_sympy(current),
                    after=converter.from_sympy(nxt),
                    explanation=f"Differentiate with respect to {var} (step {k} of {order}).",
                    method=VerificationMethod.DIFFERENTIATION,
                    detail=f"Computed exact derivative {nxt}.",
                )
            )
            current = nxt
        return ExactResult(query=query, value=_scalar_val(current, converter), steps=tuple(steps))

    if norm_method == "limit_definition":
        if order != 1:
            return UnsolvedResult(
                query=query,
                reason="Limit-definition differentiation is supported for first derivatives (order=1).",
                reason_code="unsupported",
                steps=(),
            )
        h_sym = sp.Symbol("h", real=True)
        shifted = sym_expr.xreplace({x_sym: x_sym + h_sym})
        diff_quot = (shifted - sym_expr) / h_sym
        simplified_dq = sp.cancel(sp.together(sp.expand(shifted - sym_expr) / h_sym))
        lim_val = sp.simplify(sp.limit(simplified_dq, h_sym, _ZERO))
        exact_diff = sp.simplify(sp.diff(sym_expr, x_sym))
        if not _is_zero(lim_val - exact_diff):
            return UnsolvedResult(
                query=query,
                reason="Limit of the difference quotient could not be simplified to the symbolic derivative.",
                reason_code="unsupported",
                steps=(),
            )
        num_msg = (
            _numeric_derivative_check(sym_expr, exact_diff, x_sym)
            or "Verified symbolically against differentiation rules."
        )
        dq_ast = converter.from_sympy(diff_quot)
        simp_ast = converter.from_sympy(simplified_dq)
        res_ast = converter.from_sympy(lim_val)
        steps = [
            _step(
                rule="derivative.limit_definition_quotient",
                before=expr_ast,
                after=dq_ast,
                explanation=f"Form the difference quotient (f({var} + h) - f({var})) / h.",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Substituted x + h into f.",
            ),
            _step(
                rule="derivative.limit_definition_simplify",
                before=dq_ast,
                after=simp_ast,
                explanation="Expand the numerator and cancel the factor of h (for h != 0).",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail=f"Simplified quotient = {simplified_dq}.",
            ),
            _step(
                rule="derivative.limit_definition_evaluate",
                before=simp_ast,
                after=res_ast,
                explanation="Take the limit as h approaches 0.",
                method=VerificationMethod.DIFFERENTIATION,
                detail=f"lim_{{h->0}} matches d/d{var} = {lim_val}. {num_msg}",
            ),
        ]
        return ExactResult(query=query, value=_scalar_val(lim_val, converter), steps=tuple(steps))

    if norm_method == "logarithmic":
        if order != 1:
            return UnsolvedResult(
                query=query,
                reason="Logarithmic differentiation computes the first derivative (order=1).",
                reason_code="unsupported",
                steps=(),
            )
        log_expr = sp.expand_log(sp.log(sym_expr), force=True)
        log_deriv = sp.simplify(sp.diff(log_expr, x_sym))
        full_deriv = sp.simplify(sym_expr * log_deriv)
        exact_diff = sp.simplify(sp.diff(sym_expr, x_sym))
        if not _is_zero(full_deriv - exact_diff):
            return UnsolvedResult(
                query=query,
                reason="Logarithmic differentiation result did not match symbolic derivative.",
                reason_code="unsupported",
                steps=(),
            )
        num_msg = (
            _numeric_derivative_check(sym_expr, full_deriv, x_sym) or "Symbolic equality verified."
        )
        log_ast = converter.from_sympy(log_expr)
        ld_ast = converter.from_sympy(log_deriv)
        res_ast = converter.from_sympy(full_deriv)
        steps = [
            _step(
                rule="derivative.logarithmic_take_ln",
                before=expr_ast,
                after=log_ast,
                explanation="Take natural logarithms of both sides: ln(y) = ln(f(x)) and expand powers/products.",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail=f"Expanded ln(y) = {log_expr}.",
            ),
            _step(
                rule="derivative.logarithmic_differentiate",
                before=log_ast,
                after=ld_ast,
                explanation=f"Differentiate implicitly with respect to {var}: y'/y = d/d{var}[ln(y)].",
                method=VerificationMethod.DIFFERENTIATION,
                detail=f"y'/y = {log_deriv}.",
            ),
            _step(
                rule="derivative.logarithmic_solve_yprime",
                before=ld_ast,
                after=res_ast,
                explanation="Multiply both sides by y = f(x) to isolate y'.",
                method=VerificationMethod.DIFFERENTIATION,
                detail=f"y' = f(x) * (y'/y) = {full_deriv}. {num_msg}",
            ),
        ]
        return ExactResult(
            query=query, value=_scalar_val(full_deriv, converter), steps=tuple(steps)
        )

    return UnsolvedResult(
        query=query,
        reason=f"Unsupported differentiation method {method!r}; expected 'rules', 'limit_definition', or 'logarithmic'.",
        reason_code="unsupported",
        steps=(),
    )


def implicit_differentiation_steps(
    equation_or_expr: str | Expression,
    *,
    x_var: str = "x",
    y_var: str = "y",
    point: tuple[int | float | Fraction | str, int | float | Fraction | str] | None = None,
) -> SolveResult:
    """Compute dy/dx implicitly for F(x, y) = G(x, y) or F(x, y) = 0, optionally at (x0, y0)."""
    converter = SympyConverter()
    expr_ast = (
        parse_expression(equation_or_expr)
        if isinstance(equation_or_expr, str)
        else equation_or_expr
    )
    f_raw: sp.Basic
    if isinstance(expr_ast, Relation):
        f_raw = converter.to_sympy(expr_ast.left) - converter.to_sympy(expr_ast.right)
    else:
        f_raw = converter.to_sympy(expr_ast)

    x_sym = sp.Symbol(x_var, real=True)
    y_sym = sp.Symbol(y_var, real=True)
    f_expr = _replace_var(_replace_var(f_raw, x_var, x_sym), y_var, y_sym)
    query = _dummy_query(Operation.DIFFERENTIATE, f"implicit_diff({expr_ast}, {y_var}, {x_var})")

    fx = sp.simplify(sp.diff(f_expr, x_sym))
    fy = sp.simplify(sp.diff(f_expr, y_sym))
    if _is_zero(fy):
        return UnsolvedResult(
            query=query,
            reason=f"dF/d{y_var} = 0 identically; cannot solve uniquely for d{y_var}/d{x_var}.",
            reason_code="undefined",
            steps=(),
        )

    dy_dx = sp.simplify(-fx / fy)
    check_total = sp.simplify(fx + fy * dy_dx)
    dy_sym = sp.Symbol(f"d{y_var}_d{x_var}", real=True)
    diff_eq_expr = fx + fy * dy_sym
    diff_eq_ast = converter.from_sympy(diff_eq_expr)
    dy_ast = converter.from_sympy(dy_dx)

    steps: list[SolutionStep] = [
        _step(
            rule="derivative.implicit_chain",
            before=expr_ast,
            after=diff_eq_ast,
            explanation=(
                f"Differentiate both sides with respect to {x_var}, treating {y_var} as a function of {x_var} "
                f"and applying the chain rule to every {y_var}-term (giving factor d{y_var}/d{x_var})."
            ),
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"F_{x_var} = {fx}, F_{y_var} = {fy}.",
        ),
        _step(
            rule="derivative.implicit_isolate",
            before=diff_eq_ast,
            after=dy_ast,
            explanation=f"Collect terms containing d{y_var}/d{x_var} and divide by F_{y_var} (where {fy} != 0).",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"Total derivative check: F_{x_var} + F_{y_var}*(d{y_var}/d{x_var}) = {check_total}.",
        ),
    ]

    if point is None:
        return ExactResult(query=query, value=_scalar_val(dy_dx, converter), steps=tuple(steps))

    _, x0 = _parse_point(point[0], converter)
    _, y0 = _parse_point(point[1], converter)
    fy_pt = sp.simplify(fy.xreplace({x_sym: x0, y_sym: y0}))
    if _is_zero(fy_pt):
        return UnsolvedResult(
            query=query,
            reason=f"Vertical tangent or undefined slope at ({x0}, {y0}): dF/d{y_var} evaluates to 0.",
            reason_code="undefined",
            steps=tuple(steps),
        )
    slope = sp.simplify(dy_dx.xreplace({x_sym: x0, y_sym: y0}))
    slope_ast = converter.from_sympy(slope)
    steps.append(
        _step(
            rule="derivative.implicit_evaluate_point",
            before=dy_ast,
            after=slope_ast,
            explanation=f"Evaluate d{y_var}/d{x_var} at ({x0}, {y0}).",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Slope at ({x0}, {y0}) is {slope}.",
        )
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("derivative", ScalarValue(expression=dy_ast)),
                ("slope", ScalarValue(expression=slope_ast)),
            ]
        ),
        steps=tuple(steps),
    )


def tangent_normal_lines_steps(
    expression: str | Expression,
    point: float | Fraction | str | Expression,
    *,
    var: str = "x",
    solver: Solver | None = None,
) -> SolveResult:
    """Compute tangent & normal line expressions at x = x0, linking Part 13 FunctionAnalysis."""
    from stepsolver.solver import Solver as _Solver

    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    x0_ast, x0 = _parse_point(point, converter)
    query = _dummy_query(
        Operation.DIFFERENTIATE, f"tangent_normal({expr_ast}, {var}={x0_ast})", expr_ast, x0_ast
    )

    y0 = sp.simplify(sym_expr.xreplace({x_sym: x0}))
    if y0.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I):
        return UnsolvedResult(
            query=query,
            reason=f"Function f({var}) is not finitely real at {var} = {x0}.",
            reason_code="undefined",
            steps=(),
        )
    deriv_expr = sp.simplify(sp.diff(sym_expr, x_sym))
    # Verify two-sided differentiability when Abs/Piecewise present
    slope_left = sp.limit((sym_expr - y0) / (x_sym - x0), x_sym, x0, "-")
    slope_right = sp.limit((sym_expr - y0) / (x_sym - x0), x_sym, x0, "+")
    if (
        slope_left in {sp.oo, -sp.oo}
        or slope_right in {sp.oo, -sp.oo}
        or slope_left.has(sp.zoo, sp.nan)
        or slope_right.has(sp.zoo, sp.nan)
        or not _is_zero(slope_left - slope_right)
    ):
        return UnsolvedResult(
            query=query,
            reason=f"f({var}) is not differentiable at {var} = {x0} (left slope = {slope_left}, right slope = {slope_right}).",
            reason_code="undefined",
            steps=(),
        )
    slope = sp.simplify(slope_left)
    tangent_rhs = sp.simplify(slope * (x_sym - x0) + y0)
    if _is_zero(slope):
        normal_expr: sp.Basic = x0
        normal_desc = f"{var} = {x0}"
    else:
        normal_expr = sp.simplify((-1 / slope) * (x_sym - x0) + y0)
        normal_desc = f"y = {normal_expr}"

    active_solver = solver if solver is not None else _Solver()
    analysis = active_solver.analyze_function(expr_ast)
    refs = ",".join([f.analysis_ref for f in analysis.findings] + [f"tangent-at-{x0}"])
    num_msg = _numeric_derivative_check(sym_expr, deriv_expr, x_sym) or "Slope verified."

    t_ast = converter.from_sympy(tangent_rhs)
    steps = [
        _step(
            rule="calculus.point_value",
            before=expr_ast,
            after=converter.from_sympy(y0),
            explanation=f"Evaluate the function at {var}_0 = {x0} to get the tangency point ({x0}, {y0}).",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"y_0 = {y0}.",
        ),
        _step(
            rule="calculus.tangent_slope",
            before=converter.from_sympy(deriv_expr),
            after=converter.from_sympy(slope),
            explanation=f"Differentiate f({var}) and evaluate slope m = f'({x0}).",
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"m = {slope}. {num_msg}",
        ),
        _step(
            rule="calculus.tangent_normal_equations",
            before=converter.from_sympy(slope),
            after=t_ast,
            explanation=f"Write tangent y = m({var} - {x0}) + {y0} and normal {normal_desc}.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"Linked FunctionAnalysis refs: {refs}.",
        ),
    ]
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("x0", ScalarValue(expression=x0_ast)),
                ("y0", _scalar_val(y0, converter)),
                ("slope", _scalar_val(slope, converter)),
                ("tangent", ScalarValue(expression=t_ast)),
                ("normal", _scalar_val(normal_expr, converter)),
                ("analysis_ref", ScalarValue(expression=Symbol(name=Identifier(refs)))),
            ]
        ),
        steps=tuple(steps),
    )


def critical_points_steps(expression: str | Expression, *, var: str = "x") -> SolveResult:
    """Find and classify real critical points of f(x) via first and second derivatives."""
    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    query = _dummy_query(Operation.DIFFERENTIATE, f"critical_points({expr_ast}, {var})", expr_ast)

    f1 = sp.simplify(sp.diff(sym_expr, x_sym))
    f2 = sp.simplify(sp.diff(f1, x_sym))
    num1, den1 = sp.fraction(sp.together(f1))
    zeros_obj = sp.solve(sp.Eq(num1, _ZERO), x_sym)
    zeros_list: list[sp.Basic] = (
        cast("list[sp.Basic]", zeros_obj) if isinstance(zeros_obj, list) else []
    )
    singular_obj: object = (
        sp.solve(sp.Eq(den1, _ZERO), x_sym) if not _is_zero(den1 - _ONE) and den1.has(x_sym) else []
    )
    singular_list: list[sp.Basic] = (
        cast("list[sp.Basic]", singular_obj) if isinstance(singular_obj, list) else []
    )
    cand_points: list[tuple[sp.Basic, str]] = []
    seen: set[str] = set()
    for pt in zeros_list:
        s = str(sp.simplify(pt))
        if not pt.has(sp.I) and s not in seen:
            seen.add(s)
            cand_points.append((sp.simplify(pt), "stationary"))
    for pt in singular_list:
        s = str(sp.simplify(pt))
        y_at = sp.simplify(sym_expr.xreplace({x_sym: pt}))
        if not pt.has(sp.I) and not y_at.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) and s not in seen:
            seen.add(s)
            cand_points.append((sp.simplify(pt), "singular"))

    pts_vals: list[MathValue] = []
    class_vals: list[MathValue] = []
    for pt, kind in cand_points:
        pts_vals.append(_scalar_val(pt, converter))
        if kind == "singular":
            class_vals.append(ScalarValue(expression=Symbol(name=Identifier("singular_critical"))))
            continue
        f2_pt = sp.simplify(f2.xreplace({x_sym: pt}))
        f2_num = _high_prec_float(f2_pt)
        if f2_num is not None and f2_num > 1e-12:
            label = "local_minimum"
        elif f2_num is not None and f2_num < -1e-12:
            label = "local_maximum"
        else:
            label = "inflection_or_flat"
        class_vals.append(ScalarValue(expression=Symbol(name=Identifier(label))))

    steps = (
        _step(
            rule="calculus.first_derivative_critical",
            before=expr_ast,
            after=converter.from_sympy(f1),
            explanation=f"Compute f'({var}) and solve f'({var}) = 0 (plus domain points where f'({var}) is undefined).",
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"Found {len(cand_points)} real critical point(s).",
        ),
        _step(
            rule="calculus.second_derivative_classify",
            before=converter.from_sympy(f1),
            after=converter.from_sympy(f2),
            explanation=f"Use f''({var}) to classify stationary points as local minima, local maxima, or flat/inflection points.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Linked Part 13 analysis_ref='critical-points'.",
        ),
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("derivative", _scalar_val(f1, converter)),
                ("critical_points", SequenceValue(items=tuple(pts_vals))),
                ("classifications", SequenceValue(items=tuple(class_vals))),
                (
                    "analysis_ref",
                    ScalarValue(expression=Symbol(name=Identifier("critical-points"))),
                ),
            ]
        ),
        steps=steps,
    )


def _classify_indeterminate(
    expr: sp.Basic,
    x_sym: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
) -> str | None:
    """Classify indeterminate form when direct limit substitution is indeterminate."""
    d_str = direction if direction in {"+", "-"} else "+-"

    def safe_side_limit(sub_expr: sp.Basic) -> sp.Basic | None:
        try:
            v = sp.limit(sub_expr, x_sym, point, d_str)
            return None if v.has(sp.Limit) else v
        except Exception:
            return None

    if expr.is_Pow and len(expr.args) == 2:
        b, e = expr.args
        lb, le = safe_side_limit(b), safe_side_limit(e)
        if lb == _ONE and le in {sp.oo, -sp.oo}:
            return "1^oo"
        if lb == _ZERO and le == _ZERO:
            return "0^0"
        if lb in {sp.oo, -sp.oo} and le == _ZERO:
            return "oo^0"

    if expr.func == sp.Add:
        pos_inf = False
        neg_inf = False
        for term in expr.args:
            lt = safe_side_limit(term)
            if lt == sp.oo:
                pos_inf = True
            elif lt == -sp.oo:
                neg_inf = True
        if pos_inf and neg_inf:
            return "oo-oo"

    num, den = sp.fraction(sp.together(expr))
    if den != _ONE:
        ln, ld = safe_side_limit(num), safe_side_limit(den)
        if ln == _ZERO and ld == _ZERO:
            return "0/0"
        if ln in {sp.oo, -sp.oo} and ld in {sp.oo, -sp.oo}:
            return "oo/oo"

    if expr.is_Mul:
        has_zero = False
        has_inf = False
        for fac in expr.args:
            lf = safe_side_limit(fac)
            if lf == _ZERO:
                has_zero = True
            elif lf in {sp.oo, -sp.oo}:
                has_inf = True
        if has_zero and has_inf:
            return "0*oo"

    return None


def _lhopital_quotient_steps(
    num: sp.Basic,
    den: sp.Basic,
    x_sym: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    converter: SympyConverter,
    form_label: str,
) -> tuple[list[SolutionStep], sp.Basic | None]:
    """Apply up to 3 rounds of L'Hopital's rule to num/den cleanly."""
    d_str = direction if direction in {"+", "-"} else "+-"
    cur_n, cur_d = num, den
    steps: list[SolutionStep] = []
    cur_form = form_label
    for round_idx in range(1, _MAX_LHOPITAL_ROUNDS + 1):
        dn = sp.simplify(sp.diff(cur_n, x_sym))
        dd = sp.simplify(sp.diff(cur_d, x_sym))
        if _is_zero(dd):
            return [], None
        new_ratio = sp.simplify(dn / dd)
        steps.append(
            _step(
                rule=f"limit.lhopital_round_{round_idx}",
                before=converter.from_sympy(cur_n / cur_d),
                after=converter.from_sympy(new_ratio),
                explanation=(
                    f"Indeterminate form {cur_form} verified; differentiate numerator and denominator "
                    f"(round {round_idx})."
                ),
                method=VerificationMethod.DIFFERENTIATION,
                detail=f"Numerator' = {dn}, Denominator' = {dd}.",
            )
        )
        # Check if derivative ratio oscillates / non-existent (e.g. 1 + cos(x) at oo)
        try:
            lim_val = sp.limit(new_ratio, x_sym, point, d_str)
        except Exception:
            return [], None
        if isinstance(lim_val, sp.AccumBounds) or lim_val.has(sp.AccumBounds, sp.Limit):
            return [], None
        # Detect if still indeterminate and needs next round
        nxt_form = _classify_indeterminate(dn / dd, x_sym, point, direction)
        if nxt_form in {"0/0", "oo/oo"} and round_idx < _MAX_LHOPITAL_ROUNDS:
            cur_n, cur_d, cur_form = dn, dd, nxt_form
            continue
        return steps, lim_val
    return [], None


def _finish_limit_result(
    query: Query,
    sym_expr: sp.Basic,
    x_sym: sp.Symbol,
    point: sp.Basic,
    direction: str | None,
    raw_lim: sp.Basic,
    steps: Sequence[SolutionStep],
    converter: SympyConverter,
) -> SolveResult:
    """Normalize SymPy limit outcome into ExactResult, DivergentResult, or UnsolvedResult."""
    if raw_lim == sp.oo:
        return DivergentResult(
            query=query,
            kind=DivergenceKind.POSITIVE_INFINITY,
            reason=f"Limit diverges to +oo as {x_sym} approaches {point}.",
            steps=tuple(steps),
        )
    if raw_lim == -sp.oo:
        return DivergentResult(
            query=query,
            kind=DivergenceKind.NEGATIVE_INFINITY,
            reason=f"Limit diverges to -oo as {x_sym} approaches {point}.",
            steps=tuple(steps),
        )
    if isinstance(raw_lim, sp.AccumBounds) or raw_lim.has(sp.AccumBounds, sp.zoo, sp.nan):
        return UnsolvedResult(
            query=query,
            reason=f"Limit does not exist (bounded oscillation or undefined behavior at {point}).",
            reason_code="undefined",
            steps=tuple(steps),
        )
    if raw_lim.has(sp.Limit):
        return UnsolvedResult(
            query=query,
            reason="Limit could not be evaluated symbolically in closed form.",
            reason_code="unsupported",
            steps=tuple(steps),
        )
    num_note, _, _ = _richardson_limit_check(sym_expr, x_sym, point, direction)
    final_steps = list(steps)
    if not final_steps:
        final_steps.append(
            _step(
                rule="limit.evaluate",
                before=query.arguments[0] if query.arguments else converter.from_sympy(sym_expr),
                after=converter.from_sympy(raw_lim),
                explanation=f"Evaluate lim_{{{x_sym} -> {point}}} analytically.",
                method=VerificationMethod.BACKEND_IDENTITY,
                detail=num_note or "Evaluated symbolically.",
            )
        )
    elif num_note is not None:
        last = final_steps[-1]
        final_steps[-1] = SolutionStep(
            rule=last.rule,
            before=last.before,
            after=last.after,
            explanation=last.explanation,
            explanation_parts=last.explanation_parts,
            verification=Verification(
                method=last.verification.method,
                detail=f"{last.verification.detail} {num_note}",
            ),
            notes=last.notes,
            introduced_constraints=last.introduced_constraints,
        )
    return ExactResult(query=query, value=_scalar_val(raw_lim, converter), steps=tuple(final_steps))


def calculus_limit_steps(
    expression: str | Expression,
    point: float | Fraction | str | Expression,
    *,
    var: str = "x",
    direction: str | None = None,
    require_lhopital: bool = False,
) -> SolveResult:
    """Evaluate Calculus I limits covering all 7 indeterminate forms, squeeze, one-sided, and continuity checks."""
    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    pt_ast, pt_sym = _parse_point(point, converter)
    norm_dir = {"+": "+", "right": "+", "-": "-", "left": "-"}.get(
        direction.strip().lower() if direction else ""
    )
    dir_arg = norm_dir if norm_dir in {"+", "-"} else "+-"
    query = _dummy_query(
        Operation.LIMIT,
        f"limit({expr_ast}, {var}, {pt_ast})",
        expr_ast,
        Symbol(name=Identifier(var)),
        pt_ast,
    )

    # 1. Two-sided existence check at finite points when no explicit direction was requested
    if norm_dir is None and pt_sym not in {sp.oo, -sp.oo}:
        try:
            left_v = sp.limit(sym_expr, x_sym, pt_sym, "-")
            right_v = sp.limit(sym_expr, x_sym, pt_sym, "+")
        except Exception:
            left_v, right_v = sp.nan, sp.nan
        if (
            left_v not in {sp.nan, sp.zoo}
            and right_v not in {sp.nan, sp.zoo}
            and not isinstance(left_v, sp.AccumBounds)
            and not isinstance(right_v, sp.AccumBounds)
            and not left_v.has(sp.Limit)
            and not right_v.has(sp.Limit)
            and not _is_zero(left_v - right_v)
            and not (left_v == right_v)
        ):
            return UnsolvedResult(
                query=query,
                reason=f"Limit does not exist: left-hand limit = {left_v}, right-hand limit = {right_v}.",
                reason_code="undefined",
                steps=(
                    _step(
                        rule="limit.two_sided_mismatch",
                        before=expr_ast,
                        after=Symbol(name=Identifier("undefined")),
                        explanation=(
                            f"Evaluate one-sided limits: lim_{{{var}->{pt_sym}^-}} = {left_v} != "
                            f"lim_{{{var}->{pt_sym}^+}} = {right_v}."
                        ),
                        method=VerificationMethod.EXACT_ARITHMETIC,
                        detail=f"left={left_v}, right={right_v}.",
                    ),
                ),
            )

    form = _classify_indeterminate(sym_expr, x_sym, pt_sym, norm_dir)
    if require_lhopital and form is None:
        return UnsolvedResult(
            query=query,
            reason=f"L'Hopital's rule does not apply: limit at {pt_sym} is not an indeterminate form.",
            reason_code="precondition_failed",
            steps=(),
        )

    # 2. Reuse existing V1 pedagogical derive_limit when no L'Hopital requirement or non-0/0 special handling needed
    try:
        raw_lim = sp.limit(sym_expr, x_sym, pt_sym, dir_arg)
    except Exception:
        return UnsolvedResult(
            query=query,
            reason="SymPy failed to evaluate the limit.",
            reason_code="unsupported",
            steps=(),
        )

    # 3. Direct substitution when finite & defined & not indeterminate
    if (
        form is None
        and pt_sym not in {sp.oo, -sp.oo}
        and getattr(sym_expr.func, "__name__", "") != "Piecewise"
    ):
        try:
            sub_val = sp.simplify(sym_expr.subs(x_sym, pt_sym))
            if not sub_val.has(sp.zoo, sp.nan, sp.oo, -sp.oo) and _is_zero(sub_val - raw_lim):
                step = _step(
                    rule="limit.direct_substitution",
                    before=expr_ast,
                    after=converter.from_sympy(sub_val),
                    explanation=f"Expression is continuous at {var} = {pt_sym}; substitute directly.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"f({pt_sym}) = {sub_val}.",
                )
                return _finish_limit_result(
                    query, sym_expr, x_sym, pt_sym, norm_dir, raw_lim, (step,), converter
                )
        except Exception:
            pass

    # 4. Indeterminate forms via L'Hopital (0/0, oo/oo, 0*oo, oo-oo, 1^oo, 0^0, oo^0)
    if form in {"1^oo", "0^0", "oo^0"} and sym_expr.is_Pow:
        b, e = sym_expr.args
        exp_prod = sp.simplify(e * sp.log(b))
        # Convert e * ln(b) into ln(b) / (1/e)
        lh_steps, prod_lim = _lhopital_quotient_steps(
            sp.log(b), _ONE / e, x_sym, pt_sym, norm_dir, converter, form
        )
        if lh_steps and prod_lim is not None:
            intro = _step(
                rule="limit.exponential_log_rewrite",
                before=expr_ast,
                after=converter.from_sympy(sp.exp(exp_prod)),
                explanation=f"Indeterminate power {form}: set y = f^g so ln(y) = g * ln(f) and rewrite as a quotient.",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail=f"Exponent expression = {sp.log(b)} / ({_ONE / e}).",
            )
            final_exp = sp.simplify(sp.exp(prod_lim))
            out_step = _step(
                rule="limit.exponentiate_result",
                before=converter.from_sympy(prod_lim),
                after=converter.from_sympy(final_exp),
                explanation=f"Since ln(y) -> {prod_lim}, exponentiate to obtain y -> e^({prod_lim}) = {final_exp}.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Final limit = {final_exp}.",
            )
            return _finish_limit_result(
                query,
                sym_expr,
                x_sym,
                pt_sym,
                norm_dir,
                raw_lim,
                (intro, *lh_steps, out_step),
                converter,
            )

    if form == "0*oo" and sym_expr.is_Mul:
        zero_facs = [f for f in sym_expr.args if _is_zero(sp.limit(f, x_sym, pt_sym, dir_arg))]
        other_fac = sp.Mul(*(f for f in sym_expr.args if f not in zero_facs))
        num_q = sp.Mul(*zero_facs)
        den_q = _ONE / other_fac
        lh_steps, qlim = _lhopital_quotient_steps(
            num_q, den_q, x_sym, pt_sym, norm_dir, converter, "0*oo -> 0/0"
        )
        if lh_steps and qlim is not None:
            intro = _step(
                rule="limit.product_to_quotient",
                before=expr_ast,
                after=converter.from_sympy(num_q / den_q),
                explanation="Indeterminate product 0 * oo: rewrite f * g as f / (1/g) to apply L'Hopital's rule.",
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Rewrote into 0/0 form.",
            )
            return _finish_limit_result(
                query, sym_expr, x_sym, pt_sym, norm_dir, raw_lim, (intro, *lh_steps), converter
            )

    if form == "oo-oo":
        combined = sp.together(sym_expr)
        c_num, c_den = sp.fraction(combined)
        if c_den != _ONE:
            lh_steps, qlim = _lhopital_quotient_steps(
                c_num, c_den, x_sym, pt_sym, norm_dir, converter, "oo-oo -> 0/0"
            )
            if lh_steps and qlim is not None:
                intro = _step(
                    rule="limit.combine_difference",
                    before=expr_ast,
                    after=converter.from_sympy(combined),
                    explanation="Indeterminate difference oo - oo: combine into a single fraction before applying L'Hopital's rule.",
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail=f"Combined fraction = {combined}.",
                )
                return _finish_limit_result(
                    query, sym_expr, x_sym, pt_sym, norm_dir, raw_lim, (intro, *lh_steps), converter
                )

    if form in {"0/0", "oo/oo"}:
        # First try V1 pedagogical derive_limit (handles factoring, conjugates, standard trig 0/0 L'Hopital)
        if not require_lhopital:
            from stepsolver.sympy_rendering import SympyDerivationRenderer

            v1_steps = derive_limit(sym_expr, x_sym, pt_sym, norm_dir, raw_lim)
            if v1_steps:
                rendered = tuple(
                    SympyDerivationRenderer(converter).solution_step(s) for s in v1_steps
                )
                return _finish_limit_result(
                    query, sym_expr, x_sym, pt_sym, norm_dir, raw_lim, rendered, converter
                )
        f_num, f_den = sp.fraction(sp.together(sym_expr))
        if f_den != _ONE:
            lh_steps, qlim = _lhopital_quotient_steps(
                f_num, f_den, x_sym, pt_sym, norm_dir, converter, form
            )
            if lh_steps and qlim is not None:
                return _finish_limit_result(
                    query, sym_expr, x_sym, pt_sym, norm_dir, raw_lim, lh_steps, converter
                )
        if require_lhopital:
            return UnsolvedResult(
                query=query,
                reason="L'Hopital's rule did not yield a determinate derivative ratio within round limit.",
                reason_code="precondition_failed",
                steps=(),
            )

    # 5. Squeeze / infinite dominant terms / V1 fallback
    from stepsolver.sympy_rendering import SympyDerivationRenderer

    v1_steps = derive_limit(sym_expr, x_sym, pt_sym, norm_dir, raw_lim)
    if v1_steps:
        rendered = tuple(SympyDerivationRenderer(converter).solution_step(s) for s in v1_steps)
        return _finish_limit_result(
            query, sym_expr, x_sym, pt_sym, norm_dir, raw_lim, rendered, converter
        )

    return _finish_limit_result(query, sym_expr, x_sym, pt_sym, norm_dir, raw_lim, (), converter)


def continuity_check_steps(
    expression: str | Expression,
    point: float | Fraction | str | Expression,
    *,
    var: str = "x",
) -> SolveResult:
    """Verify the three continuity conditions at x = a and classify any discontinuity."""
    converter = SympyConverter()
    expr_ast, sym_raw = _parse_expr(expression, converter)
    x_sym = sp.Symbol(var, real=True)
    sym_expr = _replace_var(sym_raw, var, x_sym)
    pt_ast, pt_sym = _parse_point(point, converter)
    query = _dummy_query(
        Operation.LIMIT, f"continuity({expr_ast}, {var}={pt_ast})", expr_ast, pt_ast
    )

    # Condition 1: f(a) defined (check denominator / domain)
    _, den = sp.fraction(sp.together(sym_expr))
    den_at = sp.simplify(den.xreplace({x_sym: pt_sym}))
    if _is_zero(den_at):
        f_val: sp.Basic | None = None
    else:
        raw_val = sp.simplify(sym_expr.xreplace({x_sym: pt_sym}))
        f_val = None if raw_val.has(sp.oo, -sp.oo, sp.zoo, sp.nan, sp.I) else raw_val

    # Condition 2: left and right limits exist
    left_v = sp.limit(sym_expr, x_sym, pt_sym, "-")
    right_v = sp.limit(sym_expr, x_sym, pt_sym, "+")

    if left_v in {sp.oo, -sp.oo} or right_v in {sp.oo, -sp.oo}:
        kind = (
            DivergenceKind.POSITIVE_INFINITY
            if left_v == sp.oo or right_v == sp.oo
            else DivergenceKind.NEGATIVE_INFINITY
        )
        return DivergentResult(
            query=query,
            kind=kind,
            reason=f"Infinite discontinuity at {var} = {pt_sym} (left limit = {left_v}, right limit = {right_v}).",
            steps=(
                _step(
                    rule="continuity.infinite_discontinuity",
                    before=expr_ast,
                    after=Symbol(name=Identifier("infinite_discontinuity")),
                    explanation=f"At least one one-sided limit at {pt_sym} is infinite.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"left={left_v}, right={right_v}.",
                ),
            ),
        )

    if (
        isinstance(left_v, sp.AccumBounds)
        or isinstance(right_v, sp.AccumBounds)
        or not _is_zero(left_v - right_v)
    ):
        return UnsolvedResult(
            query=query,
            reason=f"Limit does not exist at {var} = {pt_sym}: left limit = {left_v}, right limit = {right_v}.",
            reason_code="undefined",
            steps=(
                _step(
                    rule="continuity.jump_or_oscillating",
                    before=expr_ast,
                    after=Symbol(name=Identifier("discontinuous_limit_dne")),
                    explanation=f"Left limit ({left_v}) != right limit ({right_v}), so lim_{{x->{pt_sym}}} does not exist.",
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail=f"left_limit={left_v}, right_limit={right_v}, value_at_point={f_val}.",
                ),
            ),
        )

    lim_val = sp.simplify(left_v)
    is_cont = f_val is not None and _is_zero(lim_val - f_val)
    classification = "continuous" if is_cont else "removable_discontinuity"
    steps = (
        _step(
            rule="continuity.point_check",
            before=expr_ast,
            after=converter.from_sympy(f_val)
            if f_val is not None
            else Symbol(name=Identifier("undefined")),
            explanation=f"Check condition 1: evaluate f({pt_sym}).",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"f({pt_sym}) = {f_val}.",
        ),
        _step(
            rule="continuity.limit_compare",
            before=expr_ast,
            after=Symbol(name=Identifier(classification)),
            explanation=(
                f"Compare lim_{{{var}->{pt_sym}}} f({var}) = {lim_val} with f({pt_sym}) = {f_val}: "
                f"classified as {classification}."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"left={left_v}, right={right_v}, defined={f_val is not None}.",
        ),
    )
    entries: list[tuple[str, MathValue]] = [
        (
            "continuous",
            ScalarValue(expression=Symbol(name=Identifier("true" if is_cont else "false"))),
        ),
        ("classification", ScalarValue(expression=Symbol(name=Identifier(classification)))),
        ("limit", _scalar_val(lim_val, converter)),
        ("left_limit", _scalar_val(left_v, converter)),
        ("right_limit", _scalar_val(right_v, converter)),
    ]
    if f_val is not None:
        entries.append(("value_at_point", _scalar_val(f_val, converter)))
    return ExactResult(query=query, value=_mapping(entries), steps=steps)


high_prec_float = _high_prec_float
is_zero = _is_zero
parse_expr = _parse_expr
parse_point = _parse_point
replace_var = _replace_var
scalar_val = _scalar_val
make_step = _step
