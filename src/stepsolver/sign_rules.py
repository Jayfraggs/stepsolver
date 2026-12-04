"""Algebraic, calculus, and case-splitting rules for ``sign(u)`` and piecewise ``abs(u)``."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise, product

import sympy as sp

from stepsolver.ast import SolutionDomain
from stepsolver.certified import (
    SymbolicSign,
    certified_constant_sign,
    certified_is_zero,
    symbolic_sign,
)
from stepsolver.errors import SignUndecidableError
from stepsolver.sympy_equivalence import expressions_equivalent

_ODD_POW_MIN = 3
_PAIR = 2
_MAX_SIGN_CASE_ARGS = 2
_EVAL_DIGITS = 40


@dataclass(frozen=True, slots=True)
class DefinitePiece:
    """One piecewise-smooth subinterval from splitting a definite integral at sign/abs roots."""

    lower: sp.Basic
    upper: sp.Basic
    rewritten_integrand: sp.Basic
    value: sp.Basic
    conditions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SignCaseBranch:
    """One branch in the ``{g > 0, g = 0, g < 0}`` case-split of an equation or inequality."""

    condition_description: str
    region: sp.Set
    substituted_target: sp.Basic
    branch_solution: sp.Set


def _simplify_sign_complex(arg: sp.Basic) -> sp.Basic:
    if not arg.free_symbols:
        is_zero = certified_is_zero(arg)
        if is_zero is True:
            return sp.Integer(0)
        if is_zero is False:
            return sp.simplify(arg / sp.Abs(arg))
    return arg if arg.func is sp.sign else sp.sign(arg)


def _simplify_sign_node(
    arg: sp.Basic,
    domain: SolutionDomain | None,
) -> sp.Basic:
    if domain is SolutionDomain.COMPLEX or (domain is None and arg.has(sp.I)):
        return _simplify_sign_complex(arg)

    if not arg.free_symbols:
        const_sign = certified_constant_sign(arg)
        if const_sign is None:
            msg = f"Cannot certify the sign of constant expression: {arg}"
            raise SignUndecidableError(msg)
        return sp.Integer(const_sign)

    if arg.func is sp.sign:
        return arg

    sym_s = symbolic_sign(arg, real_symbols=True)
    sign_map = {
        SymbolicSign.POSITIVE: sp.Integer(1),
        SymbolicSign.NEGATIVE: sp.Integer(-1),
        SymbolicSign.ZERO: sp.Integer(0),
    }
    if sym_s in sign_map:
        return sign_map[sym_s]
    return -sp.sign(-arg) if arg.could_extract_minus_sign() else sp.sign(arg)


def _collapse_sign_abs_mul(mul_expr: sp.Basic) -> sp.Basic:
    factors = list(mul_expr.args)
    sign_indices = [
        (i, f.args[0]) for i, f in enumerate(factors) if f.func is sp.sign and len(f.args) == 1
    ]
    abs_indices = [
        (i, f.args[0]) for i, f in enumerate(factors) if f.func is sp.Abs and len(f.args) == 1
    ]
    used: set[int] = set()
    extras: list[sp.Basic] = []
    for s_idx, s_arg in sign_indices:
        if s_idx in used:
            continue
        for a_idx, a_arg in abs_indices:
            if a_idx in used:
                continue
            if expressions_equivalent(s_arg, a_arg) or expressions_equivalent(s_arg, -a_arg):
                used.add(s_idx)
                used.add(a_idx)
                extras.append(s_arg)
                break
    if not used:
        return mul_expr
    remaining = [f for i, f in enumerate(factors) if i not in used]
    return sp.Mul(*remaining, *extras)


def _collapse_sign_pow(pow_expr: sp.Basic) -> sp.Basic:
    if len(pow_expr.args) != _PAIR:
        return pow_expr
    base, exponent = pow_expr.args
    if base.func is not sp.sign or len(base.args) != 1 or not isinstance(exponent, sp.Integer):
        return pow_expr
    exp_int = int(exponent)
    if exp_int >= _ODD_POW_MIN and exp_int % 2 == 1:
        return base
    if exp_int >= _PAIR and exp_int % 2 == 0:
        sym_s = symbolic_sign(base.args[0], real_symbols=True)
        if sym_s in {SymbolicSign.POSITIVE, SymbolicSign.NEGATIVE, SymbolicSign.NONZERO}:
            return sp.Integer(1)
    return pow_expr


def _is_sign_atom(node: sp.Basic) -> bool:
    return node.func is sp.sign


def _is_sign_pow(node: sp.Basic) -> bool:
    return node.func is sp.Pow and len(node.args) == _PAIR and node.args[0].func is sp.sign


def _is_mul_expr(node: sp.Basic) -> bool:
    return node.func is sp.Mul


def simplify_sign_expression(
    expr: sp.Basic,
    domain: SolutionDomain | None = None,
) -> sp.Basic:
    """Simplify expressions containing ``sign(u)`` under REAL or COMPLEX semantics."""
    if not expr.has(sp.sign):
        return expr

    def _replace_sign(node: sp.Basic) -> sp.Basic:
        return _simplify_sign_node(node.args[0], domain) if len(node.args) == 1 else node

    current = expr.replace(_is_sign_atom, _replace_sign)
    current = current.replace(_is_sign_pow, _collapse_sign_pow)
    if current.has(sp.sign) and current.has(sp.Abs):
        current = current.replace(_is_mul_expr, _collapse_sign_abs_mul)
    if current.has(sp.sign):
        current = sp.simplify(current)
    return current


def differentiate_with_sign(
    expression: sp.Basic,
    variable: sp.Symbol,
    order: int = 1,
) -> sp.Basic:
    """Differentiate on intervals where sign(...) arguments are nonzero (no DiracDelta)."""
    if not expression.has(sp.sign):
        return sp.diff(expression, variable, order)
    current = expression
    delta_cls = sp.DiracDelta

    def _is_dirac(node: sp.Basic) -> bool:
        return node.func is delta_cls

    def _zero_node(_node: sp.Basic) -> sp.Basic:
        return sp.Integer(0)

    for _ in range(order):
        raw = sp.diff(current, variable)
        current = sp.simplify(raw.replace(_is_dirac, _zero_node))
    return current


def sign_nonzero_arguments(expression: sp.Basic, variable: sp.Symbol) -> tuple[sp.Basic, ...]:
    """Return distinct variable-dependent arguments passed to ``sign(...)``."""
    seen: list[sp.Basic] = []
    for atom in sorted(expression.atoms(sp.sign), key=str):
        arg = atom.args[0]
        if arg.has(variable) and arg not in seen:
            seen.append(arg)
    return tuple(seen)


def _linear_slope(expr: sp.Basic, variable: sp.Symbol) -> sp.Basic | None:
    try:
        poly = sp.Poly(expr, variable)
    except (sp.PolynomialError, TypeError, ValueError):
        return None
    if poly.degree() != 1:
        return None
    coeff = poly.coeff_monomial(variable)
    return None if coeff == sp.Integer(0) or coeff.has(variable) else coeff


def _integrate_single_sign_term(term: sp.Basic, variable: sp.Symbol) -> sp.Basic | None:
    sign_atoms = [a for a in term.atoms(sp.sign) if a.has(variable)]
    if len(sign_atoms) != 1:
        return None
    sign_atom = sign_atoms[0]
    u_expr = sign_atom.args[0]
    slope = _linear_slope(u_expr, variable)
    rest = sp.simplify(term / sign_atom)
    if slope is None or rest.has(sp.sign):
        return None
    if not rest.has(variable):
        return rest * sp.Abs(u_expr) / slope
    try:
        k = sp.Poly(rest, variable).degree()
    except (sp.PolynomialError, TypeError, ValueError):
        return None
    ratio = sp.simplify(rest / (u_expr**k)) if k > 0 else variable
    if k <= 0 or ratio.has(variable):
        return None
    return ratio * (u_expr**k) * sp.Abs(u_expr) / (slope * (k + 1))


def integrate_with_sign(integrand: sp.Basic, variable: sp.Symbol) -> sp.Basic | None:
    """Find an elementary antiderivative involving ``abs(u)`` for ``c * u^k * sign(u)``."""
    if not integrand.has(sp.sign):
        return None
    if integrand.func is sp.Add:
        pieces: list[sp.Basic] = []
        for term in integrand.args:
            anti = (
                _integrate_single_sign_term(term, variable)
                if term.has(sp.sign)
                else sp.integrate(term, variable)
            )
            if anti is None or anti.has(sp.Integral):
                return None
            pieces.append(anti)
        return sp.Add(*pieces)
    return _integrate_single_sign_term(integrand, variable)


def _collect_tracked_args(integrand: sp.Basic, variable: sp.Symbol) -> list[sp.Basic]:
    tracked: list[sp.Basic] = []
    for atom in (*integrand.atoms(sp.sign), *integrand.atoms(sp.Abs)):
        arg = atom.args[0]
        if arg.has(variable) and arg not in tracked:
            tracked.append(arg)
    return tracked


def _sorted_breakpoints(
    tracked_args: list[sp.Basic],
    variable: sp.Symbol,
    lo: sp.Basic,
    hi: sp.Basic,
) -> list[sp.Basic] | None:
    open_interval = sp.Interval.open(lo, hi)
    roots: list[sp.Basic] = []
    for arg in tracked_args:
        try:
            sol = sp.solveset(sp.Eq(arg, 0), variable, domain=open_interval)
        except (NotImplementedError, TypeError, ValueError):
            return None
        if isinstance(sol, sp.FiniteSet):
            roots.extend(sol)
        elif sol is not sp.EmptySet:
            return None
    points: list[sp.Basic] = [lo, hi]
    for r in roots:
        if all(certified_is_zero(r - p) is False for p in points):
            points.append(r)
    try:
        points.sort(key=lambda pt: float(complex(str(pt.evalf(_EVAL_DIGITS))).real))
    except (TypeError, ValueError):
        return None
    return points


def _evaluate_split_piece(
    integrand: sp.Basic,
    tracked_args: list[sp.Basic],
    variable: sp.Symbol,
    left_pt: sp.Basic,
    right_pt: sp.Basic,
) -> DefinitePiece | None:
    mid = (left_pt + right_pt) / 2
    subs_map: dict[sp.Basic, sp.Basic] = {}
    conds: list[str] = []
    for arg in tracked_args:
        val_sign = certified_constant_sign(arg.subs(variable, mid))
        if val_sign not in {-1, 1}:
            return None
        subs_map[sp.sign(arg)] = sp.Integer(val_sign)
        subs_map[sp.Abs(arg)] = arg if val_sign == 1 else -arg
        conds.append(f"{arg} {'>' if val_sign == 1 else '<'} 0")
    rewritten = sp.simplify(integrand.subs(subs_map))
    val = sp.integrate(rewritten, (variable, left_pt, right_pt))
    if val.has(sp.Integral, sp.nan, sp.zoo):
        return None
    return DefinitePiece(
        lower=left_pt,
        upper=right_pt,
        rewritten_integrand=rewritten,
        value=sp.simplify(val),
        conditions=tuple(conds),
    )


def definite_integral_with_sign(
    integrand: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
) -> tuple[sp.Basic, tuple[DefinitePiece, ...]] | None:
    """Split a finite definite integral at interior zeros of ``sign(g)`` and ``Abs(g)``."""
    invalid_bounds = (
        not integrand.has(sp.sign, sp.Abs)
        or bool(lower.free_symbols or upper.free_symbols)
        or lower.has(sp.oo, -sp.oo, sp.zoo)
        or upper.has(sp.oo, -sp.oo, sp.zoo)
    )
    span_sign = None if invalid_bounds else certified_constant_sign(upper - lower)
    if span_sign is None:
        return None
    if span_sign == 0:
        return sp.Integer(0), ()
    swapped = span_sign == -1
    lo, hi = (upper, lower) if swapped else (lower, upper)
    tracked = _collect_tracked_args(integrand, variable)
    points = _sorted_breakpoints(tracked, variable, lo, hi) if tracked else None
    if points is None or (len(points) == _PAIR and not integrand.has(sp.sign)):
        return None
    pieces: list[DefinitePiece] = []
    for left_pt, right_pt in pairwise(points):
        piece = _evaluate_split_piece(integrand, tracked, variable, left_pt, right_pt)
        if piece is None:
            return None
        pieces.append(piece)
    total = sp.simplify(sum((p.value for p in pieces), sp.Integer(0)))
    return (sp.simplify(-total) if swapped else total), tuple(pieces)


def _solve_branch_set(
    sub_target: sp.Basic,
    variable: sp.Symbol,
    region: sp.Set,
    *,
    is_equation: bool,
) -> sp.Set | None:
    result: sp.Set | None = None
    if sub_target is sp.true:
        result = region
    elif sub_target is sp.false:
        result = sp.EmptySet
    elif is_equation and isinstance(sub_target, sp.Equality):
        if sp.simplify(sub_target.lhs - sub_target.rhs) == sp.Integer(0):
            result = region
        else:
            try:
                result = sp.solveset(sub_target, variable, domain=region)
            except (NotImplementedError, TypeError, ValueError):
                result = None
    elif not is_equation and isinstance(sub_target, sp.Rel):
        try:
            ineq_sol = sp.solve_univariate_inequality(sub_target, variable, relational=False)
            result = sp.Intersection(ineq_sol, region) if isinstance(ineq_sol, sp.Set) else None
        except (NotImplementedError, TypeError, ValueError):
            result = None
    return result


def _region_for_sign_choice(arg: sp.Basic, choice: int, variable: sp.Symbol) -> sp.Set | None:
    try:
        if choice == 1:
            sol = sp.solve_univariate_inequality(
                sp.Gt(arg, sp.Integer(0)), variable, relational=False
            )
            return sol if isinstance(sol, sp.Set) else None
        if choice == -1:
            sol = sp.solve_univariate_inequality(
                sp.Lt(arg, sp.Integer(0)), variable, relational=False
            )
            return sol if isinstance(sol, sp.Set) else None
        return sp.solveset(sp.Eq(arg, 0), variable, domain=sp.S.Reals)
    except (NotImplementedError, TypeError, ValueError):
        return None


def sign_case_branches(
    target: sp.Basic,
    variable: sp.Symbol,
    *,
    is_equation: bool,
) -> list[SignCaseBranch] | None:
    """Split an equation or inequality with ``sign(g(x))`` into ``{g > 0, g = 0, g < 0}`` cases."""
    args = sign_nonzero_arguments(target, variable)
    if not args or len(args) > _MAX_SIGN_CASE_ARGS:
        return None

    branches: list[SignCaseBranch] = []
    for choices in product((1, 0, -1), repeat=len(args)):
        region: sp.Set = sp.S.Reals
        subs_map: dict[sp.Basic, sp.Basic] = {}
        cond_labels: list[str] = []
        valid = True
        for arg, ch in zip(args, choices, strict=True):
            sub_reg = _region_for_sign_choice(arg, ch, variable)
            if sub_reg is None:
                return None
            region = sp.Intersection(region, sub_reg)
            subs_map[sp.sign(arg)] = sp.Integer(ch)
            op = ">" if ch == 1 else ("=" if ch == 0 else "<")
            cond_labels.append(f"{arg} {op} 0")
            if region is sp.EmptySet:
                valid = False
                break
        if not valid:
            continue
        substituted = target.subs(subs_map)
        branch_sol = _solve_branch_set(substituted, variable, region, is_equation=is_equation)
        if branch_sol is None:
            return None
        branches.append(
            SignCaseBranch(
                condition_description=" and ".join(cond_labels),
                region=region,
                substituted_target=substituted,
                branch_solution=branch_sol,
            )
        )
    return branches


def solve_with_sign(
    target: sp.Basic,
    variable: sp.Symbol,
    *,
    is_equation: bool,
) -> object | None:
    """Solve an equation or inequality containing ``sign(g(x))`` over R via case splitting."""
    branches = sign_case_branches(target, variable, is_equation=is_equation)
    if branches is None:
        return None
    combined: sp.Set = sp.EmptySet
    for branch in branches:
        combined = sp.Union(combined, branch.branch_solution)
    if not is_equation:
        if combined is sp.EmptySet:
            return sp.false
        if combined == sp.S.Reals:
            return sp.true
        return combined.as_relational(variable)
    if isinstance(combined, sp.FiniteSet):
        return [{variable: root} for root in sorted(combined, key=str)]
    return None
