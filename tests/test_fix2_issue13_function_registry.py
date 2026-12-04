"""Fix Prompt 2 - Issue 13 tests: declarative FunctionSpec registry & combinatorics (test-first)."""

from __future__ import annotations

import math
import random
import re
from pathlib import Path

import pytest
import sympy as sp

from stepsolver import (
    ExactResult,
    Number,
    Operation,
    Query,
    ReasonCode,
    ScalarValue,
    SequenceValue,
    Solver,
    UnsolvedResult,
    format_ascii,
    format_latex,
    parse,
)
from stepsolver.functions import (
    FUNCTION_SPECS,
    MATHJSON_FUNCTION_HEADS,
    SUPPORTED_EXPRESSION_FUNCTION_NAMES,
)
from stepsolver.mathjson import expression_from_mathjson
from stepsolver.results import InlineMath
from stepsolver.sympy_conversion import SympyConverter

_SEED = 20261213
_REPO_ROOT = Path(__file__).resolve().parent.parent
_MIN_REGISTERED_FUNCTIONS = 34
_MIN_README_EXAMPLES = 5
_BOUNDARY_K_MIN = -2
_MIN_DERIVATION_STEPS = 2
_PASCAL_7_3_PLUS_7_4 = 70


def _oracle_comb(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    return math.comb(n, k)


def _oracle_perm(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    return math.perm(n, k)


def _to_sympy_val(res: ExactResult) -> sp.Basic:
    assert isinstance(res.value, ScalarValue)
    return SympyConverter().to_sympy(res.value.expression)


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("simplify(binomial(5, 2))", 10),
        ("sum(binomial(10, k), k, 0, 10)", 1024),
        ("simplify(permutations(10, 3))", 720),
        ("simplify(nPr(10, 3))", 720),
        ("simplify(combinations(10, 3))", 120),
        ("simplify(nCr(10, 3))", 120),
        ("simplify(choose(10, 3))", 120),
    ],
)
def test_reproduce_combinatorics_inside_expressions_and_sums(query: str, expected: int) -> None:
    """Issue 13 reproduce: combinatorics work inside simplify, sums, and expressions."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Expected ExactResult for {query}, got {res}"
    assert isinstance(res.value, ScalarValue)
    assert isinstance(res.value.expression, Number)
    assert res.value.expression.value == expected
    assert len(res.steps) >= 1
    assert all(
        s.rule not in {"Compute exact result", "Apply algebraic identities"} for s in res.steps
    )


def test_function_spec_registry_parity_across_pipeline() -> None:
    """FunctionSpec table stays in 1:1 parity across parser, converter, MathJSON, LaTeX."""
    converter = SympyConverter()
    assert len(FUNCTION_SPECS) >= _MIN_REGISTERED_FUNCTIONS
    seen_names: set[str] = set()
    for spec in FUNCTION_SPECS:
        assert spec.name not in seen_names
        seen_names.add(spec.name)
        assert spec.arity
        assert spec.sympy_name
        assert spec.description
        assert spec.real_domain_rule
        assert spec.name in SUPPORTED_EXPRESSION_FUNCTION_NAMES

        # Check all aliases are registered and accepted by parser + converter
        for fn_name in (spec.name, *spec.aliases):
            assert fn_name in SUPPORTED_EXPRESSION_FUNCTION_NAMES
            arity = spec.arity[0]
            sample_args = ", ".join(f"x{i + 1}" for i in range(arity))
            parsed_q = parse(f"simplify({fn_name}({sample_args}))")
            sym = converter.to_sympy(parsed_q.arguments[0])
            roundtrip_expr = converter.from_sympy(sym)
            # LaTeX renders without error using template rules
            latex_out = format_latex(parsed_q.arguments[0])
            assert latex_out
            assert "/bin/bash" not in latex_out
            assert "x1" in latex_out
            for idx in range(1, arity):
                assert f"x{idx + 1}" in latex_out
            assert roundtrip_expr is not None

        # MathJSON heads parity via public decoder
        for head in spec.mathjson_heads:
            assert MATHJSON_FUNCTION_HEADS[head] == spec.name
            decoded = expression_from_mathjson([head, *(["x"] * spec.arity[0])])
            assert str(decoded)


def test_readme_documented_functions_and_examples_parse() -> None:
    """Every canonical FunctionSpec name is documented in README.md and examples parse."""
    readme_text = (_REPO_ROOT / "README.md").read_text(encoding="utf-8")
    for spec in FUNCTION_SPECS:
        if spec.documented:
            assert spec.name in readme_text, f"{spec.name!r} missing from README.md"

    # Extract explicit query examples from Python/text snippets in README.md
    calls = re.findall(
        r'"((?:solve|factor|expand|simplify|integrate|limit|diff|dsolve|contour_integrate|nsolve)\([^"]+\))"',
        readme_text,
    )
    assert len(calls) >= _MIN_README_EXAMPLES
    for call_str in calls:
        parsed = parse(call_str)
        assert parsed.arguments


def test_combinatorics_numeric_matrix_and_large_values() -> None:
    """Numeric generalization across n <= 40, boundary k in [-2..n+2], and large values."""
    solver = Solver()
    for n in (0, 1, 2, 5, 10, 20, 40):
        for k in (-2, -1, 0, 1, n // 2, n - 1, n, n + 1, n + 2):
            if k < _BOUNDARY_K_MIN or k > n + 2:
                continue
            for fn, oracle in (
                ("binomial", _oracle_comb),
                ("combinations", _oracle_comb),
                ("permutations", _oracle_perm),
            ):
                res = solver.solve(f"simplify({fn}({n}, {k}))")
                assert isinstance(res, ExactResult), f"Failed {fn}({n}, {k}): {res}"
                assert isinstance(res.value, ScalarValue)
                assert isinstance(res.value.expression, Number)
                assert res.value.expression.value == oracle(n, k)

    big_comb = solver.solve("simplify(binomial(100, 50))")
    assert isinstance(big_comb, ExactResult)
    assert isinstance(big_comb.value, ScalarValue)
    assert isinstance(big_comb.value.expression, Number)
    assert big_comb.value.expression.value == math.comb(100, 50)

    big_perm = solver.solve("simplify(permutations(30, 15))")
    assert isinstance(big_perm, ExactResult)
    assert isinstance(big_perm.value, ScalarValue)
    assert isinstance(big_perm.value.expression, Number)
    assert big_perm.value.expression.value == math.perm(30, 15)


@pytest.mark.parametrize(
    ("query", "expected_sym"),
    [
        ("simplify(binomial(x + 1, 2) - binomial(x, 2))", "x"),
        ("simplify(factorial(x + 2)/factorial(x))", "(x + 1)*(x + 2)"),
        ("simplify(binomial(x, 2) + binomial(x, 3) - binomial(x + 1, 3))", "0"),
        ("simplify(binomial(x, 3) - combinations(x, 3))", "0"),
    ],
)
def test_combinatorics_symbolic_identities_and_cancellation(query: str, expected_sym: str) -> None:
    """Symbolic combinatorics & factorial identities simplify cleanly."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Failed {query}: {res}"
    expr = _to_sympy_val(res)
    target = sp.sympify(expected_sym, locals={"x": sp.Symbol("x", real=True)})
    assert sp.simplify(expr - target) == sp.Integer(0)


@pytest.mark.parametrize(
    ("query", "expected_sym"),
    [
        ("sum(binomial(10, k), k, 0, 10)", "1024"),
        ("sum((-1)^k * binomial(8, k), k, 0, 8)", "0"),
        ("sum(binomial(n, k), k, 0, n)", "2^n"),
        ("sum(k * binomial(n, k), k, 0, n)", "n * 2^(n - 1)"),
    ],
)
def test_combinatorics_inside_sums_with_binomial_theorem_steps(
    query: str,
    expected_sym: str,
) -> None:
    """Binomial sums evaluate cleanly with substantive derivation steps."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult), f"Failed {query}: {res}"
    expr = _to_sympy_val(res)
    n_sym = sp.Symbol("n", real=True)
    target = sp.sympify(expected_sym.replace("^", "**"), locals={"n": n_sym})
    assert sp.simplify(expr - target) == sp.Integer(0)
    assert len(res.steps) >= _MIN_DERIVATION_STEPS
    assert any(
        isinstance(part, InlineMath) for step in res.steps for part in step.explanation_parts
    )


def test_combinatorics_inside_equations_and_steps() -> None:
    """solve(binomial(x, 2) = 21, x) solves accurately and combinatorics simplify shows steps."""
    eq_res = Solver().solve("solve(binomial(x, 2) = 21, x)")
    assert isinstance(eq_res, ExactResult)
    assert isinstance(eq_res.value, SequenceValue)
    ascii_text = format_ascii(eq_res)
    assert "-6" in ascii_text
    assert "7" in ascii_text

    perm_res = Solver().solve("simplify(permutations(10, 3))")
    assert isinstance(perm_res, ExactResult)
    assert len(perm_res.steps) >= _MIN_DERIVATION_STEPS
    assert any(
        "10" in s.explanation or "falling" in s.rule.lower() or "factorial" in s.rule.lower()
        for s in perm_res.steps
    )

    sym_comb = Solver().solve("simplify(combinations(10, 8))")
    assert isinstance(sym_comb, ExactResult)
    assert len(sym_comb.steps) >= _MIN_DERIVATION_STEPS

    pascal = Solver().solve("simplify(binomial(7, 3) + binomial(7, 4))")
    assert isinstance(pascal, ExactResult)
    assert isinstance(pascal.value, ScalarValue)
    assert isinstance(pascal.value.expression, Number)
    assert pascal.value.expression.value == _PASCAL_7_3_PLUS_7_4


def test_seeded_random_combinatorics_property_against_math_oracle() -> None:
    """Property test: 60 random (n <= 40, k in -2..n+2) combinatorics & MathJSON round-trips."""
    rng = random.Random(_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    solver = Solver()
    for idx in range(60):
        n = rng.randint(0, 40)
        k = rng.randint(-2, n + 2)
        c_res = solver.solve(f"simplify(binomial({n}, {k}))")
        assert isinstance(c_res, ExactResult), f"seed={_SEED} idx={idx} n={n} k={k} failed: {c_res}"
        assert isinstance(c_res.value, ScalarValue)
        assert isinstance(c_res.value.expression, Number)
        assert c_res.value.expression.value == _oracle_comb(n, k)

        p_res = solver.solve(f"simplify(permutations({n}, {k}))")
        assert isinstance(p_res, ExactResult), f"seed={_SEED} idx={idx} perm n={n} k={k}: {p_res}"
        assert isinstance(p_res.value, ScalarValue)
        assert isinstance(p_res.value.expression, Number)
        assert p_res.value.expression.value == _oracle_perm(n, k)

    # Check MathJSON decoding -> ExactResult
    mj_expr = expression_from_mathjson(["Binomial", 12, 4])
    mj_q = Query(
        operation=Operation.SIMPLIFY,
        arguments=(mj_expr,),
        source="simplify(binomial(12, 4))",
    )
    mj_res = solver.solve(mj_q)
    assert isinstance(mj_res, ExactResult)
    assert isinstance(mj_res.value, ScalarValue)
    assert isinstance(mj_res.value.expression, Number)
    assert mj_res.value.expression.value == math.comb(12, 4)


@pytest.mark.parametrize(
    ("query", "expected_rc"),
    [
        ("simplify(binomial(5))", ReasonCode.UNSUPPORTED_ARGUMENT),
        ("simplify(permutations(5, 2, 1))", ReasonCode.UNSUPPORTED_ARGUMENT),
        ("simplify(combinations(5))", ReasonCode.UNSUPPORTED_ARGUMENT),
        ("simplify(unknown_comb(5, 2))", ReasonCode.UNSUPPORTED_FUNCTION),
    ],
)
def test_combinatorics_negative_controls(query: str, expected_rc: ReasonCode) -> None:
    """Bad arities or unknown combinatorics names return typed UnsolvedResult cleanly."""
    res = Solver().solve(query)
    assert isinstance(res, UnsolvedResult)
    assert res.reason_code == expected_rc


# >= 20 held-out probes written BEFORE implementing Issue 13
_ISSUE13_HELD_OUT_PROBES: list[tuple[str, int]] = [
    ("simplify(binomial(0, 0))", 1),
    ("simplify(binomial(0, 1))", 0),
    ("simplify(binomial(1, -1))", 0),
    ("simplify(binomial(12, 5))", 792),
    ("simplify(binomial(15, 0))", 1),
    ("simplify(binomial(15, 15))", 1),
    ("simplify(binomial(20, 18))", 190),
    ("simplify(combinations(8, 3))", 56),
    ("simplify(nCr(9, 4))", 126),
    ("simplify(choose(11, 2))", 55),
    ("simplify(permutations(7, 0))", 1),
    ("simplify(permutations(7, 1))", 7),
    ("simplify(permutations(7, 7))", 5040),
    ("simplify(permutations(4, 6))", 0),
    ("simplify(nPr(8, 3))", 336),
    ("simplify(binomial(6, 2) + binomial(6, 3))", 35),
    ("simplify(permutations(6, 2) / factorial(2))", 15),
    ("sum(binomial(6, k), k, 0, 6)", 64),
    ("sum((-1)^k * binomial(5, k), k, 0, 5)", 0),
    ("sum(k * binomial(6, k), k, 0, 6)", 192),
    ("simplify(binomial(25, 25))", 1),
    ("simplify(choose(14, 14))", 1),
]


@pytest.mark.parametrize(("query", "expected_val"), _ISSUE13_HELD_OUT_PROBES)
def test_issue13_held_out_probes(query: str, expected_val: int) -> None:
    """22 held-out probes written before implementing Issue 13."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult)
    assert isinstance(res.value, ScalarValue)
    assert isinstance(res.value.expression, Number)
    assert res.value.expression.value == expected_val
