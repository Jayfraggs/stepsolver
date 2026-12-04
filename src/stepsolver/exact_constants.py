"""Bounded normalization of exact trig, hyperbolic, inverse, and radical constants."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import mpmath as mp
import sympy as sp

from stepsolver.certified import certified_constant_sign, certified_is_zero
from stepsolver.complex_rules import evaluate_constant_arg

if TYPE_CHECKING:
    from collections.abc import Callable

_PAIR_ARITY = 2
_HALF = sp.Rational(1, 2)
_MAX_PASSES = 4
_MAX_NODES = 250
_MAX_ATAN_WEIGHT = 32
_ATAN_ORACLE_DPS = 60
_ATAN_BRANCH_TOL = mp.mpf("1e-40")

_HYPERBOLIC_FUNCS: tuple[object, ...] = (
    sp.sinh,
    sp.cosh,
    sp.tanh,
    sp.sech,
    sp.csch,
    sp.coth,
)
_INV_HYPERBOLIC_FUNCS: tuple[object, ...] = (
    sp.asinh,
    sp.acosh,
    sp.atanh,
    sp.acoth,
    sp.asech,
    sp.acsch,
)
_TRIG_FUNCS: tuple[object, ...] = (
    sp.sin,
    sp.cos,
    sp.tan,
    sp.sec,
    sp.csc,
    sp.cot,
)
_INV_TRIG_FUNCS: tuple[object, ...] = (
    sp.asin,
    sp.acos,
    sp.atan,
    sp.asec,
    sp.acsc,
    sp.acot,
)
_TRANSCENDENTAL_FUNCS: tuple[object, ...] = (
    sp.sin,
    sp.cos,
    sp.tan,
    sp.sec,
    sp.csc,
    sp.cot,
    sp.asin,
    sp.acos,
    sp.atan,
    sp.asec,
    sp.acsc,
    sp.acot,
    sp.sinh,
    sp.cosh,
    sp.tanh,
    sp.sech,
    sp.csch,
    sp.coth,
    sp.asinh,
    sp.acosh,
    sp.atanh,
    sp.acoth,
    sp.asech,
    sp.acsch,
    sp.exp,
    sp.log,
)


def _node_count(expr: sp.Basic, limit: int = _MAX_NODES + 1) -> int:
    """Count AST nodes with an early cutoff to keep normalization linear-bounded."""
    count = 0
    stack: list[sp.Basic] = [expr]
    while stack:
        current = stack.pop()
        count += 1
        if count >= limit:
            return count
        stack.extend(current.args)
    return count


def has_radical_denominator(expr: sp.Basic) -> bool:
    """Return True if the denominator of ``expr`` contains a fractional power."""
    if not isinstance(expr, sp.Expr):
        return False
    _, den = sp.fraction(sp.together(expr))
    return any(
        isinstance(atom.args[1], sp.Rational) and atom.args[1].q != 1
        for atom in den.atoms(sp.Pow)
        if len(atom.args) == _PAIR_ARITY
    )


def _is_const_sqrt(node: sp.Basic) -> bool:
    return (
        not node.free_symbols
        and node.func is sp.Pow
        and len(node.args) == _PAIR_ARITY
        and node.args[1] == _HALF
    )


def _denest_sqrt_node(node: sp.Basic) -> sp.Basic:
    if not _is_const_sqrt(node):
        return node
    radicand = node.args[0]
    try:
        denested = sp.sqrtdenest(node)
    except (NotImplementedError, TypeError, ValueError):
        return node
    if denested == node or denested.free_symbols:
        return node
    if certified_is_zero(denested * denested - radicand) is not True:
        return node
    sign_val = certified_constant_sign(denested)
    if sign_val == 1 or certified_is_zero(denested) is True:
        return denested
    return node


def rationalize_and_denest(expr: sp.Basic) -> sp.Basic:
    """Denest constant square roots and rationalize radical denominators."""
    current = expr.replace(_is_const_sqrt, _denest_sqrt_node)
    if not current.free_symbols and has_radical_denominator(current):
        try:
            rationalized = sp.radsimp(current)
        except (NotImplementedError, TypeError, ValueError):
            rationalized = current
        if (
            rationalized != current
            and not has_radical_denominator(rationalized)
            and certified_is_zero(current - rationalized) is True
        ):
            current = rationalized.replace(_is_const_sqrt, _denest_sqrt_node)
    return current


def _is_hyperbolic_of_log(node: sp.Basic) -> bool:
    return (
        node.func in _HYPERBOLIC_FUNCS
        and len(node.args) == 1
        and not node.args[0].free_symbols
        and node.args[0].has(sp.log)
    )


def _eval_hyperbolic_ratio(func: object, t: sp.Basic) -> tuple[sp.Basic, sp.Basic] | None:
    ratios: dict[object, tuple[sp.Basic, sp.Basic]] = {
        sp.sinh: (t - sp.Integer(1) / t, sp.Integer(2)),
        sp.cosh: (t + sp.Integer(1) / t, sp.Integer(2)),
        sp.tanh: (t**2 - sp.Integer(1), t**2 + sp.Integer(1)),
        sp.sech: (sp.Integer(2) * t, t**2 + sp.Integer(1)),
        sp.csch: (sp.Integer(2) * t, t**2 - sp.Integer(1)),
        sp.coth: (t**2 + sp.Integer(1), t**2 - sp.Integer(1)),
    }
    return ratios.get(func)


def _rewrite_hyperbolic_of_log(node: sp.Basic) -> sp.Basic:
    if not _is_hyperbolic_of_log(node):
        return node
    u = node.args[0]
    t = sp.simplify(sp.exp(u))
    if t.has(sp.exp, sp.log) or certified_is_zero(t) is True:
        return node
    ratio = _eval_hyperbolic_ratio(node.func, t)
    if ratio is None:
        return node
    num, den = ratio
    if certified_is_zero(den) is not False:
        return node
    simplified = rationalize_and_denest(sp.simplify(num / den))
    if simplified.has(sp.exp, sp.log):
        return node
    return simplified


def _is_const_inv_hyperbolic(node: sp.Basic) -> bool:
    return (
        node.func in _INV_HYPERBOLIC_FUNCS
        and len(node.args) == 1
        and not node.args[0].free_symbols
        and not node.args[0].has(sp.I)
        and not node.args[0].has(*_TRANSCENDENTAL_FUNCS)
    )


def _log_of_half_simplified(ratio: sp.Basic) -> sp.Basic:
    """Return ``log(ratio)/2`` simplified to ``log(sqrt(ratio))`` when ``sqrt(ratio)`` is neat."""
    clean_ratio = rationalize_and_denest(sp.simplify(ratio))
    sqrt_cand = sp.simplify(sp.sqrt(clean_ratio))
    if isinstance(sqrt_cand, sp.Rational):
        return sp.log(sqrt_cand)
    return sp.log(clean_ratio) / sp.Integer(2)


def _inv_hyp_log_candidate(func: object, u: sp.Basic) -> sp.Basic | None:
    result: sp.Basic | None = None
    if func is sp.asinh:
        result = sp.log(rationalize_and_denest(sp.simplify(u + sp.sqrt(u**2 + sp.Integer(1)))))
    elif func is sp.acosh and certified_constant_sign(u - sp.Integer(1)) in {0, 1}:
        result = sp.log(rationalize_and_denest(sp.simplify(u + sp.sqrt(u**2 - sp.Integer(1)))))
    elif (
        func is sp.atanh
        and certified_constant_sign(u + sp.Integer(1)) == 1
        and certified_constant_sign(sp.Integer(1) - u) == 1
    ):
        result = _log_of_half_simplified((sp.Integer(1) + u) / (sp.Integer(1) - u))
    elif func is sp.acoth and certified_constant_sign(u**2 - sp.Integer(1)) == 1:
        result = _log_of_half_simplified((u + sp.Integer(1)) / (u - sp.Integer(1)))
    elif (
        func is sp.asech
        and certified_constant_sign(u) == 1
        and certified_constant_sign(sp.Integer(1) - u) in {0, 1}
    ):
        inner = rationalize_and_denest(
            sp.simplify((sp.Integer(1) + sp.sqrt(sp.Integer(1) - u**2)) / u)
        )
        result = sp.log(inner)
    elif func is sp.acsch:
        s_u = certified_constant_sign(u)
        if s_u in {-1, 1}:
            inner = rationalize_and_denest(
                sp.simplify((sp.Integer(1) + sp.Integer(s_u) * sp.sqrt(sp.Integer(1) + u**2)) / u)
            )
            result = sp.log(inner)
    return result


def _rewrite_inv_hyperbolic_to_log(node: sp.Basic) -> sp.Basic:
    if not _is_const_inv_hyperbolic(node):
        return node
    candidate = _inv_hyp_log_candidate(node.func, node.args[0])
    return candidate if candidate is not None else node


def _is_trig_of_inv_trig(node: sp.Basic) -> bool:
    return (
        node.func in _TRIG_FUNCS
        and len(node.args) == 1
        and not node.free_symbols
        and node.args[0].has(*_INV_TRIG_FUNCS)
    )


def _rewrite_reciprocal_inv_trig(node: sp.Basic) -> sp.Basic:
    if len(node.args) != 1 or node.args[0].free_symbols or node.args[0].has(sp.I):
        return node
    u = node.args[0]
    if node.func is sp.asec and certified_constant_sign(u**2 - sp.Integer(1)) in {0, 1}:
        return sp.acos(sp.Integer(1) / u)
    if node.func is sp.acsc and certified_constant_sign(u**2 - sp.Integer(1)) in {0, 1}:
        return sp.asin(sp.Integer(1) / u)
    if node.func is sp.acot and certified_is_zero(u) is False:
        return sp.atan(sp.Integer(1) / u)
    return node


def _is_reciprocal_inv_trig_node(node: sp.Basic) -> bool:
    return node.func in {sp.asec, sp.acsc, sp.acot}


def _rewrite_trig_of_inv_trig(node: sp.Basic) -> sp.Basic:
    if not _is_trig_of_inv_trig(node):
        return node
    prepped = node.replace(_is_reciprocal_inv_trig_node, _rewrite_reciprocal_inv_trig)
    try:
        expanded = sp.expand_trig(prepped)
    except (NotImplementedError, TypeError, ValueError):
        return node
    if expanded.has(*_TRIG_FUNCS):
        return node
    return rationalize_and_denest(sp.simplify(expanded))


def _match_rational_atan_term(term: sp.Basic) -> tuple[sp.Rational, sp.Basic] | None:
    """Extract ``(coeff, r)`` when ``term == coeff * atan(r)`` for rational ``coeff``."""
    coeff, rest = term.as_coeff_Mul()
    if (
        isinstance(coeff, sp.Rational)
        and rest.func is sp.atan
        and len(rest.args) == 1
        and not rest.args[0].free_symbols
        and not rest.args[0].has(sp.I)
    ):
        return (coeff, rest.args[0])
    return None


def _compute_atan_branch_turns(
    terms: list[tuple[int, sp.Basic]],
    principal: sp.Basic,
) -> int | None:
    with mp.workdps(_ATAN_ORACLE_DPS):
        total_mp = mp.mpf(0)
        for mult, r_arg in terms:
            r_mp = mp.mpf(str(sp.re(r_arg).evalf(_ATAN_ORACLE_DPS)))
            total_mp += mult * mp.re(mp.atan(r_mp))
        principal_mp = mp.mpf(str(sp.re(principal).evalf(_ATAN_ORACLE_DPS)))
        branch = (total_mp - principal_mp) / (2 * mp.pi)
        turns = round(float(branch))
        if abs(branch - turns) >= _ATAN_BRANCH_TOL:
            return None
        return turns


def _exact_gaussian_angle(terms: list[tuple[int, sp.Basic]]) -> sp.Basic | None:
    """Multiply ``(1 +- I*r_k)^|m_k|`` and evaluate its unreduced exact angle sum."""
    if sum(abs(m) for m, _ in terms) > _MAX_ATAN_WEIGHT:
        return None
    product: sp.Basic = sp.Integer(1)
    for mult, r_arg in terms:
        base = sp.Integer(1) + sp.I * r_arg if mult > 0 else sp.Integer(1) - sp.I * r_arg
        product = sp.expand_complex(product * (base ** abs(mult)))
    principal = evaluate_constant_arg(product)
    if principal is None or principal is sp.nan:
        return None
    try:
        turns = _compute_atan_branch_turns(terms, principal)
    except (TypeError, ValueError):
        return None
    if turns is None:
        return None
    return principal + sp.Integer(2 * turns) * sp.pi


def _reduce_atan_sum(expr: sp.Basic) -> sp.Basic:
    """Reduce linear combinations of constant real ``atan(...)`` terms via Gaussian products."""
    raw_terms = list(expr.as_ordered_terms())
    atan_terms: list[tuple[sp.Rational, sp.Basic]] = []
    other_terms: list[sp.Basic] = []
    for term in raw_terms:
        matched = _match_rational_atan_term(term)
        if matched is not None:
            atan_terms.append(matched)
        else:
            other_terms.append(term)
    if len(atan_terms) < _PAIR_ARITY:
        return expr
    lcm_den = math.lcm(*(int(c.q) for c, _ in atan_terms))
    scaled = [(int(c.p) * (lcm_den // int(c.q)), arg) for c, arg in atan_terms]
    exact_angle = _exact_gaussian_angle(scaled)
    if exact_angle is None:
        return expr
    unreduced_count = len(atan_terms)
    candidate_sum = rationalize_and_denest(sp.simplify(exact_angle / sp.Integer(lcm_den)))
    new_atan_count = len(list(candidate_sum.atoms(sp.atan)))
    if new_atan_count >= unreduced_count:
        return expr
    if not other_terms:
        return candidate_sum
    return sp.Add(candidate_sum, *other_terms)


def _is_const_add_with_atan(node: sp.Basic) -> bool:
    return node.func is sp.Add and not node.free_symbols and node.has(sp.atan)


def _pass_hyperbolic_of_log(expr: sp.Basic) -> sp.Basic:
    return expr.replace(_is_hyperbolic_of_log, _rewrite_hyperbolic_of_log)


def _pass_inv_hyperbolic(expr: sp.Basic) -> sp.Basic:
    return expr.replace(_is_const_inv_hyperbolic, _rewrite_inv_hyperbolic_to_log)


def _pass_trig_of_inv_trig(expr: sp.Basic) -> sp.Basic:
    return expr.replace(_is_trig_of_inv_trig, _rewrite_trig_of_inv_trig)


def _pass_atan_sum(expr: sp.Basic) -> sp.Basic:
    return expr.replace(_is_const_add_with_atan, _reduce_atan_sum)


def normalize_exact_constants(expr: sp.Basic) -> sp.Basic:
    """Normalize reducible constant trig, hyperbolic, inverse, and radical subexpressions."""
    if _node_count(expr) > _MAX_NODES:
        return expr
    transforms: tuple[Callable[[sp.Basic], sp.Basic], ...] = (
        _pass_hyperbolic_of_log,
        _pass_inv_hyperbolic,
        _pass_trig_of_inv_trig,
        _pass_atan_sum,
        rationalize_and_denest,
    )
    current = expr
    for _ in range(_MAX_PASSES):
        updated = current
        for step_fn in transforms:
            updated = step_fn(updated)
        if not updated.free_symbols and isinstance(updated, sp.Expr):
            simplified = sp.simplify(updated)
            updated = rationalize_and_denest(simplified)
        if updated == current or _node_count(updated) > _MAX_NODES:
            break
        current = updated
    return current


__all__ = ["has_radical_denominator", "normalize_exact_constants", "rationalize_and_denest"]
