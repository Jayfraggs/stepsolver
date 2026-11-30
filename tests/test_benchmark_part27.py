"""Tests for Part 27 Benchmark & Performance Harness."""

from __future__ import annotations

import csv
import json
import socket
from dataclasses import replace
from typing import TYPE_CHECKING

import pytest

from stepsolver.benchmark import (
    BenchmarkCase,
    CaseRunResult,
    assemble_report,
    block_network_sockets,
    build_core_part27_cases,
    check_regression_gate,
    extract_stabilisation_suite_to_jsonl,
    load_jsonl_cases,
    measure_cold_start,
    render_report_json,
    render_report_markdown,
    run_benchmark_suite,
    write_jsonl_cases,
    write_photomath_csv_template,
)
from stepsolver.benchmark import main as benchmark_main

if TYPE_CHECKING:
    from pathlib import Path

V2_STRESS_COUNT = 141
HARD_ADVERSARIAL_COUNT = 89
SYNTH_ALGEBRA_TOTAL = 3
SYNTH_ALGEBRA_STRICT = 2


def test_extracted_reference_jsonl_suites_and_roundtrip(tmp_path: Path) -> None:
    """Verify extracted JSONL stabilization suites and JSONL serialization roundtrip."""
    core = load_jsonl_cases("benchmarks/core_suite.jsonl")
    v2_141 = load_jsonl_cases("benchmarks/v2_stress_141.jsonl")
    hard_89 = load_jsonl_cases("benchmarks/hard_adversarial_89.jsonl")

    assert len(v2_141) == V2_STRESS_COUNT
    assert len(hard_89) == HARD_ADVERSARIAL_COUNT
    cats = {c.category for c in core}
    assert {
        "number_quantity",
        "complex",
        "algebra_equations",
        "inequalities",
        "functions",
        "matrices_vectors",
        "geometry",
        "sequences_series_calculus",
        "statistics",
        "graph",
        "unsupported_probes",
    }.issubset(cats)

    re_path = tmp_path / "copy.jsonl"
    write_jsonl_cases(core, re_path)
    assert load_jsonl_cases(re_path) == core


def test_harness_synthetic_cases_metrics_crash_timeout_and_socket_block(tmp_path: Path) -> None:
    """Exercise solver, graph, unsupported LP, crash counting, socket guard, and CSV output."""
    synthetic = (
        BenchmarkCase(
            id="SYN-01",
            category="algebra_equations",
            input="solve(2*x + 3 = 11, x)",
            options={"runner": "solver"},
            expected={"status": "exact", "value": "[{x: 4}]"},
            equivalence_rule="symbolic",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="SYN-02",
            category="algebra_equations",
            input="nsolve(cos(x) = x, x, 0.7)",
            options={"runner": "solver"},
            expected={"status": "numeric", "value": "0.739085", "tolerance": 1e-4},
            equivalence_rule="numeric",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="SYN-03",
            category="graph",
            input={"mode": "region", "inequalities": ["x + y <= 4", "x >= 0"]},
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
        ),
        BenchmarkCase(
            id="SYN-CRASH",
            category="algebra_equations",
            input="solve(invalid_syntax == ???, x)",
            options={"runner": "solver"},
            expected={"status": "exact"},
            equivalence_rule="symbolic",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="SYN-UNS",
            category="unsupported_probes",
            input={"sense": "max", "objective": [1, 1], "constraints": [], "integer": True},
            options={"runner": "solve_lp"},
            expected={"status": "unsolved", "reason_code": "unsupported"},
            equivalence_rule="status_only",
            requires_steps=False,
        ),
    )

    with block_network_sockets(), pytest.raises(RuntimeError, match="network access is blocked"):
        socket.socket().connect(("127.0.0.1", 80))

    rep = run_benchmark_suite(
        synthetic,
        suite_name="synthetic",
        repeats=2,
        seed=42,
        measure_cold=False,
        block_network=True,
    )
    assert rep.offline_verified is True
    by_cat = {c.category: c for c in rep.categories}
    alg = by_cat["algebra_equations"]
    assert alg.total == SYNTH_ALGEBRA_TOTAL
    assert alg.strict_correct == SYNTH_ALGEBRA_STRICT
    assert alg.crashes == 1
    assert alg.peak_memory_kb > 0.0
    assert by_cat["graph"].graph_first_render_ms is not None
    assert by_cat["graph"].graph_interaction_ms is not None
    assert by_cat["unsupported_probes"].strict_accuracy == pytest.approx(1.0)

    # Determinism of report rendering on equal metrics
    assert render_report_json(rep) == render_report_json(rep)
    assert render_report_markdown(rep) == render_report_markdown(rep)
    assert "Unsupported categories" in render_report_markdown(rep)

    # Photomath manual CSV template leaves Photomath columns blank
    csv_path = tmp_path / "pm.csv"
    write_photomath_csv_template(synthetic, rep, csv_path)
    with csv_path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == len(synthetic)
    assert all(not r["photomath_answer"] and not r["photomath_time_ms"] for r in rows)


def test_ci_regression_gate_and_cold_start_and_cli(tmp_path: Path) -> None:
    """Verify cold-start measurement, regression gate pass/fail, and CLI exit codes."""
    imp_ms, call_ms = measure_cold_start()
    assert imp_ms > 0.0
    assert call_ms > 0.0

    r_ok = CaseRunResult(
        case_id="C1",
        category="number_quantity",
        covered=True,
        strict_correct=True,
        answer_equivalent=True,
        steps_total=2,
        steps_verified=2,
        derivation_complete=True,
        methods_used=("exact",),
        warm_median_ms=1.0,
        warm_p95_ms=2.0,
        result_only_median_ms=0.5,
        result_only_p95_ms=1.0,
        explanation_median_ms=1.2,
        explanation_p95_ms=2.1,
        graph_first_render_ms=None,
        graph_interaction_ms=None,
        peak_memory_kb=10.0,
        timed_out=False,
        crashed=False,
        answer_text="1",
    )
    baseline = assemble_report((r_ok,), suite_name="s", seed=1, repeats=2)
    assert check_regression_gate(baseline, baseline) == []

    r_fail = replace(r_ok, strict_correct=False)
    regressed = assemble_report((r_fail,), suite_name="s", seed=1, repeats=2)
    failures = check_regression_gate(regressed, baseline)
    assert len(failures) == 1
    assert "number_quantity" in failures[0]

    # End-to-end CLI entrypoint with passing and failing baseline gates
    suite_p = tmp_path / "mini.jsonl"
    write_jsonl_cases(build_core_part27_cases(seed=7)[:4], suite_p)
    rep_md = tmp_path / "r.md"
    rep_json = tmp_path / "r.json"
    pm_csv = tmp_path / "pm.csv"
    rc = benchmark_main(
        [
            "--suite",
            str(suite_p),
            "--report-md",
            str(rep_md),
            "--report-json",
            str(rep_json),
            "--photomath-csv",
            str(pm_csv),
            "--repeats",
            "2",
            "--seed",
            "7",
            "--skip-cold",
        ]
    )
    assert rc == 0
    assert rep_md.exists()
    assert rep_json.exists()
    assert pm_csv.exists()

    # Baseline gate failure triggers exit code 1
    fake_base = json.loads(rep_json.read_text(encoding="utf-8"))
    for cat in fake_base["categories"]:
        cat["strict_accuracy"] = 2.0
    bad_base_p = tmp_path / "bad_base.json"
    bad_base_p.write_text(json.dumps(fake_base), encoding="utf-8")
    rc_fail = benchmark_main(
        [
            "--suite",
            str(suite_p),
            "--report-md",
            str(rep_md),
            "--report-json",
            str(rep_json),
            "--photomath-csv",
            str(pm_csv),
            "--baseline-json",
            str(bad_base_p),
            "--repeats",
            "2",
            "--seed",
            "7",
            "--skip-cold",
        ]
    )
    assert rc_fail == 1


def test_all_runners_equivalence_extractor_and_core_suite(tmp_path: Path) -> None:
    """Exercise all core suite categories, remaining runners, symbolic checks, and extractor."""
    core_cases = load_jsonl_cases("benchmarks/core_suite.jsonl")
    core_rep = run_benchmark_suite(
        core_cases,
        suite_name="core_verify",
        repeats=2,
        seed=2026,
        measure_cold=False,
        block_network=True,
    )
    assert all(c.strict_accuracy == pytest.approx(1.0) for c in core_rep.categories)
    assert all(c.crashes == 0 and c.timeouts == 0 for c in core_rep.categories)

    # Extra runner & answer branches cleanly covered offline
    extra_cases = (
        BenchmarkCase(
            id="EX-MULTI",
            category="sequences_series_calculus",
            input={"calls": ["diff(x^2 + y^2, x)", "diff(x^2 + y^2, y)"]},
            options={"runner": "solver_multi"},
            expected={"status": "exact"},
            equivalence_rule="symbolic",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="EX-RECT",
            category="geometry",
            input={"shape": "rectangle", "width": 3.0, "height": 5.0},
            options={"runner": "geometry"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="EX-CIRC",
            category="geometry",
            input={"shape": "circle", "radius": 2.5},
            options={"runner": "geometry"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="EX-PROB",
            category="statistics",
            input={"fn": "probability", "mode": "union", "p_a": 0.4, "p_b": 0.5, "p_ab": 0.2},
            options={"runner": "statistics"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="EX-LP-LIST",
            category="algebra_equations",
            input={
                "sense": "min",
                "objective": [1, 2],
                "constraints": [[[1, 1], ">=", 3]],
                "integer": False,
            },
            options={"runner": "solve_lp"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="EX-EQUIV",
            category="algebra_equations",
            input="simplify(x + 1)",
            options={"runner": "solver"},
            expected={"status": "exact", "value": "1 + x", "restrictions": []},
            equivalence_rule="symbolic",
            requires_steps=True,
        ),
        BenchmarkCase(
            id="EX-DIV",
            category="sequences_series_calculus",
            input="sum(n, n, 1, inf)",
            options={"runner": "solver"},
            expected={"status": "divergent"},
            equivalence_rule="symbolic",
            requires_steps=False,
        ),
        BenchmarkCase(
            id="EX-UNDEF",
            category="number_quantity",
            input="1/0",
            options={"runner": "solver"},
            expected={"status": "undefined"},
            equivalence_rule="symbolic",
            requires_steps=False,
        ),
        BenchmarkCase(
            id="EX-MISMATCH",
            category="number_quantity",
            input="simplify(2 + 2)",
            options={"runner": "solver"},
            expected={"status": "divergent"},
            equivalence_rule="symbolic",
            requires_steps=False,
        ),
        BenchmarkCase(
            id="EX-UNK-RUNNER",
            category="unsupported_probes",
            input="x",
            options={"runner": "does_not_exist"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=False,
        ),
    )
    extra_rep = run_benchmark_suite(
        extra_cases,
        suite_name="extra",
        repeats=1,
        seed=1,
        measure_cold=False,
        block_network=False,
    )
    by_id = {r.case_id: r for r in extra_rep.case_results}
    assert by_id["EX-MULTI"].strict_correct is True
    assert by_id["EX-RECT"].strict_correct is True
    assert by_id["EX-CIRC"].strict_correct is True
    assert by_id["EX-PROB"].strict_correct is True
    assert by_id["EX-EQUIV"].answer_equivalent is True
    assert by_id["EX-MISMATCH"].strict_correct is False
    assert by_id["EX-UNK-RUNNER"].crashed is True

    with block_network_sockets(), pytest.raises(RuntimeError, match="network access is blocked"):
        socket.create_connection(("127.0.0.1", 80), timeout=1.0)

    # Stabilisation extractor on mock multi-call and single-call rows
    raw_fix = tmp_path / "stab.json"
    raw_fix.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "case_id": "S1",
                        "operation": "nsolve",
                        "category": "numeric",
                        "adapter_input": ["nsolve(cos(x)=x, x, 0.7)"],
                        "actual": "0.739085",
                        "expected_spec": "0.739",
                    },
                    {
                        "case_id": "S2",
                        "operation": "gradient",
                        "category": "calculus",
                        "adapter_input": ["diff(x*y, x)", "diff(x*y, y)"],
                        "actual": "(y, x)",
                        "expected_spec": "(y, x)",
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    out_jsonl = tmp_path / "extracted.jsonl"
    extracted = extract_stabilisation_suite_to_jsonl(raw_fix, out_jsonl)
    assert [c.options["runner"] for c in extracted] == ["solver", "solver_multi"]
    assert load_jsonl_cases(out_jsonl) == extracted
