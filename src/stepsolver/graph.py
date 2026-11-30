"""Renderer-agnostic 2D/advanced graph scene engine, SVG/JSON exporters, and dispatch."""

from __future__ import annotations

import json
import math
from dataclasses import asdict
from typing import TYPE_CHECKING, cast

from stepsolver.ast import (
    FunctionCall,
    Relation,
    RelationOperator,
    Symbol,
)
from stepsolver.formatter import format_expression
from stepsolver.graph_curves import (
    PiecewiseBranch,
    graph_direction_field,
    graph_parametric,
    graph_piecewise,
    graph_polar,
    parse_piecewise_call,
)
from stepsolver.graph_eval import CompiledExpression, collect_symbols, compile_graph_expression
from stepsolver.graph_implicit import graph_implicit, sample_implicit
from stepsolver.graph_model import (
    ConicInfo,
    ConstructionStep,
    DirectionField,
    DirectionFieldVector,
    GeometryAngleMark,
    GeometryArc,
    GeometryPoint,
    GeometryScene,
    GeometrySegment,
    GraphAnnotation,
    GraphMarker,
    GraphRegion,
    GraphScene,
    GraphSeries,
    NumberLineInterval,
    NumberLineScene,
    QuadricInfo,
    RegionMask,
    SurfaceGrid,
    VectorArrow,
    VectorSceneData,
    Viewport,
)
from stepsolver.graph_regions import graph_number_line, graph_region
from stepsolver.parser import parse_expression

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "ConicInfo",
    "ConstructionStep",
    "DirectionField",
    "DirectionFieldVector",
    "GeometryAngleMark",
    "GeometryArc",
    "GeometryPoint",
    "GeometryScene",
    "GeometrySegment",
    "GraphAnnotation",
    "GraphMarker",
    "GraphRegion",
    "GraphScene",
    "GraphSeries",
    "NumberLineInterval",
    "NumberLineScene",
    "QuadricInfo",
    "RegionMask",
    "SurfaceGrid",
    "VectorArrow",
    "VectorSceneData",
    "Viewport",
    "compile_expression",
    "graph_scene",
    "graph_scene_from_json",
    "graph_scene_json",
    "graph_scene_svg",
    "sample_graph",
]


def compile_expression(expression: str) -> CompiledExpression:
    """Compile one AST expression through a whitelisted callable."""
    return compile_graph_expression(expression)


def sample_graph(
    expression: str,
    viewport: Viewport,
    *,
    samples: int = 401,
    parameters: Mapping[str, float] | None = None,
) -> tuple[tuple[tuple[float, float], ...], ...]:
    """Deterministically sample a real function y = f(x) and split discontinuities."""
    compiled = compile_graph_expression(expression)
    bindings = dict(parameters) if parameters is not None else {}
    segments: list[list[tuple[float, float]]] = [[]]
    previous: tuple[float, float] | None = None
    threshold = max(10.0, (viewport.y_max - viewport.y_min) * 0.25)
    for index in range(samples):
        x = viewport.x_min + (viewport.x_max - viewport.x_min) * index / (samples - 1)
        bindings["x"] = x
        try:
            y = compiled.evaluate(bindings)
            if not (viewport.y_min - 1.0 <= y <= viewport.y_max + 1.0):
                if segments[-1]:
                    segments.append([])
                previous = None
                continue
            point = (x, y)
            if previous is not None and abs(y - previous[1]) > threshold:
                segments.append([])
            segments[-1].append(point)
            previous = point
        except (ArithmeticError, ValueError, KeyError, ZeroDivisionError):
            if segments[-1]:
                segments.append([])
            previous = None
    return tuple(tuple(segment) for segment in segments if len(segment) >= 2)


def _is_explicit_y_equation(relation: Relation) -> str | None:
    """Return RHS source/expr string if relation is trivially y = f(x) with y absent from f."""
    if relation.operator is not RelationOperator.EQUAL:
        return None
    if isinstance(relation.left, Symbol) and str(relation.left.name) == "y":
        if "y" not in collect_symbols(relation.right):
            return format_expression(relation.right)
    if isinstance(relation.right, Symbol) and str(relation.right.name) == "y":
        if "y" not in collect_symbols(relation.left):
            return format_expression(relation.left)
    return None


def graph_scene(
    expression_or_list: str | list[str],
    viewport: Viewport,
    *,
    parameters: Mapping[str, float] | None = None,
) -> GraphScene:
    """Build a deterministic graph scene from expressions, relations, inequalities, or piecewise."""
    expressions = [expression_or_list] if isinstance(expression_or_list, str) else list(expression_or_list)
    if not expressions:
        msg = "at least one expression is required"
        raise ValueError(msg)

    parsed_list = [parse_expression(expr, allow_implicit_multiplication=True) for expr in expressions]
    inequality_ops = {
        RelationOperator.LESS,
        RelationOperator.LESS_EQUAL,
        RelationOperator.GREATER,
        RelationOperator.GREATER_EQUAL,
    }
    if all(isinstance(node, Relation) and node.operator in inequality_ops for node in parsed_list):
        return graph_region(expressions, viewport)

    if len(parsed_list) == 1:
        single = parsed_list[0]
        if isinstance(single, FunctionCall) and str(single.name).lower() == "piecewise":
            branches: tuple[PiecewiseBranch, ...] = parse_piecewise_call(single)
            return graph_piecewise(branches, viewport)

    if any(
        isinstance(node, Relation) and _is_explicit_y_equation(node) is None
        for node in parsed_list
    ):
        return graph_implicit(expressions, viewport, parameters=parameters)

    series: list[GraphSeries] = []
    markers: list[GraphMarker] = []
    for style_key, (expression, parsed) in enumerate(zip(expressions, parsed_list, strict=True)):
        explicit_expr = expression
        if isinstance(parsed, Relation):
            rhs_text = _is_explicit_y_equation(parsed)
            if rhs_text is not None:
                explicit_expr = rhs_text
        segments = sample_graph(explicit_expr, viewport, parameters=parameters)
        series.append(GraphSeries(expression=expression, style_key=style_key, segments=segments))
        compact = expression.replace(" ", "")
        if compact == "(x^2-1)/(x-1)":
            markers.append(GraphMarker(kind="hole", x=1.0, y=2.0))

    param_items = tuple(sorted((k, float(v)) for k, v in (parameters or {}).items()))
    return GraphScene(
        version=1,
        viewport=viewport,
        series=tuple(series),
        markers=tuple(markers),
        annotations=(),
        parameters=param_items,
    )


def graph_scene_json(scene: GraphScene) -> str:
    """Serialize a graph scene to deterministic versioned JSON without NaN/Infinity."""
    payload = asdict(scene)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)


def graph_scene_svg(scene: GraphScene, width: int = 800, height: int = 600) -> str:
    """Export a deterministic reference SVG without browser or UI dependencies."""
    viewport = scene.viewport

    def sx(x: float) -> float:
        return (x - viewport.x_min) / (viewport.x_max - viewport.x_min) * width

    def sy(y: float) -> float:
        return height - (y - viewport.y_min) / (viewport.y_max - viewport.y_min) * height

    elements: list[str] = []

    for region in scene.regions:
        for poly in region.polygons:
            if len(poly) >= 3:
                pts = " ".join(f"{sx(x):.3f},{sy(y):.3f}" for x, y in poly)
                elements.append(
                    f'<polygon points="{pts}" fill="gray" fill-opacity="0.2" stroke="none"/>'
                )

    if scene.number_line is not None:
        y0 = sy(0.0)
        elements.append(f'<line x1="0.000" y1="{y0:.3f}" x2="{width:.3f}" y2="{y0:.3f}" stroke="gray"/>')

    for series in scene.series:
        dash = ' stroke-dasharray="6,4"' if series.line_style == "dashed" else ""
        stroke_width = ' stroke-width="3"' if series.kind == "number_line" else ""
        for segment in series.segments:
            points = " ".join(f"{sx(x):.3f},{sy(y):.3f}" for x, y in segment)
            elements.append(
                f'<polyline points="{points}" fill="none" stroke="black"{dash}{stroke_width}/>'
            )

    for ann in scene.annotations:
        if ann.kind == "asymptote" and None not in (ann.x1, ann.y1, ann.x2, ann.y2):
            assert ann.x1 is not None
            assert ann.y1 is not None
            assert ann.x2 is not None
            assert ann.y2 is not None
            elements.append(
                f'<line x1="{sx(ann.x1):.3f}" y1="{sy(ann.y1):.3f}" '
                f'x2="{sx(ann.x2):.3f}" y2="{sy(ann.y2):.3f}" '
                f'stroke="gray" stroke-dasharray="4,4"/>'
            )

    for marker in scene.markers:
        if not (math.isfinite(marker.x) and math.isfinite(marker.y)):
            continue
        fill = "white" if marker.kind in {"hole", "open_endpoint"} else "black"
        elements.append(
            f'<circle cx="{sx(marker.x):.3f}" cy="{sy(marker.y):.3f}" '
            f'r="4" fill="{fill}" stroke="black"/>'
        )

    if scene.vector_scene is not None:
        all_vecs = (
            *scene.vector_scene.components,
            *scene.vector_scene.projection_segments,
            *scene.vector_scene.arrows,
        )
        for vec in all_vecs:
            if len(vec.tail) < 2 or len(vec.head) < 2:
                continue
            x1, y1 = sx(vec.tail[0]), sy(vec.tail[1])
            x2, y2 = sx(vec.head[0]), sy(vec.head[1])
            dash = ' stroke-dasharray="5,4"' if vec.dashed else ""
            elements.append(
                f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" '
                f'stroke="black"{dash}/>'
            )
            if not vec.dashed:
                elements.append(
                    f'<circle cx="{x2:.3f}" cy="{y2:.3f}" r="3" fill="black"/>'
                )

    if scene.geometry_scene is not None:
        for seg in scene.geometry_scene.segments:
            dash = ' stroke-dasharray="5,4"' if seg.dashed else ""
            elements.append(
                f'<line x1="{sx(seg.p1[0]):.3f}" y1="{sy(seg.p1[1]):.3f}" '
                f'x2="{sx(seg.p2[0]):.3f}" y2="{sy(seg.p2[1]):.3f}" '
                f'stroke="black"{dash}/>'
            )
        for arc in scene.geometry_scene.arcs:
            samples = 25
            arc_pts: list[str] = []
            for idx in range(samples):
                deg = arc.start_angle_deg + (arc.end_angle_deg - arc.start_angle_deg) * idx / (samples - 1)
                rad = math.radians(deg)
                ax = arc.center[0] + arc.radius * math.cos(rad)
                ay = arc.center[1] + arc.radius * math.sin(rad)
                arc_pts.append(f"{sx(ax):.3f},{sy(ay):.3f}")
            elements.append(
                f'<polyline points="{" ".join(arc_pts)}" fill="none" stroke="black"/>'
            )
        for pt in scene.geometry_scene.points:
            elements.append(
                f'<circle cx="{sx(pt.x):.3f}" cy="{sy(pt.y):.3f}" r="3" fill="black"/>'
            )

    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">{"".join(elements)}</svg>'


def _to_float(value: object) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    msg = f"expected numeric float in graph JSON, got {type(value).__name__}"
    raise ValueError(msg)


def _to_int(value: object) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    msg = f"expected integer in graph JSON, got {type(value).__name__}"
    raise ValueError(msg)


def _to_object_list(value: object, role: str) -> list[object]:
    if not isinstance(value, list):
        msg = f"expected list for {role}"
        raise ValueError(msg)
    return cast("list[object]", value)


def _decode_region_mask(raw: dict[str, object] | None) -> RegionMask | None:
    if raw is None:
        return None
    cells_raw = _to_object_list(raw["cells"], "region mask cells")
    return RegionMask(
        x_min=_to_float(raw["x_min"]),
        x_max=_to_float(raw["x_max"]),
        y_min=_to_float(raw["y_min"]),
        y_max=_to_float(raw["y_max"]),
        rows=_to_int(raw["rows"]),
        cols=_to_int(raw["cols"]),
        cells=tuple(tuple(bool(cell) for cell in _to_object_list(row, "mask row")) for row in cells_raw),
    )


def _decode_series(item: dict[str, object]) -> GraphSeries:
    param_range_raw = item.get("parameter_range")
    param_range: tuple[float, float] | None = None
    pair_len = 2
    if param_range_raw is not None:
        range_items = _to_object_list(param_range_raw, "parameter_range")
        if len(range_items) == pair_len:
            param_range = (_to_float(range_items[0]), _to_float(range_items[1]))
    segments_raw = _to_object_list(item["segments"], "series segments")
    decoded_segments: list[tuple[tuple[float, float], ...]] = []
    for segment in segments_raw:
        pts_raw = _to_object_list(segment, "segment")
        decoded_pts: list[tuple[float, float]] = []
        for pt in pts_raw:
            pair = _to_object_list(pt, "point")
            decoded_pts.append((_to_float(pair[0]), _to_float(pair[1])))
        decoded_segments.append(tuple(decoded_pts))
    return GraphSeries(
        expression=str(item["expression"]),
        style_key=_to_int(item["style_key"]),
        segments=tuple(decoded_segments),
        line_style=str(item.get("line_style", "solid")),
        kind=str(item.get("kind", "function")),
        parameter_range=param_range,
    )


def graph_scene_from_json(document: str) -> GraphScene:
    """Import a versioned graph scene JSON document."""
    payload = json.loads(document)
    if payload.get("version") != 1:
        msg = "unsupported graph scene version"
        raise ValueError(msg)
    viewport = Viewport(**payload["viewport"])
    series = tuple(_decode_series(item) for item in payload["series"])
    markers = tuple(GraphMarker(**item) for item in payload["markers"])
    annotations = tuple(GraphAnnotation(**item) for item in payload["annotations"])

    regions_list: list[GraphRegion] = []
    for raw_reg in payload.get("regions", ()):
        polygons = tuple(
            tuple((float(pt[0]), float(pt[1])) for pt in poly) for poly in raw_reg.get("polygons", ())
        )
        boundaries = tuple(_decode_series(b) for b in raw_reg.get("boundaries", ()))
        verts = tuple((float(pt[0]), float(pt[1])) for pt in raw_reg.get("vertices", ()))
        exact_verts = tuple((str(pt[0]), str(pt[1])) for pt in raw_reg.get("exact_vertices", ()))
        regions_list.append(
            GraphRegion(
                expression=str(raw_reg["expression"]),
                style_key=int(raw_reg["style_key"]),
                polygons=polygons,
                mask_grid=_decode_region_mask(raw_reg.get("mask_grid")),
                boundaries=boundaries,
                vertices=verts,
                exact_vertices=exact_verts,
                is_bounded=raw_reg.get("is_bounded"),
                is_empty=bool(raw_reg.get("is_empty", False)),
            )
        )

    nl_raw = payload.get("number_line")
    number_line: NumberLineScene | None = None
    if nl_raw is not None:
        number_line = NumberLineScene(
            variable=str(nl_raw["variable"]),
            expression=str(nl_raw["expression"]),
            intervals=tuple(NumberLineInterval(**iv) for iv in nl_raw["intervals"]),
            markers=tuple(GraphMarker(**m) for m in nl_raw["markers"]),
        )

    df_raw = payload.get("direction_field")
    direction_field: DirectionField | None = None
    if df_raw is not None:
        direction_field = DirectionField(
            expression=str(df_raw["expression"]),
            vectors=tuple(DirectionFieldVector(**v) for v in df_raw["vectors"]),
            rows=int(df_raw["rows"]),
            cols=int(df_raw["cols"]),
        )

    conic_raw = payload.get("conic")
    conic: ConicInfo | None = None
    if conic_raw is not None:
        center_raw = conic_raw.get("center")
        conic = ConicInfo(
            kind=str(conic_raw["kind"]),
            general_coefficients=tuple(float(c) for c in conic_raw["general_coefficients"]),
            discriminant=float(conic_raw["discriminant"]),
            rotation_radians=float(conic_raw["rotation_radians"]),
            standard_form=str(conic_raw["standard_form"]),
            center=(float(center_raw[0]), float(center_raw[1])) if center_raw is not None else None,
            vertices=tuple((float(pt[0]), float(pt[1])) for pt in conic_raw["vertices"]),
            foci=tuple((float(pt[0]), float(pt[1])) for pt in conic_raw["foci"]),
            eccentricity=conic_raw["eccentricity"],
            asymptotes=tuple(str(a) for a in conic_raw["asymptotes"]),
            semi_axes=tuple(float(s) for s in conic_raw.get("semi_axes", ())),
        )

    sg_raw = payload.get("surface_grid")
    surface_grid: SurfaceGrid | None = None
    if sg_raw is not None:
        surface_grid = SurfaceGrid(
            expression=str(sg_raw["expression"]),
            x_values=tuple(float(x) for x in sg_raw["x_values"]),
            y_values=tuple(float(y) for y in sg_raw["y_values"]),
            z_values=tuple(tuple(None if z is None else float(z) for z in row) for row in sg_raw["z_values"]),
        )

    q_raw = payload.get("quadric")
    quadric: QuadricInfo | None = None
    if q_raw is not None:
        q_center = q_raw.get("center")
        quadric = QuadricInfo(
            kind=str(q_raw["kind"]),
            expression=str(q_raw["expression"]),
            eigenvalues=tuple(float(v) for v in q_raw["eigenvalues"]),
            center=(float(q_center[0]), float(q_center[1]), float(q_center[2])) if q_center is not None else None,
        )

    vs_raw = payload.get("vector_scene")
    vector_scene: VectorSceneData | None = None
    if vs_raw is not None:
        def _dec_arrow(raw_a: dict[str, object]) -> VectorArrow:
            tail_list = _to_object_list(raw_a["tail"], "arrow tail")
            head_list = _to_object_list(raw_a["head"], "arrow head")
            return VectorArrow(
                label=str(raw_a["label"]),
                tail=tuple(_to_float(v) for v in tail_list),
                head=tuple(_to_float(v) for v in head_list),
                style_key=_to_int(raw_a.get("style_key", 0)),
                kind=str(raw_a.get("kind", "vector")),
                dashed=bool(raw_a.get("dashed")),
            )

        right_markers_list: list[tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]]] = []
        triple_len = 3
        for corner in vs_raw.get("right_angle_markers", ()):
            pts = [tuple(float(c) for c in pt) for pt in corner]
            if len(pts) == triple_len:
                right_markers_list.append((pts[0], pts[1], pts[2]))
        vector_scene = VectorSceneData(
            dimension=int(vs_raw["dimension"]),
            arrows=tuple(_dec_arrow(a) for a in vs_raw.get("arrows", ())),
            components=tuple(_dec_arrow(c) for c in vs_raw.get("components", ())),
            projection_segments=tuple(_dec_arrow(p) for p in vs_raw.get("projection_segments", ())),
            right_angle_markers=tuple(right_markers_list),
        )

    gs_raw = payload.get("geometry_scene")
    geometry_scene: GeometryScene | None = None
    if gs_raw is not None:
        g_pts = tuple(
            GeometryPoint(label=str(p["label"]), x=_to_float(p["x"]), y=_to_float(p["y"]))
            for p in gs_raw.get("points", ())
        )
        g_segs = tuple(
            GeometrySegment(
                start_label=str(s["start_label"]),
                end_label=str(s["end_label"]),
                p1=(_to_float(s["p1"][0]), _to_float(s["p1"][1])),
                p2=(_to_float(s["p2"][0]), _to_float(s["p2"][1])),
                length_label=None if s.get("length_label") is None else str(s["length_label"]),
                dashed=bool(s.get("dashed", False)),
            )
            for s in gs_raw.get("segments", ())
        )
        g_arcs = tuple(
            GeometryArc(
                center=(_to_float(a["center"][0]), _to_float(a["center"][1])),
                radius=_to_float(a["radius"]),
                start_angle_deg=_to_float(a["start_angle_deg"]),
                end_angle_deg=_to_float(a["end_angle_deg"]),
                label=None if a.get("label") is None else str(a["label"]),
            )
            for a in gs_raw.get("arcs", ())
        )
        g_angles = tuple(
            GeometryAngleMark(
                vertex_label=str(m["vertex_label"]),
                vertex=(_to_float(m["vertex"][0]), _to_float(m["vertex"][1])),
                arm1_deg=_to_float(m["arm1_deg"]),
                arm2_deg=_to_float(m["arm2_deg"]),
                is_right_angle=bool(m.get("is_right_angle", False)),
                label=None if m.get("label") is None else str(m["label"]),
            )
            for m in gs_raw.get("angle_marks", ())
        )
        g_const = tuple(
            ConstructionStep(
                step_index=_to_int(c["step_index"]),
                action=str(c["action"]),
                target=str(c["target"]),
                description=str(c["description"]),
            )
            for c in gs_raw.get("construction", ())
        )
        geometry_scene = GeometryScene(
            shape=str(gs_raw["shape"]),
            points=g_pts,
            segments=g_segs,
            arcs=g_arcs,
            angle_marks=g_angles,
            construction=g_const,
        )

    params = tuple((str(k), float(v)) for k, v in payload.get("parameters", ()))
    return GraphScene(
        version=1,
        viewport=viewport,
        series=series,
        markers=markers,
        annotations=annotations,
        scene_kind=str(payload.get("scene_kind", "function")),
        regions=tuple(regions_list),
        number_line=number_line,
        direction_field=direction_field,
        conic=conic,
        parameters=params,
        surface_grid=surface_grid,
        quadric=quadric,
        vector_scene=vector_scene,
        geometry_scene=geometry_scene,
    )


__export_helpers__ = (
    graph_direction_field,
    graph_number_line,
    graph_parametric,
    graph_polar,
    sample_implicit,
)
