"""Engine version and executable-probe-backed capability declaration."""

from __future__ import annotations

from dataclasses import asdict

from stepsolver.schemas import SCHEMA_VERSION

_FALLBACK_ENGINE_VERSION = "0.2.0"

_CAPABILITY_FEATURES: dict[str, bool] = {
    "arith": True,
    "fraction": True,
    "mixed_number": False,
    "power": True,
    "root": True,
    "percent": False,
    "pi_e": True,
    "infinity": True,
    "abs": True,
    "factorial": True,
    "inequality": True,
    "equation": True,
    "system": True,
    "log": True,
    "ln_exp": True,
    "trig": True,
    "trig_reciprocal": True,
    "trig_inverse": True,
    "hyperbolic": True,
    "hyperbolic_inverse": True,
    "degrees": False,
    "dms": False,
    "function_def": False,
    "sign": True,
    "list": False,
    "subscript": True,
    "sequence": False,
    "limit": True,
    "limit_one_sided": True,
    "derivative": True,
    "derivative_var": True,
    "derivative_nth": True,
    "integral": True,
    "integral_definite": True,
    "sum": True,
    "ode": True,
    "combinatorics": True,
    "complex": True,
    "conjugate": True,
    "matrix": True,
    "determinant": True,
}


def get_engine_version() -> str:
    """Return the installed StepSolver distribution version or source checkout fallback."""
    from importlib import metadata

    try:
        return metadata.version("stepsolver")
    except metadata.PackageNotFoundError:
        return _FALLBACK_ENGINE_VERSION


def capabilities() -> dict[str, object]:
    """Return schema version, engine version, resource limits, and feature flags."""
    from stepsolver.isolated import DEFAULT_ISOLATED_LIMITS

    return {
        "schema_version": SCHEMA_VERSION,
        "engine_version": get_engine_version(),
        "limits": asdict(DEFAULT_ISOLATED_LIMITS),
        "features": dict(_CAPABILITY_FEATURES),
    }
