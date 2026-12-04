"""Per-family latency and SymPy call-count profiler for StepSolver hotspots."""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

from stepsolver import Solver, clear_caches
from stepsolver.perf import count_sympy_calls

_FAMILY_SAMPLES: dict[str, tuple[str, ...]] = {
    "ode": (
        "dsolve(diff(y(x), x) = 2*x*y(x), y(x))",
        "dsolve(diff(y(x), x) + y(x)/x = 1/x^2, y(x))",
        "dsolve(diff(y(x), x) + y(x) = y(x)^2, y(x))",
        "dsolve(diff(y(x), x) = (x + y(x))/x, y(x))",
        "dsolve(diff(y(x), x, 2) + 2*diff(y(x), x) + y(x) = exp(-x), y(x))",
        "dsolve(diff(y(x), x, 2) - 4*diff(y(x), x) + 13*y(x) = 0, y(x))",
        "dsolve(x^2*diff(y(x), x, 2) - 3*x*diff(y(x), x) + 4*y(x) = 0, y(x))",
        "dsolve(diff(y(x), x, 3) = 6, y(x))",
    ),
    "sums": (
        "sum((-1)^k, k, 0, 99)",
        "sum(1/(k*(k + 1)), k, 1, 10)",
        "sum(1/(k*(k + 2)), k, 1, oo)",
        "sum(k^2, k, 1, n)",
        "sum(binomial(10, k), k, 0, 10)",
        "sum((-1)^k*binomial(8, k), k, 0, 8)",
        "sum((-1/3)^k, k, 0, oo)",
        "sum(1/2^k, k, 1, oo)",
    ),
    "integrals": (
        "integrate(1/(x*sqrt(x^2 - 1)), x)",
        "integrate(x*exp(x)*sin(x), x)",
        "integrate(exp(2*x)*cos(3*x), x)",
        "integrate(sec(3*x)^2, x)",
        "integrate(tanh(2*x), x)",
        "integrate(1/(x^2 + 4*x + 13), x)",
    ),
    "inequalities": (
        "solve_inequality((x^2 - 4)/(x + 1) >= 0, x)",
        "solve_inequality((x - 1)*(x + 3)/(x - 2) <= 0, x)",
        "solve_inequality(x^2 - 5*x + 6 > 0, x)",
        "solve_inequality(abs(2*x - 3) < 5, x)",
    ),
    "limits": (
        "limit(tanh(x), x, oo)",
        "limit(sin(3*x)/x, x, 0)",
        "limit((1 + 1/x)^x, x, oo)",
        "limit(x*(sqrt(x^2 + 4) - x), x, oo)",
    ),
}


def _percentile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, round(q * (len(sorted_vals) - 1)))
    return sorted_vals[idx]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Profile StepSolver hotspot families.")
    parser.add_argument("--jsonl", type=Path, help="Optional JSONL benchmark suite to profile.")
    args = parser.parse_args(argv)

    solver = Solver()
    solver.solve("simplify(1 + 1)")  # warm import

    print("Family         | N  | Med ms | p95 ms | Max ms | simplify | classify_ode | dsolve")
    print("-" * 80)
    for family, queries in _FAMILY_SAMPLES.items():
        latencies: list[float] = []
        tot_counts = {"simplify": 0, "classify_ode": 0, "dsolve": 0}
        for q in queries:
            clear_caches()
            t0 = time.perf_counter()
            with count_sympy_calls() as stats:
                solver.solve(q)
            latencies.append((time.perf_counter() - t0) * 1000.0)
            for k in tot_counts:
                tot_counts[k] += stats.counts[k]
        latencies.sort()
        print(
            f"{family:14s} | {len(queries):2d} | {statistics.median(latencies):6.1f} | "
            f"{_percentile(latencies, 0.95):6.1f} | {latencies[-1]:6.1f} | "
            f"{tot_counts['simplify']:8d} | {tot_counts['classify_ode']:12d} | {tot_counts['dsolve']:6d}"
        )

    if args.jsonl and args.jsonl.exists():
        rows = [json.loads(line) for line in args.jsonl.read_text().splitlines() if line.strip()]
        lats: list[float] = []
        for row in rows:
            clear_caches()
            t0 = time.perf_counter()
            solver.solve(row["input"], domain=row.get("options", {}).get("domain"))
            lats.append((time.perf_counter() - t0) * 1000.0)
        lats.sort()
        print(
            f"\nJSONL {args.jsonl.name}: n={len(lats)}, med={statistics.median(lats):.1f} ms, "
            f"p95={_percentile(lats, 0.95):.1f} ms, max={lats[-1]:.1f} ms"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
