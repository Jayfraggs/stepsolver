"""ASCII formatting for syntax trees and solver results."""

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
from stepsolver.results import (
    BooleanValue,
    ComplexNumber,
    ComplexRootsValue,
    DivergentResult,
    EmptySolutionSet,
    ExactResult,
    IntervalSolutionSet,
    MappingValue,
    MathValue,
    NoSolutionValue,
    NumericResult,
    NumericRootsValue,
    PolarComplexNumber,
    ScalarValue,
    SequenceValue,
    SingularMatrixResult,
    SolutionSet,
    SolveResult,
    UndefinedResult,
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

_UNARY_PRECEDENCE = 25


def _format_fraction(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def _format_function_call(expression: FunctionCall, *, parent_precedence: int) -> str:
    match str(expression.name), expression.arguments:
        case "crossed_out", (argument,):
            return format_expression(argument, parent_precedence=parent_precedence)
        case "introduced_product", (multiplier, value):
            left = format_expression(multiplier, parent_precedence=20)
            right = format_expression(value, parent_precedence=21)
            return f"{left} * {right}"
        case "introduced_add", (value, operand):
            return f"{format_expression(value)} + {format_expression(operand)}"
        case "introduced_subtract", (value, operand):
            return f"{format_expression(value)} - {format_expression(operand)}"
        case "introduced_quotient", (numerator, denominator):
            top = format_expression(numerator, parent_precedence=20)
            bottom = format_expression(denominator, parent_precedence=21)
            return f"{top} / {bottom}"
        case "grouped", (value,):
            return f"({format_expression(value)})"
        case "nth_root", (radicand, index):
            return f"root({format_expression(radicand)}, {format_expression(index)})"
        case "factorial", (operand,):
            return f"{format_expression(operand, parent_precedence=40)}!"
        case "polygamma", (order, argument) if format_expression(order) == "0":
            return f"digamma({format_expression(argument)})"
        case "all_real", (variable,):
            return f"all real {format_expression(variable)}"
        case "abs" | "Abs", (argument,):
            return f"abs({format_expression(argument)})"
        case _:
            arguments = ", ".join(format_expression(item) for item in expression.arguments)
            return f"{expression.name}({arguments})"


def _format_number(expression: Number, *, parent_precedence: int) -> str:
    """Render a number, grouping a negative value when a parent requires it."""
    rendered = _format_fraction(expression.value)
    if expression.value < 0 and parent_precedence > _UNARY_PRECEDENCE:
        return f"({rendered})"
    return rendered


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
    return None


def _format_unary(expression: UnaryExpression, *, parent_precedence: int) -> str:
    """Render a unary expression with precedence-aware grouping."""
    if (
        expression.operator is UnaryOperator.NEGATIVE
        and isinstance(expression.operand, UnaryExpression)
        and expression.operand.operator is UnaryOperator.NEGATIVE
    ):
        return format_expression(expression.operand.operand, parent_precedence=parent_precedence)
    if (
        expression.operator is UnaryOperator.NEGATIVE
        and isinstance(expression.operand, Number)
        and expression.operand.value < 0
    ):
        return format_expression(
            Number(value=-expression.operand.value),
            parent_precedence=parent_precedence,
        )
    operand = format_expression(expression.operand, parent_precedence=40)
    if expression.operator is UnaryOperator.FACTORIAL:
        rendered = f"{operand}!"
    else:
        rendered = f"{expression.operator.value}{operand}"
    if parent_precedence > _UNARY_PRECEDENCE:
        return f"({rendered})"
    return rendered


def format_expression(expression: Expression, *, parent_precedence: int = 0) -> str:
    """Render a mathematical expression using parseable ASCII syntax."""
    if isinstance(expression, Number):
        return _format_number(expression, parent_precedence=parent_precedence)
    if isinstance(expression, ApproximateNumber):
        return expression.text
    if isinstance(expression, Symbol):
        return expression.name
    if isinstance(expression, Constant):
        return expression.name.value
    if isinstance(expression, OpaqueExpression):
        return expression.text
    if isinstance(expression, SequenceExpression):
        return f"[{', '.join(format_expression(item) for item in expression.items)}]"
    if isinstance(expression, FunctionCall):
        return _format_function_call(expression, parent_precedence=parent_precedence)
    if isinstance(expression, Relation):
        return (
            f"{format_expression(expression.left)} {expression.operator.value} "
            f"{format_expression(expression.right)}"
        )
    if isinstance(expression, UnaryExpression):
        return _format_unary(expression, parent_precedence=parent_precedence)
    if expression.operator is BinaryOperator.MULTIPLY:
        if isinstance(expression.left, Number):
            if expression.left.value == 1:
                return format_expression(expression.right, parent_precedence=parent_precedence)
            if expression.left.value == -1:
                return _format_unary(
                    UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=expression.right),
                    parent_precedence=parent_precedence,
                )
        if isinstance(expression.right, Number):
            if expression.right.value == 1:
                return format_expression(expression.left, parent_precedence=parent_precedence)
            if expression.right.value == -1:
                return _format_unary(
                    UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=expression.left),
                    parent_precedence=parent_precedence,
                )
    if (
        expression.operator is BinaryOperator.POWER
        and isinstance(expression.right, Number)
        and expression.right.value == 1
    ):
        return format_expression(expression.left, parent_precedence=parent_precedence)
    if (
        expression.operator is BinaryOperator.ADD
        and isinstance(expression.left, Symbol)
        and expression.left.name == "C"
    ):
        expression = BinaryExpression(
            operator=BinaryOperator.ADD,
            left=expression.right,
            right=expression.left,
        )
    if expression.operator is BinaryOperator.ADD and not isinstance(expression.right, Number):
        pos_right = _extract_negated(expression.right)
        if pos_right is not None:
            expression = BinaryExpression(
                operator=BinaryOperator.SUBTRACT,
                left=expression.left,
                right=pos_right,
            )
    elif expression.operator is BinaryOperator.SUBTRACT and not isinstance(
        expression.right, Number
    ):
        pos_right = _extract_negated(expression.right)
        if pos_right is not None:
            expression = BinaryExpression(
                operator=BinaryOperator.ADD,
                left=expression.left,
                right=pos_right,
            )
    precedence = _PRECEDENCE[expression.operator]
    left_precedence = precedence + 1 if expression.operator is BinaryOperator.POWER else precedence
    left = format_expression(expression.left, parent_precedence=left_precedence)
    right_precedence = precedence if expression.operator is BinaryOperator.POWER else precedence + 1
    right = format_expression(expression.right, parent_precedence=right_precedence)
    if expression.operator in {BinaryOperator.ADD, BinaryOperator.SUBTRACT} and right.startswith(
        "-"
    ):
        right = f"({right})"
    rendered = f"{left} {expression.operator.value} {right}"
    if precedence < parent_precedence:
        return f"({rendered})"
    return rendered


def format_value(value: MathValue) -> str:
    """Render one typed mathematical value as bounded-friendly ASCII."""
    if isinstance(value, NoSolutionValue):
        return "No solution"
    if isinstance(value, ScalarValue):
        return format_expression(value.expression)
    if isinstance(value, BooleanValue):
        return "true" if value.value else "false"
    if isinstance(value, SequenceValue):
        return f"[{', '.join(format_value(item) for item in value.items)}]"
    if isinstance(value, MappingValue):
        entries = ", ".join(
            f"{format_expression(entry.key)}: {format_value(entry.value)}"
            for entry in value.entries
        )
        return f"{{{entries}}}"
    if isinstance(value, UniversalSolutionValue):
        domain = "real" if value.domain is SolutionDomain.REAL else "complex"
        result = f"all {domain} numbers"
        if value.exclusions:
            excluded = ", ".join(format_expression(item) for item in value.exclusions)
            return f"{result} except {excluded}"
        return result
    if isinstance(value, NumericRootsValue):
        if len(value.roots) == 1:
            return format_expression(value.roots[0])
        return f"[{', '.join(format_expression(root) for root in value.roots)}]"
    if isinstance(value, ComplexNumber):
        return format_expression(value.expression)
    if isinstance(value, PolarComplexNumber):
        return f"{value.modulus} * exp(i * {value.angle_expression})"
    if isinstance(value, ComplexRootsValue):
        return f"[{', '.join(format_expression(item.expression) for item in value.values)}]"
    rows = ", ".join(
        f"[{', '.join(format_expression(item) for item in row)}]" for row in value.rows
    )
    return f"matrix([{rows}])"


def format_solution_set_ascii(solution_set: SolutionSet) -> str:
    """Render a typed solution set in canonical ASCII notation."""
    if isinstance(solution_set, IntervalSolutionSet):
        return " U ".join(solution_set.intervals) if solution_set.intervals else "empty set"
    if isinstance(solution_set, EmptySolutionSet):
        return "empty set"
    if isinstance(solution_set, UniversalSolutionSet):
        domain = "real" if solution_set.domain is SolutionDomain.REAL else "complex"
        base = f"all {domain} numbers"
        if solution_set.exclusions:
            excluded = ", ".join(format_expression(item) for item in solution_set.exclusions)
            return f"{base} except {excluded}"
        return base
    return str(solution_set)


def format_ascii(result: SolveResult) -> str:
    """Render a complete solve result as readable ASCII text."""
    lines = [f"Input: {result.query.source}"]
    for index, step in enumerate(result.steps, start=1):
        lines.extend(
            (
                f"Step {index} ({step.rule}): {step.explanation}",
                f"  {format_expression(step.before)}",
                f"  -> {format_expression(step.after)}",
                f"  Verified by {step.verification.method.value}: {step.verification.detail}",
            )
        )
        lines.extend(f"  {note.label}: {format_expression(note.expression)}" for note in step.notes)
        lines.extend(
            f"  Domain constraint: {format_expression(constraint.expression)} "
            f"({constraint.explanation})"
            for constraint in step.introduced_constraints
        )
    if isinstance(result, ExactResult):
        lines.append(f"Result: {format_value(result.value)}")
        if isinstance(result.solution_set, IntervalSolutionSet):
            lines.append(f"Solution set: {format_solution_set_ascii(result.solution_set)}")
    elif isinstance(result, NumericResult):
        lines.extend(
            (
                f"Result: {format_value(result.value)}",
                f"Numerical method: {result.method}",
                f"Residual tolerance: {result.value.tolerance:g}",
            )
        )
    elif isinstance(result, DivergentResult):
        lines.append(f"Diverges: {result.reason}")
    elif isinstance(result, UndefinedResult):
        lines.append(f"Undefined: {result.reason}")
    elif isinstance(result, SingularMatrixResult):
        lines.append(f"Singular matrix: {result.reason}")
    else:
        lines.append(f"Unsolved: {result.reason}")
    return "\n".join(lines)
