"""FastAPI application and web-server entry point for StepSolver."""

import os
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from stepsolver.capabilities import capabilities
from stepsolver.errors import QueryError
from stepsolver.graph_model import Viewport
from stepsolver.mathjson import JsonValue, query_from_mathjson
from stepsolver.presentation import solve_payload
from stepsolver.solver import Solver
from stepsolver.web_graph import build_graph_payload

_ASSET_DIRECTORY = Path(__file__).with_name("web_assets")
_INDEX_FILE = _ASSET_DIRECTORY / "index.html"
_MAX_QUERY_LENGTH = 10_000
_DEFAULT_PORT = 8000
_MAX_PORT = 65_535
_MAX_GRAPH_EXPRESSIONS = 8


class SolveRequest(BaseModel):
    """Validated graphical-editor request for the solve endpoint."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    latex: str = Field(min_length=1, max_length=_MAX_QUERY_LENGTH)
    math_json: JsonValue


class GraphViewportRequest(BaseModel):
    """Viewport bounds for graphing and resample(viewport) requests."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    x_min: float = -10.0
    x_max: float = 10.0
    y_min: float = -10.0
    y_max: float = 10.0


class GraphRequest(BaseModel):
    """Validated graph viewer request supporting multi-function overlays."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    expressions: list[str] = Field(min_length=1, max_length=_MAX_GRAPH_EXPRESSIONS)
    viewport: GraphViewportRequest = Field(default_factory=GraphViewportRequest)


class GraphResponse(BaseModel):
    """Engine GraphScene JSON data plus deterministic fallback SVG."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    scene: dict[str, object]
    fallback_svg: str


class StepNoteResponse(BaseModel):
    """One labeled mathematical rule or substitution supporting a step."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    label: str
    expression_ascii: str
    expression_latex: str


class StepConstraintResponse(BaseModel):
    """One domain restriction introduced by a solution step."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    explanation: str
    expression_ascii: str
    expression_latex: str


class ExplanationPartResponse(BaseModel):
    """One prose or inline-math fragment in a rendered explanation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    text: str | None = None
    latex: str | None = None


class StepResponse(BaseModel):
    """One browser-renderable verified solution step."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    number: int
    rule: str
    explanation: str
    explanation_parts: tuple[ExplanationPartResponse, ...]
    before_ascii: str
    after_ascii: str
    before_latex: str
    after_latex: str
    verification_method: str
    verification_detail: str
    notes: tuple[StepNoteResponse, ...]
    introduced_constraints: tuple[StepConstraintResponse, ...]


class SolveResponse(BaseModel):
    """Typed browser response for an exact, numeric, divergent, or unsolved query."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    schema_version: int = 1
    status: Literal["exact", "numeric", "divergent", "undefined", "singular", "unsolved"]
    source: str
    formatted_ascii: str
    result_latex: str | None
    reason: str | None
    reason_code: str | None = None
    explanation_completeness: Literal[
        "complete", "partial", "answer_only", "not_requested"
    ] = "partial"
    steps: tuple[StepResponse, ...]
    matrix_data: dict[str, object] | None = None
    scenes: tuple[dict[str, object], ...] = ()


class CapabilityLimitsResponse(BaseModel):
    """Soft limits exposed to the browser keypad and editor."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    max_rows: int
    request_bytes: int
    expression_characters: int
    ast_nodes: int
    ast_depth: int
    symbols: int
    matrix_rows: int
    matrix_columns: int
    steps: int


class CapabilitiesResponse(BaseModel):
    """Typed capability payload for the browser keypad."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: int
    engine_version: str
    limits: CapabilityLimitsResponse
    features: dict[str, bool]


class PreviewResponse(BaseModel):
    """Typed result-only preview payload aligned with preview.schema.json."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    schema_version: int = 1
    status: Literal["exact", "numeric", "divergent", "undefined", "singular", "unsolved"]
    result_latex: str | None
    alternative_latex: str | None = None
    reason: str | None = None
    reason_code: str | None = None


def homepage() -> HTMLResponse:
    """Serve the StepSolver single-page frontend."""
    return HTMLResponse(_INDEX_FILE.read_text(encoding="utf-8"))


def capabilities_endpoint() -> CapabilitiesResponse:
    """Return engine feature flags and soft limits for keypad gating."""
    return CapabilitiesResponse.model_validate(capabilities().as_dict())


def preview_endpoint(payload: SolveRequest) -> PreviewResponse:
    """Parse and preview one graphical-editor query without constructing steps."""
    try:
        result = Solver().preview(query_from_mathjson(payload.math_json))
    except QueryError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return PreviewResponse.model_validate(result.as_dict())


def solve_endpoint(payload: SolveRequest) -> SolveResponse:
    """Parse and solve one graphical-editor query for the browser."""
    try:
        result = Solver().solve(query_from_mathjson(payload.math_json))
    except QueryError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return SolveResponse.model_validate(solve_payload(result).as_dict())


def graph_endpoint(payload: GraphRequest) -> GraphResponse:
    """Build or resample a GraphScene payload with reference fallback SVG."""
    try:
        viewport = Viewport(
            x_min=payload.viewport.x_min,
            x_max=payload.viewport.x_max,
            y_min=payload.viewport.y_min,
            y_max=payload.viewport.y_max,
        )
        scene_dict, fallback_svg = build_graph_payload(payload.expressions, viewport)
    except (QueryError, ValueError, TypeError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return GraphResponse(scene=scene_dict, fallback_svg=fallback_svg)


def create_app() -> FastAPI:
    """Construct the web application without global mutable solver state."""
    application = FastAPI(
        title="StepSolver",
        description="Strictly typed symbolic mathematics with verified steps.",
        version="0.1.0",
    )
    application.mount("/static", StaticFiles(directory=_ASSET_DIRECTORY), name="static")
    application.add_api_route("/", homepage, methods=["GET"], response_class=HTMLResponse)
    application.add_api_route(
        "/api/capabilities",
        capabilities_endpoint,
        methods=["GET"],
        response_model=CapabilitiesResponse,
    )
    application.add_api_route(
        "/api/preview",
        preview_endpoint,
        methods=["POST"],
        response_model=PreviewResponse,
    )
    application.add_api_route(
        "/api/solve",
        solve_endpoint,
        methods=["POST"],
        response_model=SolveResponse,
    )
    application.add_api_route(
        "/api/graph",
        graph_endpoint,
        methods=["POST"],
        response_model=GraphResponse,
    )
    return application


app = create_app()


def serve(*, host: str, port: int, reload: bool) -> None:
    """Start Uvicorn for the exported StepSolver ASGI application."""
    uvicorn.run("stepsolver.web:app", host=host, port=port, reload=reload)


def main() -> None:
    """Run the development web server using environment-based settings."""
    host = os.environ.get("STEPSOLVER_HOST", "127.0.0.1")
    port_text = os.environ.get("STEPSOLVER_PORT", str(_DEFAULT_PORT))
    if not port_text.isdecimal():
        message = "STEPSOLVER_PORT must be a positive integer"
        raise ValueError(message)
    port = int(port_text)
    if not 1 <= port <= _MAX_PORT:
        message = "STEPSOLVER_PORT must be between 1 and 65535"
        raise ValueError(message)
    reload_enabled = os.environ.get("STEPSOLVER_RELOAD", "false").lower() in {"1", "true", "yes"}
    serve(host=host, port=port, reload=reload_enabled)


if __name__ == "__main__":
    main()
