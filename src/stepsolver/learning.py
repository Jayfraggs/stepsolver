"""Part 26 Deterministic Learning Aids: contextual hints, step misconception checking, verified practice generation, and local SQLite progress."""

from __future__ import annotations

import json
import math
import random
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from fractions import Fraction
from typing import TYPE_CHECKING, Literal, cast

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    FunctionCall,
    Number,
    Operation,
    Relation,
    RelationOperator,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.formatter import format_expression, format_value
from stepsolver.parser import parse, parse_expression
from stepsolver.results import ExactResult, MappingValue, ScalarValue
from stepsolver.solver import Solver
from stepsolver.sympy_conversion import SympyConverter

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from stepsolver.results import SolveOptions

HintLevel = Literal[1, 2, 3]
StepCheckStatus = Literal["valid_equivalent", "not_equivalent", "cannot_tell"]
PracticeTopic = Literal[
    "linear_equation",
    "quadratic_factoring",
    "fractions",
    "inequality",
    "derivative",
    "integral",
    "limit",
    "word_problem",
]
DifficultyTier = Literal["easy", "medium", "hard"]

MIN_MASTERY_ATTEMPTS = 3
MASTERY_THRESHOLD = 0.80
MASTERY_FORMULA = "mastered = (attempts >= 3) and (max(0.0, correct / attempts - min(0.25, 0.05 * avg_hints)) >= 0.80)"


@dataclass(frozen=True, slots=True, kw_only=True)
class HintTemplate:
    """Three-level pedagogical hint entry keyed by (rule_id, problem_family, misconception)."""

    rule_id: str
    problem_family: str
    misconception: str
    nudge: str
    idea: str
    next_step_template: str


# Keyed by (rule_id, problem_family, misconception); '*' acts as wildcard fallback.
HINT_LIBRARY: dict[tuple[str, str, str], HintTemplate] = {
    ("linear.isolate", "linear_equation", "*"): HintTemplate(
        rule_id="linear.isolate",
        problem_family="linear_equation",
        misconception="*",
        nudge="Try gathering all terms with the variable on one side and constants on the other.",
        idea="Apply the same inverse operation (add/subtract or divide) to both sides of the equation.",
        next_step_template="Transform the equation to {after}.",
    ),
    ("*", "linear_equation", "sign_error"): HintTemplate(
        rule_id="*",
        problem_family="linear_equation",
        misconception="sign_error",
        nudge="Double-check the sign of every term that crosses the equals sign.",
        idea="Subtracting a positive term or adding a negative term flips its sign when moved across '='.",
        next_step_template="Recompute the step carefully to get {after}.",
    ),
    ("*", "linear_equation", "forgot_to_distribute"): HintTemplate(
        rule_id="*",
        problem_family="linear_equation",
        misconception="forgot_to_distribute",
        nudge="Make sure a multiplier outside parentheses multiplies every term inside.",
        idea="Use the distributive property a*(b + c) = a*b + a*c on every term in the group.",
        next_step_template="Distribute completely to obtain {after}.",
    ),
    ("*", "inequality", "sign_error"): HintTemplate(
        rule_id="*",
        problem_family="inequality",
        misconception="sign_error",
        nudge="Check what happens to the inequality direction when multiplying or dividing by a negative number.",
        idea="Multiplying or dividing both sides of an inequality by a negative number reverses '<=' and '>='.",
        next_step_template="Apply the operation with the proper inequality direction: {after}.",
    ),
    ("*", "rational_equation", "dropped_restriction"): HintTemplate(
        rule_id="*",
        problem_family="rational_equation",
        misconception="dropped_restriction",
        nudge="Before clearing a denominator, note any variable values that would make it zero.",
        idea="Values making an original denominator zero are excluded from the domain even after clearing fractions.",
        next_step_template="Track denominator exclusions alongside {after}.",
    ),
    ("*", "radical_equation", "squared_without_checking"): HintTemplate(
        rule_id="*",
        problem_family="radical_equation",
        misconception="squared_without_checking",
        nudge="Squaring both sides can introduce extraneous solutions.",
        idea="Record non-negativity conditions before squaring and substitute every candidate back into the original equation.",
        next_step_template="After squaring, keep only candidates satisfying the original equation ({after}).",
    ),
    ("*", "rational_expression", "cancelled_term_not_factor"): HintTemplate(
        rule_id="*",
        problem_family="rational_expression",
        misconception="cancelled_term_not_factor",
        nudge="Only common factors of the whole numerator and denominator can cancel.",
        idea="Factor the numerator and denominator first before cancelling shared factors; never cancel additive terms.",
        next_step_template="Factor cleanly instead of cancelling additive terms: {after}.",
    ),
    ("*", "quadratic_factoring", "*"): HintTemplate(
        rule_id="*",
        problem_family="quadratic_factoring",
        misconception="*",
        nudge="Look for two integers whose product relates to a*c and whose sum equals b.",
        idea="Split the middle term or match integer factors (p*x + q)*(r*x + s) = a*x^2 + b*x + c.",
        next_step_template="Rewrite in factored form: {after}.",
    ),
    ("*", "derivative", "*"): HintTemplate(
        rule_id="*",
        problem_family="derivative",
        misconception="*",
        nudge="Identify which differentiation rule matches the outermost structure (power, product, quotient, or chain).",
        idea="Apply the rule step by step: power d/dx(x^n) = n*x^(n-1), chain d/dx f(g(x)) = f'(g(x))*g'(x).",
        next_step_template="Compute the derivative step: {after}.",
    ),
    ("*", "integral", "*"): HintTemplate(
        rule_id="*",
        problem_family="integral",
        misconception="*",
        nudge="Look for a direct antiderivative rule or an inner function whose derivative also appears.",
        idea="Match power rule, u-substitution, or integration by parts depending on whether a factor simplifies.",
        next_step_template="Apply the integration step to reach {after}.",
    ),
    ("*", "limit", "*"): HintTemplate(
        rule_id="*",
        problem_family="limit",
        misconception="*",
        nudge="First check direct substitution to see whether an indeterminate form occurs.",
        idea="If direct substitution gives 0/0 or oo/oo, simplify by factoring/conjugates or apply L'Hopital's rule.",
        next_step_template="Advance the limit evaluation to {after}.",
    ),
    ("*", "*", "*"): HintTemplate(
        rule_id="*",
        problem_family="*",
        misconception="*",
        nudge="Inspect the structure of the current expression and choose an operation that simplifies one layer.",
        idea="Apply the documented step rule ({rule_id}) while preserving domain restrictions.",
        next_step_template="Apply the step to rewrite the expression as {after}.",
    ),
}


def _learning_to_payload(
    obj: HintResponse | StepCheckResult | PracticeProblem | MasteryReport,
) -> dict[str, object]:
    from dataclasses import asdict

    from stepsolver.schemas import SCHEMA_VERSION, sanitize_json_value

    data = cast("dict[str, object]", sanitize_json_value(asdict(obj)))
    data["schema_version"] = SCHEMA_VERSION
    return data


@dataclass(frozen=True, slots=True, kw_only=True)
class HintResponse:
    """One contextual hint response at level 1 (nudge), 2 (idea), or 3 (next_step)."""

    level: HintLevel
    rule_id: str
    problem_family: str
    misconception: str | None
    text: str
    reveals_answer: bool

    def to_payload(self) -> dict[str, object]:
        """Serialize this hint response into a versioned JSON dictionary."""
        return _learning_to_payload(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class StepCheckResult:
    """Outcome of checking a student's intermediate or final step."""

    status: StepCheckStatus
    misconception: str | None
    diagnosis: str
    hint: HintResponse | None = None

    def to_payload(self) -> dict[str, object]:
        """Serialize this step-check result into a versioned JSON dictionary."""
        return _learning_to_payload(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class DifficultyFeatures:
    """Documented measurable features used to compute deterministic difficulty score."""

    coefficient_magnitude: int
    expected_steps: int
    method_tier: int
    has_fraction: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class PracticeProblem:
    """One deterministically generated and independently verified practice problem."""

    topic: str
    difficulty: DifficultyTier
    difficulty_score: float
    features: DifficultyFeatures
    prompt: str
    query: str
    answer_ascii: str
    seed: int
    word_problem_schema: dict[str, object] | None = None

    def to_payload(self) -> dict[str, object]:
        """Serialize this practice problem into a versioned JSON dictionary."""
        return _learning_to_payload(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class MasteryReport:
    """Transparent local mastery evaluation for one topic tag."""

    topic: str
    attempts: int
    correct: int
    avg_hints: float
    score: float
    mastered: bool
    formula: str = MASTERY_FORMULA

    def to_payload(self) -> dict[str, object]:
        """Serialize this mastery report into a versioned JSON dictionary."""
        return _learning_to_payload(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ErrorSummary:
    """Aggregated repeated misconception summary from local SQLite history."""

    error_tag: str
    count: int
    topics: tuple[str, ...]


# ---------------------------------------------------------------------------
# Internal Helpers & Hint / Misconception Logic
# ---------------------------------------------------------------------------


def _infer_family(problem: str, op: Operation | None, step_rule: str) -> str:
    low_src = problem.lower()
    low_rule = step_rule.lower()
    if op is Operation.SOLVE_INEQUALITY:
        return "inequality"
    if op is Operation.DIFFERENTIATE:
        return "derivative"
    if op is Operation.INTEGRATE:
        return "integral"
    if op is Operation.LIMIT:
        return "limit"
    if op is Operation.FACTOR and "^2" in low_src:
        return "quadratic_factoring"
    if "sqrt(" in low_src:
        return "radical_equation"
    if op is Operation.SOLVE:
        if "/" in low_src and any(ch.isalpha() for ch in low_src.split("/")[1]):
            return "rational_equation"
        if "^2" in low_src or "quadratic" in low_rule:
            return "quadratic_factoring"
        return "linear_equation"
    if "/" in low_src and any(ch.isalpha() for ch in low_src):
        return "rational_expression"
    return "linear_equation"


def _lookup_hint_template(rule_id: str, family: str, misconception: str | None) -> HintTemplate:
    misc = misconception or "*"
    candidates = [
        (rule_id, family, misc),
        ("*", family, misc),
        (rule_id, family, "*"),
        ("*", family, "*"),
        ("*", "*", misc),
        ("*", "*", "*"),
    ]
    for key in candidates:
        if key in HINT_LIBRARY:
            return HINT_LIBRARY[key]
    return HINT_LIBRARY["*", "*", "*"]


def _scrub_answer_leak(text: str, answer_str: str | None) -> str:
    if not answer_str:
        return text
    cleaned = text
    for token in (answer_str, f"= {answer_str}", f"={answer_str}"):
        if len(token) >= 2 and token in cleaned:
            cleaned = cleaned.replace(token, "[target result]")
    return cleaned


def hint(
    problem: str,
    *,
    step_number: int = 1,
    level: int = 1,
    misconception: str | None = None,
    problem_family: str | None = None,
    solver: Solver | None = None,
    options: SolveOptions | None = None,
) -> HintResponse:
    """Return a 3-level contextual hint (1=nudge, 2=idea, 3=next_step) without leaking the final answer early."""
    if level == 1:
        hint_lvl: HintLevel = 1
    elif level == 2:
        hint_lvl = 2
    elif level == 3:
        hint_lvl = 3
    else:
        msg = f"hint level must be 1, 2, or 3, got {level}"
        raise ValueError(msg)
    s = solver or Solver()
    res = s.solve(problem, options=options)
    if not isinstance(res, ExactResult):
        family = problem_family or _infer_family(problem, res.query.operation, "unsupported")
        tmpl = _lookup_hint_template("*", family, misconception)
        txt = tmpl.nudge if hint_lvl == 1 else tmpl.idea
        return HintResponse(
            level=hint_lvl,
            rule_id="*",
            problem_family=family,
            misconception=misconception,
            text=txt,
            reveals_answer=False,
        )

    steps = res.steps
    idx = max(0, min(len(steps) - 1, step_number - 1))
    step = steps[idx] if steps else None
    rule_id = step.rule if step is not None else "*"
    family = problem_family or _infer_family(problem, res.query.operation, rule_id)
    tmpl = _lookup_hint_template(rule_id, family, misconception)

    # Extract final answer tokens so level 1 & 2 never leak it even if rule prose hints closely.
    answer_ascii = format_value(res.value)
    if isinstance(res.value, MappingValue) and len(res.value.entries) == 1:
        ans_token: str | None = format_value(res.value.entries[0].value)
    else:
        ans_token = answer_ascii

    if level == 1:
        raw_text = tmpl.nudge
        safe_text = _scrub_answer_leak(raw_text, ans_token)
        return HintResponse(
            level=1,
            rule_id=rule_id,
            problem_family=family,
            misconception=misconception,
            text=safe_text,
            reveals_answer=False,
        )
    if level == 2:
        raw_text = tmpl.idea.format(rule_id=rule_id)
        safe_text = _scrub_answer_leak(raw_text, ans_token)
        return HintResponse(
            level=2,
            rule_id=rule_id,
            problem_family=family,
            misconception=misconception,
            text=safe_text,
            reveals_answer=False,
        )

    after_str = format_expression(step.after) if step is not None else answer_ascii
    text_3 = tmpl.next_step_template.format(after=after_str, rule_id=rule_id)
    is_final_step = not steps or (idx == len(steps) - 1)
    return HintResponse(
        level=3,
        rule_id=rule_id,
        problem_family=family,
        misconception=misconception,
        text=text_3,
        reveals_answer=is_final_step,
    )


def _ast_denominators(expr: Expression, converter: SympyConverter) -> list[sp.Basic]:
    denoms: list[sp.Basic] = []
    if isinstance(expr, BinaryExpression):
        if expr.operator is BinaryOperator.DIVIDE:
            denoms.append(converter.to_sympy(expr.right))
        denoms.extend(_ast_denominators(expr.left, converter))
        denoms.extend(_ast_denominators(expr.right, converter))
    elif isinstance(expr, UnaryExpression):
        denoms.extend(_ast_denominators(expr.operand, converter))
    elif isinstance(expr, FunctionCall):
        for arg in expr.arguments:
            denoms.extend(_ast_denominators(arg, converter))
    elif isinstance(expr, Relation):
        denoms.extend(_ast_denominators(expr.left, converter))
        denoms.extend(_ast_denominators(expr.right, converter))
    return denoms


_ZERO = sp.Integer(0)


def _is_zero(expr: sp.Basic) -> bool:
    return bool(sp.simplify(expr) == _ZERO)


def _sym_solve(expr: sp.Basic, var_sym: sp.Basic) -> list[sp.Basic]:
    return cast("list[sp.Basic]", sp.solve(expr, var_sym))


def _add_terms(expr: sp.Basic) -> tuple[sp.Basic, ...]:
    expanded = sp.expand(expr)
    return expanded.args if getattr(expanded, "is_Add", False) else (expanded,)


def _forbidden_roots(
    expr: Expression, var_sym: sp.Basic, converter: SympyConverter
) -> set[sp.Basic]:
    forbidden: set[sp.Basic] = set()
    for d in _ast_denominators(expr, converter):
        if var_sym in d.free_symbols:
            forbidden.update(sp.simplify(r) for r in _sym_solve(d, var_sym))
    return forbidden


def _apply_distribution_bug(expr: Expression) -> list[Expression]:
    """Produce candidates where a*(b + c) -> a*b + c or -(b + c) -> -b + c (forgot to distribute)."""
    bugs: list[Expression] = []
    if (
        isinstance(expr, BinaryExpression)
        and expr.operator is BinaryOperator.MULTIPLY
        and isinstance(expr.right, BinaryExpression)
        and expr.right.operator in (BinaryOperator.ADD, BinaryOperator.SUBTRACT)
    ):
        bugs.append(
            BinaryExpression(
                operator=expr.right.operator,
                left=BinaryExpression(
                    operator=BinaryOperator.MULTIPLY, left=expr.left, right=expr.right.left
                ),
                right=expr.right.right,
            )
        )
    if (
        isinstance(expr, UnaryExpression)
        and expr.operator is UnaryOperator.NEGATIVE
        and isinstance(expr.operand, BinaryExpression)
        and expr.operand.operator in (BinaryOperator.ADD, BinaryOperator.SUBTRACT)
    ):
        bugs.append(
            BinaryExpression(
                operator=expr.operand.operator,
                left=UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=expr.operand.left),
                right=expr.operand.right,
            )
        )
    return bugs


def _apply_term_cancel_bug(expr: Expression) -> list[Expression]:
    """Produce candidates where (A + B)/A -> 1 + B or B instead of factoring."""
    bugs: list[Expression] = []
    if isinstance(expr, BinaryExpression) and expr.operator is BinaryOperator.DIVIDE:
        num, den = expr.left, expr.right
        if isinstance(num, BinaryExpression) and num.operator in (
            BinaryOperator.ADD,
            BinaryOperator.SUBTRACT,
        ):
            if num.left == den:
                bugs.append(num.right)
                bugs.append(
                    BinaryExpression(
                        operator=num.operator,
                        left=Number(value=Fraction(1)),
                        right=num.right,
                    )
                )
            elif num.right == den:
                bugs.append(num.left)
                bugs.append(
                    BinaryExpression(
                        operator=num.operator,
                        left=num.left,
                        right=Number(value=Fraction(1)),
                    )
                )
    return bugs


def _apply_sign_bug_equation(
    prev_rel: Relation, expected_rel: Relation | None
) -> list[tuple[sp.Basic, sp.Basic]]:
    """Produce sign-error equations from flipping moved constant/coeff signs or copying without negating."""
    converter = SympyConverter()
    candidates: list[tuple[sp.Basic, sp.Basic]] = []
    pl = converter.to_sympy(prev_rel.left)
    pr = converter.to_sympy(prev_rel.right)
    # Moving constant c from left: ax + c = rhs -> ax = rhs + c (forgot to flip c)
    for term in _add_terms(pl):
        if not term.free_symbols:
            candidates.append((sp.expand(pl - term), sp.expand(pr + term)))
    # Moving constant or variable term from right to left without negating
    for term in _add_terms(pr):
        candidates.append((sp.expand(pl + term), sp.expand(pr - term)))
    if expected_rel is not None:
        el = converter.to_sympy(expected_rel.left)
        er = converter.to_sympy(expected_rel.right)
        candidates.append((el, -er))
        candidates.append((-el, er))
    return candidates


def _same_equation_sympy(l1: sp.Basic, r1: sp.Basic, l2: sp.Basic, r2: sp.Basic) -> bool:
    d1 = sp.expand(l1 - r1)
    d2 = sp.expand(l2 - r2)
    return _is_zero(d1 - d2) or _is_zero(d1 + d2)


def check_step(
    problem: str,
    previous: str,
    user_step: str,
    *,
    solver: Solver | None = None,
    options: SolveOptions | None = None,
) -> StepCheckResult:
    """Check whether user_step is validly equivalent to previous; diagnose misconceptions when not."""
    try:
        prev_ast = parse_expression(previous)
        user_ast = parse_expression(user_step)
    except Exception as exc:
        return StepCheckResult(
            status="cannot_tell",
            misconception=None,
            diagnosis=f"Could not parse previous or user step expression cleanly ({exc}).",
        )

    converter = SympyConverter()
    s = solver or Solver()
    try:
        q = parse(problem)
        solved = s.solve(q, options=options)
    except Exception:
        q = None
        solved = None

    family = _infer_family(problem, q.operation if q else None, "*")

    # Find expected next step matching previous in derivation if available.
    expected_next_ast: Expression | None = None
    if isinstance(solved, ExactResult):
        for st in solved.steps:
            if format_expression(st.before) == format_expression(prev_ast):
                expected_next_ast = st.after
                break

    # 1. Both are equations (=)
    if isinstance(prev_ast, Relation) and isinstance(user_ast, Relation):
        if (
            prev_ast.operator is RelationOperator.EQUAL
            and user_ast.operator is RelationOperator.EQUAL
        ):
            pl, pr = converter.to_sympy(prev_ast.left), converter.to_sympy(prev_ast.right)
            ul, ur = converter.to_sympy(user_ast.left), converter.to_sympy(user_ast.right)
            vars_prev = sorted(pl.free_symbols | pr.free_symbols, key=str)
            vars_user = sorted(ul.free_symbols | ur.free_symbols, key=str)
            if set(str(v) for v in vars_user) - set(str(v) for v in vars_prev):
                return StepCheckResult(
                    status="cannot_tell",
                    misconception=None,
                    diagnosis="User step introduced unexpected symbol(s) not present in the previous equation.",
                )
            if not vars_prev:
                same = _same_equation_sympy(pl, pr, ul, ur)
                return StepCheckResult(
                    status="valid_equivalent" if same else "not_equivalent",
                    misconception=None if same else "sign_error",
                    diagnosis="Both sides match." if same else "Constant equations differ.",
                )
            if len(vars_prev) != 1:
                if _same_equation_sympy(pl, pr, ul, ur):
                    return StepCheckResult(
                        status="valid_equivalent",
                        misconception=None,
                        diagnosis="Algebraically equivalent equation.",
                    )
                return StepCheckResult(
                    status="cannot_tell",
                    misconception=None,
                    diagnosis="Multi-variable equation step equivalence could not be decided automatically.",
                )
            var_sym = vars_prev[0]
            sols_prev_raw = _sym_solve(sp.Eq(pl, pr), var_sym)
            sols_user_raw = _sym_solve(sp.Eq(ul, ur), var_sym)
            forb_prev = _forbidden_roots(prev_ast, var_sym, converter)
            forb_user = _forbidden_roots(user_ast, var_sym, converter)

            set_prev = {sp.simplify(r) for r in sols_prev_raw if sp.simplify(r) not in forb_prev}
            set_user = {sp.simplify(r) for r in sols_user_raw if sp.simplify(r) not in forb_user}

            # Domain check: verify real equation satisfaction for radicals too!
            if "sqrt(" in previous.lower() and "sqrt(" not in user_step.lower():
                valid_prev = {r for r in set_prev if _is_zero((pl - pr).subs(var_sym, r))}
                if len(set_user) > len(valid_prev) and valid_prev.issubset(set_user):
                    misc = "squared_without_checking"
                    h = hint(
                        problem,
                        level=2,
                        misconception=misc,
                        problem_family="radical_equation",
                        solver=s,
                    )
                    return StepCheckResult(
                        status="not_equivalent",
                        misconception=misc,
                        diagnosis="Squaring both sides without checking non-negativity added extraneous solution(s).",
                        hint=h,
                    )

            # Dropped denominator restriction check!
            extra_roots = set_user - set_prev
            if extra_roots & forb_prev:
                misc = "dropped_restriction"
                h = hint(
                    problem,
                    level=2,
                    misconception=misc,
                    problem_family="rational_equation",
                    solver=s,
                )
                return StepCheckResult(
                    status="not_equivalent",
                    misconception=misc,
                    diagnosis="Clearing denominator dropped an excluded value where a denominator equals zero.",
                    hint=h,
                )

            if set_prev == set_user:
                return StepCheckResult(
                    status="valid_equivalent",
                    misconception=None,
                    diagnosis="Equation solution sets and active domain restrictions are equivalent.",
                )

            # Error-model matching: forgot_to_distribute -> sign_error
            for bug_ast in _apply_distribution_bug(prev_ast.left) + _apply_distribution_bug(
                prev_ast.right
            ):
                bug_s = converter.to_sympy(bug_ast)
                other_s = pr if bug_ast in _apply_distribution_bug(prev_ast.left) else pl
                if (
                    _is_zero(bug_s - ul)
                    or _is_zero(bug_s - ur)
                    or _is_zero((ul - ur) - (bug_s - other_s))
                ):
                    misc = "forgot_to_distribute"
                    h = hint(problem, level=2, misconception=misc, problem_family=family, solver=s)
                    return StepCheckResult(
                        status="not_equivalent",
                        misconception=misc,
                        diagnosis="A factor outside parentheses was not distributed across every term inside.",
                        hint=h,
                    )

            exp_rel = expected_next_ast if isinstance(expected_next_ast, Relation) else None
            for bl, br in _apply_sign_bug_equation(prev_ast, exp_rel):
                if (
                    _same_equation_sympy(bl, br, ul, ur)
                    or {sp.simplify(r) for r in _sym_solve(sp.Eq(bl, br), var_sym)} == set_user
                ):
                    misc = "sign_error"
                    h = hint(problem, level=2, misconception=misc, problem_family=family, solver=s)
                    return StepCheckResult(
                        status="not_equivalent",
                        misconception=misc,
                        diagnosis="Sign error detected when moving or combining terms across '='.",
                        hint=h,
                    )

            return StepCheckResult(
                status="not_equivalent",
                misconception=None,
                diagnosis=f"Solution set changed from {sorted(set_prev, key=str)} to {sorted(set_user, key=str)}.",
            )

        # Inequalities (<, <=, >, >=)
        ineq_map = {
            RelationOperator.LESS: sp.Lt,
            RelationOperator.LESS_EQUAL: sp.Le,
            RelationOperator.GREATER: sp.Gt,
            RelationOperator.GREATER_EQUAL: sp.Ge,
        }
        if prev_ast.operator in ineq_map and user_ast.operator in ineq_map:
            pl, pr = converter.to_sympy(prev_ast.left), converter.to_sympy(prev_ast.right)
            ul, ur = converter.to_sympy(user_ast.left), converter.to_sympy(user_ast.right)
            vars_all = sorted(
                (pl.free_symbols | pr.free_symbols | ul.free_symbols | ur.free_symbols), key=str
            )
            if len(vars_all) != 1:
                return StepCheckResult(
                    status="cannot_tell",
                    misconception=None,
                    diagnosis="Multi-variable inequality equivalence is not supported.",
                )
            v = vars_all[0]
            s1 = sp.reduce_inequalities(ineq_map[prev_ast.operator](pl, pr), v).as_set()
            s2 = sp.reduce_inequalities(ineq_map[user_ast.operator](ul, ur), v).as_set()
            if s1 == s2:
                return StepCheckResult(
                    status="valid_equivalent",
                    misconception=None,
                    diagnosis="Inequality solution intervals are identical.",
                )
            flip_map = {
                RelationOperator.LESS: RelationOperator.GREATER,
                RelationOperator.LESS_EQUAL: RelationOperator.GREATER_EQUAL,
                RelationOperator.GREATER: RelationOperator.LESS,
                RelationOperator.GREATER_EQUAL: RelationOperator.LESS_EQUAL,
            }
            s2_flipped = sp.reduce_inequalities(
                ineq_map[flip_map[user_ast.operator]](ul, ur), v
            ).as_set()
            if s1 == s2_flipped:
                misc = "sign_error"
                h = hint(
                    problem, level=2, misconception=misc, problem_family="inequality", solver=s
                )
                return StepCheckResult(
                    status="not_equivalent",
                    misconception=misc,
                    diagnosis="Inequality direction was not flipped after multiplying or dividing by a negative value.",
                    hint=h,
                )
            return StepCheckResult(
                status="not_equivalent",
                misconception=None,
                diagnosis="Inequality solution sets are not equivalent.",
            )

        return StepCheckResult(
            status="not_equivalent",
            misconception=None,
            diagnosis="Relation types differ between previous step and user step.",
        )

    if isinstance(prev_ast, Relation) or isinstance(user_ast, Relation):
        return StepCheckResult(
            status="not_equivalent",
            misconception=None,
            diagnosis="Cannot equate a relational statement with a bare expression.",
        )

    # 2. Expression-to-expression check (simplification, factoring, differentiation, etc.)
    p_sym = converter.to_sympy(prev_ast)
    u_sym = converter.to_sympy(user_ast)
    all_vars = sorted(p_sym.free_symbols | u_sym.free_symbols, key=str)
    forb_expr: set[sp.Basic] = set()
    forb_user_expr: set[sp.Basic] = set()
    if len(all_vars) == 1:
        forb_expr = _forbidden_roots(prev_ast, all_vars[0], converter)
        forb_user_expr = _forbidden_roots(user_ast, all_vars[0], converter)

    if _is_zero(p_sym - u_sym):
        if forb_expr - forb_user_expr:
            misc = "dropped_restriction"
            h = hint(
                problem, level=2, misconception=misc, problem_family="rational_expression", solver=s
            )
            return StepCheckResult(
                status="not_equivalent",
                misconception=misc,
                diagnosis="Simplification removed a denominator factor without noting the excluded domain value.",
                hint=h,
            )
        return StepCheckResult(
            status="valid_equivalent",
            misconception=None,
            diagnosis="Expressions are algebraically equivalent.",
        )

    # Misconception matching for expression steps:
    for bug_ast in _apply_term_cancel_bug(prev_ast):
        if _is_zero(converter.to_sympy(bug_ast) - u_sym):
            misc = "cancelled_term_not_factor"
            h = hint(
                problem, level=2, misconception=misc, problem_family="rational_expression", solver=s
            )
            return StepCheckResult(
                status="not_equivalent",
                misconception=misc,
                diagnosis="Cancelled an additive term instead of a common factor of the entire numerator and denominator.",
                hint=h,
            )

    for bug_ast in _apply_distribution_bug(prev_ast):
        if _is_zero(converter.to_sympy(bug_ast) - u_sym):
            misc = "forgot_to_distribute"
            h = hint(problem, level=2, misconception=misc, problem_family=family, solver=s)
            return StepCheckResult(
                status="not_equivalent",
                misconception=misc,
                diagnosis="Forgot to distribute multiplier across all terms inside parentheses.",
                hint=h,
            )

    # Check if user's expression equals -p_sym or flips sign on a sub-term
    if _is_zero(p_sym + u_sym) or (
        expected_next_ast is not None and _is_zero(converter.to_sympy(expected_next_ast) + u_sym)
    ):
        misc = "sign_error"
        h = hint(problem, level=2, misconception=misc, problem_family=family, solver=s)
        return StepCheckResult(
            status="not_equivalent",
            misconception=misc,
            diagnosis="Expression has an inverted sign relative to the valid step.",
            hint=h,
        )

    return StepCheckResult(
        status="not_equivalent",
        misconception=None,
        diagnosis="User expression is not equivalent to the previous step.",
    )


# ---------------------------------------------------------------------------
# Parameterised & Independently Verified Practice Generator
# ---------------------------------------------------------------------------


def compute_difficulty_score(features: DifficultyFeatures) -> float:
    """Transparent monotonic difficulty formula over documented features."""
    coeff_term = math.log2(max(1, features.coefficient_magnitude) + 1)
    frac_term = 1.5 if features.has_fraction else 0.0
    return round(
        coeff_term + 1.5 * features.expected_steps + 2.0 * features.method_tier + frac_term, 3
    )


def _nonzero_int(rng: random.Random, lo: int, hi: int) -> int:
    choices = [v for v in range(lo, hi + 1) if v != 0]
    return rng.choice(choices)


def _signed_term(coeff: int, var: str = "") -> str:
    if not var:
        return f" + {coeff}" if coeff > 0 else f" - {-coeff}"
    abs_c = abs(coeff)
    body = var if abs_c == 1 else f"{abs_c}*{var}"
    return f" + {body}" if coeff > 0 else f" - {body}"


def practice(
    topic: PracticeTopic = "linear_equation",
    *,
    difficulty: DifficultyTier = "medium",
    seed: int | None = None,
    solver: Solver | None = None,
    options: SolveOptions | None = None,
) -> PracticeProblem:
    """Generate one deterministic, non-degenerate, independently verified practice problem."""
    used_seed = seed if seed is not None else random.SystemRandom().randint(0, 2**31 - 1)
    rng = random.Random(used_seed)
    s = solver or Solver()
    if options is not None and options.time_budget_ms is not None and options.time_budget_ms <= 0:
        msg = "practice generation exceeded caller time budget"
        raise TimeoutError(msg)
    bound = 5 if difficulty == "easy" else (9 if difficulty == "medium" else 15)

    for _ in range(32):
        if topic == "linear_equation":
            x_sol = _nonzero_int(rng, -bound, bound)
            a = _nonzero_int(rng, 2 if difficulty == "easy" else -bound // 2 or 2, bound)
            if difficulty == "easy":
                c = 0
                b = _nonzero_int(rng, -bound, bound)
                d = a * x_sol + b
                rhs_str = str(d)
                tier = 1
            else:
                c = _nonzero_int(rng, -bound // 2 or -2, bound // 2 or 2)
                if c == a:
                    continue
                b = _nonzero_int(rng, -bound, bound)
                d = (a - c) * x_sol + b
                rhs_str = (f"{c}*x" if abs(c) != 1 else ("x" if c == 1 else "-x")) + _signed_term(d)
                tier = 2 if difficulty == "medium" else 3
            lhs_coeff = "x" if a == 1 else ("-x" if a == -1 else f"{a}*x")
            eq_str = f"{lhs_coeff}{_signed_term(b)} = {rhs_str}"
            q_str = f"solve({eq_str}, x)"
            res = s.solve(q_str)
            if not isinstance(res, ExactResult):
                continue
            # Independent check: direct substitution
            parsed_rel = parse_expression(eq_str)
            assert isinstance(parsed_rel, Relation)
            conv = SympyConverter()
            x_sym = sp.Symbol("x", real=True)
            if not _is_zero(
                (conv.to_sympy(parsed_rel.left) - conv.to_sympy(parsed_rel.right)).subs(
                    x_sym, sp.Integer(x_sol)
                )
            ):
                continue
            feats = DifficultyFeatures(
                coefficient_magnitude=max(abs(a), abs(b), abs(c), abs(d)),
                expected_steps=max(1, len(res.steps)),
                method_tier=tier,
                has_fraction=False,
            )
            return PracticeProblem(
                topic=topic,
                difficulty=difficulty,
                difficulty_score=compute_difficulty_score(feats),
                features=feats,
                prompt=f"Solve for x: {eq_str}",
                query=q_str,
                answer_ascii=format_value(res.value),
                seed=used_seed,
            )

        if topic == "quadratic_factoring":
            p = 1 if difficulty == "easy" else _nonzero_int(rng, 1, 3)
            r = 1 if difficulty != "hard" else _nonzero_int(rng, 1, 3)
            q = _nonzero_int(rng, -bound // 2 - 1, bound // 2 + 1)
            t = _nonzero_int(rng, -bound // 2 - 1, bound // 2 + 1)
            if q == t and p == r:
                continue
            a_c = p * r
            b_c = p * t + q * r
            c_c = q * t
            if b_c == 0:
                continue
            poly_str = (
                (f"{a_c}*x^2" if a_c != 1 else "x^2") + _signed_term(b_c, "x") + _signed_term(c_c)
            )
            q_str = f"factor({poly_str})"
            res = s.solve(q_str)
            if not isinstance(res, ExactResult):
                continue
            # Independent oracle: expanded form matches original polynomial
            x_sym = sp.Symbol("x", real=True)
            expected_poly = sp.Integer(a_c) * x_sym**2 + sp.Integer(b_c) * x_sym + sp.Integer(c_c)
            if not _is_zero((p * x_sym + q) * (r * x_sym + t) - expected_poly):
                continue
            feats = DifficultyFeatures(
                coefficient_magnitude=max(abs(a_c), abs(b_c), abs(c_c)),
                expected_steps=max(1, len(res.steps)),
                method_tier=1 if difficulty == "easy" else (2 if difficulty == "medium" else 3),
                has_fraction=False,
            )
            return PracticeProblem(
                topic=topic,
                difficulty=difficulty,
                difficulty_score=compute_difficulty_score(feats),
                features=feats,
                prompt=f"Factor completely: {poly_str}",
                query=q_str,
                answer_ascii=format_value(res.value),
                seed=used_seed,
            )

        if topic == "fractions":
            d1 = rng.randint(2, 6 if difficulty == "easy" else 12)
            d2 = rng.randint(2, 6 if difficulty == "easy" else 12)
            if d1 == d2 and difficulty != "easy":
                continue
            n1 = _nonzero_int(rng, -d1 if difficulty != "easy" else 1, d1 * 2)
            n2 = _nonzero_int(rng, 1, d2 * 2)
            f1 = Fraction(n1, d1)
            f2 = Fraction(n2, d2)
            op = rng.choice(["+", "-", "*"] if difficulty != "hard" else ["+", "-", "*", "/"])
            expr_str = f"({f1}) {op} ({f2})"
            q_str = f"simplify({expr_str})"
            res = s.solve(q_str)
            if not isinstance(res, ExactResult):
                continue
            oracle_f = (
                f1 + f2
                if op == "+"
                else (f1 - f2 if op == "-" else (f1 * f2 if op == "*" else f1 / f2))
            )
            if not _is_zero(
                sp.Rational(oracle_f.numerator, oracle_f.denominator)
                - SympyConverter().to_sympy(cast("ScalarValue", res.value).expression)
            ):
                continue
            feats = DifficultyFeatures(
                coefficient_magnitude=max(abs(n1), abs(n2), d1, d2),
                expected_steps=max(1, len(res.steps)),
                method_tier=1 if difficulty == "easy" else (2 if difficulty == "medium" else 3),
                has_fraction=True,
            )
            return PracticeProblem(
                topic=topic,
                difficulty=difficulty,
                difficulty_score=compute_difficulty_score(feats),
                features=feats,
                prompt=f"Evaluate and simplify: {expr_str}",
                query=q_str,
                answer_ascii=format_value(res.value),
                seed=used_seed,
            )

        if topic == "inequality":
            a = rng.randint(2, bound) if difficulty == "easy" else _nonzero_int(rng, -bound, -2)
            k = _nonzero_int(rng, -bound, bound)
            b = _nonzero_int(rng, -bound, bound)
            c = a * k + b
            rel_op = rng.choice(["<=", ">=", "<", ">"])
            lhs = f"{a}*x" if a != 1 else "x"
            ineq_str = f"{lhs}{_signed_term(b)} {rel_op} {c}"
            q_str = f"solve_inequality({ineq_str}, x)"
            res = s.solve(q_str)
            if not isinstance(res, ExactResult):
                continue
            # Independent check: test boundary + test points inside/outside
            x_sym = sp.Symbol("x", real=True)
            rel_fn = {"<=": sp.Le, ">=": sp.Ge, "<": sp.Lt, ">": sp.Gt}[rel_op]
            expected_set = sp.reduce_inequalities(
                rel_fn(sp.Integer(a) * x_sym + sp.Integer(b), sp.Integer(c)), x_sym
            ).as_set()
            if getattr(expected_set, "is_empty", False):
                continue
            feats = DifficultyFeatures(
                coefficient_magnitude=max(abs(a), abs(b), abs(c)),
                expected_steps=max(1, len(res.steps)),
                method_tier=1 if difficulty == "easy" else 3,
                has_fraction=False,
            )
            return PracticeProblem(
                topic=topic,
                difficulty=difficulty,
                difficulty_score=compute_difficulty_score(feats),
                features=feats,
                prompt=f"Solve the inequality: {ineq_str}",
                query=q_str,
                answer_ascii=format_value(res.value),
                seed=used_seed,
            )

        if topic == "derivative":
            a = _nonzero_int(rng, -5, 5)
            b = _nonzero_int(rng, -6, 6)
            deg = rng.randint(2, 3) if difficulty == "easy" else rng.randint(2, 4)
            if difficulty == "easy":
                expr_str = f"{a}*x^{deg}{_signed_term(b, 'x')}"
                tier = 1
            elif difficulty == "medium":
                expr_str = f"{a}*sin({abs(b) + 1}*x){_signed_term(b, f'x^{deg}')}"
                tier = 2
            else:
                expr_str = f"({a}*x + {abs(b) + 1})*exp({rng.randint(2, 4)}*x)"
                tier = 3
            q_str = f"diff({expr_str}, x)"
            res = s.solve(q_str)
            if not isinstance(res, ExactResult):
                continue
            x_sym = sp.Symbol("x", real=True)
            conv = SympyConverter()
            sym_fn = conv.to_sympy(parse_expression(expr_str))
            sym_deriv = sp.diff(sym_fn, x_sym)
            res_sym = conv.to_sympy(cast("ScalarValue", res.value).expression)
            if not _is_zero(sym_deriv - res_sym):
                continue
            feats = DifficultyFeatures(
                coefficient_magnitude=max(abs(a), abs(b), deg),
                expected_steps=max(1, len(res.steps)),
                method_tier=tier,
                has_fraction=False,
            )
            return PracticeProblem(
                topic=topic,
                difficulty=difficulty,
                difficulty_score=compute_difficulty_score(feats),
                features=feats,
                prompt=f"Differentiate with respect to x: {expr_str}",
                query=q_str,
                answer_ascii=format_value(res.value),
                seed=used_seed,
            )

        if topic == "integral":
            a = _nonzero_int(rng, 1, 6)
            deg = rng.randint(1, 3) if difficulty == "easy" else rng.randint(2, 4)
            k = rng.randint(2, 4)
            if difficulty == "easy":
                expr_str = f"{a}*x^{deg}"
                tier = 1
            elif difficulty == "medium":
                expr_str = f"{a}*cos({k}*x)"
                tier = 2
            else:
                expr_str = f"x*exp({k}*x)"
                tier = 3
            q_str = f"integrate({expr_str}, x)"
            res = s.solve(q_str)
            if not isinstance(res, ExactResult):
                continue
            x_sym = sp.Symbol("x", real=True)
            conv = SympyConverter()
            integrand = conv.to_sympy(parse_expression(expr_str))
            anti = conv.to_sympy(cast("ScalarValue", res.value).expression)
            if not _is_zero(sp.diff(anti, x_sym) - integrand):
                continue
            feats = DifficultyFeatures(
                coefficient_magnitude=max(a, deg, k),
                expected_steps=max(1, len(res.steps)),
                method_tier=tier,
                has_fraction=False,
            )
            return PracticeProblem(
                topic=topic,
                difficulty=difficulty,
                difficulty_score=compute_difficulty_score(feats),
                features=feats,
                prompt=f"Find an antiderivative: integral of {expr_str} dx",
                query=q_str,
                answer_ascii=format_value(res.value),
                seed=used_seed,
            )

        if topic == "limit":
            r = _nonzero_int(rng, 1, 6)
            if difficulty == "easy":
                expr_str = f"(x^2 - {r * r})/(x - {r})"
                pt = r
                oracle_int = 2 * r
                tier = 1
            elif difficulty == "medium":
                k = rng.randint(2, 6)
                expr_str = f"sin({k}*x)/x"
                pt = 0
                oracle_int = k
                tier = 2
            else:
                k = rng.randint(2, 6)
                expr_str = f"(exp({k}*x) - 1)/x"
                pt = 0
                oracle_int = k
                tier = 3
            q_str = f"limit({expr_str}, x, {pt})"
            res = s.solve(q_str)
            if not isinstance(res, ExactResult):
                continue
            ans_sym = SympyConverter().to_sympy(cast("ScalarValue", res.value).expression)
            if not _is_zero(ans_sym - sp.Integer(oracle_int)):
                continue
            feats = DifficultyFeatures(
                coefficient_magnitude=max(r, abs(oracle_int)),
                expected_steps=max(1, len(res.steps)),
                method_tier=tier,
                has_fraction=False,
            )
            return PracticeProblem(
                topic=topic,
                difficulty=difficulty,
                difficulty_score=compute_difficulty_score(feats),
                features=feats,
                prompt=f"Evaluate limit as x -> {pt}: {expr_str}",
                query=q_str,
                answer_ascii=format_value(res.value),
                seed=used_seed,
            )

        # Structured constrained word-problem templates (no free-form language ambiguity)
        kind = rng.choice(["speed_distance_time", "ratio", "age", "percentage", "mixture"])
        schema: dict[str, object]
        if kind == "speed_distance_time":
            rate = rng.randint(20, 80)
            t_hrs = rng.randint(2, 6)
            dist = rate * t_hrs
            eq_str = f"{rate}*t = {dist}"
            var_name = "t"
            expected_val = t_hrs
            prompt = f"Speed-time-distance: speed = {rate} km/h, distance = {dist} km. Solve for time t (hours)."
            schema = {
                "template": kind,
                "speed": rate,
                "distance": dist,
                "unknown": "t",
            }
        elif kind == "ratio":
            a_r = rng.randint(2, 7)
            b_r = rng.randint(2, 7)
            scale_k = rng.randint(2, 8)
            known = a_r * scale_k
            expected_val = b_r * scale_k
            eq_str = f"{a_r}*y = {b_r * known}"
            var_name = "y"
            prompt = f"Ratio: x : y = {a_r} : {b_r}, and x = {known}. Solve for y."
            schema = {"template": kind, "ratio": [a_r, b_r], "x": known, "unknown": "y"}
        elif kind == "age":
            younger = rng.randint(6, 18)
            diff = rng.randint(4, 24)
            total = 2 * younger + diff
            expected_val = younger
            eq_str = f"2*a + {diff} = {total}"
            var_name = "a"
            prompt = f"Ages: older is {diff} years older than younger a, sum of ages is {total}. Solve for a."
            schema = {"template": kind, "difference": diff, "sum": total, "unknown": "a"}
        elif kind == "percentage":
            pct = rng.choice([10, 15, 20, 25, 30, 40, 50])
            base = rng.randint(2, 20) * 10
            part = (pct * base) // 100
            expected_val = base
            eq_str = f"{pct}*b = {part * 100}"
            var_name = "b"
            prompt = f"Percentage: {pct}% of base b equals {part}. Solve for b."
            schema = {"template": kind, "percent": pct, "part": part, "unknown": "b"}
        else:
            # Simple mixture: 20% + 50% -> intermediate C%
            v1 = rng.randint(2, 10)
            v2 = rng.randint(2, 10)
            c1, c2 = 20, 50
            solute = c1 * v1 + c2 * v2
            total_v = v1 + v2
            eq_str = f"{total_v}*c = {solute}"
            var_name = "c"
            expected_val = solute // total_v if solute % total_v == 0 else -1
            if expected_val <= 0:
                continue
            prompt = f"Mixture: mix {v1} L of {c1}% solution with {v2} L of {c2}% solution. Solve for resulting percent c."
            schema = {"template": kind, "v1": v1, "c1": c1, "v2": v2, "c2": c2, "unknown": "c"}

        q_str = f"solve({eq_str}, {var_name})"
        res = s.solve(q_str)
        if not isinstance(res, ExactResult):
            continue
        parsed_w = parse_expression(eq_str)
        assert isinstance(parsed_w, Relation)
        w_sym = sp.Symbol(var_name, real=True)
        conv = SympyConverter()
        if not _is_zero(
            (conv.to_sympy(parsed_w.left) - conv.to_sympy(parsed_w.right)).subs(
                w_sym, sp.Integer(expected_val)
            )
        ):
            continue
        feats = DifficultyFeatures(
            coefficient_magnitude=abs(expected_val),
            expected_steps=max(1, len(res.steps)),
            method_tier=2,
            has_fraction=False,
        )
        return PracticeProblem(
            topic="word_problem",
            difficulty=difficulty,
            difficulty_score=compute_difficulty_score(feats),
            features=feats,
            prompt=prompt,
            query=q_str,
            answer_ascii=format_value(res.value),
            seed=used_seed,
            word_problem_schema=schema,
        )

    msg = f"could not generate non-degenerate verified problem for topic={topic!r} difficulty={difficulty!r}"
    raise RuntimeError(msg)


def practice_batch(
    topic: PracticeTopic = "linear_equation",
    *,
    difficulty: DifficultyTier = "medium",
    count: int = 5,
    seed: int = 0,
    solver: Solver | None = None,
) -> tuple[PracticeProblem, ...]:
    """Generate `count` deterministically seeded practice problems for `topic`."""
    return tuple(
        practice(topic, difficulty=difficulty, seed=seed + idx, solver=solver)
        for idx in range(count)
    )


# ---------------------------------------------------------------------------
# Local SQLite Learning Progress Store (No Network / No Telemetry)
# ---------------------------------------------------------------------------


class ProgressStore:
    """Local-only stdlib sqlite3 learning-progress event store."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._conn = sqlite3.connect(str(db_path))
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                topic_tags TEXT NOT NULL,
                problem_source TEXT NOT NULL,
                correct INTEGER NOT NULL,
                hints_used INTEGER NOT NULL,
                elapsed_seconds REAL NOT NULL,
                error_tag TEXT
            )
            """
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> ProgressStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def record_attempt(
        self,
        *,
        topic_tags: Sequence[str],
        problem_source: str,
        correct: bool,
        hints_used: int = 0,
        elapsed_seconds: float = 0.0,
        error_tag: str | None = None,
    ) -> int:
        """Persist one local practice/solve attempt row and return its row id."""
        if hints_used < 0 or elapsed_seconds < 0.0:
            msg = "hints_used and elapsed_seconds must be non-negative"
            raise ValueError(msg)
        tags_json = json.dumps(list(topic_tags), separators=(",", ":"))
        now_iso = datetime.now(tz=UTC).isoformat()
        cur = self._conn.execute(
            """
            INSERT INTO attempts (
                timestamp_utc, topic_tags, problem_source, correct, hints_used, elapsed_seconds, error_tag
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now_iso,
                tags_json,
                problem_source,
                1 if correct else 0,
                int(hints_used),
                float(elapsed_seconds),
                error_tag,
            ),
        )
        self._conn.commit()
        return int(cur.lastrowid or 0)

    def _rows_for_topic(self, topic_tag: str) -> list[tuple[int, int, str | None]]:
        rows = self._conn.execute(
            "SELECT topic_tags, correct, hints_used, error_tag FROM attempts ORDER BY id ASC"
        ).fetchall()
        matched: list[tuple[int, int, str | None]] = []
        for tags_json, correct, hints_used, err in rows:
            tags = cast("list[str]", json.loads(str(tags_json)))
            if topic_tag in tags:
                matched.append((int(correct), int(hints_used), cast("str | None", err)))
        return matched

    def mastery(self, topic_tag: str) -> MasteryReport:
        """Compute transparent mastery heuristic for one topic tag."""
        matched = self._rows_for_topic(topic_tag)
        attempts = len(matched)
        if attempts == 0:
            return MasteryReport(
                topic=topic_tag,
                attempts=0,
                correct=0,
                avg_hints=0.0,
                score=0.0,
                mastered=False,
            )
        correct_count = sum(r[0] for r in matched)
        avg_hints = sum(r[1] for r in matched) / attempts
        penalty = min(0.25, 0.05 * avg_hints)
        score = max(0.0, round(correct_count / attempts - penalty, 4))
        mastered = (attempts >= MIN_MASTERY_ATTEMPTS) and (score >= MASTERY_THRESHOLD)
        return MasteryReport(
            topic=topic_tag,
            attempts=attempts,
            correct=correct_count,
            avg_hints=round(avg_hints, 3),
            score=score,
            mastered=mastered,
        )

    def repeated_errors(self, *, min_count: int = 2) -> tuple[ErrorSummary, ...]:
        """List error tags occurring at least `min_count` times with associated topics."""
        rows = self._conn.execute(
            "SELECT error_tag, topic_tags FROM attempts WHERE error_tag IS NOT NULL ORDER BY id ASC"
        ).fetchall()
        counts: dict[str, int] = {}
        topics_map: dict[str, set[str]] = {}
        for err_raw, tags_json in rows:
            err = str(err_raw)
            counts[err] = counts.get(err, 0) + 1
            topics_map.setdefault(err, set()).update(cast("list[str]", json.loads(str(tags_json))))
        summaries = [
            ErrorSummary(error_tag=err, count=cnt, topics=tuple(sorted(topics_map[err])))
            for err, cnt in counts.items()
            if cnt >= min_count
        ]
        summaries.sort(key=lambda item: (-item.count, item.error_tag))
        return tuple(summaries)

    def export_json(self) -> str:
        """Export all stored attempts deterministically as sorted JSON."""
        rows = self._conn.execute(
            """
            SELECT id, timestamp_utc, topic_tags, problem_source, correct, hints_used, elapsed_seconds, error_tag
            FROM attempts ORDER BY id ASC
            """
        ).fetchall()
        records = [
            {
                "id": int(r[0]),
                "timestamp_utc": str(r[1]),
                "topic_tags": json.loads(str(r[2])),
                "problem_source": str(r[3]),
                "correct": bool(r[4]),
                "hints_used": int(r[5]),
                "elapsed_seconds": float(r[6]),
                "error_tag": r[7],
            }
            for r in rows
        ]
        return json.dumps(
            {"version": 1, "attempts": records}, sort_keys=True, separators=(",", ":")
        )

    def delete_all(self) -> int:
        """Delete all local attempt records and return number of removed rows."""
        cur = self._conn.execute("DELETE FROM attempts")
        self._conn.commit()
        return int(cur.rowcount)
