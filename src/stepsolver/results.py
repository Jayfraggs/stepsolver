"""Typed solver values, verification records, steps, and results."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, StrEnum
from fractions import Fraction
from typing import TYPE_CHECKING

from stepsolver.ast import Number
from stepsolver.ast import SolutionDomain as SolutionDomain

if TYPE_CHECKING:
    from stepsolver.ast import Expression, Query
    from stepsolver.scenes import VisualScene


class ReasonCode(StrEnum):
    """Typed machine-facing reason codes for non-exact solver results."""

    UNSUPPORTED_FUNCTION = "unsupported_function"
    UNSUPPORTED_OPERATION = "unsupported_operation"
    UNSUPPORTED_ARGUMENT = "unsupported_argument"
    NO_CLOSED_FORM = "no_closed_form"
    VERIFICATION_FAILED = "verification_failed"
    DOMAIN_UNDECIDABLE = "domain_undecidable"
    SIGN_UNDECIDABLE = "sign_undecidable"
    ZERO_UNDECIDABLE = "zero_undecidable"
    NON_HOLOMORPHIC = "non_holomorphic"
    TIMEOUT = "timeout"
    LIMIT_EXCEEDED = "limit_exceeded"
    BACKEND_ERROR = "backend_error"
    # Existing / domain-specific codes preserved stably
    TIME_BUDGET_EXCEEDED = "time_budget_exceeded"
    INVALID_INPUT = "invalid_input"
    INVALID_ARITY = "invalid_arity"
    DIMENSION_MISMATCH = "dimension_mismatch"
    INVALID_MATRIX = "invalid_matrix"
    NON_SQUARE_MATRIX = "non_square_matrix"
    INCONCLUSIVE = "inconclusive"
    UNSUPPORTED = "unsupported"
    INCOMPATIBLE_UNIT = "incompatible_unit"
    NON_POSITIVE_DIMENSION = "non_positive_dimension"
    INVALID_TRIANGLE = "invalid_triangle"
    INVALID_ANGLE_SUM = "invalid_angle_sum"
    DEGENERATE_POLYGON = "degenerate_polygon"
    UNSUPPORTED_SHAPE = "unsupported_shape"
    UNSUPPORTED_SHAPE_PARAMETERS = "unsupported_shape_parameters"
    INVALID_ANGLE = "invalid_angle"
    INVALID_PART = "invalid_part"
    UNSUPPORTED_SOLID_PARAMETERS = "unsupported_solid_parameters"
    UNKNOWN_FORMULA = "unknown_formula"
    UNKNOWN_VARIABLE = "unknown_variable"
    NO_POSITIVE_SOLUTION = "no_positive_solution"
    ZERO_VECTOR = "zero_vector"
    COLLINEAR_POINTS = "collinear_points"
    # UndefinedResult reason codes
    DOMAIN_VIOLATION = "domain_violation"
    POLE = "pole"
    DIVISION_BY_ZERO = "division_by_zero"
    INDETERMINATE = "indeterminate"


class VerificationMethod(Enum):
    """Machine checks used to validate a displayed step."""

    SYMBOLIC_EQUIVALENCE = "symbolic equivalence"
    SOLUTION_SET_EQUIVALENCE = "solution-set equivalence"
    SUBSTITUTION = "substitution"
    DIFFERENTIATION = "differentiation"
    BACKEND_IDENTITY = "backend identity"
    EXACT_ARITHMETIC = "exact arithmetic"
    NUMERIC_SAMPLING = "numeric sampling"


class DivergenceKind(Enum):
    """Ways an otherwise valid mathematical operation can fail to converge."""

    POSITIVE_INFINITY = "positive infinity"
    NEGATIVE_INFINITY = "negative infinity"
    NONFINITE = "no finite limit"


class ExplanationCompleteness(Enum):
    """How complete the explanation is for a solver response."""

    complete = "complete"
    partial = "partial"
    answer_only = "answer_only"
    not_requested = "not_requested"


@dataclass(frozen=True, slots=True, kw_only=True)
class Verification:
    """Evidence that a transformation was checked successfully."""

    method: VerificationMethod
    detail: str


@dataclass(frozen=True, slots=True, kw_only=True)
class SolveOptions:
    """Caller-requested constraints for solving and explanation generation."""

    mode: str = "FULL"
    domain: SolutionDomain | None = None
    variable: Expression | None = None
    angle_mode: str = "RADIANS"
    precision: int | None = None
    time_budget_ms: int | None = None
    include_alternatives: bool = False
    include_graph: bool = False
    include_scenes: bool = False


def _empty_variables() -> dict[str, Expression]:
    return {}


@dataclass(frozen=True, slots=True, kw_only=True)
class EvalContext:
    """Evaluation preferences for calculator-style parsing and numeric output."""

    angle_mode: str = "RADIANS"
    precision: int | None = None
    number_format: str = "exact"
    variables: dict[str, Expression] = field(default_factory=_empty_variables)
    ans: Expression | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class DomainContext:
    """Accumulated domain restrictions carried from the original problem."""

    restrictions: tuple[str, ...] = ()

    def with_restriction(self, restriction: str) -> DomainContext:
        """Return a new context with one additional restriction."""
        return DomainContext(restrictions=self.restrictions + (restriction,))


@dataclass(frozen=True, slots=True, kw_only=True)
class StepNote:
    """A labeled mathematical identity, rule, or substitution supporting a step."""

    label: str
    expression: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class StepConstraint:
    """A domain restriction introduced by one transformation."""

    explanation: str
    expression: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class InlineMath:
    """One mathematical fragment embedded in a prose explanation."""

    expression: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class SolutionStep:
    """One verified mathematical transformation."""

    rule: str
    before: Expression
    after: Expression
    explanation: str
    verification: Verification
    explanation_parts: tuple[str | InlineMath, ...] = ()
    notes: tuple[StepNote, ...] = ()
    introduced_constraints: tuple[StepConstraint, ...] = ()
    kind: str | None = None
    focus: Expression | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class ScalarValue:
    """A scalar mathematical value."""

    expression: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class NumberLinePoint:
    """A single labeled numeric location on a number line."""

    label: str
    value: Number


@dataclass(frozen=True, slots=True, kw_only=True)
class NumberLinePoints:
    """Data for a number line or ordered comparison scene."""

    points: tuple[NumberLinePoint, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ComplexNumber:
    """An exact rectangular complex value with visible real and imaginary parts."""

    expression: Expression
    real: Expression
    imaginary: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class PolarComplexNumber:
    """A complex value represented by modulus and principal argument."""

    rectangular: ComplexNumber
    modulus: str
    angle_expression: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ComplexRootsValue:
    """All principal nth roots of a complex value."""

    values: tuple[ComplexNumber, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ComplexPlanePoint:
    """Scene data for plotting one complex point and its conjugate/modulus annotation."""

    point: ComplexNumber
    conjugate: ComplexNumber
    modulus: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class ConversionStep:
    """One multiplicative conversion step showing the exact factor used."""

    before: str
    after: str
    explanation: str


@dataclass(frozen=True, slots=True, kw_only=True)
class UnitConversionResult:
    """A deterministic exact conversion result with step-by-step reasoning."""

    source: str
    target_unit: str
    exact_value: Fraction
    decimal_value: float
    steps: tuple[ConversionStep, ...]

    def to_payload(self) -> dict[str, object]:
        """Serialize this unit conversion result into a versioned JSON dictionary."""
        from stepsolver.schemas import SCHEMA_VERSION, sanitize_json_value

        return {
            "schema_version": SCHEMA_VERSION,
            "source": self.source,
            "target_unit": self.target_unit,
            "exact_value": str(self.exact_value),
            "decimal_value": sanitize_json_value(self.decimal_value),
            "steps": sanitize_json_value(self.steps),
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class SequenceValue:
    """An ordered collection of mathematical values."""

    items: tuple[MathValue, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class MappingEntry:
    """One key-value entry in a symbolic mapping."""

    key: Expression
    value: MathValue


@dataclass(frozen=True, slots=True, kw_only=True)
class MappingValue:
    """A deterministic symbolic mapping."""

    entries: tuple[MappingEntry, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class MatrixValue:
    """A rectangular matrix of scalar expressions."""

    rows: tuple[tuple[Expression, ...], ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class BooleanValue:
    """A mathematical truth value."""

    value: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class NoSolutionValue:
    """The empty solution set for an equation or system."""


@dataclass(frozen=True, slots=True, kw_only=True)
class UniversalSolutionValue:
    """Every value in a domain, except explicit domain exclusions."""

    domain: SolutionDomain = SolutionDomain.REAL
    exclusions: tuple[Expression, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class NumericRootsValue:
    """Approximate real roots with the tolerance used to verify them."""

    roots: tuple[Expression, ...]
    tolerance: float


@dataclass(frozen=True, slots=True, kw_only=True)
class PolynomialDivisionResult:
    """Exact polynomial division result satisfying dividend = divisor*quotient + remainder."""

    dividend: Expression
    divisor: Expression
    quotient: Expression
    remainder: Expression


type MathValue = (
    ScalarValue
    | SequenceValue
    | MappingValue
    | MatrixValue
    | BooleanValue
    | NoSolutionValue
    | UniversalSolutionValue
    | NumericRootsValue
    | ComplexNumber
    | PolarComplexNumber
    | ComplexRootsValue
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MethodTitle:
    """Cheap public listing of one applicable classroom method."""

    id: str
    title: str
    applicability_reason: str


def _solve_result_to_payload(
    result: SolveResult,
    *,
    include_scenes: bool = False,
) -> dict[str, object]:
    from stepsolver.presentation import solve_payload

    return solve_payload(result, include_scenes=include_scenes).as_dict()


@dataclass(frozen=True, slots=True, kw_only=True)
class ExactResult:
    """A successfully solved exact query."""

    query: Query
    value: MathValue
    steps: tuple[SolutionStep, ...]
    alternative_methods: tuple[MethodTitle, ...] = ()
    solution_set: SolutionSet | None = None
    scenes: tuple[VisualScene, ...] = ()

    def to_payload(self, *, include_scenes: bool = False) -> dict[str, object]:
        """Serialize this exact result into a versioned JSON dictionary."""
        return _solve_result_to_payload(self, include_scenes=include_scenes)


@dataclass(frozen=True, slots=True, kw_only=True)
class NumericResult:
    """A verified numerical root result."""

    query: Query
    value: NumericRootsValue
    steps: tuple[SolutionStep, ...]
    method: str
    residuals: tuple[float, ...]

    def to_payload(self, *, include_scenes: bool = False) -> dict[str, object]:
        """Serialize this numeric result into a versioned JSON dictionary."""
        return _solve_result_to_payload(self, include_scenes=include_scenes)


@dataclass(frozen=True, slots=True, kw_only=True)
class UnsolvedResult:
    """A valid query for which no verified answer was available."""

    query: Query
    reason: str
    steps: tuple[SolutionStep, ...]
    reason_code: str | None = None
    row_index: int | None = None

    def to_payload(self, *, include_scenes: bool = False) -> dict[str, object]:
        """Serialize this unsolved result into a versioned JSON dictionary."""
        return _solve_result_to_payload(self, include_scenes=include_scenes)


@dataclass(frozen=True, slots=True, kw_only=True)
class DivergentResult:
    """A valid query whose divergence was established by verified steps."""

    query: Query
    kind: DivergenceKind
    reason: str
    steps: tuple[SolutionStep, ...]

    def to_payload(self, *, include_scenes: bool = False) -> dict[str, object]:
        """Serialize this divergent result into a versioned JSON dictionary."""
        return _solve_result_to_payload(self, include_scenes=include_scenes)


@dataclass(frozen=True, slots=True, kw_only=True)
class UndefinedResult:
    """A valid query whose expression is undefined on the requested domain."""

    query: Query
    reason: str
    steps: tuple[SolutionStep, ...]
    reason_code: str | None = None
    subexpression: Expression | None = None
    row_index: int | None = None

    def to_payload(self, *, include_scenes: bool = False) -> dict[str, object]:
        """Serialize this undefined result into a versioned JSON dictionary."""
        return _solve_result_to_payload(self, include_scenes=include_scenes)


@dataclass(frozen=True, slots=True, kw_only=True)
class SingularMatrixResult:
    """A square matrix whose inverse does not exist because its determinant is zero."""

    query: Query
    reason: str
    steps: tuple[SolutionStep, ...]
    determinant: Expression | None = None
    rank: int | None = None
    size: int | None = None

    def to_payload(self, *, include_scenes: bool = False) -> dict[str, object]:
        """Serialize this singular-matrix result into a versioned JSON dictionary."""
        return _solve_result_to_payload(self, include_scenes=include_scenes)


@dataclass(frozen=True, slots=True, kw_only=True)
class FiniteSolutionSet:
    """A finite set of exact or approximate values for a named domain."""

    values: tuple[Expression | MappingValue, ...]
    domain: SolutionDomain


@dataclass(frozen=True, slots=True, kw_only=True)
class IntervalSolutionSet:
    """One interval or a union of real intervals."""

    intervals: tuple[str, ...]
    domain: SolutionDomain = SolutionDomain.REAL


@dataclass(frozen=True, slots=True, kw_only=True)
class EmptySolutionSet:
    """The contradiction or no-real/no-complex-solution set."""

    domain: SolutionDomain


@dataclass(frozen=True, slots=True, kw_only=True)
class UniversalSolutionSet:
    """Every value in the named domain, except explicit excluded points."""

    domain: SolutionDomain
    exclusions: tuple[Expression, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class ParametricSolutionSet:
    """A parametric or case-split solution family."""

    parameters: tuple[str, ...]
    mappings: tuple[MappingValue, ...]
    domain: SolutionDomain


@dataclass(frozen=True, slots=True, kw_only=True)
class ComplexSolutionSet:
    """A finite or infinite set of complex values."""

    values: tuple[Expression, ...]
    domain: SolutionDomain = SolutionDomain.COMPLEX


@dataclass(frozen=True, slots=True, kw_only=True)
class CompoundSolutionSet:
    """A solution formed by union or intersection of component solution sets."""

    operator: str
    components: tuple[object, ...]
    domain: SolutionDomain


type SolutionSet = (
    FiniteSolutionSet
    | IntervalSolutionSet
    | EmptySolutionSet
    | UniversalSolutionSet
    | ParametricSolutionSet
    | ComplexSolutionSet
    | CompoundSolutionSet
)


type SolveResult = (
    ExactResult
    | NumericResult
    | DivergentResult
    | UndefinedResult
    | SingularMatrixResult
    | UnsolvedResult
)


@dataclass(frozen=True, slots=True, kw_only=True)
class NumberLineBound:
    """One open or closed boundary on a number line."""

    value: Expression
    closed: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class IntervalSign:
    """The sign and exact test point for one critical-point-separated interval."""

    interval: str
    sign: str
    test_point: Expression


@dataclass(frozen=True, slots=True, kw_only=True)
class SignChartData:
    """Typed sign-chart data derived from exact boundary and test-point checks."""

    critical_points: tuple[NumberLineBound, ...]
    interval_signs: tuple[IntervalSign, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class AngleInfo:
    """Exact angle classification and normalized degree/radian data."""

    degrees: float
    radians: str
    classification: str
    quadrant: str
    reference_degrees: float
    coterminal_degrees: float


@dataclass(frozen=True, slots=True, kw_only=True)
class TriangleSolution:
    """A validated triangle solution with optional exact side/angle data."""

    valid: bool
    sides: tuple[float, ...] = ()
    angles_degrees: tuple[float, ...] = ()
    area: float | None = None


class FindingStatus(Enum):
    """Honesty status for a function-analysis finding."""

    exact = "exact"
    approximate = "approximate"
    unresolved = "unresolved"
    not_applicable = "not_applicable"


@dataclass(frozen=True, slots=True, kw_only=True)
class Finding:
    """One linked function-analysis result with an explicit confidence/status."""

    kind: str
    status: FindingStatus
    analysis_ref: str
    value: object | None = None
    steps: tuple[SolutionStep, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class FunctionAnalysis:
    """Collection of labelled findings for one function expression."""

    expression: Expression
    findings: tuple[Finding, ...]

    def to_payload(self) -> dict[str, object]:
        """Serialize this function analysis into a versioned JSON dictionary without SymPy objects."""
        from stepsolver.presentation import function_analysis_payload

        return function_analysis_payload(self)
