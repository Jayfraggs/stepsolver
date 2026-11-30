"""Parameter sliders, fast compiled recomputation, scene pairs, and transformation keyframes."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    Relation,
    RelationOperator,
    Symbol,
)
from stepsolver.graph_eval import CompiledExpression, compile_graph_expression
from stepsolver.graph_model import GraphMarker, GraphScene, GraphSeries, Viewport
from stepsolver.parser import parse_expression
from stepsolver.sympy_conversion import SympyConverter

if TYPE_CHECKING:
    from collections.abc import Mapping


@dataclass(frozen=True, slots=True, kw_only=True)
class ParameterSpec:
    """One named slider parameter with bounds and step size."""

    name: str
    value: float
    min_value: float
    max_value: float
    step: float = 0.1

    def __post_init__(self) -> None:
        if not self.name:
            msg = "parameter name cannot be empty"
            raise ValueError(msg)
        if self.step <= 0.0:
            msg = f"parameter {self.name!r} step must be positive"
            raise ValueError(msg)
        if self.min_value > self.max_value:
            msg = f"parameter {self.name!r} min_value cannot exceed max_value"
            raise ValueError(msg)
        if not (self.min_value - 1e-12 <= self.value <= self.max_value + 1e-12):
            msg = f"parameter {self.name!r} value {self.value} outside [{self.min_value}, {self.max_value}]"
            raise ValueError(msg)


@dataclass(frozen=True, slots=True, kw_only=True)
class ParameterSet:
    """Immutable collection of slider parameters."""

    specs: tuple[ParameterSpec, ...]

    def __post_init__(self) -> None:
        seen: set[str] = set()
        for spec in self.specs:
            if spec.name in seen:
                msg = f"duplicate parameter name {spec.name!r}"
                raise ValueError(msg)
            seen.add(spec.name)

    def values(self) -> dict[str, float]:
        """Return current parameter values as a plain mapping."""
        return {spec.name: spec.value for spec in self.specs}

    def get(self, name: str) -> ParameterSpec:
        """Return the ParameterSpec for the given name."""
        for spec in self.specs:
            if spec.name == name:
                return spec
        msg = f"unknown parameter {name!r}"
        raise KeyError(msg)

    def with_value(self, name: str, value: float) -> ParameterSet:
        """Return an updated ParameterSet with one parameter moved to value."""
        found = False
        updated: list[ParameterSpec] = []
        for spec in self.specs:
            if spec.name == name:
                found = True
                clamped = min(max(float(value), spec.min_value), spec.max_value)
                updated.append(
                    ParameterSpec(
                        name=spec.name,
                        value=clamped,
                        min_value=spec.min_value,
                        max_value=spec.max_value,
                        step=spec.step,
                    )
                )
            else:
                updated.append(spec)
        if not found:
            msg = f"unknown parameter {name!r}"
            raise KeyError(msg)
        return ParameterSet(specs=tuple(updated))

    def with_values(self, updates: Mapping[str, float]) -> ParameterSet:
        """Return an updated ParameterSet with multiple parameters moved."""
        current = self
        for name, value in updates.items():
            current = current.with_value(name, value)
        return current

    def sweep(self, name: str, *, steps: int | None = None) -> tuple[ParameterSet, ...]:
        """Generate a sequence of ParameterSet snapshots sweeping one parameter across its range."""
        spec = self.get(name)
        if steps is not None:
            if steps < 2:
                msg = "sweep steps must be at least 2"
                raise ValueError(msg)
            vals = [
                spec.min_value + (spec.max_value - spec.min_value) * idx / (steps - 1)
                for idx in range(steps)
            ]
        else:
            count = max(2, int(round((spec.max_value - spec.min_value) / spec.step)) + 1)
            vals = [min(spec.max_value, spec.min_value + idx * spec.step) for idx in range(count)]
        return tuple(self.with_value(name, v) for v in vals)


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphKeyframe:
    """One keyframe in a parameter/transformation animation sequence."""

    index: int
    t: float
    parameters: tuple[tuple[str, float], ...]
    scene: GraphScene
    transformation: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class ScenePair:
    """Before/after graph scenes for a parameter or function transformation."""

    before: GraphScene
    after: GraphScene
    transformation: str
    parameters_before: tuple[tuple[str, float], ...]
    parameters_after: tuple[tuple[str, float], ...]


def _extract_explicit_rhs(expression: str | Expression) -> tuple[Expression, str]:
    if isinstance(expression, str):
        parsed = parse_expression(expression, allow_implicit_multiplication=True)
        label = expression
    else:
        parsed = expression
        label = repr(expression)
    if isinstance(parsed, Relation):
        if parsed.operator is not RelationOperator.EQUAL:
            msg = "parametric function graph requires an expression or y = f(x) equation"
            raise ValueError(msg)
        if isinstance(parsed.left, Symbol) and str(parsed.left.name) == "y":
            return parsed.right, label
        if isinstance(parsed.right, Symbol) and str(parsed.right.name) == "y":
            return parsed.left, label
        return (
            BinaryExpression(operator=BinaryOperator.SUBTRACT, left=parsed.left, right=parsed.right),
            label,
        )
    return parsed, label


def _compile_vertex_tracker(
    rhs_ast: Expression,
    variable: str,
) -> CompiledExpression | None:
    """Compile a symbolic x_vertex(params) evaluator when f(x) is quadratic in x."""
    converter = SympyConverter()
    try:
        sym_expr = sp.expand(converter.to_sympy(rhs_ast))
        x_sym = sp.Symbol(variable, real=True)
        poly = sp.Poly(sym_expr, x_sym)
        quadratic_degree = 2
        if poly.degree() != quadratic_degree:
            return None
        a_coeff = poly.coeff_monomial(x_sym**2)
        b_coeff = poly.coeff_monomial(x_sym)
        if a_coeff == sp.Integer(0):
            return None
        vertex_x_sym = sp.simplify(-b_coeff / (2 * a_coeff))
        vertex_x_ast = converter.from_sympy(vertex_x_sym)
        return compile_graph_expression(vertex_x_ast)
    except Exception:
        return None


@dataclass(frozen=True, slots=True)
class CompiledParametricGraph:
    """Pre-compiled parameterized function graph for sub-millisecond slider updates."""

    expression: str
    compiled: CompiledExpression
    viewport: Viewport
    variable: str
    samples: int
    vertex_x_compiled: CompiledExpression | None

    def recompute(
        self,
        params: ParameterSet | Mapping[str, float],
        *,
        viewport: Viewport | None = None,
    ) -> GraphScene:
        """Recompute the GraphScene for updated slider parameters without re-parsing."""
        target_vp = viewport if viewport is not None else self.viewport
        param_dict = params.values() if isinstance(params, ParameterSet) else dict(params)
        bindings = dict(param_dict)

        segments: list[list[tuple[float, float]]] = [[]]
        previous: tuple[float, float] | None = None
        jump_limit = max(10.0, (target_vp.y_max - target_vp.y_min) * 0.25)
        n = self.samples
        x_min = target_vp.x_min
        x_span = target_vp.x_max - x_min

        for idx in range(n):
            x = x_min + x_span * idx / (n - 1)
            bindings[self.variable] = x
            try:
                y = self.compiled.evaluate(bindings)
            except (ArithmeticError, ValueError, ZeroDivisionError):
                if segments[-1]:
                    segments.append([])
                previous = None
                continue
            if not (target_vp.y_min - 1.0 <= y <= target_vp.y_max + 1.0):
                if segments[-1]:
                    segments.append([])
                previous = None
                continue
            pt = (x, y)
            if previous is not None and abs(y - previous[1]) > jump_limit:
                segments.append([])
            segments[-1].append(pt)
            previous = pt

        built_segments = tuple(tuple(seg) for seg in segments if len(seg) >= 2)
        markers: list[GraphMarker] = []
        if self.vertex_x_compiled is not None:
            try:
                vx = self.vertex_x_compiled.evaluate(param_dict)
                v_bindings = dict(param_dict)
                v_bindings[self.variable] = vx
                vy = self.compiled.evaluate(v_bindings)
                if math.isfinite(vx) and math.isfinite(vy):
                    markers.append(
                        GraphMarker(
                            kind="vertex",
                            x=vx,
                            y=vy,
                            exactness="exact",
                            analysis_ref="parameter-vertex",
                        )
                    )
            except (ArithmeticError, ValueError, ZeroDivisionError):
                pass

        series = GraphSeries(
            expression=self.expression,
            style_key=0,
            segments=built_segments,
            line_style="solid",
            kind="function",
        )
        return GraphScene(
            version=1,
            viewport=target_vp,
            series=(series,),
            markers=tuple(markers),
            annotations=(),
            scene_kind="parametric_slider",
            parameters=tuple(sorted((k, float(v)) for k, v in param_dict.items())),
        )


def compile_parametric_graph(
    expression: str | Expression,
    viewport: Viewport,
    *,
    variable: str = "x",
    samples: int = 201,
) -> CompiledParametricGraph:
    """Parse and compile a parameter-dependent function once for fast slider recomputes."""
    rhs_ast, label = _extract_explicit_rhs(expression)
    compiled = compile_graph_expression(rhs_ast)
    vertex_x_compiled = _compile_vertex_tracker(rhs_ast, variable)
    return CompiledParametricGraph(
        expression=label,
        compiled=compiled,
        viewport=viewport,
        variable=variable,
        samples=samples,
        vertex_x_compiled=vertex_x_compiled,
    )


def parametric_scene_pair(
    expression_or_compiled: str | CompiledParametricGraph,
    before_params: ParameterSet | Mapping[str, float],
    after_params: ParameterSet | Mapping[str, float],
    viewport: Viewport,
    *,
    transformation: str = "parameter_change",
) -> ScenePair:
    """Produce a before/after GraphScene pair reusing a compiled parametric graph."""
    compiled = (
        expression_or_compiled
        if isinstance(expression_or_compiled, CompiledParametricGraph)
        else compile_parametric_graph(expression_or_compiled, viewport)
    )
    b_dict = before_params.values() if isinstance(before_params, ParameterSet) else dict(before_params)
    a_dict = after_params.values() if isinstance(after_params, ParameterSet) else dict(after_params)
    return ScenePair(
        before=compiled.recompute(b_dict, viewport=viewport),
        after=compiled.recompute(a_dict, viewport=viewport),
        transformation=transformation,
        parameters_before=tuple(sorted((k, float(v)) for k, v in b_dict.items())),
        parameters_after=tuple(sorted((k, float(v)) for k, v in a_dict.items())),
    )


def parametric_keyframes(
    expression_or_compiled: str | CompiledParametricGraph,
    before_params: ParameterSet | Mapping[str, float],
    after_params: ParameterSet | Mapping[str, float],
    viewport: Viewport,
    *,
    frames: int = 5,
    transformation: str = "parameter_interpolation",
) -> tuple[GraphKeyframe, ...]:
    """Generate an ordered keyframe sequence interpolating between two parameter states."""
    if frames < 2:
        msg = "frames must be at least 2"
        raise ValueError(msg)
    compiled = (
        expression_or_compiled
        if isinstance(expression_or_compiled, CompiledParametricGraph)
        else compile_parametric_graph(expression_or_compiled, viewport)
    )
    b_dict = before_params.values() if isinstance(before_params, ParameterSet) else dict(before_params)
    a_dict = after_params.values() if isinstance(after_params, ParameterSet) else dict(after_params)
    keys = sorted(set(b_dict) | set(a_dict))

    keyframes: list[GraphKeyframe] = []
    for idx in range(frames):
        t = idx / (frames - 1)
        interp = {
            key: (1.0 - t) * b_dict.get(key, 0.0) + t * a_dict.get(key, 0.0)
            for key in keys
        }
        scene = compiled.recompute(interp, viewport=viewport)
        keyframes.append(
            GraphKeyframe(
                index=idx,
                t=t,
                parameters=tuple(sorted(interp.items())),
                scene=scene,
                transformation=transformation,
            )
        )
    return tuple(keyframes)


def transformation_keyframes(
    base_expression: str,
    viewport: Viewport,
    *,
    shift_x: float = 0.0,
    shift_y: float = 0.0,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    reflect_x: bool = False,
    reflect_y: bool = False,
    frames: int = 5,
) -> tuple[GraphKeyframe, ...]:
    """Generate transformation keyframes y = sy * f(sx * (x - h)) + k from a base expression."""
    if frames < 2:
        msg = "frames must be at least 2"
        raise ValueError(msg)
    rhs_ast, _ = _extract_explicit_rhs(base_expression)
    compiled_base = compile_graph_expression(rhs_ast)

    target_sx = (-scale_x if reflect_y else scale_x)
    target_sy = (-scale_y if reflect_x else scale_y)

    keyframes: list[GraphKeyframe] = []
    n_samples = 201
    x_min = viewport.x_min
    x_span = viewport.x_max - x_min
    jump_limit = max(10.0, (viewport.y_max - viewport.y_min) * 0.25)

    parts: list[str] = []
    if shift_x != 0.0 or shift_y != 0.0:
        parts.append("shift")
    if scale_x != 1.0 or scale_y != 1.0:
        parts.append("stretch")
    if reflect_x or reflect_y:
        parts.append("reflect")
    label = "+".join(parts) if parts else "identity"

    for idx in range(frames):
        t = idx / (frames - 1)
        h = t * shift_x
        k = t * shift_y
        sx = 1.0 + t * (target_sx - 1.0)
        sy = 1.0 + t * (target_sy - 1.0)

        segments: list[list[tuple[float, float]]] = [[]]
        prev: tuple[float, float] | None = None
        for s_idx in range(n_samples):
            x = x_min + x_span * s_idx / (n_samples - 1)
            inner_x = sx * (x - h)
            try:
                y = sy * compiled_base.evaluate({"x": inner_x}) + k
            except (ArithmeticError, ValueError, ZeroDivisionError):
                if segments[-1]:
                    segments.append([])
                prev = None
                continue
            if not (viewport.y_min - 1.0 <= y <= viewport.y_max + 1.0):
                if segments[-1]:
                    segments.append([])
                prev = None
                continue
            pt = (x, y)
            if prev is not None and abs(y - prev[1]) > jump_limit:
                segments.append([])
            segments[-1].append(pt)
            prev = pt

        built = tuple(tuple(seg) for seg in segments if len(seg) >= 2)
        params_tuple = (("h", h), ("k", k), ("sx", sx), ("sy", sy))
        scene = GraphScene(
            version=1,
            viewport=viewport,
            series=(
                GraphSeries(
                    expression=base_expression,
                    style_key=0,
                    segments=built,
                    line_style="solid",
                    kind="function",
                ),
            ),
            markers=(),
            annotations=(),
            scene_kind="transformation",
            parameters=params_tuple,
        )
        keyframes.append(
            GraphKeyframe(
                index=idx,
                t=t,
                parameters=params_tuple,
                scene=scene,
                transformation=label,
            )
        )
    return tuple(keyframes)
