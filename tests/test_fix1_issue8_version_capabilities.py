"""Fix Prompt 1 - Issue 8 tests: version, __version__, and honest capabilities() (test-first)."""

from __future__ import annotations

import json
import tomllib
from dataclasses import asdict
from pathlib import Path
from typing import cast

import pytest

import stepsolver
from stepsolver import (
    SCHEMA_VERSION,
    ExactResult,
    ParseError,
    Solver,
    StepSolverError,
    UndefinedResult,
    format_ascii,
)
from stepsolver.isolated import DEFAULT_ISOLATED_LIMITS
from stepsolver.schemas import JSON_SCHEMAS

_REPO_ROOT = Path(__file__).resolve().parent.parent
_EXPECTED_FEATURE_COUNT = 41

_EXPECTED_41_FEATURES: tuple[str, ...] = (
    "arith",
    "fraction",
    "mixed_number",
    "power",
    "root",
    "percent",
    "pi_e",
    "infinity",
    "abs",
    "factorial",
    "inequality",
    "equation",
    "system",
    "log",
    "ln_exp",
    "trig",
    "trig_reciprocal",
    "trig_inverse",
    "hyperbolic",
    "hyperbolic_inverse",
    "degrees",
    "dms",
    "function_def",
    "sign",
    "list",
    "subscript",
    "sequence",
    "limit",
    "limit_one_sided",
    "derivative",
    "derivative_var",
    "derivative_nth",
    "integral",
    "integral_definite",
    "sum",
    "ode",
    "combinatorics",
    "complex",
    "conjugate",
    "matrix",
    "determinant",
)


def _check_probe(
    query: str,
    *,
    domain: str | None = None,
    expect_cls: type = ExactResult,
    expect_ascii_exact: str | None = None,
) -> bool:
    try:
        res = Solver().solve(query, domain=domain)
    except (StepSolverError, TypeError, ValueError):
        return False
    if not isinstance(res, expect_cls):
        return False
    if expect_ascii_exact is not None:
        last_line = format_ascii(res).splitlines()[-1]
        if last_line != f"Result: {expect_ascii_exact}":
            return False
    return True


# Every feature ID owns executable probes.
# A True flag requires ALL its probes to pass; a False flag requires >= 1 probe to fail.
_FEATURE_PROBES: dict[str, list[tuple[str, str | None, type, str | None]]] = {
    "arith": [("simplify(2 + 3 * 4)", None, ExactResult, "14")],
    "fraction": [("simplify(1/2 + 1/3)", None, ExactResult, "5/6")],
    "mixed_number": [("simplify(2 1/2)", None, ExactResult, "5/2")],
    "power": [
        ("simplify(2^5)", None, ExactResult, "32"),
        ("simplify((-8)^(1/3))", "real", ExactResult, "-2"),
    ],
    "root": [("simplify(root(27, 3))", None, ExactResult, "3")],
    "percent": [("simplify(25%)", None, ExactResult, "1/4")],
    "pi_e": [("simplify(cos(pi) + ln(e))", None, ExactResult, "0")],
    "infinity": [("limit(1/x, x, oo)", None, ExactResult, "0")],
    "abs": [("simplify(abs(-7))", None, ExactResult, "7")],
    "factorial": [
        ("simplify(5!)", None, ExactResult, "120"),
        ("simplify(factorial(-3))", None, UndefinedResult, None),
    ],
    "inequality": [
        ("solve(x^2 - 4 > 0, x)", None, ExactResult, None),
        ("solve(1 < x < 5, x)", None, ExactResult, None),
    ],
    "equation": [("solve(2*x - 6 = 0, x)", None, ExactResult, "[{x: 3}]")],
    "system": [("solve([x + y = 3, x - y = 1], [x, y])", None, ExactResult, "[{x: 2, y: 1}]")],
    "log": [
        ("simplify(log(100, 10))", None, ExactResult, "2"),
        ("simplify(log(-5))", "real", UndefinedResult, None),
    ],
    "ln_exp": [("simplify(ln(exp(3)))", None, ExactResult, "3")],
    "trig": [
        ("simplify(sin(pi/6))", None, ExactResult, "1/2"),
        ("simplify(tan(pi/2))", None, UndefinedResult, None),
    ],
    "trig_reciprocal": [
        # Canonical rationalized radical closed form delivered in Prompt 2
        ("simplify(sec(pi/12))", None, ExactResult, "sqrt(6) - sqrt(2)"),
    ],
    "trig_inverse": [
        ("simplify(asin(1/2))", None, ExactResult, "pi / 6"),
        ("simplify(asin(2))", "real", UndefinedResult, None),
    ],
    "hyperbolic": [
        # Exponential closed form for csch/coth delivered in Prompt 2
        ("simplify(coth(1))", None, ExactResult, "(e ^ 2 + 1) / (e ^ 2 - 1)"),
    ],
    "hyperbolic_inverse": [
        # Logarithmic closed forms delivered in Prompt 2
        ("simplify(asech(1/2))", None, ExactResult, "log(2 + sqrt(3))"),
    ],
    "degrees": [("simplify(sin(30 deg))", None, ExactResult, "1/2")],
    "dms": [("simplify(30d 15m 0s)", None, ExactResult, None)],
    "function_def": [("f(x) = x^2; f(3)", None, ExactResult, "9")],
    "sign": [("simplify(sign(-5))", None, ExactResult, "-1")],
    "list": [("simplify([1, 2, 3])", None, ExactResult, "[1, 2, 3]")],
    "subscript": [("simplify(x_1 + 2*x_1)", None, ExactResult, "3 * x_1")],
    "sequence": [("sequence_next([2, 4, 6, 8])", None, ExactResult, "10")],
    "limit": [("limit(sin(x)/x, x, 0)", None, ExactResult, "1")],
    "limit_one_sided": [("limit(1/x, x, 0, right)", None, ExactResult, "oo")],
    "derivative": [("diff(x^3, x)", None, ExactResult, "3 * x ^ 2")],
    "derivative_var": [("diff(t^2, t)", None, ExactResult, "2 * t")],
    "derivative_nth": [("diff(x^4, x, 2)", None, ExactResult, "12 * x ^ 2")],
    "integral": [("integrate(1/(x*sqrt(x^2 - 1)), x)", None, ExactResult, None)],
    "integral_definite": [("integrate(x, x, 0, 2)", None, ExactResult, "2")],
    "sum": [("sum(k, k, 1, 5)", None, ExactResult, "15")],
    "ode": [("dsolve(diff(y(x), x) = y(x), y(x))", None, ExactResult, "Eq(y(x), C1 * exp(x))")],
    "combinatorics": [("combinations(5, 2)", None, ExactResult, "10")],
    "complex": [("simplify((2 + i)*(3 - i))", None, ExactResult, "7 + i")],
    "conjugate": [("simplify(conjugate(3 + 4*i))", None, ExactResult, "3 - 4 * i")],
    "matrix": [("matrix([[1, 2], [3, 4]])", None, ExactResult, None)],
    "determinant": [("det(matrix([[1, 2], [3, 4]]))", None, ExactResult, "-2")],
}


def test_version_and_pyproject_metadata_match() -> None:
    """__version__ is 0.2.0 and matches pyproject.toml."""
    pyproject = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == "0.2.0"
    assert stepsolver.__version__ == "0.2.0"
    assert stepsolver.__version__ == pyproject["project"]["version"]
    assert SCHEMA_VERSION == 1


def test_capabilities_structure_limits_and_exact_feature_keys() -> None:
    """capabilities() reports schema_version, engine_version, limits, and all 41 feature keys."""
    caps = stepsolver.capabilities()
    assert set(caps.keys()) == {"schema_version", "engine_version", "limits", "features"}
    assert caps["schema_version"] == SCHEMA_VERSION
    assert caps["engine_version"] == stepsolver.__version__
    assert caps["limits"] == asdict(DEFAULT_ISOLATED_LIMITS)
    raw_features = caps["features"]
    assert isinstance(raw_features, dict)
    typed_raw = cast("dict[object, object]", raw_features)
    assert all(isinstance(k, str) and isinstance(v, bool) for k, v in typed_raw.items())
    features = cast("dict[str, bool]", raw_features)
    assert len(features) == _EXPECTED_FEATURE_COUNT
    assert tuple(features.keys()) == _EXPECTED_41_FEATURES


def test_capabilities_truthfulness_against_executable_probes() -> None:
    """Every true flag passes all probes; every false flag fails at least one probe."""
    caps = stepsolver.capabilities()
    raw_features = caps["features"]
    assert isinstance(raw_features, dict)
    typed_raw = cast("dict[object, object]", raw_features)
    assert all(isinstance(k, str) and isinstance(v, bool) for k, v in typed_raw.items())
    features = cast("dict[str, bool]", raw_features)
    assert set(_FEATURE_PROBES.keys()) == set(features.keys())

    for fid, enabled in features.items():
        outcomes = [
            _check_probe(q, domain=dom, expect_cls=cls, expect_ascii_exact=exp)
            for (q, dom, cls, exp) in _FEATURE_PROBES[fid]
        ]
        if enabled:
            assert all(outcomes), (
                f"Feature {fid!r} claims True but failed a probe: {_FEATURE_PROBES[fid]}"
            )
        else:
            assert not all(outcomes), f"Feature {fid!r} claims False (stale) yet all probes passed!"


def test_json_schemas_on_disk_match_code_definitions() -> None:
    """Published schemas in docs/schemas match schemas.JSON_SCHEMAS with no drift."""
    schema_dir = _REPO_ROOT / "docs" / "schemas"
    for name, expected in JSON_SCHEMAS.items():
        disk_path = schema_dir / f"{name}.schema.json"
        assert disk_path.exists(), f"Missing published schema {disk_path}"
        on_disk = json.loads(disk_path.read_text(encoding="utf-8"))
        assert on_disk == expected, f"Schema drift detected in {disk_path.name}"


def test_changelog_documents_0_2_0_and_contract_changes() -> None:
    """CHANGELOG.md documents 0.2.0 and Contract changes."""
    text = (_REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "0.2.0" in text
    assert "Contract changes" in text


@pytest.mark.parametrize("bad_syntax", ["", "   ", "(1 + 2"])
def test_parse_error_remains_exception_in_0_2_0(bad_syntax: str) -> None:
    """Syntax errors continue raising ParseError."""
    with pytest.raises(ParseError):
        Solver().solve(bad_syntax)
