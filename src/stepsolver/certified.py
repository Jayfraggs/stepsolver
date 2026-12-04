"""Certified constant comparison and shared symbolic sign analysis."""

from __future__ import annotations

from contextlib import contextmanager
from enum import Enum
from typing import TYPE_CHECKING, Protocol, cast

import mpmath as mp
import sympy as sp

from stepsolver.sympy_equivalence import expressions_equivalent

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

_IV_DPS_LADDER: tuple[int, ...] = (30, 80, 200, 500)
_MP_FALLBACK_LADDER: tuple[int, ...] = (40, 100, 250)
_MIN_TOL_DIVISOR = 2
_PAIR = 2
_TEN = 10
_IMAG_ZERO_EXP = -24
_EVEN_MOD = 2


class _IvValue(Protocol):
    """Minimal structural type for mpmath interval scalars/complex boxes."""

    @property
    def a(self) -> float: ...

    @property
    def b(self) -> float: ...

    def __add__(self, other: object) -> _IvValue: ...

    def __radd__(self, other: object) -> _IvValue: ...

    def __sub__(self, other: object) -> _IvValue: ...

    def __rsub__(self, other: object) -> _IvValue: ...

    def __mul__(self, other: object) -> _IvValue: ...

    def __rmul__(self, other: object) -> _IvValue: ...

    def __truediv__(self, other: object) -> _IvValue: ...

    def __rtruediv__(self, other: object) -> _IvValue: ...

    def __pow__(self, other: int) -> _IvValue: ...

    def __pos__(self) -> _IvValue: ...


_SQRTDENEST = cast(
    "Callable[[sp.Basic], sp.Basic]",
    getattr(sp, "sqrtdenest"),  # ruff: ignore[get-attr-with-constant] - absent from SymPy stubs
)


class SymbolicSign(Enum):
    """Abstract sign domain lattice for symbolic real expressions."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    ZERO = "zero"
    NONNEGATIVE = "nonnegative"
    NONPOSITIVE = "nonpositive"
    NONZERO = "nonzero"
    UNKNOWN = "unknown"


@contextmanager
def _iv_precision(dps: int) -> Generator[None]:
    """Temporarily configure ``mp.iv.dps`` and restore it reliably."""
    previous = int(mp.iv.dps)
    mp.iv.dps = dps
    try:
        yield
    finally:
        mp.iv.dps = previous


def _iv_leaf(expr: sp.Basic) -> _IvValue | None:
    out: object = None
    if isinstance(expr, sp.Integer):
        out = mp.iv.mpf(int(expr))
    elif isinstance(expr, sp.Rational):
        out = mp.iv.mpf(int(expr.p)) / mp.iv.mpf(int(expr.q))
    elif isinstance(expr, sp.Float):
        out = mp.iv.mpf(str(expr))
    elif expr is sp.pi:
        out = +mp.iv.pi
    elif expr is sp.E:
        out = +mp.iv.e
    elif expr is sp.I:
        out = mp.iv.mpc(0, 1)
    elif expr is sp.GoldenRatio:
        out = (mp.iv.mpf(1) + mp.iv.sqrt(mp.iv.mpf(5))) / 2
    return cast("_IvValue | None", out)


def _iv_combine_seq(args: tuple[sp.Basic, ...], *, is_mul: bool) -> _IvValue | None:
    acc = cast("_IvValue", mp.iv.mpf(1 if is_mul else 0))
    for item in args:
        item_iv = _iv_from_basic(item)
        if item_iv is None:
            return None
        acc = acc * item_iv if is_mul else acc + item_iv
    return acc


def _iv_from_basic(expr: sp.Basic) -> _IvValue | None:
    """Evaluate a constant SymPy expression strictly in ``mp.iv`` interval arithmetic."""
    leaf = _iv_leaf(expr)
    if leaf is not None:
        return leaf
    if expr.func is sp.Add:
        return _iv_combine_seq(expr.args, is_mul=False)
    if expr.func is sp.Mul:
        return _iv_combine_seq(expr.args, is_mul=True)
    if expr.func is sp.Pow and len(expr.args) == _PAIR:
        return _iv_pow(expr.args[0], expr.args[1])
    return _iv_function(expr)


def _iv_pow(base: sp.Basic, exponent: sp.Basic) -> _IvValue | None:
    b_iv = _iv_from_basic(base)
    out: _IvValue | None = None
    if b_iv is not None:
        if exponent == sp.Rational(1, 2) and _iv_is_real_nonneg(b_iv):
            out = cast("_IvValue", mp.iv.sqrt(b_iv))
        elif isinstance(exponent, sp.Integer):
            out = b_iv ** int(exponent)
        else:
            e_iv = _iv_from_basic(exponent)
            if e_iv is not None and _iv_is_pure_real(e_iv):
                if base is sp.E:
                    out = cast("_IvValue", mp.iv.exp(e_iv))
                elif _iv_is_real_pos(b_iv):
                    out = cast("_IvValue", mp.iv.exp(e_iv * mp.iv.log(b_iv)))
    return out


def _iv_sinh(x: _IvValue) -> _IvValue:
    ex = cast("_IvValue", mp.iv.exp(x))
    return (ex - 1 / ex) / 2


def _iv_cosh(x: _IvValue) -> _IvValue:
    ex = cast("_IvValue", mp.iv.exp(x))
    return (ex + 1 / ex) / 2


def _iv_tanh(x: _IvValue) -> _IvValue:
    e2 = cast("_IvValue", mp.iv.exp(2 * x))
    return (e2 - 1) / (e2 + 1)


def _iv_log_pos(x: _IvValue) -> _IvValue | None:
    return cast("_IvValue", mp.iv.log(x)) if _iv_is_real_pos(x) else None


def _iv_abs(x: _IvValue) -> _IvValue:
    return cast("_IvValue", abs(cast("float", x)))


_IV_UNARY_OPS: dict[object, Callable[[_IvValue], _IvValue | None]] = {
    sp.sin: mp.iv.sin,
    sp.cos: mp.iv.cos,
    sp.tan: mp.iv.tan,
    sp.cot: lambda x: mp.iv.cos(x) / mp.iv.sin(x),
    sp.sec: lambda x: 1 / mp.iv.cos(x),
    sp.csc: lambda x: 1 / mp.iv.sin(x),
    sp.exp: mp.iv.exp,
    sp.log: _iv_log_pos,
    sp.sinh: _iv_sinh,
    sp.cosh: _iv_cosh,
    sp.tanh: _iv_tanh,
    sp.sech: lambda x: 1 / _iv_cosh(x),
    sp.csch: lambda x: 1 / _iv_sinh(x),
    sp.coth: lambda x: _iv_cosh(x) / _iv_sinh(x),
    sp.Abs: _iv_abs,
}


def _iv_sign_eval(arg: sp.Basic) -> _IvValue | None:
    arg_iv = _iv_from_basic(arg)
    if arg_iv is None or not _iv_is_pure_real(arg_iv):
        return None
    re = _iv_real_part(arg_iv)
    if re.a > 0:
        return cast("_IvValue", mp.iv.mpf(1))
    if re.b < 0:
        return cast("_IvValue", mp.iv.mpf(-1))
    return None


def _iv_function(expr: sp.Basic) -> _IvValue | None:
    if len(expr.args) != 1:
        return None
    if expr.func is sp.sign:
        return _iv_sign_eval(expr.args[0])
    fn = _IV_UNARY_OPS.get(expr.func)
    if fn is None:
        return None
    arg_iv = _iv_from_basic(expr.args[0])
    if arg_iv is None:
        return None
    try:
        return fn(arg_iv)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _iv_real_part(val: _IvValue) -> _IvValue:
    real = getattr(val, "real", None)
    imag = getattr(val, "imag", None)
    return cast("_IvValue", real) if real is not None and imag is not None else val


def _iv_imag_part(val: _IvValue) -> _IvValue:
    real = getattr(val, "real", None)
    imag = getattr(val, "imag", None)
    if real is not None and imag is not None:
        return cast("_IvValue", imag)
    return cast("_IvValue", mp.iv.mpf(0))


def _iv_is_pure_real(val: _IvValue) -> bool:
    im = _iv_imag_part(val)
    return bool(float(im.a) >= 0 and float(im.b) <= 0)


def _iv_is_real_pos(val: _IvValue) -> bool:
    return _iv_is_pure_real(val) and bool(_iv_real_part(val).a > 0)


def _iv_is_real_nonneg(val: _IvValue) -> bool:
    return _iv_is_pure_real(val) and bool(_iv_real_part(val).a >= 0)


def _try_minpoly_zero(expr: sp.Basic) -> bool:
    if expr.free_symbols or expr.has(sp.pi, sp.E, sp.I) or expr.atoms(sp.Function):
        return False
    try:
        z_var = sp.Dummy("z")
        return bool(sp.minpoly(expr, z_var) == z_var)
    except (NotImplementedError, sp.PolynomialError, TypeError, ValueError):
        return False


def _exact_zero_proof(expr: sp.Basic) -> bool:
    """Try algebraic, denesting, minimal-polynomial, and equivalence proofs for zero."""
    if expr == sp.Integer(0):
        return True
    try:
        denested = _SQRTDENEST(expr)
        if denested == sp.Integer(0) or sp.simplify(denested) == sp.Integer(0):
            return True
    except (NotImplementedError, TypeError, ValueError):
        pass
    try:
        if expressions_equivalent(expr, sp.Integer(0)):
            return True
    except (TypeError, ValueError):
        pass
    if _try_minpoly_zero(expr):
        return True
    try:
        return expr.equals(sp.Integer(0)) is True
    except (NotImplementedError, TypeError, ValueError):
        return False


def _high_dps_real_fallback(expr: sp.Basic) -> int | None:
    """Fallback numeric check for functions without ``mp.iv`` implementations (e.g. erf/gamma)."""
    for dps in _MP_FALLBACK_LADDER:
        try:
            with mp.workdps(dps):
                num = complex(str(expr.evalf(dps)))
        except (TypeError, ValueError, ZeroDivisionError):
            return None
        if abs(num.imag) > _TEN ** (_IMAG_ZERO_EXP):
            return None
        tol = float(_TEN) ** (-(dps // _MIN_TOL_DIVISOR))
        if num.real > tol:
            return 1
        if num.real < -tol:
            return -1
    return None


def _iv_constant_sign_step(sym_expr: sp.Basic, dps: int) -> tuple[bool, int | None]:
    """Return (should_break, certified_sign) at precision ``dps``."""
    with _iv_precision(dps):
        iv_val = _iv_from_basic(sym_expr)
        if iv_val is None:
            return True, None
        im = _iv_imag_part(iv_val)
        if im.a > 0 or im.b < 0:
            return True, None
        re = _iv_real_part(iv_val)
        if re.a > 0:
            return True, 1
        if re.b < 0:
            return True, -1
    if dps >= _IV_DPS_LADDER[1] and _exact_zero_proof(sym_expr):
        return True, 0
    return False, None


def certified_constant_sign(sym_expr: sp.Basic) -> int | None:
    """Return certified real sign (-1, 0, or 1), or None if complex or undecidable."""
    if sym_expr.free_symbols:
        return None
    if isinstance(sym_expr, (sp.Integer, sp.Rational)):
        return 0 if sym_expr == sp.Integer(0) else (1 if sym_expr > 0 else -1)
    iv_inconclusive = False
    for dps in _IV_DPS_LADDER:
        stop, decided = _iv_constant_sign_step(sym_expr, dps)
        if stop:
            return decided
        iv_inconclusive = True
    if _exact_zero_proof(sym_expr):
        return 0
    return None if iv_inconclusive else _high_dps_real_fallback(sym_expr)


def _iv_nonzero_check(sym_expr: sp.Basic, dps: int) -> tuple[bool, bool | None]:
    """Return (stop, is_zero) at precision ``dps``."""
    with _iv_precision(dps):
        iv_val = _iv_from_basic(sym_expr)
        if iv_val is None:
            return True, None
        re = _iv_real_part(iv_val)
        im = _iv_imag_part(iv_val)
        if re.a > 0 or re.b < 0 or im.a > 0 or im.b < 0:
            return True, False
    if dps >= _IV_DPS_LADDER[1] and _exact_zero_proof(sym_expr):
        return True, True
    return False, None


def certified_is_zero(sym_expr: sp.Basic) -> bool | None:
    """Decide whether a SymPy expression is provably 0, provably != 0, or undecidable."""
    if sym_expr == sp.Integer(0):
        return True
    if isinstance(sym_expr, (sp.Integer, sp.Rational)):
        return False
    if sym_expr.free_symbols:
        return True if _exact_zero_proof(sym_expr) else None
    for dps in _IV_DPS_LADDER:
        stop, decided = _iv_nonzero_check(sym_expr, dps)
        if stop and decided is not None:
            return decided
        if stop:
            break
    if _exact_zero_proof(sym_expr):
        return True
    return _fallback_is_zero(sym_expr)


def _fallback_is_zero(sym_expr: sp.Basic) -> bool | None:
    for dps in _MP_FALLBACK_LADDER:
        try:
            with mp.workdps(dps):
                num = complex(str(sym_expr.evalf(dps)))
        except (TypeError, ValueError, ZeroDivisionError):
            return None
        if abs(num) > float(_TEN) ** (-(dps // _MIN_TOL_DIVISOR)):
            return False
    return None


def _combine_add_signs(signs: tuple[SymbolicSign, ...]) -> SymbolicSign:
    if all(s is SymbolicSign.ZERO for s in signs):
        return SymbolicSign.ZERO
    pos_like = {SymbolicSign.POSITIVE, SymbolicSign.NONNEGATIVE}
    neg_like = {SymbolicSign.NEGATIVE, SymbolicSign.NONPOSITIVE}
    non_zero = [s for s in signs if s is not SymbolicSign.ZERO]
    if all(s in pos_like for s in non_zero):
        return (
            SymbolicSign.POSITIVE if SymbolicSign.POSITIVE in non_zero else SymbolicSign.NONNEGATIVE
        )
    if all(s in neg_like for s in non_zero):
        return (
            SymbolicSign.NEGATIVE if SymbolicSign.NEGATIVE in non_zero else SymbolicSign.NONPOSITIVE
        )
    return SymbolicSign.UNKNOWN


def _combine_mul_signs(signs: tuple[SymbolicSign, ...]) -> SymbolicSign:
    if any(s is SymbolicSign.ZERO for s in signs):
        return SymbolicSign.ZERO
    if any(s is SymbolicSign.UNKNOWN for s in signs):
        return SymbolicSign.UNKNOWN
    if all(s in {SymbolicSign.POSITIVE, SymbolicSign.NEGATIVE} for s in signs):
        neg_count = sum(1 for s in signs if s is SymbolicSign.NEGATIVE)
        return SymbolicSign.NEGATIVE if neg_count % _EVEN_MOD == 1 else SymbolicSign.POSITIVE
    if all(
        s in {SymbolicSign.POSITIVE, SymbolicSign.NEGATIVE, SymbolicSign.NONZERO} for s in signs
    ):
        return SymbolicSign.NONZERO
    if all(
        s
        in {
            SymbolicSign.POSITIVE,
            SymbolicSign.NEGATIVE,
            SymbolicSign.NONNEGATIVE,
            SymbolicSign.NONPOSITIVE,
        }
        for s in signs
    ):
        neg_count = sum(1 for s in signs if s in {SymbolicSign.NEGATIVE, SymbolicSign.NONPOSITIVE})
        return SymbolicSign.NONNEGATIVE if neg_count % _EVEN_MOD == 0 else SymbolicSign.NONPOSITIVE
    return SymbolicSign.UNKNOWN


def _univariate_quadratic_sign(expr: sp.Basic) -> SymbolicSign | None:
    if len(expr.free_symbols) != 1:
        return None
    var = next(iter(expr.free_symbols))
    try:
        poly = sp.Poly(expr, var)
    except (sp.PolynomialError, TypeError, ValueError):
        return None
    if poly.degree() != _PAIR:
        return None
    a, b, c = poly.all_coeffs()
    a_sign = certified_constant_sign(a)
    disc_sign = certified_constant_sign(b**2 - 4 * a * c)
    if disc_sign == -1:
        return (
            SymbolicSign.POSITIVE
            if a_sign == 1
            else (SymbolicSign.NEGATIVE if a_sign == -1 else None)
        )
    if disc_sign == 0:
        return (
            SymbolicSign.NONNEGATIVE
            if a_sign == 1
            else (SymbolicSign.NONPOSITIVE if a_sign == -1 else None)
        )
    return None


def _pow_symbolic_sign(base: sp.Basic, exponent: sp.Basic, *, real_symbols: bool) -> SymbolicSign:
    b_sign = symbolic_sign(base, real_symbols=real_symbols)
    if b_sign is SymbolicSign.POSITIVE:
        return SymbolicSign.POSITIVE
    if isinstance(exponent, sp.Integer) and int(exponent) > 0:
        if int(exponent) % _EVEN_MOD == 0:
            if b_sign in {SymbolicSign.POSITIVE, SymbolicSign.NEGATIVE, SymbolicSign.NONZERO}:
                return SymbolicSign.POSITIVE
            return SymbolicSign.NONNEGATIVE if real_symbols else SymbolicSign.UNKNOWN
        return b_sign
    return SymbolicSign.UNKNOWN


def _constant_symbolic_sign(sym_expr: sp.Basic) -> SymbolicSign:
    c_sign = certified_constant_sign(sym_expr)
    if c_sign == 1:
        return SymbolicSign.POSITIVE
    if c_sign == -1:
        return SymbolicSign.NEGATIVE
    if c_sign == 0:
        return SymbolicSign.ZERO
    return SymbolicSign.UNKNOWN


def _sympy_assumption_sign(sym_expr: sp.Basic) -> SymbolicSign:
    checks = (
        ("is_positive", SymbolicSign.POSITIVE),
        ("is_negative", SymbolicSign.NEGATIVE),
        ("is_nonnegative", SymbolicSign.NONNEGATIVE),
        ("is_zero", SymbolicSign.ZERO),
    )
    for attr, sign_val in checks:
        if getattr(sym_expr, attr, None) is True:
            return sign_val
    return SymbolicSign.UNKNOWN


def _composite_symbolic_sign(sym_expr: sp.Basic, *, real_symbols: bool) -> SymbolicSign:
    if sym_expr.func in {sp.exp, sp.cosh} and len(sym_expr.args) == 1 and real_symbols:
        return SymbolicSign.POSITIVE
    if sym_expr.func is sp.Abs and len(sym_expr.args) == 1:
        inner = symbolic_sign(sym_expr.args[0], real_symbols=real_symbols)
        if inner in {SymbolicSign.POSITIVE, SymbolicSign.NEGATIVE, SymbolicSign.NONZERO}:
            return SymbolicSign.POSITIVE
        return SymbolicSign.ZERO if inner is SymbolicSign.ZERO else SymbolicSign.NONNEGATIVE
    if sym_expr.func is sp.sign and len(sym_expr.args) == 1:
        return symbolic_sign(sym_expr.args[0], real_symbols=real_symbols)
    if sym_expr.func is sp.Pow and len(sym_expr.args) == _PAIR:
        return _pow_symbolic_sign(sym_expr.args[0], sym_expr.args[1], real_symbols=real_symbols)
    return SymbolicSign.UNKNOWN


def _add_mul_symbolic_sign(sym_expr: sp.Basic, *, real_symbols: bool) -> SymbolicSign:
    if sym_expr.func is sp.Add:
        add_sign = _combine_add_signs(
            tuple(symbolic_sign(t, real_symbols=real_symbols) for t in sym_expr.args)
        )
        if add_sign is not SymbolicSign.UNKNOWN:
            return add_sign
        quad_sign = _univariate_quadratic_sign(sym_expr)
        return quad_sign if quad_sign is not None else SymbolicSign.UNKNOWN
    if sym_expr.func is sp.Mul:
        return _combine_mul_signs(
            tuple(symbolic_sign(f, real_symbols=real_symbols) for f in sym_expr.args)
        )
    return SymbolicSign.UNKNOWN


def symbolic_sign(sym_expr: sp.Basic, *, real_symbols: bool = True) -> SymbolicSign:
    """Analyze the sign of a real SymPy expression structurally without guessing."""
    if not sym_expr.free_symbols:
        return _constant_symbolic_sign(sym_expr)
    if sym_expr.has(sp.I):
        return SymbolicSign.UNKNOWN
    for check in (_composite_symbolic_sign, _add_mul_symbolic_sign):
        found = check(sym_expr, real_symbols=real_symbols)
        if found is not SymbolicSign.UNKNOWN:
            return found
    return _sympy_assumption_sign(sym_expr)
