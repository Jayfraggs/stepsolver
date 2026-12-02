"""Tests for W08 perf telemetry, soft limit pre-checks, visibility abort, and offline queue."""

from __future__ import annotations

from fastapi.testclient import TestClient

from stepsolver.web import create_app


def test_web_shell_serves_w08_perf_and_offline_resilience_hooks() -> None:
    """Served app.js and keypad.mjs wire limits, visibilitychange, backoff, and offline queue."""
    with TestClient(create_app()) as client:
        script = client.get("/static/app.js").text
        keypad_bundle = client.get("/static/keypad.mjs").text

    assert "checkSoftLimits" in script
    assert "OfflineSolveQueue" in script
    assert "withRetryBackoff" in script
    assert 'addEventListener("visibilitychange"' in script
    assert "previewController.setLimits" in script

    assert "PERFORMANCE_BUDGETS" in keypad_bundle
    assert "OfflineSolveQueue" in keypad_bundle
    assert "checkSoftLimits" in keypad_bundle
