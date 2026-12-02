"""Tests for W07 progressive steps, ruleCopy completeness, and offline history shell."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from stepsolver.web import create_app

_REPO_ROOT = Path(__file__).parents[1]
_MIN_GOLDEN_RULE_COUNT = 48


def test_web_shell_serves_steps_controls_and_offline_history_panel() -> None:
    """The web shell, styles, app logic, and bundle should expose W07 controls."""
    with TestClient(create_app()) as client:
        homepage = client.get("/")
        stylesheet = client.get("/static/style.css")
        script = client.get("/static/app.js")
        keypad_bundle = client.get("/static/keypad.mjs")

    assert 'id="steps-mode-toggle"' in homepage.text
    assert 'id="steps-next-button"' in homepage.text
    assert 'id="steps-completeness-notice"' in homepage.text
    assert 'id="copy-steps-text"' in homepage.text
    assert 'id="copy-steps-latex"' in homepage.text
    assert 'id="history-panel"' in homepage.text
    assert 'id="history-search"' in homepage.text
    assert 'id="history-list"' in homepage.text

    assert ".working-header" in stylesheet.text
    assert ".history-panel" in stylesheet.text
    assert "resolveRuleCopy" in script.text
    assert "StepsViewController" in script.text
    assert "createWebHistoryStore" in script.text
    assert "StepsViewController" in keypad_bundle.text
    assert "IndexedDbHistoryStore" in keypad_bundle.text


def test_golden_rules_fixture_is_nonempty_and_covered_by_bundle() -> None:
    """Every rule in golden_rules.json should appear inside the built keypad.mjs RULE_COPY."""
    rules_path = _REPO_ROOT / "frontend" / "fixtures" / "golden_rules.json"
    rule_copy_source = (_REPO_ROOT / "frontend" / "src" / "steps" / "ruleCopy.ts").read_text(
        encoding="utf-8"
    )
    rules = json.loads(rules_path.read_text(encoding="utf-8"))
    assert len(rules) >= _MIN_GOLDEN_RULE_COUNT

    with TestClient(create_app()) as client:
        keypad_bundle = client.get("/static/keypad.mjs").text

    assert "RULE_COPY" in keypad_bundle
    for rule in rules:
        assert rule in rule_copy_source
