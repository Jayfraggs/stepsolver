"""Fix Prompt 1 - Issue 7 tests: errors vs typed results contract (written test-first)."""

from __future__ import annotations

import json
import random
from typing import TYPE_CHECKING

import pytest

from stepsolver import (
    DivergentResult,
    ExactResult,
    NumericResult,
    ParseError,
    ReasonCode,
    SingularMatrixResult,
    Solver,
    UndefinedResult,
    UnsolvedResult,
    error_payload,
    explain,
    preview,
    solve,
)
from stepsolver.cli import main as cli_main

if TYPE_CHECKING:
    from stepsolver.results import SolveResult

_FUZZ_SEED = 20261204
_FUZZ_COUNT = 5_000
_CLI_PARSE_ERROR_EXIT = 2
_MIN_MUTATE_LEN = 2
_MUTATION_RATE = 0.4
_TYPED_RESULTS = (
    ExactResult,
    NumericResult,
    DivergentResult,
    UndefinedResult,
    SingularMatrixResult,
    UnsolvedResult,
)


def _assert_unsupported_fn(res: SolveResult, name: str) -> None:
    assert isinstance(res, UnsolvedResult)
    assert res.reason_code == ReasonCode.UNSUPPORTED_FUNCTION
    assert name in res.reason
    assert "docs/" in res.reason or "supported" in res.reason.lower()


def test_reason_code_str_enum_contains_all_contract_and_legacy_codes() -> None:
    """ReasonCode exposes all Issue 7 codes plus existing repo reason strings cleanly."""
    required = {
        "unsupported_function",
        "unsupported_operation",
        "unsupported_argument",
        "no_closed_form",
        "verification_failed",
        "domain_undecidable",
        "sign_undecidable",
        "zero_undecidable",
        "timeout",
        "limit_exceeded",
        "backend_error",
        "time_budget_exceeded",
        "invalid_arity",
        "dimension_mismatch",
        "invalid_matrix",
        "non_square_matrix",
        "inconclusive",
        "unsupported",
    }
    values = {member.value for member in ReasonCode}
    assert required.issubset(values)
    assert ReasonCode.UNSUPPORTED_FUNCTION.value == "unsupported_function"


@pytest.mark.parametrize(
    ("query", "bad_name"),
    [
        ("simplify(frobnicate(2))", "frobnicate"),
        ("frobnicate(x)", "frobnicate"),
        ("unknownfn(1, 2)", "unknownfn"),
        ("bogus(x + 1)", "bogus"),
        ("simplify(frobnicate2(2))", "frobnicate2"),
        ("simplify(frobnicate3(3 + 4*i))", "frobnicate3"),
        ("simplify(frobnicate4(3 + 4*i))", "frobnicate4"),
        ("simplify(frobnicate5(3 + 4*i))", "frobnicate5"),
        ("simplify(frobnicate6(-1 + i))", "frobnicate6"),
    ],
)
def test_reproduce_unsupported_functions_return_typed_unsolved_everywhere(
    query: str,
    bad_name: str,
) -> None:
    """Reproduce: Solver.solve/preview/explain and API wrappers never raise on unknown functions."""
    s = Solver()
    r1 = s.solve(query)
    _assert_unsupported_fn(r1, bad_name)

    r2 = solve(query)
    _assert_unsupported_fn(r2, bad_name)

    p = preview(query)
    assert p.status == "unsolved"
    assert p.reason_code == ReasonCode.UNSUPPORTED_FUNCTION

    e = explain(query)
    _assert_unsupported_fn(e, bad_name)


@pytest.mark.parametrize(
    ("query", "bad_name"),
    [
        ("simplify(frobnicate(x))", "frobnicate"),
        ("solve(frobnicate(x) = 0, x)", "frobnicate"),
        ("solve_inequality(frobnicate(x) < 1, x)", "frobnicate"),
        ("diff(frobnicate(x), x)", "frobnicate"),
        ("integrate(frobnicate(x), x)", "frobnicate"),
        ("integrate(x, x, frobnicate(0), 1)", "frobnicate"),
        ("integrate(x, x, 0, frobnicate(1))", "frobnicate"),
        ("limit(frobnicate(x), x, 0)", "frobnicate"),
        ("sum(frobnicate(k), k, 1, 5)", "frobnicate"),
        ("sum(k, k, frobnicate(1), 5)", "frobnicate"),
        ("product(frobnicate(k), k, 1, 5)", "frobnicate"),
        ("product(k, k, 1, frobnicate(5))", "frobnicate"),
        ("det(matrix([[frobnicate(1), 0], [0, 1]]))", "frobnicate"),
        ("dsolve(diff(y(x), x) = frobnicate(x), y(x))", "frobnicate"),
        ("simplify(sin(exp(frobnicate(x)))^2)", "frobnicate"),
        ("solve([frobnicate(x) = 1, x + y = 2], [x, y])", "frobnicate"),
    ],
)
def test_unknown_function_rejected_cleanly_in_every_syntactic_context(
    query: str,
    bad_name: str,
) -> None:
    """Unknown function names become UnsolvedResult in all expressions, bounds, and equations."""
    _assert_unsupported_fn(Solver().solve(query), bad_name)


@pytest.mark.parametrize(
    ("query", "bad_name", "expected_suggestion"),
    [
        ("simplify(Sin(1))", "Sin", "sin"),
        ("simplify(SIN(1))", "SIN", "sin"),
        ("simplify(arcsin(1/2))", "arcsin", "asin"),
        ("simplify(lg(10))", "lg", "log"),
        ("simplify(cosec(pi/6))", "cosec", "csc"),
        ("simplify(arcosh(2))", "arcosh", "acosh"),
        ("simplify(arccos(1/2))", "arccos", "acos"),
        ("simplify(arcsinh(1))", "arcsinh", "asinh"),
        ("simplify(sinn(1))", "sinn", "sin"),
        ("simplify(lgo(10))", "lgo", "log"),
    ],
)
def test_name_variants_include_helpful_suggestions(
    query: str,
    bad_name: str,
    expected_suggestion: str,
) -> None:
    """Name typos and unsupported spellings suggest close supported names cleanly."""
    res = Solver().solve(query)
    _assert_unsupported_fn(res, bad_name)
    assert isinstance(res, UnsolvedResult)
    assert expected_suggestion in res.reason.lower() or "alias" in res.reason.lower()


def test_documented_aliases_and_abstract_functions_preserved() -> None:
    """``ln`` alias and abstract ``f(x)`` in calculus/ODE contexts continue working."""
    ln_res = Solver().solve("simplify(ln(e))")
    assert isinstance(ln_res, ExactResult)
    ln_ascii = ln_res.to_payload().get("formatted_ascii")
    assert isinstance(ln_ascii, str)
    assert ln_ascii.endswith("Result: 1")

    diff_abs = Solver().solve("diff(f(x)^2, x)")
    assert isinstance(diff_abs, UnsolvedResult)
    assert diff_abs.reason_code == ReasonCode.NO_CLOSED_FORM

    diff_cancel = Solver().solve("diff(f(x) - f(x) + x^2, x)")
    assert isinstance(diff_cancel, ExactResult)

    ode_abs = Solver().solve("dsolve(diff(y(x), x) - y(x) = 0, y(x))")
    assert isinstance(ode_abs, ExactResult)


@pytest.mark.parametrize(
    "query",
    [
        "simplify(sin(1, 2))",
        "simplify(log())",
        "simplify(sin(matrix([[1, 2], [3, 4]])))",
        "det(5)",
        "diff(x)",
    ],
)
def test_arity_and_argument_type_mismatches_return_typed_unsolved(query: str) -> None:
    """Malformed call arity or argument types return UnsolvedResult(unsupported_argument)."""
    res = Solver().solve(query)
    assert isinstance(res, UnsolvedResult)
    assert res.reason_code in {ReasonCode.UNSUPPORTED_ARGUMENT, ReasonCode.INVALID_MATRIX}


def test_syntax_errors_raise_parse_error_and_cli_emits_structured_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Unparseable strings raise ParseError directly and emit structured error payload via CLI."""
    for bad in ("", "   ", "(1 + 2", "2 + * 3"):
        with pytest.raises(ParseError) as exc_info:
            Solver().solve(bad)
        payload = error_payload(
            "invalid_input", str(exc_info.value), position=exc_info.value.position
        )
        assert payload["ok"] is False
        err = payload["error"]
        assert isinstance(err, dict)
        assert err["position"] == exc_info.value.position

    rc = cli_main(["solve", "(1 + 2", "--json"])
    assert rc == _CLI_PARSE_ERROR_EXIT
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is False
    assert out["error"]["code"] == "parse_error"
    assert "position" in out["error"]


def test_length_and_nesting_depth_limits_return_limit_exceeded_without_recursion_error() -> None:
    """Oversized inputs return typed limit_exceeded instead of crashing with RecursionError."""
    long_expr = " + ".join(["1"] * 2500)
    deep_expr = "(" * 500 + "x" + ")" * 500
    deep_fn = "sin(" * 500 + "x" + ")" * 500

    for giant in (long_expr, deep_expr, deep_fn):
        res = Solver().solve(giant)
        assert isinstance(res, UnsolvedResult)
        assert res.reason_code == ReasonCode.LIMIT_EXCEEDED


@pytest.mark.parametrize(
    "query",
    [
        "simplify(2 + 2 = 4)",
        "simplify(x < 3)",
        "simplify(1 < 2)",
    ],
)
def test_relations_and_booleans_inside_simplify_succeed_without_crashing(query: str) -> None:
    """Relations/booleans inside simplify produce ExactResult."""
    res = Solver().solve(query)
    assert isinstance(res, ExactResult)


def test_fuzz_5000_grammar_mutations_only_parse_error_or_typed_result() -> None:
    """5,000 seeded random/mutated inputs never crash with raw Python exceptions."""
    rng = random.Random(_FUZZ_SEED)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    tokens = [
        "x",
        "y",
        "0",
        "1",
        "2",
        "-3",
        "pi",
        "e",
        "i",
        "+",
        "-",
        "*",
        "/",
        "^",
        "(",
        ")",
        "[",
        "]",
        ",",
        "=",
        "<",
        ">",
        "<=",
        ">=",
        "!=",
        "sin(",
        "cos(",
        "tan(",
        "log(",
        "ln(",
        "sqrt(",
        "abs(",
        "matrix(",
        "frobnicate(",
        "det(",
        "diff(",
        "integrate(",
        "solve(",
        "simplify(",
        "sign(",
        "conjugate(",
        " ",
        ";",
        "?",
        "'",
    ]
    solver = Solver()
    for idx in range(_FUZZ_COUNT):
        n = rng.randint(1, 14)
        sample = "".join(rng.choice(tokens) for _ in range(n))
        # Also apply random delete/swap/insert mutation
        if len(sample) > _MIN_MUTATE_LEN and rng.random() < _MUTATION_RATE:
            pos = rng.randrange(len(sample))
            op_kind = rng.choice(("del", "ins", "swap"))
            if op_kind == "del":
                sample = sample[:pos] + sample[pos + 1 :]
            elif op_kind == "ins":
                sample = sample[:pos] + rng.choice(tokens) + sample[pos:]
            else:
                j = rng.randrange(len(sample))
                chars = list(sample)
                chars[pos], chars[j] = chars[j], chars[pos]
                sample = "".join(chars)
        try:
            res = solver.solve(sample)
        except ParseError:
            continue
        except Exception as exc:  # ruff: ignore[blind-except] - assertion prints seed and input
            pytest.fail(
                f"Fuzz seed={_FUZZ_SEED} idx={idx} input={sample!r} raised "
                f"{type(exc).__name__}: {exc}"
            )
        assert isinstance(res, _TYPED_RESULTS), (
            f"Fuzz seed={_FUZZ_SEED} idx={idx} input={sample!r} returned {type(res)}"
        )


# >= 20 held-out probes written before implementation
_HELD_OUT_PROBES: list[tuple[str, str]] = [
    ("simplify(foobar(3))", "unsupported_function"),
    ("simplify(acosd(1))", "unsupported_function"),
    ("simplify(atan2(1, 2))", "unsupported_function"),
    ("simplify(ceil(3/2))", "unsupported_function"),
    ("simplify(floor(3/2))", "unsupported_function"),
    ("simplify(hypot(3, 4))", "unsupported_function"),
    ("simplify(deg(45))", "unsupported_function"),
    ("simplify(dms(30, 0, 0))", "unsupported_function"),
    ("solve(hermite(2, x) = 0, x)", "unsupported_function"),
    ("integrate(besselj(0, x), x)", "unsupported_function"),
    ("limit(zeta(x), x, 2)", "unsupported_function"),
    ("diff(polylog(2, x), x)", "unsupported_function"),
    ("simplify(cos())", "unsupported_argument"),
    ("simplify(tan(1, 2, 3))", "unsupported_argument"),
    ("simplify(exp(matrix([[1, 2], [3, 4]])))", "unsupported_argument"),
    ("inverse(matrix([[1, 2, 3], [4, 5, 6]]))", "non_square_matrix"),
    ("rref(7)", "invalid_matrix"),
    ("solve(x^2 = 1, 2)", "unsupported_argument"),
    ("integrate(x, 1)", "unsupported_argument"),
    ("diff(x^2, 3)", "unsupported_argument"),
    ("(" * 300 + "1" + ")" * 300, "limit_exceeded"),
    ("1+" * 4500 + "1", "limit_exceeded"),
]


@pytest.mark.parametrize(("query", "expected_code"), _HELD_OUT_PROBES)
def test_issue7_held_out_probes(query: str, expected_code: str) -> None:
    """Held-out probes verify typed failure codes without uncaught exceptions."""
    res = Solver().solve(query)
    assert isinstance(res, UnsolvedResult)
    assert res.reason_code == expected_code
