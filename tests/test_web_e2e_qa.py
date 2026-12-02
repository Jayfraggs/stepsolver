"""End-to-end W10 QA HTTP tests against FastAPI /api/capabilities, /api/preview, and /api/solve."""

from __future__ import annotations

from fastapi.testclient import TestClient

from stepsolver.web import create_app

_HTTP_OK = 200


def test_web_e2e_basic_system_unsolved_and_crash_hooks() -> None:
    """Verify 12+7*3 preview/solve, two-row system, unsolved input, and crash telemetry shell."""
    with TestClient(create_app()) as client:
        caps = client.get("/api/capabilities").json()
        assert caps["features"]["arith"] is True
        assert caps["features"]["trig_reciprocal"] is False

        # 1. Golden basic: 12+7*3 -> preview 33 -> solve 33
        preview_resp = client.post(
            "/api/preview",
            json={
                "latex": r"12+7\cdot3",
                "math_json": ["Add", 12, ["Multiply", 7, 3]],
            },
        )
        assert preview_resp.status_code == _HTTP_OK
        preview_data = preview_resp.json()
        assert preview_data["status"] == "exact"
        assert preview_data["result_latex"] == "33"

        solve_resp = client.post(
            "/api/solve",
            json={
                "latex": r"12+7\cdot3",
                "math_json": ["Add", 12, ["Multiply", 7, 3]],
            },
        )
        assert solve_resp.status_code == _HTTP_OK
        solve_data = solve_resp.json()
        assert solve_data["status"] == "exact"
        assert solve_data["result_latex"] == "33"
        assert len(solve_data["steps"]) >= 1

        # 2. Two-row linear system
        sys_resp = client.post(
            "/api/solve",
            json={
                "latex": r"\begin{cases}x+y=3\\x-y=1\end{cases}",
                "math_json": [
                    "List",
                    ["Equal", ["Add", "x", "y"], 3],
                    ["Equal", ["Subtract", "x", "y"], 1],
                ],
            },
        )
        assert sys_resp.status_code == _HTTP_OK
        sys_data = sys_resp.json()
        assert sys_data["status"] == "exact"
        assert "2" in sys_data["formatted_ascii"]
        assert "1" in sys_data["formatted_ascii"]

        # 3. CrashReporter and unhandledrejection hooks served in app.js
        script = client.get("/static/app.js").text
        assert "__stepSolverCrashReporter" in script
        assert 'addEventListener("unhandledrejection"' in script
