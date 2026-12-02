"""Tests for W06 /api/preview endpoint, browser preview JSON boundary, and served UI shell."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from stepsolver.browser import preview_mathjson_json
from stepsolver.web import PreviewResponse, create_app

_HTTP_OK = 200
_HTTP_UNPROCESSABLE_ENTITY = 422


def test_api_preview_evaluates_arithmetic_and_equations_without_steps() -> None:
    """POST /api/preview returns PreviewResponse payload matching preview.schema.json."""
    with TestClient(create_app()) as client:
        arith = client.post(
            "/api/preview",
            json={
                "latex": r"12+7\cdot3",
                "math_json": ["Add", 12, ["Multiply", 7, 3]],
            },
        )
        eq = client.post(
            "/api/preview",
            json={
                "latex": "2x+3=11",
                "math_json": ["Equal", ["Add", ["Multiply", 2, "x"], 3], 11],
            },
        )
    assert arith.status_code == _HTTP_OK
    arith_payload = PreviewResponse.model_validate_json(arith.text)
    assert arith_payload.schema_version == 1
    assert arith_payload.status == "exact"
    assert arith_payload.result_latex == "33"

    assert eq.status_code == _HTTP_OK
    eq_payload = PreviewResponse.model_validate_json(eq.text)
    assert eq_payload.status == "exact"
    assert eq_payload.result_latex == "x = 4"


def test_api_preview_rejects_malformed_query_with_422() -> None:
    """Malformed MathJSON queries should return HTTP 422 rather than a 500 traceback."""
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/preview",
            json={"latex": r"\lim_{x\to x}", "math_json": ["Limit", "x", "x"]},
        )
    assert response.status_code == _HTTP_UNPROCESSABLE_ENTITY
    assert "Traceback" not in response.text


def test_browser_preview_mathjson_json_boundary() -> None:
    """The Pyodide preview boundary should return exact results and safe errors."""
    ok_raw = preview_mathjson_json(json.dumps(["Add", 12, ["Multiply", 7, 3]]))
    ok_payload = PreviewResponse.model_validate_json(ok_raw)
    assert ok_payload.status == "exact"
    assert ok_payload.result_latex == "33"

    err_raw = preview_mathjson_json(json.dumps(["Limit", "x", "x"]))
    assert "Traceback" not in err_raw
    assert json.loads(err_raw) == {
        "error": "limit approach must be a MathJSON function expression"
    }


def test_web_shell_serves_live_preview_card_and_controller() -> None:
    """The web shell, CSS, runtime, and bundle should include W06 live preview hooks."""
    with TestClient(create_app()) as client:
        homepage = client.get("/")
        stylesheet = client.get("/static/style.css")
        script = client.get("/static/app.js")
        runtime = client.get("/static/runtime.mjs")
        keypad_bundle = client.get("/static/keypad.mjs")
    assert 'id="live-preview-card"' in homepage.text
    assert 'id="live-preview-alt-toggle"' in homepage.text
    assert 'id="live-preview-retry"' in homepage.text
    assert ".live-preview-card" in stylesheet.text
    assert 'fetch("./api/preview"' in runtime.text
    assert "PreviewController" in script.text
    assert "PreviewController" in keypad_bundle.text
    assert "PreviewLruCache" in keypad_bundle.text
