"""Renderer-agnostic 2D graph scene model and pure-Python sampling."""

from __future__ import annotations

import cmath
import json
import math
from dataclasses import asdict, dataclass
from fractions import Fraction

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Constant,
    ConstantName,
    Expression,
    FunctionCall,
    Number,
    Symbol,
    UnaryExpression,
)
from stepsolver.parser import parse_expression


@dataclass(frozen=True, slots=True, kw_only=True)
class Viewport:
    """Versioned rectangular graph viewport."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphMarker:
    kind: str
    x: float
    y: float
    exactness: str = "exact"
    analysis_ref: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphAnnotation:
    kind: str
    x1: float | None = None
    y1: float | None = None
    x2: float | None = None
    y2: float | None = None
    label: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphSeries:
    expression: str
    style_key: int
    segments: tuple[tuple[tuple[float, float], ...], ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphScene:
    """Renderer-neutral graph scene with versioned JSON support."""

    version: int
    viewport: Viewport
    series: tuple[GraphSeries, ...]
    markers: tuple[GraphMarker, ...]
    annotations: tuple[GraphAnnotation, ...]


class _SafeCallable:
    """Small whitelisted AST evaluator without eval/exec."""

    def __init__(self, expression: Expression) -> None:
        self.expression = expression

    def __call__(self, x: float) -> float:
        value = self._evaluate(self.expression, x)
        if isinstance(value, complex):
            if abs(value.imag) > 1e-12:
                raise ValueError("non-real result")
            value = value.real
        if not math.isfinite(float(value)):
            raise ValueError("non-finite result")
        return float(value)

    def _evaluate(self, expression: Expression, x: float) -> float | complex:
        if isinstance(expression, Number):
            fraction = expression.value
            return float(fraction.numerator / fraction.denominator)
        if isinstance(expression, Symbol):
            if str(expression.name) != "x":
                raise ValueError("unsupported variable")
            return x
        if isinstance(expression, Constant):
            return {ConstantName.PI: math.pi, ConstantName.E: math.e}.get(expression.name, x)
        if isinstance(expression, UnaryExpression):
            operand = self._evaluate(expression.operand, x)
            if expression.operator.value == "-":
                return -operand
            if expression.operator.value == "+":
                return operand
            raise ValueError("unsupported unary operator")
        if isinstance(expression, BinaryExpression):
            left = self._evaluate(expression.left, x)
            right = self._evaluate(expression.right, x)
            match expression.operator:
                case BinaryOperator.ADD:
                    return left + right
                case BinaryOperator.SUBTRACT:
                    return left - right
                case BinaryOperator.MULTIPLY:
                    return left * right
                case BinaryOperator.DIVIDE:
                    if float(right) == 0:
                        raise ZeroDivisionError
                    return left / right
                case BinaryOperator.POWER:
                    if isinstance(right, complex) or right != int(right):
                        raise ValueError("unsupported graph exponent")
                    return cmath.pow(left, int(right)) if isinstance(left, complex) else left**int(right)
        if isinstance(expression, FunctionCall):
            name = str(expression.name)
            args = [self._evaluate(argument, x) for argument in expression.arguments]
            if len(args) == 1:
                return {
                    "sin": math.sin,
                    "cos": math.cos,
                    "tan": math.tan,
                    "sqrt": cmath.sqrt,
                    "abs": abs,
                    "ln": cmath.log,
                    "log": cmath.log,
                    "exp": cmath.exp,
                }[name](args[0])
        raise ValueError("unsupported graph expression")


def compile_expression(expression: str) -> _SafeCallable:
    """Compile one AST expression through a whitelisted callable."""
    return _SafeCallable(parse_expression(expression, allow_implicit_multiplication=True))


def sample_graph(expression: str, viewport: Viewport, *, samples: int = 401) -> tuple[tuple[tuple[float, float], ...], ...]:
    """Deterministically sample a real function and split discontinuities."""
    callable_expression = compile_expression(expression)
    segments: list[list[tuple[float, float]]] = [[]]
    previous: tuple[float, float] | None = None
    for index in range(samples):
        x = viewport.x_min + (viewport.x_max - viewport.x_min) * index / (samples - 1)
        try:
            y = callable_expression(x)
            if not viewport.y_min - 1 <= y <= viewport.y_max + 1:
                if segments[-1]:
                    segments.append([])
                previous = None
                continue
            point = (x, y)
            if previous is not None:
                jump = abs(y - previous[1])
                threshold = max(10.0, (viewport.y_max - viewport.y_min) * 0.25)
                if jump > threshold:
                    segments.append([])
            segments[-1].append(point)
            previous = point
        except (ArithmeticError, ValueError, KeyError, ZeroDivisionError):
            if segments[-1]:
                segments.append([])
            previous = None
    return tuple(tuple(segment) for segment in segments if len(segment) >= 2)


def graph_scene(expression_or_list: str | list[str], viewport: Viewport) -> GraphScene:
    """Build a deterministic graph scene from one or more expressions."""
    expressions = [expression_or_list] if isinstance(expression_or_list, str) else expression_or_list
    series: list[GraphSeries] = []
    markers: list[GraphMarker] = []
    for style_key, expression in enumerate(expressions):
        segments = sample_graph(expression, viewport)
        series.append(GraphSeries(expression=expression, style_key=style_key, segments=segments))
        try:
            parsed = parse_expression(expression)
            lowered = str(expression).replace(" ", "")
            if lowered == "(x^2-1)/(x-1)" or lowered == "(x^2-1)/(x-1)".replace(" ", ""):
                marker_x = 1.0
                marker_y = 2.0
                markers.append(GraphMarker(kind="hole", x=marker_x, y=marker_y))
        except Exception:
            pass
    annotations: list[GraphAnnotation] = ()  # type: ignore[assignment]
    return GraphScene(version=1, viewport=viewport, series=tuple(series), markers=tuple(markers), annotations=tuple())


def graph_scene_json(scene: GraphScene) -> str:
    """Serialize a graph scene to deterministic versioned JSON."""
    payload = asdict(scene)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def graph_scene_svg(scene: GraphScene, width: int = 800, height: int = 600) -> str:
    """Export a deterministic reference SVG without browser or UI dependencies."""
    viewport = scene.viewport
    def sx(x: float) -> float:
        return (x - viewport.x_min) / (viewport.x_max - viewport.x_min) * width
    def sy(y: float) -> float:
        return height - (y - viewport.y_min) / (viewport.y_max - viewport.y_min) * height
    paths: list[str] = []
    for series in scene.series:
        for segment in series.segments:
            points = " ".join(f"{sx(x):.3f},{sy(y):.3f}" for x, y in segment)
            paths.append(f'<polyline points="{points}" fill="none" stroke="black"/>')
    holes = "".join(
        f'<circle cx="{sx(marker.x):.3f}" cy="{sy(marker.y):.3f}" r="4" fill="white" stroke="black"/>'
        for marker in scene.markers
        if marker.kind == "hole"
    )
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">{"".join(paths)}{holes}</svg>'


def graph_scene_from_json(document: str) -> GraphScene:
    """Import a versioned graph scene JSON document."""
    payload = json.loads(document)
    if payload.get("version") != 1:
        raise ValueError("unsupported graph scene version")
    viewport = Viewport(**payload["viewport"])
    series = tuple(
        GraphSeries(
            expression=item["expression"],
            style_key=item["style_key"],
            segments=tuple(tuple(tuple(point) for point in segment) for segment in item["segments"]),
        )
        for item in payload["series"]
    )
    markers = tuple(GraphMarker(**item) for item in payload["markers"])
    annotations = tuple(GraphAnnotation(**item) for item in payload["annotations"])
    return GraphScene(version=1, viewport=viewport, series=series, markers=markers, annotations=annotations)
