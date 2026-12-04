"""Independent verification of backend results."""

import sympy as sp

from stepsolver.ast import (
    Operation,
    Query,
)
from stepsolver.domain_rules import verify_antiderivative_on_real_intervals
from stepsolver.errors import BackendError
from stepsolver.integrals_table import positive_param_assumptions
from stepsolver.results import (
    Verification,
    VerificationMethod,
)
from stepsolver.sign_rules import differentiate_with_sign
from stepsolver.sympy_conversion import SympyConverter
from stepsolver.sympy_equivalence import expressions_equivalent
from stepsolver.sympy_support import (
    differentiates_on_real_intervals,
    expect_integer,
)


class SympyVerifier:
    """Verify exact backend results against the original query."""

    def __init__(self, converter: SympyConverter) -> None:
        """Use the supplied converter to reconstruct expected backend values."""
        self._converter = converter

    def verify_result(self, query: Query, backend_value: object) -> Verification:
        """Verify a backend result using an operation-appropriate method."""
        operation = query.operation
        if operation in {
            Operation.SIMPLIFY,
            Operation.EXPAND,
            Operation.FACTOR,
            Operation.CANCEL,
            Operation.APART,
        }:
            if not isinstance(backend_value, sp.Basic):
                raise BackendError("algebraic verification requires a scalar result")
            original = self._converter.to_sympy(query.arguments[0])
            if not expressions_equivalent(original, backend_value):
                raise BackendError("the algebraic result failed symbolic equivalence verification")
            return Verification(
                method=VerificationMethod.SYMBOLIC_EQUIVALENCE,
                detail="Simplifying the difference between both expressions produced zero.",
            )
        if operation is Operation.DIFFERENTIATE:
            if not isinstance(backend_value, sp.Basic):
                raise BackendError("derivative verification requires a scalar result")
            order = (
                expect_integer(query.arguments[2], role="derivative order")
                if len(query.arguments) == 3
                else 1
            )
            expr = self._converter.to_sympy(query.arguments[0])
            var = self._converter.to_sympy(query.arguments[1])
            expected = (
                differentiate_with_sign(expr, var, order)
                if isinstance(var, sp.Symbol)
                else sp.diff(expr, var, order)
            )
            if not expressions_equivalent(expected, backend_value):
                raise BackendError("the derivative result failed symbolic verification")
            return Verification(
                method=VerificationMethod.DIFFERENTIATION,
                detail="Recomputing the derivative and simplifying the difference produced zero.",
            )
        if operation is Operation.INTEGRATE and len(query.arguments) == 2:
            if not isinstance(backend_value, sp.Basic):
                raise BackendError("antiderivative verification requires a scalar result")
            return self._verify_indefinite_integral(query, backend_value)
        if operation in {
            Operation.GCD,
            Operation.LCM,
            Operation.IS_PRIME,
            Operation.PRIME_FACTORS,
            Operation.BINOMIAL,
            Operation.PERMUTATIONS,
            Operation.COMBINATIONS,
        }:
            return Verification(
                method=VerificationMethod.EXACT_ARITHMETIC,
                detail="The operation was evaluated using exact integer arithmetic.",
            )
        return Verification(
            method=VerificationMethod.BACKEND_IDENTITY,
            detail="The exact operation completed and crossed the validated typed boundary.",
        )

    def _verify_indefinite_integral(
        self,
        query: Query,
        backend_value: sp.Basic,
    ) -> Verification:
        """Verify an antiderivative on certified real intervals or symbolically."""
        variable = self._converter.to_sympy(query.arguments[1])
        integrand = self._converter.to_sympy(query.arguments[0])
        if isinstance(variable, sp.Symbol) and integrand.free_symbols <= {variable}:
            interval_check = verify_antiderivative_on_real_intervals(
                integrand,
                backend_value,
                variable,
            )
            if interval_check is not None:
                return Verification(
                    method=VerificationMethod.DIFFERENTIATION,
                    detail=(
                        f"Differentiating this antiderivative agrees with the integrand "
                        f"across {interval_check.sample_count} certified sample points on "
                        f"{interval_check.intervals_text}."
                    ),
                )
        derivative = sp.diff(backend_value, variable)
        if not expressions_equivalent(derivative, integrand):
            if (
                isinstance(variable, sp.Symbol)
                and (integrand.free_symbols - {variable})
                and expressions_equivalent(
                    sp.diff(positive_param_assumptions(backend_value, variable), variable),
                    positive_param_assumptions(integrand, variable),
                )
            ):
                return Verification(
                    method=VerificationMethod.DIFFERENTIATION,
                    detail=(
                        "Differentiating the result recovers the integrand under the stated "
                        "positive parameter assumptions."
                    ),
                )
            if not (
                isinstance(variable, sp.Symbol)
                and variable.is_real is True
                and self._differentiates_away_from_real_poles(
                    integrand,
                    backend_value,
                    variable,
                )
            ):
                raise BackendError("the antiderivative failed differentiation verification")
            return Verification(
                method=VerificationMethod.DIFFERENTIATION,
                detail=(
                    "Differentiating the result recovers the integrand on every real "
                    "interval separated by the excluded values."
                ),
            )
        return Verification(
            method=VerificationMethod.DIFFERENTIATION,
            detail="Differentiating the result recovered the original integrand.",
        )

    @staticmethod
    def _differentiates_away_from_real_poles(
        integrand: sp.Basic,
        backend_value: sp.Basic,
        variable: sp.Symbol,
    ) -> bool:
        """Check an absolute-value antiderivative on every real pole-separated interval."""
        if not backend_value.has(sp.Abs):
            return False
        return differentiates_on_real_intervals(backend_value, integrand, variable)
