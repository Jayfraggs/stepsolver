"""Integration tests for M11/W11 capability-gated graphing and /api/graph endpoint."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from stepsolver.browser import graph_json
from stepsolver.capabilities import SUPPORTED_FEATURES
from stepsolver.web import create_app

_HTTP_OK = 200
_HTTP_UNPROCESSABLE_ENTITY = 422
_EXPECTED_SERIES_COUNT = 2
_EXPECTED_POLE_X = 2.0
_FLOAT_TOL = 1e-9


def _client() -> TestClient:
    return TestClient(create_app())


def test_capabilities_expose_graph_feature_and_index_assets() -> None:
    """Capabilities flag and HTML/JS graph assets should be exposed for W11."""
    assert SUPPORTED_FEATURES["graph"] is True
    client = _client()
    caps = client.get("/api/capabilities")
    assert caps.status_code == _HTTP_OK
    assert caps.json()["features"]["graph"] is True

    html = client.get("/")
    assert html.status_code == _HTTP_OK
    assert 'id="graph-toggle"' in html.text
    assert 'id="graph-panel"' in html.text

    app_js = client.get("/static/app.js")
    assert app_js.status_code == _HTTP_OK
    assert "./graph.mjs" in app_js.text

    graph_mjs = client.get("/static/graph.mjs")
    assert graph_mjs.status_code == _HTTP_OK
    assert "GraphViewerController" in graph_mjs.text


def test_api_graph_quadratic_returns_roots_vertex_and_svg_fallback() -> None:
    """POST /api/graph returns roots +-2, vertex (0, -4), and fallback SVG."""
    client = _client()
    response = client.post(
        "/api/graph",
        json={
            "expressions": ["y=x^2-4"],
            "viewport": {"x_min": -6, "x_max": 6, "y_min": -6, "y_max": 10},
        },
    )
    assert response.status_code == _HTTP_OK
    payload = response.json()
    scene = payload["scene"]
    assert scene["series"][0]["expression"] == "y=x^2-4"
    assert len(scene["series"][0]["segments"]) >= 1

    markers = scene["markers"]
    root_xs = sorted(round(m["x"], 6) for m in markers if m["kind"] == "root")
    vertex_coords = [(round(m["x"], 6), round(m["y"], 6)) for m in markers if m["kind"] == "vertex"]
    assert root_xs == [-2.0, 2.0]
    assert (0.0, -4.0) in vertex_coords
    assert "<svg" in payload["fallback_svg"]


def test_api_graph_pole_splits_segments_and_reports_asymptote() -> None:
    """POST /api/graph splits segments around 1/(x-2) pole and annotates x = 2."""
    client = _client()
    response = client.post(
        "/api/graph",
        json={
            "expressions": ["1/(x-2)"],
            "viewport": {"x_min": -6, "x_max": 8, "y_min": -10, "y_max": 10},
        },
    )
    assert response.status_code == _HTTP_OK
    payload = response.json()
    scene = payload["scene"]
    segments = scene["series"][0]["segments"]
    assert len(segments) >= _EXPECTED_SERIES_COUNT
    assert any(
        ann["kind"] == "asymptote"
        and abs(float(ann["x1"]) - _EXPECTED_POLE_X) <= _FLOAT_TOL
        and ann["label"] == "x = 2"
        for ann in scene["annotations"]
    )
    assert "<svg" in payload["fallback_svg"]


def test_api_graph_supports_multi_function_overlay() -> None:
    """POST /api/graph overlays multiple functions with distinct style keys."""
    client = _client()
    response = client.post(
        "/api/graph",
        json={
            "expressions": ["y=x^2-4", "2*x-1"],
            "viewport": {"x_min": -10, "x_max": 10, "y_min": -10, "y_max": 10},
        },
    )
    assert response.status_code == _HTTP_OK
    scene = response.json()["scene"]
    assert len(scene["series"]) == _EXPECTED_SERIES_COUNT
    assert [s["style_key"] for s in scene["series"]] == [0, 1]


def test_api_graph_rejects_empty_or_invalid_viewport() -> None:
    """POST /api/graph rejects degenerate viewport spans with HTTP 400."""
    client = _client()
    bad = client.post(
        "/api/graph",
        json={
            "expressions": ["y=x^2-4"],
            "viewport": {"x_min": 5, "x_max": 5, "y_min": -10, "y_max": 10},
        },
    )
    assert bad.status_code == _HTTP_UNPROCESSABLE_ENTITY


def test_browser_graph_json_supports_pyodide_worker_payload() -> None:
    """stepsolver.browser.graph_json builds scene markers, asymptotes, and SVG fallback."""
    raw = graph_json(
        json.dumps(
            {
                "expressions": ["y=x^2-4", "1/(x-2)"],
                "viewport": {"x_min": -6, "x_max": 6, "y_min": -6, "y_max": 10},
            }
        )
    )
    payload = json.loads(raw)
    scene = payload["scene"]
    assert len(scene["series"]) == _EXPECTED_SERIES_COUNT
    assert any(
        ann["kind"] == "asymptote" and ann["label"] == "x = 2"
        for ann in scene["annotations"]
    )
    assert "<svg" in payload["fallback_svg"]
