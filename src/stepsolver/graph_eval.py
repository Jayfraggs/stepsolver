"""Whitelisted pure-Python AST evaluator for 2D/3D/parametric graphing."""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from stepsolver.ast import (
    ApproximateNumber,
    BinaryExpression,
    BinaryOperator,
    Constant,
    ConstantName,
    Expression,
    FunctionCall,
    Number,
    Relation,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.parser import parse_expression

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

_UNARY_FUNCTIONS: dict[str, Callable[[float], float]] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "arcsin": math.asin,
    "acos": math.acos,
    "arccos": math.acos,
    "atan": math.atan,
    "arctan": math.atan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "sec": lambda v: 1.0 / math.cos(v),
    "csc": lambda v: 1.0 / math.sin(v),
    "cot": lambda v: 1.0 / math.tan(v),
    "sqrt": math.sqrt,
    "abs": abs,
    "ln": math.log,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "sign": lambda v: 0.0 if v == 0.0 else (1.0 if v > 0.0 else -1.0),
}

_BINARY_FUNCTIONS: dict[str, Callable[[float, float], float]] = {
    "atan2": math.atan2,
    "min": min,
    "max": max,
    "log": lambda val, base: math.log(val, base),
}

_CONSTANTS: dict[ConstantName, float] = {
    ConstantName.PI: math.pi,
    ConstantName.E: math.e,
}

_EPSILON = 1e-12


def _rational_exponent_parts(expr: Expression) -> tuple[int, int] | None:
    """Return simplified integer (p, q) with q > 0 when expr is a rational literal."""
    if isinstance(expr, Number):
        return (expr.value.numerator, expr.value.denominator)
    if isinstance(expr, UnaryExpression):
        parts = _rational_exponent_parts(expr.operand)
        if parts is None:
            return None
        if expr.operator is UnaryOperator.NEGATIVE:
            return (-parts[0], parts[1])
        if expr.operator is UnaryOperator.POSITIVE:
            return parts
        return None
    if isinstance(expr, BinaryExpression) and expr.operator is BinaryOperator.DIVIDE:
        num = _rational_exponent_parts(expr.left)
        den = _rational_exponent_parts(expr.right)
        if num is None or den is None or den[0] == 0:
            return None
        from math import gcd

        top = num[0] * den[1]
        bot = num[1] * den[0]
        if bot < 0:
            top, bot = -top, -bot
        divisor = gcd(abs(top), bot)
        return (top // divisor, bot // divisor)
    return None


def _real_power(base: float, exponent: float, exponent_ast: Expression | None = None) -> float:
    """Evaluate base^exponent over the real numbers without complex leakage."""
    if base == 0.0:
        if exponent > 0.0:
            return 0.0
        msg = "zero raised to non-positive power"
        raise ZeroDivisionError(msg)
    if exponent == 0.0:
        return 1.0
    if exponent.is_integer():
        return float(base ** int(exponent))
    if base > 0.0:
        return float(math.pow(base, exponent))
    parts = _rational_exponent_parts(exponent_ast) if exponent_ast is not None else None
    if parts is not None:
        num, den = parts
        if den % 2 == 1:
            magnitude = math.pow(-base, num / den)
            return -magnitude if num % 2 == 1 else magnitude
    msg = "non-real fractional power of negative base"
    raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class CompiledExpression:
    """Whitelisted compiled AST evaluator supporting arbitrary named variables/parameters."""

    expression: Expression
    source: str

    def evaluate(self, bindings: Mapping[str, float]) -> float:
        """Evaluate the expression at a variable/parameter binding dictionary."""
        value = _evaluate_ast(self.expression, bindings)
        if not math.isfinite(value):
            msg = "non-finite result"
            raise ValueError(msg)
        return value

    def evaluate_complex(self, z: complex, bindings: Mapping[str, float] | None = None) -> complex:
        """Evaluate a complex-variable expression at z."""
        value = _evaluate_complex_ast(self.expression, z, bindings or {})
        if not (math.isfinite(value.real) and math.isfinite(value.imag)):
            msg = "non-finite complex result"
            raise ValueError(msg)
        return value

    def __call__(self, x: float, **extra: float) -> float:
        """Evaluate with positional x and optional keyword bindings."""
        if not extra:
            return self.evaluate({"x": x})
        merged = dict(extra)
        merged.setdefault("x", x)
        return self.evaluate(merged)


def _evaluate_ast(expression: Expression, bindings: Mapping[str, float]) -> float:
    if isinstance(expression, Number):
        return float(expression.value.numerator / expression.value.denominator)
    if isinstance(expression, ApproximateNumber):
        return float(expression.text)
    if isinstance(expression, Symbol):
        name = str(expression.name)
        if name not in bindings:
            msg = f"unbound graph variable {name!r}"
            raise ValueError(msg)
        return float(bindings[name])
    if isinstance(expression, Constant):
        constant = _CONSTANTS.get(expression.name)
        if constant is None:
            msg = f"unsupported real constant {expression.name.value!r}"
            raise ValueError(msg)
        return constant
    if isinstance(expression, UnaryExpression):
        operand = _evaluate_ast(expression.operand, bindings)
        match expression.operator:
            case UnaryOperator.NEGATIVE:
                return -operand
            case UnaryOperator.POSITIVE:
                return operand
            case UnaryOperator.FACTORIAL:
                if operand < 0.0 or not operand.is_integer() or operand > 170:
                    msg = "invalid factorial argument"
                    raise ValueError(msg)
                return float(math.factorial(int(operand)))
    if isinstance(expression, BinaryExpression):
        left = _evaluate_ast(expression.left, bindings)
        right = _evaluate_ast(expression.right, bindings)
        match expression.operator:
            case BinaryOperator.ADD:
                return left + right
            case BinaryOperator.SUBTRACT:
                return left - right
            case BinaryOperator.MULTIPLY:
                return left * right
            case BinaryOperator.DIVIDE:
                if right == 0.0:
                    msg = "division by zero"
                    raise ZeroDivisionError(msg)
                return left / right
            case BinaryOperator.POWER:
                return _real_power(left, right, expression.right)
    if isinstance(expression, FunctionCall):
        name = str(expression.name)
        args = [_evaluate_ast(argument, bindings) for argument in expression.arguments]
        if len(args) == 1:
            unary_fn = _UNARY_FUNCTIONS.get(name)
            if unary_fn is not None:
                return float(unary_fn(args[0]))
        elif len(args) == 2:
            binary_fn = _BINARY_FUNCTIONS.get(name)
            if binary_fn is not None:
                return float(binary_fn(args[0], args[1]))
        msg = f"unsupported graph function {name!r}"
        raise ValueError(msg)
    if isinstance(expression, Relation):
        left = _evaluate_ast(expression.left, bindings)
        right = _evaluate_ast(expression.right, bindings)
        return left - right
    msg = "unsupported graph expression"
    raise ValueError(msg)


def _evaluate_complex_ast(
    expression: Expression,
    z: complex,
    bindings: Mapping[str, float],
) -> complex:
    if isinstance(expression, Number):
        return complex(expression.value.numerator / expression.value.denominator, 0.0)
    if isinstance(expression, ApproximateNumber):
        return complex(float(expression.text), 0.0)
    if isinstance(expression, Symbol):
        name = str(expression.name)
        if name == "z":
            return z
        if name in bindings:
            return complex(bindings[name], 0.0)
        msg = f"unbound complex variable {name!r}"
        raise ValueError(msg)
    if isinstance(expression, Constant):
        if expression.name is ConstantName.IMAGINARY:
            return 1j
        constant = _CONSTANTS.get(expression.name)
        if constant is None:
            msg = f"unsupported complex constant {expression.name.value!r}"
            raise ValueError(msg)
        return complex(constant, 0.0)
    if isinstance(expression, UnaryExpression):
        operand = _evaluate_complex_ast(expression.operand, z, bindings)
        match expression.operator:
            case UnaryOperator.NEGATIVE:
                return -operand
            case UnaryOperator.POSITIVE:
                return operand
            case UnaryOperator.FACTORIAL:
                if abs(operand.imag) > _EPSILON or operand.real < 0.0 or not operand.real.is_integer():
                    msg = "invalid complex factorial"
                    raise ValueError(msg)
                return complex(float(math.factorial(int(operand.real))), 0.0)
    if isinstance(expression, BinaryExpression):
        left = _evaluate_complex_ast(expression.left, z, bindings)
        right = _evaluate_complex_ast(expression.right, z, bindings)
        match expression.operator:
            case BinaryOperator.ADD:
                return left + right
            case BinaryOperator.SUBTRACT:
                return left - right
            case BinaryOperator.MULTIPLY:
                return left * right
            case BinaryOperator.DIVIDE:
                if right == 0j:
                    msg = "division by zero"
                    raise ZeroDivisionError(msg)
                return left / right
            case BinaryOperator.POWER:
                return complex(left**right)
    if isinstance(expression, FunctionCall):
        name = str(expression.name)
        args = [_evaluate_complex_ast(argument, z, bindings) for argument in expression.arguments]
        if len(args) == 1:
            arg = args[0]
            complex_unary: dict[str, Callable[[complex], complex]] = {
                "sin": cmath.sin,
                "cos": cmath.cos,
                "tan": cmath.tan,
                "sqrt": cmath.sqrt,
                "ln": cmath.log,
                "log": cmath.log,
                "exp": cmath.exp,
                "sinh": cmath.sinh,
                "cosh": cmath.cosh,
                "tanh": cmath.tanh,
                "asin": cmath.asin,
                "acos": cmath.acos,
                "atan": cmath.atan,
            }
            if name == "abs":
                return complex(abs(arg), 0.0)
            if name in {"re", "real"}:
                return complex(arg.real, 0.0)
            if name in {"im", "imag"}:
                return complex(arg.imag, 0.0)
            if name in {"conj", "conjugate"}:
                return arg.conjugate()
            fn = complex_unary.get(name)
            if fn is not None:
                return fn(arg)
    msg = "unsupported complex graph expression"
    raise ValueError(msg)


def compile_graph_expression(expression: str | Expression) -> CompiledExpression:
    """Parse (if string) and compile an AST expression through a whitelisted evaluator."""
    if isinstance(expression, str):
        parsed = parse_expression(expression, allow_implicit_multiplication=True)
        source = expression
    else:
        parsed = expression
        source = repr(expression)
    return CompiledExpression(expression=parsed, source=source)


def collect_symbols(expression: Expression) -> tuple[str, ...]:
    """Return sorted distinct symbol names referenced by an AST expression."""
    found: set[str] = set()

    def _walk(node: Expression) -> None:
        if isinstance(node, Symbol):
            found.add(str(node.name))
        elif isinstance(node, UnaryExpression):
            _walk(node.operand)
        elif isinstance(node, BinaryExpression):
            _walk(node.left)
            _walk(node.right)
        elif isinstance(node, FunctionCall):
            for arg in node.arguments:
                _walk(arg)
        elif isinstance(node, Relation):
            _walk(node.left)
            _walk(node.right)

    _walk(expression)
    return tuple(sorted(found))
