"""Runtime-neutral serialization for graphical StepSolver clients."""

import re
from dataclasses import asdict, dataclass
from fractions import Fraction
from typing import Literal, cast

from stepsolver.ast import FunctionCall, Number, OpaqueExpression, Operation, Relation
from stepsolver.formatter import format_ascii, format_expression, format_value
from stepsolver.latex import (
    format_latex_expression,
    format_latex_value,
    format_solution_set_latex,
)
from stepsolver.results import (
    DivergenceKind,
    DivergentResult,
    ExactResult,
    ExplanationCompleteness,
    FunctionAnalysis,
    IntervalSolutionSet,
    MappingValue,
    MathValue,
    MatrixValue,
    NumericResult,
    ScalarValue,
    SequenceValue,
    SingularMatrixResult,
    SolveResult,
    UndefinedResult,
    UnsolvedResult,
)
from stepsolver.schemas import SCHEMA_VERSION, sanitize_json_value


@dataclass(frozen=True, slots=True, kw_only=True)
class ExplanationPartPayload:
    """One prose or inline-math fragment in a browser explanation."""

    text: str | None = None
    latex: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class StepNotePayload:
    """One labeled identity or substitution displayed with a step."""

    label: str
    expression_ascii: str
    expression_latex: str


@dataclass(frozen=True, slots=True, kw_only=True)
class StepConstraintPayload:
    """One domain restriction introduced by a displayed step."""

    explanation: str
    expression_ascii: str
    expression_latex: str


@dataclass(frozen=True, slots=True, kw_only=True)
class StepPayload:
    """One browser-renderable verified solution step."""

    number: int
    rule: str
    explanation: str
    explanation_parts: tuple[ExplanationPartPayload, ...]
    before_ascii: str
    after_ascii: str
    before_latex: str
    after_latex: str
    verification_method: str
    verification_detail: str
    notes: tuple[StepNotePayload, ...]
    introduced_constraints: tuple[StepConstraintPayload, ...]
    kind: str | None = None
    focus_ascii: str | None = None
    focus_latex: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class PreviewPayload:
    """Result-only representation of a solver request without step objects."""

    status: Literal["exact", "numeric", "divergent", "undefined", "singular", "unsolved"]
    result_latex: str | None
    alternative_latex: str | None = None
    reason: str | None = None
    reason_code: str | None = None
    schema_version: int = SCHEMA_VERSION

    def as_dict(self) -> dict[str, object]:
        """Convert the preview payload to a JSON-friendly dictionary."""
        return cast("dict[str, object]", sanitize_json_value(asdict(self)))


@dataclass(frozen=True, slots=True, kw_only=True)
class MatrixPayload:
    """Structured rows/columns payload for a matrix result."""

    rows: tuple[tuple[str, ...], ...]
    rows_latex: tuple[tuple[str, ...], ...]
    row_count: int
    col_count: int
    ascii: str
    latex: str
    schema_version: int = SCHEMA_VERSION

    def as_dict(self) -> dict[str, object]:
        """Convert the matrix payload to a JSON-friendly dictionary."""
        return cast("dict[str, object]", sanitize_json_value(asdict(self)))


def matrix_payload(value: MatrixValue | ExactResult) -> MatrixPayload:
    """Build structured rows/columns + ASCII/LaTeX views for a MatrixValue or ExactResult."""
    mat = value.value if isinstance(value, ExactResult) else value
    if not isinstance(mat, MatrixValue):
        msg = "matrix_payload requires a MatrixValue or an ExactResult holding a MatrixValue"
        raise TypeError(msg)
    rows_ascii = tuple(tuple(format_expression(cell) for cell in row) for row in mat.rows)
    rows_latex = tuple(tuple(format_latex_expression(cell) for cell in row) for row in mat.rows)
    row_count = len(mat.rows)
    col_count = len(mat.rows[0]) if mat.rows else 0
    return MatrixPayload(
        rows=rows_ascii,
        rows_latex=rows_latex,
        row_count=row_count,
        col_count=col_count,
        ascii=format_value(mat),
        latex=format_latex_value(mat),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class SolvePayload:
    """Runtime-neutral representation of a completed solver request."""

    status: Literal["exact", "numeric", "divergent", "undefined", "singular", "unsolved"]
    source: str
    formatted_ascii: str
    result_latex: str | None
    reason: str | None
    steps: tuple[StepPayload, ...]
    reason_code: str | None = None
    subexpression: str | None = None
    row_index: int | None = None
    explanation_completeness: ExplanationCompleteness = ExplanationCompleteness.partial
    matrix_data: MatrixPayload | None = None
    solution_set: dict[str, object] | None = None
    scenes: tuple[dict[str, object], ...] = ()
    schema_version: int = SCHEMA_VERSION

    def as_dict(self) -> dict[str, object]:
        """Convert this payload into standard JSON-compatible containers."""
        return cast("dict[str, object]", sanitize_json_value(asdict(self)))


def _single_variable_solutions_latex(value: MathValue) -> str | None:
    if not isinstance(value, SequenceValue) or not value.items:
        return None
    mappings: list[MappingValue] = []
    for item in value.items:
        if not isinstance(item, MappingValue) or len(item.entries) != 1:
            return None
        mappings.append(item)
    variable = mappings[0].entries[0].key
    if any(mapping.entries[0].key != variable for mapping in mappings[1:]):
        return None
    variable_latex = format_latex_expression(variable)
    equations = (
        rf"{variable_latex} = {format_latex_value(mapping.entries[0].value)}"
        for mapping in mappings
    )
    return r"\quad\text{or}\quad ".join(equations)


def _exact_result_latex(result: ExactResult) -> str:
    if isinstance(result.solution_set, IntervalSolutionSet):
        return format_solution_set_latex(result.solution_set)
    if result.query.operation is Operation.SOLVE:
        if result.steps:
            final_step = result.steps[-1]
            if (
                isinstance(final_step.after, FunctionCall)
                and str(final_step.after.name) == "approximate_solutions"
            ):
                return format_latex_expression(final_step.after)
            if (
                isinstance(final_step.after, FunctionCall)
                and str(final_step.after.name) == "cardano_solution"
            ):
                exact = format_latex_expression(final_step.after)
                decimal_note = next(
                    (note for note in final_step.notes if note.label == "Decimal check"),
                    None,
                )
                if decimal_note is not None and isinstance(decimal_note.expression, Relation):
                    approximation = format_latex_expression(decimal_note.expression.right)
                    variable = format_latex_expression(decimal_note.expression.left)
                    return rf"{exact}\quad\left({variable} \approx {approximation}\right)"
                return exact
        solutions = _single_variable_solutions_latex(result.value)
        if solutions is not None:
            return solutions
    if result.query.operation is Operation.SUM and result.steps:
        return format_latex_expression(result.steps[-1].after)
    return format_latex_value(result.value)


_MINIMUM_NSOLVE_ARGUMENTS = 2


def _numeric_result_latex(result: NumericResult) -> str:
    if len(result.query.arguments) < _MINIMUM_NSOLVE_ARGUMENTS:
        return format_latex_value(result.value)
    variable = format_latex_expression(result.query.arguments[1])
    approximations = tuple(
        rf"{variable} \approx {format_latex_expression(root)}" for root in result.value.roots
    )
    if not approximations:
        return format_latex_value(result.value)
    return r"\quad\text{or}\quad ".join(approximations)


def _step_payloads(result: SolveResult) -> tuple[StepPayload, ...]:
    final_step_number = len(result.steps)
    return tuple(
        StepPayload(
            number=index,
            rule=step.rule,
            explanation=step.explanation,
            explanation_parts=(
                tuple(
                    ExplanationPartPayload(text=part)
                    if isinstance(part, str)
                    else ExplanationPartPayload(
                        latex=format_latex_expression(part.expression),
                    )
                    for part in step.explanation_parts
                )
                if step.explanation_parts
                else (ExplanationPartPayload(text=step.explanation),)
            ),
            before_ascii=format_expression(step.before),
            after_ascii=format_expression(step.after),
            before_latex=format_latex_expression(step.before),
            after_latex=(
                _exact_result_latex(result)
                if (
                    isinstance(result, ExactResult)
                    and index == final_step_number
                    and isinstance(step.after, OpaqueExpression)
                )
                else format_latex_expression(step.after)
            ),
            verification_method=step.verification.method.value,
            verification_detail=step.verification.detail,
            notes=tuple(
                StepNotePayload(
                    label=note.label,
                    expression_ascii=format_expression(note.expression),
                    expression_latex=format_latex_expression(note.expression),
                )
                for note in step.notes
            ),
            introduced_constraints=tuple(
                StepConstraintPayload(
                    explanation=constraint.explanation,
                    expression_ascii=format_expression(constraint.expression),
                    expression_latex=format_latex_expression(constraint.expression),
                )
                for constraint in step.introduced_constraints
            ),
            kind=step.kind,
            focus_ascii=format_expression(step.focus) if step.focus is not None else None,
            focus_latex=format_latex_expression(step.focus) if step.focus is not None else None,
        )
        for index, step in enumerate(result.steps, start=1)
    )


def _explanation_completeness_for_result(result: SolveResult) -> ExplanationCompleteness:
    if isinstance(result, UnsolvedResult):
        return ExplanationCompleteness.partial
    if result.steps:
        return ExplanationCompleteness.complete
    return ExplanationCompleteness.answer_only


def _pi_rational_factor(expr: object) -> Fraction | None:
    """Return rational coefficient k if expr is k * pi (with k != 0), else None."""
    from stepsolver.ast import (
        BinaryExpression,
        BinaryOperator,
        Constant,
        ConstantName,
        UnaryExpression,
        UnaryOperator,
    )

    factor: Fraction | None = None
    if isinstance(expr, Constant) and expr.name is ConstantName.PI:
        factor = Fraction(1)
    elif isinstance(expr, UnaryExpression) and expr.operator is UnaryOperator.NEGATIVE:
        inner = _pi_rational_factor(expr.operand)
        factor = None if inner is None else -inner
    elif isinstance(expr, BinaryExpression):
        if expr.operator is BinaryOperator.MULTIPLY:
            if isinstance(expr.left, Number):
                right = _pi_rational_factor(expr.right)
                factor = None if right is None else expr.left.value * right
            elif isinstance(expr.right, Number):
                left = _pi_rational_factor(expr.left)
                factor = None if left is None else left * expr.right.value
        elif (
            expr.operator is BinaryOperator.DIVIDE
            and isinstance(expr.right, Number)
            and expr.right.value != 0
        ):
            left = _pi_rational_factor(expr.left)
            factor = None if left is None else left / expr.right.value
    return factor


def _has_degree_or_dms_input(source: str) -> bool:
    return (
        any(marker in source for marker in ("°", "\u2032", "\u2033"))
        or bool(re.search(r"\bdeg\b", source))
        or bool(re.search(r"\d+(?:\.\d+)?d\s+\d+(?:\.\d+)?m", source))
    )


def _degree_companion_latex(result: ExactResult, expr: object) -> str | None:
    if not _has_degree_or_dms_input(result.query.source):
        return None
    pi_factor = _pi_rational_factor(expr)
    if pi_factor is None:
        return None
    deg_val = pi_factor * 180
    if deg_val.denominator == 1:
        return rf"{deg_val.numerator}^{{\circ}}"
    return rf"\frac{{{deg_val.numerator}}}{{{deg_val.denominator}}}^{{\circ}}"


def _alternative_latex(result: SolveResult) -> str | None:
    """Return a degree companion for degree inputs or a 6-sig-fig decimal approximation."""
    if not isinstance(result, ExactResult) or not isinstance(result.value, ScalarValue):
        return None
    expr = result.value.expression
    deg_alt = _degree_companion_latex(result, expr)
    if deg_alt is not None:
        return deg_alt
    if isinstance(expr, Number) and expr.value.denominator == 1:
        return None
    try:
        approximation = float(format_expression(expr).replace("^", "**"))
    except Exception:
        return None
    if not (approximation.is_integer() if hasattr(approximation, "is_integer") else False):
        return f"{approximation:.6g}"
    return None


def preview_payload(result: SolveResult) -> PreviewPayload:
    """Render the result-only view of a completed solver request."""
    if isinstance(result, ExactResult):
        return PreviewPayload(
            status="exact",
            result_latex=_exact_result_latex(result),
            alternative_latex=_alternative_latex(result),
            reason=None,
            reason_code=None,
        )
    if isinstance(result, NumericResult):
        return PreviewPayload(
            status="numeric",
            result_latex=_numeric_result_latex(result),
            alternative_latex=_alternative_latex(result),
            reason=None,
            reason_code=None,
        )
    if isinstance(result, DivergentResult):
        return PreviewPayload(
            status="divergent",
            result_latex={
                DivergenceKind.POSITIVE_INFINITY: r"\text{Diverges to }+\infty",
                DivergenceKind.NEGATIVE_INFINITY: r"\text{Diverges to }-\infty",
                DivergenceKind.NONFINITE: r"\text{Does not converge}",
            }[result.kind],
            alternative_latex=None,
            reason=result.reason,
            reason_code=None,
        )
    if isinstance(result, UndefinedResult):
        return PreviewPayload(
            status="undefined",
            result_latex=r"\text{Undefined}",
            alternative_latex=None,
            reason=result.reason,
            reason_code=getattr(result, "reason_code", None),
        )
    if isinstance(result, SingularMatrixResult):
        return PreviewPayload(
            status="singular",
            result_latex=r"\text{No inverse: singular matrix}",
            alternative_latex=None,
            reason=result.reason,
            reason_code=None,
        )
    return PreviewPayload(
        status="unsolved",
        result_latex=None,
        alternative_latex=None,
        reason=result.reason,
        reason_code=getattr(result, "reason_code", None),
    )


def solve_payload(result: SolveResult, *, include_scenes: bool = False) -> SolvePayload:
    """Render a solver result for either the HTTP or in-browser runtime."""
    steps = _step_payloads(result)
    completeness = _explanation_completeness_for_result(result)
    if isinstance(result, ExactResult):
        mat_data = matrix_payload(result.value) if isinstance(result.value, MatrixValue) else None
        encoded_scenes: tuple[dict[str, object], ...] = ()
        if result.scenes or include_scenes:
            from stepsolver.scenes import scenes_for_result, visual_scene_to_dict

            raw_scenes = result.scenes or scenes_for_result(result)
            encoded_scenes = tuple(visual_scene_to_dict(item) for item in raw_scenes)
        sol_set_data = (
            cast("dict[str, object]", sanitize_json_value(result.solution_set))
            if result.solution_set is not None
            else None
        )
        return SolvePayload(
            status="exact",
            source=result.query.source,
            formatted_ascii=format_ascii(result),
            result_latex=_exact_result_latex(result),
            reason=None,
            steps=steps,
            explanation_completeness=completeness,
            matrix_data=mat_data,
            solution_set=sol_set_data,
            scenes=encoded_scenes,
        )
    if isinstance(result, NumericResult):
        return SolvePayload(
            status="numeric",
            source=result.query.source,
            formatted_ascii=format_ascii(result),
            result_latex=_numeric_result_latex(result),
            reason=None,
            steps=steps,
            explanation_completeness=completeness,
        )
    if isinstance(result, DivergentResult):
        divergence_latex = {
            DivergenceKind.POSITIVE_INFINITY: r"\text{Diverges to }+\infty",
            DivergenceKind.NEGATIVE_INFINITY: r"\text{Diverges to }-\infty",
            DivergenceKind.NONFINITE: r"\text{Does not converge}",
        }
        return SolvePayload(
            status="divergent",
            source=result.query.source,
            formatted_ascii=format_ascii(result),
            result_latex=divergence_latex[result.kind],
            reason=result.reason,
            steps=steps,
            explanation_completeness=completeness,
        )
    if isinstance(result, UndefinedResult):
        subexpr = getattr(result, "subexpression", None)
        return SolvePayload(
            status="undefined",
            source=result.query.source,
            formatted_ascii=format_ascii(result),
            result_latex=r"\text{Undefined}",
            reason=result.reason,
            reason_code=getattr(result, "reason_code", None),
            subexpression=format_expression(subexpr) if subexpr is not None else None,
            row_index=getattr(result, "row_index", None),
            steps=steps,
            explanation_completeness=completeness,
        )
    if isinstance(result, SingularMatrixResult):
        return SolvePayload(
            status="singular",
            source=result.query.source,
            formatted_ascii=format_ascii(result),
            result_latex=r"\text{No inverse: singular matrix}",
            reason=result.reason,
            steps=steps,
            explanation_completeness=completeness,
        )
    return SolvePayload(
        status="unsolved",
        source=result.query.source,
        formatted_ascii=format_ascii(result),
        result_latex=None,
        reason=result.reason,
        steps=steps,
        reason_code=getattr(result, "reason_code", None),
        row_index=getattr(result, "row_index", None),
        explanation_completeness=completeness,
    )


def function_analysis_payload(analysis: FunctionAnalysis) -> dict[str, object]:
    """Serialize FunctionAnalysis cleanly with schema_version and no SymPy/AST objects."""
    findings_out = [
        {
            "kind": finding.kind,
            "status": finding.status.value,
            "analysis_ref": finding.analysis_ref,
            "value": sanitize_json_value(finding.value),
            "steps": sanitize_json_value(finding.steps),
        }
        for finding in analysis.findings
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "expression": format_expression(analysis.expression),
        "findings": findings_out,
    }
