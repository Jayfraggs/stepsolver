"""Tests for W09 Web accessibility controls, LTR math isolation, contrast, and spoken math."""

from __future__ import annotations

from fastapi.testclient import TestClient

from stepsolver.web import create_app


def test_web_shell_serves_w09_a11y_and_locale_surface() -> None:
    """Served HTML, CSS, app.js, and keypad.mjs wire W09 accessibility & locale controls."""
    with TestClient(create_app()) as client:
        html = client.get("/").text
        css = client.get("/static/style.css").text
        script = client.get("/static/app.js").text
        keypad_bundle = client.get("/static/keypad.mjs").text

    assert 'id="locale-select"' in html
    assert 'id="handedness-select"' in html
    assert 'id="reduced-motion-toggle"' in html
    assert 'id="haptics-toggle"' in html
    assert 'id="editor-rows" class="math-editor-rows math-ltr" dir="ltr"' in html
    assert 'id="math-keypad" class="math-toolbar math-keypad math-ltr" dir="ltr"' in html

    assert 'data-reduced-motion="true"' in css
    assert 'data-handedness="left"' in css
    assert 'data-handedness="right"' in css
    assert "--accent-button: #c91f32;" in css

    assert "applyA11yPreferences" in script
    assert "getMathFieldSpokenText" in script
    assert "latexToSpokenText" in script

    assert "formatKeyAccessibilityLabel" in keypad_bundle
    assert "meetsWcagAA" in keypad_bundle
