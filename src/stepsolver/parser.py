"""Safe ASCII lexer and parser for StepSolver queries."""

from dataclasses import dataclass
from enum import Enum, auto
from fractions import Fraction

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Constant,
    ConstantName,
    Expression,
    FunctionCall,
    Identifier,
    Number,
    Operation,
    Query,
    Relation,
    RelationOperator,
    SequenceExpression,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.errors import ParseError, QueryError

_ARCMIN_GLYPH = "\u2032"
_ARCSEC_GLYPH = "\u2033"


class _TokenKind(Enum):
    NUMBER = auto()
    IDENTIFIER = auto()
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    POWER = auto()
    FACTORIAL = auto()
    PERCENT = auto()
    DEGREE = auto()
    ARCMIN = auto()
    ARCSEC = auto()
    EQUAL = auto()
    NOT_EQUAL = auto()
    LESS = auto()
    LESS_EQUAL = auto()
    GREATER = auto()
    GREATER_EQUAL = auto()
    LEFT_PAREN = auto()
    RIGHT_PAREN = auto()
    LEFT_BRACKET = auto()
    RIGHT_BRACKET = auto()
    COMMA = auto()
    END = auto()


@dataclass(frozen=True, slots=True, kw_only=True)
class _Token:
    kind: _TokenKind
    text: str
    position: int


_SINGLE_TOKENS: dict[str, _TokenKind] = {
    "+": _TokenKind.PLUS,
    "-": _TokenKind.MINUS,
    "*": _TokenKind.STAR,
    "/": _TokenKind.SLASH,
    "^": _TokenKind.POWER,
    "!": _TokenKind.FACTORIAL,
    "%": _TokenKind.PERCENT,
    "°": _TokenKind.DEGREE,
    _ARCMIN_GLYPH: _TokenKind.ARCMIN,
    "'": _TokenKind.ARCMIN,
    _ARCSEC_GLYPH: _TokenKind.ARCSEC,
    '"': _TokenKind.ARCSEC,
    "=": _TokenKind.EQUAL,
    "<": _TokenKind.LESS,
    ">": _TokenKind.GREATER,
    "(": _TokenKind.LEFT_PAREN,
    ")": _TokenKind.RIGHT_PAREN,
    "[": _TokenKind.LEFT_BRACKET,
    "]": _TokenKind.RIGHT_BRACKET,
    ",": _TokenKind.COMMA,
}

_DOUBLE_TOKENS: dict[str, _TokenKind] = {
    "**": _TokenKind.POWER,
    "!=": _TokenKind.NOT_EQUAL,
    "<=": _TokenKind.LESS_EQUAL,
    ">=": _TokenKind.GREATER_EQUAL,
}

_ALLOWED_NON_ASCII: frozenset[str] = frozenset({"°", _ARCMIN_GLYPH, _ARCSEC_GLYPH})
_TRIG_DEGREE_FUNCTIONS: frozenset[str] = frozenset({"sin", "cos", "tan", "sec", "csc", "cot"})

_CONSTANTS: dict[str, ConstantName] = {constant.value: constant for constant in ConstantName}
_OPERATIONS: dict[str, Operation] = {operation.value: operation for operation in Operation}


def _pi_over_180() -> Expression:
    return BinaryExpression(
        operator=BinaryOperator.DIVIDE,
        left=Constant(name=ConstantName.PI),
        right=Number(value=Fraction(180)),
    )


def _degree_expr(value: Expression) -> Expression:
    return BinaryExpression(
        operator=BinaryOperator.MULTIPLY,
        left=value,
        right=_pi_over_180(),
    )


def _dms_expr(
    degrees: Expression,
    minutes: Expression | None = None,
    seconds: Expression | None = None,
) -> Expression:
    total = degrees
    if minutes is not None:
        total = BinaryExpression(
            operator=BinaryOperator.ADD,
            left=total,
            right=BinaryExpression(
                operator=BinaryOperator.DIVIDE,
                left=minutes,
                right=Number(value=Fraction(60)),
            ),
        )
    if seconds is not None:
        total = BinaryExpression(
            operator=BinaryOperator.ADD,
            left=total,
            right=BinaryExpression(
                operator=BinaryOperator.DIVIDE,
                left=seconds,
                right=Number(value=Fraction(3600)),
            ),
        )
    return _degree_expr(total)


def _normalize_angle_mode(angle_mode: str | None) -> str:
    if angle_mode is None:
        return "rad"
    low = angle_mode.strip().lower()
    if low in {"rad", "radians"}:
        return "rad"
    if low in {"deg", "degrees"}:
        return "deg"
    raise QueryError("angle_mode must be 'rad' or 'deg'")


def _tokenize(source: str) -> tuple[_Token, ...]:
    tokens: list[_Token] = []
    position = 0
    while position < len(source):
        character = source[position]
        if not character.isascii() and character not in _ALLOWED_NON_ASCII:
            raise ParseError("input must contain ASCII characters only", position=position)
        if character.isspace():
            position += 1
            continue
        pair = source[position : position + 2]
        pair_kind = _DOUBLE_TOKENS.get(pair)
        if pair_kind is not None:
            tokens.append(_Token(kind=pair_kind, text=pair, position=position))
            position += 2
            continue
        if character.isdigit() or (
            character == "." and position + 1 < len(source) and source[position + 1].isdigit()
        ):
            start = position
            dots = 0
            while position < len(source):
                current = source[position]
                if current == ".":
                    dots += 1
                    if dots > 1:
                        break
                elif not current.isdigit():
                    break
                position += 1
            text = source[start:position]
            if text == ".":
                raise ParseError("expected digits around decimal point", position=start)
            tokens.append(_Token(kind=_TokenKind.NUMBER, text=text, position=start))
            continue
        if character.isalpha() or character == "_":
            start = position
            position += 1
            while position < len(source):
                current = source[position]
                if not (current.isalnum() or current == "_"):
                    break
                position += 1
            tokens.append(
                _Token(
                    kind=_TokenKind.IDENTIFIER,
                    text=source[start:position],
                    position=start,
                )
            )
            continue
        single_kind = _SINGLE_TOKENS.get(character)
        if single_kind is None:
            raise ParseError(f"unexpected character {character!r}", position=position)
        tokens.append(_Token(kind=single_kind, text=character, position=position))
        position += 1
    tokens.append(_Token(kind=_TokenKind.END, text="", position=len(source)))
    return tuple(tokens)


class _Parser:
    def __init__(
        self,
        source: str,
        *,
        allow_implicit_multiplication: bool,
        angle_mode: str = "rad",
    ) -> None:
        self._source = source
        self._tokens = _tokenize(source)
        self._index = 0
        self._allow_implicit_multiplication = allow_implicit_multiplication
        self._angle_mode = _normalize_angle_mode(angle_mode)
        self._explicit_angle_nodes: set[int] = set()

    @property
    def _current(self) -> _Token:
        return self._tokens[self._index]

    def _peek(self, offset: int) -> _Token:
        idx = self._index + offset
        if idx >= len(self._tokens):
            return self._tokens[-1]
        return self._tokens[idx]

    def parse(self) -> Expression:
        expression = self._parse_relation()
        if self._current.kind is not _TokenKind.END:
            raise ParseError("unexpected token", position=self._current.position)
        return expression

    def _advance(self) -> _Token:
        token = self._current
        self._index += 1
        return token

    def _accept(self, kind: _TokenKind) -> _Token | None:
        if self._current.kind is kind:
            return self._advance()
        return None

    def _expect(self, kind: _TokenKind, message: str) -> _Token:
        token = self._accept(kind)
        if token is None:
            raise ParseError(message, position=self._current.position)
        return token

    def _is_postfix_deg(self) -> bool:
        return (
            self._current.kind is _TokenKind.IDENTIFIER
            and self._current.text == "deg"
            and self._peek(1).kind is not _TokenKind.LEFT_PAREN
        )

    def _parse_relation(self) -> Expression:
        left = self._parse_additive()
        relation_operators: dict[_TokenKind, RelationOperator] = {
            _TokenKind.EQUAL: RelationOperator.EQUAL,
            _TokenKind.NOT_EQUAL: RelationOperator.NOT_EQUAL,
            _TokenKind.LESS: RelationOperator.LESS,
            _TokenKind.LESS_EQUAL: RelationOperator.LESS_EQUAL,
            _TokenKind.GREATER: RelationOperator.GREATER,
            _TokenKind.GREATER_EQUAL: RelationOperator.GREATER_EQUAL,
        }
        chainable = {
            RelationOperator.LESS,
            RelationOperator.LESS_EQUAL,
            RelationOperator.GREATER,
            RelationOperator.GREATER_EQUAL,
        }
        operator = relation_operators.get(self._current.kind)
        if operator is None:
            return left
        self._advance()
        right = self._parse_additive()
        first_rel = Relation(operator=operator, left=left, right=right)
        if operator not in chainable:
            return first_rel
        chained: list[Relation] = [first_rel]
        prev_right = right
        while (next_op := relation_operators.get(self._current.kind)) in chainable:
            self._advance()
            next_right = self._parse_additive()
            chained.append(Relation(operator=next_op, left=prev_right, right=next_right))
            prev_right = next_right
        if len(chained) == 1:
            return first_rel
        return SequenceExpression(items=tuple(chained))

    def _parse_additive(self) -> Expression:
        expression = self._parse_multiplicative()
        while self._current.kind in {_TokenKind.PLUS, _TokenKind.MINUS}:
            kind = self._advance().kind
            right = self._parse_multiplicative()
            operator = BinaryOperator.ADD if kind is _TokenKind.PLUS else BinaryOperator.SUBTRACT
            expression = BinaryExpression(operator=operator, left=expression, right=right)
        return expression

    def _parse_multiplicative(self) -> Expression:
        expression = self._parse_unary()
        implicit_starts = {
            _TokenKind.IDENTIFIER,
            _TokenKind.LEFT_BRACKET,
            _TokenKind.LEFT_PAREN,
        }
        while True:
            kind = self._current.kind
            if kind in {_TokenKind.STAR, _TokenKind.SLASH}:
                self._advance()
                operator = (
                    BinaryOperator.MULTIPLY if kind is _TokenKind.STAR else BinaryOperator.DIVIDE
                )
            elif (
                self._allow_implicit_multiplication
                and kind in implicit_starts
                and not self._is_postfix_deg()
            ):
                operator = BinaryOperator.MULTIPLY
            else:
                break
            right = self._parse_unary()
            expression = BinaryExpression(operator=operator, left=expression, right=right)
        return expression

    def _parse_unary(self) -> Expression:
        if self._accept(_TokenKind.PLUS) is not None:
            operand = self._parse_unary()
            if isinstance(operand, Number):
                return operand
            return UnaryExpression(operator=UnaryOperator.POSITIVE, operand=operand)
        if self._accept(_TokenKind.MINUS) is not None:
            operand = self._parse_unary()
            if isinstance(operand, Number):
                return Number(value=-operand.value)
            wrapped = UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=operand)
            if id(operand) in self._explicit_angle_nodes:
                self._explicit_angle_nodes.add(id(wrapped))
            return wrapped
        return self._parse_power()

    def _parse_power(self) -> Expression:
        expression = self._parse_postfix()
        if self._accept(_TokenKind.POWER) is not None:
            expression = BinaryExpression(
                operator=BinaryOperator.POWER,
                left=expression,
                right=self._parse_unary(),
            )
        return expression

    def _parse_dms_continuation(self, degrees_expr: Number) -> tuple[Expression, _TokenKind]:
        minutes_expr: Expression | None = None
        seconds_expr: Expression | None = None
        if self._peek(1).kind is _TokenKind.ARCMIN:
            min_tok = self._advance()
            self._advance()
            minutes_expr = Number(value=Fraction(min_tok.text))
            if self._current.kind is _TokenKind.NUMBER and self._peek(1).kind is _TokenKind.ARCSEC:
                sec_tok = self._advance()
                self._advance()
                seconds_expr = Number(value=Fraction(sec_tok.text))
        elif self._peek(1).kind is _TokenKind.ARCSEC:
            sec_tok = self._advance()
            self._advance()
            seconds_expr = Number(value=Fraction(sec_tok.text))
        expr = _dms_expr(degrees_expr, minutes_expr, seconds_expr)
        self._explicit_angle_nodes.add(id(expr))
        kind = _TokenKind.ARCSEC if seconds_expr is not None else _TokenKind.ARCMIN
        return expr, kind

    def _apply_angle_postfix(
        self,
        expression: Expression,
        *,
        start_is_number: bool,
        last_kind: _TokenKind | None,
    ) -> tuple[Expression, _TokenKind]:
        if last_kind is _TokenKind.PERCENT:
            raise ParseError(
                "cannot combine percent and angle postfix operators",
                position=self._current.position,
            )
        if self._current.kind is _TokenKind.DEGREE or self._is_postfix_deg():
            deg_token = self._advance()
            can_dms = (
                deg_token.kind is _TokenKind.DEGREE
                and start_is_number
                and isinstance(expression, Number)
                and expression.value >= 0
                and self._current.kind is _TokenKind.NUMBER
                and self._peek(1).kind in {_TokenKind.ARCMIN, _TokenKind.ARCSEC}
            )
            if can_dms and isinstance(expression, Number):
                return self._parse_dms_continuation(expression)
            angle_expr = _degree_expr(expression)
            self._explicit_angle_nodes.add(id(angle_expr))
            return angle_expr, _TokenKind.DEGREE
        token = self._advance()
        if token.kind is _TokenKind.ARCMIN:
            angle_expr = _dms_expr(Number(value=Fraction(0)), minutes=expression)
        else:
            angle_expr = _dms_expr(Number(value=Fraction(0)), seconds=expression)
        self._explicit_angle_nodes.add(id(angle_expr))
        return angle_expr, token.kind

    def _parse_postfix(self) -> Expression:
        start_is_number = self._current.kind is _TokenKind.NUMBER
        expression = self._parse_primary()
        last_kind: _TokenKind | None = None
        while True:
            if self._accept(_TokenKind.FACTORIAL) is not None:
                expression = UnaryExpression(operator=UnaryOperator.FACTORIAL, operand=expression)
                last_kind = _TokenKind.FACTORIAL
                continue
            if self._current.kind is _TokenKind.PERCENT:
                if last_kind in {_TokenKind.DEGREE, _TokenKind.ARCMIN, _TokenKind.ARCSEC}:
                    raise ParseError(
                        "cannot combine degree and percent postfix operators",
                        position=self._current.position,
                    )
                if last_kind is _TokenKind.PERCENT:
                    raise ParseError(
                        "stacked percent operators require parentheses",
                        position=self._current.position,
                    )
                self._advance()
                expression = BinaryExpression(
                    operator=BinaryOperator.DIVIDE,
                    left=expression,
                    right=Number(value=Fraction(100)),
                )
                last_kind = _TokenKind.PERCENT
                continue
            if (
                self._current.kind in {_TokenKind.DEGREE, _TokenKind.ARCMIN, _TokenKind.ARCSEC}
                or self._is_postfix_deg()
            ):
                expression, last_kind = self._apply_angle_postfix(
                    expression,
                    start_is_number=start_is_number,
                    last_kind=last_kind,
                )
                continue
            break
        return expression

    def _try_parse_dms_letters(self, deg_token: _Token) -> Expression | None:
        """Recognize `<num>d <num>m [<num>s]` DMS literals without breaking `2d` variables."""
        t1 = self._peek(0)
        if not (
            t1.kind is _TokenKind.IDENTIFIER
            and t1.text == "d"
            and t1.position == deg_token.position + len(deg_token.text)
        ):
            return None
        t2 = self._peek(1)
        t3 = self._peek(2)
        if not (
            t2.kind is _TokenKind.NUMBER
            and t3.kind is _TokenKind.IDENTIFIER
            and t3.text == "m"
            and t3.position == t2.position + len(t2.text)
        ):
            return None
        self._advance()  # d
        min_tok = self._advance()
        self._advance()  # m
        sec_expr: Expression | None = None
        t4 = self._peek(0)
        t5 = self._peek(1)
        if (
            t4.kind is _TokenKind.NUMBER
            and t5.kind is _TokenKind.IDENTIFIER
            and t5.text == "s"
            and t5.position == t4.position + len(t4.text)
        ):
            sec_tok = self._advance()
            self._advance()  # s
            sec_expr = Number(value=Fraction(sec_tok.text))
        result = _dms_expr(
            Number(value=Fraction(deg_token.text)),
            Number(value=Fraction(min_tok.text)),
            sec_expr,
        )
        self._explicit_angle_nodes.add(id(result))
        return result

    def _try_parse_mixed_number(self, whole_token: _Token) -> Expression | None:
        """Recognize whitespace-separated `<int> <int>/<int>` mixed-number literals."""
        if not whole_token.text.isdigit():
            return None
        num_tok = self._peek(0)
        slash_tok = self._peek(1)
        den_tok = self._peek(2)
        if not (
            num_tok.kind is _TokenKind.NUMBER
            and num_tok.text.isdigit()
            and num_tok.position > whole_token.position + len(whole_token.text)
            and slash_tok.kind is _TokenKind.SLASH
            and den_tok.kind is _TokenKind.NUMBER
            and den_tok.text.isdigit()
        ):
            return None
        self._advance()  # num
        self._advance()  # /
        self._advance()  # den
        return BinaryExpression(
            operator=BinaryOperator.ADD,
            left=Number(value=Fraction(int(whole_token.text))),
            right=BinaryExpression(
                operator=BinaryOperator.DIVIDE,
                left=Number(value=Fraction(int(num_tok.text))),
                right=Number(value=Fraction(int(den_tok.text))),
            ),
        )

    def _parse_primary(self) -> Expression:
        token = self._current
        result: Expression | None = None
        if token.kind is _TokenKind.NUMBER:
            self._advance()
            result = (
                self._try_parse_dms_letters(token)
                or self._try_parse_mixed_number(token)
                or Number(value=Fraction(token.text))
            )
        elif token.kind is _TokenKind.IDENTIFIER:
            self._advance()
            if self._accept(_TokenKind.LEFT_PAREN) is not None:
                result = self._parse_call(token)
            else:
                constant = _CONSTANTS.get(token.text)
                result = (
                    Constant(name=constant)
                    if constant is not None
                    else Symbol(name=Identifier(token.text))
                )
        elif self._accept(_TokenKind.LEFT_PAREN) is not None:
            result = self._parse_parenthesized()
        elif self._accept(_TokenKind.LEFT_BRACKET) is not None:
            result = self._parse_sequence()
        if result is None:
            raise ParseError("expected an expression", position=token.position)
        return result

    def _parse_call(self, name: _Token) -> FunctionCall:
        arguments: list[Expression] = []
        if self._accept(_TokenKind.RIGHT_PAREN) is None:
            while True:
                arguments.append(self._parse_relation())
                if self._accept(_TokenKind.COMMA) is None:
                    break
            self._expect(_TokenKind.RIGHT_PAREN, "expected ')' after function arguments")
        if name.text == "ln" and len(arguments) != 1:
            raise ParseError("ln expects one argument", position=name.position)
        normalized_name = "log" if name.text == "ln" else name.text
        if (
            self._angle_mode == "deg"
            and normalized_name in _TRIG_DEGREE_FUNCTIONS
            and len(arguments) == 1
            and id(arguments[0]) not in self._explicit_angle_nodes
        ):
            arguments[0] = _degree_expr(arguments[0])
        return FunctionCall(name=Identifier(normalized_name), arguments=tuple(arguments))

    def _parse_sequence(self) -> SequenceExpression:
        items: list[Expression] = []
        if self._accept(_TokenKind.RIGHT_BRACKET) is None:
            while True:
                items.append(self._parse_relation())
                if self._accept(_TokenKind.COMMA) is None:
                    break
            self._expect(_TokenKind.RIGHT_BRACKET, "expected ']' after sequence")
        return SequenceExpression(items=tuple(items))

    def _parse_parenthesized(self) -> Expression:
        """Parse a grouped expression or a parenthesized comma-separated sequence."""
        first = self._parse_relation()
        if self._accept(_TokenKind.COMMA) is None:
            self._expect(_TokenKind.RIGHT_PAREN, "expected ')'")
            return first
        items = [first]
        while True:
            items.append(self._parse_relation())
            if self._accept(_TokenKind.COMMA) is None:
                break
        self._expect(_TokenKind.RIGHT_PAREN, "expected ')' after parenthesized sequence")
        return SequenceExpression(items=tuple(items))


def apply_angle_mode(expression: Expression, angle_mode: str) -> Expression:
    """Convert unmarked forward trig arguments to radians when ``angle_mode`` is degrees."""
    result: Expression = expression
    if _normalize_angle_mode(angle_mode) == "deg":
        match expression:
            case UnaryExpression():
                result = UnaryExpression(
                    operator=expression.operator,
                    operand=apply_angle_mode(expression.operand, angle_mode),
                )
            case BinaryExpression():
                result = BinaryExpression(
                    operator=expression.operator,
                    left=apply_angle_mode(expression.left, angle_mode),
                    right=apply_angle_mode(expression.right, angle_mode),
                )
            case Relation():
                result = Relation(
                    operator=expression.operator,
                    left=apply_angle_mode(expression.left, angle_mode),
                    right=apply_angle_mode(expression.right, angle_mode),
                )
            case SequenceExpression():
                result = SequenceExpression(
                    items=tuple(apply_angle_mode(item, angle_mode) for item in expression.items)
                )
            case FunctionCall():
                new_args = tuple(apply_angle_mode(arg, angle_mode) for arg in expression.arguments)
                if str(expression.name) in _TRIG_DEGREE_FUNCTIONS and len(new_args) == 1:
                    new_args = (_degree_expr(new_args[0]),)
                result = FunctionCall(name=expression.name, arguments=new_args)
            case _:
                result = expression
    return result


def _normalize_input(source: str) -> str:
    """Normalize common calculator glyphs to an equivalent ASCII expression."""
    normalized = source.strip()
    if not normalized:
        return normalized
    replacements = {
        "×": "*",
        "÷": "/",
        "−": "-",
        "–": "-",
        "—": "-",
        "π": "pi",
        "∞": "oo",
        "≤": "<=",
        "≥": ">=",
        "≠": "!=",
        "²": "^2",
        "³": "^3",
    }
    for glyph, ascii_text in replacements.items():
        normalized = normalized.replace(glyph, ascii_text)
    return normalized


def parse_expression(
    source: str,
    *,
    allow_implicit_multiplication: bool = False,
    normalize_unicode: bool = True,
    angle_mode: str = "rad",
) -> Expression:
    """Parse one mathematical expression with optional calculator compatibility normalization."""
    if not source.strip():
        raise ParseError("input cannot be empty", position=0)
    candidate = _normalize_input(source) if normalize_unicode else source
    if not candidate.strip():
        raise ParseError("input cannot be empty", position=0)
    return _Parser(
        candidate,
        allow_implicit_multiplication=allow_implicit_multiplication,
        angle_mode=angle_mode,
    ).parse()


def parse(source: str, *, angle_mode: str = "rad") -> Query:
    """Parse a solver query, defaulting bare expressions to simplification."""
    if not source.strip():
        raise ParseError("input cannot be empty", position=0)
    expression = parse_expression(source, normalize_unicode=False, angle_mode=angle_mode)
    if isinstance(expression, FunctionCall):
        operation = _OPERATIONS.get(expression.name)
        if operation is not None:
            return Query(operation=operation, arguments=expression.arguments, source=source)
    return Query(operation=Operation.SIMPLIFY, arguments=(expression,), source=source)
