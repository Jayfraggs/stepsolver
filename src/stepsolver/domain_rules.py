"""Domain, pole, special-value, and real-interval verification rules."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise
from typing import TYPE_CHECKING, Literal, cast

import mpmath as mp
import sympy as sp

from stepsolver.ast import (
    ApproximateNumber,
    BinaryExpression,
    BinaryOperator,
    Constant,
    ConstantName,
    Expression,
    FunctionCall,
    Identifier,
    Number,
    OpaqueExpression,
    Operation,
    Query,
    Relation,
    RelationOperator,
    SequenceExpression,
    SolutionDomain,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.errors import BackendError, QueryError
from stepsolver.formatter import format_expression
from stepsolver.results import (
    InlineMath,
    ReasonCode,
    SolutionStep,
    StepNote,
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_equivalence import expressions_equivalent
from stepsolver.sympy_support import query_expression, substitute

if TYPE_CHECKING:
    from collections.abc import Callable

    from stepsolver.sympy_conversion import SympyConverter

_PAIR_ARITY = 2
_BOUNDED_ARITY = 4
_MAX_DISCRETE_SPAN = 200
_MIN_ANTIDERIV_SAMPLES = 12
_BOUNDARY_ABS_LIMIT = 100.0
_PERIODIC_TRIG_LIMIT = 6.0
_COALESCE_TOL = 1e-9
_SPAN_MIN_WIDTH = 1e-4
_BREAKPOINT_IMAG_TOL = 1e-12
_PRECISION_LADDER = (30, 60, 120)
_REAL_IMAG_TOL = 1e-30
_STRICT_ZERO_TOL = 1e-35
_BOUNDARY_TOL = 1e-35
_TEN = 10

_VARIABLE_OPERATIONS: frozenset[Operation] = frozenset(
    {
        Operation.LIMIT,
        Operation.SUM,
        Operation.PRODUCT,
        Operation.DSOLVE,
        Operation.RSOLVE,
    }
)

_MP_UNARY_FUNCS: dict[object, Callable[[float | complex], float | complex]] = {
    sp.sin: mp.sin,
    sp.cos: mp.cos,
    sp.tan: mp.tan,
    sp.sec: mp.sec,
    sp.csc: mp.csc,
    sp.cot: mp.cot,
    sp.asin: mp.asin,
    sp.acos: mp.acos,
    sp.atan: mp.atan,
    sp.asec: mp.asec,
    sp.acsc: mp.acsc,
    sp.acot: mp.acot,
    sp.sinh: mp.sinh,
    sp.cosh: mp.cosh,
    sp.tanh: mp.tanh,
    sp.sech: mp.sech,
    sp.csch: mp.csch,
    sp.coth: mp.coth,
    sp.asinh: mp.asinh,
    sp.acosh: mp.acosh,
    sp.atanh: mp.atanh,
    sp.asech: mp.asech,
    sp.acsch: mp.acsch,
    sp.acoth: mp.acoth,
    sp.exp: mp.exp,
    sp.gamma: mp.gamma,
    sp.factorial: mp.factorial,
    sp.erf: mp.erf,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class DomainFinding:
    """Typed pole or domain violation discovered in an AST or backend expression."""

    kind: Literal[
        "pole",
        "division_by_zero",
        "complex_value",
        "domain_violation",
        "indeterminate",
        "undecidable",
    ]
    reason_code: ReasonCode
    reason: str
    subexpression: Expression
    steps: tuple[SolutionStep, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class AntiderivativeIntervalCheck:
    """Verified interval-by-interval agreement of an antiderivative on the real line."""

    intervals_text: str
    sample_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class _StepSpec:
    rule: str
    cause: Expression
    explanation: str
    note_label: str


@dataclass(frozen=True, slots=True, kw_only=True)
class _PoleMeta:
    kind: Literal["pole", "division_by_zero", "indeterminate"]
    code: ReasonCode
    reason: str


@dataclass(frozen=True, slots=True, kw_only=True)
class _RealRuleInfo:
    requirement_label: str
    requirement_ascii: str
    violation_text: str
    note_label: str
    cause: Expression


def _free_symbol_names(expr: Expression) -> set[str]:
    """Collect free symbol names in an AST expression."""
    names: set[str] = set()
    if isinstance(expr, Symbol):
        names.add(expr.name)
    elif isinstance(expr, UnaryExpression):
        names = _free_symbol_names(expr.operand)
    elif isinstance(expr, (BinaryExpression, Relation)):
        names = _free_symbol_names(expr.left) | _free_symbol_names(expr.right)
    elif isinstance(expr, FunctionCall):
        for arg in expr.arguments:
            names.update(_free_symbol_names(arg))
    elif isinstance(expr, SequenceExpression):
        for item in expr.items:
            names.update(_free_symbol_names(item))
    return names


def _sympy_or_none(converter: SympyConverter, expr: Expression) -> sp.Basic | None:
    """Convert an AST expression to SymPy, returning None for non-scalar containers."""
    try:
        return converter.to_sympy(expr)
    except BackendError:
        return None


def _is_ast_zero(converter: SympyConverter, expr: Expression) -> bool:
    """Return True only when an AST expression converts cleanly and evaluates to zero."""
    sym_expr = _sympy_or_none(converter, expr)
    return sym_expr is not None and is_definitely_zero(sym_expr) is True


def _finite_real_float(val: complex | None) -> float | None:
    """Convert an mpmath scalar value to Python float when finite and real."""
    if val is None or mp.isnan(val) or mp.isinf(val) or abs(mp.im(val)) >= _STRICT_ZERO_TOL:
        return None
    return float(mp.re(val))


def _eval_finite_real_ast(expr: Expression, converter: SympyConverter) -> float | None:
    """Evaluate a constant AST endpoint to a finite real float, or None."""
    sym_expr = _sympy_or_none(converter, expr)
    return None if sym_expr is None else _finite_real_float(_eval_mp_at_dps(sym_expr, 60))


def _skip_variables_for_arg(query: Query, arg_index: int) -> frozenset[str]:
    """Return bound variable names when inspecting one argument of a query."""
    if arg_index != 0 or len(query.arguments) < _PAIR_ARITY:
        return frozenset()
    op = query.operation
    target = query.arguments[1]
    allowed_ops = _VARIABLE_OPERATIONS | {
        Operation.DIFFERENTIATE,
        Operation.INTEGRATE,
        Operation.SOLVE,
        Operation.SOLVE_INEQUALITY,
        Operation.NSOLVE,
    }
    if op not in allowed_ops:
        return frozenset()
    if isinstance(target, Symbol):
        return frozenset({target.name})
    if isinstance(target, FunctionCall) and target.arguments:
        first = target.arguments[0]
        return frozenset({first.name}) if isinstance(first, Symbol) else frozenset()
    if isinstance(target, SequenceExpression) and target.items:
        return frozenset(item.name for item in target.items if isinstance(item, Symbol))
    return frozenset()


def _eval_leaf_mp(
    expr: sp.Basic,
    substitutions: dict[sp.Symbol, float | complex] | None,
) -> float | complex | None:
    """Evaluate SymPy leaf nodes cleanly to mpmath scalar values."""
    leaf_constants: dict[object, float | complex] = {
        sp.pi: mp.pi,
        sp.E: mp.e,
        sp.I: mp.mpc(0, 1),
        sp.oo: mp.inf,
        -sp.oo: -mp.inf,
        sp.nan: mp.nan,
        sp.zoo: mp.nan,
    }
    result: float | complex | None = None
    if substitutions and isinstance(expr, sp.Symbol) and expr in substitutions:
        result = substitutions[expr]
    elif expr in leaf_constants:
        result = leaf_constants[expr]
    elif isinstance(expr, sp.Integer):
        result = mp.mpf(int(expr.p))
    elif isinstance(expr, sp.Rational):
        result = mp.mpf(int(expr.p)) / mp.mpf(int(expr.q))
    elif isinstance(expr, sp.Float):
        result = mp.mpf(str(expr))
    return result


def _eval_pow_mp(
    base_expr: sp.Basic,
    exp_expr: sp.Basic,
    substitutions: dict[sp.Symbol, float | complex] | None,
) -> float | complex:
    base_val = _eval_sympy_mp(base_expr, substitutions)
    exp_val = _eval_sympy_mp(exp_expr, substitutions)
    if (
        isinstance(exp_expr, sp.Rational)
        and exp_expr.q % _PAIR_ARITY == 1
        and abs(mp.im(base_val)) < _STRICT_ZERO_TOL
        and mp.re(base_val) < 0
    ):
        exp_mp = mp.mpf(int(exp_expr.p)) / mp.mpf(int(exp_expr.q))
        mag = (
            float((-mp.re(base_val)) ** exp_mp)
            if isinstance(base_val, (int, float))
            else ((-mp.re(base_val)) ** exp_mp)
        )
        return -mag if exp_expr.p % _PAIR_ARITY == 1 else mag
    return base_val**exp_val


def _eval_sign_mp(
    arg: sp.Basic, substitutions: dict[sp.Symbol, float | complex] | None
) -> float | complex:
    val = _eval_sympy_mp(arg, substitutions)
    if abs(mp.im(val)) < _STRICT_ZERO_TOL:
        re_v = mp.re(val)
        return mp.mpf(1) if re_v > 0 else (mp.mpf(-1) if re_v < 0 else mp.mpf(0))
    return val / abs(val)


def _eval_log_mp(
    args: tuple[sp.Basic, ...], substitutions: dict[sp.Symbol, float | complex] | None
) -> float | complex:
    if len(args) == 1:
        return mp.log(_eval_sympy_mp(args[0], substitutions))
    return mp.log(_eval_sympy_mp(args[0], substitutions), _eval_sympy_mp(args[1], substitutions))


def _eval_special_fn_mp(
    expr: sp.Basic,
    substitutions: dict[sp.Symbol, float | complex] | None,
) -> float | complex | None:
    special_handlers: dict[object, Callable[[tuple[sp.Basic, ...]], float | complex]] = {
        sp.Abs: lambda args: abs(_eval_sympy_mp(args[0], substitutions)),
        sp.sign: lambda args: _eval_sign_mp(args[0], substitutions),
        sp.log: lambda args: _eval_log_mp(args, substitutions),
        sp.re: lambda args: mp.re(_eval_sympy_mp(args[0], substitutions)),
        sp.im: lambda args: mp.im(_eval_sympy_mp(args[0], substitutions)),
        sp.conjugate: lambda args: mp.conj(_eval_sympy_mp(args[0], substitutions)),
        sp.atan2: lambda args: mp.atan2(
            mp.re(_eval_sympy_mp(args[0], substitutions)),
            mp.re(_eval_sympy_mp(args[1], substitutions)),
        ),
    }
    handler = special_handlers.get(expr.func)
    if handler is not None:
        return handler(expr.args)
    unary_fn = _MP_UNARY_FUNCS.get(expr.func)
    if unary_fn is not None and len(expr.args) == 1:
        return unary_fn(_eval_sympy_mp(expr.args[0], substitutions))
    return None


def _eval_piecewise_mp(
    expr: sp.Basic,
    substitutions: dict[sp.Symbol, float | complex] | None,
) -> float | complex:
    pairs = cast("tuple[tuple[sp.Basic, sp.Basic], ...]", expr.args)
    for branch_expr, cond in pairs:
        if cond == sp.true or _eval_cond_mp(cond, substitutions):
            return _eval_sympy_mp(branch_expr, substitutions)
    msg = "no matching piecewise branch"
    raise ValueError(msg)


def _eval_sympy_mp(
    expr: sp.Basic,
    substitutions: dict[sp.Symbol, float | complex] | None = None,
) -> float | complex:
    """Evaluate a SymPy scalar inside active ``mpmath.workdps`` without lambdify."""
    leaf = _eval_leaf_mp(expr, substitutions)
    if leaf is not None:
        return leaf
    if isinstance(expr, sp.Symbol):
        msg = f"unbound symbol {expr}"
        raise TypeError(msg)
    if expr.func is sp.Add:
        total: float | complex = mp.mpf(0)
        for term in expr.args:
            total += _eval_sympy_mp(term, substitutions)
        return total
    if expr.func is sp.Mul:
        prod: float | complex = mp.mpf(1)
        for factor in expr.args:
            prod *= _eval_sympy_mp(factor, substitutions)
        return prod
    if expr.func is sp.Pow:
        return _eval_pow_mp(expr.args[0], expr.args[1], substitutions)
    if expr.func is sp.Piecewise:
        return _eval_piecewise_mp(expr, substitutions)
    special = _eval_special_fn_mp(expr, substitutions)
    if special is not None:
        return special
    msg = f"unsupported sympy node {expr.func}"
    raise ValueError(msg)


def _eval_rel_mp(
    cond: sp.Relational, substitutions: dict[sp.Symbol, float | complex] | None
) -> bool:
    lhs = mp.re(_eval_sympy_mp(cond.lhs, substitutions))
    rhs = mp.re(_eval_sympy_mp(cond.rhs, substitutions))
    if isinstance(cond, sp.StrictLessThan):
        return bool(lhs < rhs)
    if isinstance(cond, sp.LessThan):
        return bool(lhs <= rhs)
    if isinstance(cond, sp.StrictGreaterThan):
        return bool(lhs > rhs)
    if isinstance(cond, sp.GreaterThan):
        return bool(lhs >= rhs)
    if isinstance(cond, sp.Equality):
        return bool(abs(lhs - rhs) < _REAL_IMAG_TOL)
    if isinstance(cond, sp.Unequality):
        return bool(abs(lhs - rhs) >= _REAL_IMAG_TOL)
    msg = f"unsupported relation {cond}"
    raise ValueError(msg)


def _eval_cond_mp(cond: sp.Basic, substitutions: dict[sp.Symbol, float | complex] | None) -> bool:
    """Evaluate a relational condition numerically in mpmath."""
    if cond is sp.true:
        return True
    if cond is sp.false:
        return False
    if isinstance(cond, sp.And):
        return all(_eval_cond_mp(arg, substitutions) for arg in cond.args)
    if isinstance(cond, sp.Or):
        return any(_eval_cond_mp(arg, substitutions) for arg in cond.args)
    if isinstance(cond, sp.Not):
        return not _eval_cond_mp(cond.args[0], substitutions)
    if isinstance(cond, sp.Rel):
        return _eval_rel_mp(cond, substitutions)
    msg = f"unsupported condition {cond}"
    raise ValueError(msg)


def _eval_mp_at_dps(sym_expr: sp.Basic, dps: int) -> float | complex | None:
    """Evaluate a constant SymPy expression at ``dps`` digits, returning None on error/nan/inf."""
    try:
        with mp.workdps(dps):
            val = _eval_sympy_mp(sym_expr)
    except (BackendError, QueryError, TypeError, ValueError, ZeroDivisionError):
        return None
    if mp.isnan(val) or mp.isinf(val):
        return None
    return val


def is_definitely_zero(sym_expr: sp.Basic) -> bool | None:
    """Decide whether a constant SymPy expression is zero, nonzero, or undecidable."""
    if sym_expr == sp.Integer(0):
        return True
    if isinstance(sym_expr, (sp.Integer, sp.Rational)):
        return False
    if sym_expr.free_symbols:
        return True if expressions_equivalent(sym_expr, sp.Integer(0)) else None
    for dps in _PRECISION_LADDER:
        val = _eval_mp_at_dps(sym_expr, dps)
        if val is None:
            break
        tol = float(_TEN) ** (-(dps // _PAIR_ARITY))
        if abs(val) > tol:
            return False
    try:
        if expressions_equivalent(sym_expr, sp.Integer(0)):
            return True
    except (BackendError, QueryError, TypeError, ValueError):
        pass
    eq = sym_expr.equals(sp.Integer(0))
    return eq if eq in {True, False} else None


def exact_integer_value(sym_expr: sp.Basic) -> int | None:
    """Extract an exact Python int if a constant expression simplifies to one."""
    if isinstance(sym_expr, sp.Integer):
        return int(sym_expr)
    if sym_expr.free_symbols or not sym_expr.is_number:
        return None
    val = _eval_mp_at_dps(sym_expr, 60)
    if val is None or abs(mp.im(val)) >= _STRICT_ZERO_TOL:
        return None
    re_val = mp.re(val)
    candidate = int(mp.nint(re_val))
    if abs(re_val - candidate) < _STRICT_ZERO_TOL and (
        sp.simplify(sym_expr - sp.Integer(candidate)) == sp.Integer(0)
    ):
        return candidate
    return None


def _exact_rational_value(sym_expr: sp.Basic) -> Fraction | None:
    """Extract an exact Fraction for simple rational powers or constants."""
    if isinstance(sym_expr, sp.Integer):
        return Fraction(int(sym_expr), 1)
    if isinstance(sym_expr, sp.Rational):
        return Fraction(int(sym_expr.p), int(sym_expr.q))
    if sym_expr.free_symbols or not sym_expr.is_number:
        return None
    simplified = sp.nsimplify(sym_expr, rational=False)
    if isinstance(simplified, sp.Integer):
        return Fraction(int(simplified), 1)
    if isinstance(simplified, sp.Rational):
        return Fraction(int(simplified.p), int(simplified.q))
    return None


def _pole_steps(
    query: Query,
    subexpression: Expression,
    spec: _StepSpec,
) -> tuple[SolutionStep, ...]:
    """Build three classroom steps showing the vanishing denominator/pole condition."""
    sub_text = format_expression(subexpression)
    undefined_msg = (
        "An expression with a pole, division by zero, or indeterminate form cannot be "
        "assigned a finite value, so the whole expression is undefined."
    )
    return (
        SolutionStep(
            rule="Identify the critical subexpression",
            before=query_expression(query),
            after=subexpression,
            explanation=(
                f"Inspect {sub_text} for a singularity, zero denominator, or indeterminate form."
            ),
            explanation_parts=(
                "Inspect ",
                InlineMath(expression=subexpression),
                " for a singularity, zero denominator, or indeterminate form.",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Isolated the critical subexpression prior to evaluation.",
            ),
        ),
        SolutionStep(
            rule=spec.rule,
            before=subexpression,
            after=spec.cause,
            explanation=spec.explanation,
            explanation_parts=(
                spec.explanation,
                " (",
                InlineMath(expression=spec.cause),
                ")",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="The denominator or singularity condition holds exactly.",
            ),
            notes=(StepNote(label=spec.note_label, expression=spec.cause),),
        ),
        SolutionStep(
            rule="Conclude the expression is undefined",
            before=query_expression(query),
            after=OpaqueExpression(text="undefined"),
            explanation=undefined_msg,
            explanation_parts=(undefined_msg,),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Stops cleanly at the singularity without returning an infinite sentinel.",
            ),
        ),
    )


def _is_negative_constant(sym_expr: sp.Basic) -> bool:
    """Return True if a constant SymPy expression is strictly negative."""
    val = _eval_mp_at_dps(sym_expr, 60)
    if val is not None and abs(mp.im(val)) < _STRICT_ZERO_TOL:
        return bool(mp.re(val) < -_STRICT_ZERO_TOL)
    return sp.simplify(sym_expr).is_negative is True


def _pole_finding(
    query: Query,
    node: Expression,
    meta: _PoleMeta,
    spec: _StepSpec,
) -> DomainFinding:
    return DomainFinding(
        kind=meta.kind,
        reason_code=meta.code,
        reason=meta.reason,
        subexpression=node,
        steps=_pole_steps(query, node, spec),
    )


def _inspect_binary_poles(
    query: Query,
    node: BinaryExpression,
    converter: SympyConverter,
) -> DomainFinding | None:
    left_child = _inspect_constant_node_for_poles(query, node.left, converter)
    if left_child is not None:
        return left_child
    right_child = _inspect_constant_node_for_poles(query, node.right, converter)
    if right_child is not None:
        return right_child
    if node.operator is BinaryOperator.DIVIDE and _is_ast_zero(converter, node.right):
        cond_expr = Relation(
            operator=RelationOperator.EQUAL,
            left=node.right,
            right=Number(value=Fraction(0)),
        )
        return DomainFinding(
            kind="division_by_zero",
            reason_code=ReasonCode.DIVISION_BY_ZERO,
            reason="This expression is undefined because a denominator is zero.",
            subexpression=node.right,
            steps=_pole_steps(
                query,
                node.right,
                _StepSpec(
                    rule="Evaluate the denominator",
                    cause=cond_expr,
                    explanation="Evaluating the denominator shows that it equals exactly zero.",
                    note_label="Zero denominator",
                ),
            ),
        )
    if node.operator is BinaryOperator.POWER and _is_ast_zero(converter, node.left):
        return _inspect_zero_base_power(query, node, converter)
    return None


def _inspect_zero_base_power(
    query: Query,
    node: BinaryExpression,
    converter: SympyConverter,
) -> DomainFinding | None:
    exp_sym = _sympy_or_none(converter, node.right)
    if exp_sym is None:
        return None
    if is_definitely_zero(exp_sym) is True:
        return _pole_finding(
            query,
            node,
            _PoleMeta(
                kind="indeterminate",
                code=ReasonCode.INDETERMINATE,
                reason="The form 0^0 is indeterminate without a limiting context.",
            ),
            _StepSpec(
                rule="Identify indeterminate 0^0 form",
                cause=Relation(
                    operator=RelationOperator.EQUAL,
                    left=node,
                    right=OpaqueExpression(text="indeterminate"),
                ),
                explanation="Both base and exponent evaluate to 0, leaving 0^0 undefined.",
                note_label="Indeterminate power",
            ),
        )
    if _is_negative_constant(exp_sym):
        return _pole_finding(
            query,
            node,
            _PoleMeta(
                kind="pole",
                code=ReasonCode.DIVISION_BY_ZERO,
                reason="Zero raised to a negative power is undefined (division by zero).",
            ),
            _StepSpec(
                rule="Rewrite the negative exponent as a reciprocal",
                cause=Relation(
                    operator=RelationOperator.EQUAL,
                    left=node.left,
                    right=Number(value=Fraction(0)),
                ),
                explanation="A negative exponent places 0 in the denominator, dividing by zero.",
                note_label="Zero denominator",
            ),
        )
    return None


def _inspect_unary_poles(
    query: Query,
    node: UnaryExpression,
    converter: SympyConverter,
) -> DomainFinding | None:
    child = _inspect_constant_node_for_poles(query, node.operand, converter)
    if child is not None:
        return child
    if node.operator is UnaryOperator.FACTORIAL:
        int_val = exact_integer_value(converter.to_sympy(node.operand))
        if int_val is not None and int_val < 0:
            return _pole_finding(
                query,
                node,
                _PoleMeta(
                    kind="pole",
                    code=ReasonCode.POLE,
                    reason=(
                        f"Factorial is undefined at negative integer {int_val} (Gamma has a pole)."
                    ),
                ),
                _StepSpec(
                    rule="Check factorial argument at negative integers",
                    cause=Relation(
                        operator=RelationOperator.EQUAL,
                        left=node.operand,
                        right=Number(value=Fraction(int_val)),
                    ),
                    explanation=(
                        "Factorial has simple poles at negative integers where Gamma diverges."
                    ),
                    note_label="Pole of factorial",
                ),
            )
    return None


def _inspect_constant_node_for_poles(
    query: Query,
    node: Expression,
    converter: SympyConverter,
) -> DomainFinding | None:
    """Inspect a symbol-free AST node bottom-up for poles, zero divisors, or log(0)."""
    finding: DomainFinding | None = None
    if isinstance(node, UnaryExpression):
        finding = _inspect_unary_poles(query, node, converter)
    elif isinstance(node, BinaryExpression):
        finding = _inspect_binary_poles(query, node, converter)
    elif isinstance(node, FunctionCall):
        finding = next(
            (
                found
                for arg in node.arguments
                if (found := _inspect_constant_node_for_poles(query, arg, converter)) is not None
            ),
            None,
        )
        if finding is None:
            finding = _inspect_constant_call_for_poles(query, node, converter)
    elif isinstance(node, Relation):
        finding = _inspect_constant_node_for_poles(
            query, node.left, converter
        ) or _inspect_constant_node_for_poles(query, node.right, converter)
    elif isinstance(node, SequenceExpression):
        finding = next(
            (
                f
                for item in node.items
                if (f := _inspect_constant_node_for_poles(query, item, converter)) is not None
            ),
            None,
        )
    return finding


def _inspect_trig_call_poles(
    query: Query,
    node: FunctionCall,
    name: str,
    converter: SympyConverter,
) -> DomainFinding | None:
    arg_expr = node.arguments[0]
    arg_sym = converter.to_sympy(arg_expr)
    denom_name = "cos" if name in {"tan", "sec"} else "sin"
    denom_sym = sp.cos(arg_sym) if denom_name == "cos" else sp.sin(arg_sym)
    if is_definitely_zero(denom_sym) is not True:
        return None
    cond_expr = Relation(
        operator=RelationOperator.EQUAL,
        left=FunctionCall(name=Identifier(denom_name), arguments=(arg_expr,)),
        right=Number(value=Fraction(0)),
    )
    return _pole_finding(
        query,
        node,
        _PoleMeta(
            kind="pole",
            code=ReasonCode.POLE,
            reason=f"{name}(x) has a pole where {denom_name}(x) = 0.",
        ),
        _StepSpec(
            rule=f"Check the {denom_name} denominator",
            cause=cond_expr,
            explanation=f"Rewriting {name} shows its {denom_name} denominator equals zero.",
            note_label=f"Zero {denom_name} denominator",
        ),
    )


def _inspect_constant_call_for_poles(
    query: Query,
    node: FunctionCall,
    converter: SympyConverter,
) -> DomainFinding | None:
    """Check one constant FunctionCall for trigonometric, factorial, gamma, or log poles."""
    name = str(node.name)
    if name in {"tan", "sec", "cot", "csc"} and len(node.arguments) == 1:
        return _inspect_trig_call_poles(query, node, name, converter)
    if name in {"factorial", "gamma"} and len(node.arguments) == 1:
        int_val = exact_integer_value(converter.to_sympy(node.arguments[0]))
        bad = int_val is not None and (int_val < 0 if name == "factorial" else int_val <= 0)
        if bad and int_val is not None:
            return _pole_finding(
                query,
                node,
                _PoleMeta(
                    kind="pole",
                    code=ReasonCode.POLE,
                    reason=f"{name}({int_val}) is undefined at this integer pole.",
                ),
                _StepSpec(
                    rule=f"Check {name} domain at integers",
                    cause=Relation(
                        operator=RelationOperator.EQUAL,
                        left=node.arguments[0],
                        right=Number(value=Fraction(int_val)),
                    ),
                    explanation=f"The {name} function has a simple pole at {int_val}.",
                    note_label=f"{name.capitalize()} pole",
                ),
            )
    if name in {"log", "ln"} and len(node.arguments) in {1, _PAIR_ARITY}:
        return _inspect_log_call_poles(query, node, converter)
    return None


def _inspect_log_call_poles(
    query: Query,
    node: FunctionCall,
    converter: SympyConverter,
) -> DomainFinding | None:
    arg_expr = node.arguments[0]
    if is_definitely_zero(converter.to_sympy(arg_expr)) is True:
        return _pole_finding(
            query,
            node,
            _PoleMeta(kind="pole", code=ReasonCode.POLE, reason="Logarithm is undefined at zero."),
            _StepSpec(
                rule="Check logarithm argument",
                cause=Relation(
                    operator=RelationOperator.EQUAL,
                    left=arg_expr,
                    right=Number(value=Fraction(0)),
                ),
                explanation="ln(0) diverges to infinity and is undefined.",
                note_label="Logarithmic singularity",
            ),
        )
    if len(node.arguments) == _PAIR_ARITY:
        base_expr = node.arguments[1]
        base_sym = converter.to_sympy(base_expr)
        b_is_zero = is_definitely_zero(base_sym) is True
        b_is_one = is_definitely_zero(base_sym - 1) is True
        if b_is_zero or b_is_one:
            return _pole_finding(
                query,
                node,
                _PoleMeta(
                    kind="pole",
                    code=ReasonCode.DOMAIN_VIOLATION,
                    reason="Logarithm base cannot be 0 or 1.",
                ),
                _StepSpec(
                    rule="Check logarithm base",
                    cause=Relation(
                        operator=RelationOperator.EQUAL,
                        left=base_expr,
                        right=Number(value=Fraction(0 if b_is_zero else 1)),
                    ),
                    explanation="Change of base divides by ln(b), so base 0 and 1 are invalid.",
                    note_label="Invalid logarithm base",
                ),
            )
    return None


def _walk_for_constant_poles(
    query: Query,
    node: Expression,
    converter: SympyConverter,
) -> DomainFinding | None:
    """Walk an expression tree checking symbol-free subtrees for poles/singularities."""
    if not _free_symbol_names(node):
        return _inspect_constant_node_for_poles(query, node, converter)
    children: tuple[Expression, ...] = ()
    if isinstance(node, UnaryExpression):
        children = (node.operand,)
    elif isinstance(node, (BinaryExpression, Relation)):
        children = (node.left, node.right)
    elif isinstance(node, FunctionCall):
        children = node.arguments
    elif isinstance(node, SequenceExpression):
        children = node.items
    for child in children:
        found = _walk_for_constant_poles(query, child, converter)
        if found is not None:
            return found
    return None


def inspect_query_poles(query: Query, converter: SympyConverter) -> DomainFinding | None:
    """Detect poles and undefined constant singularities anywhere in a query."""
    for idx, arg in enumerate(query.arguments):
        _ = _skip_variables_for_arg(query, idx)
        found = _walk_for_constant_poles(query, arg, converter)
        if found is not None:
            return found
    return None


def _collect_breakpoint_probes(exprs: tuple[sp.Basic, ...]) -> list[sp.Basic]:
    probes: list[sp.Basic] = []
    for expr in exprs:
        try:
            _num, den = sp.fraction(sp.together(expr))
        except (TypeError, ValueError):
            den = sp.Integer(1)
        if den != sp.Integer(1):
            probes.append(den)
        for atom in expr.atoms(sp.Pow):
            exp = atom.args[1]
            if not isinstance(exp, sp.Integer) or exp < 0:
                probes.append(atom.args[0])
        probes.extend(atom.args[0] for atom in expr.atoms(sp.log, sp.Abs))
        probes.extend(sp.cos(atom.args[0]) for atom in expr.atoms(sp.tan, sp.sec))
        probes.extend(sp.sin(atom.args[0]) for atom in expr.atoms(sp.cot, sp.csc))
        for atom in expr.atoms(sp.asin, sp.acos, sp.asec, sp.acsc):
            probes.extend((atom.args[0] - 1, atom.args[0] + 1))
            if atom.func in {sp.asec, sp.acsc}:
                probes.append(atom.args[0])
    return probes


def _add_periodic_trig_breakpoints(candidates: set[float]) -> None:
    for mult in (-3, -2, -1, 0, 1, 2, 3):
        for half in (0.0, 0.5):
            pt = (mult + half) * math.pi
            if -_PERIODIC_TRIG_LIMIT <= pt <= _PERIODIC_TRIG_LIMIT:
                candidates.add(round(pt, 10))


def _collect_real_breakpoints(
    exprs: tuple[sp.Basic, ...],
    variable: sp.Symbol,
) -> list[float]:
    """Collect finite real critical breakpoints (poles, branch points, Abs corners)."""
    candidates: set[float] = {-4.0, -2.0, -1.0, 0.0, 1.0, 2.0, 4.0}
    for probe in _collect_breakpoint_probes(exprs):
        if probe.free_symbols != {variable}:
            continue
        try:
            sol = sp.solveset(sp.Eq(probe, 0), variable, domain=sp.S.Reals)
        except (NotImplementedError, TypeError, ValueError):
            continue
        if isinstance(sol, sp.FiniteSet):
            for item in sol:
                try:
                    val = complex(str(item.evalf()))
                except (TypeError, ValueError):
                    continue
                if (
                    abs(val.imag) < _BREAKPOINT_IMAG_TOL
                    and -_BOUNDARY_ABS_LIMIT < val.real < _BOUNDARY_ABS_LIMIT
                ):
                    candidates.add(round(val.real, 10))
        elif probe.has(sp.cos, sp.sin):
            _add_periodic_trig_breakpoints(candidates)
    return sorted(candidates)


def _format_valid_intervals(intervals: list[tuple[float | None, float | None]]) -> str:
    """Render coalesced open real intervals in human interval notation."""
    if not intervals:
        return "(-oo, oo)"
    merged: list[tuple[float | None, float | None]] = [intervals[0]]
    for lo, hi in intervals[1:]:
        prev_lo, prev_hi = merged[-1]
        if prev_hi is not None and lo is not None and abs(prev_hi - lo) < _COALESCE_TOL:
            merged[-1] = (prev_lo, hi)
        else:
            merged.append((lo, hi))
    return " U ".join(
        f"({'-oo' if lo is None else f'{lo:g}'}, {'oo' if hi is None else f'{hi:g}'})"
        for lo, hi in merged
    )


def _check_single_interval(
    integrand_sym: sp.Basic,
    clean_anti: sp.Basic,
    variable_sym: sp.Symbol,
    span: tuple[float, float],
) -> int:
    """Sample certified rationals inside one open interval; returns -1 on mismatch."""
    span_lo, span_hi = span
    width = span_hi - span_lo
    fractions = (Fraction(1, 5), Fraction(1, 3), Fraction(1, 2), Fraction(2, 3), Fraction(4, 5))
    agreed = 0
    for frac in fractions:
        sample_q = Fraction(span_lo + float(frac) * width).limit_denominator(10_000)
        if not (span_lo < float(sample_q) < span_hi):
            continue
        x_mp = mp.mpf(sample_q.numerator) / mp.mpf(sample_q.denominator)
        try:
            f_val = _eval_sympy_mp(integrand_sym, {variable_sym: x_mp})
            anti_val = _eval_sympy_mp(clean_anti, {variable_sym: x_mp})
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if any(mp.isnan(v) or mp.isinf(v) for v in (f_val, anti_val)):
            continue
        if max(abs(mp.im(f_val)), abs(mp.im(anti_val))) > _REAL_IMAG_TOL:
            continue
        try:
            deriv_val = mp.diff(lambda t: _eval_sympy_mp(clean_anti, {variable_sym: t}), x_mp)
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if mp.isnan(deriv_val) or mp.isinf(deriv_val) or abs(mp.im(deriv_val)) > _REAL_IMAG_TOL:
            return -1
        scale = max(mp.mpf(1), abs(mp.re(f_val)))
        if abs(mp.re(deriv_val) - mp.re(f_val)) > _REAL_IMAG_TOL * scale:
            return -1
        agreed += 1
    return agreed


def verify_antiderivative_on_real_intervals(
    integrand_sym: sp.Basic,
    antiderivative_sym: sp.Basic,
    variable_sym: sp.Symbol,
) -> AntiderivativeIntervalCheck | None:
    """Verify F'(x) = f(x) numerically at >=12 rational sample points across open real intervals."""
    if antiderivative_sym.free_symbols - {variable_sym, sp.Symbol("C")}:
        return None
    if integrand_sym.free_symbols - {variable_sym}:
        return None
    clean_anti = antiderivative_sym.subs(sp.Symbol("C"), sp.Integer(0))
    breaks = _collect_real_breakpoints((integrand_sym, clean_anti), variable_sym)
    raw_spans: list[tuple[float, float, float | None, float | None]] = (
        [
            (breaks[0] - 2.0, breaks[0], None, breaks[0]),
            *(
                (left, right, left, right)
                for left, right in pairwise(breaks)
                if right - left > _SPAN_MIN_WIDTH
            ),
            (breaks[-1], breaks[-1] + 2.0, breaks[-1], None),
        ]
        if breaks
        else [(-3.0, 3.0, None, None)]
    )
    valid_intervals: list[tuple[float | None, float | None]] = []
    agreed = 0
    with mp.workdps(60):
        for span_lo, span_hi, label_lo, label_hi in raw_spans:
            count = _check_single_interval(
                integrand_sym, clean_anti, variable_sym, (span_lo, span_hi)
            )
            if count < 0:
                return None
            if count > 0:
                agreed += count
                valid_intervals.append((label_lo, label_hi))
    if agreed < _MIN_ANTIDERIV_SAMPLES or not valid_intervals:
        return None
    return AntiderivativeIntervalCheck(
        intervals_text=_format_valid_intervals(valid_intervals),
        sample_count=agreed,
    )


def has_real_odd_denominator_exponent(exp_expr: Expression, converter: SympyConverter) -> bool:
    """Return True if an exponent AST node is an exact rational p/q with odd denominator q."""
    frac = _exact_rational_value(converter.to_sympy(exp_expr))
    return frac is not None and frac.denominator % _PAIR_ARITY == 1


def constant_real_power(
    base: Fraction | float,
    exp_expr: Expression,
    converter: SympyConverter,
) -> bool:
    """Placeholder helper exposing rational check consistently."""
    _ = base
    return has_real_odd_denominator_exponent(exp_expr, converter)


def _real_domain_steps(
    query: Query,
    subexpression: Expression,
    arg_expr: Expression,
    info: _RealRuleInfo,
) -> tuple[SolutionStep, ...]:
    """Build three classroom steps explaining a real-domain violation."""
    sub_text = format_expression(subexpression)
    real_symbol = OpaqueExpression(text="R")
    return (
        SolutionStep(
            rule="State the real-domain requirement",
            before=query_expression(query),
            after=subexpression,
            explanation=f"Over the real numbers R, {sub_text} requires {info.requirement_ascii}.",
            explanation_parts=(
                "Over the real numbers ",
                InlineMath(expression=real_symbol),
                ", ",
                InlineMath(expression=subexpression),
                " requires ",
                InlineMath(expression=info.cause),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Checked domain constraint: {info.requirement_label}.",
            ),
            notes=(StepNote(label="Real-domain requirement", expression=info.cause),),
        ),
        SolutionStep(
            rule="Evaluate the argument against the domain",
            before=subexpression,
            after=info.cause,
            explanation=info.violation_text,
            explanation_parts=(
                info.violation_text,
                " (argument: ",
                InlineMath(expression=arg_expr),
                ", check: ",
                InlineMath(expression=info.cause),
                ")",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Certified numeric and symbolic evaluation proves the value leaves R.",
            ),
            notes=(StepNote(label=info.note_label, expression=info.cause),),
        ),
        SolutionStep(
            rule="Conclude the expression is undefined in the real domain",
            before=query_expression(query),
            after=OpaqueExpression(text="undefined"),
            explanation=(
                "Because the expression produces a non-real value, it is undefined over the "
                "real domain R."
            ),
            explanation_parts=(
                "Because the expression produces a non-real value, it is undefined over ",
                InlineMath(expression=real_symbol),
                ".",
            ),
            verification=Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="Strict real-domain evaluation forbids complex intermediates.",
            ),
        ),
    )


def _real_sign_cmp(sym_expr: sp.Basic) -> int | None:
    """Return -1 (< 0), 0 (== 0), 1 (> 0), or None if undecidable."""
    if is_definitely_zero(sym_expr) is True:
        return 0
    for dps in _PRECISION_LADDER:
        val = _eval_mp_at_dps(sym_expr, dps)
        if val is None:
            break
        tol = float(_TEN) ** (-(dps // _PAIR_ARITY))
        if abs(mp.im(val)) > tol:
            return None
        re_v = mp.re(val)
        if re_v > tol:
            return 1
        if re_v < -tol:
            return -1
    return None


def _exact_rational_ast_exponent(expr: Expression, converter: SympyConverter) -> Fraction | None:
    """Extract an exact reduced rational exponent if constant."""
    if _free_symbol_names(expr):
        return None
    sym_expr = _sympy_or_none(converter, expr)
    return None if sym_expr is None else _exact_rational_value(sym_expr)


def _eval_real_unary(
    query: Query,
    node: UnaryExpression,
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    val, finding = _eval_real_ast_node(query, node.operand, converter)
    if finding is not None or val is None:
        return None, finding
    if node.operator is UnaryOperator.POSITIVE:
        return val, None
    if node.operator is UnaryOperator.NEGATIVE:
        return -val, None
    op_sym = _sympy_or_none(converter, node.operand)
    int_val = None if op_sym is None else exact_integer_value(op_sym)
    if int_val is not None and int_val < 0:
        return None, _pole_finding(
            query,
            node,
            _PoleMeta(
                kind="pole",
                code=ReasonCode.POLE,
                reason=f"Factorial is undefined at negative integer {int_val}.",
            ),
            _StepSpec(
                rule="Check factorial argument at negative integers",
                cause=Relation(
                    operator=RelationOperator.EQUAL,
                    left=node.operand,
                    right=Number(value=Fraction(int_val)),
                ),
                explanation="Negative integers are poles of the factorial function.",
                note_label="Factorial pole",
            ),
        )
    return mp.re(mp.factorial(val)), None


def _eval_real_binary(
    query: Query,
    node: BinaryExpression,
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    l_val, l_finding = _eval_real_ast_node(query, node.left, converter)
    if l_finding is not None:
        return None, l_finding
    r_val, r_finding = _eval_real_ast_node(query, node.right, converter)
    if r_finding is not None or l_val is None or r_val is None:
        return None, r_finding
    if node.operator in {BinaryOperator.ADD, BinaryOperator.SUBTRACT, BinaryOperator.MULTIPLY}:
        val = (
            l_val + r_val
            if node.operator is BinaryOperator.ADD
            else l_val - r_val
            if node.operator is BinaryOperator.SUBTRACT
            else l_val * r_val
        )
        return val, None
    if node.operator is BinaryOperator.DIVIDE:
        if (
            abs(r_val) < _STRICT_ZERO_TOL
            and is_definitely_zero(converter.to_sympy(node.right)) is True
        ):
            return None, DomainFinding(
                kind="division_by_zero",
                reason_code=ReasonCode.DIVISION_BY_ZERO,
                reason="This expression is undefined because a denominator is zero.",
                subexpression=node.right,
                steps=_pole_steps(
                    query,
                    node.right,
                    _StepSpec(
                        rule="Evaluate the denominator",
                        cause=Relation(
                            operator=RelationOperator.EQUAL,
                            left=node.right,
                            right=Number(value=Fraction(0)),
                        ),
                        explanation="Evaluating the denominator shows that it equals zero.",
                        note_label="Zero denominator",
                    ),
                ),
            )
        return l_val / r_val, None
    return _eval_real_power(query, node, l_val, r_val, converter)


def _eval_real_ast_node(
    query: Query,
    node: Expression,
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    """Bottom-up constant AST evaluator enforcing strict real-domain semantics."""
    result: tuple[float | None, DomainFinding | None] = (None, None)
    if _free_symbol_names(node):
        result = _eval_partial_real_children(query, node, converter)
    elif isinstance(node, Number):
        result = (mp.mpf(node.value.numerator) / mp.mpf(node.value.denominator), None)
    elif isinstance(node, ApproximateNumber):
        result = (mp.mpf(node.text), None)
    elif isinstance(node, Constant):
        result = _eval_real_constant(query, node)
    elif isinstance(node, UnaryExpression):
        result = _eval_real_unary(query, node, converter)
    elif isinstance(node, BinaryExpression):
        result = _eval_real_binary(query, node, converter)
    elif isinstance(node, FunctionCall):
        result = _eval_real_call_args(query, node, converter)
    else:
        result = _eval_partial_real_children(query, node, converter)
    return result


def _eval_partial_real_children(
    query: Query,
    node: Expression,
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    children: tuple[Expression, ...] = ()
    if isinstance(node, UnaryExpression):
        children = (node.operand,)
    elif isinstance(node, (BinaryExpression, Relation)):
        children = (node.left, node.right)
    elif isinstance(node, FunctionCall):
        children = node.arguments
    elif isinstance(node, SequenceExpression):
        children = node.items
    for child in children:
        _, finding = _eval_real_ast_node(query, child, converter)
        if finding is not None:
            return None, finding
    return None, None


def _eval_real_constant(
    query: Query,
    node: Constant,
) -> tuple[float | None, DomainFinding | None]:
    if node.name is ConstantName.PI:
        return mp.pi, None
    if node.name is ConstantName.E:
        return mp.e, None
    if node.name is ConstantName.INFINITY:
        return mp.inf, None
    cause = OpaqueExpression(text="i not in R")
    return None, DomainFinding(
        kind="complex_value",
        reason_code=ReasonCode.DOMAIN_VIOLATION,
        reason="Imaginary constant 'i' is not in the real domain.",
        subexpression=node,
        steps=_real_domain_steps(
            query,
            node,
            node,
            _RealRuleInfo(
                requirement_label="real numbers only",
                requirement_ascii="i not in R",
                violation_text="The imaginary unit i lies outside the real number line.",
                note_label="Non-real constant",
                cause=cause,
            ),
        ),
    )


def _eval_real_call_args(
    query: Query,
    node: FunctionCall,
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    arg_vals: list[float] = []
    for arg in node.arguments:
        a_val, finding = _eval_real_ast_node(query, arg, converter)
        if finding is not None or a_val is None:
            return None, finding
        arg_vals.append(a_val)
    return _eval_real_function(query, node, tuple(arg_vals), converter)


def _eval_real_power(
    query: Query,
    node: BinaryExpression,
    l_val: float,
    r_val: float,
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    """Evaluate a^b strictly in R with the real odd-denominator root convention."""
    l_zero = abs(l_val) < _STRICT_ZERO_TOL and (
        is_definitely_zero(converter.to_sympy(node.left)) is True
    )
    if l_zero:
        r_zero = abs(r_val) < _STRICT_ZERO_TOL and (
            is_definitely_zero(converter.to_sympy(node.right)) is True
        )
        if r_zero:
            return None, _pole_finding(
                query,
                node,
                _PoleMeta(
                    kind="indeterminate",
                    code=ReasonCode.INDETERMINATE,
                    reason="The form 0^0 is indeterminate without a limiting context.",
                ),
                _StepSpec(
                    rule="Identify indeterminate 0^0 form",
                    cause=Relation(
                        operator=RelationOperator.EQUAL,
                        left=node,
                        right=OpaqueExpression(text="indeterminate"),
                    ),
                    explanation="Both base and exponent evaluate to 0, leaving 0^0 undefined.",
                    note_label="Indeterminate power",
                ),
            )
        if r_val < 0:
            return None, _pole_finding(
                query,
                node,
                _PoleMeta(
                    kind="pole",
                    code=ReasonCode.DIVISION_BY_ZERO,
                    reason="Zero raised to a negative power divides by zero.",
                ),
                _StepSpec(
                    rule="Check negative exponent of zero",
                    cause=Relation(
                        operator=RelationOperator.EQUAL,
                        left=node.left,
                        right=Number(value=Fraction(0)),
                    ),
                    explanation="Negative exponent places zero in the denominator.",
                    note_label="Zero denominator",
                ),
            )
        return mp.mpf(0), None
    if l_val < 0:
        frac = _exact_rational_ast_exponent(node.right, converter)
        if frac is not None and frac.denominator % _PAIR_ARITY == 1:
            mag = (-l_val) ** (mp.mpf(frac.numerator) / mp.mpf(frac.denominator))
            return (-mag if frac.numerator % _PAIR_ARITY == 1 else mag), None
        return None, DomainFinding(
            kind="complex_value",
            reason_code=ReasonCode.DOMAIN_VIOLATION,
            reason=(
                "A negative base raised to an even-denominator or non-rational exponent "
                "produces a non-real value."
            ),
            subexpression=node,
            steps=_real_domain_steps(
                query,
                node,
                node.left,
                _RealRuleInfo(
                    requirement_label="non-negative base or odd-denominator rational exponent",
                    requirement_ascii="base >= 0 or odd-denominator rational exponent",
                    violation_text=(
                        "The base is negative and the exponent is neither integer nor "
                        "odd-denominator rational."
                    ),
                    note_label="Non-real power",
                    cause=Relation(
                        operator=RelationOperator.LESS,
                        left=node.left,
                        right=Number(value=Fraction(0)),
                    ),
                ),
            ),
        )
    return l_val**r_val, None


def _domain_finding(
    query: Query,
    node: Expression,
    arg_expr: Expression,
    reason: str,
    info: _RealRuleInfo,
) -> DomainFinding:
    return DomainFinding(
        kind="domain_violation",
        reason_code=ReasonCode.DOMAIN_VIOLATION,
        reason=reason,
        subexpression=node,
        steps=_real_domain_steps(query, node, arg_expr, info),
    )


def _eval_real_log(
    query: Query,
    node: FunctionCall,
    args: tuple[float, ...],
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    x_val = args[0]
    if x_val <= _BOUNDARY_TOL:
        if is_definitely_zero(converter.to_sympy(node.arguments[0])) is True:
            return None, _pole_finding(
                query,
                node,
                _PoleMeta(
                    kind="pole", code=ReasonCode.POLE, reason="Logarithm is undefined at zero."
                ),
                _StepSpec(
                    rule="Check logarithm argument",
                    cause=Relation(
                        operator=RelationOperator.EQUAL,
                        left=node.arguments[0],
                        right=Number(value=Fraction(0)),
                    ),
                    explanation="ln(0) diverges to infinity and is undefined.",
                    note_label="Logarithmic singularity",
                ),
            )
        return None, _domain_finding(
            query,
            node,
            node.arguments[0],
            "Real logarithm requires a strictly positive argument.",
            _RealRuleInfo(
                requirement_label="positive argument",
                requirement_ascii="u > 0",
                violation_text="The argument is non-positive, so log(u) leaves R.",
                note_label="Non-positive log argument",
                cause=Relation(
                    operator=RelationOperator.LESS_EQUAL,
                    left=node.arguments[0],
                    right=Number(value=Fraction(0)),
                ),
            ),
        )
    if len(args) == _PAIR_ARITY:
        b_val = args[1]
        b_sym = converter.to_sympy(node.arguments[1])
        if (
            b_val <= _BOUNDARY_TOL
            or is_definitely_zero(b_sym - 1) is True
            or abs(b_val - 1) < _BOUNDARY_TOL
        ):
            return None, _domain_finding(
                query,
                node,
                node.arguments[1],
                "Logarithm base must be positive and unequal to 1 in the real domain.",
                _RealRuleInfo(
                    requirement_label="b > 0 and b != 1",
                    requirement_ascii="b > 0 and b != 1",
                    violation_text="The logarithm base violates b > 0 or b != 1.",
                    note_label="Invalid logarithm base",
                    cause=Relation(
                        operator=RelationOperator.LESS_EQUAL,
                        left=node.arguments[1],
                        right=Number(value=Fraction(0)),
                    ),
                ),
            )
        return mp.re(mp.log(x_val, b_val)), None
    return mp.re(mp.log(x_val)), None


def _eval_real_bounded_inverse(
    query: Query,
    node: FunctionCall,
    name: str,
    x_val: float,
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    """Check inverse trig and inverse hyperbolic functions with restricted real domains."""
    out: tuple[float | None, DomainFinding | None] | None = None
    if name in {"asin", "acos"}:
        if abs(x_val) > 1.0 + _BOUNDARY_TOL:
            out = (
                None,
                _domain_finding(
                    query,
                    node,
                    node.arguments[0],
                    f"{name}(u) requires |u| <= 1 in the real domain.",
                    _RealRuleInfo(
                        requirement_label="-1 <= u <= 1",
                        requirement_ascii="-1 <= u <= 1",
                        violation_text=(
                            f"The argument has |u| > 1, outside the real domain of {name}."
                        ),
                        note_label="Inverse-trig domain violation",
                        cause=Relation(
                            operator=RelationOperator.GREATER,
                            left=FunctionCall(
                                name=Identifier("abs"), arguments=(node.arguments[0],)
                            ),
                            right=Number(value=Fraction(1)),
                        ),
                    ),
                ),
            )
        else:
            clamped = max(-1.0, min(1.0, x_val))
            out = (mp.re(mp.asin(clamped) if name == "asin" else mp.acos(clamped)), None)
    elif name == "acosh":
        if x_val < 1.0 - _BOUNDARY_TOL:
            out = (
                None,
                _domain_finding(
                    query,
                    node,
                    node.arguments[0],
                    "acosh(u) requires u >= 1 in the real domain.",
                    _RealRuleInfo(
                        requirement_label="u >= 1",
                        requirement_ascii="u >= 1",
                        violation_text="Since u < 1, acosh(u) leaves the real line.",
                        note_label="Inverse-hyperbolic domain violation",
                        cause=Relation(
                            operator=RelationOperator.LESS,
                            left=node.arguments[0],
                            right=Number(value=Fraction(1)),
                        ),
                    ),
                ),
            )
        else:
            out = (mp.re(mp.acosh(max(1.0, x_val))), None)
    elif name == "atanh":
        if abs(x_val) >= 1.0 - _BOUNDARY_TOL:
            out = (
                None,
                _domain_finding(
                    query,
                    node,
                    node.arguments[0],
                    "atanh(u) requires -1 < u < 1 in the real domain.",
                    _RealRuleInfo(
                        requirement_label="|u| < 1",
                        requirement_ascii="|u| < 1",
                        violation_text="Because |u| >= 1, atanh(u) is undefined or non-real.",
                        note_label="Inverse-hyperbolic domain violation",
                        cause=Relation(
                            operator=RelationOperator.GREATER_EQUAL,
                            left=FunctionCall(
                                name=Identifier("abs"), arguments=(node.arguments[0],)
                            ),
                            right=Number(value=Fraction(1)),
                        ),
                    ),
                ),
            )
        else:
            out = (mp.re(mp.atanh(x_val)), None)
    if out is not None:
        return out
    return _eval_real_reciprocal_inverse(query, node, name, x_val, converter)


def _eval_real_reciprocal_inverse(
    query: Query,
    node: FunctionCall,
    name: str,
    x_val: float,
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    out: tuple[float | None, DomainFinding | None] | None = None
    if name == "asech":
        out = _eval_asech_real(query, node, x_val)
    elif name == "acoth":
        out = _eval_acoth_real(query, node, x_val)
    elif name in {"asec", "acsc"}:
        if abs(x_val) < 1.0 - _BOUNDARY_TOL:
            out = (
                None,
                _domain_finding(
                    query,
                    node,
                    node.arguments[0],
                    f"{name}(u) requires |u| >= 1 in the real domain.",
                    _RealRuleInfo(
                        requirement_label="|u| >= 1",
                        requirement_ascii="|u| >= 1",
                        violation_text=f"Because |u| < 1, {name}(u) leaves the real domain.",
                        note_label="Inverse-trig domain violation",
                        cause=Relation(
                            operator=RelationOperator.LESS,
                            left=FunctionCall(
                                name=Identifier("abs"), arguments=(node.arguments[0],)
                            ),
                            right=Number(value=Fraction(1)),
                        ),
                    ),
                ),
            )
        else:
            out = (mp.re(mp.asec(x_val) if name == "asec" else mp.acsc(x_val)), None)
    elif (
        name == "acsch"
        and abs(x_val) < _BOUNDARY_TOL
        and is_definitely_zero(converter.to_sympy(node.arguments[0])) is True
    ):
        out = (
            None,
            _pole_finding(
                query,
                node,
                _PoleMeta(kind="pole", code=ReasonCode.POLE, reason="acsch(0) is undefined."),
                _StepSpec(
                    rule="Check acsch argument",
                    cause=Relation(
                        operator=RelationOperator.EQUAL,
                        left=node.arguments[0],
                        right=Number(value=Fraction(0)),
                    ),
                    explanation="acsch(u) diverges as u approaches 0.",
                    note_label="Pole at zero",
                ),
            ),
        )
    else:
        out = (mp.re(mp.acsch(x_val)), None)
    return out


def _eval_asech_real(
    query: Query,
    node: FunctionCall,
    x_val: float,
) -> tuple[float | None, DomainFinding | None]:
    if x_val <= _BOUNDARY_TOL or x_val > 1.0 + _BOUNDARY_TOL:
        cause = (
            Relation(
                operator=RelationOperator.LESS_EQUAL,
                left=node.arguments[0],
                right=Number(value=Fraction(0)),
            )
            if x_val <= 0
            else Relation(
                operator=RelationOperator.GREATER,
                left=node.arguments[0],
                right=Number(value=Fraction(1)),
            )
        )
        return None, _domain_finding(
            query,
            node,
            node.arguments[0],
            "asech(u) requires 0 < u <= 1 in the real domain.",
            _RealRuleInfo(
                requirement_label="0 < u <= 1",
                requirement_ascii="0 < u <= 1",
                violation_text="Because u lies outside (0, 1], asech(u) is undefined or non-real.",
                note_label="Inverse-hyperbolic domain violation",
                cause=cause,
            ),
        )
    return mp.re(mp.asech(min(1.0, x_val))), None


def _eval_acoth_real(
    query: Query,
    node: FunctionCall,
    x_val: float,
) -> tuple[float | None, DomainFinding | None]:
    if abs(x_val) <= 1.0 + _BOUNDARY_TOL:
        return None, _domain_finding(
            query,
            node,
            node.arguments[0],
            "acoth(u) requires |u| > 1 in the real domain.",
            _RealRuleInfo(
                requirement_label="|u| > 1",
                requirement_ascii="|u| > 1",
                violation_text="Because |u| <= 1, acoth(u) is undefined or non-real.",
                note_label="Inverse-hyperbolic domain violation",
                cause=Relation(
                    operator=RelationOperator.LESS_EQUAL,
                    left=FunctionCall(name=Identifier("abs"), arguments=(node.arguments[0],)),
                    right=Number(value=Fraction(1)),
                ),
            ),
        )
    return mp.re(mp.acoth(x_val)), None


def _eval_real_sqrt_or_root(
    query: Query,
    node: FunctionCall,
    name: str,
    args: tuple[float, ...],
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    if name == "sqrt":
        x_val = args[0]
        if x_val < -_BOUNDARY_TOL or (
            abs(x_val) <= _BOUNDARY_TOL
            and _real_sign_cmp(converter.to_sympy(node.arguments[0])) == -1
        ):
            return None, _domain_finding(
                query,
                node,
                node.arguments[0],
                "Square root requires a non-negative radicand in the real domain.",
                _RealRuleInfo(
                    requirement_label="non-negative radicand",
                    requirement_ascii="u >= 0",
                    violation_text=(
                        "The radicand is strictly negative, so its square root is non-real."
                    ),
                    note_label="Negative radicand",
                    cause=Relation(
                        operator=RelationOperator.LESS,
                        left=node.arguments[0],
                        right=Number(value=Fraction(0)),
                    ),
                ),
            )
        return mp.sqrt(max(0.0, x_val)), None
    rad, idx = args
    idx_int = exact_integer_value(converter.to_sympy(node.arguments[1]))
    if rad < -_BOUNDARY_TOL:
        if idx_int is not None and idx_int != 0 and idx_int % _PAIR_ARITY == 1:
            return -((-rad) ** (1.0 / float(idx_int))), None
        return None, _domain_finding(
            query,
            node,
            node.arguments[0],
            "Even or non-integer root of a negative radicand is undefined in R.",
            _RealRuleInfo(
                requirement_label="u >= 0 for even roots",
                requirement_ascii="u >= 0",
                violation_text="Taking an even root of a negative number leaves the real domain.",
                note_label="Negative radicand",
                cause=Relation(
                    operator=RelationOperator.LESS,
                    left=node.arguments[0],
                    right=Number(value=Fraction(0)),
                ),
            ),
        )
    return rad ** (1.0 / idx), None


def _eval_real_function(
    query: Query,
    node: FunctionCall,
    args: tuple[float, ...],
    converter: SympyConverter,
) -> tuple[float | None, DomainFinding | None]:
    """Evaluate a constant FunctionCall strictly over R."""
    name = str(node.name)
    out: tuple[float | None, DomainFinding | None] | None = None
    if (name == "sqrt" and len(args) == 1) or (name == "root" and len(args) == _PAIR_ARITY):
        out = _eval_real_sqrt_or_root(query, node, name, args, converter)
    elif name in {"log", "ln"} and len(args) in {1, _PAIR_ARITY}:
        out = _eval_real_log(query, node, args, converter)
    elif (
        name in {"asin", "acos", "acosh", "atanh", "asech", "acoth", "asec", "acsc", "acsch"}
        and len(args) == 1
    ):
        out = _eval_real_bounded_inverse(query, node, name, args[0], converter)
    if out is not None:
        return out
    node_sym = _sympy_or_none(converter, node)
    val = None if node_sym is None else _eval_mp_at_dps(node_sym, 60)
    if val is not None and abs(mp.im(val)) < _STRICT_ZERO_TOL:
        return mp.re(val), None
    return None, None


def _rational_to_ast(frac: Fraction) -> Expression:
    """Convert a Python Fraction to a signed AST Number literal."""
    if frac < 0:
        return UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=Number(value=-frac))
    return Number(value=frac)


def _check_real_limit_domain(query: Query, converter: SympyConverter) -> DomainFinding | None:
    body, var_node, point_node, *rest = query.arguments
    if not isinstance(var_node, Symbol) or _free_symbol_names(point_node):
        return None
    pt_sym = _sympy_or_none(converter, point_node)
    pt_val = None if pt_sym is None else _eval_mp_at_dps(pt_sym, 60)
    pt_float = _finite_real_float(pt_val)
    if pt_float is None:
        return None
    pt_frac = Fraction(pt_float).limit_denominator(10_000)
    eps = Fraction(1, 1000)
    direction = str(rest[0].name).lower() if rest and isinstance(rest[0], Symbol) else "both"
    probes = (
        [pt_frac - eps, pt_frac - Fraction(1, 10_000)]
        if direction in {"left", "-"}
        else [pt_frac + eps, pt_frac + Fraction(1, 10_000)]
        if direction in {"right", "+"}
        else [pt_frac - eps, pt_frac + eps]
    )
    bad = [
        f_probe
        for probe in probes
        if (
            f_probe := _eval_real_ast_node(
                query, substitute(body, var_node, _rational_to_ast(probe)), converter
            )[1]
        )
        is not None
        and f_probe.kind in {"complex_value", "domain_violation"}
    ]
    if bad and (direction == "both" or len(bad) == len(probes)):
        return bad[0]
    return None


def _check_real_discrete_span(query: Query, converter: SympyConverter) -> DomainFinding | None:
    body, var_node, lo_node, hi_node = query.arguments
    if not isinstance(var_node, Symbol):
        return None
    lo_sym = _sympy_or_none(converter, lo_node)
    hi_sym = _sympy_or_none(converter, hi_node)
    lo_int = None if lo_sym is None else exact_integer_value(lo_sym)
    hi_int = None if hi_sym is None else exact_integer_value(hi_sym)
    if lo_int is None or hi_int is None or not (0 <= hi_int - lo_int <= _MAX_DISCRETE_SPAN):
        return None
    for idx_val in range(lo_int, hi_int + 1):
        sub_ast = substitute(body, var_node, _rational_to_ast(Fraction(idx_val)))
        _, f_term = _eval_real_ast_node(query, sub_ast, converter)
        if f_term is not None and f_term.kind in {"complex_value", "domain_violation"}:
            return f_term
    return None


def _check_real_integral_span(query: Query, converter: SympyConverter) -> DomainFinding | None:
    body, var_node, lo_node, hi_node = query.arguments
    if (
        not isinstance(var_node, Symbol)
        or _free_symbol_names(lo_node)
        or _free_symbol_names(hi_node)
    ):
        return None
    lo_real = _eval_finite_real_ast(lo_node, converter)
    hi_real = _eval_finite_real_ast(hi_node, converter)
    if lo_real is None or hi_real is None:
        return None
    lo_f, hi_f = sorted((lo_real, hi_real))
    if math.isclose(lo_f, hi_f, rel_tol=0.0, abs_tol=_STRICT_ZERO_TOL):
        return None
    for step_idx in range(1, 8):
        sample = Fraction(lo_f + (hi_f - lo_f) * (step_idx / 8.0)).limit_denominator(10_000)
        sub_ast = substitute(body, var_node, _rational_to_ast(sample))
        _, f_sample = _eval_real_ast_node(query, sub_ast, converter)
        if f_sample is not None and f_sample.kind in {"complex_value", "domain_violation"}:
            return f_sample
    return None


def inspect_query_real_domain(
    query: Query,
    converter: SympyConverter,
) -> DomainFinding | None:
    """Enforce strict REAL-domain semantics across expressions, limits, and integrals."""
    if query.domain is not SolutionDomain.REAL or query.operation is Operation.CONTOUR_INTEGRATE:
        return None
    for arg in query.arguments:
        _, finding = _eval_real_ast_node(query, arg, converter)
        if finding is not None:
            return finding
    if query.operation is Operation.LIMIT and len(query.arguments) in {3, _BOUNDED_ARITY}:
        return _check_real_limit_domain(query, converter)
    if (
        query.operation in {Operation.SUM, Operation.PRODUCT}
        and len(query.arguments) == _BOUNDED_ARITY
    ):
        return _check_real_discrete_span(query, converter)
    if query.operation is Operation.INTEGRATE and len(query.arguments) == _BOUNDED_ARITY:
        return _check_real_integral_span(query, converter)
    return None


def _negate_ast(expr: Expression) -> Expression:
    if isinstance(expr, UnaryExpression) and expr.operator is UnaryOperator.NEGATIVE:
        return expr.operand
    if isinstance(expr, Number) and expr.value < 0:
        return Number(value=-expr.value)
    return UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=expr)


def _normalize_real_pow_node(node: BinaryExpression, converter: SympyConverter) -> Expression:
    left_norm = normalize_real_powers_ast(node.left, converter)
    right_norm = normalize_real_powers_ast(node.right, converter)
    if not _free_symbol_names(left_norm) and not _free_symbol_names(right_norm):
        frac = _exact_rational_ast_exponent(right_norm, converter)
        left_sym = _sympy_or_none(converter, left_norm)
        if (
            frac is not None
            and frac.denominator > 1
            and frac.denominator % _PAIR_ARITY == 1
            and left_sym is not None
            and _is_negative_constant(left_sym)
        ):
            pos_power = BinaryExpression(
                operator=BinaryOperator.POWER,
                left=_negate_ast(left_norm),
                right=right_norm,
            )
            return _negate_ast(pos_power) if frac.numerator % _PAIR_ARITY == 1 else pos_power
    return BinaryExpression(operator=BinaryOperator.POWER, left=left_norm, right=right_norm)


def _normalize_real_root_node(node: FunctionCall, converter: SympyConverter) -> Expression:
    rad_norm = normalize_real_powers_ast(node.arguments[0], converter)
    idx_norm = normalize_real_powers_ast(node.arguments[1], converter)
    if not _free_symbol_names(rad_norm) and not _free_symbol_names(idx_norm):
        idx_sym = _sympy_or_none(converter, idx_norm)
        rad_sym = _sympy_or_none(converter, rad_norm)
        idx_int = None if idx_sym is None else exact_integer_value(idx_sym)
        if (
            idx_int is not None
            and idx_int != 0
            and idx_int % _PAIR_ARITY == 1
            and rad_sym is not None
            and _is_negative_constant(rad_sym)
        ):
            pos_root = FunctionCall(name=node.name, arguments=(_negate_ast(rad_norm), idx_norm))
            return _negate_ast(pos_root)
    return FunctionCall(name=node.name, arguments=(rad_norm, idx_norm))


def normalize_real_powers_ast(expr: Expression, converter: SympyConverter) -> Expression:
    """Rewrite constant negative odd-denominator roots to negated positive roots in R."""
    result: Expression = expr
    if isinstance(expr, BinaryExpression) and expr.operator is BinaryOperator.POWER:
        result = _normalize_real_pow_node(expr, converter)
    elif (
        isinstance(expr, FunctionCall)
        and str(expr.name) == "root"
        and len(expr.arguments) == _PAIR_ARITY
    ):
        result = _normalize_real_root_node(expr, converter)
    elif isinstance(expr, UnaryExpression):
        result = UnaryExpression(
            operator=expr.operator, operand=normalize_real_powers_ast(expr.operand, converter)
        )
    elif isinstance(expr, BinaryExpression):
        result = BinaryExpression(
            operator=expr.operator,
            left=normalize_real_powers_ast(expr.left, converter),
            right=normalize_real_powers_ast(expr.right, converter),
        )
    elif isinstance(expr, FunctionCall):
        result = FunctionCall(
            name=expr.name,
            arguments=tuple(normalize_real_powers_ast(a, converter) for a in expr.arguments),
        )
    elif isinstance(expr, Relation):
        result = Relation(
            operator=expr.operator,
            left=normalize_real_powers_ast(expr.left, converter),
            right=normalize_real_powers_ast(expr.right, converter),
        )
    elif isinstance(expr, SequenceExpression):
        result = SequenceExpression(
            items=tuple(normalize_real_powers_ast(i, converter) for i in expr.items)
        )
    return result


def normalize_real_powers_query(query: Query, converter: SympyConverter) -> Query:
    """Normalize odd-denominator roots of negative constants when domain is REAL."""
    if query.domain is not SolutionDomain.REAL:
        return query
    new_args = tuple(normalize_real_powers_ast(arg, converter) for arg in query.arguments)
    return query if new_args == query.arguments else replace(query, arguments=new_args)


def has_nonzero_imaginary_part(backend_value: sp.Basic) -> bool:
    """Return True if a constant SymPy expression evaluates to a non-real number."""
    if backend_value.free_symbols:
        return False
    val = _eval_mp_at_dps(backend_value, 60)
    if val is not None:
        return bool(abs(mp.im(val)) > _REAL_IMAG_TOL)
    return backend_value.has(sp.I)


def real_output_violation_finding(
    query: Query,
    backend_expr: Expression,
) -> DomainFinding:
    """Build a DomainFinding when a REAL-domain result leaves the real line."""
    cause = OpaqueExpression(text=f"{format_expression(backend_expr)} not in R")
    return DomainFinding(
        kind="complex_value",
        reason_code=ReasonCode.DOMAIN_VIOLATION,
        reason="Evaluation produced a non-real value, which is undefined in the real domain.",
        subexpression=backend_expr,
        steps=_real_domain_steps(
            query,
            query_expression(query),
            backend_expr,
            _RealRuleInfo(
                requirement_label="result in R",
                requirement_ascii="result in R",
                violation_text=(
                    "The simplified value has a nonzero imaginary component and lies outside R."
                ),
                note_label="Non-real value",
                cause=cause,
            ),
        ),
    )
