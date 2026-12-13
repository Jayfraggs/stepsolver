"""Multi-row solving, user-defined function substitution, and recurrence routing."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from stepsolver.ast import (
    BinaryExpression,
    Expression,
    FunctionCall,
    Operation,
    Query,
    Relation,
    RelationOperator,
    SequenceExpression,
    Symbol,
    UnaryExpression,
)
from stepsolver.derivation.sequences import solve_recurrence_rows_steps
from stepsolver.errors import ParseError, QueryError
from stepsolver.formatter import format_expression
from stepsolver.functions import SUPPORTED_EXPRESSION_FUNCTION_NAMES
from stepsolver.parser import apply_angle_mode, parse
from stepsolver.results import (
    DivergentResult,
    ExactResult,
    InlineMath,
    NumericResult,
    ReasonCode,
    SingularMatrixResult,
    SolutionDomain,
    SolutionStep,
    SolveOptions,
    SolveResult,
    UndefinedResult,
    UnsolvedResult,
    Verification,
    VerificationMethod,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from stepsolver.solver import Solver
    from stepsolver.sympy_conversion import SympyConverter

_EMPTY_ROW_MSG = "Empty row in multi-row input."
_ROW_LIMIT_MSG = "Row exceeds maximum expression character limit."
_MAX_ROW_CHARS = 8_192
_MAX_ROWS = 64


@dataclass(frozen=True, slots=True, kw_only=True)
class FunctionDefinition:
    """One validated user-defined function f(p1, ..., pk) = body."""

    name: str
    params: tuple[str, ...]
    body: Expression
    definition_ast: Relation
    row_index: int


def split_top_level_semicolons(source: str) -> list[str]:
    """Split source text on semicolons that are outside parentheses and brackets."""
    parts: list[str] = []
    paren_depth = 0
    bracket_depth = 0
    brace_depth = 0
    start = 0
    for idx, ch in enumerate(source):
        if ch == "(":
            paren_depth += 1
        elif ch == ")" and paren_depth > 0:
            paren_depth -= 1
        elif ch == "[":
            bracket_depth += 1
        elif ch == "]" and bracket_depth > 0:
            bracket_depth -= 1
        elif ch == "{":
            brace_depth += 1
        elif ch == "}" and brace_depth > 0:
            brace_depth -= 1
        elif ch == ";" and paren_depth == 0 and bracket_depth == 0 and brace_depth == 0:
            parts.append(source[start:idx].strip())
            start = idx + 1
    parts.append(source[start:].strip())
    return parts


def _children_of(expr: Expression) -> tuple[Expression, ...]:
    if isinstance(expr, UnaryExpression):
        return (expr.operand,)
    if isinstance(expr, (BinaryExpression, Relation)):
        return (expr.left, expr.right)
    if isinstance(expr, FunctionCall):
        return expr.arguments
    if isinstance(expr, SequenceExpression):
        return expr.items
    return ()


def _substitute_params(expr: Expression, param_map: dict[str, Expression]) -> Expression:
    out: Expression = expr
    if isinstance(expr, Symbol):
        out = param_map.get(expr.name, expr)
    elif isinstance(expr, UnaryExpression):
        out = UnaryExpression(
            operator=expr.operator, operand=_substitute_params(expr.operand, param_map)
        )
    elif isinstance(expr, BinaryExpression):
        out = BinaryExpression(
            operator=expr.operator,
            left=_substitute_params(expr.left, param_map),
            right=_substitute_params(expr.right, param_map),
        )
    elif isinstance(expr, FunctionCall):
        out = FunctionCall(
            name=expr.name,
            arguments=tuple(_substitute_params(arg, param_map) for arg in expr.arguments),
        )
    elif isinstance(expr, SequenceExpression):
        out = SequenceExpression(
            items=tuple(_substitute_params(item, param_map) for item in expr.items)
        )
    elif isinstance(expr, Relation):
        out = Relation(
            operator=expr.operator,
            left=_substitute_params(expr.left, param_map),
            right=_substitute_params(expr.right, param_map),
        )
    return out


def _check_call_node(
    expr: FunctionCall,
    defined: dict[str, FunctionDefinition],
    *,
    self_name: str | None,
) -> tuple[str, str] | None:
    fname = str(expr.name)
    if self_name is not None and fname == self_name:
        return "self_recursion", f"Function '{self_name}' cannot reference itself recursively."
    if fname in defined:
        defn = defined[fname]
        if len(expr.arguments) != len(defn.params):
            msg = (
                f"Function '{fname}' expects {len(defn.params)} argument(s), got "
                f"{len(expr.arguments)}."
            )
            return ("arity", msg)
    elif fname not in SUPPORTED_EXPRESSION_FUNCTION_NAMES:
        return "undefined", f"Function '{fname}' is not defined."
    return None


def _find_undefined_or_bad_call(
    expr: Expression,
    defined: dict[str, FunctionDefinition],
    *,
    self_name: str | None = None,
) -> tuple[str, str] | None:
    if isinstance(expr, FunctionCall):
        bad_self = _check_call_node(expr, defined, self_name=self_name)
        if bad_self is not None:
            return bad_self
    for child in _children_of(expr):
        bad = _find_undefined_or_bad_call(child, defined, self_name=self_name)
        if bad is not None:
            return bad
    return None


def _check_final_defined_arity(
    expr: Expression,
    defined: dict[str, FunctionDefinition],
) -> str | None:
    if isinstance(expr, FunctionCall):
        fname = str(expr.name)
        if fname in defined and len(expr.arguments) != len(defined[fname].params):
            return (
                f"Function '{fname}' expects {len(defined[fname].params)} argument(s), got "
                f"{len(expr.arguments)}."
            )
    for child in _children_of(expr):
        err = _check_final_defined_arity(child, defined)
        if err is not None:
            return err
    return None


def _expand_defined_calls(
    expr: Expression,
    defined: dict[str, FunctionDefinition],
    used_defs: list[tuple[FunctionDefinition, FunctionCall, Expression]],
) -> Expression:
    result: Expression = expr
    if isinstance(expr, FunctionCall):
        new_args = tuple(_expand_defined_calls(arg, defined, used_defs) for arg in expr.arguments)
        updated_call = FunctionCall(name=expr.name, arguments=new_args)
        fname = str(expr.name)
        if fname in defined:
            defn = defined[fname]
            param_map = dict(zip(defn.params, new_args, strict=True))
            substituted = _substitute_params(defn.body, param_map)
            used_defs.append((defn, updated_call, substituted))
            result = substituted
        else:
            result = updated_call
    elif isinstance(expr, UnaryExpression):
        result = UnaryExpression(
            operator=expr.operator, operand=_expand_defined_calls(expr.operand, defined, used_defs)
        )
    elif isinstance(expr, BinaryExpression):
        result = BinaryExpression(
            operator=expr.operator,
            left=_expand_defined_calls(expr.left, defined, used_defs),
            right=_expand_defined_calls(expr.right, defined, used_defs),
        )
    elif isinstance(expr, SequenceExpression):
        result = SequenceExpression(
            items=tuple(_expand_defined_calls(item, defined, used_defs) for item in expr.items)
        )
    elif isinstance(expr, Relation):
        result = Relation(
            operator=expr.operator,
            left=_expand_defined_calls(expr.left, defined, used_defs),
            right=_expand_defined_calls(expr.right, defined, used_defs),
        )
    return result


def _parse_single_row(
    row: str | Query,
    row_index: int,
    *,
    angle_mode: str,
) -> tuple[Query, str]:
    if isinstance(row, Query):
        converted = (
            replace(
                row,
                arguments=tuple(apply_angle_mode(arg, angle_mode) for arg in row.arguments),
            )
            if angle_mode == "deg"
            else row
        )
        return converted, row.source
    text = row.strip()
    if not text:
        raise ParseError(_EMPTY_ROW_MSG, position=0, row_index=row_index)
    if len(text) > _MAX_ROW_CHARS:
        raise QueryError(_ROW_LIMIT_MSG, row_index=row_index)
    try:
        return parse(text, angle_mode=angle_mode), text
    except ParseError as exc:
        msg = str(exc).removesuffix(f" at position {exc.position}")
        raise ParseError(msg, position=exc.position, row_index=row_index) from exc
    except QueryError as exc:
        raise QueryError(str(exc), row_index=row_index) from exc


def _collect_symbols(expr: Expression, seen: list[str], out: list[Symbol]) -> None:
    if isinstance(expr, Symbol) and expr.name not in seen:
        seen.append(expr.name)
        out.append(expr)
    for child in _children_of(expr):
        _collect_symbols(child, seen, out)


def _try_solve_equation_system(
    queries: list[Query],
    *,
    raw_source: str,
    solver: Solver,
    domain: SolutionDomain | None,
    options: SolveOptions | None,
) -> SolveResult | None:
    equations: list[Relation] = []
    seen_names: list[str] = []
    var_syms: list[Symbol] = []
    for q in queries:
        if len(q.arguments) != 1 or not isinstance(q.arguments[0], Relation):
            return None
        rel = q.arguments[0]
        if rel.operator is not RelationOperator.EQUAL or isinstance(rel.left, FunctionCall):
            return None
        equations.append(rel)
        _collect_symbols(rel, seen_names, var_syms)
    if not var_syms:
        return None
    target_arg: Expression = (
        var_syms[0] if len(var_syms) == 1 else SequenceExpression(items=tuple(var_syms))
    )
    sys_query = Query(
        operation=Operation.SOLVE,
        arguments=(SequenceExpression(items=tuple(equations)), target_arg),
        source=raw_source,
        domain=domain,
    )
    eff_options = replace(options, angle_mode="rad") if options is not None else None
    return solver.solve(sys_query, domain=domain, options=eff_options)


def _extract_defn_params(
    rel: Relation,
    row_idx: int,
    raw_query: Query,
) -> tuple[str, tuple[str, ...]] | UnsolvedResult:
    if rel.operator is not RelationOperator.EQUAL or not isinstance(rel.left, FunctionCall):
        return UnsolvedResult(
            query=raw_query,
            reason=f"Intermediate row {row_idx + 1} must assign to a function call f(x) = ...",
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=row_idx,
            steps=(),
        )
    fname = str(rel.left.name)
    if fname in SUPPORTED_EXPRESSION_FUNCTION_NAMES:
        return UnsolvedResult(
            query=raw_query,
            reason=f"Cannot shadow built-in function '{fname}'.",
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=row_idx,
            steps=(),
        )
    if not rel.left.arguments:
        return UnsolvedResult(
            query=raw_query,
            reason=f"Function '{fname}' must declare at least one parameter.",
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=row_idx,
            steps=(),
        )
    params: list[str] = []
    for arg in rel.left.arguments:
        if not isinstance(arg, Symbol) or arg.name in params:
            return UnsolvedResult(
                query=raw_query,
                reason=(
                    f"Invalid or duplicate parameter '{format_expression(arg)}' in definition of "
                    f"'{fname}'."
                ),
                reason_code=ReasonCode.INVALID_INPUT,
                row_index=row_idx,
                steps=(),
            )
        params.append(arg.name)
    return fname, tuple(params)


def _validate_function_definition(
    row_q: Query,
    row_idx: int,
    defined: dict[str, FunctionDefinition],
    raw_query: Query,
) -> tuple[FunctionDefinition | None, UnsolvedResult | None]:
    if len(row_q.arguments) != 1 or not isinstance(row_q.arguments[0], Relation):
        return None, UnsolvedResult(
            query=raw_query,
            reason=(
                f"Intermediate row {row_idx + 1} must be a function definition "
                "(e.g., f(x) = ...)."
            ),
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=row_idx,
            steps=(),
        )
    rel = row_q.arguments[0]
    extracted = _extract_defn_params(rel, row_idx, raw_query)
    if isinstance(extracted, UnsolvedResult):
        return None, extracted
    fname, params = extracted

    bad = _find_undefined_or_bad_call(rel.right, defined, self_name=fname)
    if bad is not None:
        return None, UnsolvedResult(
            query=raw_query,
            reason=bad[1],
            reason_code=ReasonCode.INVALID_INPUT,
            row_index=row_idx,
            steps=(),
        )
    dummy_used: list[tuple[FunctionDefinition, FunctionCall, Expression]] = []
    expanded_body = _expand_defined_calls(rel.right, defined, dummy_used)
    return (
        FunctionDefinition(
            name=fname,
            params=params,
            body=expanded_body,
            definition_ast=rel,
            row_index=row_idx,
        ),
        None,
    )


def _with_row_context(
    res: SolveResult,
    overall_query: Query,
    sub_steps: tuple[SolutionStep, ...],
) -> SolveResult:
    if isinstance(res, ExactResult):
        out: SolveResult = ExactResult(
            query=overall_query,
            value=res.value,
            steps=(*sub_steps, *res.steps),
            alternative_methods=res.alternative_methods,
            solution_set=res.solution_set,
            scenes=res.scenes,
        )
    elif isinstance(res, UndefinedResult):
        out = UndefinedResult(
            query=overall_query,
            reason=res.reason,
            steps=(*sub_steps, *res.steps),
            reason_code=res.reason_code,
            row_index=res.row_index,
        )
    elif isinstance(res, UnsolvedResult):
        out = UnsolvedResult(
            query=overall_query,
            reason=res.reason,
            steps=(*sub_steps, *res.steps),
            reason_code=res.reason_code,
            row_index=res.row_index,
        )
    elif isinstance(res, NumericResult):
        out = NumericResult(
            query=overall_query,
            value=res.value,
            steps=(*sub_steps, *res.steps),
            method=res.method,
            residuals=res.residuals,
        )
    elif isinstance(res, DivergentResult):
        out = DivergentResult(
            query=overall_query,
            kind=res.kind,
            reason=res.reason,
            steps=(*sub_steps, *res.steps),
        )
    else:
        out = SingularMatrixResult(
            query=overall_query,
            reason=res.reason,
            steps=(*sub_steps, *res.steps),
            determinant=res.determinant,
            rank=res.rank,
            size=res.size,
        )
    return out


def _build_substitution_steps(
    used_defs: list[tuple[FunctionDefinition, FunctionCall, Expression]],
) -> tuple[SolutionStep, ...]:
    sub_steps: list[SolutionStep] = []
    seen_defs: set[str] = set()
    for defn, call_ast, sub_ast in used_defs:
        if defn.name not in seen_defs:
            seen_defs.add(defn.name)
            body_text = format_expression(defn.body)
            sub_steps.append(
                SolutionStep(
                    rule=f"Use definition of {defn.name}",
                    before=call_ast,
                    after=sub_ast,
                    explanation=(
                        f"Substitute argument(s) into {defn.name}({', '.join(defn.params)}) = "
                        f"{body_text}."
                    ),
                    explanation_parts=(
                        "Using ",
                        InlineMath(expression=defn.definition_ast),
                        ", substitute into ",
                        InlineMath(expression=call_ast),
                        " to get ",
                        InlineMath(expression=sub_ast),
                        ".",
                    ),
                    verification=Verification(
                        method=VerificationMethod.SUBSTITUTION,
                        detail=f"Substituted arguments into function '{defn.name}'.",
                    ),
                )
            )
        else:
            sub_steps.append(
                SolutionStep(
                    rule=f"Substitute {defn.name}",
                    before=call_ast,
                    after=sub_ast,
                    explanation=f"Expand {defn.name}(...) using its definition.",
                    explanation_parts=(
                        "Expand ",
                        InlineMath(expression=call_ast),
                        " = ",
                        InlineMath(expression=sub_ast),
                        ".",
                    ),
                    verification=Verification(
                        method=VerificationMethod.SUBSTITUTION,
                        detail=f"Substituted function '{defn.name}'.",
                    ),
                )
            )
    return tuple(sub_steps)


def _solve_defined_rows(
    queries: list[Query],
    overall_query: Query,
    *,
    raw_source: str,
    solver: Solver,
    domain: SolutionDomain | None,
    options: SolveOptions | None,
) -> SolveResult:
    defined: dict[str, FunctionDefinition] = {}
    for idx, row_q in enumerate(queries[:-1]):
        defn, err = _validate_function_definition(row_q, idx, defined, overall_query)
        if err is not None:
            return err
        if defn is not None:
            defined[defn.name] = defn

    last_q = queries[-1]
    final_idx = len(queries) - 1
    for arg in last_q.arguments:
        arity_err = _check_final_defined_arity(arg, defined)
        if arity_err is not None:
            return UnsolvedResult(
                query=overall_query,
                reason=arity_err,
                reason_code=ReasonCode.INVALID_INPUT,
                row_index=final_idx,
                steps=(),
            )

    used_defs: list[tuple[FunctionDefinition, FunctionCall, Expression]] = []
    expanded_args = tuple(
        _expand_defined_calls(arg, defined, used_defs) for arg in last_q.arguments
    )
    sub_steps = _build_substitution_steps(used_defs)
    target_op = last_q.operation
    target_args = expanded_args
    if (
        target_op is Operation.SIMPLIFY
        and len(expanded_args) == 1
        and isinstance(expanded_args[0], Relation)
        and expanded_args[0].operator is RelationOperator.EQUAL
    ):
        var_names: list[str] = []
        var_syms: list[Symbol] = []
        _collect_symbols(expanded_args[0], var_names, var_syms)
        if len(var_syms) == 1:
            target_op = Operation.SOLVE
            target_args = (expanded_args[0], var_syms[0])

    target_query = Query(
        operation=target_op,
        arguments=target_args,
        source=raw_source,
        domain=domain or last_q.domain,
    )
    eff_options = replace(options, angle_mode="rad") if options is not None else None
    sub_result = solver.solve(target_query, domain=domain, options=eff_options)
    return _with_row_context(sub_result, overall_query, sub_steps)


_EMPTY_ROWS_MSG = "At least one row is required."


def solve_rows_impl(
    rows: Sequence[str | Query],
    *,
    solver: Solver,
    converter: SympyConverter,
    domain: SolutionDomain | None = None,
    options: SolveOptions | None = None,
    angle_mode: str = "rad",
) -> SolveResult:
    """Parse and solve multiple related rows (definitions, recurrences, or equations)."""
    if not rows:
        raise QueryError(_EMPTY_ROWS_MSG, row_index=0)
    if len(rows) > _MAX_ROWS:
        too_many_q = Query(operation=Operation.SIMPLIFY, arguments=(), source="", domain=domain)
        return UnsolvedResult(
            query=too_many_q,
            reason=f"Input has {len(rows)} rows, exceeding the limit of {_MAX_ROWS}.",
            reason_code=ReasonCode.LIMIT_EXCEEDED,
            steps=(),
        )

    parsed_pairs = [
        _parse_single_row(row, idx, angle_mode=angle_mode) for idx, row in enumerate(rows)
    ]
    if len(parsed_pairs) == 1:
        return solver.solve(parsed_pairs[0][0], domain=domain, options=options)

    queries = [pair[0] for pair in parsed_pairs]
    raw_source = "; ".join(pair[1] for pair in parsed_pairs)
    last_q = queries[-1]
    overall_query = Query(
        operation=last_q.operation,
        arguments=last_q.arguments,
        source=raw_source,
        domain=domain or last_q.domain,
    )

    eq_res = _try_solve_equation_system(
        queries, raw_source=raw_source, solver=solver, domain=domain, options=options
    )
    if eq_res is not None:
        return eq_res

    if len(last_q.arguments) == 1:
        rec_res = solve_recurrence_rows_steps(
            queries,
            last_q.arguments[0],
            raw_source=raw_source,
            converter=converter,
            solver=solver,
            domain=domain,
            options=options,
        )
        if rec_res is not None:
            return rec_res

    return _solve_defined_rows(
        queries,
        overall_query,
        raw_source=raw_source,
        solver=solver,
        domain=domain,
        options=options,
    )
