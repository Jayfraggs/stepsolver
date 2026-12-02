"""Tests for web capabilities endpoint, browser JSON helper, and schema parity."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from stepsolver.browser import capabilities_json
from stepsolver.capabilities import SUPPORTED_FEATURES, capabilities
from stepsolver.web import CapabilitiesResponse, create_app

_HTTP_OK = 200
_SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "frontend"
    / "contracts"
    / "schemas"
    / "capabilities.schema.json"
)


def test_capabilities_match_frontend_schema_keys() -> None:
    """Every canonical FeatureId from capabilities.schema.json must appear in SUPPORTED_FEATURES."""
    schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    schema_features = set(schema["properties"]["features"]["properties"].keys())
    assert set(SUPPORTED_FEATURES.keys()) == schema_features
    assert "trig_reciprocal" in SUPPORTED_FEATURES


def test_web_capabilities_endpoint_and_browser_json() -> None:
    """GET /api/capabilities and browser.capabilities_json() return identical validated payloads."""
    with TestClient(create_app()) as client:
        response = client.get("/api/capabilities")
    assert response.status_code == _HTTP_OK
    parsed = CapabilitiesResponse.model_validate_json(response.text)
    browser_parsed = CapabilitiesResponse.model_validate_json(capabilities_json())
    direct = CapabilitiesResponse.model_validate(capabilities().as_dict())
    assert parsed == browser_parsed == direct
    assert parsed.limits.max_rows >= 1
    assert parsed.features["arith"] is True
    assert parsed.features["trig_reciprocal"] is False
