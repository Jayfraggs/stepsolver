"""Part 25 Visual Learning Scenes: data-only, deterministic, versioned JSON descriptors and SVG snapshots."""

from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass
from fractions import Fraction
from html import escape
from typing import Literal, cast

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
    Symbol,
)
from stepsolver.formatter import format_expression
from stepsolver.graph import graph_scene_svg
from stepsolver.graph_geometry import (
    construct_circle_scene,
    construct_rectangle_scene,
    construct_regular_polygon_scene,
    construct_triangle_sss_scene,
)
from stepsolver.graph_model import (
    ConstructionStep,
    GeometryAngleMark,
    GeometryArc,
    GeometryPoint,
    GeometryScene,
    GeometrySegment,
    GraphAnnotation,
    GraphMarker,
    GraphScene,
    GraphSeries,
    NumberLineInterval,
    NumberLineScene,
    Viewport,
)
from stepsolver.graph_params import GraphKeyframe, transformation_keyframes
from stepsolver.graph_regions import graph_number_line
from stepsolver.parser import parse_expression
from stepsolver.results import ExactResult, SolveResult
from stepsolver.sympy_conversion import SympyConverter

SemanticRole = Literal["positive", "negative", "highlight", "neutral", "removed"]

_UNSUPPORTED_ANIMATION_RULES = frozenset(
    {
        "backend_solve",
        "exact_result",
        "compute_exact_result",
        "unknown",
        "unsupported",
        "lp.integer_unsupported",
    }
)

_INTERVAL_RE = re.compile(
    r"^\s*([(\[])\s*([-+]?(?:\d+(?:/\d+)?|\d*\.\d+|oo|infinity))\s*,\s*([-+]?(?:\d+(?:/\d+)?|\d*\.\d+|oo|infinity))\s*([)\]])\s*$",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Versioned Visual Scene Dataclasses (role + relative geometry only)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class FractionSegment:
    """One relative horizontal segment inside a unit or multi-unit fraction bar."""

    index: int
    x: float
    width: float
    role: SemanticRole
    label: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class FractionAreaCell:
    """One relative 2D cell inside a 1x1 area multiplication grid."""

    row: int
    col: int
    x: float
    y: float
    width: float
    height: float
    role: SemanticRole


@dataclass(frozen=True, slots=True, kw_only=True)
class FractionBar:
    """One partitioned fraction bar with unit-relative segments."""

    label: str
    numerator: int
    denominator: int
    row_index: int
    segments: tuple[FractionSegment, ...]
    unit_count: int = 1


@dataclass(frozen=True, slots=True, kw_only=True)
class FractionBarScene:
    """Visual scene descriptor for fraction equivalence, operations, and decimal number lines."""

    version: int = 1
    scene_kind: Literal["fraction_bar"] = "fraction_bar"
    operation: str
    expression: str
    result_fraction: str
    bars: tuple[FractionBar, ...]
    area_cells: tuple[FractionAreaCell, ...] = ()
    decimal_value: float | None = None
    number_line: NumberLineScene | None = None

    def to_payload(self) -> dict[str, object]:
        """Serialize this fraction-bar scene into a versioned JSON dictionary."""
        return visual_scene_to_dict(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class AlgebraTile:
    """One unit, x, or x^2 tile in relative grid coordinates."""

    tile_type: Literal["x2", "x", "1"]
    role: SemanticRole
    x: float
    y: float
    width: float
    height: float
    orientation: Literal["square", "horizontal", "vertical"] = "square"


@dataclass(frozen=True, slots=True, kw_only=True)
class AlgebraTilesScene:
    """Algebra-tile representation, factoring area model, or completing-the-square layout."""

    version: int = 1
    scene_kind: Literal["algebra_tiles"] = "algebra_tiles"
    mode: Literal["represent", "factor_rectangle", "complete_the_square"]
    variable: str = "x"
    expression: str
    x2_count: int
    x_count: int
    unit_count: int
    tiles: tuple[AlgebraTile, ...]
    factor_width: str | None = None
    factor_height: str | None = None
    completed_square: str | None = None
    added_zero_pairs: int = 0

    def __post_init__(self) -> None:
        if not verify_algebra_tiles_consistency(self):
            msg = (
                f"algebra tile counts ({self.x2_count}, {self.x_count}, {self.unit_count}) "
                f"do not match expression {self.expression!r}"
            )
            raise ValueError(msg)

    def to_payload(self) -> dict[str, object]:
        """Serialize this algebra-tiles scene into a versioned JSON dictionary."""
        return visual_scene_to_dict(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class BalanceItem:
    """One symbolic or numeric weight placed on one pan of a balance scale."""

    label: str
    kind: Literal["variable", "constant", "operation"]
    coefficient: str
    role: SemanticRole


@dataclass(frozen=True, slots=True, kw_only=True)
class BalanceScaleState:
    """One step state along an equation balance-scale derivation."""

    step_number: int
    rule: str
    operation_label: str
    left_expression: str
    right_expression: str
    left_items: tuple[BalanceItem, ...]
    right_items: tuple[BalanceItem, ...]
    tilt: float = 0.0


@dataclass(frozen=True, slots=True, kw_only=True)
class EquationBalanceScene:
    """Step-by-step balance-scale visualization for solving a linear equation."""

    version: int = 1
    scene_kind: Literal["equation_balance"] = "equation_balance"
    equation: str
    variable: str
    states: tuple[BalanceScaleState, ...]

    def to_payload(self) -> dict[str, object]:
        """Serialize this equation-balance scene into a versioned JSON dictionary."""
        return visual_scene_to_dict(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphTransformationScene:
    """Function transformation keyframe timeline reusing Part 15 GraphKeyframe."""

    version: int = 1
    scene_kind: Literal["graph_transformation"] = "graph_transformation"
    base_expression: str
    transformation: str
    keyframes: tuple[GraphKeyframe, ...]
    static_end_frame: GraphScene

    def to_payload(self) -> dict[str, object]:
        """Serialize this graph-transformation scene into a versioned JSON dictionary."""
        return visual_scene_to_dict(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class GeometryConstructionScene:
    """Ordered geometric construction steps and diagram reusing Part 18 GeometryScene."""

    version: int = 1
    scene_kind: Literal["geometry_construction"] = "geometry_construction"
    shape: str
    graph_scene: GraphScene
    geometry_scene: GeometryScene
    construction: tuple[ConstructionStep, ...]

    def to_payload(self) -> dict[str, object]:
        """Serialize this geometry-construction scene into a versioned JSON dictionary."""
        return visual_scene_to_dict(self)


@dataclass(frozen=True, slots=True, kw_only=True)
class StepFrameState:
    """Reduced-motion static snapshot representing the end state of one step."""

    label: str
    expression_ascii: str
    role: SemanticRole = "highlight"


@dataclass(frozen=True, slots=True, kw_only=True)
class StepKeyframe:
    """One animation keyframe derived 1:1 from a verified SolveResult SolutionStep."""

    step_number: int
    rule: str
    t: float
    explanation: str
    before_ascii: str
    after_ascii: str
    static_end_state: StepFrameState
    scene_ref: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class StepAnimation:
    """Keyframe timeline derived strictly 1:1 from SolutionSteps with static reduced-motion frames."""

    version: int = 1
    scene_kind: Literal["step_animation"] = "step_animation"
    source: str
    keyframes: tuple[StepKeyframe, ...]

    def to_payload(self) -> dict[str, object]:
        """Serialize this step-animation scene into a versioned JSON dictionary."""
        return visual_scene_to_dict(self)


type VisualScene = (
    FractionBarScene
    | AlgebraTilesScene
    | EquationBalanceScene
    | GraphTransformationScene
    | GeometryConstructionScene
    | NumberLineScene
    | StepAnimation
)


# ---------------------------------------------------------------------------
# Fraction Bar Scene Builders
# ---------------------------------------------------------------------------


def _parse_frac(val: Fraction | int | str) -> Fraction:
    if isinstance(val, Fraction):
        return val
    if isinstance(val, int) and not isinstance(val, bool):
        return Fraction(val)
    return Fraction(str(val).strip())


def _frac_label(frac: Fraction) -> str:
    return f"{frac.numerator}/{frac.denominator}" if frac.denominator != 1 else str(frac.numerator)


def _make_bar(
    *,
    label: str,
    numerator: int,
    denominator: int,
    row_index: int,
    role_active: SemanticRole = "positive",
    highlight_tail: int = 0,
) -> FractionBar:
    if denominator <= 0:
        msg = f"denominator must be positive, got {denominator}"
        raise ValueError(msg)
    abs_num = abs(numerator)
    unit_count = max(1, math.ceil(abs_num / denominator))
    total_parts = unit_count * denominator
    w = 1.0 / denominator
    segs: list[FractionSegment] = []
    for idx in range(total_parts):
        if idx < abs_num:
            if highlight_tail > 0 and idx >= abs_num - highlight_tail:
                seg_role: SemanticRole = "highlight"
            else:
                seg_role = "negative" if numerator < 0 else role_active
        else:
            seg_role = "neutral"
        segs.append(
            FractionSegment(
                index=idx,
                x=idx * w,
                width=w,
                role=seg_role,
                label=f"1/{denominator}",
            )
        )
    return FractionBar(
        label=label,
        numerator=numerator,
        denominator=denominator,
        row_index=row_index,
        segments=tuple(segs),
        unit_count=unit_count,
    )


def _fraction_point_number_line(frac: Fraction, expr_label: str) -> NumberLineScene:
    val = float(frac)
    return NumberLineScene(
        variable="x",
        expression=expr_label,
        intervals=(
            NumberLineInterval(
                start=val,
                end=val,
                start_closed=True,
                end_closed=True,
                label=f"{_frac_label(frac)} = {val:g}",
            ),
        ),
        markers=(GraphMarker(kind="closed_endpoint", x=val, y=0.0, exactness="exact"),),
    )


def fraction_bar_scene(
    left: Fraction | int | str,
    right: Fraction | int | str | None = None,
    *,
    operation: Literal[
        "equivalent",
        "common_denominator",
        "add",
        "subtract",
        "multiply",
        "divide",
        "decimal",
    ] = "equivalent",
    scale: int = 2,
) -> FractionBarScene:
    """Build a deterministic FractionBarScene for equivalence, operations, or decimal number lines."""
    f1 = _parse_frac(left)
    if operation == "equivalent":
        k = max(2, scale)
        f2 = _parse_frac(right) if right is not None else f1
        # If right provided and equivalent, display both; otherwise scale left by k.
        if right is not None and f2 == f1:
            b2_num, b2_den = f2.numerator, f2.denominator
            if b2_den == f1.denominator:
                b2_num, b2_den = f1.numerator * k, f1.denominator * k
        else:
            b2_num, b2_den = f1.numerator * k, f1.denominator * k
        b1 = _make_bar(
            label=_frac_label(f1), numerator=f1.numerator, denominator=f1.denominator, row_index=0
        )
        b2 = _make_bar(
            label=f"{b2_num}/{b2_den}",
            numerator=b2_num,
            denominator=b2_den,
            row_index=1,
            role_active="highlight",
        )
        return FractionBarScene(
            operation="equivalent",
            expression=f"{_frac_label(f1)} = {b2_num}/{b2_den}",
            result_fraction=_frac_label(f1),
            bars=(b1, b2),
        )

    if operation == "decimal":
        dec = float(f1)
        b1 = _make_bar(
            label=_frac_label(f1), numerator=f1.numerator, denominator=f1.denominator, row_index=0
        )
        nl = _fraction_point_number_line(f1, f"{_frac_label(f1)} = {dec:.6g}")
        return FractionBarScene(
            operation="decimal",
            expression=_frac_label(f1),
            result_fraction=_frac_label(f1),
            bars=(b1,),
            decimal_value=dec,
            number_line=nl,
        )

    if right is None:
        msg = f"operation {operation!r} requires a right fraction operand"
        raise ValueError(msg)
    f2 = _parse_frac(right)
    lcm_den = math.lcm(f1.denominator, f2.denominator)
    n1 = f1.numerator * (lcm_den // f1.denominator)
    n2 = f2.numerator * (lcm_den // f2.denominator)

    if operation == "common_denominator":
        bars: tuple[FractionBar, ...] = (
            _make_bar(
                label=_frac_label(f1),
                numerator=f1.numerator,
                denominator=f1.denominator,
                row_index=0,
            ),
            _make_bar(
                label=_frac_label(f2),
                numerator=f2.numerator,
                denominator=f2.denominator,
                row_index=1,
            ),
            _make_bar(
                label=f"{n1}/{lcm_den}",
                numerator=n1,
                denominator=lcm_den,
                row_index=2,
                role_active="highlight",
            ),
            _make_bar(
                label=f"{n2}/{lcm_den}",
                numerator=n2,
                denominator=lcm_den,
                row_index=3,
                role_active="highlight",
            ),
        )
        return FractionBarScene(
            operation="common_denominator",
            expression=f"{_frac_label(f1)}, {_frac_label(f2)}",
            result_fraction=f"{n1}/{lcm_den}, {n2}/{lcm_den}",
            bars=bars,
        )

    if operation == "add":
        res = f1 + f2
        n_sum = n1 + n2
        bars = (
            _make_bar(label=f"{n1}/{lcm_den}", numerator=n1, denominator=lcm_den, row_index=0),
            _make_bar(
                label=f"{n2}/{lcm_den}",
                numerator=n2,
                denominator=lcm_den,
                row_index=1,
                role_active="highlight",
            ),
            _make_bar(
                label=f"{_frac_label(res)} ({n_sum}/{lcm_den})",
                numerator=n_sum,
                denominator=lcm_den,
                row_index=2,
                highlight_tail=max(0, n2) if n_sum > 0 else 0,
            ),
        )
        return FractionBarScene(
            operation="add",
            expression=f"{_frac_label(f1)} + {_frac_label(f2)}",
            result_fraction=_frac_label(res),
            bars=bars,
            number_line=_fraction_point_number_line(res, f"{_frac_label(f1)} + {_frac_label(f2)}"),
        )

    if operation == "subtract":
        res = f1 - f2
        n_diff = n1 - n2
        bars = (
            _make_bar(label=f"{n1}/{lcm_den}", numerator=n1, denominator=lcm_den, row_index=0),
            _make_bar(label=f"-{n2}/{lcm_den}", numerator=-n2, denominator=lcm_den, row_index=1),
            _make_bar(
                label=_frac_label(res),
                numerator=n_diff,
                denominator=lcm_den,
                row_index=2,
                role_active="highlight",
            ),
        )
        return FractionBarScene(
            operation="subtract",
            expression=f"{_frac_label(f1)} - {_frac_label(f2)}",
            result_fraction=_frac_label(res),
            bars=bars,
            number_line=_fraction_point_number_line(res, f"{_frac_label(f1)} - {_frac_label(f2)}"),
        )

    if operation == "multiply":
        res = f1 * f2
        cols = f1.denominator
        rows = f2.denominator
        cw = 1.0 / cols
        ch = 1.0 / rows
        active_cols = abs(f1.numerator)
        active_rows = abs(f2.numerator)
        neg_product = (f1.numerator * f2.numerator) < 0
        cells: list[FractionAreaCell] = []
        for r in range(rows):
            for c in range(cols):
                if c < active_cols and r < active_rows:
                    c_role: SemanticRole = "negative" if neg_product else "highlight"
                elif c < active_cols or r < active_rows:
                    c_role = "positive"
                else:
                    c_role = "neutral"
                cells.append(
                    FractionAreaCell(
                        row=r, col=c, x=c * cw, y=r * ch, width=cw, height=ch, role=c_role
                    )
                )
        bars = (
            _make_bar(
                label=_frac_label(f1),
                numerator=f1.numerator,
                denominator=f1.denominator,
                row_index=0,
            ),
            _make_bar(
                label=_frac_label(f2),
                numerator=f2.numerator,
                denominator=f2.denominator,
                row_index=1,
            ),
            _make_bar(
                label=_frac_label(res),
                numerator=res.numerator,
                denominator=res.denominator,
                row_index=2,
                role_active="highlight",
            ),
        )
        return FractionBarScene(
            operation="multiply",
            expression=f"{_frac_label(f1)} * {_frac_label(f2)}",
            result_fraction=_frac_label(res),
            bars=bars,
            area_cells=tuple(cells),
        )

    # operation == "divide"
    if f2 == 0:
        msg = "division by zero in fraction_bar_scene"
        raise ValueError(msg)
    res = f1 / f2
    bars = (
        _make_bar(
            label=f"{n1}/{lcm_den} (dividend)", numerator=n1, denominator=lcm_den, row_index=0
        ),
        _make_bar(
            label=f"{n2}/{lcm_den} (divisor)",
            numerator=n2,
            denominator=lcm_den,
            row_index=1,
            role_active="highlight",
        ),
        _make_bar(
            label=_frac_label(res),
            numerator=res.numerator,
            denominator=res.denominator,
            row_index=2,
            role_active="highlight",
        ),
    )
    return FractionBarScene(
        operation="divide",
        expression=f"({_frac_label(f1)}) / ({_frac_label(f2)})",
        result_fraction=_frac_label(res),
        bars=bars,
        number_line=_fraction_point_number_line(res, f"({_frac_label(f1)}) / ({_frac_label(f2)})"),
    )


# ---------------------------------------------------------------------------
# Algebra Tiles & Symbolic Consistency
# ---------------------------------------------------------------------------


def _extract_int_quadratic(expr: str | Expression, variable: str) -> tuple[int, int, int, str]:
    converter = SympyConverter()
    ast_expr = parse_expression(expr) if isinstance(expr, str) else expr
    sym_expr = sp.expand(converter.to_sympy(ast_expr))
    sym = sp.Symbol(variable, real=True)
    extra = {str(s) for s in sym_expr.free_symbols} - {variable}
    if extra:
        msg = f"algebra tiles expect single variable {variable!r}, found {sorted(extra)}"
        raise ValueError(msg)
    # Match exact symbol instance if converter created it without matching hash issues.
    free_var = next((s for s in sym_expr.free_symbols if str(s) == variable), sym)
    try:
        poly = sp.Poly(sym_expr, free_var)
    except sp.PolynomialError as exc:
        msg = f"expression {expr!r} is not a polynomial in {variable}"
        raise ValueError(msg) from exc
    if poly.total_degree() > 2:
        msg = f"algebra tiles support degree <= 2 polynomials, got degree {poly.total_degree()}"
        raise ValueError(msg)
    coeffs: list[int] = []
    for deg in (2, 1, 0):
        c_val = sp.Rational(str(poly.coeff_monomial(free_var**deg if deg > 0 else 1)))
        if c_val.q != 1:
            msg = f"algebra tiles require integer coefficients, got {c_val}"
            raise ValueError(msg)
        coeffs.append(int(c_val.p))
    return coeffs[0], coeffs[1], coeffs[2], format_expression(ast_expr)


def verify_algebra_tiles_consistency(scene: AlgebraTilesScene) -> bool:
    """Verify symbolically that net signed tile counts match the scene polynomial expression."""
    x2_net = 0
    x_net = 0
    u_net = 0
    for tile in scene.tiles:
        sign = (
            -1 if tile.role == "negative" else (1 if tile.role in ("positive", "highlight") else 0)
        )
        if tile.tile_type == "x2":
            x2_net += sign
        elif tile.tile_type == "x":
            x_net += sign
        else:
            u_net += sign
    if (x2_net, x_net, u_net) != (scene.x2_count, scene.x_count, scene.unit_count):
        return False
    converter = SympyConverter()
    sym = sp.Symbol(scene.variable, real=True)
    target = converter.to_sympy(parse_expression(scene.expression))
    # Match free symbol instance from target cleanly.
    free_var = next((s for s in target.free_symbols if str(s) == scene.variable), sym)
    tile_poly = scene.x2_count * (free_var**2) + scene.x_count * free_var + scene.unit_count
    return sp.simplify(sp.expand(target - tile_poly)) == sp.Integer(0)


def algebra_tiles_scene(
    expression: str | Expression,
    *,
    mode: Literal["represent", "factor_rectangle", "complete_the_square"] = "represent",
    variable: str = "x",
) -> AlgebraTilesScene:
    """Build an AlgebraTilesScene for representation, factoring area rectangle, or completing the square."""
    a, b, c, expr_text = _extract_int_quadratic(expression, variable)
    x_len = 2.0
    unit_len = 1.0
    tiles: list[AlgebraTile] = []

    if mode == "represent":
        cursor_x = 0.0
        for i in range(abs(a)):
            tiles.append(
                AlgebraTile(
                    tile_type="x2",
                    role="positive" if a > 0 else "negative",
                    x=cursor_x + i * (x_len + 0.25),
                    y=0.0,
                    width=x_len,
                    height=x_len,
                    orientation="square",
                )
            )
        if a != 0:
            cursor_x += abs(a) * (x_len + 0.25) + 0.4
        for i in range(abs(b)):
            tiles.append(
                AlgebraTile(
                    tile_type="x",
                    role="positive" if b > 0 else "negative",
                    x=cursor_x + i * (unit_len + 0.15),
                    y=0.0,
                    width=unit_len,
                    height=x_len,
                    orientation="vertical",
                )
            )
        if b != 0:
            cursor_x += abs(b) * (unit_len + 0.15) + 0.4
        for i in range(abs(c)):
            col = i % 4
            row = i // 4
            tiles.append(
                AlgebraTile(
                    tile_type="1",
                    role="positive" if c > 0 else "negative",
                    x=cursor_x + col * (unit_len + 0.15),
                    y=row * (unit_len + 0.15),
                    width=unit_len,
                    height=unit_len,
                    orientation="square",
                )
            )
        return AlgebraTilesScene(
            mode="represent",
            variable=variable,
            expression=expr_text,
            x2_count=a,
            x_count=b,
            unit_count=c,
            tiles=tuple(tiles),
        )

    if mode == "factor_rectangle":
        if a <= 0:
            msg = "factor_rectangle requires positive leading x^2 coefficient"
            raise ValueError(msg)
        disc = b * b - 4 * a * c
        if disc < 0:
            msg = f"polynomial {expr_text} has negative discriminant and no real linear factors"
            raise ValueError(msg)
        root_disc = math.isqrt(disc)
        if root_disc * root_disc != disc:
            msg = f"polynomial {expr_text} does not factor with integer tiles"
            raise ValueError(msg)
        # Find integer rectangle (p*x + q)(r*x + s) = a*x^2 + b*x + c with p, r > 0
        matched: tuple[int, int, int, int] | None = None
        for p in range(1, a + 1):
            if a % p != 0:
                continue
            r = a // p
            # p*s + r*q = b and q*s = c
            for q in range(-abs(c) - 1, abs(c) + 2):
                if c == 0:
                    for q0 in (0,):
                        if b % p == 0:
                            matched = (p, q0, r, b // p)
                            break
                elif q != 0 and c % q == 0:
                    s = c // q
                    if p * s + r * q == b:
                        matched = (p, q, r, s)
                        break
            if matched is not None:
                break
        if matched is None:
            msg = f"could not construct integer factor rectangle for {expr_text}"
            raise ValueError(msg)
        p, q, r, s = matched
        # Layout grid: height p x-rows + |q| unit rows; width r x-cols + |s| unit cols
        for pr in range(p):
            for pc in range(r):
                tiles.append(
                    AlgebraTile(
                        tile_type="x2",
                        role="positive",
                        x=pc * x_len,
                        y=pr * x_len,
                        width=x_len,
                        height=x_len,
                        orientation="square",
                    )
                )
        # Vertical x strips on right: p rows by |s| unit cols (value p*s * x)
        for pr in range(p):
            for sc in range(abs(s)):
                tiles.append(
                    AlgebraTile(
                        tile_type="x",
                        role="positive" if s > 0 else "negative",
                        x=r * x_len + sc * unit_len,
                        y=pr * x_len,
                        width=unit_len,
                        height=x_len,
                        orientation="vertical",
                    )
                )
        # Horizontal x strips on bottom: |q| unit rows by r x cols (value q*r * x)
        for qr in range(abs(q)):
            for pc in range(r):
                tiles.append(
                    AlgebraTile(
                        tile_type="x",
                        role="positive" if q > 0 else "negative",
                        x=pc * x_len,
                        y=p * x_len + qr * unit_len,
                        width=x_len,
                        height=unit_len,
                        orientation="horizontal",
                    )
                )
        # Unit tiles in bottom-right corner: |q| rows by |s| cols (value q*s)
        u_sign = q * s
        for qr in range(abs(q)):
            for sc in range(abs(s)):
                tiles.append(
                    AlgebraTile(
                        tile_type="1",
                        role="positive" if u_sign > 0 else "negative",
                        x=r * x_len + sc * unit_len,
                        y=p * x_len + qr * unit_len,
                        width=unit_len,
                        height=unit_len,
                        orientation="square",
                    )
                )
        w_label = (
            f"{'' if r == 1 else r}{variable}{'+' + str(s) if s > 0 else (str(s) if s < 0 else '')}"
        )
        h_label = (
            f"{'' if p == 1 else p}{variable}{'+' + str(q) if q > 0 else (str(q) if q < 0 else '')}"
        )
        return AlgebraTilesScene(
            mode="factor_rectangle",
            variable=variable,
            expression=expr_text,
            x2_count=a,
            x_count=b,
            unit_count=c,
            tiles=tuple(tiles),
            factor_width=w_label,
            factor_height=h_label,
        )

    if a != 1 or b % 2 != 0:
        msg = "complete_the_square algebra tiles require x^2 + 2*k*x + c with integer k"
        raise ValueError(msg)
    k = b // 2
    tiles.append(
        AlgebraTile(
            tile_type="x2",
            role="positive",
            x=0.0,
            y=0.0,
            width=x_len,
            height=x_len,
            orientation="square",
        )
    )
    # Split 2*k x-tiles into k vertical strips on right and k horizontal strips on bottom.
    x_role: SemanticRole = "positive" if k >= 0 else "negative"
    for i in range(abs(k)):
        tiles.append(
            AlgebraTile(
                tile_type="x",
                role=x_role,
                x=x_len + i * unit_len,
                y=0.0,
                width=unit_len,
                height=x_len,
                orientation="vertical",
            )
        )
        tiles.append(
            AlgebraTile(
                tile_type="x",
                role=x_role,
                x=0.0,
                y=x_len + i * unit_len,
                width=x_len,
                height=unit_len,
                orientation="horizontal",
            )
        )
    # Square corner uses k^2 highlight positive unit tiles; balance total units to equal c!
    needed_corner = k * k
    remainder = c - needed_corner
    for qr in range(abs(k)):
        for sc in range(abs(k)):
            tiles.append(
                AlgebraTile(
                    tile_type="1",
                    role="highlight",
                    x=x_len + sc * unit_len,
                    y=x_len + qr * unit_len,
                    width=unit_len,
                    height=unit_len,
                    orientation="square",
                )
            )
    zero_pairs = max(0, needed_corner - c) if remainder < 0 else 0
    rem_x = x_len + abs(k) * unit_len + 0.5
    for idx in range(abs(remainder)):
        tiles.append(
            AlgebraTile(
                tile_type="1",
                role="positive" if remainder > 0 else "negative",
                x=rem_x + (idx % 4) * (unit_len + 0.1),
                y=(idx // 4) * (unit_len + 0.1),
                width=unit_len,
                height=unit_len,
                orientation="square",
            )
        )
    inner = f"{variable} + {k}" if k >= 0 else f"{variable} - {-k}"
    completed = f"({inner})^2" + (
        f" + {remainder}" if remainder > 0 else (f" - {-remainder}" if remainder < 0 else "")
    )
    return AlgebraTilesScene(
        mode="complete_the_square",
        variable=variable,
        expression=expr_text,
        x2_count=a,
        x_count=b,
        unit_count=c,
        tiles=tuple(tiles),
        completed_square=completed,
        added_zero_pairs=zero_pairs,
    )


# ---------------------------------------------------------------------------
# Equation Balance Scene
# ---------------------------------------------------------------------------


def _unwrap_pedagogical_ast(expr: Expression, op_items: list[BalanceItem]) -> Expression:
    """Recursively unwrap introduced_* / crossed_out / grouped AST nodes for SymPy evaluation."""
    if isinstance(expr, FunctionCall):
        fn = str(expr.name)
        args = expr.arguments
        if fn == "crossed_out" and len(args) == 1:
            op_items.append(
                BalanceItem(
                    label=format_expression(args[0]),
                    kind="operation",
                    coefficient="0",
                    role="removed",
                )
            )
            return Number(value=Fraction(0))
        if fn == "grouped" and len(args) == 1:
            return _unwrap_pedagogical_ast(args[0], op_items)
        op_bin = {
            "introduced_add": BinaryOperator.ADD,
            "introduced_subtract": BinaryOperator.SUBTRACT,
            "introduced_product": BinaryOperator.MULTIPLY,
            "introduced_quotient": BinaryOperator.DIVIDE,
        }.get(fn)
        if op_bin is not None and len(args) == 2:
            op_items.append(
                BalanceItem(
                    label=f"{op_bin.value} {format_expression(args[1])}",
                    kind="operation",
                    coefficient="1",
                    role="highlight",
                )
            )
            return BinaryExpression(
                operator=op_bin,
                left=_unwrap_pedagogical_ast(args[0], op_items),
                right=_unwrap_pedagogical_ast(args[1], op_items),
            )
    if isinstance(expr, BinaryExpression):
        return BinaryExpression(
            operator=expr.operator,
            left=_unwrap_pedagogical_ast(expr.left, op_items),
            right=_unwrap_pedagogical_ast(expr.right, op_items),
        )
    return expr


def _decompose_linear_side(
    expr: Expression,
    variable: str,
    converter: SympyConverter,
) -> tuple[BalanceItem, ...]:
    op_items: list[BalanceItem] = []
    clean_expr = _unwrap_pedagogical_ast(expr, op_items)
    items: list[BalanceItem] = []
    try:
        sym_expr = sp.expand(converter.to_sympy(clean_expr))
        free_var = next(
            (s for s in sym_expr.free_symbols if str(s) == variable), sp.Symbol(variable, real=True)
        )
        poly: sp.Poly | None = None
        if not (sym_expr.free_symbols - {free_var}):
            poly = sp.Poly(sym_expr, free_var)
        if poly is not None and poly.total_degree() <= 1:
            coeff_r = sp.Rational(str(poly.coeff_monomial(free_var)))
            const_r = sp.Rational(str(poly.coeff_monomial(1)))
            coeff = Fraction(int(coeff_r.p), int(coeff_r.q))
            const = Fraction(int(const_r.p), int(const_r.q))
            if coeff != 0:
                items.append(
                    BalanceItem(
                        label=f"{coeff}*{variable}"
                        if abs(coeff) != 1
                        else (variable if coeff > 0 else f"-{variable}"),
                        kind="variable",
                        coefficient=str(coeff),
                        role="positive" if coeff > 0 else "negative",
                    )
                )
            if const != 0 or coeff == 0:
                items.append(
                    BalanceItem(
                        label=str(const),
                        kind="constant",
                        coefficient=str(const),
                        role="positive" if const > 0 else ("negative" if const < 0 else "neutral"),
                    )
                )
            items.extend(op_items)
            return tuple(items)
    except (AttributeError, TypeError, ValueError, sp.PolynomialError):
        pass
    items.append(
        BalanceItem(
            label=format_expression(expr),
            kind="variable" if variable in format_expression(expr) else "constant",
            coefficient="1",
            role="neutral",
        )
    )
    items.extend(op_items)
    return tuple(items)


def equation_balance_scene(result_or_equation: ExactResult | str) -> EquationBalanceScene | None:
    """Build step-by-step EquationBalanceScene states from a linear solve result or equation string."""
    converter = SympyConverter()
    if isinstance(result_or_equation, str):
        parsed = parse_expression(result_or_equation)
        if not isinstance(parsed, Relation) or parsed.operator is not RelationOperator.EQUAL:
            return None
        vars_found = sorted(
            str(s)
            for s in (
                converter.to_sympy(parsed.left).free_symbols
                | converter.to_sympy(parsed.right).free_symbols
            )
        )
        if len(vars_found) != 1:
            return None
        var_name = vars_found[0]
        state = BalanceScaleState(
            step_number=0,
            rule="equation.initial",
            operation_label="Initial balanced equation",
            left_expression=format_expression(parsed.left),
            right_expression=format_expression(parsed.right),
            left_items=_decompose_linear_side(parsed.left, var_name, converter),
            right_items=_decompose_linear_side(parsed.right, var_name, converter),
            tilt=0.0,
        )
        return EquationBalanceScene(
            equation=result_or_equation,
            variable=var_name,
            states=(state,),
        )

    result = result_or_equation
    if result.query.operation is not Operation.SOLVE or len(result.query.arguments) < 2:
        return None
    target = result.query.arguments[1]
    if not isinstance(target, Symbol):
        return None
    var_name = str(target.name)

    states: list[BalanceScaleState] = []
    # Collect initial equation if query carries one, plus all Relation(EQUAL) step outputs.
    if (
        isinstance(result.query.arguments[0], Relation)
        and result.query.arguments[0].operator is RelationOperator.EQUAL
    ):
        q_rel = result.query.arguments[0]
        states.append(
            BalanceScaleState(
                step_number=0,
                rule="equation.initial",
                operation_label="Initial balanced equation",
                left_expression=format_expression(q_rel.left),
                right_expression=format_expression(q_rel.right),
                left_items=_decompose_linear_side(q_rel.left, var_name, converter),
                right_items=_decompose_linear_side(q_rel.right, var_name, converter),
                tilt=0.0,
            )
        )

    for idx, step in enumerate(result.steps, start=1):
        if isinstance(step.after, Relation) and step.after.operator is RelationOperator.EQUAL:
            states.append(
                BalanceScaleState(
                    step_number=idx,
                    rule=step.rule,
                    operation_label=step.explanation,
                    left_expression=format_expression(step.after.left),
                    right_expression=format_expression(step.after.right),
                    left_items=_decompose_linear_side(step.after.left, var_name, converter),
                    right_items=_decompose_linear_side(step.after.right, var_name, converter),
                    tilt=0.0,
                )
            )
    if not states:
        return None
    return EquationBalanceScene(
        equation=result.query.source,
        variable=var_name,
        states=tuple(states),
    )


# ---------------------------------------------------------------------------
# Graph Transformation, Geometry Construction & Number Line Wrappers
# ---------------------------------------------------------------------------


def graph_transformation_scene(
    base_expression: str,
    viewport: Viewport | None = None,
    *,
    shift_x: float = 0.0,
    shift_y: float = 0.0,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    reflect_x: bool = False,
    reflect_y: bool = False,
    frames: int = 5,
) -> GraphTransformationScene:
    """Build a GraphTransformationScene reusing Part 15 transformation_keyframes."""
    vp = viewport or Viewport(x_min=-10.0, x_max=10.0, y_min=-10.0, y_max=10.0)
    kfs = transformation_keyframes(
        base_expression,
        vp,
        shift_x=shift_x,
        shift_y=shift_y,
        scale_x=scale_x,
        scale_y=scale_y,
        reflect_x=reflect_x,
        reflect_y=reflect_y,
        frames=frames,
    )
    return GraphTransformationScene(
        base_expression=base_expression,
        transformation=kfs[-1].transformation,
        keyframes=kfs,
        static_end_frame=kfs[-1].scene,
    )


def geometry_construction_scene(
    shape: Literal["triangle_sss", "rectangle", "regular_polygon", "circle"],
    *,
    sides: tuple[float, ...] = (),
    width: float = 4.0,
    height: float = 3.0,
    n: int = 5,
    side_length: float = 2.0,
    radius: float = 3.0,
) -> GeometryConstructionScene:
    """Wrap Part 18 deterministic geometry construction scenes into GeometryConstructionScene."""
    if shape == "triangle_sss":
        if len(sides) != 3:
            msg = "triangle_sss requires 3 side lengths in sides=(a, b, c)"
            raise ValueError(msg)
        gs = construct_triangle_sss_scene(sides[0], sides[1], sides[2])
    elif shape == "rectangle":
        gs = construct_rectangle_scene(width, height)
    elif shape == "regular_polygon":
        gs = construct_regular_polygon_scene(n, side_length)
    else:
        gs = construct_circle_scene(radius)
    if gs.geometry_scene is None:
        msg = f"constructor for {shape!r} did not attach a GeometryScene"
        raise RuntimeError(msg)
    return GeometryConstructionScene(
        shape=gs.geometry_scene.shape,
        graph_scene=gs,
        geometry_scene=gs.geometry_scene,
        construction=gs.geometry_scene.construction,
    )


def _parse_bound_number(text: str) -> float | None:
    low = text.strip().lower()
    if low in ("oo", "+oo", "infinity", "+infinity"):
        return None
    if low in ("-oo", "-infinity"):
        return None
    return float(Fraction(low)) if "/" in low else float(low)


def number_line_visual_scene(
    spec: str,
    viewport: Viewport | None = None,
    *,
    variable: str = "x",
) -> NumberLineScene:
    """Build a NumberLineScene for comparisons ('3/4 > 2/3'), intervals ('[1, 5)'), or inequalities."""
    match = _INTERVAL_RE.match(spec)
    if match:
        lo_br, lo_txt, hi_txt, hi_br = match.groups()
        start = _parse_bound_number(lo_txt)
        end = _parse_bound_number(hi_txt)
        start_closed = lo_br == "[" and start is not None
        end_closed = hi_br == "]" and end is not None
        markers: list[GraphMarker] = []
        if start is not None:
            markers.append(
                GraphMarker(
                    kind="closed_endpoint" if start_closed else "open_endpoint",
                    x=start,
                    y=0.0,
                    exactness="exact",
                )
            )
        if end is not None:
            markers.append(
                GraphMarker(
                    kind="closed_endpoint" if end_closed else "open_endpoint",
                    x=end,
                    y=0.0,
                    exactness="exact",
                )
            )
        return NumberLineScene(
            variable=variable,
            expression=spec.strip(),
            intervals=(
                NumberLineInterval(
                    start=start,
                    end=end,
                    start_closed=start_closed,
                    end_closed=end_closed,
                    label=spec.strip(),
                ),
            ),
            markers=tuple(markers),
        )

    parsed = parse_expression(spec)
    if isinstance(parsed, Relation):
        converter = SympyConverter()
        ls = converter.to_sympy(parsed.left)
        rs = converter.to_sympy(parsed.right)
        if not ls.free_symbols and not rs.free_symbols:
            lv = float(str(sp.N(ls)))
            rv = float(str(sp.N(rs)))
            lo_v, hi_v = min(lv, rv), max(lv, rv)
            strict = parsed.operator in (RelationOperator.LESS, RelationOperator.GREATER)
            return NumberLineScene(
                variable=variable,
                expression=spec.strip(),
                intervals=(
                    NumberLineInterval(
                        start=lo_v,
                        end=hi_v,
                        start_closed=not strict,
                        end_closed=not strict,
                        label=spec.strip(),
                    ),
                ),
                markers=(
                    GraphMarker(
                        kind="closed_endpoint", x=lv, y=0.0, exactness="exact", analysis_ref="left"
                    ),
                    GraphMarker(
                        kind="closed_endpoint", x=rv, y=0.0, exactness="exact", analysis_ref="right"
                    ),
                ),
            )

    vp = viewport or Viewport(x_min=-10.0, x_max=10.0, y_min=-2.0, y_max=2.0)
    scene = graph_number_line(spec, vp, variable=variable)
    if scene.number_line is None:
        msg = f"could not construct NumberLineScene for {spec!r}"
        raise ValueError(msg)
    return scene.number_line


# ---------------------------------------------------------------------------
# StepAnimation (1:1 Derived from SolutionSteps) & Result Integration
# ---------------------------------------------------------------------------


def build_step_animation(result: SolveResult) -> StepAnimation | None:
    """Derive a StepAnimation strictly 1:1 from SolutionSteps; returns None for unsupported/opaque results."""
    if not isinstance(result, ExactResult) or not result.steps:
        return None
    if all(step.rule in _UNSUPPORTED_ANIMATION_RULES for step in result.steps):
        return None

    total = len(result.steps)
    frames: list[StepKeyframe] = []
    for idx, step in enumerate(result.steps, start=1):
        t_val = 1.0 if total == 1 else (idx - 1) / (total - 1)
        after_str = format_expression(step.after)
        frames.append(
            StepKeyframe(
                step_number=idx,
                rule=step.rule,
                t=t_val,
                explanation=step.explanation,
                before_ascii=format_expression(step.before),
                after_ascii=after_str,
                static_end_state=StepFrameState(
                    label=f"Step {idx}: {step.rule}",
                    expression_ascii=after_str,
                    role="highlight",
                ),
                scene_ref=f"step-{idx}",
            )
        )
    return StepAnimation(
        source=result.query.source,
        keyframes=tuple(frames),
    )


def verify_step_animation_integrity(animation: StepAnimation, result: SolveResult) -> bool:
    """Verify every StepKeyframe maps 1:1 to a step_number and rule in result.steps with static frame."""
    if len(animation.keyframes) != len(result.steps):
        return False
    for idx, (kf, step) in enumerate(zip(animation.keyframes, result.steps, strict=True), start=1):
        if kf.step_number != idx or kf.rule != step.rule:
            return False
        if not kf.static_end_state.expression_ascii:
            return False
    return True


def _try_fraction_bar_for_query(result: ExactResult) -> FractionBarScene | None:
    if result.query.operation is not Operation.SIMPLIFY or len(result.query.arguments) != 1:
        return None
    expr = result.query.arguments[0]
    if not isinstance(expr, BinaryExpression):
        return None
    op_map = {
        BinaryOperator.ADD: "add",
        BinaryOperator.SUBTRACT: "subtract",
        BinaryOperator.MULTIPLY: "multiply",
        BinaryOperator.DIVIDE: "divide",
    }
    if expr.operator not in op_map:
        return None

    def _pure_frac(node: Expression) -> Fraction | None:
        if isinstance(node, Number):
            return node.value
        if (
            isinstance(node, BinaryExpression)
            and node.operator is BinaryOperator.DIVIDE
            and isinstance(node.left, Number)
            and isinstance(node.right, Number)
            and node.right.value != 0
        ):
            return node.left.value / node.right.value
        return None

    lf = _pure_frac(expr.left)
    rf = _pure_frac(expr.right)
    if lf is None or rf is None or lf.denominator > 24 or rf.denominator > 24:
        return None
    if expr.operator is BinaryOperator.DIVIDE and rf == 0:
        return None
    return fraction_bar_scene(
        lf,
        rf,
        operation=cast("Literal['add', 'subtract', 'multiply', 'divide']", op_map[expr.operator]),
    )


def scenes_for_result(result: SolveResult) -> tuple[VisualScene, ...]:
    """Build deterministic visual scenes for a SolveResult (called only when include_scenes=True)."""
    if not isinstance(result, ExactResult):
        return ()
    scenes: list[VisualScene] = []
    eq_scene = equation_balance_scene(result)
    if eq_scene is not None:
        scenes.append(eq_scene)
    frac_scene = _try_fraction_bar_for_query(result)
    if frac_scene is not None:
        scenes.append(frac_scene)
    if result.query.operation in (Operation.FACTOR, Operation.EXPAND) and result.query.arguments:
        try:
            a, b, c, _ = _extract_int_quadratic(result.query.arguments[0], "x")
            if abs(a) <= 4 and abs(b) <= 12 and abs(c) <= 24:
                mode_val: Literal["represent", "factor_rectangle"] = (
                    "factor_rectangle"
                    if result.query.operation is Operation.FACTOR and a > 0
                    else "represent"
                )
                scenes.append(
                    algebra_tiles_scene(result.query.arguments[0], mode=mode_val, variable="x")
                )
        except ValueError:
            pass
    anim = build_step_animation(result)
    if anim is not None:
        scenes.append(anim)
    return tuple(scenes)


# ---------------------------------------------------------------------------
# Deterministic Versioned JSON & Reference SVG Snapshots
# ---------------------------------------------------------------------------


def visual_scene_to_dict(scene: VisualScene) -> dict[str, object]:
    """Convert any VisualScene or NumberLineScene to plain JSON-serializable primitives."""
    from stepsolver.schemas import SCHEMA_VERSION, sanitize_json_value

    data = cast("dict[str, object]", sanitize_json_value(asdict(scene)))
    if isinstance(scene, NumberLineScene):
        data["scene_kind"] = "number_line"
        data["version"] = SCHEMA_VERSION
    data["schema_version"] = SCHEMA_VERSION
    return data


def visual_scene_json(scene: VisualScene) -> str:
    """Serialize any VisualScene deterministically to compact sorted JSON (allow_nan=False)."""
    return json.dumps(
        visual_scene_to_dict(scene), sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def _decode_viewport(raw: dict[str, object]) -> Viewport:
    return Viewport(
        x_min=float(cast("float", raw["x_min"])),
        x_max=float(cast("float", raw["x_max"])),
        y_min=float(cast("float", raw["y_min"])),
        y_max=float(cast("float", raw["y_max"])),
    )


def _decode_markers(items: list[dict[str, object]]) -> tuple[GraphMarker, ...]:
    return tuple(
        GraphMarker(
            kind=str(m["kind"]),
            x=float(cast("float", m["x"])),
            y=float(cast("float", m["y"])),
            exactness=str(m.get("exactness", "exact")),
            analysis_ref=cast("str | None", m.get("analysis_ref")),
        )
        for m in items
    )


def _decode_number_line(raw: dict[str, object]) -> NumberLineScene:
    intervals = tuple(
        NumberLineInterval(
            start=cast("float | None", it["start"]),
            end=cast("float | None", it["end"]),
            start_closed=bool(it["start_closed"]),
            end_closed=bool(it["end_closed"]),
            label=str(it["label"]),
        )
        for it in cast("list[dict[str, object]]", raw["intervals"])
    )
    return NumberLineScene(
        variable=str(raw["variable"]),
        expression=str(raw["expression"]),
        intervals=intervals,
        markers=_decode_markers(cast("list[dict[str, object]]", raw.get("markers", []))),
    )


def _decode_geometry_scene(raw: dict[str, object]) -> GeometryScene:
    return GeometryScene(
        shape=str(raw["shape"]),
        points=tuple(
            GeometryPoint(
                label=str(p["label"]),
                x=float(cast("float", p["x"])),
                y=float(cast("float", p["y"])),
            )
            for p in cast("list[dict[str, object]]", raw["points"])
        ),
        segments=tuple(
            GeometrySegment(
                start_label=str(s["start_label"]),
                end_label=str(s["end_label"]),
                p1=(float(cast("list[float]", s["p1"])[0]), float(cast("list[float]", s["p1"])[1])),
                p2=(float(cast("list[float]", s["p2"])[0]), float(cast("list[float]", s["p2"])[1])),
                length_label=cast("str | None", s.get("length_label")),
                dashed=bool(s.get("dashed", False)),
            )
            for s in cast("list[dict[str, object]]", raw["segments"])
        ),
        arcs=tuple(
            GeometryArc(
                center=(
                    float(cast("list[float]", a["center"])[0]),
                    float(cast("list[float]", a["center"])[1]),
                ),
                radius=float(cast("float", a["radius"])),
                start_angle_deg=float(cast("float", a["start_angle_deg"])),
                end_angle_deg=float(cast("float", a["end_angle_deg"])),
                label=cast("str | None", a.get("label")),
            )
            for a in cast("list[dict[str, object]]", raw.get("arcs", []))
        ),
        angle_marks=tuple(
            GeometryAngleMark(
                vertex_label=str(am["vertex_label"]),
                vertex=(
                    float(cast("list[float]", am["vertex"])[0]),
                    float(cast("list[float]", am["vertex"])[1]),
                ),
                arm1_deg=float(cast("float", am["arm1_deg"])),
                arm2_deg=float(cast("float", am["arm2_deg"])),
                is_right_angle=bool(am.get("is_right_angle", False)),
                label=cast("str | None", am.get("label")),
            )
            for am in cast("list[dict[str, object]]", raw.get("angle_marks", []))
        ),
        construction=tuple(
            ConstructionStep(
                step_index=int(cast("int", c["step_index"])),
                action=str(c["action"]),
                target=str(c["target"]),
                description=str(c["description"]),
            )
            for c in cast("list[dict[str, object]]", raw.get("construction", []))
        ),
    )


def _decode_graph_scene(raw: dict[str, object]) -> GraphScene:
    series = tuple(
        GraphSeries(
            expression=str(s["expression"]),
            style_key=int(cast("int", s["style_key"])),
            segments=tuple(
                tuple((float(pt[0]), float(pt[1])) for pt in seg)
                for seg in cast("list[list[list[float]]]", s["segments"])
            ),
            line_style=str(s.get("line_style", "solid")),
            kind=str(s.get("kind", "function")),
            parameter_range=(
                (
                    float(cast("list[float]", s["parameter_range"])[0]),
                    float(cast("list[float]", s["parameter_range"])[1]),
                )
                if s.get("parameter_range") is not None
                else None
            ),
        )
        for s in cast("list[dict[str, object]]", raw.get("series", []))
    )
    annotations = tuple(
        GraphAnnotation(
            kind=str(a["kind"]),
            x1=cast("float | None", a.get("x1")),
            y1=cast("float | None", a.get("y1")),
            x2=cast("float | None", a.get("x2")),
            y2=cast("float | None", a.get("y2")),
            label=cast("str | None", a.get("label")),
        )
        for a in cast("list[dict[str, object]]", raw.get("annotations", []))
    )
    raw_geom = cast("dict[str, object] | None", raw.get("geometry_scene"))
    return GraphScene(
        version=int(cast("int", raw.get("version", 1))),
        viewport=_decode_viewport(cast("dict[str, object]", raw["viewport"])),
        series=series,
        markers=_decode_markers(cast("list[dict[str, object]]", raw.get("markers", []))),
        annotations=annotations,
        scene_kind=str(raw.get("scene_kind", "function")),
        parameters=tuple(
            (str(p[0]), float(cast("float", p[1])))
            for p in cast("list[list[object]]", raw.get("parameters", []))
        ),
        geometry_scene=_decode_geometry_scene(raw_geom) if raw_geom is not None else None,
    )


def visual_scene_from_json(payload: str) -> VisualScene:
    """Reconstruct a VisualScene dataclass from deterministic JSON produced by visual_scene_json."""
    raw = cast("dict[str, object]", json.loads(payload))
    kind = str(raw["scene_kind"])
    if kind == "fraction_bar":
        bars = tuple(
            FractionBar(
                label=str(b["label"]),
                numerator=int(cast("int", b["numerator"])),
                denominator=int(cast("int", b["denominator"])),
                row_index=int(cast("int", b["row_index"])),
                unit_count=int(cast("int", b.get("unit_count", 1))),
                segments=tuple(
                    FractionSegment(
                        index=int(cast("int", s["index"])),
                        x=float(cast("float", s["x"])),
                        width=float(cast("float", s["width"])),
                        role=cast("SemanticRole", str(s["role"])),
                        label=str(s.get("label", "")),
                    )
                    for s in cast("list[dict[str, object]]", b["segments"])
                ),
            )
            for b in cast("list[dict[str, object]]", raw["bars"])
        )
        area_cells = tuple(
            FractionAreaCell(
                row=int(cast("int", c["row"])),
                col=int(cast("int", c["col"])),
                x=float(cast("float", c["x"])),
                y=float(cast("float", c["y"])),
                width=float(cast("float", c["width"])),
                height=float(cast("float", c["height"])),
                role=cast("SemanticRole", str(c["role"])),
            )
            for c in cast("list[dict[str, object]]", raw.get("area_cells", []))
        )
        nl_raw = cast("dict[str, object] | None", raw.get("number_line"))
        return FractionBarScene(
            version=int(cast("int", raw.get("version", 1))),
            operation=str(raw["operation"]),
            expression=str(raw["expression"]),
            result_fraction=str(raw["result_fraction"]),
            bars=bars,
            area_cells=area_cells,
            decimal_value=cast("float | None", raw.get("decimal_value")),
            number_line=_decode_number_line(nl_raw) if nl_raw is not None else None,
        )

    if kind == "algebra_tiles":
        return AlgebraTilesScene(
            version=int(cast("int", raw.get("version", 1))),
            mode=cast(
                "Literal['represent', 'factor_rectangle', 'complete_the_square']", str(raw["mode"])
            ),
            variable=str(raw.get("variable", "x")),
            expression=str(raw["expression"]),
            x2_count=int(cast("int", raw["x2_count"])),
            x_count=int(cast("int", raw["x_count"])),
            unit_count=int(cast("int", raw["unit_count"])),
            tiles=tuple(
                AlgebraTile(
                    tile_type=cast("Literal['x2', 'x', '1']", str(t["tile_type"])),
                    role=cast("SemanticRole", str(t["role"])),
                    x=float(cast("float", t["x"])),
                    y=float(cast("float", t["y"])),
                    width=float(cast("float", t["width"])),
                    height=float(cast("float", t["height"])),
                    orientation=cast(
                        "Literal['square', 'horizontal', 'vertical']",
                        str(t.get("orientation", "square")),
                    ),
                )
                for t in cast("list[dict[str, object]]", raw["tiles"])
            ),
            factor_width=cast("str | None", raw.get("factor_width")),
            factor_height=cast("str | None", raw.get("factor_height")),
            completed_square=cast("str | None", raw.get("completed_square")),
            added_zero_pairs=int(cast("int", raw.get("added_zero_pairs", 0))),
        )

    if kind == "equation_balance":
        return EquationBalanceScene(
            version=int(cast("int", raw.get("version", 1))),
            equation=str(raw["equation"]),
            variable=str(raw["variable"]),
            states=tuple(
                BalanceScaleState(
                    step_number=int(cast("int", st["step_number"])),
                    rule=str(st["rule"]),
                    operation_label=str(st["operation_label"]),
                    left_expression=str(st["left_expression"]),
                    right_expression=str(st["right_expression"]),
                    left_items=tuple(
                        BalanceItem(
                            label=str(it["label"]),
                            kind=cast(
                                "Literal['variable', 'constant', 'operation']", str(it["kind"])
                            ),
                            coefficient=str(it["coefficient"]),
                            role=cast("SemanticRole", str(it["role"])),
                        )
                        for it in cast("list[dict[str, object]]", st["left_items"])
                    ),
                    right_items=tuple(
                        BalanceItem(
                            label=str(it["label"]),
                            kind=cast(
                                "Literal['variable', 'constant', 'operation']", str(it["kind"])
                            ),
                            coefficient=str(it["coefficient"]),
                            role=cast("SemanticRole", str(it["role"])),
                        )
                        for it in cast("list[dict[str, object]]", st["right_items"])
                    ),
                    tilt=float(cast("float", st.get("tilt", 0.0))),
                )
                for st in cast("list[dict[str, object]]", raw["states"])
            ),
        )

    if kind == "graph_transformation":
        kfs = tuple(
            GraphKeyframe(
                index=int(cast("int", kf["index"])),
                t=float(cast("float", kf["t"])),
                parameters=tuple(
                    (str(p[0]), float(cast("float", p[1])))
                    for p in cast("list[list[object]]", kf["parameters"])
                ),
                scene=_decode_graph_scene(cast("dict[str, object]", kf["scene"])),
                transformation=str(kf["transformation"]),
            )
            for kf in cast("list[dict[str, object]]", raw["keyframes"])
        )
        return GraphTransformationScene(
            version=int(cast("int", raw.get("version", 1))),
            base_expression=str(raw["base_expression"]),
            transformation=str(raw["transformation"]),
            keyframes=kfs,
            static_end_frame=_decode_graph_scene(
                cast("dict[str, object]", raw["static_end_frame"])
            ),
        )

    if kind == "geometry_construction":
        geom_raw = cast("dict[str, object]", raw["geometry_scene"])
        geom_scene = _decode_geometry_scene(geom_raw)
        return GeometryConstructionScene(
            version=int(cast("int", raw.get("version", 1))),
            shape=str(raw["shape"]),
            graph_scene=_decode_graph_scene(cast("dict[str, object]", raw["graph_scene"])),
            geometry_scene=geom_scene,
            construction=geom_scene.construction,
        )

    if kind == "number_line":
        return _decode_number_line(raw)

    if kind == "step_animation":
        return StepAnimation(
            version=int(cast("int", raw.get("version", 1))),
            source=str(raw["source"]),
            keyframes=tuple(
                StepKeyframe(
                    step_number=int(cast("int", kf["step_number"])),
                    rule=str(kf["rule"]),
                    t=float(cast("float", kf["t"])),
                    explanation=str(kf["explanation"]),
                    before_ascii=str(kf["before_ascii"]),
                    after_ascii=str(kf["after_ascii"]),
                    static_end_state=StepFrameState(
                        label=str(cast("dict[str, object]", kf["static_end_state"])["label"]),
                        expression_ascii=str(
                            cast("dict[str, object]", kf["static_end_state"])["expression_ascii"]
                        ),
                        role=cast(
                            "SemanticRole",
                            str(
                                cast("dict[str, object]", kf["static_end_state"]).get(
                                    "role", "highlight"
                                )
                            ),
                        ),
                    ),
                    scene_ref=cast("str | None", kf.get("scene_ref")),
                )
                for kf in cast("list[dict[str, object]]", raw["keyframes"])
            ),
        )

    msg = f"unknown visual scene_kind {kind!r}"
    raise ValueError(msg)


def _role_fill_attrs(role: SemanticRole) -> str:
    if role == "positive":
        return 'fill="black" fill-opacity="0.35"'
    if role == "negative":
        return 'fill="black" fill-opacity="0.15" stroke-dasharray="3,2"'
    if role == "highlight":
        return 'fill="black" fill-opacity="0.65"'
    if role == "removed":
        return 'fill="none" stroke-dasharray="2,2"'
    return 'fill="none"'


def visual_scene_svg(scene: VisualScene, *, width: int = 480, height: int = 240) -> str:
    """Reference SVG snapshot exporter for every Part 25 visual learning scene type."""
    if isinstance(scene, GraphTransformationScene):
        return graph_scene_svg(scene.static_end_frame, width=width, height=height)
    if isinstance(scene, GeometryConstructionScene):
        return graph_scene_svg(scene.graph_scene, width=width, height=height)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
    ]
    if isinstance(scene, FractionBarScene):
        margin = 20.0
        bar_w = width - 2.0 * margin
        row_h = min(
            36.0, (height - 40.0) / max(1, len(scene.bars) + (1 if scene.area_cells else 0))
        )
        for bar in scene.bars:
            ry = margin + bar.row_index * (row_h + 12.0)
            max_u = max(1, bar.unit_count)
            for seg in bar.segments:
                sx = margin + (seg.x / max_u) * bar_w
                sw = (seg.width / max_u) * bar_w
                parts.append(
                    f'<rect x="{sx:.1f}" y="{ry:.1f}" width="{sw:.1f}" height="{row_h:.1f}" '
                    f'stroke="black" {_role_fill_attrs(seg.role)} data-role="{seg.role}"/>'
                )
            parts.append(
                f'<text x="{margin:.1f}" y="{max(12.0, ry - 2.0):.1f}" font-size="11">{escape(bar.label)}</text>'
            )
        if scene.area_cells:
            grid_size = min(100.0, height * 0.4)
            gx0 = width - margin - grid_size
            gy0 = margin
            for cell in scene.area_cells:
                parts.append(
                    f'<rect x="{gx0 + cell.x * grid_size:.1f}" y="{gy0 + cell.y * grid_size:.1f}" '
                    f'width="{cell.width * grid_size:.1f}" height="{cell.height * grid_size:.1f}" '
                    f'stroke="black" {_role_fill_attrs(cell.role)} data-role="{cell.role}"/>'
                )
    elif isinstance(scene, AlgebraTilesScene):
        max_x = max((t.x + t.width for t in scene.tiles), default=1.0)
        max_y = max((t.y + t.height for t in scene.tiles), default=1.0)
        scale = min((width - 40.0) / max(1.0, max_x), (height - 40.0) / max(1.0, max_y))
        for tile in scene.tiles:
            parts.append(
                f'<rect x="{20.0 + tile.x * scale:.1f}" y="{20.0 + tile.y * scale:.1f}" '
                f'width="{tile.width * scale:.1f}" height="{tile.height * scale:.1f}" '
                f'stroke="black" {_role_fill_attrs(tile.role)} data-tile="{tile.tile_type}" data-role="{tile.role}"/>'
            )
    elif isinstance(scene, EquationBalanceScene):
        step_h = (height - 20.0) / max(1, len(scene.states))
        mid_x = width * 0.5
        for idx, st in enumerate(scene.states):
            cy = 20.0 + idx * step_h + step_h * 0.55
            parts.append(
                f'<line x1="{mid_x - 140:.1f}" y1="{cy:.1f}" x2="{mid_x + 140:.1f}" y2="{cy:.1f}" stroke="black"/>'
            )
            parts.append(
                f'<text x="{mid_x - 130:.1f}" y="{cy - 6:.1f}" font-size="11">{escape(st.left_expression)}</text>'
            )
            parts.append(
                f'<text x="{mid_x + 30:.1f}" y="{cy - 6:.1f}" font-size="11">{escape(st.right_expression)}</text>'
            )
    elif isinstance(scene, NumberLineScene):
        cy = height * 0.5
        parts.append(
            f'<line x1="24" y1="{cy:.1f}" x2="{width - 24}" y2="{cy:.1f}" stroke="black"/>'
        )
        pts = [m.x for m in scene.markers]
        for iv in scene.intervals:
            if iv.start is not None:
                pts.append(iv.start)
            if iv.end is not None:
                pts.append(iv.end)
        lo = min(pts, default=-5.0) - 1.0
        hi = max(pts, default=5.0) + 1.0
        span = max(2.0, hi - lo)
        for m in scene.markers:
            mx = 24.0 + ((m.x - lo) / span) * (width - 48.0)
            fill = "black" if m.kind == "closed_endpoint" else "white"
            parts.append(
                f'<circle cx="{mx:.1f}" cy="{cy:.1f}" r="4" fill="{fill}" stroke="black"/>'
            )
    else:
        row_h = (height - 20.0) / max(1, len(scene.keyframes))
        for idx, kf in enumerate(scene.keyframes):
            ky = 20.0 + idx * row_h
            parts.append(
                f'<text x="16" y="{ky:.1f}" font-size="11" data-step="{kf.step_number}" data-rule="{escape(kf.rule)}">'
                f"{kf.step_number}. {escape(kf.static_end_state.expression_ascii)}</text>"
            )
    parts.append("</svg>")
    return "".join(parts)
