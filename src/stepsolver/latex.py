"""LaTeX rendering for StepSolver expressions and values."""

from fractions import Fraction

from stepsolver.ast import (
    ApproximateNumber,
    BinaryExpression,
    BinaryOperator,
    Constant,
    Expression,
    FunctionCall,
    Number,
    OpaqueExpression,
    Relation,
    SequenceExpression,
    SolutionDomain,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.functions import LATEX_FUNCTION_TEMPLATES
from stepsolver.results import (
    BooleanValue,
    ComplexNumber,
    ComplexRootsValue,
    EmptySolutionSet,
    IntervalSolutionSet,
    MappingValue,
    MathValue,
    NoSolutionValue,
    NumericRootsValue,
    PolarComplexNumber,
    ScalarValue,
    SequenceValue,
    SolutionSet,
    UniversalSolutionSet,
    UniversalSolutionValue,
)

_PRECEDENCE: dict[BinaryOperator, int] = {
    BinaryOperator.ADD: 10,
    BinaryOperator.SUBTRACT: 10,
    BinaryOperator.MULTIPLY: 20,
    BinaryOperator.DIVIDE: 20,
    BinaryOperator.POWER: 30,
}

# LaTeX braces already group a negative exponent, so unary signs only need
# parentheses when they appear in a power's base (precedence 31).
_UNARY_PRECEDENCE = _PRECEDENCE[BinaryOperator.POWER]
_GREEK_SYMBOLS: frozenset[str] = frozenset(
    {
        "alpha",
        "beta",
        "gamma",
        "Delta",
        "delta",
        "epsilon",
        "theta",
        "lambda",
        "mu",
        "pi",
        "rho",
        "sigma",
        "tau",
        "phi",
        "psi",
        "omega",
    }
)
_NAMED_FUNCTIONS: dict[str, str] = {
    "sin": r"\sin",
    "cos": r"\cos",
    "tan": r"\tan",
    "cot": r"\cot",
    "sec": r"\sec",
    "csc": r"\csc",
    "asin": r"\arcsin",
    "acos": r"\arccos",
    "atan": r"\arctan",
    "arcsin": r"\arcsin",
    "arccos": r"\arccos",
    "arctan": r"\arctan",
    "sinh": r"\sinh",
    "cosh": r"\cosh",
    "tanh": r"\tanh",
    "coth": r"\coth",
    "sech": r"\operatorname{sech}",
    "csch": r"\operatorname{csch}",
    "log": r"\log",
    "gamma": r"\Gamma",
    "zeta": r"\zeta",
    "erf": r"\operatorname{erf}",
    "asinh": r"\operatorname{arsinh}",
    "acosh": r"\operatorname{arcosh}",
    "atanh": r"\operatorname{artanh}",
    "acoth": r"\operatorname{arcoth}",
    "asech": r"\operatorname{arsech}",
    "acsch": r"\operatorname{arcsch}",
    "sign": r"\operatorname{sgn}",
    "sgn": r"\operatorname{sgn}",
}


def _format_fraction(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    if value.numerator < 0:
        return rf"-\frac{{{-value.numerator}}}{{{value.denominator}}}"
    return rf"\frac{{{value.numerator}}}{{{value.denominator}}}"


def _escape_identifier(identifier: str) -> str:
    if identifier in _GREEK_SYMBOLS:
        return rf"\{identifier}"
    return identifier.replace("_", r"\_")


def _format_quadratic_solutions(arguments: tuple[Expression, ...]) -> str:
    variable, negative, positive, denominator = (
        format_latex_expression(argument) for argument in arguments
    )
    return (
        rf"\left[{variable} = \frac{{{negative}}}{{{denominator}}}, "
        rf"{variable} = \frac{{{positive}}}{{{denominator}}}\right]"
    )


def _format_cardano_solution(arguments: tuple[Expression, ...]) -> str:
    variable_expression, shift_expression, first_expression, second_expression = arguments
    variable = format_latex_expression(variable_expression)
    shift = format_latex_expression(shift_expression)
    first_radicand = format_latex_expression(first_expression)
    second_radicand = format_latex_expression(second_expression)
    shift_term = (
        ""
        if isinstance(shift_expression, Number) and shift_expression.value == 0
        else f"{shift} + "
    )
    return (
        rf"{variable} = {shift_term}\sqrt[3]{{{first_radicand}}}"
        rf" + \sqrt[3]{{{second_radicand}}}"
    )


def _format_evaluation_at_bounds(arguments: tuple[Expression, ...]) -> str:
    value, variable, lower, upper = (format_latex_expression(argument) for argument in arguments)
    if lower == upper:
        return rf"\left.{value}\right|_{{{variable}={lower}}}"
    return rf"\left[{value}\right]_{{{lower}}}^{{{upper}}}"


def _format_calculus_function(name: str, arguments: tuple[Expression, ...]) -> str | None:
    if name == "integrate" and len(arguments) in {2, 4}:
        integrand = format_latex_expression(arguments[0])
        variable = format_latex_expression(arguments[1])
        if len(arguments) == 2:
            return rf"\int {integrand}\,\mathrm{{d}}{variable}"
        lower = format_latex_expression(arguments[2])
        upper = format_latex_expression(arguments[3])
        return rf"\int_{{{lower}}}^{{{upper}}} {integrand}\,\mathrm{{d}}{variable}"
    if name == "contour_integrate" and len(arguments) == 6:
        integrand = format_latex_expression(arguments[0])
        variable = format_latex_expression(arguments[1])
        path = format_latex_expression(arguments[2])
        return rf"\int_{{{path}}} {integrand}\,\mathrm{{d}}{variable}"
    if name == "diff" and len(arguments) in {2, 3}:
        value_expression = arguments[0]
        variable_expression = arguments[1]
        value = format_latex_expression(value_expression)
        variable = format_latex_expression(variable_expression)
        if len(arguments) == 2:
            if (
                isinstance(value_expression, FunctionCall)
                and len(value_expression.arguments) == 1
                and value_expression.arguments[0] == variable_expression
            ):
                function_name = str(value_expression.name)
                if function_name in {"f", "g"}:
                    return rf"{function_name}'\left({variable}\right)"
            return rf"\frac{{\mathrm{{d}}}}{{\mathrm{{d}}{variable}}}\left({value}\right)"
        order = format_latex_expression(arguments[2])
        return (
            rf"\frac{{\mathrm{{d}}^{{{order}}}}}"
            rf"{{\mathrm{{d}}{variable}^{{{order}}}}}\left({value}\right)"
        )
    if name == "limit" and len(arguments) in {3, 4}:
        value = format_latex_expression(arguments[0])
        variable = format_latex_expression(arguments[1])
        point = format_latex_expression(arguments[2])
        if len(arguments) == 4 and isinstance(arguments[3], Symbol):
            direction = {"left": "-", "right": "+"}.get(arguments[3].name)
            if direction is not None:
                point = rf"{point}^{{{direction}}}"
        return rf"\lim_{{{variable} \to {point}}} {value}"
    return None


def _format_system(arguments: tuple[Expression, ...]) -> str:
    equations = r" \\ ".join(format_latex_expression(item) for item in arguments)
    return rf"\begin{{cases}} {equations} \end{{cases}}"


def _format_row_operation(arguments: tuple[Expression, ...]) -> str:
    target, source, factor = arguments
    target_latex = format_latex_expression(target)
    source_latex = format_latex_expression(source)
    factor_latex = format_latex_expression(factor)
    sign = "+" if factor_latex.startswith("-") else "-"
    magnitude = factor_latex.removeprefix("-")
    coefficient = "" if magnitude == "1" else rf"{magnitude} \cdot "
    return (
        rf"R_{{{target_latex}}} \leftarrow R_{{{target_latex}}} "
        rf"{sign} {coefficient}R_{{{source_latex}}}"
    )


def _format_derivation_annotation(
    name: str,
    arguments: tuple[Expression, ...],
) -> str | None:
    match name, arguments:
        case "crossed_out", (argument,):
            value = format_latex_expression(argument)
            return rf"\textcolor{{#ffffff}}{{\cancel{{\textcolor{{#ff5362}}{{{value}}}}}}}"
        case "introduced_product", (multiplier, argument):
            multiplier_latex = format_latex_expression(multiplier, parent_precedence=20)
            value = format_latex_expression(argument)
            return (
                rf"\textcolor{{#4f8cff}}{{{multiplier_latex} \cdot "
                rf"\left(\textcolor{{#f4f4f5}}{{{value}}}\right)}}"
            )
        case (("introduced_add" | "introduced_subtract"), (argument, operand)):
            value = format_latex_expression(argument)
            operand_latex = format_latex_expression(operand, parent_precedence=11)
            operator = "+" if name == "introduced_add" else "-"
            return rf"{value} \textcolor{{#4f8cff}}{{{operator} {operand_latex}}}"
        case "introduced_quotient", (numerator, denominator):
            numerator_latex = format_latex_expression(numerator)
            denominator_latex = format_latex_expression(denominator)
            return (
                rf"\textcolor{{#4f8cff}}{{\frac{{\textcolor{{#f4f4f5}}"
                rf"{{{numerator_latex}}}}}{{{denominator_latex}}}}}"
            )
        case "grouped", (argument,):
            return rf"\left({format_latex_expression(argument)}\right)"
        case "nth_root", (radicand, index):
            value = format_latex_expression(radicand)
            root_index = format_latex_expression(index)
            return rf"\sqrt[{root_index}]{{{value}}}"
        case _:
            return None


def _format_indexed_operator(name: str, arguments: tuple[Expression, ...]) -> str:
    value_expression, variable_expression, lower_expression, upper_expression = arguments
    value = format_latex_expression(value_expression)
    if isinstance(value_expression, BinaryExpression) and value_expression.operator in {
        BinaryOperator.ADD,
        BinaryOperator.SUBTRACT,
    }:
        value = rf"\left({value}\right)"
    variable = format_latex_expression(variable_expression)
    lower = format_latex_expression(lower_expression)
    upper = format_latex_expression(upper_expression)
    operator = r"\sum" if name == "sum" else r"\prod"
    return rf"{operator}_{{{variable}={lower}}}^{{{upper}}} {value}"


def _format_function(expression: FunctionCall) -> str:
    name = str(expression.name)
    arguments = expression.arguments
    calculus = _format_calculus_function(name, arguments)
    if calculus is not None:
        return calculus
    if name == "exp" and len(arguments) == 1:
        return rf"e^{{{format_latex_expression(arguments[0])}}}"
    if name in {"sum", "product"} and len(arguments) == 4:
        return _format_indexed_operator(name, arguments)
    if name == "solve" and len(arguments) == 2:
        equation = format_latex_expression(arguments[0])
        variable = format_latex_expression(arguments[1])
        return rf"{equation}\quad\text{{solve for }}{variable}"
    if name == "det" and len(arguments) == 1:
        return rf"\det\left({format_latex_expression(arguments[0])}\right)"
    if name == "Eq" and len(arguments) == 2:
        return f"{format_latex_expression(arguments[0])} = {format_latex_expression(arguments[1])}"
    if name == "sqrt" and len(arguments) == 1:
        return rf"\sqrt{{{format_latex_expression(arguments[0])}}}"
    if name == "root" and len(arguments) == 2:
        radicand = format_latex_expression(arguments[0])
        index = format_latex_expression(arguments[1])
        return rf"\sqrt[{index}]{{{radicand}}}"
    if name == "factorial" and len(arguments) == 1:
        operand = format_latex_expression(arguments[0], parent_precedence=40)
        return f"{operand}!"
    if (
        name == "polygamma"
        and len(arguments) == 2
        and isinstance(arguments[0], Number)
        and arguments[0].value == 0
    ):
        return rf"\psi\left({format_latex_expression(arguments[1])}\right)"
    if name in {"abs", "Abs"} and len(arguments) == 1:
        return rf"\left|{format_latex_expression(arguments[0])}\right|"
    if name == "log" and len(arguments) == 2:
        arg_val = format_latex_expression(arguments[0])
        base_val = format_latex_expression(arguments[1])
        return rf"\log_{{{base_val}}}\left({arg_val}\right)"
    if name == "all_real" and len(arguments) == 1:
        variable = format_latex_expression(arguments[0])
        return rf"{variable} \in \mathbb{{R}}"
    if name == "differential" and len(arguments) == 1:
        return rf"\mathrm{{d}}{format_latex_expression(arguments[0])}"
    if name == "evaluate_at_bounds" and len(arguments) == 4:
        return _format_evaluation_at_bounds(arguments)
    if name == "evaluate_at_index" and len(arguments) == 3:
        value, variable, index = (format_latex_expression(argument) for argument in arguments)
        return rf"\left.{value}\right|_{{{variable}={index}}}"
    if name == "undefined" and not arguments:
        return r"\text{undefined}"
    if name == "integration_by_parts_rule" and not arguments:
        return r"\int u\,\mathrm{d}v = uv - \int v\,\mathrm{d}u"
    if name == "quadratic_solutions" and len(arguments) == 4:
        return _format_quadratic_solutions(arguments)
    if name == "cardano_solution" and len(arguments) == 4:
        return _format_cardano_solution(arguments)
    derivation_annotation = _format_derivation_annotation(name, arguments)
    if derivation_annotation is not None:
        return derivation_annotation
    if name == "newton_rule" and not arguments:
        return r"x_{k+1} = x_k - \frac{f\left(x_k\right)}{f'\left(x_k\right)}"
    if name == "newton_iterations" and len(arguments) >= 2:
        variable = format_latex_expression(arguments[0])
        iterations = (
            rf"{variable}_{{{index}}} \approx {format_latex_expression(value)}"
            for index, value in enumerate(arguments[1:])
        )
        return r",\quad ".join(iterations)
    if name == "approximate_solutions" and len(arguments) >= 2:
        variable = format_latex_expression(arguments[0])
        approximations = (
            rf"{variable} \approx {format_latex_expression(root)}" for root in arguments[1:]
        )
        return r"\quad\text{or}\quad ".join(approximations)
    if name == "system" and arguments:
        return _format_system(arguments)
    if name == "row_operation" and len(arguments) == 3:
        return _format_row_operation(arguments)
    return _format_template_or_named_function(name, arguments)


def _format_template_or_named_function(
    name: str,
    arguments: tuple[Expression, ...],
) -> str:
    rendered_args = [format_latex_expression(item) for item in arguments]
    template = LATEX_FUNCTION_TEMPLATES.get(name)
    if template is not None and len(rendered_args) in {1, 2} and name not in _NAMED_FUNCTIONS:
        if len(rendered_args) == 1 and "$0" in template and "$1" not in template:
            return template.replace("$0", rendered_args[0])
        if len(rendered_args) == 2 and "$1" in template:
            return template.replace("$0", rendered_args[0]).replace("$1", rendered_args[1])
    rendered_arguments = ", ".join(rendered_args)
    function = _NAMED_FUNCTIONS.get(name)
    if function is None:
        function = (
            name
            if len(name) == 1 and name.isascii() and name.isalpha()
            else rf"\operatorname{{{_escape_identifier(name)}}}"
        )
    return rf"{function}\left({rendered_arguments}\right)"


def _extract_negated(expression: Expression) -> Expression | None:
    """Return the positive magnitude if ``expression`` has a leading unary negative sign."""
    if isinstance(expression, UnaryExpression) and expression.operator is UnaryOperator.NEGATIVE:
        return expression.operand
    if isinstance(expression, Number) and expression.value < 0:
        return Number(value=-expression.value)
    if isinstance(expression, BinaryExpression):
        if expression.operator is BinaryOperator.MULTIPLY:
            pos_left = _extract_negated(expression.left)
            if pos_left is not None:
                if isinstance(pos_left, Number) and pos_left.value == 1:
                    return expression.right
                return BinaryExpression(
                    operator=BinaryOperator.MULTIPLY,
                    left=pos_left,
                    right=expression.right,
                )
        if expression.operator is BinaryOperator.DIVIDE:
            pos_left = _extract_negated(expression.left)
            if pos_left is not None:
                return BinaryExpression(
                    operator=BinaryOperator.DIVIDE,
                    left=pos_left,
                    right=expression.right,
                )
        if expression.operator is BinaryOperator.SUBTRACT:
            pos_left = _extract_negated(expression.left)
            if pos_left is not None and _extract_negated(expression.right) is None:
                return BinaryExpression(
                    operator=BinaryOperator.ADD,
                    left=pos_left,
                    right=expression.right,
                )
        if expression.operator is BinaryOperator.ADD:
            pos_left = _extract_negated(expression.left)
            pos_right = _extract_negated(expression.right)
            if pos_left is not None and pos_right is not None:
                return BinaryExpression(
                    operator=BinaryOperator.ADD,
                    left=pos_left,
                    right=pos_right,
                )
    return None


def _format_binary(expression: BinaryExpression, *, parent_precedence: int) -> str:
    operator = expression.operator
    if operator is BinaryOperator.MULTIPLY:
        if isinstance(expression.left, Number):
            if expression.left.value == 1:
                return format_latex_expression(expression.right, parent_precedence=parent_precedence)
            if expression.left.value == -1:
                return _format_unary(
                    UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=expression.right),
                    parent_precedence=parent_precedence,
                )
        if isinstance(expression.right, Number):
            if expression.right.value == 1:
                return format_latex_expression(expression.left, parent_precedence=parent_precedence)
            if expression.right.value == -1:
                return _format_unary(
                    UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=expression.left),
                    parent_precedence=parent_precedence,
                )
    if (
        operator is BinaryOperator.POWER
        and isinstance(expression.right, Number)
        and expression.right.value == 1
    ):
        return format_latex_expression(expression.left, parent_precedence=parent_precedence)
    if (
        operator is BinaryOperator.ADD
        and isinstance(expression.left, Symbol)
        and expression.left.name == "C"
    ):
        expression = BinaryExpression(
            operator=operator,
            left=expression.right,
            right=expression.left,
        )
    if operator is BinaryOperator.ADD:
        pos_right = _extract_negated(expression.right)
        if pos_right is not None:
            expression = BinaryExpression(
                operator=BinaryOperator.SUBTRACT,
                left=expression.left,
                right=pos_right,
            )
            operator = BinaryOperator.SUBTRACT
    elif operator is BinaryOperator.SUBTRACT and not isinstance(expression.right, Number):
        pos_right = _extract_negated(expression.right)
        if pos_right is not None:
            expression = BinaryExpression(
                operator=BinaryOperator.ADD,
                left=expression.left,
                right=pos_right,
            )
            operator = BinaryOperator.ADD

    precedence = _PRECEDENCE[operator]
    if operator is BinaryOperator.DIVIDE:
        pos_num = _extract_negated(expression.left)
        if pos_num is not None:
            rendered = (
                rf"-\frac{{{format_latex_expression(pos_num)}}}"
                rf"{{{format_latex_expression(expression.right)}}}"
            )
            if parent_precedence > _UNARY_PRECEDENCE:
                return rf"\left({rendered}\right)"
            return rendered
        rendered = (
            rf"\frac{{{format_latex_expression(expression.left)}}}"
            rf"{{{format_latex_expression(expression.right)}}}"
        )
    elif operator is BinaryOperator.POWER:
        left = format_latex_expression(expression.left, parent_precedence=precedence + 1)
        right = format_latex_expression(expression.right, parent_precedence=precedence)
        rendered = rf"{left}^{{{right}}}"
    elif operator is BinaryOperator.MULTIPLY:
        left = format_latex_expression(expression.left, parent_precedence=precedence)
        right = format_latex_expression(expression.right, parent_precedence=precedence + 1)
        rendered = rf"{left} \cdot {right}"
    else:
        left = format_latex_expression(expression.left, parent_precedence=precedence)
        right = format_latex_expression(expression.right, parent_precedence=precedence + 1)
        if operator is BinaryOperator.SUBTRACT and right.startswith("-"):
            right = rf"\left({right}\right)"
        rendered = f"{left} {operator.value} {right}"
    if precedence < parent_precedence:
        return rf"\left({rendered}\right)"
    return rendered


def _format_number(expression: Number, *, parent_precedence: int) -> str:
    """Render a number, grouping a negative value when a parent requires it."""
    rendered = _format_fraction(expression.value)
    if expression.value < 0 and parent_precedence > _UNARY_PRECEDENCE:
        return rf"\left({rendered}\right)"
    return rendered


def _format_unary(expression: UnaryExpression, *, parent_precedence: int) -> str:
    """Render a unary expression with precedence-aware grouping."""
    if (
        expression.operator is UnaryOperator.NEGATIVE
        and isinstance(expression.operand, UnaryExpression)
        and expression.operand.operator is UnaryOperator.NEGATIVE
    ):
        return format_latex_expression(
            expression.operand.operand, parent_precedence=parent_precedence
        )
    if (
        expression.operator is UnaryOperator.NEGATIVE
        and isinstance(expression.operand, Number)
        and expression.operand.value < 0
    ):
        return format_latex_expression(
            Number(value=-expression.operand.value),
            parent_precedence=parent_precedence,
        )
    if (
        expression.operator is UnaryOperator.NEGATIVE
        and isinstance(expression.operand, BinaryExpression)
        and expression.operand.operator is BinaryOperator.DIVIDE
    ):
        num = expression.operand.left
        den = expression.operand.right
        pos_num = _extract_negated(num)
        if pos_num is not None:
            rendered = rf"\frac{{{format_latex_expression(pos_num)}}}{{{format_latex_expression(den)}}}"
        else:
            rendered = rf"-\frac{{{format_latex_expression(num)}}}{{{format_latex_expression(den)}}}"
        if parent_precedence > _UNARY_PRECEDENCE:
            return rf"\left({rendered}\right)"
        return rendered
    operand = format_latex_expression(expression.operand, parent_precedence=40)
    if expression.operator is UnaryOperator.FACTORIAL:
        rendered = f"{operand}!"
    else:
        rendered = f"{expression.operator.value}{operand}"
    if parent_precedence > _UNARY_PRECEDENCE:
        return rf"\left({rendered}\right)"
    return rendered


def _try_format_boolean_relation_latex(text: str) -> str | None:
    """Render boolean combinations of inequalities without falling back to ``\\mathtt``."""
    stripped = text.strip()
    if not stripped or not any(op in stripped for op in ("<", ">")):
        return None
    if not any(op in stripped for op in ("&", "|")) and "(" not in stripped:
        return None
    from stepsolver.errors import ParseError
    from stepsolver.parser import parse_expression

    def _split_top_level(s: str, sep: str) -> list[str]:
        parts: list[str] = []
        depth = 0
        start = 0
        for idx, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif depth == 0 and ch == sep:
                parts.append(s[start:idx].strip())
                start = idx + 1
        parts.append(s[start:].strip())
        return parts

    def _strip_outer_parens(s: str) -> str:
        s = s.strip()
        while len(s) >= 2 and s.startswith("(") and s.endswith(")"):
            depth = 0
            matched = True
            for idx, ch in enumerate(s):
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0 and idx < len(s) - 1:
                        matched = False
                        break
            if not matched:
                break
            s = s[1:-1].strip()
        return s

    def _render_node(s: str) -> str | None:
        inner = _strip_outer_parens(s)
        or_parts = _split_top_level(inner, "|")
        if len(or_parts) > 1:
            rendered = [_render_node(part) for part in or_parts]
            if any(item is None for item in rendered):
                return None
            return r" \lor ".join(
                rf"\left({item}\right)" if r"\land" in item else item
                for item in rendered
                if item is not None
            )
        and_parts = _split_top_level(inner, "&")
        if len(and_parts) > 1:
            rendered = [_render_node(part) for part in and_parts]
            if any(item is None for item in rendered):
                return None
            return r" \land ".join(item for item in rendered if item is not None)
        try:
            ast = parse_expression(inner)
        except ParseError:
            return None
        return format_latex_expression(ast)

    return _render_node(stripped)


def format_latex_expression(expression: Expression, *, parent_precedence: int = 0) -> str:
    """Render one StepSolver expression as LaTeX."""
    if isinstance(expression, Number):
        return _format_number(expression, parent_precedence=parent_precedence)
    if isinstance(expression, ApproximateNumber):
        return expression.text
    if isinstance(expression, Symbol):
        if expression.name == "E":
            return "e"
        return _escape_identifier(expression.name)
    if isinstance(expression, Constant):
        constants = {"pi": r"\pi", "e": "e", "i": "i", "oo": r"\infty"}
        return constants[expression.name.value]
    if isinstance(expression, OpaqueExpression):
        stripped_opaque = expression.text.strip()
        if stripped_opaque == "undefined":
            return r"\text{undefined}"
        if stripped_opaque == "No solution":
            return r"\text{No solution}"
        bool_latex = _try_format_boolean_relation_latex(stripped_opaque)
        if bool_latex is not None:
            return bool_latex
        escaped = expression.text.replace("_", r"\_").replace("{", r"\{").replace("}", r"\}")
        return rf"\mathtt{{{escaped}}}"
    if isinstance(expression, SequenceExpression):
        if not expression.items:
            return r"\varnothing"
        items = ", ".join(format_latex_expression(item) for item in expression.items)
        return rf"\left[{items}\right]"
    if isinstance(expression, FunctionCall):
        return _format_function(expression)
    if isinstance(expression, Relation):
        operators = {
            "=": "=",
            "!=": r"\ne",
            "<": "<",
            "<=": r"\le",
            ">": ">",
            ">=": r"\ge",
        }
        return (
            f"{format_latex_expression(expression.left)} "
            f"{operators[expression.operator.value]} "
            f"{format_latex_expression(expression.right)}"
        )
    if isinstance(expression, UnaryExpression):
        return _format_unary(expression, parent_precedence=parent_precedence)
    return _format_binary(expression, parent_precedence=parent_precedence)


def format_solution_set_latex(solution_set: SolutionSet) -> str:
    """Render a typed solution set in canonical LaTeX notation."""
    if isinstance(solution_set, IntervalSolutionSet):
        if not solution_set.intervals:
            return r"\varnothing"
        from stepsolver.errors import ParseError
        from stepsolver.parser import parse_expression

        def _endpoint_latex(token: str) -> str:
            t = token.strip()
            if t == "oo":
                return r"\infty"
            if t == "-oo":
                return r"-\infty"
            try:
                return format_latex_expression(parse_expression(t))
            except ParseError:
                return t

        rendered_intervals: list[str] = []
        for iv in solution_set.intervals:
            iv_s = iv.strip()
            if len(iv_s) >= 2 and iv_s[0] in "([{" and iv_s[-1] in ")]}" and "," in iv_s:
                l_brk = r"\left(" if iv_s[0] == "(" else (r"\left[" if iv_s[0] == "[" else r"\left\{")
                r_brk = r"\right)" if iv_s[-1] == ")" else (r"\right]" if iv_s[-1] == "]" else r"\right\}")
                inner = iv_s[1:-1]
                lo_str, hi_str = inner.split(",", 1)
                rendered_intervals.append(f"{l_brk}{_endpoint_latex(lo_str)}, {_endpoint_latex(hi_str)}{r_brk}")
            elif iv_s.startswith("{") and iv_s.endswith("}"):
                items = [_endpoint_latex(p) for p in iv_s[1:-1].split(",") if p.strip()]
                rendered_intervals.append(rf"\left\{{{', '.join(items)}\right\}}")
            else:
                rendered_intervals.append(_endpoint_latex(iv_s))
        return r" \cup ".join(rendered_intervals)
    if isinstance(solution_set, EmptySolutionSet):
        return r"\varnothing"
    if isinstance(solution_set, UniversalSolutionSet):
        domain = r"\mathbb{R}" if solution_set.domain is SolutionDomain.REAL else r"\mathbb{C}"
        base = rf"\text{{all values in }}{domain}"
        if solution_set.exclusions:
            excluded = ", ".join(format_latex_expression(item) for item in solution_set.exclusions)
            return rf"{base}\text{{ except }}{excluded}"
        return base
    return r"\text{Solution set}"


def format_latex_value(value: MathValue) -> str:
    """Render a typed solver value as LaTeX."""
    if isinstance(value, NoSolutionValue):
        return r"\text{No solution}"
    if isinstance(value, ScalarValue):
        return format_latex_expression(value.expression)
    if isinstance(value, BooleanValue):
        return r"\mathrm{true}" if value.value else r"\mathrm{false}"
    if isinstance(value, SequenceValue):
        items = ", ".join(format_latex_value(item) for item in value.items)
        return rf"\left[{items}\right]"
    if isinstance(value, MappingValue):
        entries = ", ".join(
            rf"{format_latex_expression(entry.key)} \mapsto {format_latex_value(entry.value)}"
            for entry in value.entries
        )
        return rf"\left\{{{entries}\right\}}"
    if isinstance(value, UniversalSolutionValue):
        domain = r"\mathbb{R}" if value.domain is SolutionDomain.REAL else r"\mathbb{C}"
        result = rf"\text{{all values in }}{domain}"
        if value.exclusions:
            excluded = ", ".join(format_latex_expression(item) for item in value.exclusions)
            return rf"{result}\text{{ except }}{excluded}"
        return result
    if isinstance(value, NumericRootsValue):
        if len(value.roots) == 1:
            return format_latex_expression(value.roots[0])
        roots = ", ".join(format_latex_expression(root) for root in value.roots)
        return rf"\left[{roots}\right]"
    if isinstance(value, ComplexNumber):
        return format_latex_expression(value.expression)
    if isinstance(value, PolarComplexNumber):
        return rf"{value.modulus} e^{{i \cdot {value.angle_expression}}}"
    if isinstance(value, ComplexRootsValue):
        roots = ", ".join(format_latex_expression(item.expression) for item in value.values)
        return rf"\left[{roots}\right]"
    rows = r" \\ ".join(
        " & ".join(format_latex_expression(item) for item in row) for row in value.rows
    )
    return rf"\begin{{bmatrix}}{rows}\end{{bmatrix}}"
