"""Conformance tests for W05 MathLive heads report, mathjsonAdapter, and Appendix B golden cases."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from stepsolver.browser import solve_mathjson_json
from stepsolver.capabilities import SUPPORTED_FEATURES

_REPO_ROOT = Path(__file__).parents[1]
_REPORT_PATH = _REPO_ROOT / "docs" / "web" / "mathlive-heads-report.json"
_GOLDEN_PATH = _REPO_ROOT / "frontend" / "fixtures" / "golden_cases.json"

_REPORT = json.loads(_REPORT_PATH.read_text(encoding="utf-8"))
_GOLDEN_META = {
    case["id"]: case for case in json.loads(_GOLDEN_PATH.read_text(encoding="utf-8"))
}
_GOLDEN_ENTRIES = tuple(_REPORT["goldenCases"])
_KNOWN_ENABLED_ENGINE_GAPS = {"matrix_01"}
_EXPECTED_TEMPLATE_COUNT = 104
_EXPECTED_GOLDEN_COUNT = 54


def test_mathlive_heads_report_covers_all_templates_and_golden_cases() -> None:
    """The checked-in spike report must cover all insertTemplate keys and golden fixtures."""
    assert _REPORT["summary"]["totalTemplates"] == _EXPECTED_TEMPLATE_COUNT
    assert _REPORT["summary"]["goldenCases"] == _EXPECTED_GOLDEN_COUNT
    assert len(_REPORT["templates"]) == _EXPECTED_TEMPLATE_COUNT
    assert len(_GOLDEN_ENTRIES) == _EXPECTED_GOLDEN_COUNT


@pytest.mark.parametrize("entry", _GOLDEN_ENTRIES, ids=lambda item: str(item["id"]))
def test_appendix_b_golden_case_matches_capability_contract(entry: dict[str, object]) -> None:
    """Enabled golden cases must execute through solve_mathjson_json without tracebacks."""
    case_id = str(entry["id"])
    feature = str(entry["feature"])
    if not SUPPORTED_FEATURES.get(feature, False):
        pytest.skip(f"Feature {feature!r} is gated off on current engine")

    raw_response = solve_mathjson_json(json.dumps(entry["adaptedMathJson"]))
    assert "Traceback" not in raw_response
    payload = json.loads(raw_response)

    if case_id in _KNOWN_ENABLED_ENGINE_GAPS:
        assert payload["status"] == "unsolved"
        return

    assert payload["status"] == _GOLDEN_META[case_id]["status"]
    if payload["status"] == "exact":
        assert payload["result_latex"]
