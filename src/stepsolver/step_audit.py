"""Auditing helpers for validating classroom derivation step quality."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from stepsolver.results import (
    ExactResult,
    SolveResult,
    UndefinedResult,
)

if TYPE_CHECKING:
    from stepsolver.results import SolutionStep

BANNED_STEP_RULES: frozenset[str] = frozenset(
    {
        "Compute exact result",
        "Verify the exact result",
        "Apply algebraic identities",
        "Check exact equivalence",
    }
)

_BANNED_PHRASES: tuple[str, ...] = (
    "symbolic backend",
    "computer algebra",
)


@dataclass(frozen=True, slots=True, kw_only=True)
class StepAuditIssue:
    """One pedagogy or structural quality issue found in a solved result."""

    step_index: int | None
    code: str
    message: str


@dataclass(frozen=True, slots=True, kw_only=True)
class StepAuditReport:
    """Summary of step quality audit checks on a SolveResult."""

    passed: bool
    step_count: int
    issues: tuple[StepAuditIssue, ...]

    def as_dict(self) -> dict[str, object]:
        """Serialize the audit report as JSON-safe primitives."""
        return {
            "passed": self.passed,
            "step_count": self.step_count,
            "issues": [
                {
                    "step_index": issue.step_index,
                    "code": issue.code,
                    "message": issue.message,
                }
                for issue in self.issues
            ],
        }


def _audit_step(idx: int, step: SolutionStep) -> list[StepAuditIssue]:
    issues: list[StepAuditIssue] = []
    rule = step.rule.strip()
    if not rule or rule in BANNED_STEP_RULES:
        issues.append(
            StepAuditIssue(
                step_index=idx,
                code="banned_rule",
                message=f"Step {idx} uses disallowed generic rule {step.rule!r}.",
            )
        )
    explanation = step.explanation.strip()
    if not explanation:
        issues.append(
            StepAuditIssue(
                step_index=idx,
                code="empty_explanation",
                message=f"Step {idx} has an empty explanation.",
            )
        )
    else:
        lowered = explanation.lower()
        issues.extend(
            StepAuditIssue(
                step_index=idx,
                code="banned_text",
                message=f"Step {idx} explanation mentions {phrase!r}.",
            )
            for phrase in _BANNED_PHRASES
            if phrase in lowered
        )
    if not step.verification.detail.strip():
        issues.append(
            StepAuditIssue(
                step_index=idx,
                code="missing_verification",
                message=f"Step {idx} lacks verification detail.",
            )
        )
    step_kind = getattr(step, "kind", None)
    step_focus = getattr(step, "focus", None)
    if step.before == step.after and step_kind != "analysis":
        issues.append(
            StepAuditIssue(
                step_index=idx,
                code="degenerate_transformation",
                message=(f"Step {idx} ({step.rule}) has before == after without kind='analysis'."),
            )
        )
    if step_kind == "analysis" and step_focus is None:
        issues.append(
            StepAuditIssue(
                step_index=idx,
                code="missing_focus",
                message=f"Analysis step {idx} ({step.rule}) should specify focus.",
            )
        )
    return issues


def audit_result(result: SolveResult) -> StepAuditReport:
    """Audit a SolveResult's derivation steps for classroom quality and honesty."""
    issues: list[StepAuditIssue] = []
    steps = getattr(result, "steps", ())
    if isinstance(result, ExactResult) and not steps:
        issues.append(
            StepAuditIssue(
                step_index=None,
                code="no_steps",
                message="ExactResult must include at least one explanatory step.",
            )
        )

    for idx, step in enumerate(steps, start=1):
        issues.extend(_audit_step(idx, step))

    if isinstance(result, UndefinedResult):
        if not steps:
            issues.append(
                StepAuditIssue(
                    step_index=None,
                    code="no_steps",
                    message=(
                        "UndefinedResult must explain which subexpression caused undefinedness."
                    ),
                )
            )
        elif not any(
            getattr(st, "kind", None) == "analysis" and getattr(st, "focus", None) is not None
            for st in steps
        ):
            issues.append(
                StepAuditIssue(
                    step_index=1,
                    code="missing_focus",
                    message="UndefinedResult should mark at least one analysis step with focus.",
                )
            )

    return StepAuditReport(
        passed=not issues,
        step_count=len(steps),
        issues=tuple(issues),
    )
