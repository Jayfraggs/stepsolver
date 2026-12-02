"""Static capability table and schema-aligned limits for StepSolver web clients."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from importlib.metadata import PackageNotFoundError, version
from typing import cast

from stepsolver.isolated import DEFAULT_ISOLATED_LIMITS
from stepsolver.schemas import SCHEMA_VERSION, sanitize_json_value

DEFAULT_MAX_ROWS = 8


def _package_version() -> str:
    try:
        return version("stepsolver")
    except PackageNotFoundError:
        return "0.1.0"


# Honest checked-in capability flags for the V2 engine on this branch.
# Keys marked False remain visible as inert greyed stubs in the keypad UI until
# the corresponding MathJSON heads and golden cases are verified.
SUPPORTED_FEATURES: dict[str, bool] = {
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
    "trig_reciprocal": False,
    "trig_inverse": True,
    "hyperbolic": True,
    "hyperbolic_inverse": False,
    "degrees": False,
    "dms": False,
    "function_def": False,
    "sign": False,
    "list": False,
    "subscript": False,
    "sequence": False,
    "limit": True,
    "limit_one_sided": False,
    "derivative": True,
    "derivative_var": True,
    "derivative_nth": False,
    "integral": True,
    "integral_definite": True,
    "sum": True,
    "ode": False,
    "combinatorics": False,
    "complex": True,
    "conjugate": False,
    "matrix": True,
    "determinant": False,
    "graph": True,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class CapabilityLimitsPayload:
    """Soft client-exposed limits derived from engine isolated limits."""

    max_rows: int
    request_bytes: int
    expression_characters: int
    ast_nodes: int
    ast_depth: int
    symbols: int
    matrix_rows: int
    matrix_columns: int
    steps: int


@dataclass(frozen=True, slots=True, kw_only=True)
class CapabilitiesPayload:
    """Engine capability contract consumed by both web and mobile keypads."""

    schema_version: int
    engine_version: str
    limits: CapabilityLimitsPayload
    features: dict[str, bool]

    def as_dict(self) -> dict[str, object]:
        """Convert to a JSON-safe dictionary."""
        return cast("dict[str, object]", sanitize_json_value(asdict(self)))


def capabilities() -> CapabilitiesPayload:
    """Return the versioned capability flags and soft limits for this engine."""
    limits = CapabilityLimitsPayload(
        max_rows=DEFAULT_MAX_ROWS,
        request_bytes=DEFAULT_ISOLATED_LIMITS.request_bytes,
        expression_characters=DEFAULT_ISOLATED_LIMITS.expression_characters,
        ast_nodes=DEFAULT_ISOLATED_LIMITS.ast_nodes,
        ast_depth=DEFAULT_ISOLATED_LIMITS.ast_depth,
        symbols=DEFAULT_ISOLATED_LIMITS.symbols,
        matrix_rows=DEFAULT_ISOLATED_LIMITS.matrix_rows,
        matrix_columns=DEFAULT_ISOLATED_LIMITS.matrix_columns,
        steps=DEFAULT_ISOLATED_LIMITS.steps,
    )
    return CapabilitiesPayload(
        schema_version=SCHEMA_VERSION,
        engine_version=_package_version(),
        limits=limits,
        features=dict(SUPPORTED_FEATURES),
    )
