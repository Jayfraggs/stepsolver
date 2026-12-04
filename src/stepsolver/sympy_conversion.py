"""Conversion between StepSolver values and SymPy objects."""

import re
from collections.abc import Callable, Sequence
from fractions import Fraction
from typing import assert_never, cast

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
    Relation,
    RelationOperator,
    SequenceExpression,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.complex_rules import evaluate_constant_arg
from stepsolver.errors import BackendError, ParseError, QueryError
from stepsolver.functions import (
    FUNCTION_SPECS,
    SUPPORTED_EXPRESSION_FUNCTION_NAMES,
    resolve_function_spec,
)
from stepsolver.parser import parse_expression
from stepsolver.results import (
    BooleanValue,
    MappingEntry,
    MappingValue,
    MathValue,
    MatrixValue,
    ScalarValue,
    SequenceValue,
)
from stepsolver.sympy_support import (
    expect_integer,
    expect_symbol,
    is_object_mapping,
    is_object_sequence,
)

_INTEGER_PATTERN = re.compile(r"^-?[0-9]+$")
_RATIONAL_PATTERN = re.compile(r"^-?[0-9]+/[0-9]+$")
_DECIMAL_PATTERN = re.compile(r"^-?[0-9]+\.[0-9]+$")


def _permutations_sympy(n_val: sp.Basic, k_val: sp.Basic) -> sp.Basic:
    """Evaluate permutations P(n, k) symbolically or with combinatorial boundary 0."""
    if isinstance(n_val, sp.Integer) and isinstance(k_val, sp.Integer) and int(n_val) >= 0:
        k_int = int(k_val)
        if k_int < 0 or k_int > int(n_val):
            return sp.Integer(0)
    return sp.ff(n_val, k_val)


def _sympy_callable(sympy_name: str) -> Callable[[sp.Basic], sp.Basic]:
    return cast("Callable[[sp.Basic], sp.Basic]", getattr(sp, sympy_name))


_UNARY_FUNCTIONS: dict[str, Callable[[sp.Basic], sp.Basic]] = {
    name_or_alias: _sympy_callable(spec.sympy_name)
    for spec in FUNCTION_SPECS
    if spec.arity == (1,) and hasattr(sp, spec.sympy_name)
    for name_or_alias in (spec.name, *spec.aliases)
    if name_or_alias not in {"factorial", "sqrt", "abs", "Abs"}
}
# Ensure core unary names remain available in _UNARY_FUNCTIONS too


def _arg_sympy(value: sp.Basic) -> sp.Basic:
    if not value.free_symbols:
        computed = evaluate_constant_arg(value)
        if computed is not None:
            return computed
    return sp.arg(value)


_UNARY_FUNCTIONS.update(
    {
        "sqrt": sp.sqrt,
        "abs": sp.Abs,
        "Abs": sp.Abs,
        "factorial": sp.factorial,
        "arg": _arg_sympy,
    }
)

_SUPPORTED_FUNCTION_NAMES: frozenset[str] = SUPPORTED_EXPRESSION_FUNCTION_NAMES

# Calculus operations may use an abstract function such as f(x).  Single-letter
# names keep that support explicit instead of accepting arbitrary user-supplied
# function names.
_ABSTRACT_FUNCTION_NAMES: frozenset[str] = frozenset("abcdfghjklmnopqrstuvwxyz")


_FUNCTION_ALIAS_HINTS: dict[str, tuple[str, ...]] = {
    "arcsin": ("asin",),
    "arccos": ("acos",),
    "arctan": ("atan",),
    "arccsc": ("acsc",),
    "arcsec": ("asec",),
    "arccot": ("acot",),
    "arsinh": ("asinh",),
    "arcsinh": ("asinh",),
    "arcosh": ("acosh",),
    "arccosh": ("acosh",),
    "artanh": ("atanh",),
    "arctanh": ("atanh",),
    "cosec": ("csc",),
    "lg": ("log",),
}


def _levenshtein(left: str, right: str) -> int:
    if len(left) < len(right):
        return _levenshtein(right, left)
    previous = list(range(len(right) + 1))
    for i, c1 in enumerate(left, 1):
        current = [i]
        for j, c2 in enumerate(right, 1):
            cost = 0 if c1 == c2 else 1
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + cost))
        previous = current
    return previous[-1]


def suggest_supported_functions(name: str, *, limit: int = 3) -> tuple[str, ...]:
    """Suggest supported function or operation names close to an unrecognized name."""
    low = name.lower()
    alias_hits = _FUNCTION_ALIAS_HINTS.get(low, ())
    candidates = sorted(
        {*_SUPPORTED_FUNCTION_NAMES, *(op.value for op in Operation)} - {"Derivative"}
    )
    scored: list[tuple[int, int, str]] = []
    for cand in candidates:
        cand_low = cand.lower()
        dist = _levenshtein(low, cand_low)
        prefix = 0 if (cand_low.startswith(low) or low.startswith(cand_low)) else 1
        if dist <= 2 or prefix == 0:
            scored.append((dist, prefix, cand))
    scored.sort()
    ordered: list[str] = []
    for suggestion in (*alias_hits, *(item[2] for item in scored)):
        if suggestion not in ordered:
            ordered.append(suggestion)
        if len(ordered) >= limit:
            break
    return tuple(ordered)


def unsupported_function_name(
    expression: Expression,
    *,
    allow_abstract: bool = False,
    allowed_names: frozenset[str] = frozenset(),
) -> str | None:
    """Return the first function name outside the explicit supported registry."""
    if isinstance(expression, FunctionCall):
        name = str(expression.name)
        abstract = allow_abstract and name in _ABSTRACT_FUNCTION_NAMES
        if name not in _SUPPORTED_FUNCTION_NAMES and name not in allowed_names and not abstract:
            return name
        for argument in expression.arguments:
            unsupported = unsupported_function_name(
                argument,
                allow_abstract=allow_abstract,
                allowed_names=allowed_names,
            )
            if unsupported is not None:
                return unsupported
        return None
    if isinstance(expression, UnaryExpression):
        return unsupported_function_name(
            expression.operand,
            allow_abstract=allow_abstract,
            allowed_names=allowed_names,
        )
    if isinstance(expression, BinaryExpression):
        return unsupported_function_name(
            expression.left,
            allow_abstract=allow_abstract,
            allowed_names=allowed_names,
        ) or unsupported_function_name(
            expression.right,
            allow_abstract=allow_abstract,
            allowed_names=allowed_names,
        )
    if isinstance(expression, Relation):
        return unsupported_function_name(
            expression.left,
            allow_abstract=allow_abstract,
            allowed_names=allowed_names,
        ) or unsupported_function_name(
            expression.right,
            allow_abstract=allow_abstract,
            allowed_names=allowed_names,
        )
    if isinstance(expression, SequenceExpression):
        for item in expression.items:
            unsupported = unsupported_function_name(
                item,
                allow_abstract=allow_abstract,
                allowed_names=allowed_names,
            )
            if unsupported is not None:
                return unsupported
    return None


class SympyConverter:
    """Translate between the public mathematical model and backend-native values."""

    def to_sympy(
        self,
        expression: Expression,
        *,
        complex_symbols: bool = False,
    ) -> sp.Basic:
        """Convert one public AST expression to its SymPy equivalent."""
        if isinstance(expression, Number):
            return sp.Rational(expression.value.numerator, expression.value.denominator)
        if isinstance(expression, ApproximateNumber):
            return sp.Float(expression.text)
        if isinstance(expression, Symbol):
            return (
                sp.Symbol(expression.name)
                if complex_symbols
                else sp.Symbol(expression.name, real=True)
            )
        if isinstance(expression, Constant):
            constants: dict[ConstantName, sp.Expr] = {
                ConstantName.PI: sp.pi,
                ConstantName.E: sp.E,
                ConstantName.IMAGINARY: sp.I,
                ConstantName.INFINITY: sp.oo,
            }
            return constants[expression.name]
        if isinstance(expression, UnaryExpression):
            operand = self.to_sympy(expression.operand, complex_symbols=complex_symbols)
            if expression.operator is UnaryOperator.POSITIVE:
                return operand
            if expression.operator is UnaryOperator.NEGATIVE:
                return -operand
            if expression.operator is UnaryOperator.FACTORIAL:
                return sp.factorial(operand)
            assert_never(expression.operator)
        if isinstance(expression, BinaryExpression):
            left = self.to_sympy(expression.left, complex_symbols=complex_symbols)
            right = self.to_sympy(expression.right, complex_symbols=complex_symbols)
            if expression.operator is BinaryOperator.ADD:
                return left + right
            if expression.operator is BinaryOperator.SUBTRACT:
                return left - right
            if expression.operator is BinaryOperator.MULTIPLY:
                return left * right
            if expression.operator is BinaryOperator.DIVIDE:
                return sp.Mul(left, sp.Pow(right, -1, evaluate=False), evaluate=False)
            if expression.operator is BinaryOperator.POWER:
                return left**right
            assert_never(expression.operator)
        if isinstance(expression, FunctionCall):
            return self.function_to_sympy(expression, complex_symbols=complex_symbols)
        if isinstance(expression, Relation):
            left = self.to_sympy(expression.left, complex_symbols=complex_symbols)
            right = self.to_sympy(expression.right, complex_symbols=complex_symbols)
            if expression.operator is RelationOperator.EQUAL:
                return sp.Eq(left, right, evaluate=False)
            if expression.operator is RelationOperator.NOT_EQUAL:
                return sp.Ne(left, right, evaluate=False)
            relations = {
                RelationOperator.LESS: sp.Lt,
                RelationOperator.LESS_EQUAL: sp.Le,
                RelationOperator.GREATER: sp.Gt,
                RelationOperator.GREATER_EQUAL: sp.Ge,
            }
            return relations[expression.operator](left, right)
        if isinstance(expression, SequenceExpression):
            raise BackendError("a sequence is only valid where an operation expects one")
        raise BackendError("opaque expressions cannot be sent back to the symbolic backend")

    def function_to_sympy(
        self,
        expression: FunctionCall,
        *,
        complex_symbols: bool = False,
    ) -> sp.Basic:
        """Convert a public function call to a supported SymPy function."""
        name = str(expression.name)
        if name in {Operation.DIFFERENTIATE.value, "Derivative"}:
            return self._derivative_to_sympy(expression, name)
        arguments = tuple(
            self.to_sympy(argument, complex_symbols=complex_symbols)
            for argument in expression.arguments
        )
        spec = resolve_function_spec(name)
        if spec is not None and len(arguments) not in spec.arity:
            expected = " or ".join(str(count) for count in spec.arity)
            raise QueryError(f"{name} expects {expected} argument(s)")
        unary = _UNARY_FUNCTIONS.get(name)
        if unary is not None:
            if len(arguments) != 1:
                raise QueryError(f"{name} expects one argument")
            return unary(arguments[0])
        if name in {"binomial", "combinations", "nCr", "ncr", "choose"}:
            return sp.binomial(arguments[0], arguments[1])
        if name in {"permutations", "nPr", "npr"}:
            return _permutations_sympy(arguments[0], arguments[1])
        if name == "log":
            if len(arguments) not in {1, 2}:
                raise QueryError("log expects one or two arguments")
            if len(arguments) == 1:
                return sp.log(arguments[0])
            return sp.log(arguments[0], arguments[1])
        if name == "root":
            if len(arguments) != 2:
                raise QueryError("root expects a radicand and an index")
            reciprocal_index = sp.Pow(arguments[1], -1, evaluate=False)
            return sp.Pow(arguments[0], reciprocal_index, evaluate=False)
        if name == "matrix":
            raise QueryError("matrix is only valid as an argument to a matrix operation")
        return sp.Function(name)(*arguments)

    def _derivative_to_sympy(self, expression: FunctionCall, name: str) -> sp.Basic:
        """Convert ``diff(...)`` or SymPy-style ``Derivative(...)`` syntax."""
        if len(expression.arguments) not in {2, 3}:
            raise QueryError(f"nested {name} expects two or three arguments")
        target = self.to_sympy(expression.arguments[0])
        variable_argument = expression.arguments[1]
        if isinstance(variable_argument, SequenceExpression):
            if len(expression.arguments) != 2:
                raise QueryError(f"{name} cannot combine a tuple with a separate order")
            if len(variable_argument.items) != 2:
                raise QueryError(f"{name} with a tuple expects a variable and an order")
            variable = self.to_sympy(
                expect_symbol(variable_argument.items[0], role="derivative variable")
            )
            order = expect_integer(variable_argument.items[1], role="derivative order")
            return sp.diff(target, variable, order)
        variable = self.to_sympy(variable_argument)
        order = 1
        if len(expression.arguments) == 3:
            order = expect_integer(expression.arguments[2], role="derivative order")
        return sp.diff(target, variable, order)

    def equations(self, expression: Expression) -> sp.Basic | Sequence[sp.Basic]:
        """Convert one equation or a sequence of equations."""
        if isinstance(expression, SequenceExpression):
            return tuple(self.to_sympy(item) for item in expression.items)
        return self.to_sympy(expression)

    def symbols(self, expression: Expression) -> tuple[sp.Basic, ...]:
        """Convert one symbol or a sequence of solution symbols."""
        if isinstance(expression, SequenceExpression):
            return tuple(
                self.to_sympy(expect_symbol(item, role="solution variable"))
                for item in expression.items
            )
        return (self.to_sympy(expect_symbol(expression, role="solution variable")),)

    def matrix_from_expression(self, expression: Expression) -> sp.MatrixBase:
        """Build a rectangular SymPy matrix from nested public sequences."""
        matrix_expression = expression
        if isinstance(expression, FunctionCall) and expression.name == "matrix":
            if len(expression.arguments) != 1:
                raise QueryError("matrix expects one nested sequence")
            matrix_expression = expression.arguments[0]
        if not isinstance(matrix_expression, SequenceExpression):
            raise QueryError("matrix data must be a nested sequence")
        rows: list[list[sp.Basic]] = []
        width: int | None = None
        for row_expression in matrix_expression.items:
            if not isinstance(row_expression, SequenceExpression):
                raise QueryError("each matrix row must be a sequence")
            row = [self.to_sympy(item) for item in row_expression.items]
            if width is None:
                width = len(row)
            elif len(row) != width:
                raise QueryError("matrix rows must have equal length")
            rows.append(row)
        if not rows or width == 0:
            raise QueryError("matrix cannot be empty")
        return sp.Matrix(rows)

    def to_value(self, value: object) -> MathValue:
        """Convert a backend result to a typed public mathematical value."""
        if isinstance(value, bool):
            return BooleanValue(value=value)
        if value is sp.true or value is sp.false:
            return BooleanValue(value=(value is sp.true))
        if isinstance(value, int):
            return ScalarValue(expression=Number(value=Fraction(value)))
        if isinstance(value, sp.MatrixBase):
            rows = tuple(
                tuple(self.from_sympy(value[row, column]) for column in range(value.cols))
                for row in range(value.rows)
            )
            return MatrixValue(rows=rows)
        if isinstance(value, sp.Basic):
            return ScalarValue(expression=self.from_sympy(value))
        if is_object_mapping(value):
            entries: list[MappingEntry] = []
            for key, item in value.items():
                key_expression = self.object_to_expression(key)
                entries.append(MappingEntry(key=key_expression, value=self.to_value(item)))
            entries.sort(key=lambda entry: str(entry.key))
            return MappingValue(entries=tuple(entries))
        if is_object_sequence(value):
            return SequenceValue(items=tuple(self.to_value(item) for item in value))
        raise BackendError(f"unsupported backend result type: {type(value).__name__}")

    def object_to_expression(self, value: object) -> Expression:
        """Convert a backend mapping key to a public expression."""
        if isinstance(value, int):
            return Number(value=Fraction(value))
        if isinstance(value, sp.Basic):
            return self.from_sympy(value)
        raise BackendError(f"unsupported mapping key type: {type(value).__name__}")

    @staticmethod
    def _is_simple_multiplicative_factor(value: sp.Basic) -> bool:
        """Reject factors whose textual form introduces a division or rational wrapper."""
        if isinstance(value, sp.Rational):
            return value.q == 1
        if isinstance(value, sp.Float):
            return False
        if value.func is sp.Pow:
            exponent = value.args[1]
            return isinstance(exponent, sp.Integer) and exponent > 0
        if value.func is sp.Mul:
            return all(
                SympyConverter._is_simple_multiplicative_factor(factor)
                for factor in value.as_ordered_factors()
                if factor != sp.Integer(1)
            )
        return True

    def _simple_from_sympy(self, value: sp.Basic) -> Expression | None:
        """Convert a simple algebraic/trigonometric node without reparsing text."""
        if isinstance(value, sp.Integer):
            return Number(value=Fraction(int(value.p), int(value.q)))
        if isinstance(value, sp.Rational):
            return Number(value=Fraction(int(value.p), int(value.q)))
        if isinstance(value, sp.Float):
            return ApproximateNumber(text=str(value))
        if isinstance(value, sp.Symbol):
            return Symbol(name=Identifier(str(value)))
        if value.func is sp.Add:
            if value.has(sp.Symbol("C")):
                return None
            terms = value.as_ordered_terms()
            if (
                not terms
                or any(term.could_extract_minus_sign() for term in terms)
                or any(isinstance(term, sp.Rational) and term.q != 1 for term in terms)
            ):
                return None
            expression = self.from_sympy(terms[0])
            for term in terms[1:]:
                expression = BinaryExpression(
                    operator=BinaryOperator.ADD,
                    left=expression,
                    right=self.from_sympy(term),
                )
            return expression
        if value.func is sp.Mul:
            coefficient, _rest = value.as_coeff_Mul()
            if not isinstance(coefficient, sp.Integer) or coefficient.is_negative is True:
                return None
            factors = tuple(
                factor for factor in value.as_ordered_factors() if factor != sp.Integer(1)
            )
            if not factors or any(
                not self._is_simple_multiplicative_factor(factor) for factor in factors
            ):
                return None
            expression = self.from_sympy(factors[0])
            for factor in factors[1:]:
                expression = BinaryExpression(
                    operator=BinaryOperator.MULTIPLY,
                    left=expression,
                    right=self.from_sympy(factor),
                )
            return expression
        if value.func is sp.Pow:
            base, exponent = value.args
            if not isinstance(exponent, sp.Integer) or exponent <= 0:
                return None
            return BinaryExpression(
                operator=BinaryOperator.POWER,
                left=self.from_sympy(base),
                right=Number(value=Fraction(int(exponent.p), int(exponent.q))),
            )
        unary_reverse: dict[object, str] = {}
        binary_reverse: dict[object, str] = {}
        for spec in FUNCTION_SPECS:
            if spec.name in {"factorial", "abs", "log", "sqrt", "root"}:
                continue
            for rev_name in spec.reverse_sympy_names:
                sym_cls = getattr(sp, rev_name, None)
                if sym_cls is None:
                    continue
                if spec.arity == (1,):
                    unary_reverse[sym_cls] = spec.name
                elif spec.arity == (2,):
                    binary_reverse[sym_cls] = spec.name
        if len(value.args) == 1:
            function_name = unary_reverse.get(value.func)
            if function_name is not None:
                return FunctionCall(
                    name=Identifier(function_name),
                    arguments=(self.from_sympy(value.args[0]),),
                )
        if len(value.args) == 2:
            binary_name = binary_reverse.get(value.func)
            if binary_name is not None:
                return FunctionCall(
                    name=Identifier(binary_name),
                    arguments=(
                        self.from_sympy(value.args[0]),
                        self.from_sympy(value.args[1]),
                    ),
                )
        return None

    def _order_sympy_add_terms(self, value: sp.Add) -> tuple[sp.Basic, ...]:
        """Return canonical ordered terms for SymPy Add (ascending series, real-before-i)."""
        order_cls = getattr(sp, "Order")
        order_terms = [t for t in value.args if t.func == order_cls]
        non_order = [t for t in value.args if t.func != order_cls]
        if order_terms:
            order_term = order_terms[0]
            var: sp.Symbol | None = None
            point: sp.Basic = sp.Integer(0)
            if isinstance(order_term, sp.Order) and len(order_term.args) >= 2:
                arg1 = cast("object", order_term.args[1])
                if isinstance(arg1, tuple):
                    arg1_t = cast("tuple[object, object]", arg1)
                    if (
                        len(arg1_t) == 2
                        and isinstance(arg1_t[0], sp.Symbol)
                        and isinstance(arg1_t[1], sp.Basic)
                    ):
                        var = arg1_t[0]
                        point = arg1_t[1]
            if var is None and order_term.args:
                syms = list(order_term.args[0].free_symbols)
                if len(syms) == 1:
                    var = syms[0]
            if var is not None:
                shift = sp.Symbol("__series_t__")
                offset = var - point

                def _series_deg(term: sp.Basic) -> tuple[int, str]:
                    sub = term.subs(offset, shift)
                    if not sub.has(var):
                        deg = sp.Poly(sub, shift).degree() if sub.has(shift) else 0
                        return (int(deg), str(term))
                    deg2 = sp.Poly(term, var).degree() if term.is_polynomial(var) else 0
                    return (int(deg2), str(term))

                ordered_non = sorted(non_order, key=_series_deg)
                return tuple([*ordered_non, *order_terms])
        if value.has(sp.I) and not value.free_symbols:
            real_terms = [t for t in non_order if not t.has(sp.I)]
            imag_terms = [t for t in non_order if t.has(sp.I)]
            if real_terms and imag_terms:
                return tuple([*real_terms, *imag_terms])
        return tuple(value.as_ordered_terms())

    def from_sympy(self, value: sp.Basic) -> Expression:
        """Convert a SymPy scalar to the closest public AST expression."""
        integration_constant = sp.Symbol("C")
        order_cls = getattr(sp, "Order")
        if value.func == order_cls and value.args:
            return FunctionCall(
                name=Identifier("O"),
                arguments=(self.from_sympy(value.args[0]),),
            )
        if value.func == sp.factorial and len(value.args) == 1:
            return UnaryExpression(
                operator=UnaryOperator.FACTORIAL,
                operand=self.from_sympy(value.args[0]),
            )
        if value.func == sp.Abs and len(value.args) == 1:
            return FunctionCall(
                name=Identifier("abs"),
                arguments=(self.from_sympy(value.args[0]),),
            )
        if value.func == sp.log and len(value.args) == 1:
            return FunctionCall(
                name=Identifier("log"),
                arguments=(self.from_sympy(value.args[0]),),
            )
        if value.func == sp.Add and value.has(integration_constant):
            nonconstant_terms = tuple(term for term in value.args if term != integration_constant)
            if nonconstant_terms and all(
                not term.has(integration_constant) for term in nonconstant_terms
            ):
                expression = self.from_sympy(nonconstant_terms[0])
                for term in nonconstant_terms[1:]:
                    expression = BinaryExpression(
                        operator=BinaryOperator.ADD,
                        left=expression,
                        right=self.from_sympy(term),
                    )
                return BinaryExpression(
                    operator=BinaryOperator.ADD,
                    left=expression,
                    right=Symbol(name=Identifier("C")),
                )
        if isinstance(value, sp.Add) and (
            value.has(order_cls) or (value.has(sp.I) and not value.free_symbols)
        ):
            ordered = self._order_sympy_add_terms(value)
            if ordered:
                expr_ast = self.from_sympy(ordered[0])
                for term in ordered[1:]:
                    expr_ast = BinaryExpression(
                        operator=BinaryOperator.ADD,
                        left=expr_ast,
                        right=self.from_sympy(term),
                    )
                return expr_ast
        simple = self._simple_from_sympy(value)
        if simple is not None:
            return simple
        text = re.sub(r"\bAbs\(", "abs(", re.sub(r"\bI\b", "i", str(value))).replace("**", "^")
        if (
            _INTEGER_PATTERN.fullmatch(text) is not None
            or _RATIONAL_PATTERN.fullmatch(text) is not None
        ):
            return Number(value=Fraction(text))
        if _DECIMAL_PATTERN.fullmatch(text) is not None:
            return ApproximateNumber(text=text)
        try:
            return parse_expression(text)
        except ParseError:
            return OpaqueExpression(text=text)

    def step_expression(self, value: object) -> Expression:
        """Convert a backend result to an expression suitable for a fallback step."""
        if value is sp.true or value is sp.false:
            return OpaqueExpression(text="true" if value is sp.true else "false")
        if isinstance(value, sp.Basic):
            return self.from_sympy(value)
        if isinstance(value, bool):
            return OpaqueExpression(text="true" if value else "false")
        if isinstance(value, int):
            return Number(value=Fraction(value))
        return OpaqueExpression(text=str(value).replace("**", "^"))
