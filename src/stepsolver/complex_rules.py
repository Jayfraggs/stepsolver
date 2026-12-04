"""Complex parts (``conjugate``, ``re``, ``im``, ``arg``), normal forms, and holomorphicity."""

from __future__ import annotations

from fractions import Fraction

import mpmath as mp
import sympy as sp

from stepsolver.ast import SolutionDomain
from stepsolver.certified import (
    SymbolicSign,
    certified_constant_sign,
    certified_is_zero,
    symbolic_sign,
)
from stepsolver.errors import NonHolomorphicError

_PAIR = 2
_EVAL_DIGITS = 40
_ANGLE_ORACLE_DPS = 60
_MAX_PI_DENOMINATOR = 240
_ANGLE_CANDIDATE_TOL = 1e-40
_REWRITE_PASSES = 4


def _normalize_principal_angle(theta: sp.Basic) -> sp.Basic:
    """Reduce a real constant angle ``theta`` into the principal branch ``(-pi, pi]``."""
    try:
        k_float = complex(str((theta / sp.pi).evalf(_EVAL_DIGITS))).real
    except (TypeError, ValueError):
        return theta
    turns = round(k_float / 2)
    shifted = sp.simplify(theta - sp.Integer(2 * turns) * sp.pi)
    if certified_constant_sign(shifted + sp.pi) == -1:
        shifted = sp.simplify(shifted + 2 * sp.pi)
    elif certified_constant_sign(shifted - sp.pi) == 1:
        shifted = sp.simplify(shifted - 2 * sp.pi)
    return sp.pi if certified_is_zero(shifted + sp.pi) is True else shifted


def _match_trig_polar_angle(expr: sp.Basic) -> sp.Basic | None:
    """Recognize ``cos(theta) + I*sin(theta)`` directly when ``theta`` is real."""
    re_part, im_part = (
        expr.as_real_imag() if isinstance(expr, sp.Expr) else (sp.re(expr), sp.im(expr))
    )
    if re_part.func is sp.cos and im_part.func is sp.sin and re_part.args == im_part.args:
        theta = re_part.args[0]
        if not theta.free_symbols and not theta.has(sp.I):
            return _normalize_principal_angle(theta)
    return None


def _real_and_imag_parts(expr: sp.Basic) -> tuple[sp.Basic, sp.Basic]:
    expanded = sp.expand_complex(expr)
    return sp.simplify(sp.re(expanded)), sp.simplify(sp.im(expanded))


def _recognize_rational_pi_angle(re_p: sp.Basic, im_p: sp.Basic) -> sp.Basic | None:
    """Recognize exact ``(p/q)*pi`` angles even after SymPy expands trig into nested radicals."""
    try:
        with mp.workdps(_ANGLE_ORACLE_DPS):
            re_mp = mp.mpf(str(sp.re(re_p).evalf(_ANGLE_ORACLE_DPS)))
            im_mp = mp.mpf(str(sp.re(im_p).evalf(_ANGLE_ORACLE_DPS)))
            phi = mp.atan2(im_mp, re_mp)
            ratio_f = float(phi / mp.pi)
    except (TypeError, ValueError):
        return None
    frac = Fraction(ratio_f).limit_denominator(_MAX_PI_DENOMINATOR)
    candidate = sp.Rational(frac.numerator, frac.denominator) * sp.pi
    try:
        with mp.workdps(_ANGLE_ORACLE_DPS):
            cand_mp = mp.mpf(str(candidate.evalf(_ANGLE_ORACLE_DPS)))
            if float(abs(phi - cand_mp)) > _ANGLE_CANDIDATE_TOL:
                return None
    except (TypeError, ValueError):
        return None
    cross = sp.simplify(re_p * sp.sin(candidate) - im_p * sp.cos(candidate))
    dot = sp.simplify(re_p * sp.cos(candidate) + im_p * sp.sin(candidate))
    if certified_is_zero(cross) is True and certified_constant_sign(dot) == 1:
        return _normalize_principal_angle(candidate)
    return None


def _quadrant_or_axis_angle(re_p: sp.Basic, im_p: sp.Basic) -> sp.Basic | None:
    re_zero = certified_is_zero(re_p)
    im_zero = certified_is_zero(im_p)
    if re_zero is True and im_zero is True:
        return sp.nan
    s_re = 0 if re_zero is True else certified_constant_sign(re_p)
    s_im = 0 if im_zero is True else certified_constant_sign(im_p)
    if s_re is None or s_im is None:
        return None
    if s_im == 0:
        return sp.Integer(0) if s_re > 0 else sp.pi
    if s_re == 0:
        return sp.pi / 2 if s_im > 0 else -sp.pi / 2
    rational_angle = _recognize_rational_pi_angle(re_p, im_p)
    if rational_angle is not None:
        return rational_angle
    abs_ratio = sp.simplify((s_im * im_p) / (s_re * re_p))
    return _quadrant_angle(s_re, s_im, sp.simplify(sp.atan(abs_ratio)))


def evaluate_constant_arg(arg_expr: sp.Basic) -> sp.Basic | None:
    """Compute exact principal argument in ``(-pi, pi]``, returning ``sp.nan`` at 0."""
    trig_angle = _match_trig_polar_angle(arg_expr)
    if trig_angle is not None:
        return trig_angle
    re_p, im_p = _real_and_imag_parts(arg_expr)
    if re_p.has(sp.re, sp.im) or im_p.has(sp.re, sp.im):
        return None
    return _quadrant_or_axis_angle(re_p, im_p)


def _quadrant_angle(s_re: int, s_im: int, ref_angle: sp.Basic) -> sp.Basic:
    if s_re > 0 and s_im > 0:
        return ref_angle
    if s_re < 0 and s_im > 0:
        return sp.simplify(sp.pi - ref_angle)
    if s_re < 0 and s_im < 0:
        return sp.simplify(-sp.pi + ref_angle)
    return sp.simplify(-ref_angle)


def _normalize_arg_node(inner: sp.Basic, domain: SolutionDomain | None) -> sp.Basic:
    if not inner.free_symbols:
        computed = evaluate_constant_arg(inner)
        if computed is not None:
            return computed
    if domain is not SolutionDomain.COMPLEX:
        sym_s = symbolic_sign(inner, real_symbols=True)
        if sym_s is SymbolicSign.POSITIVE:
            return sp.Integer(0)
        if sym_s is SymbolicSign.NEGATIVE:
            return sp.pi
    return sp.arg(inner)


def _is_conjugate_node(node: sp.Basic) -> bool:
    return node.func is sp.conjugate


def _is_part_of_conjugate(node: sp.Basic) -> bool:
    return node.func in {sp.re, sp.im} and len(node.args) == 1 and node.args[0].func is sp.conjugate


def _is_arg_node(node: sp.Basic) -> bool:
    return node.func is sp.arg and len(node.args) == 1


def _is_const_complex_subtree(node: sp.Basic) -> bool:
    return node.func is sp.arg or (
        not node.free_symbols and node.has(sp.I, sp.conjugate, sp.re, sp.im)
    )


def _rewrite_conjugate_node(node: sp.Basic) -> sp.Basic:
    if len(node.args) != 1:
        return node
    inner = node.args[0]
    if not inner.free_symbols:
        return sp.simplify(sp.expand_complex(node))
    if inner.func is sp.conjugate and len(inner.args) == 1:
        return inner.args[0]
    if inner.func is sp.Add:
        return sp.Add(*(sp.conjugate(term) for term in inner.args))
    if inner.func is sp.Mul:
        return sp.Mul(*(sp.conjugate(factor) for factor in inner.args))
    return node


def _rewrite_part_of_conjugate(node: sp.Basic) -> sp.Basic:
    arg = node.args[0].args[0]
    return sp.re(arg) if node.func is sp.re else -sp.im(arg)


def _recombine_re_im_sum(expr: sp.Basic) -> sp.Basic:
    if not (expr.has(sp.re) and expr.has(sp.im)):
        return expr
    current = expr
    for re_node in expr.atoms(sp.re):
        if len(re_node.args) != 1:
            continue
        target = re_node.args[0]
        candidate = sp.re(target) + sp.I * sp.im(target)
        if current == candidate:
            return target
        w_sym = sp.Wild("c", exclude=[re_node, sp.im(target)])
        if current.func is sp.Add:
            diff = sp.simplify(current - candidate)
            if not diff.has(re_node, sp.im(target)):
                current = target + diff
                continue
            matched = current.match(w_sym * candidate)
            if matched and w_sym in matched:
                current = matched[w_sym] * target
    return current


def _convert_const_in_complex(node: sp.Basic) -> sp.Basic:
    if node.func is sp.arg and len(node.args) == 1:
        return _normalize_arg_node(node.args[0], SolutionDomain.COMPLEX)
    if not node.free_symbols and node.has(sp.I, sp.conjugate, sp.re, sp.im):
        return sp.simplify(sp.expand_complex(node))
    return node


def _simplify_complex_domain_symbolic(expr: sp.Basic) -> sp.Basic:
    """Apply involution, linearity, and Re+i*Im recombination without expanding symbols."""
    current = expr
    for _ in range(_REWRITE_PASSES):
        updated = current.replace(_is_conjugate_node, _rewrite_conjugate_node)
        updated = updated.replace(_is_part_of_conjugate, _rewrite_part_of_conjugate)
        updated = _recombine_re_im_sum(updated)
        updated = updated.replace(_is_const_complex_subtree, _convert_const_in_complex)
        if updated == current:
            break
        current = updated
    if current.has(sp.Add, sp.Mul) and not current.has(sp.arg):
        return sp.simplify(current)
    return current


def normalize_complex_expression(
    expr: sp.Basic,
    domain: SolutionDomain | None = None,
) -> sp.Basic:
    """Normalize complex expressions, ``conjugate``, ``re``, ``im``, and ``arg``."""
    if expr.has(sp.arg):

        def _norm_arg(node: sp.Basic) -> sp.Basic:
            return _normalize_arg_node(node.args[0], domain)

        expr = expr.replace(_is_arg_node, _norm_arg)
        if expr.has(sp.nan):
            return sp.nan

    if domain is SolutionDomain.COMPLEX and expr.free_symbols:
        return _simplify_complex_domain_symbolic(expr)

    if not expr.free_symbols and expr.has(sp.I, sp.conjugate, sp.re, sp.im):
        return sp.simplify(sp.expand_complex(expr))

    if domain is not SolutionDomain.COMPLEX and expr.has(sp.conjugate, sp.re, sp.im):
        return sp.simplify(sp.expand_complex(expr))

    return expr


def check_holomorphic_derivative(
    expr: sp.Basic,
    variable: sp.Symbol,
    domain: SolutionDomain | None,
) -> None:
    """Reject complex derivatives of non-holomorphic part functions cleanly."""
    if domain is not SolutionDomain.COMPLEX:
        return
    for name, cls in (
        ("conjugate", sp.conjugate),
        ("re", sp.re),
        ("im", sp.im),
        ("arg", sp.arg),
    ):
        for atom in expr.atoms(cls):
            if any(arg.has(variable) for arg in atom.args):
                msg = (
                    f"{name}({variable}) fails the Cauchy-Riemann equations and is not "
                    "complex-differentiable (non-holomorphic)."
                )
                raise NonHolomorphicError(msg)
