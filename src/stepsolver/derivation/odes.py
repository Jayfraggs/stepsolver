"""Part 22 Differential Equations: 1st/2nd-order analytic classifiers, IVPs, and Euler/RK4 numerics."""

from __future__ import annotations

import re
from collections.abc import Sequence
from fractions import Fraction
from typing import cast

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
from stepsolver.results import (
    ExactResult,
    MappingEntry,
    MappingValue,
    MathValue,
    ScalarValue,
    SolutionStep,
    SolveResult,
    UnsolvedResult,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

_METHOD_PATTERNS: tuple[tuple[str, str], ...] = (
    ("separable", "1st_order_separable"),
    ("1st_linear", "1st_order_linear_integrating_factor"),
    ("1st_exact", "1st_order_exact"),
    ("1st_homogeneous", "1st_order_homogeneous_substitution"),
    ("Bernoulli", "1st_order_bernoulli"),
    ("nth_linear_constant_coeff_homogeneous", "2nd_order_constant_coeff_homogeneous"),
    ("nth_linear_constant_coeff_undetermined_coefficients", "2nd_order_undetermined_coefficients"),
    ("nth_linear_constant_coeff_variation_of_parameters", "2nd_order_variation_of_parameters"),
)


def _dummy_dsolve_query(source: str, *args: Expression) -> Query:
    return Query(operation=Operation.DSOLVE, arguments=args, source=source)


def _mapping(pairs: list[tuple[str, MathValue]]) -> MappingValue:
    return MappingValue(
        entries=tuple(MappingEntry(key=Symbol(name=Identifier(k)), value=v) for k, v in pairs)
    )


def _normalize_ode_text(raw: str, func_name: str, var: str) -> str:
    """Rewrite compact textbook ODE notation (y'', y', dy/dx) to diff(y(x), x[, 2])."""
    text = raw.strip()
    text = re.sub(
        rf"\bd\^2\s*{func_name}\s*/\s*d{var}\^2\b", f"diff({func_name}({var}), {var}, 2)", text
    )
    text = re.sub(rf"\bd{func_name}\s*/\s*d{var}\b", f"diff({func_name}({var}), {var})", text)
    text = re.sub(rf"\b{func_name}''", f"diff({func_name}({var}), {var}, 2)", text)
    text = re.sub(rf"\b{func_name}'", f"diff({func_name}({var}), {var})", text)
    # Upgrade standalone y (not followed by parenthesis or identifier char) to y(x) when y' or diff(y(x),x) present
    text = re.sub(rf"\b{func_name}(?!\s*\()", f"{func_name}({var})", text)
    if "=" not in text:
        text = f"{text} = 0"
    return text


def _classify_ode_method(hints: tuple[str, ...], order: int) -> str | None:
    joined = ",".join(hints)
    for prefix, label in _METHOD_PATTERNS:
        if any(h.startswith(prefix) for h in hints) or prefix in joined:
            return label
    if order in {1, 2} and "linear" in joined:
        return f"{order}_order_linear"
    return None


def _solve_raw_ode(
    ode_in: str | Expression,
    func_name: str,
    var: str,
    converter: SympyConverter,
) -> tuple[Expression, sp.Equality, sp.Basic, int, str, sp.Equality] | UnsolvedResult:
    norm_str = (
        _normalize_ode_text(ode_in, func_name, var) if isinstance(ode_in, str) else str(ode_in)
    )
    expr_ast, sym_raw = _parse_expr(norm_str, converter)
    query = _dummy_dsolve_query(f"dsolve({expr_ast})", expr_ast)
    if not isinstance(sym_raw, sp.Equality):
        return UnsolvedResult(
            query=query,
            reason="ODE input must be an equation (e.g. y' + y = 0).",
            reason_code="unsupported",
            steps=(),
        )
    x_sym = sp.Symbol(var, real=True)
    y_fn = sp.Function(func_name)(x_sym)
    eq_raw = sym_raw.xreplace({sp.Symbol(var, real=True): x_sym, sp.Symbol(var): x_sym})
    if not isinstance(eq_raw, sp.Equality):
        return UnsolvedResult(
            query=query,
            reason="Equation evaluated trivially or has no unknown function y(x).",
            reason_code="unsupported",
            steps=(),
        )
    eq = eq_raw
    residual_raw = eq.lhs - eq.rhs
    try:
        order = sp.ode_order(residual_raw, y_fn)
    except Exception:
        return UnsolvedResult(
            query=query,
            reason="Could not parse ODE order.",
            reason_code="unsupported",
            steps=(),
        )
    if order == 2:
        # Reject nonlinear 2nd-order ODEs upfront (prevents SymPy Lie-group classification hangs)
        dy1 = sp.diff(y_fn, x_sym)
        dy2 = sp.diff(y_fn, x_sym, 2)
        dep_vars = (y_fn, dy1, dy2)
        if any(
            not _is_zero(sp.diff(sp.diff(residual_raw, u), v)) for u in dep_vars for v in dep_vars
        ):
            return UnsolvedResult(
                query=query,
                reason="Nonlinear second-order ODEs are outside supported linear constant-coefficient scope.",
                reason_code="unsupported",
                steps=(),
            )
    from stepsolver.ode_classifier import cached_checkodesol, solve_ode_fast

    try:
        sol_raw, classified = solve_ode_fast(eq, y_fn)
    except Exception:
        return UnsolvedResult(
            query=query, reason="Symbolic ODE solver failed.", reason_code="unsupported", steps=()
        )
    method_label: str | None
    if classified is not None:
        method_label = _classify_ode_method((classified.hint,), order) or classified.method_label
    else:
        try:
            hints = sp.classify_ode(eq, y_fn)
        except Exception:
            hints = ()
        method_label = _classify_ode_method(hints, order)
    if not method_label or order not in {1, 2}:
        return UnsolvedResult(
            query=query,
            reason=f"Unsupported ODE family (order={order}).",
            reason_code="unsupported",
            steps=(),
        )
    if not isinstance(sol_raw, sp.Equality):
        return UnsolvedResult(
            query=query,
            reason="ODE did not resolve to an explicit y(x) = ... equation.",
            reason_code="unsupported",
            steps=(),
        )
    verified, residual = cached_checkodesol(eq, sol_raw, y_fn)
    if not verified or not isinstance(residual, sp.Basic) or not _is_zero(residual):
        return UnsolvedResult(
            query=query,
            reason="Candidate ODE solution failed substitution residual check.",
            reason_code="unsupported",
            steps=(),
        )
    return expr_ast, eq, y_fn, order, method_label, sol_raw


def solve_ode_steps(
    ode_in: str | Expression,
    *,
    func_name: str = "y",
    var: str = "x",
) -> SolveResult:
    """Solve supported 1st/2nd-order ODEs with classification, steps, and substitution check."""
    parsed = _solve_raw_ode(ode_in, func_name, var, SympyConverter())
    if isinstance(parsed, UnsolvedResult):
        return parsed
    expr_ast, _eq, _y_fn, order, method_label, sol_eq = parsed
    converter = SympyConverter()
    query = _dummy_dsolve_query(f"dsolve({expr_ast})", expr_ast)
    rhs_expr = sp.simplify(sol_eq.rhs)
    steps: list[SolutionStep] = [
        _step(
            rule="ode.classify",
            before=expr_ast,
            after=Symbol(name=Identifier(method_label)),
            explanation=f"Classify order-{order} ODE as {method_label.replace('_', ' ')}.",
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail=f"Order = {order}, method = {method_label}.",
        ),
        _step(
            rule="ode.solve_family",
            before=expr_ast,
            after=converter.from_sympy(rhs_expr),
            explanation=f"Apply the {method_label.replace('_', ' ')} method to obtain general solution {func_name}({var}).",
            method=VerificationMethod.DIFFERENTIATION,
            detail=f"{func_name}({var}) = {rhs_expr}.",
        ),
        _step(
            rule="ode.verify_substitution",
            before=converter.from_sympy(rhs_expr),
            after=Symbol(name=Identifier("0")),
            explanation="Substitute the general solution family back into the ODE and verify zero residual.",
            method=VerificationMethod.SUBSTITUTION,
            detail="checkodesol confirmed residual = 0 identically.",
        ),
    ]
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("method", ScalarValue(expression=Symbol(name=Identifier(method_label)))),
                ("order", _scalar_val(sp.Integer(order), converter)),
                ("solution", _scalar_val(rhs_expr, converter)),
            ]
        ),
        steps=tuple(steps),
    )


def solve_ode_ivp_steps(
    ode_in: str | Expression,
    initial_conditions: Sequence[tuple[float | Fraction | str, float | Fraction | str]],
    *,
    func_name: str = "y",
    var: str = "x",
) -> SolveResult:
    """Solve ODE IVP: find C1[, C2] from y(x0)=y0[, y'(x0)=y1] and substitute back."""
    converter = SympyConverter()
    parsed = _solve_raw_ode(ode_in, func_name, var, converter)
    if isinstance(parsed, UnsolvedResult):
        return parsed
    expr_ast, eq, y_fn, order, method_label, sol_eq = parsed
    query = _dummy_dsolve_query(f"ivp({expr_ast})", expr_ast)
    if len(initial_conditions) != order:
        return UnsolvedResult(
            query=query,
            reason=f"Order-{order} ODE requires {order} initial condition(s), got {len(initial_conditions)}.",
            reason_code="unsupported",
            steps=(),
        )
    x_sym = sp.Symbol(var, real=True)
    y_gen = sp.simplify(sol_eq.rhs)
    consts = sorted(
        (s for s in y_gen.free_symbols if str(s).startswith("C")),
        key=lambda s: str(s),
    )
    if len(consts) != order:
        return UnsolvedResult(
            query=query,
            reason="Could not isolate expected number of arbitrary constants C_i.",
            reason_code="unsupported",
            steps=(),
        )
    cond_eqs: list[sp.Equality] = []
    cur_expr = y_gen
    for k, (x_raw, y_raw) in enumerate(initial_conditions):
        if k > 0:
            cur_expr = sp.simplify(sp.diff(cur_expr, x_sym))
        _, x0 = _parse_point(x_raw, converter)
        _, y0 = _parse_point(y_raw, converter)
        cond_eqs.append(sp.Eq(cur_expr.xreplace({x_sym: x0}), y0))

    solved_obj: object = sp.solve(cond_eqs, *consts, dict=True)
    if not isinstance(solved_obj, list) or not solved_obj or not isinstance(solved_obj[0], dict):
        return UnsolvedResult(
            query=query,
            reason="Could not solve uniquely for initial-value constants C_i.",
            reason_code="undefined",
            steps=(),
        )
    const_map = cast("dict[sp.Basic, sp.Basic]", solved_obj[0])
    particular = sp.simplify(y_gen.xreplace(const_map))
    part_eq = sp.Eq(y_fn, particular)
    ok_ode, res_ode = sp.checkodesol(eq, part_eq, y_fn)
    res_basic = sp.Integer(res_ode) if isinstance(res_ode, int) else res_ode
    if ok_ode is not True or not _is_zero(res_basic):
        return UnsolvedResult(
            query=query,
            reason="Particular solution failed ODE residual check.",
            reason_code="unsupported",
            steps=(),
        )
    step1 = _step(
        rule="ode.general_family",
        before=expr_ast,
        after=converter.from_sympy(y_gen),
        explanation=f"Solve {method_label.replace('_', ' ')} general family y({var}).",
        method=VerificationMethod.DIFFERENTIATION,
        detail=f"General family: {y_gen}.",
    )
    step2 = _step(
        rule="ode.solve_ivp_constants",
        before=converter.from_sympy(y_gen),
        after=converter.from_sympy(particular),
        explanation="Apply initial condition(s) to determine constants and verify residual = 0.",
        method=VerificationMethod.SUBSTITUTION,
        detail=f"Constants: {const_map}; particular y({var}) = {particular}.",
    )
    return ExactResult(
        query=query,
        value=_scalar_val(particular, converter),
        steps=(step1, step2),
    )


def euler_rk4_steps(
    rhs_expr: str | Expression,
    x0: float,
    y0: float,
    x_end: float,
    step_size: float,
    *,
    method: str = "rk4",
    x_var: str = "x",
    y_var: str = "y",
) -> SolveResult:
    """Numerically integrate y' = f(x, y) via Euler (O(h)) or RK4 (O(h^4)), labelled approximate."""
    converter = SympyConverter()
    rhs_ast, rhs_raw = _parse_expr(rhs_expr, converter)
    x_sym = sp.Symbol(x_var, real=True)
    y_sym = sp.Symbol(y_var, real=True)
    f_expr = _replace_var(_replace_var(rhs_raw, x_var, x_sym), y_var, y_sym)
    query = _dummy_dsolve_query(f"{method}({rhs_ast}, {x0}, {y0}, {x_end}, h={step_size})", rhs_ast)

    norm_m = method.strip().lower()
    if norm_m not in {"euler", "rk4"} or step_size <= 0 or x_end <= x0:
        return UnsolvedResult(
            query=query,
            reason="Requires method in {'euler','rk4'}, step_size > 0, and x_end > x0.",
            reason_code="unsupported",
            steps=(),
        )

    def f_num(xv: float, yv: float) -> float:
        val = _high_prec_float(f_expr.xreplace({x_sym: sp.Float(xv, 20), y_sym: sp.Float(yv, 20)}))
        if val is None:
            msg = f"Non-finite slope evaluated at ({xv}, {yv})."
            raise ValueError(msg)
        return val

    n_steps = max(1, round((x_end - x0) / step_size))
    h = (x_end - x0) / n_steps
    xv, yv = float(x0), float(y0)
    try:
        for _ in range(n_steps):
            if norm_m == "euler":
                yv = yv + h * f_num(xv, yv)
            else:
                k1 = f_num(xv, yv)
                k2 = f_num(xv + 0.5 * h, yv + 0.5 * h * k1)
                k3 = f_num(xv + 0.5 * h, yv + 0.5 * h * k2)
                k4 = f_num(xv + h, yv + h * k3)
                yv = yv + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            xv = xv + h
    except ValueError as exc:
        return UnsolvedResult(query=query, reason=str(exc), reason_code="undefined", steps=())

    order_note = (
        f"Euler method global error O(h) with h={h:.6g} across {n_steps} step(s) (approximate)."
        if norm_m == "euler"
        else f"RK4 method global error O(h^4) with h={h:.6g} across {n_steps} step(s) (approximate)."
    )
    approx_ast = ApproximateNumber(text=f"{yv:.12g}")
    step = _step(
        rule=f"ode.numeric_{norm_m}",
        before=rhs_ast,
        after=approx_ast,
        explanation=f"March from ({x0}, {y0}) to x = {x_end} in {n_steps} step(s) using {norm_m.upper()}.",
        method=VerificationMethod.NUMERIC_SAMPLING,
        detail=order_note,
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("status", ScalarValue(expression=Symbol(name=Identifier("approximate")))),
                ("method", ScalarValue(expression=Symbol(name=Identifier(norm_m)))),
                ("step_size", ScalarValue(expression=ApproximateNumber(text=f"{h:.12g}"))),
                ("n_steps", _scalar_val(sp.Integer(n_steps), converter)),
                ("final_y", ScalarValue(expression=approx_ast)),
            ]
        ),
        steps=(step,),
    )
