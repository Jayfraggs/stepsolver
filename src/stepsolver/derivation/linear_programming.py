"""Part 24 Linear Programming: 2-variable graphical solver, two-phase Bland's simplex, and feasible-region scenes."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from typing import TYPE_CHECKING, Literal, cast

import sympy as sp

from stepsolver.ast import (
    BinaryExpression,
    BinaryOperator,
    Expression,
    FunctionCall,
    Identifier,
    Number,
    Operation,
    Query,
    Relation,
    RelationOperator,
    SequenceExpression,
    Symbol,
    UnaryExpression,
    UnaryOperator,
)
from stepsolver.derivation.calculus import make_step as _step
from stepsolver.graph_model import (
    GraphAnnotation,
    GraphMarker,
    GraphRegion,
    GraphScene,
    Viewport,
)
from stepsolver.graph_regions import LinearHalfPlane, clip_half_planes
from stepsolver.parser import parse_expression
from stepsolver.results import (
    ExactResult,
    MappingEntry,
    MappingValue,
    MathValue,
    ScalarValue,
    SequenceValue,
    SolutionStep,
    SolveResult,
    StepNote,
    UnsolvedResult,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

if TYPE_CHECKING:
    from collections.abc import Sequence

LPSense = Literal["max", "min"]
LPOperator = Literal["<=", ">=", "="]
NumberLike = int | float | Fraction | str


@dataclass(frozen=True, slots=True, kw_only=True)
class LinearConstraint:
    """One linear constraint a . x (<= | >= | =) rhs."""

    coefficients: tuple[Fraction, ...]
    operator: LPOperator
    rhs: Fraction
    label: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class LinearProgramSpec:
    """Normalized exact rational linear programming specification."""

    sense: LPSense
    objective: tuple[Fraction, ...]
    constraints: tuple[LinearConstraint, ...]
    variables: tuple[str, ...]
    non_negative: tuple[bool, ...]
    integer: bool = False
    objective_offset: Fraction = Fraction(0)


def _to_fraction(value: NumberLike) -> Fraction:
    if isinstance(value, bool):
        msg = f"boolean value {value!r} is not a numeric coefficient"
        raise ValueError(msg)
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            msg = f"non-finite numeric coefficient {value!r}"
            raise ValueError(msg)
        return Fraction(str(value))
    return Fraction(value.strip())


def _frac_to_ast(value: Fraction) -> Expression:
    return Number(value=value)


def _linear_ast(
    coeffs: Sequence[Fraction],
    variables: Sequence[str],
    constant: Fraction = Fraction(0),
) -> Expression:
    """Build a compact AST expression for sum(c_i * x_i) + constant."""
    terms: list[tuple[bool, Expression]] = []
    for coeff, var_name in zip(coeffs, variables, strict=True):
        if coeff == 0:
            continue
        sym: Expression = Symbol(name=Identifier(var_name))
        abs_c = -coeff if coeff < 0 else coeff
        if abs_c == 1:
            term = sym
        else:
            term = BinaryExpression(
                operator=BinaryOperator.MULTIPLY,
                left=_frac_to_ast(abs_c),
                right=sym,
            )
        terms.append((coeff < 0, term))
    if constant != 0 or not terms:
        abs_const = -constant if constant < 0 else constant
        terms.append((constant < 0, _frac_to_ast(abs_const)))

    is_neg, first_expr = terms[0]
    acc: Expression = (
        UnaryExpression(operator=UnaryOperator.NEGATIVE, operand=first_expr)
        if is_neg
        else first_expr
    )
    for term_neg, term_expr in terms[1:]:
        acc = BinaryExpression(
            operator=BinaryOperator.SUBTRACT if term_neg else BinaryOperator.ADD,
            left=acc,
            right=term_expr,
        )
    return acc


def _constraint_ast(constraint: LinearConstraint, variables: Sequence[str]) -> Relation:
    op_map = {
        "<=": RelationOperator.LESS_EQUAL,
        ">=": RelationOperator.GREATER_EQUAL,
        "=": RelationOperator.EQUAL,
    }
    return Relation(
        operator=op_map[constraint.operator],
        left=_linear_ast(constraint.coefficients, variables),
        right=_frac_to_ast(constraint.rhs),
    )


def _lp_constraint_label(constraint: LinearConstraint, variables: Sequence[str]) -> str:
    if constraint.label:
        return constraint.label
    from stepsolver.formatter import format_expression

    return format_expression(_constraint_ast(constraint, variables))


def _mapping(pairs: Sequence[tuple[str, MathValue]]) -> MappingValue:
    return MappingValue(
        entries=tuple(MappingEntry(key=Symbol(name=Identifier(k)), value=v) for k, v in pairs)
    )


def _point_mapping(variables: Sequence[str], point: Sequence[Fraction]) -> MappingValue:
    return _mapping(
        tuple(
            (name, ScalarValue(expression=_frac_to_ast(coord)))
            for name, coord in zip(variables, point, strict=True)
        )
    )


def _extract_sympy_linear(
    expr: sp.Basic, var_names: Sequence[str]
) -> tuple[tuple[Fraction, ...], Fraction]:
    expanded = sp.expand(expr)
    free_by_name = {str(sym): sym for sym in expanded.free_symbols}
    unexpected = set(free_by_name) - set(var_names)
    if unexpected:
        msg = f"unexpected symbol(s) {sorted(unexpected)} in {expr}"
        raise ValueError(msg)
    sym_order = [free_by_name.get(name) or sp.Symbol(name, real=True) for name in var_names]
    if not expanded.free_symbols:
        const_rat = sp.Rational(str(expanded))
        return tuple(Fraction(0) for _ in var_names), Fraction(int(const_rat.p), int(const_rat.q))
    try:
        poly = sp.Poly(expanded, *sym_order)
    except sp.PolynomialError as exc:
        msg = f"expression {expr} is not linear"
        raise ValueError(msg) from exc
    if poly.total_degree() > 1:
        msg = f"expression {expr} is not linear"
        raise ValueError(msg)
    coeffs: list[Fraction] = []
    for sym in sym_order:
        coeff_rat = sp.Rational(str(poly.coeff_monomial(sym)))
        coeffs.append(Fraction(int(coeff_rat.p), int(coeff_rat.q)))
    const_rat = sp.Rational(str(poly.coeff_monomial(1)))
    return tuple(coeffs), Fraction(int(const_rat.p), int(const_rat.q))


def _coerce_constraint_raw(
    item: LinearConstraint | tuple[Sequence[NumberLike], str, NumberLike] | str | Expression,
    variables: tuple[str, ...],
    converter: SympyConverter,
) -> tuple[LinearConstraint, tuple[str, ...]]:
    if isinstance(item, LinearConstraint):
        if len(item.coefficients) != len(variables):
            msg = f"constraint dimension {len(item.coefficients)} != {len(variables)}"
            raise ValueError(msg)
        return item, variables
    if isinstance(item, tuple):
        raw_coeffs, op, raw_rhs = item
        if op == "<=":
            op_lit: LPOperator = "<="
        elif op == ">=":
            op_lit = ">="
        elif op == "=":
            op_lit = "="
        else:
            msg = f"unsupported LP constraint operator {op!r}; expected '<=', '>=', or '='"
            raise ValueError(msg)
        coeffs = tuple(_to_fraction(c) for c in raw_coeffs)
        if len(coeffs) != len(variables):
            msg = f"constraint dimension {len(coeffs)} != {len(variables)}"
            raise ValueError(msg)
        return LinearConstraint(
            coefficients=coeffs,
            operator=op_lit,
            rhs=_to_fraction(raw_rhs),
        ), variables

    parsed = parse_expression(item) if isinstance(item, str) else item
    if not isinstance(parsed, Relation):
        msg = f"LP constraint must be a relation (<=, >=, =), got {item!r}"
        raise ValueError(msg)
    rel_map: dict[RelationOperator, LPOperator] = {
        RelationOperator.LESS_EQUAL: "<=",
        RelationOperator.GREATER_EQUAL: ">=",
        RelationOperator.EQUAL: "=",
    }
    if parsed.operator not in rel_map:
        msg = f"strict or inequality operator {parsed.operator.value!r} not allowed in LP"
        raise ValueError(msg)
    left_s = converter.to_sympy(parsed.left)
    right_s = converter.to_sympy(parsed.right)
    diff = sp.expand(left_s - right_s)
    var_names = variables
    if not var_names:
        syms = sorted(str(s) for s in diff.free_symbols)
        var_names = tuple(syms)
    coeffs, const = _extract_sympy_linear(diff, var_names)
    label = item.strip() if isinstance(item, str) else ""
    return (
        LinearConstraint(
            coefficients=coeffs,
            operator=rel_map[parsed.operator],
            rhs=-const,
            label=label,
        ),
        var_names,
    )


def normalize_lp_spec(
    spec_or_sense: LinearProgramSpec | LPSense,
    objective: Sequence[NumberLike] | str | Expression | None = None,
    constraints: Sequence[
        LinearConstraint | tuple[Sequence[NumberLike], str, NumberLike] | str | Expression
    ] = (),
    *,
    variables: Sequence[str] | None = None,
    non_negative: bool | Sequence[bool] = True,
    integer: bool = False,
) -> LinearProgramSpec:
    """Normalize a LinearProgramSpec or typed raw components into exact Fraction form."""
    if isinstance(spec_or_sense, LinearProgramSpec):
        if spec_or_sense.integer or integer:
            return LinearProgramSpec(
                sense=spec_or_sense.sense,
                objective=spec_or_sense.objective,
                constraints=spec_or_sense.constraints,
                variables=spec_or_sense.variables,
                non_negative=spec_or_sense.non_negative,
                integer=True,
                objective_offset=spec_or_sense.objective_offset,
            )
        return spec_or_sense

    sense = spec_or_sense
    if sense not in ("max", "min"):
        msg = f"sense must be 'max' or 'min', got {sense!r}"
        raise ValueError(msg)
    if objective is None:
        msg = "objective is required when passing sense"
        raise ValueError(msg)

    converter = SympyConverter()
    explicit_vars = tuple(variables) if variables is not None else ()

    is_coeff_seq = isinstance(objective, (list, tuple))
    if not is_coeff_seq:
        obj_expr = cast("str | Expression", objective)
        obj_ast = parse_expression(obj_expr) if isinstance(obj_expr, str) else obj_expr
        obj_sym = sp.expand(converter.to_sympy(obj_ast))
        if not explicit_vars:
            found_set = {str(s) for s in obj_sym.free_symbols}
            for raw_c in constraints:
                if isinstance(raw_c, (str, Relation)):
                    rel_ast = parse_expression(raw_c) if isinstance(raw_c, str) else raw_c
                    if isinstance(rel_ast, Relation):
                        found_set.update(
                            str(s) for s in converter.to_sympy(rel_ast.left).free_symbols
                        )
                        found_set.update(
                            str(s) for s in converter.to_sympy(rel_ast.right).free_symbols
                        )
            found_syms = sorted(found_set) or ["x"]
            var_names = tuple(found_syms)
        else:
            var_names = explicit_vars
        obj_coeffs, obj_offset = _extract_sympy_linear(obj_sym, var_names)
    else:
        obj_seq = cast("Sequence[NumberLike]", objective)
        obj_coeffs = tuple(_to_fraction(c) for c in obj_seq)
        obj_offset = Fraction(0)
        n_vars = len(obj_coeffs)
        if n_vars == 0:
            msg = "objective must have at least one variable"
            raise ValueError(msg)
        if explicit_vars:
            if len(explicit_vars) != n_vars:
                msg = f"variables length {len(explicit_vars)} != objective dimension {n_vars}"
                raise ValueError(msg)
            var_names = explicit_vars
        elif n_vars == 2:
            var_names = ("x", "y")
        else:
            var_names = tuple(f"x{i + 1}" for i in range(n_vars))

    norm_constraints: list[LinearConstraint] = []
    for raw_c in constraints:
        coerced, var_names = _coerce_constraint_raw(raw_c, var_names, converter)
        norm_constraints.append(coerced)

    if isinstance(non_negative, bool):
        nn_flags = tuple(non_negative for _ in var_names)
    else:
        nn_flags = tuple(bool(flag) for flag in non_negative)
        if len(nn_flags) != len(var_names):
            msg = f"non_negative length {len(nn_flags)} != {len(var_names)}"
            raise ValueError(msg)

    return LinearProgramSpec(
        sense=sense,
        objective=obj_coeffs,
        constraints=tuple(norm_constraints),
        variables=var_names,
        non_negative=nn_flags,
        integer=integer,
        objective_offset=obj_offset,
    )


def make_lp_query(spec: LinearProgramSpec) -> Query:
    """Encode a LinearProgramSpec as a Query compatible with Part 08 MethodRegistry."""
    obj_expr = _linear_ast(spec.objective, spec.variables, spec.objective_offset)
    con_exprs: list[Expression] = [_constraint_ast(c, spec.variables) for c in spec.constraints]
    for flag, var_name in zip(spec.non_negative, spec.variables, strict=True):
        if flag:
            con_exprs.append(
                Relation(
                    operator=RelationOperator.GREATER_EQUAL,
                    left=Symbol(name=Identifier(var_name)),
                    right=_frac_to_ast(Fraction(0)),
                )
            )
    var_exprs = tuple(Symbol(name=Identifier(v)) for v in spec.variables)
    obj_call = FunctionCall(name=Identifier(spec.sense), arguments=(obj_expr,))
    con_seq = SequenceExpression(items=tuple(con_exprs))
    var_seq = SequenceExpression(items=var_exprs)
    from stepsolver.formatter import format_expression

    source = f"solve({spec.sense}({format_expression(obj_expr)}), [{', '.join(format_expression(c) for c in con_exprs)}])"
    return Query(operation=Operation.SOLVE, arguments=(obj_call, con_seq, var_seq), source=source)


def extract_lp_query(query: Query) -> LinearProgramSpec | None:
    """Extract a LinearProgramSpec from a Part 08 LP Query, or return None if not an LP query."""
    if query.operation is not Operation.SOLVE or len(query.arguments) not in (2, 3):
        return None
    obj_arg = query.arguments[0]
    con_arg = query.arguments[1]
    if not isinstance(obj_arg, FunctionCall) or len(obj_arg.arguments) != 1:
        return None
    fn_name = str(obj_arg.name).lower()
    if fn_name in ("max", "maximize"):
        sense: LPSense = "max"
    elif fn_name in ("min", "minimize"):
        sense = "min"
    else:
        return None
    if not isinstance(con_arg, SequenceExpression):
        return None
    explicit_vars: list[str] | None = None
    if len(query.arguments) == 3:
        var_arg = query.arguments[2]
        if not isinstance(var_arg, SequenceExpression) or not all(
            isinstance(item, Symbol) for item in var_arg.items
        ):
            return None
        explicit_vars = [str(cast("Symbol", item).name) for item in var_arg.items]

    converter = SympyConverter()
    try:
        sym_set: set[str] = set()
        if explicit_vars is None:
            sym_set.update(str(s) for s in converter.to_sympy(obj_arg.arguments[0]).free_symbols)
            for item in con_arg.items:
                if isinstance(item, Relation):
                    sym_set.update(str(s) for s in converter.to_sympy(item.left).free_symbols)
                    sym_set.update(str(s) for s in converter.to_sympy(item.right).free_symbols)
            vars_tuple = tuple(sorted(sym_set))
        else:
            vars_tuple = tuple(explicit_vars)
        if not vars_tuple:
            return None
        spec = normalize_lp_spec(
            sense,
            obj_arg.arguments[0],
            con_arg.items,
            variables=vars_tuple,
            non_negative=False,
        )
    except (AttributeError, TypeError, ValueError, sp.PolynomialError):
        return None
    return spec


def _lp_program_ast(spec: LinearProgramSpec) -> Expression:
    obj_expr = _linear_ast(spec.objective, spec.variables, spec.objective_offset)
    con_exprs = tuple(_constraint_ast(c, spec.variables) for c in spec.constraints)
    return FunctionCall(
        name=Identifier(spec.sense),
        arguments=(obj_expr, SequenceExpression(items=con_exprs)),
    )


def _format_frac_str(val: Fraction) -> str:
    return str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"


def _unsupported_integer_result(spec: LinearProgramSpec, query: Query) -> UnsolvedResult:
    step = _step(
        rule="lp.integer_unsupported",
        before=_lp_program_ast(spec),
        after=Symbol(name=Identifier("unsupported")),
        explanation=(
            "Integer decision variables were requested. Exact continuous LP methods do not solve "
            "integer or mixed-integer programs without branch-and-bound or cutting planes."
        ),
        method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
        detail="Explicit out-of-scope guard for integer programming.",
    )
    return UnsolvedResult(
        query=query,
        reason=(
            "Integer programming is out of scope for the continuous LP solver "
            "(requires branch-and-bound or cutting planes)."
        ),
        reason_code="unsupported",
        steps=(step,),
    )


def _build_optimal_result(
    *,
    query: Query,
    spec: LinearProgramSpec,
    objective_value: Fraction,
    optimal_vertices: Sequence[tuple[Fraction, ...]],
    has_optimal_ray: bool,
    steps: tuple[SolutionStep, ...],
) -> ExactResult:
    unique_pts = tuple(sorted(set(optimal_vertices)))
    primary = unique_pts[0]
    status = "multiple_optima" if (len(unique_pts) > 1 or has_optimal_ray) else "optimal"
    entries: list[tuple[str, MathValue]] = [
        (name, ScalarValue(expression=_frac_to_ast(val)))
        for name, val in zip(spec.variables, primary, strict=True)
    ]
    entries.append(("objective_value", ScalarValue(expression=_frac_to_ast(objective_value))))
    entries.append(("status", ScalarValue(expression=Symbol(name=Identifier(status)))))
    if len(unique_pts) > 1:
        entries.append(
            (
                "optimal_vertices",
                SequenceValue(items=tuple(_point_mapping(spec.variables, pt) for pt in unique_pts)),
            )
        )
    return ExactResult(
        query=query,
        value=_mapping(entries),
        steps=steps,
    )


# ---------------------------------------------------------------------------
# 2-Variable Half-Plane Geometry & Graphical Method
# ---------------------------------------------------------------------------


def _spec_to_half_planes(spec: LinearProgramSpec) -> tuple[LinearHalfPlane, ...]:
    if len(spec.variables) != 2:
        msg = f"graphical method requires 2 variables, got {len(spec.variables)}"
        raise ValueError(msg)
    planes: list[LinearHalfPlane] = []
    for con in spec.constraints:
        a, b = con.coefficients
        c = con.rhs
        label = _lp_constraint_label(con, spec.variables)
        if con.operator == "<=":
            planes.append(LinearHalfPlane(a=a, b=b, c=c, strict=False, expression=label))
        elif con.operator == ">=":
            planes.append(LinearHalfPlane(a=-a, b=-b, c=-c, strict=False, expression=label))
        else:
            planes.append(LinearHalfPlane(a=a, b=b, c=c, strict=False, expression=label))
            planes.append(LinearHalfPlane(a=-a, b=-b, c=-c, strict=False, expression=label))
    for idx, var_name in enumerate(spec.variables):
        if spec.non_negative[idx]:
            if idx == 0:
                planes.append(
                    LinearHalfPlane(
                        a=Fraction(-1),
                        b=Fraction(0),
                        c=Fraction(0),
                        strict=False,
                        expression=f"{var_name} >= 0",
                    )
                )
            else:
                planes.append(
                    LinearHalfPlane(
                        a=Fraction(0),
                        b=Fraction(-1),
                        c=Fraction(0),
                        strict=False,
                        expression=f"{var_name} >= 0",
                    )
                )
    return tuple(planes)


def _normalized_line_key(
    a: Fraction, b: Fraction, c: Fraction
) -> tuple[Fraction, Fraction, Fraction]:
    scale = abs(a) if a != 0 else abs(b)
    if scale == 0:
        return (Fraction(0), Fraction(0), Fraction(0))
    na, nb, nc = a / scale, b / scale, c / scale
    if na < 0 or (na == 0 and nb < 0):
        na, nb, nc = -na, -nb, -nc
    return (na, nb, nc)


def _solve_2d_exact_polyhedron(
    planes: Sequence[LinearHalfPlane],
) -> tuple[
    bool,
    list[tuple[Fraction, Fraction]],
    list[tuple[Fraction, Fraction]],
    list[tuple[Fraction, Fraction]],
]:
    """Return (is_feasible, vertices_ccw, degenerate_vertices, recession_rays)."""
    for plane in planes:
        if plane.a == 0 and plane.b == 0 and Fraction(0) > plane.c:
            return False, [], [], []

    seen: set[tuple[Fraction, Fraction]] = set()
    vertices: list[tuple[Fraction, Fraction]] = []
    for i in range(len(planes)):
        p1 = planes[i]
        for j in range(i + 1, len(planes)):
            p2 = planes[j]
            det = p1.a * p2.b - p2.a * p1.b
            if det == 0:
                continue
            vx = (p1.c * p2.b - p2.c * p1.b) / det
            vy = (p1.a * p2.c - p2.a * p1.c) / det
            if (vx, vy) not in seen and all(pl.contains_closed(vx, vy) for pl in planes):
                seen.add((vx, vy))
                vertices.append((vx, vy))

    # Handle parallel-only feasible slab / line (0 intersections) cleanly.
    if not vertices:
        non_zero = [p for p in planes if p.a != 0 or p.b != 0]
        if not non_zero:
            # Completely unconstrained R^2.
            vertices = [(Fraction(0), Fraction(0))]
        else:
            ref = non_zero[0]
            if any(ref.a * pl.b - ref.b * pl.a != 0 for pl in non_zero):
                return False, [], [], []
            norm2 = ref.a * ref.a + ref.b * ref.b
            lo: Fraction | None = None
            hi: Fraction | None = None
            for pl in non_zero:
                # Project along ref normal: pl.a / ref.a or pl.b / ref.b (k is guaranteed nonzero)
                k = (pl.a / ref.a) if ref.a != 0 else (pl.b / ref.b)
                if k > 0:
                    bound = pl.c / k
                    hi = bound if hi is None else min(hi, bound)
                else:
                    bound = pl.c / k
                    lo = bound if lo is None else max(lo, bound)
            if lo is not None and hi is not None and lo > hi:
                return False, [], [], []
            t_val = hi if hi is not None else (lo if lo is not None else Fraction(0))
            vertices = [(t_val * ref.a / norm2, t_val * ref.b / norm2)]

    if len(vertices) > 1:
        cx_f = sum(float(v[0]) for v in vertices) / len(vertices)
        cy_f = sum(float(v[1]) for v in vertices) / len(vertices)
        vertices.sort(key=lambda pt: math.atan2(float(pt[1]) - cy_f, float(pt[0]) - cx_f))

    degenerate: list[tuple[Fraction, Fraction]] = []
    for vx, vy in vertices:
        active_lines: set[tuple[Fraction, Fraction, Fraction]] = set()
        for pl in planes:
            if pl.a * vx + pl.b * vy == pl.c:
                active_lines.add(_normalized_line_key(pl.a, pl.b, pl.c))
        if len(active_lines) >= 3:
            degenerate.append((vx, vy))

    # Enumerate extreme recession directions d != (0, 0) with a*dx + b*dy <= 0 for all planes.
    candidate_dirs: list[tuple[Fraction, Fraction]] = [
        (Fraction(1), Fraction(0)),
        (Fraction(-1), Fraction(0)),
        (Fraction(0), Fraction(1)),
        (Fraction(0), Fraction(-1)),
    ]
    for pl in planes:
        if pl.a != 0 or pl.b != 0:
            candidate_dirs.append((-pl.b, pl.a))
            candidate_dirs.append((pl.b, -pl.a))

    rays: list[tuple[Fraction, Fraction]] = []
    seen_dirs: set[tuple[Fraction, Fraction]] = set()
    for dx, dy in candidate_dirs:
        if dx == 0 and dy == 0:
            continue
        if all(pl.a * dx + pl.b * dy <= 0 for pl in planes):
            scale = abs(dx) if dx != 0 else abs(dy)
            nd = (dx / scale, dy / scale)
            if nd not in seen_dirs:
                seen_dirs.add(nd)
                rays.append(nd)

    return True, vertices, degenerate, rays


def _auto_lp_viewport(
    vertices: Sequence[tuple[Fraction, Fraction]],
    spec: LinearProgramSpec,
) -> Viewport:
    xs = [float(v[0]) for v in vertices] + [0.0]
    ys = [float(v[1]) for v in vertices] + [0.0]
    for con in spec.constraints:
        a, b = con.coefficients
        if a != 0:
            xs.append(float(con.rhs / a))
        if b != 0:
            ys.append(float(con.rhs / b))
    x_lo, x_hi = min(xs), max(xs)
    y_lo, y_hi = min(ys), max(ys)
    dx = max(4.0, (x_hi - x_lo) * 0.25)
    dy = max(4.0, (y_hi - y_lo) * 0.25)
    return Viewport(x_min=x_lo - dx, x_max=x_hi + dx, y_min=y_lo - dy, y_max=y_hi + dy)


def lp_feasible_scene(
    spec_or_sense: LinearProgramSpec | LPSense,
    objective: Sequence[NumberLike] | str | Expression | None = None,
    constraints: Sequence[
        LinearConstraint | tuple[Sequence[NumberLike], str, NumberLike] | str | Expression
    ] = (),
    *,
    variables: Sequence[str] | None = None,
    non_negative: bool | Sequence[bool] = True,
    viewport: Viewport | None = None,
) -> GraphScene:
    """Build a Part 15 GraphScene showing the 2D feasible region, boundaries, vertices, and optimum."""
    spec = normalize_lp_spec(
        spec_or_sense,
        objective,
        constraints,
        variables=variables,
        non_negative=non_negative,
    )
    planes = _spec_to_half_planes(spec)
    is_feasible, vertices, _, rays = _solve_2d_exact_polyhedron(planes)
    vp = viewport if viewport is not None else _auto_lp_viewport(vertices, spec)
    clip = clip_half_planes(planes, vp)
    is_empty = (not is_feasible) or clip.is_empty

    poly_tuple = (
        (tuple((float(vx), float(vy)) for vx, vy in clip.clipped_vertices),)
        if clip.clipped_vertices and not is_empty
        else ()
    )
    verts_float = tuple((float(vx), float(vy)) for vx, vy in vertices) if is_feasible else ()
    verts_exact = (
        tuple((_format_frac_str(vx), _format_frac_str(vy)) for vx, vy in vertices)
        if is_feasible
        else ()
    )
    region = GraphRegion(
        expression=" and ".join(_lp_constraint_label(c, spec.variables) for c in spec.constraints)
        or "feasible region",
        style_key=0,
        polygons=poly_tuple,
        boundaries=clip.boundaries,
        vertices=verts_float,
        exact_vertices=verts_exact,
        is_bounded=(len(rays) == 0) if is_feasible else False,
        is_empty=is_empty,
    )

    markers: list[GraphMarker] = []
    optimal_pts: set[tuple[Fraction, Fraction]] = set()
    annotations: list[GraphAnnotation] = []
    if is_feasible and vertices:
        c0, c1 = spec.objective
        sign = Fraction(1) if spec.sense == "max" else Fraction(-1)
        unbounded = any(sign * (c0 * dx + c1 * dy) > 0 for dx, dy in rays)
        if not unbounded:
            evals = [c0 * vx + c1 * vy + spec.objective_offset for vx, vy in vertices]
            best = max(evals) if spec.sense == "max" else min(evals)
            optimal_pts = {pt for pt, val in zip(vertices, evals, strict=True) if val == best}
            opt_sorted = sorted(optimal_pts)
            ox_f, oy_f = float(opt_sorted[0][0]), float(opt_sorted[0][1])
            annotations.append(
                GraphAnnotation(
                    kind="axis_label",
                    x1=ox_f,
                    y1=oy_f,
                    label=f"z* = {_format_frac_str(best)}",
                )
            )
    for vx, vy in vertices if is_feasible else ():
        if (vx, vy) in optimal_pts:
            markers.append(
                GraphMarker(
                    kind="extremum",
                    x=float(vx),
                    y=float(vy),
                    exactness="exact",
                    analysis_ref="optimal",
                )
            )
        else:
            markers.append(
                GraphMarker(
                    kind="vertex",
                    x=float(vx),
                    y=float(vy),
                    exactness="exact",
                )
            )

    return GraphScene(
        version=1,
        viewport=vp,
        series=clip.boundaries,
        markers=tuple(markers),
        annotations=tuple(annotations),
        scene_kind="region",
        regions=(region,),
    )


def lp_graphical_steps(
    spec_or_sense: LinearProgramSpec | LPSense,
    objective: Sequence[NumberLike] | str | Expression | None = None,
    constraints: Sequence[
        LinearConstraint | tuple[Sequence[NumberLike], str, NumberLike] | str | Expression
    ] = (),
    *,
    variables: Sequence[str] | None = None,
    non_negative: bool | Sequence[bool] = True,
    integer: bool = False,
) -> SolveResult:
    """Solve a 2-variable linear program exactly via half-plane intersection and vertex enumeration."""
    spec = normalize_lp_spec(
        spec_or_sense,
        objective,
        constraints,
        variables=variables,
        non_negative=non_negative,
        integer=integer,
    )
    query = make_lp_query(spec)
    if spec.integer:
        return _unsupported_integer_result(spec, query)
    if len(spec.variables) != 2:
        step = _step(
            rule="lp.dimension_guard",
            before=_lp_program_ast(spec),
            after=Symbol(name=Identifier("simplex_required")),
            explanation=(
                f"The 2-variable graphical method applies only to 2 decision variables; "
                f"this problem has {len(spec.variables)} variables."
            ),
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="Dimension check for graphical half-plane method.",
        )
        return UnsolvedResult(
            query=query,
            reason=f"Graphical LP method requires 2 variables (got {len(spec.variables)}).",
            reason_code="unsupported",
            steps=(step,),
        )

    planes = _spec_to_half_planes(spec)
    is_feasible, vertices, degenerate_pts, rays = _solve_2d_exact_polyhedron(planes)
    v0, v1 = spec.variables
    c0, c1 = spec.objective
    steps: list[SolutionStep] = []

    steps.append(
        _step(
            rule="lp.graphical_half_planes",
            before=_lp_program_ast(spec),
            after=SequenceExpression(
                items=tuple(_constraint_ast(c, spec.variables) for c in spec.constraints)
            ),
            explanation=(
                f"Formulate {len(planes)} closed half-planes in the ({v0}, {v1})-plane and compute exact "
                "rational boundary intersections."
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Exact rational half-plane intersection.",
        )
    )

    if not is_feasible:
        steps.append(
            _step(
                rule="lp.infeasible",
                before=SequenceExpression(
                    items=tuple(_constraint_ast(c, spec.variables) for c in spec.constraints)
                ),
                after=Symbol(name=Identifier("infeasible")),
                explanation=(
                    "No point satisfies all linear constraints simultaneously; the feasible region is empty."
                ),
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Pairwise intersections fail remaining half-plane inequalities.",
            )
        )
        return UnsolvedResult(
            query=query,
            reason="The linear program is infeasible (the feasible half-plane intersection is empty).",
            reason_code="infeasible",
            steps=tuple(steps),
        )

    deg_notes: tuple[StepNote, ...] = ()
    if degenerate_pts:
        deg_str = ", ".join(
            f"({_format_frac_str(px)}, {_format_frac_str(py)})" for px, py in degenerate_pts
        )
        deg_notes = (
            StepNote(
                label="degenerate_vertices",
                expression=Symbol(name=Identifier(deg_str)),
            ),
        )

    vertex_exprs = SequenceExpression(
        items=tuple(
            SequenceExpression(items=(_frac_to_ast(vx), _frac_to_ast(vy))) for vx, vy in vertices
        )
    )
    steps.append(
        _step(
            rule="lp.feasible_vertices",
            before=SequenceExpression(
                items=tuple(_constraint_ast(c, spec.variables) for c in spec.constraints)
            ),
            after=vertex_exprs,
            explanation=(
                f"Identified {len(vertices)} feasible extreme vertex/vertices"
                + (
                    f" (degenerate intersection with >= 3 active constraints at {len(degenerate_pts)} vertex/vertices)."
                    if degenerate_pts
                    else "."
                )
            ),
            method=VerificationMethod.SUBSTITUTION,
            detail="Every vertex satisfies all constraints with exact Fraction arithmetic.",
            notes=deg_notes,
        )
    )

    sign = Fraction(1) if spec.sense == "max" else Fraction(-1)
    unbounded_dirs = [
        (dx, dy, c0 * dx + c1 * dy) for dx, dy in rays if sign * (c0 * dx + c1 * dy) > 0
    ]
    if unbounded_dirs:
        dx, dy, slope = unbounded_dirs[0]
        steps.append(
            _step(
                rule="lp.unbounded",
                before=vertex_exprs,
                after=Symbol(name=Identifier("unbounded")),
                explanation=(
                    f"Recession ray d = ({_format_frac_str(dx)}, {_format_frac_str(dy)}) stays inside "
                    f"the feasible region forever while changing objective at rate {_format_frac_str(slope)}, "
                    f"so {spec.sense}imization is unbounded."
                ),
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Verified a*d <= 0 for all half-planes and strictly improving objective direction.",
            )
        )
        return UnsolvedResult(
            query=query,
            reason="The linear program is unbounded along a feasible recession ray.",
            reason_code="unbounded",
            steps=tuple(steps),
        )

    obj_vals = [c0 * vx + c1 * vy + spec.objective_offset for vx, vy in vertices]
    best_val = max(obj_vals) if spec.sense == "max" else min(obj_vals)
    opt_vertices = [pt for pt, val in zip(vertices, obj_vals, strict=True) if val == best_val]
    has_zero_ray = any((c0 * dx + c1 * dy) == 0 for dx, dy in rays)

    eval_notes = tuple(
        StepNote(
            label=f"v{idx + 1}",
            expression=Relation(
                operator=RelationOperator.EQUAL,
                left=SequenceExpression(items=(_frac_to_ast(vx), _frac_to_ast(vy))),
                right=_frac_to_ast(val),
            ),
        )
        for idx, ((vx, vy), val) in enumerate(zip(vertices, obj_vals, strict=True))
    )
    opt_summary = ", ".join(
        f"({_format_frac_str(vx)}, {_format_frac_str(vy)})" for vx, vy in opt_vertices
    )
    extra_msg = (
        f" Multiple optima exist along the optimal edge connecting {opt_summary}."
        if len(opt_vertices) > 1
        else (" Multiple optima exist along an optimal boundary ray." if has_zero_ray else "")
    )
    steps.append(
        _step(
            rule="lp.vertex_evaluation",
            before=_linear_ast(spec.objective, spec.variables, spec.objective_offset),
            after=_frac_to_ast(best_val),
            explanation=(
                f"Evaluate the objective at every feasible vertex. The {spec.sense}imum value is "
                f"{_format_frac_str(best_val)} achieved at {opt_summary}.{extra_msg}"
            ),
            method=VerificationMethod.SUBSTITUTION,
            detail="Fundamental Theorem of Linear Programming over extreme vertices.",
            notes=eval_notes,
        )
    )

    return _build_optimal_result(
        query=query,
        spec=spec,
        objective_value=best_val,
        optimal_vertices=opt_vertices,
        has_optimal_ray=has_zero_ray,
        steps=tuple(steps),
    )


# ---------------------------------------------------------------------------
# General Simplex (Two-Phase + Bland's Rule)
# ---------------------------------------------------------------------------


def _pivot_tableau(tableau: list[list[Fraction]], pivot_row: int, pivot_col: int) -> None:
    piv = tableau[pivot_row][pivot_col]
    n_cols = len(tableau[pivot_row])
    tableau[pivot_row] = [val / piv for val in tableau[pivot_row]]
    for r_idx, row in enumerate(tableau):
        if r_idx == pivot_row:
            continue
        factor = row[pivot_col]
        if factor != 0:
            tableau[r_idx] = [row[c] - factor * tableau[pivot_row][c] for c in range(n_cols)]


def _reconstruct_x(
    tableau: list[list[Fraction]],
    basis: list[int],
    n_cols_total: int,
    var_map: Sequence[tuple[int, int | None]],
) -> tuple[Fraction, ...]:
    col_vals = [Fraction(0)] * n_cols_total
    for row_idx, b_col in enumerate(basis):
        col_vals[b_col] = tableau[row_idx][-1]
    result: list[Fraction] = []
    for pos_col, neg_col in var_map:
        val = col_vals[pos_col] - (col_vals[neg_col] if neg_col is not None else Fraction(0))
        result.append(val)
    return tuple(result)


def _run_simplex_loop(
    tableau: list[list[Fraction]],
    basis: list[int],
    col_names: list[str],
    steps: list[SolutionStep],
    *,
    phase: int,
    expr_anchor: Expression,
    max_pivots: int = 512,
) -> tuple[Literal["optimal", "unbounded"], int | None]:
    n_rows = len(basis)
    n_vars = len(col_names)
    for _ in range(max_pivots):
        obj_row = tableau[-1]
        # Bland's rule: smallest column index with strictly negative reduced cost.
        enter_col: int | None = None
        for col_idx in range(n_vars):
            if obj_row[col_idx] < 0:
                enter_col = col_idx
                break
        if enter_col is None:
            return "optimal", None

        min_ratio: Fraction | None = None
        leave_row: int | None = None
        for r_idx in range(n_rows):
            coeff = tableau[r_idx][enter_col]
            if coeff > 0:
                ratio = tableau[r_idx][-1] / coeff
                if (
                    min_ratio is None
                    or ratio < min_ratio
                    or (ratio == min_ratio and basis[r_idx] < basis[cast("int", leave_row)])
                ):
                    min_ratio = ratio
                    leave_row = r_idx

        if leave_row is None or min_ratio is None:
            return "unbounded", enter_col

        leaving_name = col_names[basis[leave_row]]
        entering_name = col_names[enter_col]
        is_deg = min_ratio == 0
        before_val = tableau[-1][-1]
        _pivot_tableau(tableau, leave_row, enter_col)
        basis[leave_row] = enter_col
        after_val = tableau[-1][-1]

        rule_name = f"lp.simplex_phase{phase}_pivot"
        deg_text = (
            " (degenerate pivot, step ratio = 0; Bland's rule prevents cycling)" if is_deg else ""
        )
        steps.append(
            _step(
                rule=rule_name,
                before=expr_anchor,
                after=_frac_to_ast(after_val if phase == 2 else -after_val),
                explanation=(
                    f"Phase {phase} Bland's rule pivot: enter {entering_name}, leave {leaving_name} "
                    f"(min ratio = {_format_frac_str(min_ratio)}), objective changes from "
                    f"{_format_frac_str(before_val)} to {_format_frac_str(after_val)}{deg_text}."
                ),
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Row operations preserve equivalence at basic feasible solution (basis={tuple(col_names[b] for b in basis)}).",
            )
        )
    msg = "simplex iteration cap exceeded"
    raise RuntimeError(msg)


def _collect_alternative_optimal_vertices(
    tableau: list[list[Fraction]],
    basis: list[int],
    n_non_art_cols: int,
    var_map: Sequence[tuple[int, int | None]],
    *,
    limit: int = 32,
) -> tuple[list[tuple[Fraction, ...]], bool]:
    """Explore zero-reduced-cost pivots from optimal tableau to enumerate alternative optimal vertices."""
    init_x = _reconstruct_x(tableau, basis, n_non_art_cols, var_map)
    found_pts: list[tuple[Fraction, ...]] = [init_x]
    seen_pts: set[tuple[Fraction, ...]] = {init_x}
    seen_bases: set[tuple[int, ...]] = {tuple(sorted(basis))}
    has_ray = False

    queue: deque[tuple[list[list[Fraction]], list[int]]] = deque([(tableau, basis)])
    while queue and len(seen_bases) < limit:
        cur_tab, cur_basis = queue.popleft()
        cur_set = set(cur_basis)
        obj_row = cur_tab[-1]
        n_rows = len(cur_basis)
        for col_idx in range(n_non_art_cols):
            if col_idx in cur_set or obj_row[col_idx] != 0:
                continue
            min_ratio: Fraction | None = None
            candidate_rows: list[int] = []
            has_pos = False
            for r_idx in range(n_rows):
                entry = cur_tab[r_idx][col_idx]
                if entry > 0:
                    has_pos = True
                    ratio = cur_tab[r_idx][-1] / entry
                    if min_ratio is None or ratio < min_ratio:
                        min_ratio = ratio
                        candidate_rows = [r_idx]
                    elif ratio == min_ratio:
                        candidate_rows.append(r_idx)
            if not has_pos:
                # Verify direction induces non-zero movement in original variables (avoid x+/x- nullspace rays).
                col_delta = [Fraction(0)] * n_non_art_cols
                col_delta[col_idx] = Fraction(1)
                for r_idx, b_col in enumerate(cur_basis):
                    if b_col < n_non_art_cols:
                        col_delta[b_col] = -cur_tab[r_idx][col_idx]
                orig_moves = any(
                    col_delta[pos_c] - (col_delta[neg_c] if neg_c is not None else Fraction(0)) != 0
                    for pos_c, neg_c in var_map
                )
                if orig_moves:
                    has_ray = True
                continue
            for l_row in candidate_rows:
                nxt_basis = list(cur_basis)
                nxt_basis[l_row] = col_idx
                nxt_key = tuple(sorted(nxt_basis))
                if nxt_key in seen_bases:
                    continue
                seen_bases.add(nxt_key)
                nxt_tab = [list(r) for r in cur_tab]
                _pivot_tableau(nxt_tab, l_row, col_idx)
                nxt_x = _reconstruct_x(nxt_tab, nxt_basis, n_non_art_cols, var_map)
                if nxt_x not in seen_pts:
                    seen_pts.add(nxt_x)
                    found_pts.append(nxt_x)
                queue.append((nxt_tab, nxt_basis))
    return found_pts, has_ray


def lp_simplex_steps(
    spec_or_sense: LinearProgramSpec | LPSense,
    objective: Sequence[NumberLike] | str | Expression | None = None,
    constraints: Sequence[
        LinearConstraint | tuple[Sequence[NumberLike], str, NumberLike] | str | Expression
    ] = (),
    *,
    variables: Sequence[str] | None = None,
    non_negative: bool | Sequence[bool] = True,
    integer: bool = False,
) -> SolveResult:
    """Solve any n-variable linear program via Two-Phase Simplex with Bland's anti-cycling rule."""
    spec = normalize_lp_spec(
        spec_or_sense,
        objective,
        constraints,
        variables=variables,
        non_negative=non_negative,
        integer=integer,
    )
    query = make_lp_query(spec)
    if spec.integer:
        return _unsupported_integer_result(spec, query)

    expr_anchor = _lp_program_ast(spec)
    steps: list[SolutionStep] = []

    # Step 1: Handle free variables x = x+ - x-.
    col_names: list[str] = []
    obj_sense_sign = Fraction(1) if spec.sense == "max" else Fraction(-1)
    obj_col_coeffs: list[Fraction] = []
    var_map: list[tuple[int, int | None]] = []
    struct_rows_coeff_map: list[list[Fraction]] = [[] for _ in spec.constraints]

    for idx, var_name in enumerate(spec.variables):
        c_val = obj_sense_sign * spec.objective[idx]
        if spec.non_negative[idx]:
            pos_idx = len(col_names)
            col_names.append(var_name)
            obj_col_coeffs.append(c_val)
            var_map.append((pos_idx, None))
            for r_idx, con in enumerate(spec.constraints):
                struct_rows_coeff_map[r_idx].append(con.coefficients[idx])
        else:
            pos_idx = len(col_names)
            col_names.append(f"{var_name}+")
            obj_col_coeffs.append(c_val)
            neg_idx = len(col_names)
            col_names.append(f"{var_name}-")
            obj_col_coeffs.append(-c_val)
            var_map.append((pos_idx, neg_idx))
            for r_idx, con in enumerate(spec.constraints):
                a_ij = con.coefficients[idx]
                struct_rows_coeff_map[r_idx].extend((a_ij, -a_ij))

    # Zero-constraint boundary case: check signs directly.
    if not spec.constraints:
        unbounded = any(
            (not spec.non_negative[i] and spec.objective[i] != 0)
            or (spec.non_negative[i] and obj_sense_sign * spec.objective[i] > 0)
            for i in range(len(spec.variables))
        )
        if unbounded:
            steps.append(
                _step(
                    rule="lp.unbounded",
                    before=expr_anchor,
                    after=Symbol(name=Identifier("unbounded")),
                    explanation="No linear constraints bound an improving variable direction.",
                    method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                    detail="Unbounded coordinate ray with positive reduced profit.",
                )
            )
            return UnsolvedResult(
                query=query,
                reason="The linear program is unbounded (no constraints restrict the improving variable).",
                reason_code="unbounded",
                steps=tuple(steps),
            )
        zero_pt = tuple(Fraction(0) for _ in spec.variables)
        has_ray = any(c == 0 for c in spec.objective)
        steps.append(
            _step(
                rule="lp.simplex_optimal",
                before=expr_anchor,
                after=_frac_to_ast(spec.objective_offset),
                explanation=f"Optimal value {_format_frac_str(spec.objective_offset)} at the origin.",
                method=VerificationMethod.SUBSTITUTION,
                detail="All reduced costs are non-positive at x = 0.",
            )
        )
        return _build_optimal_result(
            query=query,
            spec=spec,
            objective_value=spec.objective_offset,
            optimal_vertices=[zero_pt],
            has_optimal_ray=has_ray,
            steps=tuple(steps),
        )

    # Step 2: Normalize constraint RHS >= 0 and add slack / surplus / artificial columns.
    norm_ops: list[LPOperator] = []
    norm_rhs: list[Fraction] = []
    norm_rows: list[list[Fraction]] = []
    for r_idx, con in enumerate(spec.constraints):
        row_c = list(struct_rows_coeff_map[r_idx])
        rhs_val = con.rhs
        op_val: LPOperator = con.operator
        if rhs_val < 0:
            rhs_val = -rhs_val
            row_c = [-val for val in row_c]
            if op_val == "<=":
                op_val = ">="
            elif op_val == ">=":
                op_val = "<="
        norm_rows.append(row_c)
        norm_ops.append(op_val)
        norm_rhs.append(rhs_val)

    slack_surplus_names: list[str] = []
    art_names: list[str] = []
    slack_surplus_by_row: dict[int, tuple[int, Fraction]] = {}
    non_struct_start = len(struct_rows_coeff_map[0])
    for r_idx, op_val in enumerate(norm_ops):
        if op_val == "<=":
            ss_col = non_struct_start + len(slack_surplus_names)
            slack_surplus_names.append(f"s{r_idx + 1}")
            slack_surplus_by_row[r_idx] = (ss_col, Fraction(1))
        elif op_val == ">=":
            ss_col = non_struct_start + len(slack_surplus_names)
            slack_surplus_names.append(f"e{r_idx + 1}")
            slack_surplus_by_row[r_idx] = (ss_col, Fraction(-1))
            art_names.append(f"a{r_idx + 1}")
        else:
            art_names.append(f"a{r_idx + 1}")

    col_names.extend(slack_surplus_names)
    n_non_art = len(col_names)
    col_names.extend(art_names)
    n_total_cols = len(col_names)

    tableau: list[list[Fraction]] = []
    basis: list[int] = []
    art_col_cursor = n_non_art
    for r_idx, op_val in enumerate(norm_ops):
        row = (
            list(norm_rows[r_idx])
            + [Fraction(0)] * (n_total_cols - non_struct_start)
            + [norm_rhs[r_idx]]
        )
        if r_idx in slack_surplus_by_row:
            ss_col, ss_val = slack_surplus_by_row[r_idx]
            row[ss_col] = ss_val
        if op_val == "<=":
            basis.append(slack_surplus_by_row[r_idx][0])
        else:
            row[art_col_cursor] = Fraction(1)
            basis.append(art_col_cursor)
            art_col_cursor += 1
        tableau.append(row)

    has_artificials = art_col_cursor > n_non_art
    steps.append(
        _step(
            rule="lp.standard_form",
            before=expr_anchor,
            after=SequenceExpression(
                items=tuple(Symbol(name=Identifier(col_names[b])) for b in basis)
            ),
            explanation=(
                f"Convert constraints to standard form with {n_non_art - non_struct_start} slack/surplus "
                f"and {art_col_cursor - n_non_art} artificial variable(s); initial basis = "
                f"{', '.join(col_names[b] for b in basis)}."
            ),
            method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            detail="RHS values normalized to >= 0.",
        )
    )

    # Phase 1 if artificial variables exist.
    if has_artificials:
        # Maximize -w = -sum(a_i): objective row stores [0..0, +1..+1 | 0], then eliminate basic art rows.
        p1_obj = (
            [Fraction(0)] * n_non_art + [Fraction(1)] * (n_total_cols - n_non_art) + [Fraction(0)]
        )
        for r_idx, b_col in enumerate(basis):
            if b_col >= n_non_art:
                p1_obj = [p1_obj[c] - tableau[r_idx][c] for c in range(n_total_cols + 1)]
        tableau.append(p1_obj)

        _run_simplex_loop(
            tableau,
            basis,
            col_names,
            steps,
            phase=1,
            expr_anchor=expr_anchor,
        )
        p1_val = -tableau[-1][-1]
        if p1_val > 0:
            steps.append(
                _step(
                    rule="lp.phase1_infeasible",
                    before=expr_anchor,
                    after=Symbol(name=Identifier("infeasible")),
                    explanation=(
                        f"Phase 1 minimum artificial sum is {_format_frac_str(p1_val)} > 0, proving the "
                        "constraints are mutually inconsistent."
                    ),
                    method=VerificationMethod.EXACT_ARITHMETIC,
                    detail="Optimal Phase 1 objective w > 0 certifies infeasibility.",
                )
            )
            return UnsolvedResult(
                query=query,
                reason="The linear program is infeasible (Phase 1 artificial sum remained strictly positive).",
                reason_code="infeasible",
                steps=tuple(steps),
            )

        # Remove artificial columns cleanly; pivot out or drop redundant zero-valued artificial rows.
        tableau.pop()  # drop Phase 1 objective row
        keep_rows: list[int] = []
        for r_idx in range(len(basis)):
            if basis[r_idx] < n_non_art:
                keep_rows.append(r_idx)
                continue
            # Try pivoting a non-artificial non-zero column into this degenerate artificial row.
            pivot_c: int | None = None
            for c_idx in range(n_non_art):
                if tableau[r_idx][c_idx] != 0:
                    pivot_c = c_idx
                    break
            if pivot_c is not None:
                _pivot_tableau(tableau, r_idx, pivot_c)
                basis[r_idx] = pivot_c
                keep_rows.append(r_idx)
            # Else redundant row 0*x = 0: drop it cleanly.

        tableau = [tableau[r_idx][:n_non_art] + [tableau[r_idx][-1]] for r_idx in keep_rows]
        basis = [basis[r_idx] for r_idx in keep_rows]
        col_names = col_names[:n_non_art]

    # Phase 2 objective row: maximize Z_adj = sum(obj_col_coeffs * x_j)
    # Equation: Z_adj - sum(c_j x_j) = 0  ==> row = [-c_j ..., | 0]
    struct_obj = obj_col_coeffs[:non_struct_start]
    p2_obj = (
        [-c for c in struct_obj] + [Fraction(0)] * (n_non_art - non_struct_start) + [Fraction(0)]
    )
    for r_idx, b_col in enumerate(basis):
        factor = p2_obj[b_col]
        if factor != 0:
            p2_obj = [p2_obj[c] - factor * tableau[r_idx][c] for c in range(n_non_art + 1)]
    tableau.append(p2_obj)

    status, enter_unb = _run_simplex_loop(
        tableau,
        basis,
        col_names,
        steps,
        phase=2,
        expr_anchor=expr_anchor,
    )
    if status == "unbounded":
        unb_name = col_names[cast("int", enter_unb)]
        steps.append(
            _step(
                rule="lp.unbounded",
                before=expr_anchor,
                after=Symbol(name=Identifier("unbounded")),
                explanation=(
                    f"Entering variable {unb_name} has negative reduced cost (improving objective) "
                    "and all constraint column entries <= 0, so it can increase without bound."
                ),
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="No positive pivot candidate exists in the entering column.",
            )
        )
        return UnsolvedResult(
            query=query,
            reason="The linear program is unbounded along an improving feasible ray.",
            reason_code="unbounded",
            steps=tuple(steps),
        )

    best_obj = obj_sense_sign * tableau[-1][-1] + spec.objective_offset
    opt_pts, has_ray = _collect_alternative_optimal_vertices(
        tableau,
        basis,
        n_non_art,
        var_map,
    )
    opt_summary = ", ".join(
        "(" + ", ".join(_format_frac_str(val) for val in pt) + ")" for pt in sorted(set(opt_pts))
    )
    steps.append(
        _step(
            rule="lp.simplex_optimal",
            before=expr_anchor,
            after=_frac_to_ast(best_obj),
            explanation=(
                f"All reduced costs are non-negative, certifying optimality with {spec.sense} objective "
                f"{_format_frac_str(best_obj)} at {opt_summary}."
                + (
                    " Additional zero reduced costs indicate multiple optimal solutions."
                    if (len(set(opt_pts)) > 1 or has_ray)
                    else ""
                )
            ),
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail="Simplex optimality criterion (c_bar >= 0 for maximization / transformed objective).",
        )
    )

    return _build_optimal_result(
        query=query,
        spec=spec,
        objective_value=best_obj,
        optimal_vertices=opt_pts,
        has_optimal_ray=has_ray,
        steps=tuple(steps),
    )


def solve_lp_steps(
    spec_or_sense: LinearProgramSpec | LPSense,
    objective: Sequence[NumberLike] | str | Expression | None = None,
    constraints: Sequence[
        LinearConstraint | tuple[Sequence[NumberLike], str, NumberLike] | str | Expression
    ] = (),
    *,
    variables: Sequence[str] | None = None,
    non_negative: bool | Sequence[bool] = True,
    integer: bool = False,
    method: Literal["auto", "graphical", "simplex"] = "auto",
) -> SolveResult:
    """Solve a linear program with 'auto', 'graphical' (2D), or 'simplex' method."""
    spec = normalize_lp_spec(
        spec_or_sense,
        objective,
        constraints,
        variables=variables,
        non_negative=non_negative,
        integer=integer,
    )
    if spec.integer:
        return _unsupported_integer_result(spec, make_lp_query(spec))
    match method:
        case "graphical":
            return lp_graphical_steps(spec)
        case "simplex":
            return lp_simplex_steps(spec)
        case "auto":
            if len(spec.variables) == 2:
                return lp_graphical_steps(spec)
            return lp_simplex_steps(spec)
