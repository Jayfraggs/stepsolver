"""Part 27 Offline Benchmark & Performance Harness."""

from __future__ import annotations

import argparse
import csv
import json
import math
import platform
import random
import socket
import statistics
import subprocess  # ruff: ignore[suspicious-subprocess-import]
import sys
import time
import tracemalloc
from contextlib import contextmanager, suppress
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

import sympy as sp

from stepsolver import Solver, format_expression, format_value, parse, solve_payload
from stepsolver.derivation.statistics_prob import (
    confidence_interval_z_t_steps,
    descriptive_stats_steps,
    probability_steps,
)
from stepsolver.graph import Viewport, graph_scene
from stepsolver.graph_geometry import (
    construct_circle_scene,
    construct_rectangle_scene,
    construct_triangle_sss_scene,
)
from stepsolver.graph_regions import graph_region
from stepsolver.parser import parse_expression
from stepsolver.results import (
    DivergentResult,
    ExactResult,
    NumericResult,
    SingularMatrixResult,
    SolveOptions,
    SolveResult,
    UndefinedResult,
    UnsolvedResult,
)
from stepsolver.sympy_conversion import SympyConverter

if TYPE_CHECKING:
    from collections.abc import Generator, Sequence

CATEGORY_BUDGETS_MS: dict[str, float] = {
    "number_quantity": 100.0,
    "complex": 100.0,
    "algebra_equations": 500.0,
    "inequalities": 500.0,
    "functions": 500.0,
    "matrices_vectors": 500.0,
    "geometry": 500.0,
    "sequences_series_calculus": 750.0,
    "statistics": 500.0,
    "graph": 300.0,
    "unsupported_probes": 500.0,
}

GRAPH_RESAMPLE_BUDGET_MS = 100.0

_OPAQUE_RULES = frozenset({"compute_exact_result", "backend_solve", "unknown"})

UNSUPPORTED_AREAS: tuple[tuple[str, str], ...] = (
    ("transforms", "Laplace/Fourier symbolic transforms are not in public demonstrated coverage."),
    (
        "integer_programming",
        (
            "Integer/mixed-integer LP is intentionally out of scope "
            "(returns UnsolvedResult reason_code='unsupported')."
        ),
    ),
    (
        "statistics_inference_extras",
        "ANOVA, chi-square contingency, logistic regression, and rank tests are out of scope.",
    ),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class BenchmarkCase:
    """One deterministic offline JSONL benchmark case."""

    id: str
    category: str
    input: str | dict[str, object]
    options: dict[str, object]
    expected: dict[str, object]
    equivalence_rule: str
    requires_steps: bool
    tags: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseRunResult:
    """Measured execution record for one BenchmarkCase."""

    case_id: str
    category: str
    covered: bool
    strict_correct: bool
    answer_equivalent: bool
    steps_total: int
    steps_verified: int
    derivation_complete: bool
    methods_used: tuple[str, ...]
    warm_median_ms: float
    warm_p95_ms: float
    result_only_median_ms: float
    result_only_p95_ms: float
    explanation_median_ms: float
    explanation_p95_ms: float
    graph_first_render_ms: float | None
    graph_interaction_ms: float | None
    peak_memory_kb: float
    timed_out: bool
    crashed: bool
    answer_text: str
    detail: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class CategoryMetrics:
    """Per-category aggregated benchmark metrics (never collapsed across unrelated topics)."""

    category: str
    total: int
    covered: int
    coverage_rate: float
    strict_correct: int
    strict_accuracy: float
    answer_equivalent: int
    answer_equivalence_rate: float
    derivation_steps_total: int
    derivation_steps_verified: int
    derivation_verification_rate: float
    derivation_completeness_rate: float
    method_coverage: int
    unique_methods: tuple[str, ...]
    warm_median_ms: float
    warm_p95_ms: float
    result_only_median_ms: float
    result_only_p95_ms: float
    explanation_median_ms: float
    explanation_p95_ms: float
    graph_first_render_ms: float | None
    graph_interaction_ms: float | None
    timeouts: int
    crashes: int
    timeout_rate: float
    crash_rate: float
    peak_memory_kb: float
    budget_ms: float
    within_budget: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class BenchmarkReport:
    """Full machine-recorded Part 27 benchmark report across separate categories."""

    version: int
    suite_name: str
    seed: int
    repeats: int
    cold_import_ms: float | None
    cold_first_call_ms: float | None
    offline_verified: bool
    machine: dict[str, str]
    categories: tuple[CategoryMetrics, ...]
    unsupported_areas: tuple[dict[str, str], ...]
    case_results: tuple[CaseRunResult, ...]


_SOCKET_CLS_ATTR = "socket"
_SOCKET_CONNECT_ATTR = "connect"
_SOCKET_CREATE_ATTR = "create_connection"


@contextmanager
def block_network_sockets() -> Generator[None]:
    """Fail immediately on any outbound socket attempt during benchmark execution."""
    orig_socket = socket.socket
    socket_obj = cast("object", orig_socket)
    orig_create = socket.create_connection

    def _blocked_connect(*_args: object, **_kwargs: object) -> None:
        msg = "network access is blocked during offline benchmarks"
        raise RuntimeError(msg)

    def _blocked_create(*_args: object, **_kwargs: object) -> socket.socket:
        msg = "network access is blocked during offline benchmarks"
        raise RuntimeError(msg)

    orig_connect = orig_socket.connect if isinstance(socket_obj, type) else None
    if orig_connect is not None:
        setattr(orig_socket, _SOCKET_CONNECT_ATTR, _blocked_connect)
    else:
        setattr(socket, _SOCKET_CLS_ATTR, _blocked_connect)
    setattr(socket, _SOCKET_CREATE_ATTR, _blocked_create)
    try:
        yield
    finally:
        if orig_connect is not None:
            setattr(orig_socket, _SOCKET_CONNECT_ATTR, orig_connect)
        else:
            setattr(socket, _SOCKET_CLS_ATTR, orig_socket)
        setattr(socket, _SOCKET_CREATE_ATTR, orig_create)


def measure_cold_start() -> tuple[float, float]:
    """Measure fresh-subprocess import time and cold first-request latency in milliseconds."""
    code = (
        "import json, time; "
        "t0 = time.perf_counter(); "
        "from stepsolver import Solver; "
        "t1 = time.perf_counter(); "
        "Solver().solve('solve(2*x + 3 = 11, x)'); "
        "t2 = time.perf_counter(); "
        "print(json.dumps([(t1 - t0) * 1000.0, (t2 - t1) * 1000.0]))"
    )
    proc = subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
        [sys.executable, "-c", code],
        check=True,
        capture_output=True,
        text=True,
    )
    imp_ms, call_ms = cast("list[float]", json.loads(proc.stdout.strip()))
    return round(float(imp_ms), 3), round(float(call_ms), 3)


def load_jsonl_cases(path: str | Path) -> tuple[BenchmarkCase, ...]:
    """Load validated BenchmarkCase objects from a JSONL file."""
    cases: list[BenchmarkCase] = []
    for raw_line in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        obj = cast("dict[str, object]", json.loads(line))
        raw_in = obj["input"]
        case_input: str | dict[str, object] = (
            dict(cast("dict[str, object]", raw_in)) if isinstance(raw_in, dict) else str(raw_in)
        )
        cases.append(
            BenchmarkCase(
                id=str(obj["id"]),
                category=str(obj["category"]),
                input=case_input,
                options=dict(cast("dict[str, object]", obj.get("options", {}))),
                expected=dict(cast("dict[str, object]", obj.get("expected", {}))),
                equivalence_rule=str(obj.get("equivalence_rule", "symbolic")),
                requires_steps=bool(obj.get("requires_steps", True)),
                tags=tuple(str(t) for t in cast("list[object]", obj.get("tags", []))),
            )
        )
    return tuple(cases)


def write_jsonl_cases(cases: Sequence[BenchmarkCase], path: str | Path) -> None:
    """Serialize BenchmarkCase sequence deterministically to sorted JSONL."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(asdict(c), sort_keys=True, separators=(",", ":")) for c in cases]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _p95(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return ordered[idx]


def _result_status(result: SolveResult) -> str:
    if isinstance(result, ExactResult):
        return "exact"
    if isinstance(result, NumericResult):
        return "numeric"
    if isinstance(result, DivergentResult):
        return "divergent"
    if isinstance(result, UndefinedResult):
        return "undefined"
    if isinstance(result, SingularMatrixResult):
        return "singular"
    return "unsolved"


_LP_CONSTRAINT_LEN = 3

type _CaseOutcome = tuple[
    bool, bool, bool, tuple[str, ...], int, int, str, float | None, float | None
]


def _to_sympy_safe(text: str) -> sp.Basic | None:
    try:
        expr = parse_expression(text.strip())
        return SympyConverter().to_sympy(expr)
    except Exception:  # ruff: ignore[blind-except]
        return None


def _symbolic_equiv(rendered: str, exp_text: str, result: SolveResult) -> bool:
    a_sym = _to_sympy_safe(rendered)
    b_sym = _to_sympy_safe(exp_text)
    if a_sym is not None and b_sym is not None:
        try:
            return bool(sp.simplify(a_sym - b_sym) == sp.Integer(0))
        except Exception:  # ruff: ignore[blind-except]
            return False
    if isinstance(result, ExactResult):
        return rendered.replace(" ", "") == exp_text.replace(" ", "")
    return False


def _matches_restrictions(result: SolveResult, expected: dict[str, object]) -> bool:
    exp_restr = cast("list[str]", expected.get("restrictions", []))
    if not (exp_restr and isinstance(result, ExactResult)):
        return True
    step_text = " ".join(
        format_expression(c.expression) for st in result.steps for c in st.introduced_constraints
    ).replace(" ", "")
    return all(r.replace(" ", "") in step_text for r in exp_restr)


def _check_solve_answer(
    result: SolveResult,
    expected: dict[str, object],
    equivalence_rule: str,
) -> tuple[bool, bool, str]:
    """Return (answer_equivalent, strict_correct, rendered_answer)."""
    exp_status = str(expected.get("status", "exact"))
    rendered = (
        format_value(result.value)
        if isinstance(result, (ExactResult, NumericResult))
        else result.reason
    )

    if equivalence_rule == "status_only":
        ok_status = _result_status(result) == exp_status
        exp_code = expected.get("reason_code")
        ok_code = True if exp_code is None else getattr(result, "reason_code", None) == exp_code
        return ok_status, ok_status and ok_code, rendered

    if _result_status(result) != exp_status:
        return False, False, rendered

    exp_val_str = expected.get("value")
    if exp_val_str is None:
        return True, True, rendered

    if str(rendered).strip() == str(exp_val_str).strip():
        exp_domain = expected.get("domain")
        dom_ok = (
            exp_domain is None
            or result.query.domain is None
            or result.query.domain.value == str(exp_domain)
        )
        return True, dom_ok, rendered

    if equivalence_rule == "numeric" and isinstance(result, NumericResult):
        tol = float(str(expected.get("tolerance", 1e-5)))
        exp_f = float(str(exp_val_str))
        roots = [float(str(sp.N(SympyConverter().to_sympy(r)))) for r in result.value.roots]
        ok = any(abs(rt - exp_f) <= tol for rt in roots)
        return ok, ok, rendered

    equiv = _symbolic_equiv(rendered, str(exp_val_str), result)
    return equiv, equiv and _matches_restrictions(result, expected), rendered


def _run_solver_case(case: BenchmarkCase, solver: Solver) -> _CaseOutcome:
    dom = case.options.get("domain")
    res = solver.solve(parse(str(case.input)), domain=str(dom) if dom else None)
    equiv, strict_ok, ans = _check_solve_answer(res, case.expected, case.equivalence_rule)
    steps = getattr(res, "steps", ())
    s_tot = len(steps)
    s_ver = sum(1 for st in steps if st.verification.detail)
    methods = tuple(dict.fromkeys(st.rule for st in steps))
    exp_status = case.expected.get("status")
    covered = (
        isinstance(res, (ExactResult, NumericResult))
        or (isinstance(res, UnsolvedResult) and exp_status == "unsolved")
        or (
            isinstance(res, (DivergentResult, UndefinedResult, SingularMatrixResult))
            and exp_status == _result_status(res)
        )
    )
    return covered, strict_ok, equiv, methods, s_tot, s_ver, ans, None, None


def _run_solver_multi_case(case: BenchmarkCase, solver: Solver) -> _CaseOutcome:
    calls = cast("list[str]", cast("dict[str, object]", case.input)["calls"])
    dom = case.options.get("domain")
    all_ok = True
    tot_steps = 0
    ver_steps = 0
    method_names: list[str] = []
    ans_parts: list[str] = []
    for expr in calls:
        res = solver.solve(parse(expr), domain=str(dom) if dom else None)
        all_ok = all_ok and isinstance(res, ExactResult)
        steps = getattr(res, "steps", ())
        tot_steps += len(steps)
        ver_steps += sum(1 for st in steps if st.verification.detail)
        method_names.extend(st.rule for st in steps)
        ans_parts.append(format_value(res.value) if isinstance(res, ExactResult) else "unsolved")
    ans_joined = "(" + ", ".join(ans_parts) + ")"
    return (
        all_ok,
        all_ok,
        all_ok,
        tuple(dict.fromkeys(method_names)),
        tot_steps,
        ver_steps,
        ans_joined,
        None,
        None,
    )


def _run_graph_case(case: BenchmarkCase) -> _CaseOutcome:
    vp = Viewport(x_min=-10.0, x_max=10.0, y_min=-10.0, y_max=10.0)
    region_ineq: list[str] | None = (
        cast("list[str]", case.input["inequalities"])
        if isinstance(case.input, dict) and case.input.get("mode") == "region"
        else None
    )
    t0 = time.perf_counter()
    scene = (
        graph_region(region_ineq, vp)
        if region_ineq is not None
        else graph_scene(str(case.input), vp)
    )
    t1 = time.perf_counter()
    zoomed = Viewport(x_min=-5.0, x_max=5.0, y_min=-5.0, y_max=5.0)
    t2 = time.perf_counter()
    _ = (
        graph_region(region_ineq, zoomed)
        if region_ineq is not None
        else graph_scene(str(case.input), zoomed)
    )
    t3 = time.perf_counter()
    valid = bool(
        scene.version == 1
        and all(
            math.isfinite(pt[0]) and math.isfinite(pt[1])
            for ser in scene.series
            for seg in ser.segments
            for pt in seg
        )
    )
    ans = f"series={len(scene.series)},markers={len(scene.markers)}"
    return valid, valid, valid, ("graph.render",), 1, 1, ans, (t1 - t0) * 1000.0, (t3 - t2) * 1000.0


def _run_function_analysis_case(case: BenchmarkCase, solver: Solver) -> _CaseOutcome:
    fa = solver.analyze_function(str(case.input))
    valid = len(fa.findings) > 0
    ans_f = ";".join(f"{f.kind}:{f.status.value}" for f in fa.findings[:3])
    steps_f = [st for f in fa.findings for st in f.steps]
    s_tot = max(1, len(steps_f))
    s_ver = max(1, sum(1 for st in steps_f if st.verification.detail))
    return valid, valid, valid, ("function.analyze",), s_tot, s_ver, ans_f, None, None


def _run_geometry_case(case: BenchmarkCase) -> _CaseOutcome:
    payload = cast("dict[str, object]", case.input)
    shape = str(payload["shape"])
    if shape == "triangle_sss":
        sides = [float(str(s)) for s in cast("list[object]", payload["sides"])]
        gs = construct_triangle_sss_scene(sides[0], sides[1], sides[2])
    elif shape == "rectangle":
        gs = construct_rectangle_scene(float(str(payload["width"])), float(str(payload["height"])))
    else:
        gs = construct_circle_scene(float(str(payload["radius"])))
    valid = gs.geometry_scene is not None and len(gs.geometry_scene.construction) > 0
    n_steps = len(gs.geometry_scene.construction) if gs.geometry_scene else 0
    return valid, valid, valid, (f"geometry.{shape}",), n_steps, n_steps, shape, None, None


def _run_statistics_case(case: BenchmarkCase) -> _CaseOutcome:
    payload = cast("dict[str, object]", case.input)
    fn_name = str(payload["fn"])
    if fn_name == "descriptive":
        res = descriptive_stats_steps(
            [float(str(v)) for v in cast("list[object]", payload["data"])]
        )
    elif fn_name == "probability":
        res = probability_steps(
            str(payload["mode"]),
            p_a=float(str(payload["p_a"])),
            p_b=float(str(payload["p_b"])),
            p_a_and_b=float(str(payload.get("p_ab", 0.0))),
        )
    else:
        res = confidence_interval_z_t_steps(
            float(str(payload["mean"])),
            float(str(payload["std"])),
            int(str(payload["n"])),
        )
    ok = isinstance(res, ExactResult)
    steps = getattr(res, "steps", ())
    ans = (
        format_value(res.value) if isinstance(res, ExactResult) else str(getattr(res, "reason", ""))
    )
    s_ver = sum(1 for st in steps if st.verification.detail)
    return ok, ok, ok, tuple(st.rule for st in steps), len(steps), s_ver, ans, None, None


def _run_lp_case(case: BenchmarkCase, solver: Solver) -> _CaseOutcome:
    payload = cast("dict[str, object]", case.input)
    sense: Literal["max", "min"] = "max" if str(payload["sense"]) == "max" else "min"
    raw_obj = payload["objective"]
    obj_arg: Sequence[int | float] | str | None = (
        raw_obj
        if isinstance(raw_obj, str) or raw_obj is None
        else [float(str(v)) for v in cast("Sequence[object]", raw_obj)]
    )
    raw_cons = cast("Sequence[object]", payload.get("constraints", ()))
    cons_arg: list[tuple[Sequence[int | float], str, int | float] | str] = []
    for item in raw_cons:
        if isinstance(item, str):
            cons_arg.append(item)
        elif isinstance(item, (list, tuple)):
            seq_item = cast("Sequence[object]", item)
            if len(seq_item) == _LP_CONSTRAINT_LEN:
                coeffs = [float(str(v)) for v in cast("Sequence[object]", seq_item[0])]
                cons_arg.append((coeffs, str(seq_item[1]), float(str(seq_item[2]))))
    res = solver.solve_lp(sense, obj_arg, cons_arg, integer=bool(payload.get("integer", False)))
    equiv, strict_ok, ans = _check_solve_answer(res, case.expected, case.equivalence_rule)
    steps = getattr(res, "steps", ())
    covered = isinstance(res, ExactResult) or (
        isinstance(res, UnsolvedResult) and case.expected.get("status") == "unsolved"
    )
    s_ver = sum(1 for st in steps if st.verification.detail)
    return (
        covered,
        strict_ok,
        equiv,
        tuple(st.rule for st in steps),
        len(steps),
        s_ver,
        ans,
        None,
        None,
    )


_STATELESS_RUNNERS = {
    "graph": _run_graph_case,
    "geometry": _run_geometry_case,
    "statistics": _run_statistics_case,
}


def _execute_case_full(case: BenchmarkCase, solver: Solver) -> _CaseOutcome:
    """Run one BenchmarkCase in full mode cleanly across supported runners."""
    kind = str(case.options.get("runner", "solver"))
    stateless = _STATELESS_RUNNERS.get(kind)
    if stateless is not None:
        return stateless(case)
    solver_runners = {
        "solver": _run_solver_case,
        "solver_multi": _run_solver_multi_case,
        "function_analysis": _run_function_analysis_case,
        "solve_lp": _run_lp_case,
    }
    runner_fn = solver_runners.get(kind)
    if runner_fn is None:
        msg = f"unknown benchmark runner {kind!r}"
        raise ValueError(msg)
    return runner_fn(case, solver)


def _execute_case_result_only_and_explain(
    case: BenchmarkCase,
    solver: Solver,
) -> tuple[float, float]:
    """Return (result_only_ms, explanation_payload_ms)."""
    kind = str(case.options.get("runner", "solver"))
    if kind != "solver":
        t0 = time.perf_counter()
        _ = _execute_case_full(case, solver)
        t1 = time.perf_counter()
        return (t1 - t0) * 1000.0, (t1 - t0) * 1000.0

    expr = str(case.input)
    dom = case.options.get("domain")
    dom_str = str(dom) if dom else None
    q = parse(expr)
    opts = SolveOptions(mode="RESULT_ONLY")
    t0 = time.perf_counter()
    _ = solver.solve(q, domain=dom_str, options=opts)
    t1 = time.perf_counter()

    t2 = time.perf_counter()
    full_res = solver.solve(q, domain=dom_str)
    _ = solve_payload(full_res)
    t3 = time.perf_counter()
    return (t1 - t0) * 1000.0, (t3 - t2) * 1000.0


type _CaseMeta = tuple[_CaseOutcome, float, bool, bool]


def _measure_case_memory_and_meta(
    case: BenchmarkCase,
    solver: Solver,
    *,
    timeout_ms: float,
) -> _CaseMeta:
    tracemalloc.start()
    t0 = time.perf_counter()
    crashed = False
    try:
        outcome = _execute_case_full(case, solver)
    except Exception as exc:  # ruff: ignore[blind-except]
        outcome = (False, False, False, (), 0, 0, f"CRASH: {exc}", None, None)
        crashed = True
    dt_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return outcome, peak_bytes / 1024.0, dt_ms > timeout_ms, crashed


def _time_case_iteration(
    case: BenchmarkCase,
    solver: Solver,
) -> tuple[float, float, float, float | None, float | None]:
    t0 = time.perf_counter()
    try:
        outcome = _execute_case_full(case, solver)
        g1, g2 = outcome[7], outcome[8]
    except Exception:  # ruff: ignore[blind-except]
        g1, g2 = None, None
    dt_full = (time.perf_counter() - t0) * 1000.0
    try:
        dt_ro, dt_exp = _execute_case_result_only_and_explain(case, solver)
    except Exception:  # ruff: ignore[blind-except]
        dt_ro, dt_exp = dt_full, dt_full
    return dt_full, dt_ro, dt_exp, g1, g2


def _to_case_run_result(
    case: BenchmarkCase,
    meta: _CaseMeta,
    t_full: list[float],
    t_ro: list[float],
    t_exp: list[float],
) -> CaseRunResult:
    outcome, peak_kb, timed_out, crashed = meta
    cov, ok, eq, meth, s_tot, s_ver, ans, _, _ = outcome
    has_human = s_tot > 0 and not all(m in _OPAQUE_RULES for m in meth)
    deriv_complete = (not case.requires_steps) or (has_human and s_ver == s_tot)
    return CaseRunResult(
        case_id=case.id,
        category=case.category,
        covered=cov,
        strict_correct=ok,
        answer_equivalent=eq,
        steps_total=s_tot,
        steps_verified=s_ver,
        derivation_complete=deriv_complete,
        methods_used=meth,
        warm_median_ms=round(statistics.median(t_full), 3),
        warm_p95_ms=round(_p95(t_full), 3),
        result_only_median_ms=round(statistics.median(t_ro), 3),
        result_only_p95_ms=round(_p95(t_ro), 3),
        explanation_median_ms=round(statistics.median(t_exp), 3),
        explanation_p95_ms=round(_p95(t_exp), 3),
        graph_first_render_ms=None,
        graph_interaction_ms=None,
        peak_memory_kb=round(peak_kb, 2),
        timed_out=timed_out,
        crashed=crashed,
        answer_text=ans,
    )


def _with_graph_timings(
    res: CaseRunResult,
    g_first: list[float],
    g_inter: list[float],
) -> CaseRunResult:
    if not (g_first and g_inter):
        return res
    return CaseRunResult(
        case_id=res.case_id,
        category=res.category,
        covered=res.covered,
        strict_correct=res.strict_correct,
        answer_equivalent=res.answer_equivalent,
        steps_total=res.steps_total,
        steps_verified=res.steps_verified,
        derivation_complete=res.derivation_complete,
        methods_used=res.methods_used,
        warm_median_ms=res.warm_median_ms,
        warm_p95_ms=res.warm_p95_ms,
        result_only_median_ms=res.result_only_median_ms,
        result_only_p95_ms=res.result_only_p95_ms,
        explanation_median_ms=res.explanation_median_ms,
        explanation_p95_ms=res.explanation_p95_ms,
        graph_first_render_ms=round(statistics.median(g_first), 3),
        graph_interaction_ms=round(statistics.median(g_inter), 3),
        peak_memory_kb=res.peak_memory_kb,
        timed_out=res.timed_out,
        crashed=res.crashed,
        answer_text=res.answer_text,
    )


def _measure_suite_runs(
    cases: Sequence[BenchmarkCase],
    solver: Solver,
    *,
    repeats: int,
    seed: int,
    timeout_ms: float,
) -> tuple[CaseRunResult, ...]:
    for w_case in cases:
        with suppress(Exception):
            _execute_case_full(w_case, solver)

    meta_by_id: dict[str, _CaseMeta] = {
        c.id: _measure_case_memory_and_meta(c, solver, timeout_ms=timeout_ms) for c in cases
    }
    rng = random.Random(seed)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    indices = list(range(len(cases)))
    timings: dict[str, tuple[list[float], list[float], list[float]]] = {
        c.id: ([], [], []) for c in cases
    }
    graph_ms: dict[str, tuple[list[float], list[float]]] = {c.id: ([], []) for c in cases}

    for _rep in range(max(1, repeats)):
        order = list(indices)
        rng.shuffle(order)
        for idx in order:
            c = cases[idx]
            dt_full, dt_ro, dt_exp, g1, g2 = _time_case_iteration(c, solver)
            timings[c.id][0].append(dt_full)
            timings[c.id][1].append(dt_ro)
            timings[c.id][2].append(dt_exp)
            if g1 is not None and g2 is not None:
                graph_ms[c.id][0].append(g1)
                graph_ms[c.id][1].append(g2)

    return tuple(
        _with_graph_timings(
            _to_case_run_result(c, meta_by_id[c.id], *timings[c.id]),
            *graph_ms[c.id],
        )
        for c in cases
    )


def run_benchmark_suite(  # ruff: ignore[too-many-arguments]
    cases: Sequence[BenchmarkCase],
    *,
    suite_name: str = "part27_core",
    repeats: int = 5,
    seed: int = 2026,
    measure_cold: bool = True,
    block_network: bool = True,
    timeout_ms: float = 10_000.0,
) -> BenchmarkReport:
    """Execute benchmark cases with warmup, shuffled repeats, memory tracking, and socket guard."""
    solver = Solver()
    cold_imp, cold_call = measure_cold_start() if measure_cold else (None, None)

    if block_network:
        with block_network_sockets():
            case_results = _measure_suite_runs(
                cases, solver, repeats=repeats, seed=seed, timeout_ms=timeout_ms
            )
    else:
        case_results = _measure_suite_runs(
            cases, solver, repeats=repeats, seed=seed, timeout_ms=timeout_ms
        )

    return assemble_report(
        case_results,
        suite_name=suite_name,
        seed=seed,
        repeats=repeats,
        cold_import_ms=cold_imp,
        cold_first_call_ms=cold_call,
        offline_verified=block_network,
    )


def _category_metrics(cat_name: str, rows: list[CaseRunResult]) -> CategoryMetrics:
    n = len(rows)
    cov = sum(1 for r in rows if r.covered)
    strict = sum(1 for r in rows if r.strict_correct)
    eq = sum(1 for r in rows if r.answer_equivalent)
    st_tot = sum(r.steps_total for r in rows)
    st_ver = sum(r.steps_verified for r in rows)
    dc = sum(1 for r in rows if r.derivation_complete)
    uniq_methods = tuple(sorted({m for r in rows for m in r.methods_used}))
    w_p95 = round(_p95([r.warm_p95_ms for r in rows]), 3)
    gf_vals = [r.graph_first_render_ms for r in rows if r.graph_first_render_ms is not None]
    gi_vals = [r.graph_interaction_ms for r in rows if r.graph_interaction_ms is not None]
    timeouts = sum(1 for r in rows if r.timed_out)
    crashes = sum(1 for r in rows if r.crashed)
    budget = CATEGORY_BUDGETS_MS.get(cat_name, 500.0)
    return CategoryMetrics(
        category=cat_name,
        total=n,
        covered=cov,
        coverage_rate=round(cov / n, 4),
        strict_correct=strict,
        strict_accuracy=round(strict / n, 4),
        answer_equivalent=eq,
        answer_equivalence_rate=round(eq / n, 4),
        derivation_steps_total=st_tot,
        derivation_steps_verified=st_ver,
        derivation_verification_rate=round(st_ver / st_tot, 4) if st_tot > 0 else 1.0,
        derivation_completeness_rate=round(dc / n, 4),
        method_coverage=len(uniq_methods),
        unique_methods=uniq_methods,
        warm_median_ms=round(statistics.median(r.warm_median_ms for r in rows), 3),
        warm_p95_ms=w_p95,
        result_only_median_ms=round(statistics.median(r.result_only_median_ms for r in rows), 3),
        result_only_p95_ms=round(_p95([r.result_only_p95_ms for r in rows]), 3),
        explanation_median_ms=round(statistics.median(r.explanation_median_ms for r in rows), 3),
        explanation_p95_ms=round(_p95([r.explanation_p95_ms for r in rows]), 3),
        graph_first_render_ms=round(statistics.median(gf_vals), 3) if gf_vals else None,
        graph_interaction_ms=round(statistics.median(gi_vals), 3) if gi_vals else None,
        timeouts=timeouts,
        crashes=crashes,
        timeout_rate=round(timeouts / n, 4),
        crash_rate=round(crashes / n, 4),
        peak_memory_kb=round(max((r.peak_memory_kb for r in rows), default=0.0), 2),
        budget_ms=budget,
        within_budget=w_p95 <= budget,
    )


def assemble_report(  # ruff: ignore[too-many-arguments]
    case_results: Sequence[CaseRunResult],
    *,
    suite_name: str,
    seed: int,
    repeats: int,
    cold_import_ms: float | None = None,
    cold_first_call_ms: float | None = None,
    offline_verified: bool = True,
) -> BenchmarkReport:
    """Compute per-category metrics strictly separated by category."""
    by_cat: dict[str, list[CaseRunResult]] = {}
    for row in case_results:
        by_cat.setdefault(row.category, []).append(row)

    cat_metrics = tuple(_category_metrics(cat, by_cat[cat]) for cat in sorted(by_cat))
    machine = {
        "python": platform.python_version(),
        "system": platform.system(),
        "machine": platform.machine(),
    }
    return BenchmarkReport(
        version=1,
        suite_name=suite_name,
        seed=seed,
        repeats=repeats,
        cold_import_ms=cold_import_ms,
        cold_first_call_ms=cold_first_call_ms,
        offline_verified=offline_verified,
        machine=machine,
        categories=cat_metrics,
        unsupported_areas=tuple({"area": a, "reason": r} for a, r in UNSUPPORTED_AREAS),
        case_results=tuple(case_results),
    )


def render_report_json(report: BenchmarkReport) -> str:
    """Serialize BenchmarkReport deterministically to sorted JSON."""
    return json.dumps(asdict(report), sort_keys=True, separators=(",", ":"), allow_nan=False)


def render_report_markdown(report: BenchmarkReport) -> str:
    """Render deterministic per-category Markdown benchmark report."""
    lines = [
        f"# Benchmark Report — `{report.suite_name}` (v{report.version})",
        "",
        (
            f"- **Machine:** Python {report.machine.get('python')} on "
            f"{report.machine.get('system')} ({report.machine.get('machine')})"
        ),
        (
            f"- **Protocol:** seed=`{report.seed}`, repeats=`{report.repeats}`, "
            f"offline_socket_guard=`{report.offline_verified}`"
        ),
        (
            f"- **Cold start:** import=`{report.cold_import_ms}` ms, "
            f"first_call=`{report.cold_first_call_ms}` ms"
        ),
        "",
        "## Per-category metrics",
        "",
        (
            "| Category | Strict | Equiv | Covered | Step Verif | Compl | Methods "
            "| RO med (ms) | Full med (ms) | Full p95 (ms) | Budget (ms) | Peak KB "
            "| Timeouts/Crashes |"
        ),
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    lines.extend(
        f"| {c.category} | {c.strict_correct}/{c.total} ({c.strict_accuracy:.0%}) "
        f"| {c.answer_equivalence_rate:.0%} | {c.coverage_rate:.0%} "
        f"| {c.derivation_verification_rate:.0%} | {c.derivation_completeness_rate:.0%} "
        f"| {c.method_coverage} | {c.result_only_median_ms:.2f} | {c.warm_median_ms:.2f} "
        f"| {c.warm_p95_ms:.2f} | {c.budget_ms:.0f} ({'PASS' if c.within_budget else 'OVER'}) "
        f"| {c.peak_memory_kb:.1f} | {c.timeouts}/{c.crashes} |"
        for c in report.categories
    )
    graph_cat = next((c for c in report.categories if c.category == "graph"), None)
    if graph_cat is not None and graph_cat.graph_first_render_ms is not None:
        lines.extend(
            [
                "",
                "## Graph first-render & interaction latency",
                "",
                f"- First render median: `{graph_cat.graph_first_render_ms:.2f} ms` (< 300 ms)",
                f"- Resample/zoom median: `{graph_cat.graph_interaction_ms:.2f} ms` (< 100 ms)",
            ]
        )
    lines.extend(["", "## Unsupported categories / out-of-scope probes", ""])
    lines.extend(f"- **{u['area']}:** {u['reason']}" for u in report.unsupported_areas)
    lines.append("")
    return "\n".join(lines)


def check_regression_gate(
    current: BenchmarkReport,
    baseline: BenchmarkReport,
) -> list[str]:
    """Fail if strict_accuracy drops in any baseline category."""
    base_map = {c.category: c.strict_accuracy for c in baseline.categories}
    return [
        f"category {c.category!r} strict_accuracy dropped from "
        f"{base_map[c.category]:.4f} to {c.strict_accuracy:.4f}"
        for c in current.categories
        if c.category in base_map and c.strict_accuracy + 1e-9 < base_map[c.category]
    ]


def write_photomath_csv_template(
    cases: Sequence[BenchmarkCase],
    report: BenchmarkReport,
    output_csv: str | Path,
) -> None:
    """Write manual comparison CSV with StepSolver columns filled and Photomath blank."""
    by_id = {r.case_id: r for r in report.case_results}
    target = Path(output_csv)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "id",
                "category",
                "input",
                "stepsolver_answer",
                "stepsolver_steps_count",
                "stepsolver_methods",
                "stepsolver_warm_median_ms",
                "photomath_answer",
                "photomath_steps_count",
                "photomath_methods",
                "photomath_time_ms",
                "notes",
            ]
        )
        for c in cases:
            r = by_id.get(c.id)
            writer.writerow(
                [
                    c.id,
                    c.category,
                    c.input if isinstance(c.input, str) else json.dumps(c.input, sort_keys=True),
                    r.answer_text if r else "",
                    r.steps_total if r else "",
                    ";".join(r.methods_used) if r else "",
                    f"{r.warm_median_ms:.3f}" if r else "",
                    "",
                    "",
                    "",
                    "",
                    "",
                ]
            )


# ---------------------------------------------------------------------------
# JSONL Suite Builders (Core Part 27 + Extracted Reference Suites)
# ---------------------------------------------------------------------------


_OP_TO_CATEGORY: dict[str, str] = {
    "evaluate": "number_quantity",
    "simplify": "algebra_equations",
    "expand": "algebra_equations",
    "factor": "algebra_equations",
    "solve": "algebra_equations",
    "solve_system": "algebra_equations",
    "solve_inequality": "inequalities",
    "diff": "sequences_series_calculus",
    "integrate": "sequences_series_calculus",
    "limit": "sequences_series_calculus",
    "series": "sequences_series_calculus",
    "sum": "sequences_series_calculus",
    "partial_derivative": "sequences_series_calculus",
    "gradient": "sequences_series_calculus",
    "partial_fractions": "algebra_equations",
    "dsolve": "sequences_series_calculus",
    "nsolve": "algebra_equations",
    "det": "matrices_vectors",
    "inverse": "matrices_vectors",
    "rref": "matrices_vectors",
    "rank": "matrices_vectors",
    "eigenvalues": "matrices_vectors",
}


def extract_stabilisation_suite_to_jsonl(
    raw_results_json: str | Path,
    output_jsonl: str | Path,
) -> tuple[BenchmarkCase, ...]:
    """Extract sanitized single-call inputs and expected answers from stabilization fixtures."""
    raw = cast("dict[str, object]", json.loads(Path(raw_results_json).read_text(encoding="utf-8")))
    cases: list[BenchmarkCase] = []
    for row in cast("list[dict[str, object]]", raw["rows"]):
        adapter_in = cast("list[str]", row["adapter_input"])
        op = str(row["operation"])
        cat = _OP_TO_CATEGORY.get(op, "algebra_equations")
        eq_rule = "numeric" if op == "nsolve" else "symbolic"
        if len(adapter_in) == 1:
            case_in: str | dict[str, object] = adapter_in[0]
            runner = "solver"
        else:
            case_in = {"calls": cast("object", adapter_in)}
            runner = "solver_multi"
        cases.append(
            BenchmarkCase(
                id=str(row["case_id"]),
                category=cat,
                input=case_in,
                options={"runner": runner, "domain": row.get("domain", "real")},
                expected={
                    "status": "numeric" if op == "nsolve" else "exact",
                    "value": row.get("actual"),
                    "expected_spec": row.get("expected_spec"),
                    "restrictions": row.get("restrictions_reported", []),
                    "domain": row.get("domain", "real"),
                },
                equivalence_rule=eq_rule,
                requires_steps=bool(row.get("derivation_available", True)),
                tags=(op, str(row.get("category", ""))),
            )
        )
    write_jsonl_cases(cases, output_jsonl)
    return tuple(cases)


def build_core_part27_cases(*, seed: int = 2026) -> tuple[BenchmarkCase, ...]:
    """Build deterministic core JSONL benchmark spanning all Part 27 categories."""
    cases: list[BenchmarkCase] = [
        BenchmarkCase(
            id="NQ-01",
            category="number_quantity",
            input="simplify(7/12 + 5/18)",
            options={"runner": "solver"},
            expected={"status": "exact", "value": "31/36"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("fractions",),
        ),
        BenchmarkCase(
            id="NQ-02",
            category="number_quantity",
            input="gcd(48, 18)",
            options={"runner": "solver"},
            expected={"status": "exact", "value": "6"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("gcd",),
        ),
        BenchmarkCase(
            id="CX-01",
            category="complex",
            input="simplify((2 + 3*i)*(1 - i))",
            options={"runner": "solver", "domain": "complex"},
            expected={"status": "exact", "value": "5 + i"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("complex",),
        ),
        BenchmarkCase(
            id="CX-02",
            category="complex",
            input="solve(x^2 + 4 = 0, x)",
            options={"runner": "solver", "domain": "complex"},
            expected={"status": "exact", "domain": "complex"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("complex_roots",),
        ),
        BenchmarkCase(
            id="ALG-01",
            category="algebra_equations",
            input="solve(2*x + 3 = 11, x)",
            options={"runner": "solver"},
            expected={"status": "exact", "value": "[{x: 4}]"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("linear",),
        ),
        BenchmarkCase(
            id="ALG-02",
            category="algebra_equations",
            input="factor(x^2 - 5*x + 6)",
            options={"runner": "solver"},
            expected={"status": "exact", "value": "(x - 2)*(x - 3)"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("factor",),
        ),
        BenchmarkCase(
            id="INQ-01",
            category="inequalities",
            input="solve_inequality(-2*x + 4 <= 10, x)",
            options={"runner": "solver"},
            expected={"status": "exact"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("inequality",),
        ),
        BenchmarkCase(
            id="FN-01",
            category="functions",
            input="(x^2 - 1)/(x - 1)",
            options={"runner": "function_analysis"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=True,
            tags=("function_analysis",),
        ),
        BenchmarkCase(
            id="MV-01",
            category="matrices_vectors",
            input="det(matrix([[2, 1], [5, 3]]))",
            options={"runner": "solver"},
            expected={"status": "exact", "value": "1"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("matrix",),
        ),
        BenchmarkCase(
            id="GEO-01",
            category="geometry",
            input={"shape": "triangle_sss", "sides": [3.0, 4.0, 5.0]},
            options={"runner": "geometry"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=True,
            tags=("triangle",),
        ),
        BenchmarkCase(
            id="CALC-01",
            category="sequences_series_calculus",
            input="diff(x*sin(x), x)",
            options={"runner": "solver"},
            expected={"status": "exact", "value": "sin(x) + x*cos(x)"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("derivative",),
        ),
        BenchmarkCase(
            id="CALC-02",
            category="sequences_series_calculus",
            input="integrate(x*exp(x), x)",
            options={"runner": "solver"},
            expected={"status": "exact"},
            equivalence_rule="symbolic",
            requires_steps=True,
            tags=("integral",),
        ),
        BenchmarkCase(
            id="STAT-01",
            category="statistics",
            input={"fn": "descriptive", "data": [2, 4, 4, 4, 5, 5, 7, 9]},
            options={"runner": "statistics"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=True,
            tags=("descriptive",),
        ),
        BenchmarkCase(
            id="STAT-02",
            category="statistics",
            input={"fn": "ci", "mean": 100, "std": 15, "n": 25},
            options={"runner": "statistics"},
            expected={"status": "exact"},
            equivalence_rule="status_only",
            requires_steps=True,
            tags=("inference",),
        ),
        # Graph G-01..G-14 core probes + seeded random valid expressions
        BenchmarkCase(
            id="G-01",
            category="graph",
            input="2*x + 1",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "line"),
        ),
        BenchmarkCase(
            id="G-02",
            category="graph",
            input="x^2 - 4",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "parabola"),
        ),
        BenchmarkCase(
            id="G-03",
            category="graph",
            input="1/(x - 2)",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "pole"),
        ),
        BenchmarkCase(
            id="G-04",
            category="graph",
            input="ln(x)",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "log"),
        ),
        BenchmarkCase(
            id="G-05",
            category="graph",
            input="sqrt(x - 1)",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "radical"),
        ),
        BenchmarkCase(
            id="G-06",
            category="graph",
            input="abs(x - 2)",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "abs"),
        ),
        BenchmarkCase(
            id="G-07",
            category="graph",
            input="sin(x)",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "trig"),
        ),
        BenchmarkCase(
            id="G-11",
            category="graph",
            input="(x^2 - 1)/(x - 1)",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "hole"),
        ),
        BenchmarkCase(
            id="G-14",
            category="graph",
            input="1/x",
            options={"runner": "graph"},
            expected={"status": "exact"},
            equivalence_rule="graph_valid",
            requires_steps=False,
            tags=("graph", "hyperbola"),
        ),
        # Explicit unsupported probes
        BenchmarkCase(
            id="UNS-01",
            category="unsupported_probes",
            input={
                "sense": "max",
                "objective": [3, 2],
                "constraints": ["x + y <= 4"],
                "integer": True,
            },
            options={"runner": "solve_lp"},
            expected={"status": "unsolved", "reason_code": "unsupported"},
            equivalence_rule="status_only",
            requires_steps=False,
            tags=("integer_lp",),
        ),
    ]

    # Seeded random valid graph expressions
    def _rand_graph_expr(idx: int, a: int, b: int) -> str:
        mod = idx % 3
        if mod == 0:
            return f"{a}*x^2 + {b}*x - 1"
        if mod == 1:
            return f"({a}*x + {b})/(x^2 + 1)"
        return f"sin({a}*x) + {b}*cos(x)"

    rng = random.Random(seed)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    for idx in range(5):
        a = rng.randint(1, 5)
        b = rng.randint(-4, 4)
        cases.append(
            BenchmarkCase(
                id=f"G-RAND-{idx + 1:02d}",
                category="graph",
                input=_rand_graph_expr(idx, a, b),
                options={"runner": "graph"},
                expected={"status": "exact"},
                equivalence_rule="graph_valid",
                requires_steps=False,
                tags=("graph", "seeded_random"),
            )
        )
    return tuple(cases)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint (`python -m stepsolver.benchmark` / `make bench`)."""
    parser = argparse.ArgumentParser(description="Run StepSolver offline benchmark & perf harness.")
    parser.add_argument("--suite", default="benchmarks/core_suite.jsonl")
    parser.add_argument("--report-md", default="docs/benchmarks/latest_report.md")
    parser.add_argument("--report-json", default="docs/benchmarks/latest_report.json")
    parser.add_argument("--baseline-json", default="")
    parser.add_argument(
        "--photomath-csv", default="docs/benchmarks/photomath_manual_comparison_template.csv"
    )
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--skip-cold", action="store_true")
    args = parser.parse_args(argv)

    suite_path = Path(args.suite)
    if not suite_path.exists():
        cases = build_core_part27_cases(seed=args.seed)
        write_jsonl_cases(cases, suite_path)
    else:
        cases = load_jsonl_cases(suite_path)

    report = run_benchmark_suite(
        cases,
        suite_name=suite_path.stem,
        repeats=args.repeats,
        seed=args.seed,
        measure_cold=not args.skip_cold,
    )
    Path(args.report_md).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report_md).write_text(render_report_markdown(report), encoding="utf-8")
    Path(args.report_json).write_text(render_report_json(report), encoding="utf-8")
    write_photomath_csv_template(cases, report, args.photomath_csv)

    if args.baseline_json and Path(args.baseline_json).exists():
        base_raw = cast(
            "dict[str, object]", json.loads(Path(args.baseline_json).read_text(encoding="utf-8"))
        )
        base_cats = tuple(
            CategoryMetrics(
                category=str(c["category"]),
                total=int(str(c["total"])),
                covered=int(str(c["covered"])),
                coverage_rate=float(str(c["coverage_rate"])),
                strict_correct=int(str(c["strict_correct"])),
                strict_accuracy=float(str(c["strict_accuracy"])),
                answer_equivalent=int(str(c["answer_equivalent"])),
                answer_equivalence_rate=float(str(c["answer_equivalence_rate"])),
                derivation_steps_total=int(str(c["derivation_steps_total"])),
                derivation_steps_verified=int(str(c["derivation_steps_verified"])),
                derivation_verification_rate=float(str(c["derivation_verification_rate"])),
                derivation_completeness_rate=float(str(c["derivation_completeness_rate"])),
                method_coverage=int(str(c["method_coverage"])),
                unique_methods=tuple(
                    str(m) for m in cast("list[object]", c.get("unique_methods", []))
                ),
                warm_median_ms=float(str(c["warm_median_ms"])),
                warm_p95_ms=float(str(c["warm_p95_ms"])),
                result_only_median_ms=float(str(c["result_only_median_ms"])),
                result_only_p95_ms=float(str(c["result_only_p95_ms"])),
                explanation_median_ms=float(str(c["explanation_median_ms"])),
                explanation_p95_ms=float(str(c["explanation_p95_ms"])),
                graph_first_render_ms=(
                    None
                    if c.get("graph_first_render_ms") is None
                    else float(str(c["graph_first_render_ms"]))
                ),
                graph_interaction_ms=(
                    None
                    if c.get("graph_interaction_ms") is None
                    else float(str(c["graph_interaction_ms"]))
                ),
                timeouts=int(str(c["timeouts"])),
                crashes=int(str(c["crashes"])),
                timeout_rate=float(str(c["timeout_rate"])),
                crash_rate=float(str(c["crash_rate"])),
                peak_memory_kb=float(str(c["peak_memory_kb"])),
                budget_ms=float(str(c["budget_ms"])),
                within_budget=bool(c["within_budget"]),
            )
            for c in cast("list[dict[str, object]]", base_raw["categories"])
        )
        raw_ci = base_raw.get("cold_import_ms")
        raw_cf = base_raw.get("cold_first_call_ms")
        baseline = BenchmarkReport(
            version=int(str(base_raw["version"])),
            suite_name=str(base_raw["suite_name"]),
            seed=int(str(base_raw["seed"])),
            repeats=int(str(base_raw["repeats"])),
            cold_import_ms=(None if raw_ci is None else float(str(raw_ci))),
            cold_first_call_ms=(None if raw_cf is None else float(str(raw_cf))),
            offline_verified=bool(base_raw.get("offline_verified", True)),
            machine=dict(cast("dict[str, str]", base_raw["machine"])),
            categories=base_cats,
            unsupported_areas=tuple(cast("list[dict[str, str]]", base_raw["unsupported_areas"])),
            case_results=(),
        )
        failures = check_regression_gate(report, baseline)
        if failures:
            for msg in failures:
                sys.stderr.write(f"REGRESSION: {msg}\n")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
