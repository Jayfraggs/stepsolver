"""Deterministic GeometryScene builders with ordered construction steps for diagrams and animation."""

from __future__ import annotations

import math
from collections.abc import Sequence

from stepsolver.graph_model import (
    ConstructionStep,
    GeometryAngleMark,
    GeometryArc,
    GeometryPoint,
    GeometryScene,
    GeometrySegment,
    GraphAnnotation,
    GraphMarker,
    GraphScene,
    Viewport,
)

_RIGHT_TOL = 1e-7
_MIN_POLY_SIDES = 3


def _fit_viewport(pts: Sequence[tuple[float, float]]) -> Viewport:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    span_x = max(1.0, max(xs) - min(xs))
    span_y = max(1.0, max(ys) - min(ys))
    pad_x = span_x * 0.2
    pad_y = span_y * 0.2
    return Viewport(
        x_min=min(xs) - pad_x,
        x_max=max(xs) + pad_x,
        y_min=min(ys) - pad_y,
        y_max=max(ys) + pad_y,
    )


def _deg(dx: float, dy: float) -> float:
    return math.degrees(math.atan2(dy, dx)) % 360.0


def _interior_deg(
    vertex: tuple[float, float],
    p_other1: tuple[float, float],
    p_other2: tuple[float, float],
) -> tuple[float, float, float]:
    ux, uy = p_other1[0] - vertex[0], p_other1[1] - vertex[1]
    vx, vy = p_other2[0] - vertex[0], p_other2[1] - vertex[1]
    nu = math.hypot(ux, uy)
    nv = math.hypot(vx, vy)
    cos_val = max(-1.0, min(1.0, (ux * vx + uy * vy) / (nu * nv)))
    return _deg(ux, uy), _deg(vx, vy), math.degrees(math.acos(cos_val))


def construct_triangle_sss_scene(
    a: float,
    b: float,
    c: float,
    *,
    labels: tuple[str, str, str] = ("A", "B", "C"),
    viewport: Viewport | None = None,
) -> GraphScene:
    """Construct a triangle deterministically from side lengths (a=BC, b=AC, c=AB)."""
    fa, fb, fc = float(a), float(b), float(c)
    if fa <= 0 or fb <= 0 or fc <= 0 or fa + fb <= fc or fa + fc <= fb or fb + fc <= fa:
        msg = "triangle sides must be positive and satisfy the triangle inequality"
        raise ValueError(msg)

    la, lb, lc = labels
    ax, ay = 0.0, 0.0
    bx, by = fc, 0.0
    cx = (fb * fb + fc * fc - fa * fa) / (2.0 * fc)
    cy = math.sqrt(max(0.0, fb * fb - cx * cx))

    pa, pb, pc = (ax, ay), (bx, by), (cx, cy)
    points = (
        GeometryPoint(label=la, x=ax, y=ay),
        GeometryPoint(label=lb, x=bx, y=by),
        GeometryPoint(label=lc, x=cx, y=cy),
    )
    segments = (
        GeometrySegment(start_label=la, end_label=lb, p1=pa, p2=pb, length_label=f"{fc:.4g}"),
        GeometrySegment(start_label=lb, end_label=lc, p1=pb, p2=pc, length_label=f"{fa:.4g}"),
        GeometrySegment(start_label=lc, end_label=la, p1=pc, p2=pa, length_label=f"{fb:.4g}"),
    )

    angle_marks: list[GeometryAngleMark] = []
    for v_lbl, v_pt, o1, o2 in (
        (la, pa, pb, pc),
        (lb, pb, pa, pc),
        (lc, pc, pa, pb),
    ):
        a1, a2, span = _interior_deg(v_pt, o1, o2)
        angle_marks.append(
            GeometryAngleMark(
                vertex_label=v_lbl,
                vertex=v_pt,
                arm1_deg=a1,
                arm2_deg=a2,
                is_right_angle=abs(span - 90.0) < 1e-6,
                label=f"{span:.4g} deg",
            )
        )

    construction = (
        ConstructionStep(
            step_index=1,
            action="place_point",
            target=la,
            description=f"Place {la} at the origin (0, 0).",
        ),
        ConstructionStep(
            step_index=2,
            action="draw_segment",
            target=f"{la}{lb}",
            description=f"Draw base {la}{lb} of length {fc:.4g} placing {lb} at ({bx:.4g}, 0).",
        ),
        ConstructionStep(
            step_index=3,
            action="draw_arc",
            target=lc,
            description=f"Locate {lc} by Law of Cosines at distance {fb:.4g} from {la} and {fa:.4g} from {lb}.",
        ),
        ConstructionStep(
            step_index=4,
            action="draw_segment",
            target=f"{lb}{lc}",
            description=f"Connect {lb} to {lc} with side length {fa:.4g}.",
        ),
        ConstructionStep(
            step_index=5,
            action="draw_segment",
            target=f"{lc}{la}",
            description=f"Connect {lc} to {la} with side length {fb:.4g}.",
        ),
    )

    geo = GeometryScene(
        shape="triangle",
        points=points,
        segments=segments,
        arcs=(),
        angle_marks=tuple(angle_marks),
        construction=construction,
    )
    vp = viewport if viewport is not None else _fit_viewport([pa, pb, pc])
    markers = tuple(GraphMarker(kind="vertex", x=p.x, y=p.y, analysis_ref=p.label) for p in points)
    annotations = tuple(
        GraphAnnotation(kind="label", x1=p.x, y1=p.y, label=p.label) for p in points
    )
    return GraphScene(
        version=1,
        viewport=vp,
        series=(),
        markers=markers,
        annotations=annotations,
        scene_kind="geometry",
        geometry_scene=geo,
    )


def construct_rectangle_scene(
    width: float,
    height: float,
    *,
    viewport: Viewport | None = None,
) -> GraphScene:
    """Construct a rectangle of width x height with right-angle markers and ordered steps."""
    fw, fh = float(width), float(height)
    if fw <= 0 or fh <= 0:
        msg = "rectangle width and height must be positive"
        raise ValueError(msg)
    pts_xy = [(0.0, 0.0), (fw, 0.0), (fw, fh), (0.0, fh)]
    labels = ("A", "B", "C", "D")
    pts = tuple(GeometryPoint(label=l, x=p[0], y=p[1]) for l, p in zip(labels, pts_xy, strict=True))
    segs = (
        GeometrySegment(start_label="A", end_label="B", p1=pts_xy[0], p2=pts_xy[1], length_label=f"{fw:.4g}"),
        GeometrySegment(start_label="B", end_label="C", p1=pts_xy[1], p2=pts_xy[2], length_label=f"{fh:.4g}"),
        GeometrySegment(start_label="C", end_label="D", p1=pts_xy[2], p2=pts_xy[3], length_label=f"{fw:.4g}"),
        GeometrySegment(start_label="D", end_label="A", p1=pts_xy[3], p2=pts_xy[0], length_label=f"{fh:.4g}"),
    )
    angles = tuple(
        GeometryAngleMark(
            vertex_label=labels[i],
            vertex=pts_xy[i],
            arm1_deg=(i * 90.0) % 360.0,
            arm2_deg=((i + 1) * 90.0) % 360.0,
            is_right_angle=True,
            label="90 deg",
        )
        for i in range(4)
    )
    steps = tuple(
        ConstructionStep(
            step_index=i + 1,
            action="draw_segment",
            target=f"{segs[i].start_label}{segs[i].end_label}",
            description=f"Draw side {segs[i].start_label}{segs[i].end_label} of length {segs[i].length_label}.",
        )
        for i in range(4)
    )
    geo = GeometryScene(
        shape="rectangle",
        points=pts,
        segments=segs,
        angle_marks=angles,
        construction=steps,
    )
    vp = viewport if viewport is not None else _fit_viewport(pts_xy)
    return GraphScene(
        version=1,
        viewport=vp,
        series=(),
        markers=tuple(GraphMarker(kind="vertex", x=p.x, y=p.y, analysis_ref=p.label) for p in pts),
        annotations=(),
        scene_kind="geometry",
        geometry_scene=geo,
    )


def construct_circle_scene(
    radius: float,
    *,
    central_angle_deg: float | None = None,
    viewport: Viewport | None = None,
) -> GraphScene:
    """Construct a circle diagram with center, radius, and optional sector/chord."""
    r = float(radius)
    if r <= 0:
        msg = "circle radius must be positive"
        raise ValueError(msg)
    pts: list[GeometryPoint] = [GeometryPoint(label="O", x=0.0, y=0.0), GeometryPoint(label="A", x=r, y=0.0)]
    segs: list[GeometrySegment] = [
        GeometrySegment(start_label="O", end_label="A", p1=(0.0, 0.0), p2=(r, 0.0), length_label=f"{r:.4g}")
    ]
    arcs: list[GeometryArc] = [
        GeometryArc(center=(0.0, 0.0), radius=r, start_angle_deg=0.0, end_angle_deg=360.0, label=f"r={r:.4g}")
    ]
    angle_marks: list[GeometryAngleMark] = []
    steps: list[ConstructionStep] = [
        ConstructionStep(step_index=1, action="place_point", target="O", description="Place circle center O at (0, 0)."),
        ConstructionStep(step_index=2, action="draw_arc", target="circle", description=f"Draw circle centered at O with radius {r:.4g}."),
    ]
    if central_angle_deg is not None:
        deg = float(central_angle_deg)
        if not 0.0 < deg <= 360.0:
            msg = "central angle must satisfy 0 < deg <= 360"
            raise ValueError(msg)
        bx, by = r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))
        pts.append(GeometryPoint(label="B", x=bx, y=by))
        segs.append(GeometrySegment(start_label="O", end_label="B", p1=(0.0, 0.0), p2=(bx, by), length_label=f"{r:.4g}"))
        chord_len = 2.0 * r * math.sin(math.radians(deg) / 2.0)
        segs.append(GeometrySegment(start_label="A", end_label="B", p1=(r, 0.0), p2=(bx, by), length_label=f"{chord_len:.4g}", dashed=True))
        arcs.append(GeometryArc(center=(0.0, 0.0), radius=r, start_angle_deg=0.0, end_angle_deg=deg, label="arc AB"))
        angle_marks.append(
            GeometryAngleMark(
                vertex_label="O",
                vertex=(0.0, 0.0),
                arm1_deg=0.0,
                arm2_deg=deg,
                is_right_angle=abs(deg - 90.0) < 1e-6,
                label=f"{deg:.4g} deg",
            )
        )
        steps.append(
            ConstructionStep(
                step_index=3,
                action="mark_angle",
                target="AOB",
                description=f"Draw central angle AOB = {deg:.4g} deg and chord AB.",
            )
        )

    geo = GeometryScene(
        shape="circle",
        points=tuple(pts),
        segments=tuple(segs),
        arcs=tuple(arcs),
        angle_marks=tuple(angle_marks),
        construction=tuple(steps),
    )
    vp = viewport if viewport is not None else _fit_viewport([(-r, -r), (r, r)])
    return GraphScene(
        version=1,
        viewport=vp,
        series=(),
        markers=tuple(GraphMarker(kind="vertex", x=p.x, y=p.y, analysis_ref=p.label) for p in pts),
        annotations=(),
        scene_kind="geometry",
        geometry_scene=geo,
    )


def construct_regular_polygon_scene(
    n_sides: int,
    side: float,
    *,
    viewport: Viewport | None = None,
) -> GraphScene:
    """Construct a regular n-gon centered at the origin from side length s."""
    if n_sides < _MIN_POLY_SIDES or float(side) <= 0:
        msg = "regular polygon requires n_sides >= 3 and positive side length"
        raise ValueError(msg)
    s = float(side)
    radius = s / (2.0 * math.sin(math.pi / n_sides))
    verts = [
        (radius * math.cos(2.0 * math.pi * k / n_sides), radius * math.sin(2.0 * math.pi * k / n_sides))
        for k in range(n_sides)
    ]
    labels = tuple(f"V{k + 1}" for k in range(n_sides))
    pts = tuple(GeometryPoint(label=l, x=p[0], y=p[1]) for l, p in zip(labels, verts, strict=True))
    segs = tuple(
        GeometrySegment(
            start_label=labels[i],
            end_label=labels[(i + 1) % n_sides],
            p1=verts[i],
            p2=verts[(i + 1) % n_sides],
            length_label=f"{s:.4g}",
        )
        for i in range(n_sides)
    )
    steps = tuple(
        ConstructionStep(
            step_index=i + 1,
            action="draw_segment",
            target=f"{segs[i].start_label}{segs[i].end_label}",
            description=f"Draw side {i + 1} of length {s:.4g}.",
        )
        for i in range(n_sides)
    )
    geo = GeometryScene(shape="regular_polygon", points=pts, segments=segs, construction=steps)
    vp = viewport if viewport is not None else _fit_viewport(verts)
    return GraphScene(
        version=1,
        viewport=vp,
        series=(),
        markers=tuple(GraphMarker(kind="vertex", x=p.x, y=p.y, analysis_ref=p.label) for p in pts),
        annotations=(),
        scene_kind="geometry",
        geometry_scene=geo,
    )
