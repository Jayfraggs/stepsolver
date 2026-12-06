"""Small JSON boundary used by the Pyodide deployment."""

import json
from typing import cast

from stepsolver.capabilities import capabilities
from stepsolver.errors import QueryError, StepSolverError
from stepsolver.graph_model import Viewport
from stepsolver.mathjson import JsonValue, query_from_mathjson
from stepsolver.presentation import solve_payload
from stepsolver.solver import Solver
from stepsolver.web_graph import build_graph_payload


def _json_value(value: object) -> JsonValue:
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, list):
        return [_json_value(item) for item in cast("list[object]", value)]
    if isinstance(value, dict):
        items = cast("dict[object, object]", value)
        if all(isinstance(key, str) for key in items):
            return {str(key): _json_value(item) for key, item in items.items()}
    message = "input must contain only JSON values"
    raise QueryError(message)


def capabilities_json() -> str:
    """Return serialized engine capabilities for browser keypad gating."""
    return json.dumps(capabilities().as_dict(), ensure_ascii=False)


def solve_mathjson_json(source: str) -> str:
    """Solve one serialized MathJSON query and return a serialized payload."""
    try:
        decoded: object = json.loads(source)
    except json.JSONDecodeError as error:
        message = "input is not valid JSON"
        raise QueryError(message) from error
    try:
        result = Solver().solve(query_from_mathjson(_json_value(decoded)))
    except StepSolverError as error:
        return json.dumps({"error": str(error)}, ensure_ascii=False)
    return json.dumps(solve_payload(result).as_dict(), ensure_ascii=False)


def preview_mathjson_json(source: str) -> str:
    """Preview one serialized MathJSON query without building step objects."""
    try:
        decoded: object = json.loads(source)
    except json.JSONDecodeError as error:
        message = "input is not valid JSON"
        raise QueryError(message) from error
    try:
        result = Solver().preview(query_from_mathjson(_json_value(decoded)))
    except StepSolverError as error:
        return json.dumps({"error": str(error)}, ensure_ascii=False)
    return json.dumps(result.as_dict(), ensure_ascii=False)


def graph_json(source: str) -> str:
    """Build enriched GraphScene + fallback SVG JSON payload for browser workers."""
    try:
        decoded: object = json.loads(source)
    except json.JSONDecodeError as error:
        message = "input is not valid JSON"
        raise QueryError(message) from error
    if not isinstance(decoded, dict):
        return json.dumps({"error": "Graph payload must be a JSON object."}, ensure_ascii=False)
    payload = cast("dict[str, object]", decoded)
    raw_exprs = payload.get("expressions")
    raw_vp = payload.get("viewport")
    if not isinstance(raw_exprs, list) or not all(
        isinstance(item, str) for item in cast("list[object]", raw_exprs)
    ):
        return json.dumps({"error": "expressions must be a list of strings."}, ensure_ascii=False)
    expressions = cast("list[str]", raw_exprs)
    vp_dict = cast("dict[str, object]", raw_vp) if isinstance(raw_vp, dict) else {}
    try:
        viewport = Viewport(
            x_min=float(cast("int | float", vp_dict.get("x_min", -10.0))),
            x_max=float(cast("int | float", vp_dict.get("x_max", 10.0))),
            y_min=float(cast("int | float", vp_dict.get("y_min", -10.0))),
            y_max=float(cast("int | float", vp_dict.get("y_max", 10.0))),
        )
        scene, fallback_svg = build_graph_payload(expressions, viewport)
    except (StepSolverError, ValueError, TypeError) as error:
        return json.dumps({"error": str(error)}, ensure_ascii=False)
    return json.dumps({"scene": scene, "fallback_svg": fallback_svg}, ensure_ascii=False)
