"""Tests for Part 28: Public API, CLI, versioned JSON schemas, embedding, and fuzzing."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import TYPE_CHECKING, cast

import sympy as sp

import stepsolver
from stepsolver import (
    SCHEMA_VERSION,
    BooleanValue,
    ExactResult,
    SolutionDomain,
    SolveOptions,
    analyze_function,
    check_step,
    clear_caches,
    convert,
    error_payload,
    explain,
    format_ascii,
    format_latex,
    graph,
    hint,
    parse,
    parse_expression,
    practice,
    preview,
    sanitize_json_value,
    solve,
)
from stepsolver.cli import main as cli_main
from stepsolver.derivation.equations_support import solution_set
from stepsolver.scenes import fraction_bar_scene
from stepsolver.schemas import JSON_SCHEMAS, write_json_schemas

if TYPE_CHECKING:
    import pytest

_EXPECTED_CLI_ERROR_CODE = 2
_FUZZ_SEED = 2026


def _assert_strict_json_no_sympy(payload: object) -> str:
    """Verify no SymPy types anywhere inside payload and compact JSON rejects NaN/Inf."""
    stack: list[object] = [payload]
    while stack:
        item = stack.pop()
        assert not isinstance(item, sp.Basic), f"SymPy type leaked into payload: {type(item)}"
        if isinstance(item, dict):
            stack.extend(cast("dict[object, object]", item).values())
        elif isinstance(item, (list, tuple)):
            stack.extend(cast("list[object] | tuple[object, ...]", item))
    return json.dumps(payload, sort_keys=True, allow_nan=False)


def test_public_all_exports_no_duplicates_and_top_level_apis() -> None:
    """Verify __all__ has unique valid names and top-level API functions honor SolveOptions."""
    assert len(stepsolver.__all__) == len(set(stepsolver.__all__))
    for symbol_name in stepsolver.__all__:
        assert hasattr(stepsolver, symbol_name)

    res = solve("solve(2*x + 3 = 11, x)", options=SolveOptions(domain=SolutionDomain.REAL))
    assert isinstance(res, ExactResult)
    assert res.to_payload()["schema_version"] == SCHEMA_VERSION
    assert format_latex(res) == "x = 4"
    assert format_latex(parse_expression("x^2 + 1")) == "x^{2} + 1"
    assert format_latex(res.value) == r"\left[\left\{x \mapsto 4\right\}\right]"
    assert "Result: [{x: 4}]" in format_ascii(res)

    prev = preview("integrate(x*exp(x), x)")
    assert prev.schema_version == SCHEMA_VERSION
    assert prev.status == "exact"

    exp_res = explain("factor(x^2 - 9)")
    assert isinstance(exp_res, ExactResult)
    assert exp_res.steps

    fa = analyze_function("x^2 - 4", options=SolveOptions(domain=SolutionDomain.REAL))
    fa_dict = fa.to_payload()
    assert fa_dict["schema_version"] == SCHEMA_VERSION
    _assert_strict_json_no_sympy(fa_dict)

    gr = graph("x^2 - 1")
    gr_dict = gr.to_payload()
    assert gr_dict["schema_version"] == SCHEMA_VERSION
    _assert_strict_json_no_sympy(gr_dict)

    cv = convert("5 km", "m", options=SolveOptions(precision=2))
    cv_dict = cv.to_payload()
    assert cv_dict["schema_version"] == SCHEMA_VERSION
    assert cv_dict["exact_value"] == "5000"

    pr = practice("linear_equation", seed=7, options=SolveOptions(time_budget_ms=5000))
    assert pr.to_payload()["schema_version"] == SCHEMA_VERSION

    hr = hint("solve(2*x + 3 = 11, x)", level=1, options=SolveOptions())
    assert hr.to_payload()["schema_version"] == SCHEMA_VERSION

    sc = check_step("solve(2*x + 3 = 11, x)", "2*x + 3 = 11", "2*x = 8", options=SolveOptions())
    assert sc.to_payload()["schema_version"] == SCHEMA_VERSION

    timed_out = solve("integrate(x*exp(x), x)", options=SolveOptions(time_budget_ms=0))
    assert timed_out.to_payload()["reason_code"] == "time_budget_exceeded"

    q = parse("diff(sin(x), x)")
    assert q.source == "diff(sin(x), x)"


def test_schemas_golden_payloads_and_sanitization_and_cache_clear(tmp_path: Path) -> None:
    """Verify shipped JSON schemas, non-finite tagging, SymPy stripping, and cache clearing."""
    written = write_json_schemas(tmp_path / "schemas")
    assert len(written) == len(JSON_SCHEMAS)

    for schema_name, schema_doc in JSON_SCHEMAS.items():
        disk_doc = json.loads(
            (tmp_path / "schemas" / f"{schema_name}.schema.json").read_text(encoding="utf-8")
        )
        assert disk_doc == schema_doc
        repo_schema_path = Path(f"docs/schemas/{schema_name}.schema.json")
        assert json.loads(repo_schema_path.read_text(encoding="utf-8")) == schema_doc

    def _required(schema_name: str) -> set[str]:
        return set(cast("list[str]", JSON_SCHEMAS[schema_name]["required"]))

    # Golden contract field assertions matching shipped JSON Schema required fields
    solve_obj = solve("solve(x^2 - 4 = 0, x)").to_payload()
    assert _required("solve").issubset(solve_obj)
    _assert_strict_json_no_sympy(solve_obj)

    prev_obj = preview("factor(x^2 - 1)").as_dict()
    assert _required("preview").issubset(prev_obj)

    fa_obj = analyze_function("sqrt(x)").to_payload()
    assert _required("function_analysis").issubset(fa_obj)
    _assert_strict_json_no_sympy(fa_obj)

    gr_obj = graph("1/x").to_payload()
    assert _required("graph_scene").issubset(gr_obj)

    vis_obj = fraction_bar_scene("1/2", "1/4", operation="add").to_payload()
    assert _required("visual_scene").issubset(vis_obj)

    pr_obj = practice("fractions", seed=11).to_payload()
    assert _required("practice").issubset(pr_obj)

    err_obj = error_payload("parse_error", "bad input", detail="pos 2")
    assert _required("error").issubset(err_obj)

    # Tagged nonfinite and SymPy sanitization
    sanitized = sanitize_json_value(
        {
            "nan": float("nan"),
            "pinf": float("inf"),
            "ninf": float("-inf"),
            "sym": sp.Symbol("y") + 1,
            "ast": parse_expression("x + 2"),
        }
    )
    assert sanitized == {
        "nan": {"tagged": "nonfinite", "value": "nan"},
        "pinf": {"tagged": "nonfinite", "value": "+inf"},
        "ninf": {"tagged": "nonfinite", "value": "-inf"},
        "sym": "y + 1",
        "ast": "x + 2",
    }
    _assert_strict_json_no_sympy(sanitized)

    clear_caches()
    assert solution_set.cache_info().currsize == 0


def test_cli_all_subcommands_flags_and_exit_codes(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercise all Part 28 CLI subcommands, flags, JSON outputs, and status exit codes."""
    assert cli_main(["solve", "solve(x^2 + 4 = 0, x)", "--domain", "complex", "--json"]) == 0
    solve_out = json.loads(capsys.readouterr().out)
    assert solve_out["schema_version"] == SCHEMA_VERSION
    assert solve_out["status"] == "exact"

    assert cli_main(["preview", "factor(x^2 - 1)", "--json"]) == 0
    prev_out = json.loads(capsys.readouterr().out)
    assert prev_out["status"] == "exact"

    assert cli_main(["explain", "diff(x^2, x)", "--json"]) == 0
    exp_out = json.loads(capsys.readouterr().out)
    assert exp_out["steps"]

    assert cli_main(["solve", "2+2", "--result-only", "--json"]) == 0
    ro_out = json.loads(capsys.readouterr().out)
    assert ro_out["status"] == "exact"

    assert cli_main(["solve", "integrate(x)"]) == 1
    _ = capsys.readouterr()

    assert cli_main(["solve", "2x", "--json"]) == _EXPECTED_CLI_ERROR_CODE
    err_out = json.loads(capsys.readouterr().out)
    assert err_out["ok"] is False
    assert err_out["error"]["code"] == "parse_error"

    assert cli_main(["analyze", "x^2 - 1", "--json"]) == 0
    an_out = json.loads(capsys.readouterr().out)
    assert an_out["schema_version"] == SCHEMA_VERSION

    svg_file = tmp_path / "plot.svg"
    assert cli_main(["graph", "--svg", str(svg_file), "x^2 - 1", "--json"]) == 0
    gr_out = json.loads(capsys.readouterr().out)
    assert gr_out["schema_version"] == SCHEMA_VERSION
    assert "<svg" in svg_file.read_text(encoding="utf-8")

    assert cli_main(["convert", "5 km", "m", "--precision", "2", "--json"]) == 0
    cv_out = json.loads(capsys.readouterr().out)
    assert cv_out["exact_value"] == "5000"

    assert cli_main(["practice", "--topic", "fractions", "--seed", "5", "--json"]) == 0
    pr_out = json.loads(capsys.readouterr().out)
    assert pr_out["schema_version"] == SCHEMA_VERSION

    suite_p = tmp_path / "s.jsonl"
    rep_md = tmp_path / "r.md"
    rep_json = tmp_path / "r.json"
    pm_csv = tmp_path / "p.csv"
    assert (
        cli_main(
            [
                "bench",
                "--suite",
                str(suite_p),
                "--report-md",
                str(rep_md),
                "--report-json",
                str(rep_json),
                "--photomath-csv",
                str(pm_csv),
                "--repeats",
                "1",
                "--skip-cold",
            ]
        )
        == 0
    )
    assert rep_json.exists()


def test_cli_plain_text_and_error_paths(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercise plain-text subcommand formatting and error exit codes."""
    svg_file = tmp_path / "plain_plot.svg"
    assert cli_main(["solve", "1/0"]) == 1
    assert cli_main(["analyze", "x^2 - 1"]) == 0
    assert cli_main(["analyze", "sin("]) == _EXPECTED_CLI_ERROR_CODE
    assert cli_main(["graph", "x^2"]) == 0
    assert cli_main(["graph", "--svg", str(svg_file), "x^2"]) == 0
    assert cli_main(["graph", "sin("]) == _EXPECTED_CLI_ERROR_CODE
    assert cli_main(["graph", "--svg", str(tmp_path), "x^2"]) == _EXPECTED_CLI_ERROR_CODE
    assert cli_main(["convert", "5 km", "m"]) == 0
    assert cli_main(["convert", "5 m", "kg", "--json"]) == _EXPECTED_CLI_ERROR_CODE
    assert cli_main(["practice", "--topic", "fractions", "--seed", "5"]) == 0
    assert (
        cli_main(["practice", "--topic", "fractions", "--time-budget", "0", "--json"])
        == _EXPECTED_CLI_ERROR_CODE
    )
    assert cli_main(["solve", "--unknown-flag"]) == _EXPECTED_CLI_ERROR_CODE
    assert cli_main(["--unknown-flag"]) == _EXPECTED_CLI_ERROR_CODE
    _ = capsys.readouterr()


def test_fuzz_parser_and_payload_encoder_safety() -> None:
    """Fuzz parser and JSON sanitizer with malformed strings and edge Python/SymPy objects."""
    rng = random.Random(_FUZZ_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    tokens = ["x", "+", "-", "*", "/", "^", "(", ")", "=", "2", "sin(", "??", " ", "inf", "sqrt("]
    for _ in range(60):
        sample = "".join(rng.choice(tokens) for _ in range(rng.randint(1, 24)))
        try:
            q = parse(sample)
            _assert_strict_json_no_sympy(sanitize_json_value(q))
        except stepsolver.StepSolverError:
            pass

    fuzz_values: list[object] = [
        float("nan"),
        float("inf"),
        float("-inf"),
        {"k": [sp.Rational(3, 7), sp.Symbol("z"), parse_expression("x + 1")]},
        (None, True, 0, -1, 3.25, sp.pi),
    ]
    for val in fuzz_values:
        encoded = sanitize_json_value(val)
        _assert_strict_json_no_sympy(encoded)


def test_simplify_relations_and_bare_relation_safety() -> None:
    """Relation simplification and bare equations/inequalities evaluate without AttributeError."""
    for expr_text, expected_bool in (
        ("simplify(2 + 2 = 4)", True),
        ("simplify(3*4 = 13)", False),
        ("simplify(3/7 < 0.43)", True),
        ("simplify(pi > 22/7)", False),
        ("simplify(e^(i*pi) = -1)", True),
    ):
        res = solve(expr_text)
        assert isinstance(res, ExactResult)
        assert res.value == BooleanValue(value=expected_bool)
        assert res.steps

    for bare in ("2*x + 3 = 11", "2*x + 3 < 11"):
        res = solve(bare)
        assert isinstance(res, ExactResult)
        assert res.steps
