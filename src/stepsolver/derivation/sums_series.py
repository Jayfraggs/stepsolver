"""Closed-form p-series, geometric, and telescoping strategies."""

from __future__ import annotations

import sympy as sp

from stepsolver.derivation.model import (
    BackendDerivationStep,
    BackendExpression,
    BackendIdentity,
    BackendMathNote,
    BackendNotEqual,
    BackendProduct,
    BackendQuotient,
    BackendSigma,
)
from stepsolver.results import VerificationMethod

_SQUARE_POWER = 2
_GEOMETRIC_POWER_ARITY = 2


def power_sum_formula(power: int, upper: sp.Basic) -> sp.Basic:
    """Return the closed-form Faulhaber polynomial for sum_{k=1}^{upper} k^power."""
    if power == 1:
        return upper * (upper + 1) / 2
    if power == _SQUARE_POWER:
        return upper * (upper + 1) * (2 * upper + 1) / 6
    if power == 3:
        return (upper * (upper + 1) / 2) ** 2
    if power == 4:
        return upper * (upper + 1) * (2 * upper + 1) * (3 * upper**2 + 3 * upper - 1) / 30
    if power == 5:
        return upper**2 * (upper + 1) ** 2 * (2 * upper**2 + 2 * upper - 1) / 12
    return (
        upper * (upper + 1) * (2 * upper + 1) * (3 * upper**4 + 6 * upper**3 - 3 * upper + 1) / 42
    )


def display_power_sum_formula(power: int, upper: sp.Basic) -> BackendExpression:
    """Return a factored display form of the Faulhaber power-sum formula."""
    consecutive = BackendProduct(factors=(upper, upper + 1))
    half = BackendQuotient(numerator=consecutive, denominator=sp.Integer(2))
    if power == 1:
        return half
    if power == _SQUARE_POWER:
        return BackendQuotient(
            numerator=BackendProduct(factors=(upper, upper + 1, 2 * upper + 1)),
            denominator=sp.Integer(6),
        )
    if power == 3:
        return BackendProduct(factors=(half, half))
    return power_sum_formula(power, upper)


def _p_series_power(expression: sp.Basic, variable: sp.Symbol) -> int | None:
    if expression.is_Pow and len(expression.args) == 2 and expression.args[0] == variable:
        exp = expression.args[1]
        if isinstance(exp, sp.Integer) and -12 <= int(exp) <= -1:
            return -int(exp)
    if not expression.is_rational_function(variable):
        return None
    num, den = sp.fraction(sp.together(expression))
    if num != sp.Integer(1):
        return None
    den_poly = den.as_poly(variable)
    if den_poly is None or den_poly.degree() not in range(1, 13):
        return None
    deg = den_poly.degree()
    return deg if den_poly.as_expr() == variable**deg else None


def _derive_p_series(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    if lower != sp.Integer(1) or upper != sp.oo:
        return ()
    power = _p_series_power(expression, variable)
    if power is None:
        return ()
    generic_power = sp.Symbol("p", real=True)
    identity = BackendIdentity(
        left=BackendSigma(
            expression=variable ** (-generic_power),
            variable=variable,
            lower=sp.Integer(1),
            upper=sp.oo,
        ),
        right=sp.zeta(generic_power),
    )
    convergence = sp.Gt(generic_power, sp.Integer(1), evaluate=False)
    sigma = BackendSigma(
        expression=expression,
        variable=variable,
        lower=lower,
        upper=upper,
    )
    if power <= 1:
        return (
            BackendDerivationStep(
                rule="Apply the p-series test",
                before=sigma,
                after=result,
                explanation="A p-series converges only when p > 1; here p = 1.",
                verification_method=VerificationMethod.BACKEND_IDENTITY,
                verification_detail="The p-series convergence criterion proves divergence.",
                notes=(BackendMathNote(label="Convergence condition", expression=convergence),),
            ),
        )
    zeta_value = sp.zeta(sp.Integer(power), evaluate=False)
    first_step = BackendDerivationStep(
        rule="Recognize a convergent p-series",
        before=sigma,
        after=zeta_value,
        explanation=f"This is a p-series with p = {power}, so it equals zeta({power}).",
        verification_method=VerificationMethod.BACKEND_IDENTITY,
        verification_detail="The p-series identity applies because the lower index is 1.",
        notes=(
            BackendMathNote(label="P-series identity", expression=identity),
            BackendMathNote(label="Convergence condition", expression=convergence),
        ),
    )
    if zeta_value == result:
        return (first_step,)
    return (
        first_step,
        BackendDerivationStep(
            rule=f"Use the exact value of zeta({power})",
            before=zeta_value,
            after=result,
            explanation="Substitute the known exact zeta value and simplify.",
            verification_method=VerificationMethod.BACKEND_IDENTITY,
            verification_detail="The special zeta value matches the exact symbolic result.",
            notes=(
                BackendMathNote(
                    label="Exact zeta value",
                    expression=BackendIdentity(left=zeta_value, right=result),
                ),
            ),
        ),
    )


def _derive_shifted_p_series(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    if upper != sp.oo:
        return ()
    num, den = sp.fraction(sp.together(expression))
    exponent: sp.Basic
    if num == sp.Integer(1) and den.has(variable):
        base, pos_exp = den.as_base_exp()
        exponent = -pos_exp
    elif expression.is_Pow and len(expression.args) == _GEOMETRIC_POWER_ARITY:
        base, exponent = expression.args
    else:
        return ()
    if not isinstance(exponent, sp.Integer) or not (-12 <= int(exponent) <= -1):
        return ()
    power = -int(exponent)
    shift = sp.expand(variable - base)
    if shift == sp.Integer(0) or variable in shift.free_symbols:
        return ()
    if sp.cancel(lower - shift) != sp.Integer(1):
        return ()
    shifted_variable = sp.Symbol("k", integer=True, positive=True)
    shifted_expression = shifted_variable ** (-power)
    shifted_sigma = BackendSigma(
        expression=shifted_expression,
        variable=shifted_variable,
        lower=sp.Integer(1),
        upper=sp.oo,
    )
    shift_step = BackendDerivationStep(
        rule="Shift the summation index",
        before=BackendSigma(
            expression=expression,
            variable=variable,
            lower=lower,
            upper=upper,
        ),
        after=shifted_sigma,
        explanation=(
            "Choose a new index that removes the constant shift. "
            "The lower bound becomes 1 and the upper bound remains infinity."
        ),
        verification_method=VerificationMethod.SUBSTITUTION,
        verification_detail="The index substitution preserves every term and both bounds.",
        notes=(
            BackendMathNote(
                label="Index substitution",
                expression=BackendIdentity(left=shifted_variable, right=base),
            ),
        ),
    )
    return (
        shift_step,
        *_derive_p_series(
            shifted_expression,
            shifted_variable,
            sp.Integer(1),
            sp.oo,
            result,
        ),
    )


def _derive_even_odd_p_series(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    _result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Derive the even or odd residue class of a convergent p-series."""
    if upper != sp.oo or not expression.is_rational_function(variable):
        return ()
    num, den = sp.fraction(sp.together(expression))
    if num.has(variable) or not den.has(variable):
        return ()
    den_poly = den.as_poly(variable)
    if den_poly is None or den_poly.degree() not in range(2, 13):
        return ()
    power = den_poly.degree()
    matched_family: tuple[str, sp.Basic] | None = None
    if lower == sp.Integer(1):
        even_poly = (2 * variable) ** power
        c = sp.cancel(expression * even_poly)
        if not c.has(variable) and c != sp.Integer(0):
            matched_family = ("even", c)
    elif lower == sp.Integer(0):
        odd_poly = (2 * variable + 1) ** power
        c = sp.cancel(expression * odd_poly)
        if not c.has(variable) and c != sp.Integer(0):
            matched_family = ("odd", c)
    if matched_family is None:
        return ()
    family, coefficient = matched_family
    residue_factor = (
        sp.Rational(1, 2**power) if family == "even" else sp.Integer(1) - sp.Rational(1, 2**power)
    )
    factor = sp.cancel(coefficient * residue_factor)
    explanation = (
        "Factor 2 from every even denominator, then use the p-series identity."
        if family == "even"
        else "Subtract the even-indexed p-series from the full positive p-series."
    )
    zeta_value = sp.zeta(sp.Integer(power))
    expected = sp.simplify(factor * zeta_value)
    index = sp.Symbol("k", integer=True, positive=True)
    full_series = BackendSigma(
        expression=index ** (-power),
        variable=index,
        lower=sp.Integer(1),
        upper=sp.oo,
    )
    return (
        BackendDerivationStep(
            rule=f"Extract the {family} terms of the p-series",
            before=BackendSigma(
                expression=expression,
                variable=variable,
                lower=lower,
                upper=upper,
            ),
            after=expected,
            explanation=explanation,
            verification_method=VerificationMethod.BACKEND_IDENTITY,
            verification_detail="The residue-class decomposition of the p-series is exact.",
            notes=(
                BackendMathNote(
                    label="Full p-series",
                    expression=BackendIdentity(left=full_series, right=zeta_value),
                ),
                BackendMathNote(
                    label=f"{family.title()}-term factor",
                    expression=BackendIdentity(
                        left=sp.Symbol("c", real=True),
                        right=factor,
                    ),
                ),
            ),
        ),
    )


def _derive_geometric_series(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    if lower.is_integer is not True:
        return ()
    variable_factors = [
        factor for factor in expression.as_ordered_factors() if factor.has(variable)
    ]
    if len(variable_factors) != 1:
        return ()
    power = variable_factors[0]
    if power.is_Pow and not power.args[1].has(variable):
        power = sp.powsimp(power)
    amplitude = sp.cancel(expression / power)
    if (
        amplitude.has(variable)
        or not power.is_Pow
        or len(power.args) != _GEOMETRIC_POWER_ARITY
        or not power.args[1].has(variable)
    ):
        return ()
    ratio, exponent = power.args
    slope = sp.diff(exponent, variable)
    if (
        slope.has(variable)
        or slope == sp.Integer(0)
        or sp.expand(exponent - slope * variable) != sp.Integer(0)
    ):
        return ()
    if slope != sp.Integer(1):
        ratio = sp.Pow(ratio, slope)
    generic_ratio = sp.Symbol("r", real=True)
    generic_lower = sp.Symbol("m", integer=True, nonnegative=True)
    identity_lower = sp.Integer(0) if lower == sp.Integer(0) else generic_lower
    condition: BackendExpression
    if upper == sp.oo:
        identity = BackendIdentity(
            left=BackendSigma(
                expression=generic_ratio**variable,
                variable=variable,
                lower=identity_lower,
                upper=sp.oo,
            ),
            right=generic_ratio**identity_lower / (1 - generic_ratio),
        )
        condition = sp.Lt(sp.Abs(generic_ratio), sp.Integer(1))
        ratio_magnitude = sp.Abs(ratio)
        converges = sp.Lt(ratio_magnitude, sp.Integer(1))
        if converges is sp.true:
            expected = sp.cancel(amplitude * ratio**lower / (1 - ratio))
            if sp.cancel(expected - result) != sp.Integer(0):
                return ()
            explanation = "The common ratio satisfies |r| < 1, so the series converges."
            rule = "Apply the infinite geometric-series identity"
            after: BackendExpression = result
            verification_detail = "The geometric-series formula gives the exact result."
        else:
            explanation = (
                "An infinite geometric series converges only when |r| < 1. "
                "This common ratio does not satisfy that condition."
            )
            rule = "Apply the geometric-series convergence test"
            after = sp.Ge(ratio_magnitude, sp.Integer(1), evaluate=False)
            verification_detail = "The convergence criterion was applied to the common ratio."
    elif upper != sp.oo and not upper.has(variable):
        if sp.cancel(sp.Integer(1) - ratio) == sp.Integer(0):
            return ()
        expected = sp.cancel(amplitude * (ratio**lower - ratio ** (upper + 1)) / (1 - ratio))
        if sp.cancel(expected - result) != sp.Integer(0) and sp.simplify(
            expected - result
        ) != sp.Integer(0):
            return ()
        identity = BackendIdentity(
            left=BackendSigma(
                expression=generic_ratio**variable,
                variable=variable,
                lower=identity_lower,
                upper=upper,
            ),
            right=(generic_ratio**identity_lower - generic_ratio ** (upper + 1))
            / (1 - generic_ratio),
        )
        condition = BackendNotEqual(left=generic_ratio, right=sp.Integer(1))
        explanation = "Use the finite geometric-series identity and substitute the ratio."
        rule = "Apply the finite geometric-series identity"
        after = result
        verification_detail = "The geometric-series formula gives the exact result."
    else:
        return ()
    notes = [
        BackendMathNote(label="Identity", expression=identity),
        BackendMathNote(label="Required condition", expression=condition),
        BackendMathNote(
            label="Common ratio",
            expression=BackendIdentity(left=generic_ratio, right=ratio),
        ),
    ]
    if amplitude != sp.Integer(1):
        notes.append(
            BackendMathNote(
                label="Outside factor",
                expression=BackendIdentity(
                    left=sp.Symbol("c", real=True),
                    right=amplitude,
                ),
            )
        )
    if lower != sp.Integer(0):
        notes.append(
            BackendMathNote(
                label="Starting index",
                expression=BackendIdentity(left=generic_lower, right=lower),
            )
        )
    return (
        BackendDerivationStep(
            rule=rule,
            before=BackendSigma(
                expression=expression,
                variable=variable,
                lower=lower,
                upper=upper,
            ),
            after=after,
            explanation=explanation,
            verification_method=VerificationMethod.BACKEND_IDENTITY,
            verification_detail=verification_detail,
            notes=tuple(notes),
        ),
    )


def _derive_differentiated_geometric_series(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Sum c*n*r^n by differentiating the geometric-series identity."""
    if lower.is_integer is not True:
        return ()
    if upper == sp.oo and lower != sp.Integer(1):
        return ()
    if upper != sp.oo and upper.has(variable):
        return ()
    power_match = next(
        (
            match
            for factor in expression.as_ordered_factors()
            if (match := _variable_power(factor, variable)) is not None
        ),
        None,
    )
    if power_match is None:
        return ()
    exponential_base, exponential_exponent = power_match
    exponent_slope = sp.diff(exponential_exponent, variable)
    ratio = sp.simplify(exponential_base**exponent_slope)
    coefficient = sp.simplify(expression / (variable * ratio**variable))
    if exponent_slope.has(variable) or coefficient.has(variable):
        return ()
    generic_ratio = sp.Symbol("r", real=True)
    if upper == sp.oo:
        converges = sp.simplify(sp.Lt(sp.Abs(ratio), sp.Integer(1)))
        if converges is not sp.true:
            return ()
        formula = sp.simplify(coefficient * ratio / (1 - ratio) ** 2)
        if sp.cancel(formula - result) != sp.Integer(0) and sp.simplify(
            formula - result
        ) != sp.Integer(0):
            return ()
        identity = BackendIdentity(
            left=BackendSigma(
                expression=variable * generic_ratio**variable,
                variable=variable,
                lower=sp.Integer(1),
                upper=sp.oo,
            ),
            right=generic_ratio / (1 - generic_ratio) ** 2,
        )
        return (
            BackendDerivationStep(
                rule="Differentiate the geometric-series identity",
                before=BackendSigma(
                    expression=expression,
                    variable=variable,
                    lower=lower,
                    upper=upper,
                ),
                after=result,
                explanation=(
                    "Differentiate Σrⁿ = 1/(1-r), multiply by r, then substitute the common "
                    "ratio and outside coefficient."
                ),
                verification_method=VerificationMethod.BACKEND_IDENTITY,
                verification_detail="The differentiated geometric identity gives the exact sum.",
                notes=(
                    BackendMathNote(label="Weighted geometric identity", expression=identity),
                    BackendMathNote(
                        label="Common ratio",
                        expression=BackendIdentity(left=generic_ratio, right=ratio),
                    ),
                    BackendMathNote(
                        label="Convergence condition",
                        expression=sp.Lt(sp.Abs(generic_ratio), sp.Integer(1)),
                    ),
                ),
            ),
        )

    if sp.cancel(sp.Integer(1) - ratio) == sp.Integer(0):
        return ()
    finite_numerator = (
        lower * ratio**lower
        - (lower - 1) * ratio ** (lower + 1)
        - (upper + 1) * ratio ** (upper + 1)
        + upper * ratio ** (upper + 2)
    )
    formula = sp.cancel(coefficient * finite_numerator / (1 - ratio) ** 2)
    if sp.cancel(formula - result) != sp.Integer(0) and sp.simplify(formula - result) != sp.Integer(
        0
    ):
        return ()
    generic_finite_numerator = (
        lower * generic_ratio**lower
        - (lower - 1) * generic_ratio ** (lower + 1)
        - (upper + 1) * generic_ratio ** (upper + 1)
        + upper * generic_ratio ** (upper + 2)
    )
    identity = BackendIdentity(
        left=BackendSigma(
            expression=variable * generic_ratio**variable,
            variable=variable,
            lower=lower,
            upper=upper,
        ),
        right=generic_finite_numerator / (1 - generic_ratio) ** 2,
    )
    return (
        BackendDerivationStep(
            rule="Apply the finite arithmetico-geometric sum identity",
            before=BackendSigma(
                expression=expression,
                variable=variable,
                lower=lower,
                upper=upper,
            ),
            after=result,
            explanation=(
                "Multiply the finite sum by (1 - r) to shift indices into a finite geometric "
                "series, subtract the shifted sum, and divide by (1 - r)."
            ),
            verification_method=VerificationMethod.BACKEND_IDENTITY,
            verification_detail="The finite arithmetico-geometric identity matches the sum.",
            notes=(
                BackendMathNote(label="Finite weighted identity", expression=identity),
                BackendMathNote(
                    label="Common ratio",
                    expression=BackendIdentity(left=generic_ratio, right=ratio),
                ),
                BackendMathNote(
                    label="Required condition",
                    expression=BackendNotEqual(left=generic_ratio, right=sp.Integer(1)),
                ),
            ),
        ),
    )


def _derive_second_moment_geometric_series(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Sum ``c*n**2*r**n`` by differentiating the geometric identity twice."""
    if lower != sp.Integer(1) or upper != sp.oo:
        return ()
    power_match = next(
        (
            match
            for factor in expression.as_ordered_factors()
            if (match := _variable_power(factor, variable)) is not None
        ),
        None,
    )
    if power_match is None:
        return ()
    exponential_base, exponential_exponent = power_match
    exponent_slope = sp.diff(exponential_exponent, variable)
    ratio = sp.simplify(exponential_base**exponent_slope)
    coefficient = sp.simplify(expression / (variable**2 * ratio**variable))
    if (
        exponent_slope.has(variable)
        or coefficient.has(variable)
        or sp.simplify(sp.Lt(sp.Abs(ratio), sp.Integer(1))) is not sp.true
    ):
        return ()
    formula = sp.simplify(coefficient * ratio * (1 + ratio) / (1 - ratio) ** 3)
    if formula != result:
        return ()
    generic_ratio = sp.Symbol("r", real=True)
    identity = BackendIdentity(
        left=BackendSigma(
            expression=variable**2 * generic_ratio**variable,
            variable=variable,
            lower=sp.Integer(1),
            upper=sp.oo,
        ),
        right=generic_ratio * (1 + generic_ratio) / (1 - generic_ratio) ** 3,
    )
    return (
        BackendDerivationStep(
            rule="Differentiate the geometric-series identity twice",
            before=BackendSigma(
                expression=expression,
                variable=variable,
                lower=lower,
                upper=upper,
            ),
            after=result,
            explanation=(
                "Differentiate the geometric series twice, then combine the resulting "
                "first- and second-derivative terms and substitute the common ratio."
            ),
            verification_method=VerificationMethod.BACKEND_IDENTITY,
            verification_detail="The second-moment geometric identity gives the exact sum.",
            notes=(
                BackendMathNote(label="Second-moment identity", expression=identity),
                BackendMathNote(
                    label="Common ratio",
                    expression=BackendIdentity(left=generic_ratio, right=ratio),
                ),
                BackendMathNote(
                    label="Convergence condition",
                    expression=sp.Lt(sp.Abs(generic_ratio), sp.Integer(1)),
                ),
            ),
        ),
    )


def _variable_power(
    factor: sp.Basic,
    variable: sp.Symbol,
) -> tuple[sp.Basic, sp.Basic] | None:
    if not factor.is_Pow or len(factor.args) != _GEOMETRIC_POWER_ARITY:
        return None
    base, exponent = factor.args
    if exponent.has(variable):
        return base, exponent
    if base.is_Pow and len(base.args) == _GEOMETRIC_POWER_ARITY:
        nested_base, nested_exponent = base.args
        combined_exponent = sp.simplify(nested_exponent * exponent)
        if combined_exponent.has(variable):
            return nested_base, combined_exponent
    return None


def _has_constant_numerator_quadratic_denominator(
    expression: sp.Basic,
    variable: sp.Symbol,
) -> bool:
    """Return whether a term can have two shifted linear denominator factors."""
    numerator, denominator = sp.fraction(sp.cancel(expression))
    if numerator.has(variable):
        return False
    try:
        denominator_polynomial = sp.Poly(denominator, variable)
    except sp.PolynomialError:
        return False
    return denominator_polynomial.degree() == _SQUARE_POWER


def _derive_telescoping_rational_sum(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Use partial fractions for c/(n(n+k)) and cancel interior terms."""
    if lower.is_integer is not True or not _has_constant_numerator_quadratic_denominator(
        expression, variable
    ):
        return ()
    part = sp.apart(expression, variable)
    if not part.is_Add or len(part.args) != 2:
        return ()
    poles: list[tuple[sp.Basic, sp.Basic]] = []
    for term in part.args:
        tn, td = sp.fraction(term)
        if tn.has(variable):
            return ()
        td_poly = td.as_poly(variable)
        if td_poly is None or td_poly.degree() != 1:
            return ()
        lead = td_poly.coeff_monomial(variable)
        const = td_poly.coeff_monomial(1)
        weight = tn / lead
        offset_val = const / lead
        if weight.has(variable) or offset_val.has(variable):
            return ()
        poles.append((weight, offset_val))
    (w1, s1), (w2, s2) = poles
    if sp.cancel(w1 + w2) != sp.Integer(0):
        return ()
    if sp.Gt(s1, s2) is sp.true:
        w1, s1, w2, s2 = w2, s2, w1, s1
    diff = s2 - s1
    if not isinstance(diff, sp.Integer) or int(diff) <= 0:
        return ()
    if (lower + s1).is_positive is not True:
        return ()
    shift = int(diff)
    offset = s1
    coefficient = w1 * shift
    shifted_variable = variable + offset
    decomposition = coefficient / shift * (1 / shifted_variable - 1 / (shifted_variable + shift))
    if sp.cancel(decomposition - expression) != sp.Integer(0):
        return ()
    leading_terms = sp.Add(
        *(1 / (lower + offset + index) for index in range(shift)),
    )
    match upper:
        case value if value == sp.oo:
            boundary_value = sp.cancel(coefficient * leading_terms / shift)
        case value if value != sp.oo and not value.has(variable):
            trailing_terms = sp.Add(
                *(1 / (value + 1 + offset + index) for index in range(shift)),
            )
            boundary_value = sp.cancel(coefficient * (leading_terms - trailing_terms) / shift)
        case _:
            return ()
    if sp.cancel(boundary_value - result) != sp.Integer(0) and sp.simplify(
        boundary_value - result
    ) != sp.Integer(0):
        return ()
    decomposed_sigma = BackendSigma(
        expression=decomposition,
        variable=variable,
        lower=lower,
        upper=upper,
    )
    return (
        BackendDerivationStep(
            rule="Decompose the summand into partial fractions",
            before=BackendSigma(
                expression=expression,
                variable=variable,
                lower=lower,
                upper=upper,
            ),
            after=decomposed_sigma,
            explanation="Split the rational term into shifted reciprocals with opposite signs.",
            verification_method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
            verification_detail="Combining the partial fractions recovers the original summand.",
            notes=(
                BackendMathNote(
                    label="Partial-fraction identity",
                    expression=BackendIdentity(left=expression, right=decomposition),
                ),
            ),
        ),
        BackendDerivationStep(
            rule="Cancel the telescoping terms",
            before=decomposed_sigma,
            after=result,
            explanation=(
                "Write the partial sums: every interior reciprocal cancels, leaving only the "
                "boundary terms."
            ),
            verification_method=VerificationMethod.EXACT_ARITHMETIC,
            verification_detail="The surviving boundary terms simplify to the exact result.",
            notes=(
                BackendMathNote(
                    label="Surviving boundary value",
                    expression=BackendIdentity(left=boundary_value, right=result),
                ),
            ),
        ),
    )


def _derive_gregory_leibniz_series(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Use the arctangent power series at x = 1."""
    expected_term = (-1) ** variable / (2 * variable + 1)
    if (
        lower != sp.Integer(0)
        or upper != sp.oo
        or sp.simplify(expression - expected_term) != sp.Integer(0)
        or sp.simplify(result - sp.pi / 4) != sp.Integer(0)
    ):
        return ()
    generic = sp.Symbol("x", real=True)
    identity = BackendIdentity(
        left=BackendSigma(
            expression=(-1) ** variable * generic ** (2 * variable + 1) / (2 * variable + 1),
            variable=variable,
            lower=sp.Integer(0),
            upper=sp.oo,
        ),
        right=sp.atan(generic),
    )
    return (
        BackendDerivationStep(
            rule="Apply the Gregory-Leibniz arctangent series",
            before=BackendSigma(
                expression=expression,
                variable=variable,
                lower=lower,
                upper=upper,
            ),
            after=result,
            explanation="Set x = 1 in the arctangent power series, so arctan(1) = pi/4.",
            verification_method=VerificationMethod.BACKEND_IDENTITY,
            verification_detail="The convergent endpoint value of the arctangent series applies.",
            notes=(BackendMathNote(label="Arctangent series", expression=identity),),
        ),
    )


def _derive_mercator_log_series(
    expression: sp.Basic,
    variable: sp.Symbol,
    lower: sp.Basic,
    upper: sp.Basic,
    result: sp.Basic,
) -> tuple[BackendDerivationStep, ...]:
    """Sum c*r^k/k from k=1..oo using the Mercator series -c*ln(1 - r)."""
    if lower != sp.Integer(1) or upper != sp.oo:
        return ()
    scaled = sp.cancel(expression * variable)
    if scaled.is_Add:
        return ()
    ratio: sp.Basic = sp.Integer(1)
    amplitude: sp.Basic = sp.Integer(1)
    found_power = False
    for factor in scaled.as_ordered_factors():
        if not factor.has(variable):
            amplitude *= factor
            continue
        match = _variable_power(factor, variable)
        if match is None:
            return ()
        base, exponent = match
        slope = sp.diff(exponent, variable)
        shift_const = sp.expand(exponent - slope * variable)
        if slope.has(variable) or slope == sp.Integer(0) or shift_const.has(variable):
            return ()
        ratio *= base**slope
        amplitude *= base**shift_const
        found_power = True
    if not found_power:
        return ()
    ratio = sp.simplify(ratio)
    amplitude = sp.simplify(amplitude)
    converges_open = sp.simplify(sp.Lt(sp.Abs(ratio), sp.Integer(1))) is sp.true
    if not converges_open:
        return ()
    expected = sp.simplify(-amplitude * sp.log(sp.Integer(1) - ratio))
    if sp.simplify(expected - result) != sp.Integer(0):
        return ()
    generic_ratio = sp.Symbol("r", real=True)
    identity = BackendIdentity(
        left=BackendSigma(
            expression=generic_ratio**variable / variable,
            variable=variable,
            lower=sp.Integer(1),
            upper=sp.oo,
        ),
        right=-sp.log(sp.Integer(1) - generic_ratio),
    )
    condition_expr: sp.Basic = sp.Lt(sp.Abs(generic_ratio), sp.Integer(1))
    notes = [
        BackendMathNote(label="Mercator series", expression=identity),
        BackendMathNote(
            label="Common ratio",
            expression=BackendIdentity(left=generic_ratio, right=ratio),
        ),
        BackendMathNote(label="Convergence condition", expression=condition_expr),
    ]
    if amplitude != sp.Integer(1):
        notes.append(
            BackendMathNote(
                label="Outside factor",
                expression=BackendIdentity(left=sp.Symbol("c", real=True), right=amplitude),
            )
        )
    return (
        BackendDerivationStep(
            rule="Apply the Mercator logarithmic power series",
            before=BackendSigma(
                expression=expression,
                variable=variable,
                lower=lower,
                upper=upper,
            ),
            after=result,
            explanation=(
                "Substitute the ratio r into the Mercator power series "
                "Sum(r^k / k, k=1..oo) = -ln(1 - r) and simplify the logarithm."
            ),
            verification_method=VerificationMethod.BACKEND_IDENTITY,
            verification_detail="The Mercator series evaluates the convergent logarithmic sum.",
            notes=tuple(notes),
        ),
    )


CLOSED_FORM_SUM_STRATEGIES = (
    _derive_p_series,
    _derive_shifted_p_series,
    _derive_even_odd_p_series,
    _derive_geometric_series,
    _derive_differentiated_geometric_series,
    _derive_second_moment_geometric_series,
    _derive_telescoping_rational_sum,
    _derive_gregory_leibniz_series,
    _derive_mercator_log_series,
)
