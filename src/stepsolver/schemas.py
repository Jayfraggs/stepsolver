"""Versioned JSON payload sanitization, error payloads, and JSON Schema contracts."""

from __future__ import annotations

import json
import math
import typing
from dataclasses import asdict, is_dataclass
from enum import Enum
from fractions import Fraction
from pathlib import Path
from typing import cast

from stepsolver.ast import Expression
from stepsolver.formatter import format_expression

SCHEMA_VERSION = 1

_EXPRESSION_TYPES: tuple[type, ...] = tuple(typing.get_args(Expression.__value__))


def _sanitize_scalar(value: object) -> tuple[bool, object]:
    handled = True
    out: object = value
    if value is None or isinstance(value, (bool, int, str)):
        out = value
    elif isinstance(value, float):
        if not math.isfinite(value):
            tag = "nan" if math.isnan(value) else ("+inf" if value > 0 else "-inf")
            out = {"tagged": "nonfinite", "value": tag}
    elif isinstance(value, Fraction):
        out = str(value)
    elif isinstance(value, Enum):
        out = sanitize_json_value(value.value)
    elif isinstance(value, _EXPRESSION_TYPES):
        out = format_expression(cast("Expression", value))
    elif type(value).__module__.startswith("sympy."):
        out = str(value)
    else:
        handled = False
    return handled, out


def sanitize_json_value(value: object) -> object:
    """Convert any nested Python, Fraction, AST, or SymPy value into strict JSON primitives."""
    handled, result = _sanitize_scalar(value)
    if handled:
        return result
    if isinstance(value, dict):
        return {
            str(k): sanitize_json_value(v) for k, v in cast("dict[object, object]", value).items()
        }
    if isinstance(value, (tuple, list)):
        return [
            sanitize_json_value(item) for item in cast("list[object] | tuple[object, ...]", value)
        ]
    if is_dataclass(value) and not isinstance(value, type):
        return sanitize_json_value(asdict(value))
    return str(value)


def error_payload(
    code: str,
    message: str,
    *,
    detail: str | None = None,
    position: int | None = None,
    row_index: int | None = None,
) -> dict[str, object]:
    """Build a versioned structured error payload with stable machine-readable code."""
    err: dict[str, object] = {
        "code": code,
        "message": message,
        "detail": detail,
    }
    if position is not None:
        err["position"] = position
    if row_index is not None:
        err["row_index"] = row_index
    return {
        "schema_version": SCHEMA_VERSION,
        "ok": False,
        "error": err,
    }


def _schema_doc(
    title: str, required: list[str], properties: dict[str, object]
) -> dict[str, object]:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": title,
        "type": "object",
        "required": required,
        "properties": properties,
    }


JSON_SCHEMAS: dict[str, dict[str, object]] = {
    "solve": _schema_doc(
        "StepSolver SolvePayload",
        [
            "schema_version",
            "status",
            "source",
            "formatted_ascii",
            "steps",
            "explanation_completeness",
        ],
        {
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "status": {
                "type": "string",
                "enum": ["exact", "numeric", "divergent", "undefined", "singular", "unsolved"],
            },
            "source": {"type": "string"},
            "formatted_ascii": {"type": "string"},
            "result_latex": {"type": ["string", "null"]},
            "reason": {"type": ["string", "null"]},
            "reason_code": {"type": ["string", "null"]},
            "subexpression": {"type": ["string", "null"]},
            "row_index": {"type": ["integer", "null"]},
            "explanation_completeness": {
                "type": "string",
                "enum": ["complete", "partial", "answer_only", "not_requested"],
            },
            "steps": {"type": "array", "items": {"type": "object"}},
            "matrix_data": {"type": ["object", "null"]},
            "solution_set": {"type": ["object", "null"]},
            "scenes": {"type": "array", "items": {"type": "object"}},
        },
    ),
    "preview": _schema_doc(
        "StepSolver PreviewPayload",
        ["schema_version", "status", "result_latex"],
        {
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "status": {
                "type": "string",
                "enum": ["exact", "numeric", "divergent", "undefined", "singular", "unsolved"],
            },
            "result_latex": {"type": ["string", "null"]},
            "alternative_latex": {"type": ["string", "null"]},
            "reason": {"type": ["string", "null"]},
            "reason_code": {"type": ["string", "null"]},
        },
    ),
    "function_analysis": _schema_doc(
        "StepSolver FunctionAnalysisPayload",
        ["schema_version", "expression", "findings"],
        {
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "expression": {"type": "string"},
            "findings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["kind", "status", "analysis_ref", "value", "steps"],
                    "properties": {
                        "kind": {"type": "string"},
                        "status": {
                            "type": "string",
                            "enum": ["exact", "approximate", "unresolved", "not_applicable"],
                        },
                        "analysis_ref": {"type": "string"},
                        "steps": {"type": "array"},
                    },
                },
            },
        },
    ),
    "graph_scene": _schema_doc(
        "StepSolver GraphScene",
        ["schema_version", "version", "viewport", "series", "markers", "annotations", "scene_kind"],
        {
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "version": {"type": "integer"},
            "scene_kind": {"type": "string"},
            "viewport": {"type": "object"},
            "series": {"type": "array"},
            "markers": {"type": "array"},
            "annotations": {"type": "array"},
        },
    ),
    "visual_scene": _schema_doc(
        "StepSolver VisualScene",
        ["schema_version", "version", "scene_kind"],
        {
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "version": {"type": "integer"},
            "scene_kind": {
                "type": "string",
                "enum": [
                    "fraction_bar",
                    "algebra_tiles",
                    "equation_balance",
                    "graph_transformation",
                    "geometry_construction",
                    "number_line",
                    "step_animation",
                ],
            },
        },
    ),
    "practice": _schema_doc(
        "StepSolver PracticeProblemPayload",
        [
            "schema_version",
            "topic",
            "difficulty",
            "difficulty_score",
            "features",
            "prompt",
            "query",
            "answer_ascii",
            "seed",
        ],
        {
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "topic": {"type": "string"},
            "difficulty": {"type": "string", "enum": ["easy", "medium", "hard"]},
            "difficulty_score": {"type": "number"},
            "features": {"type": "object"},
            "prompt": {"type": "string"},
            "query": {"type": "string"},
            "answer_ascii": {"type": "string"},
            "seed": {"type": "integer"},
            "word_problem_schema": {"type": ["object", "null"]},
        },
    ),
    "error": _schema_doc(
        "StepSolver ErrorPayload",
        ["schema_version", "ok", "error"],
        {
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "ok": {"type": "boolean", "const": False},
            "error": {
                "type": "object",
                "required": ["code", "message"],
                "properties": {
                    "code": {"type": "string"},
                    "message": {"type": "string"},
                    "detail": {"type": ["string", "null"]},
                    "position": {"type": ["integer", "null"]},
                    "row_index": {"type": ["integer", "null"]},
                },
            },
        },
    ),
    "capabilities": _schema_doc(
        "StepSolver Capabilities",
        ["schema_version", "engine_version", "limits", "features"],
        {
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "engine_version": {"type": "string"},
            "limits": {
                "type": "object",
                "additionalProperties": {"type": "integer"},
            },
            "features": {
                "type": "object",
                "additionalProperties": {"type": "boolean"},
            },
        },
    ),
}


def write_json_schemas(output_dir: str | Path = "docs/schemas") -> tuple[Path, ...]:
    """Write all versioned JSON Schema Draft 2020-12 files to disk deterministically."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name in sorted(JSON_SCHEMAS):
        out_path = target / f"{name}.schema.json"
        out_path.write_text(json.dumps(JSON_SCHEMAS[name], indent=2) + "\n", encoding="utf-8")
        written.append(out_path)
    return tuple(written)
