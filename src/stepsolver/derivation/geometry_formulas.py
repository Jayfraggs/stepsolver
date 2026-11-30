"""Formula-based plane & solid geometry, classification, unknown solving, and Part 05 unit handling."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import cast

import sympy as sp

from stepsolver.ast import (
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
)
from stepsolver.derivation.coord_geometry import (
    triangle_area_shoelace_steps,
)
from stepsolver.derivation.vectors import (
    ScalarInput,
    coerce_scalar,
    coerce_vector,
    vector_to_ast,
)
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
    Verification,
    VerificationMethod,
)
from stepsolver.sympy_conversion import SympyConverter

_ZERO = sp.Integer(0)
_ONE = sp.Integer(1)
_TWO = sp.Integer(2)
_THREE = sp.Integer(3)
_FOUR = sp.Integer(4)
_HALF = sp.Rational(1, 2)
_PI = sp.pi
_DEG_180 = sp.Integer(180)
_DEG_360 = sp.Integer(360)
_N_TWO = 2
_N_THREE = 3
_N_FOUR = 4

# Exact length factors relative to meters (aligned with Solver._unit_registry Part 05)
_LENGTH_FACTORS: dict[str, Fraction] = {
    "m": Fraction(1),
    "meter": Fraction(1),
    "metre": Fraction(1),
    "km": Fraction(1000),
    "cm": Fraction(1, 100),
    "mm": Fraction(1, 1000),
    "in": Fraction(127, 5000),
    "ft": Fraction(381, 1250),
    "yd": Fraction(1143, 1250),
    "mi": Fraction(201168, 125),
}

_CANONICAL_UNIT: dict[str, str] = {
    "m": "m",
    "meter": "m",
    "metre": "m",
    "km": "km",
    "cm": "cm",
    "mm": "mm",
    "in": "in",
    "ft": "ft",
    "yd": "yd",
    "mi": "mi",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class GeometryFormula:
    """Named geometry formula entry in the StepSolver Part 18 registry."""

    formula_id: str
    name: str
    category: str
    output_dimension: str
    variables: tuple[str, ...]
    equation: str
    notes: str


GEOMETRY_FORMULAS: tuple[GeometryFormula, ...] = (
    GeometryFormula(
        formula_id="triangle.perimeter",
        name="Triangle Perimeter",
        category="plane",
        output_dimension="length",
        variables=("a", "b", "c"),
        equation="P = a + b + c",
        notes="Sum of the three side lengths.",
    ),
    GeometryFormula(
        formula_id="triangle.area_base_height",
        name="Triangle Area (Base & Height)",
        category="plane",
        output_dimension="area",
        variables=("b", "h"),
        equation="A = (1/2) * b * h",
        notes="Valid for any triangle given base b and perpendicular altitude h.",
    ),
    GeometryFormula(
        formula_id="triangle.area_heron",
        name="Heron's Formula",
        category="plane",
        output_dimension="area",
        variables=("a", "b", "c"),
        equation="A = sqrt(s * (s - a) * (s - b) * (s - c)), s = (a + b + c) / 2",
        notes="Requires positive sides satisfying the triangle inequality.",
    ),
    GeometryFormula(
        formula_id="triangle.area_sas",
        name="Triangle Area (SAS)",
        category="plane",
        output_dimension="area",
        variables=("a", "b", "C"),
        equation="A = (1/2) * a * b * sin(C)",
        notes="C is the included angle between sides a and b.",
    ),
    GeometryFormula(
        formula_id="triangle.area_equilateral",
        name="Equilateral Triangle Area",
        category="plane",
        output_dimension="area",
        variables=("s",),
        equation="A = (sqrt(3) / 4) * s^2",
        notes="Exact area for side length s.",
    ),
    GeometryFormula(
        formula_id="triangle.pythagoras",
        name="Pythagorean Theorem",
        category="triangle",
        output_dimension="length",
        variables=("a", "b", "c"),
        equation="a^2 + b^2 = c^2",
        notes="Relates legs a, b and hypotenuse c of a right triangle.",
    ),
    GeometryFormula(
        formula_id="rectangle.area",
        name="Rectangle Area",
        category="plane",
        output_dimension="area",
        variables=("w", "h"),
        equation="A = w * h",
        notes="Product of width w and height h.",
    ),
    GeometryFormula(
        formula_id="rectangle.perimeter",
        name="Rectangle Perimeter",
        category="plane",
        output_dimension="length",
        variables=("w", "h"),
        equation="P = 2 * (w + h)",
        notes="Twice the sum of width and height.",
    ),
    GeometryFormula(
        formula_id="square.area",
        name="Square Area",
        category="plane",
        output_dimension="area",
        variables=("s",),
        equation="A = s^2",
        notes="Square of side length s.",
    ),
    GeometryFormula(
        formula_id="parallelogram.area",
        name="Parallelogram Area",
        category="plane",
        output_dimension="area",
        variables=("b", "h"),
        equation="A = b * h",
        notes="Base b times perpendicular height h.",
    ),
    GeometryFormula(
        formula_id="rhombus.area_diagonals",
        name="Rhombus / Kite Area",
        category="plane",
        output_dimension="area",
        variables=("d1", "d2"),
        equation="A = (1/2) * d1 * d2",
        notes="Half the product of perpendicular diagonals d1 and d2.",
    ),
    GeometryFormula(
        formula_id="trapezoid.area",
        name="Trapezoid Area",
        category="plane",
        output_dimension="area",
        variables=("b1", "b2", "h"),
        equation="A = ((b1 + b2) / 2) * h",
        notes="Average of parallel bases b1, b2 multiplied by height h.",
    ),
    GeometryFormula(
        formula_id="polygon.regular_area",
        name="Regular n-gon Area",
        category="plane",
        output_dimension="area",
        variables=("n", "s"),
        equation="A = (n * s^2) / (4 * tan(pi / n))",
        notes="Exact area for n >= 3 sides of equal length s.",
    ),
    GeometryFormula(
        formula_id="circle.circumference",
        name="Circle Circumference",
        category="circle",
        output_dimension="length",
        variables=("r",),
        equation="C = 2 * pi * r",
        notes="Perimeter of a circle of radius r.",
    ),
    GeometryFormula(
        formula_id="circle.area",
        name="Circle Area",
        category="circle",
        output_dimension="area",
        variables=("r",),
        equation="A = pi * r^2",
        notes="Area of a disk of radius r.",
    ),
    GeometryFormula(
        formula_id="circle.arc_length",
        name="Circular Arc Length",
        category="circle",
        output_dimension="length",
        variables=("r", "theta"),
        equation="s = r * theta",
        notes="Theta in radians (or theta_deg * pi / 180).",
    ),
    GeometryFormula(
        formula_id="circle.sector_area",
        name="Circular Sector Area",
        category="circle",
        output_dimension="area",
        variables=("r", "theta"),
        equation="A = (1/2) * r^2 * theta",
        notes="Theta in radians.",
    ),
    GeometryFormula(
        formula_id="circle.chord_length",
        name="Circle Chord Length",
        category="circle",
        output_dimension="length",
        variables=("r", "theta"),
        equation="c = 2 * r * sin(theta / 2)",
        notes="Chord subtending central angle theta.",
    ),
    GeometryFormula(
        formula_id="circle.segment_area",
        name="Circular Segment Area",
        category="circle",
        output_dimension="area",
        variables=("r", "theta"),
        equation="A = (1/2) * r^2 * (theta - sin(theta))",
        notes="Region between chord and arc.",
    ),
    GeometryFormula(
        formula_id="prism.volume",
        name="Rectangular Prism Volume",
        category="solid",
        output_dimension="volume",
        variables=("l", "w", "h"),
        equation="V = l * w * h",
        notes="Length times width times height.",
    ),
    GeometryFormula(
        formula_id="prism.surface_area",
        name="Rectangular Prism Surface Area",
        category="solid",
        output_dimension="area",
        variables=("l", "w", "h"),
        equation="SA = 2 * (l*w + l*h + w*h)",
        notes="Sum of six rectangular faces.",
    ),
    GeometryFormula(
        formula_id="cylinder.volume",
        name="Right Circular Cylinder Volume",
        category="solid",
        output_dimension="volume",
        variables=("r", "h"),
        equation="V = pi * r^2 * h",
        notes="Circular base area times height h.",
    ),
    GeometryFormula(
        formula_id="cylinder.surface_area",
        name="Right Circular Cylinder Surface Area",
        category="solid",
        output_dimension="area",
        variables=("r", "h"),
        equation="SA = 2 * pi * r * h + 2 * pi * r^2",
        notes="Lateral area plus two circular bases.",
    ),
    GeometryFormula(
        formula_id="cone.volume",
        name="Right Circular Cone Volume",
        category="solid",
        output_dimension="volume",
        variables=("r", "h"),
        equation="V = (1/3) * pi * r^2 * h",
        notes="One-third cylinder volume.",
    ),
    GeometryFormula(
        formula_id="cone.surface_area",
        name="Right Circular Cone Surface Area",
        category="solid",
        output_dimension="area",
        variables=("r", "h"),
        equation="SA = pi * r^2 + pi * r * sqrt(r^2 + h^2)",
        notes="Base area plus lateral slant area pi*r*l.",
    ),
    GeometryFormula(
        formula_id="pyramid.volume",
        name="Pyramid Volume",
        category="solid",
        output_dimension="volume",
        variables=("B", "h"),
        equation="V = (1/3) * B * h",
        notes="One-third base area B times height h.",
    ),
    GeometryFormula(
        formula_id="sphere.volume",
        name="Sphere Volume",
        category="solid",
        output_dimension="volume",
        variables=("r",),
        equation="V = (4/3) * pi * r^3",
        notes="Volume of a sphere of radius r.",
    ),
    GeometryFormula(
        formula_id="sphere.surface_area",
        name="Sphere Surface Area",
        category="solid",
        output_dimension="area",
        variables=("r",),
        equation="SA = 4 * pi * r^2",
        notes="Surface area of a sphere of radius r.",
    ),
)

_FORMULA_BY_ID: dict[str, GeometryFormula] = {f.formula_id: f for f in GEOMETRY_FORMULAS}


def list_geometry_formulas() -> tuple[GeometryFormula, ...]:
    """Return all registered geometry formulas."""
    return GEOMETRY_FORMULAS


def get_geometry_formula(formula_id: str) -> GeometryFormula | None:
    """Lookup one named geometry formula by ID."""
    return _FORMULA_BY_ID.get(formula_id)


def _is_zero(value: sp.Basic) -> bool:
    return sp.simplify(value) == _ZERO


def _step(
    *,
    rule: str,
    before: Expression,
    after: Expression,
    explanation: str,
    method: VerificationMethod,
    detail: str,
    notes: tuple[StepNote, ...] = (),
) -> SolutionStep:
    return SolutionStep(
        rule=rule,
        before=before,
        after=after,
        explanation=explanation,
        verification=Verification(method=method, detail=detail),
        notes=notes,
    )


def _dummy_query(source: str, *args: Expression) -> Query:
    return Query(operation=Operation.SIMPLIFY, arguments=args, source=source)


def _mapping(pairs: Sequence[tuple[str, MathValue]]) -> MappingValue:
    return MappingValue(
        entries=tuple(MappingEntry(key=Symbol(name=Identifier(k)), value=v) for k, v in pairs)
    )


def _scalar_val(expr: sp.Basic, converter: SympyConverter) -> ScalarValue:
    return ScalarValue(expression=converter.from_sympy(sp.simplify(expr)))


def _safe_float(expr: sp.Basic) -> float | None:
    try:
        return float(str(sp.N(expr, 15)))
    except (TypeError, ValueError):
        return None


def _unit_label(unit: str, power: int) -> str:
    if power == 1 or not unit:
        return unit
    return f"{unit}^{power}"


QuantityInput = ScalarInput | tuple[ScalarInput, str]


def _parse_quantity(
    raw: QuantityInput,
    converter: SympyConverter,
) -> tuple[sp.Basic, str | None]:
    """Extract (numeric SymPy value, optional length unit) from scalar, (val, unit), or '5 cm'."""
    if isinstance(raw, tuple):
        val = coerce_scalar(raw[0], converter)
        unit_key = raw[1].strip()
        if unit_key not in _LENGTH_FACTORS:
            msg = f"unsupported_unit:{unit_key}"
            raise ValueError(msg)
        return val, _CANONICAL_UNIT[unit_key]
    if isinstance(raw, str) and " " in raw.strip():
        parts = raw.strip().rsplit(None, 1)
        if len(parts) == _N_TWO and parts[1] in _LENGTH_FACTORS:
            return coerce_scalar(parts[0], converter), _CANONICAL_UNIT[parts[1]]
    return coerce_scalar(raw, converter), None


def _normalize_lengths(
    items: Sequence[tuple[str, QuantityInput]],
    converter: SympyConverter,
    target_unit: str | None = None,
) -> tuple[dict[str, sp.Basic], str] | UnsolvedResult:
    """Convert heterogeneous length quantities consistently into one target unit."""
    parsed: list[tuple[str, sp.Basic, str | None]] = []
    chosen_unit: str | None = target_unit
    if chosen_unit is not None and chosen_unit not in _LENGTH_FACTORS:
        return UnsolvedResult(
            query=_dummy_query("geometry_units"),
            reason=f"Unsupported length unit {chosen_unit!r}.",
            reason_code="incompatible_unit",
            steps=(),
        )
    if chosen_unit is not None:
        chosen_unit = _CANONICAL_UNIT[chosen_unit]

    for name, raw in items:
        try:
            val, unit = _parse_quantity(raw, converter)
        except ValueError as error:
            return UnsolvedResult(
                query=_dummy_query("geometry_units"),
                reason=str(error),
                reason_code="incompatible_unit",
                steps=(),
            )
        if chosen_unit is None and unit is not None:
            chosen_unit = unit
        parsed.append((name, val, unit))

    final_unit = chosen_unit or "m"
    target_factor = _LENGTH_FACTORS[final_unit]
    normalized: dict[str, sp.Basic] = {}
    for name, val, unit in parsed:
        src_factor = _LENGTH_FACTORS[unit] if unit is not None else target_factor
        ratio = src_factor / target_factor
        scaled = sp.simplify(val * sp.Rational(ratio.numerator, ratio.denominator))
        num_check = _safe_float(scaled)
        if num_check is not None and num_check <= 0:
            return UnsolvedResult(
                query=_dummy_query("geometry_positive_length"),
                reason=f"Geometric length '{name}' must be positive, got {scaled}.",
                reason_code="non_positive_dimension",
                steps=(),
            )
        normalized[name] = scaled
    return normalized, final_unit


def _formula_steps(
    formula_id: str,
    substitutions: Mapping[str, sp.Basic],
    result_expr: sp.Basic,
    unit_out: str,
    converter: SympyConverter,
) -> tuple[SolutionStep, ...]:
    """Emit standard 3-step classroom sequence: Formula -> Substitution -> Evaluation."""
    formula = _FORMULA_BY_ID[formula_id]
    formula_ast = parse_expression(formula.equation.split(",", 1)[0].strip())
    rhs_str = formula.equation.split(",", 1)[0].split("=", 1)[1].strip()
    rhs_ast = parse_expression(rhs_str)
    subs_sym: dict[sp.Basic, sp.Basic] = {
        sp.Symbol(k, real=True): v for k, v in substitutions.items()
    }
    sub_ast = converter.from_sympy(converter.to_sympy(rhs_ast).xreplace(subs_sym))
    res_ast = converter.from_sympy(sp.simplify(result_expr))
    dec = _safe_float(result_expr)
    dec_note: tuple[StepNote, ...] = (
        (
            StepNote(
                label=f"Decimal approximation ({unit_out})" if unit_out else "Decimal approximation",
                expression=converter.from_sympy(sp.Float(dec, 10)),
            ),
        )
        if dec is not None
        else ()
    )
    return (
        _step(
            rule=f"geometry.formula.{formula_id}",
            before=formula_ast,
            after=formula_ast,
            explanation=f"Recall {formula.name}: {formula.equation} ({formula.notes})",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Formula ID {formula.formula_id} with output unit '{unit_out}'.",
        ),
        _step(
            rule="geometry.substitute_givens",
            before=rhs_ast,
            after=sub_ast,
            explanation="Substitute the given values into the formula variables.",
            method=VerificationMethod.SUBSTITUTION,
            detail=f"Substituted variables {tuple(substitutions.keys())}.",
        ),
        _step(
            rule="geometry.evaluate_exact",
            before=sub_ast,
            after=res_ast,
            explanation="Evaluate the exact symbolic/rational expression and provide decimal check.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Exact value is {sp.simplify(result_expr)} {unit_out}".strip(),
            notes=dec_note,
        ),
    )


def _triangle_ineq_valid(a: sp.Basic, b: sp.Basic, c: sp.Basic) -> bool:
    vals = (_safe_float(a), _safe_float(b), _safe_float(c))
    if all(v is not None for v in vals):
        fa, fb, fc = vals
        assert fa is not None
        assert fb is not None
        assert fc is not None
        return fa > 0 and fb > 0 and fc > 0 and fa + fb > fc and fa + fc > fb and fb + fc > fa
    return True


def _dist_sq_2d(p: Sequence[sp.Basic], q: Sequence[sp.Basic]) -> sp.Basic:
    return sp.simplify((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)


def classify_shape_steps(
    shape_family: str,
    *,
    sides: Sequence[ScalarInput] | None = None,
    angles_deg: Sequence[ScalarInput] | None = None,
    vertices: Sequence[Sequence[ScalarInput]] | None = None,
) -> SolveResult:
    """Classify a triangle (by sides/angles) or quadrilateral (from vertices or typed sides/angles)."""
    converter = SympyConverter()
    family = shape_family.lower().strip()
    query = _dummy_query("classify_shape")

    if family == "triangle":
        side_class: str | None = None
        angle_class: str | None = None
        reasons: list[str] = []
        if sides is not None:
            if len(sides) != _N_THREE:
                return UnsolvedResult(
                    query=query,
                    reason="Triangle classification requires 3 side lengths.",
                    reason_code="invalid_arity",
                    steps=(),
                )
            sa, sb, sc = (coerce_scalar(s, converter) for s in sides)
            if not _triangle_ineq_valid(sa, sb, sc):
                return UnsolvedResult(
                    query=query,
                    reason="Side lengths violate positivity or the triangle inequality.",
                    reason_code="invalid_triangle",
                    steps=(),
                )
            eq_ab, eq_bc, eq_ac = _is_zero(sa - sb), _is_zero(sb - sc), _is_zero(sa - sc)
            if eq_ab and eq_bc:
                side_class = "equilateral"
                reasons.append("all three sides are equal")
            elif eq_ab or eq_bc or eq_ac:
                side_class = "isosceles"
                reasons.append("exactly two sides are equal")
            else:
                side_class = "scalene"
                reasons.append("all three sides have distinct lengths")

            fa, fb, fc = _safe_float(sa), _safe_float(sb), _safe_float(sc)
            if angles_deg is None and fa is not None and fb is not None and fc is not None:
                ordered = sorted((sa, sb, sc), key=lambda v: float(str(sp.N(v))))
                diff_sq = sp.simplify(ordered[0] ** 2 + ordered[1] ** 2 - ordered[2] ** 2)
                if _is_zero(diff_sq):
                    angle_class = "right"
                    reasons.append("longest^2 equals sum of squares of other two sides")
                elif float(str(sp.N(diff_sq))) > 0:
                    angle_class = "acute"
                    reasons.append("sum of squares of shorter sides exceeds longest^2")
                else:
                    angle_class = "obtuse"
                    reasons.append("longest^2 exceeds sum of squares of shorter sides")

        if angles_deg is not None:
            if len(angles_deg) != _N_THREE:
                return UnsolvedResult(
                    query=query,
                    reason="Triangle angle classification requires 3 angles.",
                    reason_code="invalid_arity",
                    steps=(),
                )
            angs = [coerce_scalar(a, converter) for a in angles_deg]
            ang_sum = sp.simplify(angs[0] + angs[1] + angs[2])
            if not _is_zero(ang_sum - _DEG_180) or any(
                (_safe_float(a) or 0.0) <= 0 for a in angs
            ):
                return UnsolvedResult(
                    query=query,
                    reason="Triangle interior angles must be positive and sum to 180 degrees.",
                    reason_code="invalid_angle_sum",
                    steps=(),
                )
            max_ang = max(_safe_float(a) or 0.0 for a in angs)
            if any(_is_zero(a - sp.Integer(90)) for a in angs):
                angle_class = "right"
                reasons.append("one interior angle equals 90 degrees")
            elif max_ang > 90.0:
                angle_class = "obtuse"
                reasons.append("one interior angle exceeds 90 degrees")
            else:
                angle_class = "acute"
                reasons.append("all interior angles are strictly less than 90 degrees")

        label = "_".join(part for part in (side_class, angle_class, "triangle") if part is not None)
        step = _step(
            rule="geometry.classify_triangle",
            before=FunctionCall(name=Identifier("classify"), arguments=(Symbol(name=Identifier("triangle")),)),
            after=Symbol(name=Identifier(label)),
            explanation=f"Classify as {label} because " + "; ".join(reasons) + ".",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"side_class={side_class}, angle_class={angle_class}.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("classification", ScalarValue(expression=Symbol(name=Identifier(label)))),
                    (
                        "side_class",
                        ScalarValue(expression=Symbol(name=Identifier(side_class or "unknown"))),
                    ),
                    (
                        "angle_class",
                        ScalarValue(expression=Symbol(name=Identifier(angle_class or "unknown"))),
                    ),
                ]
            ),
            steps=(step,),
        )

    if family == "quadrilateral":
        if vertices is not None:
            if len(vertices) != _N_FOUR:
                return UnsolvedResult(
                    query=query,
                    reason="Quadrilateral vertex classification requires 4 ordered vertices.",
                    reason_code="invalid_arity",
                    steps=(),
                )
            pts = [coerce_vector(v, converter) for v in vertices]
            if any(len(p) != _N_TWO for p in pts):
                return UnsolvedResult(
                    query=query,
                    reason="Quadrilateral vertices must be 2D.",
                    reason_code="dimension_mismatch",
                    steps=(),
                )
            vecs = [
                (sp.simplify(pts[(i + 1) % 4][0] - pts[i][0]), sp.simplify(pts[(i + 1) % 4][1] - pts[i][1]))
                for i in range(4)
            ]
            lengths_sq = [sp.simplify(vx * vx + vy * vy) for vx, vy in vecs]
            if any(_is_zero(lsq) for lsq in lengths_sq):
                return UnsolvedResult(
                    query=query,
                    reason="Degenerate quadrilateral has zero-length side.",
                    reason_code="degenerate_polygon",
                    steps=(),
                )
            # Check opposite sides parallel: cross(v0, v2) == 0, cross(v1, v3) == 0
            p02 = _is_zero(vecs[0][0] * vecs[2][1] - vecs[0][1] * vecs[2][0])
            p13 = _is_zero(vecs[1][0] * vecs[3][1] - vecs[1][1] * vecs[3][0])
            all_eq_sides = all(_is_zero(lsq - lengths_sq[0]) for lsq in lengths_sq[1:])
            right_01 = _is_zero(vecs[0][0] * vecs[1][0] + vecs[0][1] * vecs[1][1])
            adj_01 = _is_zero(lengths_sq[0] - lengths_sq[1])
            adj_23 = _is_zero(lengths_sq[2] - lengths_sq[3])
            adj_12 = _is_zero(lengths_sq[1] - lengths_sq[2])
            adj_30 = _is_zero(lengths_sq[3] - lengths_sq[0])

            if p02 and p13:
                if all_eq_sides and right_01:
                    qtype, reason = "square", "opposite sides are parallel, all 4 sides equal, and interior angles are 90 degrees"
                elif right_01:
                    qtype, reason = "rectangle", "opposite sides are parallel with right angles at vertices"
                elif all_eq_sides:
                    qtype, reason = "rhombus", "opposite sides are parallel and all 4 sides have equal length"
                else:
                    qtype, reason = "parallelogram", "both pairs of opposite sides are parallel"
            elif p02 or p13:
                iso_legs = (
                    _is_zero(lengths_sq[1] - lengths_sq[3])
                    if p02
                    else _is_zero(lengths_sq[0] - lengths_sq[2])
                )
                if iso_legs:
                    qtype, reason = "isosceles_trapezoid", "exactly one pair of opposite sides is parallel and non-parallel legs have equal length"
                else:
                    qtype, reason = "trapezoid", "exactly one pair of opposite sides is parallel"
            elif (adj_01 and adj_23) or (adj_12 and adj_30):
                qtype, reason = "kite", "two disjoint pairs of adjacent sides have equal length"
            else:
                qtype, reason = "general_quadrilateral", "four vertices form a quadrilateral without parallel or equal-adjacent symmetry"

            step = _step(
                rule="geometry.classify_quadrilateral",
                before=SequenceExpression(items=tuple(vector_to_ast(p, converter) for p in pts)),
                after=Symbol(name=Identifier(qtype)),
                explanation=f"Classify as {qtype} because {reason}.",
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail=f"Side squared lengths: {lengths_sq}.",
            )
            return ExactResult(
                query=query,
                value=_mapping([("classification", ScalarValue(expression=Symbol(name=Identifier(qtype))))]),
                steps=(step,),
            )

    return UnsolvedResult(
        query=query,
        reason=f"Unsupported shape classification input for {shape_family!r}.",
        reason_code="unsupported_shape",
        steps=(),
    )


def plane_figure_steps(
    shape: str,
    *,
    a: QuantityInput | None = None,
    b: QuantityInput | None = None,
    c: QuantityInput | None = None,
    b1: QuantityInput | None = None,
    b2: QuantityInput | None = None,
    base: QuantityInput | None = None,
    height: QuantityInput | None = None,
    width: QuantityInput | None = None,
    side: QuantityInput | None = None,
    d1: QuantityInput | None = None,
    d2: QuantityInput | None = None,
    angle_deg: ScalarInput | None = None,
    n_sides: int | None = None,
    vertices: Sequence[Sequence[ScalarInput]] | None = None,
    unit: str | None = None,
) -> SolveResult:
    """Compute exact & decimal perimeter and area for plane polygons and triangles."""
    converter = SympyConverter()
    kind = shape.lower().strip()
    query = _dummy_query(f"plane_figure:{kind}")

    if kind == "polygon":
        if vertices is None or len(vertices) < _N_THREE:
            return UnsolvedResult(
                query=query,
                reason="Polygon area/perimeter requires at least 3 2D vertices.",
                reason_code="invalid_arity",
                steps=(),
            )
        pts = [coerce_vector(pt, converter) for pt in vertices]
        if any(len(p) != _N_TWO for p in pts):
            return UnsolvedResult(
                query=query,
                reason="Polygon vertices must be 2D.",
                reason_code="dimension_mismatch",
                steps=(),
            )
        area_res = triangle_area_shoelace_steps(vertices)
        assert isinstance(area_res, ExactResult)
        area_expr = converter.to_sympy(cast("ScalarValue", area_res.value).expression)
        perim_expr: sp.Basic = _ZERO
        for idx in range(len(pts)):
            nxt = (idx + 1) % len(pts)
            perim_expr = perim_expr + sp.sqrt(_dist_sq_2d(pts[idx], pts[nxt]))
        perim_expr = sp.simplify(perim_expr)
        u_str = unit or "m"
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("area", _scalar_val(area_expr, converter)),
                    ("perimeter", _scalar_val(perim_expr, converter)),
                    ("unit", ScalarValue(expression=Symbol(name=Identifier(u_str)))),
                ]
            ),
            steps=area_res.steps,
        )

    if kind == "regular_polygon":
        if n_sides is None or isinstance(n_sides, bool) or n_sides < _N_THREE or side is None:
            return UnsolvedResult(
                query=query,
                reason="Regular polygon requires n_sides >= 3 and positive side length.",
                reason_code="invalid_arity",
                steps=(),
            )
        normed = _normalize_lengths([("s", side)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        s_val = vals["s"]
        n_val = sp.Integer(n_sides)
        perim = sp.simplify(n_val * s_val)
        area = sp.simplify((n_val * s_val**2) / (_FOUR * sp.tan(_PI / n_val)))
        steps = _formula_steps(
            "polygon.regular_area",
            {"n": n_val, "s": s_val},
            area,
            _unit_label(u_str, 2),
            converter,
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("area", _scalar_val(area, converter)),
                    ("perimeter", _scalar_val(perim, converter)),
                    ("area_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 2))))),
                ]
            ),
            steps=steps,
        )

    if kind == "triangle":
        if a is not None and b is not None and c is not None:
            normed = _normalize_lengths([("a", a), ("b", b), ("c", c)], converter, target_unit=unit)
            if isinstance(normed, UnsolvedResult):
                return normed
            vals, u_str = normed
            va, vb, vc = vals["a"], vals["b"], vals["c"]
            if not _triangle_ineq_valid(va, vb, vc):
                return UnsolvedResult(
                    query=query,
                    reason="Triangle side lengths violate the triangle inequality.",
                    reason_code="invalid_triangle",
                    steps=(),
                )
            perim = sp.simplify(va + vb + vc)
            s_half = sp.simplify(perim / _TWO)
            area = sp.simplify(sp.sqrt(s_half * (s_half - va) * (s_half - vb) * (s_half - vc)))
            steps = _formula_steps(
                "triangle.area_heron",
                {"a": va, "b": vb, "c": vc},
                area,
                _unit_label(u_str, 2),
                converter,
            )
            return ExactResult(
                query=query,
                value=_mapping(
                    [
                        ("area", _scalar_val(area, converter)),
                        ("perimeter", _scalar_val(perim, converter)),
                        ("area_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 2))))),
                    ]
                ),
                steps=steps,
            )
        if a is not None and b is not None and angle_deg is not None:
            normed = _normalize_lengths([("a", a), ("b", b)], converter, target_unit=unit)
            if isinstance(normed, UnsolvedResult):
                return normed
            vals, u_str = normed
            va, vb = vals["a"], vals["b"]
            ang_d = coerce_scalar(angle_deg, converter)
            ang_f = _safe_float(ang_d)
            if ang_f is not None and not (0.0 < ang_f < 180.0):
                return UnsolvedResult(
                    query=query,
                    reason="Included angle C must satisfy 0 < C < 180 degrees.",
                    reason_code="invalid_angle_sum",
                    steps=(),
                )
            c_rad = sp.simplify(ang_d * _PI / _DEG_180)
            area = sp.simplify(_HALF * va * vb * sp.sin(c_rad))
            steps = _formula_steps(
                "triangle.area_sas",
                {"a": va, "b": vb, "C": c_rad},
                area,
                _unit_label(u_str, 2),
                converter,
            )
            return ExactResult(
                query=query,
                value=_mapping([("area", _scalar_val(area, converter))]),
                steps=steps,
            )
        if base is not None and height is not None:
            normed = _normalize_lengths([("b", base), ("h", height)], converter, target_unit=unit)
            if isinstance(normed, UnsolvedResult):
                return normed
            vals, u_str = normed
            vb, vh = vals["b"], vals["h"]
            area = sp.simplify(_HALF * vb * vh)
            steps = _formula_steps(
                "triangle.area_base_height",
                {"b": vb, "h": vh},
                area,
                _unit_label(u_str, 2),
                converter,
            )
            return ExactResult(
                query=query,
                value=_mapping([("area", _scalar_val(area, converter))]),
                steps=steps,
            )
        if side is not None:
            normed = _normalize_lengths([("s", side)], converter, target_unit=unit)
            if isinstance(normed, UnsolvedResult):
                return normed
            vals, u_str = normed
            vs = vals["s"]
            area = sp.simplify(sp.sqrt(_THREE) / _FOUR * vs**2)
            perim = sp.simplify(_THREE * vs)
            steps = _formula_steps(
                "triangle.area_equilateral",
                {"s": vs},
                area,
                _unit_label(u_str, 2),
                converter,
            )
            return ExactResult(
                query=query,
                value=_mapping(
                    [
                        ("area", _scalar_val(area, converter)),
                        ("perimeter", _scalar_val(perim, converter)),
                    ]
                ),
                steps=steps,
            )

    if kind == "rectangle" and width is not None and height is not None:
        normed = _normalize_lengths([("w", width), ("h", height)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vw, vh = vals["w"], vals["h"]
        area = sp.simplify(vw * vh)
        perim = sp.simplify(_TWO * (vw + vh))
        steps = _formula_steps(
            "rectangle.area",
            {"w": vw, "h": vh},
            area,
            _unit_label(u_str, 2),
            converter,
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("area", _scalar_val(area, converter)),
                    ("perimeter", _scalar_val(perim, converter)),
                    ("area_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 2))))),
                ]
            ),
            steps=steps,
        )

    if kind == "square" and side is not None:
        normed = _normalize_lengths([("s", side)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vs = vals["s"]
        area = sp.simplify(vs**2)
        perim = sp.simplify(_FOUR * vs)
        steps = _formula_steps(
            "square.area",
            {"s": vs},
            area,
            _unit_label(u_str, 2),
            converter,
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("area", _scalar_val(area, converter)),
                    ("perimeter", _scalar_val(perim, converter)),
                ]
            ),
            steps=steps,
        )

    if kind == "parallelogram" and base is not None and height is not None:
        items_p: list[tuple[str, QuantityInput]] = [("b", base), ("h", height)]
        if side is not None:
            items_p.append(("s", side))
        normed = _normalize_lengths(items_p, converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vb, vh = vals["b"], vals["h"]
        area = sp.simplify(vb * vh)
        pairs: list[tuple[str, MathValue]] = [("area", _scalar_val(area, converter))]
        if "s" in vals:
            pairs.append(("perimeter", _scalar_val(_TWO * (vb + vals["s"]), converter)))
        steps = _formula_steps(
            "parallelogram.area",
            {"b": vb, "h": vh},
            area,
            _unit_label(u_str, 2),
            converter,
        )
        return ExactResult(query=query, value=_mapping(pairs), steps=steps)

    if kind in {"rhombus", "kite"} and d1 is not None and d2 is not None:
        normed = _normalize_lengths([("d1", d1), ("d2", d2)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vd1, vd2 = vals["d1"], vals["d2"]
        area = sp.simplify(_HALF * vd1 * vd2)
        pairs = [("area", _scalar_val(area, converter))]
        if kind == "rhombus":
            side_len = sp.simplify(sp.sqrt((vd1 / _TWO) ** 2 + (vd2 / _TWO) ** 2))
            pairs.append(("perimeter", _scalar_val(_FOUR * side_len, converter)))
        steps = _formula_steps(
            "rhombus.area_diagonals",
            {"d1": vd1, "d2": vd2},
            area,
            _unit_label(u_str, 2),
            converter,
        )
        return ExactResult(query=query, value=_mapping(pairs), steps=steps)

    if kind == "trapezoid" and b1 is not None and b2 is not None and height is not None:
        normed = _normalize_lengths(
            [("b1", b1), ("b2", b2), ("h", height)], converter, target_unit=unit
        )
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vb1, vb2, vh = vals["b1"], vals["b2"], vals["h"]
        area = sp.simplify(((vb1 + vb2) / _TWO) * vh)
        steps = _formula_steps(
            "trapezoid.area",
            {"b1": vb1, "b2": vb2, "h": vh},
            area,
            _unit_label(u_str, 2),
            converter,
        )
        return ExactResult(
            query=query,
            value=_mapping([("area", _scalar_val(area, converter))]),
            steps=steps,
        )

    return UnsolvedResult(
        query=query,
        reason=f"Insufficient or unsupported plane figure parameters for {shape!r}.",
        reason_code="unsupported_shape_parameters",
        steps=(),
    )


def circle_measures_steps(
    radius: QuantityInput,
    *,
    central_angle_deg: ScalarInput | None = None,
    unit: str | None = None,
) -> SolveResult:
    """Compute circle circumference, area, and optional arc/sector/chord/segment measures."""
    converter = SympyConverter()
    query = _dummy_query("circle_measures")
    normed = _normalize_lengths([("r", radius)], converter, target_unit=unit)
    if isinstance(normed, UnsolvedResult):
        return normed
    vals, u_str = normed
    r = vals["r"]
    circ = sp.simplify(_TWO * _PI * r)
    area = sp.simplify(_PI * r**2)
    steps: list[SolutionStep] = list(
        _formula_steps("circle.area", {"r": r}, area, _unit_label(u_str, 2), converter)
    )
    pairs: list[tuple[str, MathValue]] = [
        ("circumference", _scalar_val(circ, converter)),
        ("area", _scalar_val(area, converter)),
        ("length_unit", ScalarValue(expression=Symbol(name=Identifier(u_str)))),
        ("area_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 2))))),
    ]

    if central_angle_deg is not None:
        ang_d = coerce_scalar(central_angle_deg, converter)
        ang_f = _safe_float(ang_d)
        if ang_f is not None and not (0.0 < ang_f <= 360.0):
            return UnsolvedResult(
                query=query,
                reason="Central angle must satisfy 0 < theta <= 360 degrees.",
                reason_code="invalid_angle",
                steps=(),
            )
        theta = sp.simplify(ang_d * _PI / _DEG_180)
        arc_len = sp.simplify(r * theta)
        sector_area = sp.simplify(_HALF * r**2 * theta)
        chord_len = sp.simplify(_TWO * r * sp.sin(theta / _TWO))
        segment_area = sp.simplify(_HALF * r**2 * (theta - sp.sin(theta)))
        steps.extend(
            _formula_steps(
                "circle.sector_area",
                {"r": r, "theta": theta},
                sector_area,
                _unit_label(u_str, 2),
                converter,
            )
        )
        pairs.extend(
            [
                ("arc_length", _scalar_val(arc_len, converter)),
                ("sector_area", _scalar_val(sector_area, converter)),
                ("chord_length", _scalar_val(chord_len, converter)),
                ("segment_area", _scalar_val(segment_area, converter)),
            ]
        )

    return ExactResult(query=query, value=_mapping(pairs), steps=tuple(steps))


def right_triangle_steps(
    *,
    a: QuantityInput | None = None,
    b: QuantityInput | None = None,
    c: QuantityInput | None = None,
    unit: str | None = None,
) -> SolveResult:
    """Solve missing side of a right triangle using Pythagoras a^2 + b^2 = c^2."""
    converter = SympyConverter()
    query = _dummy_query("right_triangle_pythagoras")
    provided = [(k, v) for k, v in (("a", a), ("b", b), ("c", c)) if v is not None]
    if len(provided) != _N_TWO:
        return UnsolvedResult(
            query=query,
            reason="Pythagorean right triangle requires exactly two of {a, b, c}.",
            reason_code="invalid_arity",
            steps=(),
        )
    normed = _normalize_lengths(provided, converter, target_unit=unit)
    if isinstance(normed, UnsolvedResult):
        return normed
    vals, u_str = normed

    if "a" in vals and "b" in vals:
        va, vb = vals["a"], vals["b"]
        vc = sp.simplify(sp.sqrt(va**2 + vb**2))
        missing_name, missing_val = "c", vc
    else:
        leg_key = "a" if "a" in vals else "b"
        leg_val = vals[leg_key]
        hyp_val = vals["c"]
        if (_safe_float(hyp_val) or 0.0) <= (_safe_float(leg_val) or 0.0):
            return UnsolvedResult(
                query=query,
                reason="Hypotenuse c must be strictly greater than each leg.",
                reason_code="invalid_triangle",
                steps=(),
            )
        other_leg = sp.simplify(sp.sqrt(hyp_val**2 - leg_val**2))
        va = leg_val if leg_key == "a" else other_leg
        vb = leg_val if leg_key == "b" else other_leg
        vc = hyp_val
        missing_name = "b" if leg_key == "a" else "a"
        missing_val = other_leg

    # Verify a^2 + b^2 - c^2 = 0
    if not _is_zero(va**2 + vb**2 - vc**2):
        return UnsolvedResult(
            query=query,
            reason="Pythagorean verification failed.",
            reason_code="verification_failed",
            steps=(),
        )
    steps = _formula_steps(
        "triangle.pythagoras",
        {"a": va, "b": vb, "c": vc},
        missing_val,
        u_str,
        converter,
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("a", _scalar_val(va, converter)),
                ("b", _scalar_val(vb, converter)),
                ("c", _scalar_val(vc, converter)),
                ("solved_variable", ScalarValue(expression=Symbol(name=Identifier(missing_name)))),
                ("area", _scalar_val(_HALF * va * vb, converter)),
                ("perimeter", _scalar_val(va + vb + vc, converter)),
                ("unit", ScalarValue(expression=Symbol(name=Identifier(u_str)))),
            ]
        ),
        steps=steps,
    )


def special_triangle_steps(
    kind: str,
    *,
    given_part: str,
    value: QuantityInput,
    unit: str | None = None,
) -> SolveResult:
    """Solve all sides of a 30-60-90 or 45-45-90 special right triangle."""
    converter = SympyConverter()
    query = _dummy_query(f"special_triangle:{kind}")
    normed = _normalize_lengths([("given", value)], converter, target_unit=unit)
    if isinstance(normed, UnsolvedResult):
        return normed
    vals, u_str = normed
    g = vals["given"]
    k_norm = kind.strip()
    part = given_part.lower().strip()

    if k_norm == "45-45-90":
        if part in {"leg", "a", "b"}:
            leg = g
            hyp = sp.simplify(leg * sp.sqrt(_TWO))
        elif part in {"hypotenuse", "c"}:
            hyp = g
            leg = sp.simplify(hyp / sp.sqrt(_TWO))
        else:
            return UnsolvedResult(
                query=query,
                reason="For 45-45-90, given_part must be 'leg' or 'hypotenuse'.",
                reason_code="invalid_part",
                steps=(),
            )
        sides_map = [("a", leg), ("b", leg), ("c", hyp)]
        explain = "Use 45-45-90 side ratios 1 : 1 : sqrt(2)."
    elif k_norm == "30-60-90":
        if part in {"short_leg", "a"}:
            short = g
            long_leg = sp.simplify(short * sp.sqrt(_THREE))
            hyp = sp.simplify(_TWO * short)
        elif part in {"long_leg", "b"}:
            long_leg = g
            short = sp.simplify(long_leg / sp.sqrt(_THREE))
            hyp = sp.simplify(_TWO * short)
        elif part in {"hypotenuse", "c"}:
            hyp = g
            short = sp.simplify(hyp / _TWO)
            long_leg = sp.simplify(short * sp.sqrt(_THREE))
        else:
            return UnsolvedResult(
                query=query,
                reason="For 30-60-90, given_part must be 'short_leg', 'long_leg', or 'hypotenuse'.",
                reason_code="invalid_part",
                steps=(),
            )
        sides_map = [("a", short), ("b", long_leg), ("c", hyp)]
        explain = "Use 30-60-90 side ratios 1 : sqrt(3) : 2."
    else:
        return UnsolvedResult(
            query=query,
            reason=f"Unsupported special triangle {kind!r}; expected '30-60-90' or '45-45-90'.",
            reason_code="unsupported_shape",
            steps=(),
        )

    a_v, b_v, c_v = sides_map[0][1], sides_map[1][1], sides_map[2][1]
    step = _step(
        rule=f"geometry.special_{k_norm}",
        before=converter.from_sympy(g),
        after=vector_to_ast((a_v, b_v, c_v), converter),
        explanation=explain,
        method=VerificationMethod.EXACT_ARITHMETIC,
        detail="Verified a^2 + b^2 = c^2.",
    )
    return ExactResult(
        query=query,
        value=_mapping(
            [
                ("a", _scalar_val(a_v, converter)),
                ("b", _scalar_val(b_v, converter)),
                ("c", _scalar_val(c_v, converter)),
                ("area", _scalar_val(_HALF * a_v * b_v, converter)),
                ("unit", ScalarValue(expression=Symbol(name=Identifier(u_str)))),
            ]
        ),
        steps=(step,),
    )


def similar_triangles_steps(
    sides1: Sequence[ScalarInput],
    sides2: Sequence[ScalarInput] | None = None,
    *,
    scale_factor: ScalarInput | None = None,
) -> SolveResult:
    """Scale a triangle or verify SSS similarity and compute linear/area/volume ratios."""
    converter = SympyConverter()
    query = _dummy_query("similar_triangles")
    if len(sides1) != _N_THREE:
        return UnsolvedResult(
            query=query,
            reason="Triangle must have 3 sides.",
            reason_code="invalid_arity",
            steps=(),
        )
    s1 = [coerce_scalar(s, converter) for s in sides1]
    if not _triangle_ineq_valid(s1[0], s1[1], s1[2]):
        return UnsolvedResult(
            query=query,
            reason="Reference triangle sides violate triangle inequality.",
            reason_code="invalid_triangle",
            steps=(),
        )

    if scale_factor is not None:
        k = coerce_scalar(scale_factor, converter)
        kf = _safe_float(k)
        if kf is not None and kf <= 0:
            return UnsolvedResult(
                query=query,
                reason="Similarity scale factor must be positive.",
                reason_code="non_positive_dimension",
                steps=(),
            )
        scaled = [sp.simplify(k * s) for s in s1]
        step = _step(
            rule="geometry.scale_similar_triangle",
            before=vector_to_ast(s1, converter),
            after=vector_to_ast(scaled, converter),
            explanation="Multiply corresponding sides by scale factor k; perimeter scales by k, area by k^2, volume by k^3.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"k={k}, area_ratio={sp.simplify(k**2)}.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("similar", ScalarValue(expression=Symbol(name=Identifier("true")))),
                    ("scale_factor", _scalar_val(k, converter)),
                    ("area_ratio", _scalar_val(k**2, converter)),
                    ("volume_ratio", _scalar_val(k**3, converter)),
                    ("scaled_sides", SequenceValue(items=tuple(_scalar_val(s, converter) for s in scaled))),
                ]
            ),
            steps=(step,),
        )

    if sides2 is not None:
        if len(sides2) != _N_THREE:
            return UnsolvedResult(
                query=query,
                reason="Second triangle must have 3 sides.",
                reason_code="invalid_arity",
                steps=(),
            )
        s2 = [coerce_scalar(s, converter) for s in sides2]
        if not _triangle_ineq_valid(s2[0], s2[1], s2[2]):
            return UnsolvedResult(
                query=query,
                reason="Second triangle sides violate triangle inequality.",
                reason_code="invalid_triangle",
                steps=(),
            )
        o1 = sorted(s1, key=lambda v: float(str(sp.N(v))))
        o2 = sorted(s2, key=lambda v: float(str(sp.N(v))))
        ratios = [sp.simplify(b / a) for a, b in zip(o1, o2, strict=True)]
        is_sim = _is_zero(ratios[0] - ratios[1]) and _is_zero(ratios[1] - ratios[2])
        k = ratios[0]
        step = _step(
            rule="geometry.sss_similarity_check",
            before=SequenceExpression(items=(vector_to_ast(s1, converter), vector_to_ast(s2, converter))),
            after=Symbol(name=Identifier("true" if is_sim else "false")),
            explanation="Compare sorted side ratios s2_i / s1_i for SSS similarity.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Ratios: {ratios}.",
        )
        pairs: list[tuple[str, MathValue]] = [
            ("similar", ScalarValue(expression=Symbol(name=Identifier("true" if is_sim else "false")))),
            ("ratios", SequenceValue(items=tuple(_scalar_val(r, converter) for r in ratios))),
        ]
        if is_sim:
            pairs.extend(
                [
                    ("scale_factor", _scalar_val(k, converter)),
                    ("area_ratio", _scalar_val(k**2, converter)),
                    ("volume_ratio", _scalar_val(k**3, converter)),
                ]
            )
        return ExactResult(query=query, value=_mapping(pairs), steps=(step,))

    return UnsolvedResult(
        query=query,
        reason="Similar triangles requires either sides2 or scale_factor.",
        reason_code="invalid_arity",
        steps=(),
    )


def solid_geometry_steps(
    solid: str,
    *,
    radius: QuantityInput | None = None,
    height: QuantityInput | None = None,
    length: QuantityInput | None = None,
    width: QuantityInput | None = None,
    side: QuantityInput | None = None,
    base_area: QuantityInput | None = None,
    base_perimeter: QuantityInput | None = None,
    slant_height: QuantityInput | None = None,
    unit: str | None = None,
) -> SolveResult:
    """Compute exact & decimal volume and surface area for 3D solids."""
    converter = SympyConverter()
    kind = solid.lower().strip()
    query = _dummy_query(f"solid:{kind}")

    if kind == "cube" and side is not None:
        normed = _normalize_lengths([("s", side)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vs = vals["s"]
        vol = sp.simplify(vs**3)
        sa = sp.simplify(sp.Integer(6) * vs**2)
        steps = _formula_steps("prism.volume", {"l": vs, "w": vs, "h": vs}, vol, _unit_label(u_str, 3), converter)
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("volume", _scalar_val(vol, converter)),
                    ("surface_area", _scalar_val(sa, converter)),
                    ("volume_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 3))))),
                ]
            ),
            steps=steps,
        )

    if kind == "rectangular_prism" and length is not None and width is not None and height is not None:
        normed = _normalize_lengths(
            [("l", length), ("w", width), ("h", height)], converter, target_unit=unit
        )
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vl, vw, vh = vals["l"], vals["w"], vals["h"]
        vol = sp.simplify(vl * vw * vh)
        sa = sp.simplify(_TWO * (vl * vw + vl * vh + vw * vh))
        steps = _formula_steps(
            "prism.volume", {"l": vl, "w": vw, "h": vh}, vol, _unit_label(u_str, 3), converter
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("volume", _scalar_val(vol, converter)),
                    ("surface_area", _scalar_val(sa, converter)),
                    ("volume_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 3))))),
                ]
            ),
            steps=steps,
        )

    if kind == "prism" and base_area is not None and height is not None:
        b_val = coerce_scalar(base_area[0] if isinstance(base_area, tuple) else base_area, converter)
        normed = _normalize_lengths([("h", height)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vh = vals["h"]
        if (_safe_float(b_val) or 0.0) <= 0:
            return UnsolvedResult(
                query=query,
                reason="Prism base area must be positive.",
                reason_code="non_positive_dimension",
                steps=(),
            )
        vol = sp.simplify(b_val * vh)
        pairs: list[tuple[str, MathValue]] = [("volume", _scalar_val(vol, converter))]
        if base_perimeter is not None:
            p_normed = _normalize_lengths([("p", base_perimeter)], converter, target_unit=u_str)
            if isinstance(p_normed, UnsolvedResult):
                return p_normed
            vp = p_normed[0]["p"]
            sa = sp.simplify(vp * vh + _TWO * b_val)
            pairs.append(("surface_area", _scalar_val(sa, converter)))
        step = _step(
            rule="geometry.prism_volume",
            before=converter.from_sympy(b_val * vh),
            after=converter.from_sympy(vol),
            explanation="Compute general prism volume V = B * h.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"V={vol} {_unit_label(u_str, 3)}.",
        )
        return ExactResult(query=query, value=_mapping(pairs), steps=(step,))

    if kind == "cylinder" and radius is not None and height is not None:
        normed = _normalize_lengths([("r", radius), ("h", height)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vr, vh = vals["r"], vals["h"]
        vol = sp.simplify(_PI * vr**2 * vh)
        lat = sp.simplify(_TWO * _PI * vr * vh)
        sa = sp.simplify(lat + _TWO * _PI * vr**2)
        steps = (
            *_formula_steps("cylinder.volume", {"r": vr, "h": vh}, vol, _unit_label(u_str, 3), converter),
            *_formula_steps("cylinder.surface_area", {"r": vr, "h": vh}, sa, _unit_label(u_str, 2), converter),
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("volume", _scalar_val(vol, converter)),
                    ("surface_area", _scalar_val(sa, converter)),
                    ("lateral_area", _scalar_val(lat, converter)),
                    ("volume_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 3))))),
                ]
            ),
            steps=steps,
        )

    if kind == "cone" and radius is not None and height is not None:
        normed = _normalize_lengths([("r", radius), ("h", height)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vr, vh = vals["r"], vals["h"]
        slant = sp.simplify(sp.sqrt(vr**2 + vh**2))
        vol = sp.simplify(_PI * vr**2 * vh / _THREE)
        lat = sp.simplify(_PI * vr * slant)
        sa = sp.simplify(_PI * vr**2 + lat)
        steps = (
            *_formula_steps("cone.volume", {"r": vr, "h": vh}, vol, _unit_label(u_str, 3), converter),
            *_formula_steps("cone.surface_area", {"r": vr, "h": vh}, sa, _unit_label(u_str, 2), converter),
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("volume", _scalar_val(vol, converter)),
                    ("surface_area", _scalar_val(sa, converter)),
                    ("slant_height", _scalar_val(slant, converter)),
                    ("volume_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 3))))),
                ]
            ),
            steps=steps,
        )

    if kind == "pyramid" and height is not None and (base_area is not None or side is not None):
        items_py: list[tuple[str, QuantityInput]] = [("h", height)]
        if side is not None:
            items_py.append(("s", side))
        if slant_height is not None:
            items_py.append(("l", slant_height))
        normed = _normalize_lengths(items_py, converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vh = vals["h"]
        if "s" in vals:
            vs = vals["s"]
            b_v = sp.simplify(vs**2)
            l_v = vals["l"] if "l" in vals else sp.simplify(sp.sqrt((vs / _TWO) ** 2 + vh**2))
            sa_v: sp.Basic | None = sp.simplify(b_v + _TWO * vs * l_v)
        else:
            assert base_area is not None
            b_v = coerce_scalar(base_area[0] if isinstance(base_area, tuple) else base_area, converter)
            if (_safe_float(b_v) or 0.0) <= 0:
                return UnsolvedResult(
                    query=query,
                    reason="Pyramid base area must be positive.",
                    reason_code="non_positive_dimension",
                    steps=(),
                )
            sa_v = None
        vol = sp.simplify(b_v * vh / _THREE)
        steps = _formula_steps("pyramid.volume", {"B": b_v, "h": vh}, vol, _unit_label(u_str, 3), converter)
        pairs = [
            ("volume", _scalar_val(vol, converter)),
            ("volume_unit", ScalarValue(expression=Symbol(name=Identifier(_unit_label(u_str, 3))))),
        ]
        if sa_v is not None:
            pairs.append(("surface_area", _scalar_val(sa_v, converter)))
        return ExactResult(query=query, value=_mapping(pairs), steps=steps)

    if kind in {"sphere", "hemisphere"} and radius is not None:
        normed = _normalize_lengths([("r", radius)], converter, target_unit=unit)
        if isinstance(normed, UnsolvedResult):
            return normed
        vals, u_str = normed
        vr = vals["r"]
        if kind == "sphere":
            vol = sp.simplify(sp.Rational(4, 3) * _PI * vr**3)
            sa = sp.simplify(_FOUR * _PI * vr**2)
            steps = (
                *_formula_steps("sphere.volume", {"r": vr}, vol, _unit_label(u_str, 3), converter),
                *_formula_steps("sphere.surface_area", {"r": vr}, sa, _unit_label(u_str, 2), converter),
            )
            return ExactResult(
                query=query,
                value=_mapping(
                    [
                        ("volume", _scalar_val(vol, converter)),
                        ("surface_area", _scalar_val(sa, converter)),
                    ]
                ),
                steps=steps,
            )
        vol = sp.simplify(sp.Rational(2, 3) * _PI * vr**3)
        curved = sp.simplify(_TWO * _PI * vr**2)
        total_sa = sp.simplify(_THREE * _PI * vr**2)
        step = _step(
            rule="geometry.hemisphere",
            before=converter.from_sympy(vr),
            after=converter.from_sympy(vol),
            explanation="Halve sphere volume V = (2/3)*pi*r^3 and include circular flat base in total SA = 3*pi*r^2.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"curved_area={curved}.",
        )
        return ExactResult(
            query=query,
            value=_mapping(
                [
                    ("volume", _scalar_val(vol, converter)),
                    ("surface_area", _scalar_val(total_sa, converter)),
                    ("curved_area", _scalar_val(curved, converter)),
                ]
            ),
            steps=(step,),
        )

    return UnsolvedResult(
        query=query,
        reason=f"Insufficient or unsupported solid parameters for {solid!r}.",
        reason_code="unsupported_solid_parameters",
        steps=(),
    )


def composite_solid_steps(
    components: Sequence[Mapping[str, object]],
) -> SolveResult:
    """Combine volumes of multiple solids ('add' or 'subtract')."""
    converter = SympyConverter()
    query = _dummy_query("composite_solid")
    if not components:
        return UnsolvedResult(
            query=query,
            reason="Composite solid requires at least one component.",
            reason_code="invalid_arity",
            steps=(),
        )
    net_volume: sp.Basic = _ZERO
    all_steps: list[SolutionStep] = []
    for item in components:
        op = str(item.get("operation", "add")).lower()
        solid_name = str(item["solid"])
        sub = solid_geometry_steps(
            solid_name,
            radius=cast("QuantityInput | None", item.get("radius")),
            height=cast("QuantityInput | None", item.get("height")),
            length=cast("QuantityInput | None", item.get("length")),
            width=cast("QuantityInput | None", item.get("width")),
            side=cast("QuantityInput | None", item.get("side")),
            base_area=cast("QuantityInput | None", item.get("base_area")),
            unit=cast("str | None", item.get("unit")),
        )
        if not isinstance(sub, ExactResult) or not isinstance(sub.value, MappingValue):
            return sub
        all_steps.extend(sub.steps)
        vol_val = next(
            e.value for e in sub.value.entries if isinstance(e.key, Symbol) and str(e.key.name) == "volume"
        )
        vol_sym = converter.to_sympy(cast("ScalarValue", vol_val).expression)
        net_volume = net_volume + vol_sym if op == "add" else net_volume - vol_sym

    net_volume = sp.simplify(net_volume)
    net_f = _safe_float(net_volume)
    if net_f is not None and net_f <= 0:
        return UnsolvedResult(
            query=query,
            reason="Net composite solid volume must be positive.",
            reason_code="non_positive_dimension",
            steps=tuple(all_steps),
        )
    all_steps.append(
        _step(
            rule="geometry.composite_combine",
            before=Number(value=Fraction(len(components))),
            after=converter.from_sympy(net_volume),
            explanation="Sum additive component volumes and subtract cutouts to obtain net composite volume.",
            method=VerificationMethod.EXACT_ARITHMETIC,
            detail=f"Net volume equals {net_volume}.",
        )
    )
    return ExactResult(
        query=query,
        value=_mapping([("volume", _scalar_val(net_volume, converter))]),
        steps=tuple(all_steps),
    )


def solve_geometry_unknown_steps(
    formula_id: str,
    known_values: Mapping[str, ScalarInput],
    unknown_var: str,
    target_value: ScalarInput,
) -> SolveResult:
    """Build equation from a named geometry formula and solve unknown via Part 10 Solver.solve."""
    from stepsolver.solver import Solver

    converter = SympyConverter()
    formula = get_geometry_formula(formula_id)
    query = _dummy_query(f"solve_geometry_unknown:{formula_id}")
    if formula is None:
        return UnsolvedResult(
            query=query,
            reason=f"Unknown geometry formula_id {formula_id!r}.",
            reason_code="unknown_formula",
            steps=(),
        )
    if unknown_var not in formula.variables:
        return UnsolvedResult(
            query=query,
            reason=f"Variable {unknown_var!r} is not part of formula {formula_id!r}.",
            reason_code="unknown_variable",
            steps=(),
        )
    lhs_str, rhs_str = formula.equation.split(",", 1)[0].split("=", 1)
    lhs_str, rhs_str = lhs_str.strip(), rhs_str.strip()
    rhs_expr = converter.to_sympy(parse_expression(rhs_str))
    subs_map: dict[sp.Basic, sp.Basic] = {}
    for var_name, raw_v in known_values.items():
        if var_name != unknown_var:
            subs_map[sp.Symbol(var_name, real=True)] = coerce_scalar(raw_v, converter)
    substituted_rhs = sp.simplify(rhs_expr.xreplace(subs_map))
    target_sym = coerce_scalar(target_value, converter)
    eq_ast = Relation(
        operator=RelationOperator.EQUAL,
        left=converter.from_sympy(substituted_rhs),
        right=converter.from_sympy(target_sym),
    )
    solve_q = Query(
        operation=Operation.SOLVE,
        arguments=(eq_ast, Symbol(name=Identifier(unknown_var))),
        source=f"solve({converter.from_sympy(substituted_rhs)} = {target_sym}, {unknown_var})",
    )
    part10_res = Solver().solve(solve_q)
    candidates: list[sp.Basic] = []
    if isinstance(part10_res, ExactResult):
        val = part10_res.value
        mappings: list[MappingValue] = []
        if isinstance(val, MappingValue):
            mappings.append(val)
        elif isinstance(val, SequenceValue):
            for item in val.items:
                if isinstance(item, MappingValue):
                    mappings.append(item)
        for mp in mappings:
            for entry in mp.entries:
                if isinstance(entry.value, ScalarValue):
                    cand = sp.simplify(converter.to_sympy(entry.value.expression))
                    if cand.has(sp.I) or cand.is_real is False:
                        continue
                    cf = _safe_float(cand)
                    if cf is None or cf > 0:
                        candidates.append(cand)
    if not candidates:
        return UnsolvedResult(
            query=query,
            reason=f"No positive real solution for {unknown_var} in {formula_id}.",
            reason_code="no_positive_solution",
            steps=part10_res.steps,
        )
    chosen = candidates[0]
    if not _is_zero(substituted_rhs.xreplace({sp.Symbol(unknown_var, real=True): chosen}) - target_sym):
        return UnsolvedResult(
            query=query,
            reason="Solved geometry unknown failed substitution verification.",
            reason_code="verification_failed",
            steps=(),
        )
    step = _step(
        rule="geometry.solve_unknown_substitute",
        before=eq_ast,
        after=Relation(
            operator=RelationOperator.EQUAL,
            left=Symbol(name=Identifier(unknown_var)),
            right=converter.from_sympy(chosen),
        ),
        explanation=(
            f"Build equation {rhs_str} = {lhs_str} from {formula.name}, substitute knowns, "
            f"solve via algebraic solver, and keep the positive physical solution."
        ),
        method=VerificationMethod.SUBSTITUTION,
        detail=f"Verified {unknown_var}={chosen} satisfies {eq_ast}.",
    )
    return ExactResult(
        query=query,
        value=_scalar_val(chosen, converter),
        steps=(*part10_res.steps, step),
    )


def geometry_proof_unsupported(statement: str) -> UnsolvedResult:
    """Explicitly reject synthetic geometry proof requests as out of scope ('unsupported')."""
    query = _dummy_query(f"geometry_proof:{statement}")
    return UnsolvedResult(
        query=query,
        reason="Geometric proofs are out of scope; StepSolver computes numeric and symbolic geometric quantities only.",
        reason_code="unsupported",
        steps=(),
    )
