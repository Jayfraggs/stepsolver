"""Drawable scene builders for 2D/3D vectors, projections, and coordinate geometry."""

from __future__ import annotations

import math
from collections.abc import Sequence

from stepsolver.graph_model import (
    GraphAnnotation,
    GraphMarker,
    GraphScene,
    GraphSeries,
    VectorArrow,
    VectorSceneData,
    Viewport,
)

_ZERO_TOL = 1e-12
_DIM_2 = 2
_DIM_3 = 3


def _auto_viewport(points: Sequence[Sequence[float]]) -> Viewport:
    xs = [pt[0] for pt in points if len(pt) >= _DIM_2] + [0.0]
    ys = [pt[1] for pt in points if len(pt) >= _DIM_2] + [0.0]
    pad_x = max(1.0, (max(xs) - min(xs)) * 0.2)
    pad_y = max(1.0, (max(ys) - min(ys)) * 0.2)
    return Viewport(
        x_min=min(xs) - pad_x,
        x_max=max(xs) + pad_x,
        y_min=min(ys) - pad_y,
        y_max=max(ys) + pad_y,
    )


def _to_float_tuple(coords: Sequence[float]) -> tuple[float, ...]:
    vals = tuple(float(c) for c in coords)
    if len(vals) not in {_DIM_2, _DIM_3}:
        msg = f"vector scene supports 2D and 3D coordinates, got {len(vals)}D"
        raise ValueError(msg)
    return vals


def graph_vectors(
    vectors: Sequence[Sequence[float]],
    viewport: Viewport | None = None,
    *,
    tails: Sequence[Sequence[float]] | None = None,
    labels: Sequence[str] | None = None,
    show_components: bool = False,
) -> GraphScene:
    """Build a drawable GraphScene showing 2D or 3D vectors and optional component guides."""
    if not vectors:
        msg = "graph_vectors requires at least one vector"
        raise ValueError(msg)
    dim = len(vectors[0])
    if dim not in {_DIM_2, _DIM_3}:
        msg = f"vectors must be 2D or 3D, got {dim}D"
        raise ValueError(msg)

    arrows: list[VectorArrow] = []
    comp_guides: list[VectorArrow] = []
    markers: list[GraphMarker] = [GraphMarker(kind="origin", x=0.0, y=0.0)]
    all_pts: list[tuple[float, ...]] = [(0.0,) * dim]

    for idx, vec in enumerate(vectors):
        v = _to_float_tuple(vec)
        if len(v) != dim:
            msg = "all vectors in a scene must share the same dimension"
            raise ValueError(msg)
        tail = (
            _to_float_tuple(tails[idx])
            if tails is not None and idx < len(tails)
            else (0.0,) * dim
        )
        if len(tail) != dim:
            msg = "tail dimension must match vector dimension"
            raise ValueError(msg)
        head = tuple(t + c for t, c in zip(tail, v, strict=True))
        label = labels[idx] if labels is not None and idx < len(labels) else f"v{idx + 1}"
        arrows.append(
            VectorArrow(label=label, tail=tail, head=head, style_key=idx, kind="vector", dashed=False)
        )
        all_pts.extend((tail, head))
        markers.append(GraphMarker(kind="vector_head", x=head[0], y=head[1], analysis_ref=label))
        if show_components:
            corner_x = (head[0], tail[1]) if dim == _DIM_2 else (head[0], tail[1], tail[2])
            comp_guides.append(
                VectorArrow(
                    label=f"{label}_x",
                    tail=tail,
                    head=corner_x,
                    style_key=idx,
                    kind="component_x",
                    dashed=True,
                )
            )
            if dim == _DIM_2:
                comp_guides.append(
                    VectorArrow(
                        label=f"{label}_y",
                        tail=corner_x,
                        head=head,
                        style_key=idx,
                        kind="component_y",
                        dashed=True,
                    )
                )
            else:
                corner_xy = (head[0], head[1], tail[2])
                comp_guides.append(
                    VectorArrow(
                        label=f"{label}_y",
                        tail=corner_x,
                        head=corner_xy,
                        style_key=idx,
                        kind="component_y",
                        dashed=True,
                    )
                )
                comp_guides.append(
                    VectorArrow(
                        label=f"{label}_z",
                        tail=corner_xy,
                        head=head,
                        style_key=idx,
                        kind="component_z",
                        dashed=True,
                    )
                )

    vp = viewport if viewport is not None else _auto_viewport(all_pts)
    return GraphScene(
        version=1,
        viewport=vp,
        series=(),
        markers=tuple(markers),
        annotations=(),
        scene_kind="vectors",
        vector_scene=VectorSceneData(
            dimension=dim,
            arrows=tuple(arrows),
            components=tuple(comp_guides),
        ),
    )


def graph_vector_projection(
    u_in: Sequence[float],
    v_in: Sequence[float],
    viewport: Viewport | None = None,
) -> GraphScene:
    """Build a drawable GraphScene illustrating u, v, proj_v(u), and rejection u_perp."""
    u = _to_float_tuple(u_in)
    v = _to_float_tuple(v_in)
    if len(u) != len(v):
        msg = "projection scene requires u and v to share the same dimension"
        raise ValueError(msg)
    v_sq = sum(c * c for c in v)
    if v_sq <= _ZERO_TOL:
        msg = "cannot build projection scene onto the zero vector"
        raise ValueError(msg)
    dim = len(u)
    scale = sum(a * b for a, b in zip(u, v, strict=True)) / v_sq
    proj = tuple(scale * c for c in v)
    origin = (0.0,) * dim

    # Build right-angle corner triple (P - e_v, P, P + e_perp) when nondegenerate
    markers_rt: tuple[tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]], ...] = ()
    rej = tuple(a - p for a, p in zip(u, proj, strict=True))
    rej_norm = math.sqrt(sum(r * r for r in rej))
    proj_norm = math.sqrt(sum(p * p for p in proj))
    if rej_norm > 1e-9 and proj_norm > 1e-9:
        step = min(rej_norm, proj_norm) * 0.2
        e_p = tuple((p / proj_norm) * step for p in proj)
        e_r = tuple((r / rej_norm) * step for r in rej)
        p_minus = tuple(p - ep for p, ep in zip(proj, e_p, strict=True))
        p_corner = tuple(p - ep + er for p, ep, er in zip(proj, e_p, e_r, strict=True))
        markers_rt = ((p_minus, proj, p_corner),)

    arrows = (
        VectorArrow(label="u", tail=origin, head=u, style_key=0, kind="vector"),
        VectorArrow(label="v", tail=origin, head=v, style_key=1, kind="vector"),
        VectorArrow(label="proj_v(u)", tail=origin, head=proj, style_key=2, kind="projection"),
        VectorArrow(label="rej_v(u)", tail=proj, head=u, style_key=3, kind="rejection"),
    )
    guides = (
        VectorArrow(label="drop", tail=u, head=proj, style_key=3, kind="rejection", dashed=True),
    )
    vp = viewport if viewport is not None else _auto_viewport([origin, u, v, proj])
    return GraphScene(
        version=1,
        viewport=vp,
        series=(),
        markers=(
            GraphMarker(kind="origin", x=0.0, y=0.0),
            GraphMarker(kind="vector_head", x=u[0], y=u[1], analysis_ref="u"),
            GraphMarker(kind="vector_head", x=v[0], y=v[1], analysis_ref="v"),
            GraphMarker(kind="projection_foot", x=proj[0], y=proj[1], analysis_ref="proj_v(u)"),
        ),
        annotations=(
            GraphAnnotation(kind="label", x1=u[0], y1=u[1], label="u"),
            GraphAnnotation(kind="label", x1=v[0], y1=v[1], label="v"),
            GraphAnnotation(kind="label", x1=proj[0], y1=proj[1], label="proj"),
        ),
        scene_kind="vectors",
        vector_scene=VectorSceneData(
            dimension=dim,
            arrows=arrows,
            projection_segments=guides,
            right_angle_markers=markers_rt,
        ),
    )


def graph_coordinate_geometry(
    *,
    points: Sequence[tuple[float, float]] = (),
    lines: Sequence[tuple[tuple[float, float], tuple[float, float]]] = (),
    circles: Sequence[tuple[tuple[float, float], float]] = (),
    segments: Sequence[tuple[tuple[float, float], tuple[float, float]]] = (),
    viewport: Viewport | None = None,
) -> GraphScene:
    """Build a drawable 2D GraphScene for lines, circles, polygons, and intersection points."""
    bounds_pts: list[tuple[float, float]] = list(points)
    for c, r in circles:
        bounds_pts.extend([(c[0] - r, c[1] - r), (c[0] + r, c[1] + r)])
    for p1, p2 in (*lines, *segments):
        bounds_pts.extend([p1, p2])
    vp = viewport if viewport is not None else _auto_viewport(bounds_pts)

    series_list: list[GraphSeries] = []
    style = 0
    for idx, (c, r) in enumerate(circles):
        if r >= 0:
            n_pts = 97
            pts = tuple(
                (
                    c[0] + r * math.cos(2.0 * math.pi * k / (n_pts - 1)),
                    c[1] + r * math.sin(2.0 * math.pi * k / (n_pts - 1)),
                )
                for k in range(n_pts)
            )
            series_list.append(
                GraphSeries(
                    expression=f"circle_{idx}",
                    style_key=style,
                    segments=(pts,),
                    kind="circle",
                )
            )
            style += 1

    for idx, (p1, p2) in enumerate(lines):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        norm = math.hypot(dx, dy)
        if norm > _ZERO_TOL:
            span = max(vp.x_max - vp.x_min, vp.y_max - vp.y_min) * 2.0
            ux, uy = dx / norm, dy / norm
            q1 = (p1[0] - span * ux, p1[1] - span * uy)
            q2 = (p1[0] + span * ux, p1[1] + span * uy)
            series_list.append(
                GraphSeries(
                    expression=f"line_{idx}",
                    style_key=style,
                    segments=((q1, q2),),
                    kind="line",
                )
            )
            style += 1

    for idx, (p1, p2) in enumerate(segments):
        series_list.append(
            GraphSeries(
                expression=f"segment_{idx}",
                style_key=style,
                segments=((p1, p2),),
                kind="segment",
            )
        )
        style += 1

    markers = tuple(GraphMarker(kind="point", x=pt[0], y=pt[1]) for pt in points)
    return GraphScene(
        version=1,
        viewport=vp,
        series=tuple(series_list),
        markers=markers,
        annotations=(),
        scene_kind="coordinate_geometry",
    )
