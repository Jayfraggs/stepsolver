from stepsolver import EvalContext, parse_expression
from stepsolver.ast import BinaryExpression, BinaryOperator, Number


def test_implicit_multiplication_is_supported() -> None:
    expr = parse_expression("2x", allow_implicit_multiplication=True)
    assert isinstance(expr, BinaryExpression)
    assert expr.operator is BinaryOperator.MULTIPLY
    assert expr.left == Number(value=2)


def test_degree_symbol_is_accepted_in_parser_input() -> None:
    expr = parse_expression("sin(180°)", allow_implicit_multiplication=True)
    assert "sin" in repr(expr)


def test_eval_context_tracks_angle_and_precision() -> None:
    context = EvalContext(angle_mode="DEGREES", precision=12, number_format="decimal")
    assert context.angle_mode == "DEGREES"
    assert context.precision == 12
    assert context.number_format == "decimal"
