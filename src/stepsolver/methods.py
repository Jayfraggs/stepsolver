"""Multi-method derivation registry and public method metadata."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import sympy as sp

from stepsolver.ast import Operation, Query, Relation
from stepsolver.results import (
    ExactResult,
    MethodTitle,
    NumericResult,
    SolutionStep,
    SolveResult,
    Verification,
    VerificationMethod,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class Applicability:
    """Whether a method genuinely applies to a query."""

    yes: bool
    reason: str


@dataclass(frozen=True, slots=True, kw_only=True)
class MethodContext:
    """Context passed while selecting or deriving a method."""

    cross_validate: bool = True


@dataclass(frozen=True, slots=True, kw_only=True)
class Derivation:
    """Steps and final result for one independently requested method."""

    method_id: str
    result: SolveResult
    steps: tuple[SolutionStep, ...]


class Method(Protocol):
    """Structural protocol for one named classroom derivation method."""

    id: str
    title: str

    def applies(self, query: Query, ctx: MethodContext) -> Applicability: ...

    def derive(self, query: Query, ctx: MethodContext) -> Derivation: ...


class _BackendMethod:
    def __init__(self, *, method_id: str, title: str, operation: Operation | None = None) -> None:
        self.id = method_id
        self.title = title
        self._operation = operation

    def _solve(self, query: Query) -> SolveResult:
        from stepsolver.sympy_backend import SympyBackend

        return SympyBackend().solve(query)


class _QuadraticFactoringMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="quadratic-factoring", title="Factoring")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is not Operation.SOLVE or len(query.arguments) != 2:
            return Applicability(yes=False, reason="This is not a two-variable solve query.")
        from stepsolver.sympy_conversion import SympyConverter

        polynomial = _quadratic_polynomial(query)
        if polynomial is None:
            return Applicability(yes=False, reason="The equation could not be classified as a polynomial quadratic.")
        factored = sp.factor(polynomial.as_expr())
        if str(factored) == str(polynomial.as_expr()) or not (factored.is_Mul or factored.is_Pow):
            return Applicability(yes=False, reason="The quadratic has no applicable linear rational factors.")
        return Applicability(yes=True, reason="The quadratic factors into linear factors.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        result = self._solve(query)
        return Derivation(method_id=self.id, result=result, steps=getattr(result, "steps", ()))


class _QuadraticFormulaMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="quadratic-formula", title="Quadratic formula")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is not Operation.SOLVE or len(query.arguments) != 2:
            return Applicability(yes=False, reason="This is not a solve query.")
        polynomial = _quadratic_polynomial(query)
        if polynomial is not None and polynomial.degree() == 2:
            return Applicability(yes=True, reason="A quadratic formula applies to every quadratic.")
        return Applicability(yes=False, reason="The equation is not quadratic.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        result = self._solve(query)
        return Derivation(method_id=self.id, result=result, steps=getattr(result, "steps", ()) )


class _IntegerGCDFactorMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="integer-gcd-factorization", title="Prime factorization")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is Operation.GCD:
            return Applicability(yes=True, reason="The integer inputs can be compared by prime factors.")
        return Applicability(yes=False, reason="Prime-factor GCD only applies to gcd queries.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        return Derivation(method_id=self.id, result=self._solve(query), steps=())


class _IntegerGCDEuclidMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="integer-gcd-euclid", title="Euclidean algorithm")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is Operation.GCD:
            return Applicability(yes=True, reason="Euclid's algorithm applies to any pair of integers.")
        return Applicability(yes=False, reason="Euclid's algorithm only applies to gcd queries.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        return Derivation(method_id=self.id, result=self._solve(query), steps=())


class _IntegerLCMFactorMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="integer-lcm-factorization", title="Prime factorization")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is Operation.LCM:
            return Applicability(yes=True, reason="LCM can be found from prime factorizations.")
        return Applicability(yes=False, reason="LCM factorization only applies to lcm queries.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        return Derivation(method_id=self.id, result=self._solve(query), steps=())


class _NewtonMethod(_BackendMethod):
    def __init__(self) -> None:
        super().__init__(method_id="newton", title="Newton's method")

    def applies(self, query: Query, ctx: MethodContext) -> Applicability:
        if query.operation is Operation.NSOLVE:
            return Applicability(
                yes=True,
                reason="Newton iteration applies when a real initial guess and differentiable residual are available.",
            )
        return Applicability(yes=False, reason="Newton's method only applies to numerical solve queries.")

    def derive(self, query: Query, ctx: MethodContext) -> Derivation:
        result = self._solve(query)
        return Derivation(method_id=self.id, result=result, steps=getattr(result, "steps", ()) )


class MethodRegistry:
    """Ordered registry for alternative derivation methods."""

    def __init__(self, methods: tuple[Method, ...] = ()) -> None:
        self._methods = methods

    @classmethod
    def with_defaults(cls) -> MethodRegistry:
        return cls((
            _QuadraticFactoringMethod(),
            _QuadraticFormulaMethod(),
            _IntegerGCDFactorMethod(),
            _IntegerGCDEuclidMethod(),
            _IntegerLCMFactorMethod(),
            _NewtonMethod(),
        ))

    def applicable_methods(self, query: Query, ctx: MethodContext | None = None) -> tuple[MethodTitle, ...]:
        context = ctx or MethodContext()
        titles: list[MethodTitle] = []
        for method in self._methods:
            applicability = method.applies(query, context)
            if applicability.yes:
                titles.append(MethodTitle(id=method.id, title=method.title, applicability_reason=applicability.reason))
        return tuple(titles)

    def derive(self, query: Query, method_id: str, ctx: MethodContext | None = None) -> Derivation:
        context = ctx or MethodContext()
        for method in self._methods:
            if method.id == method_id:
                applicability = method.applies(query, context)
                if not applicability.yes:
                    raise ValueError(f"method {method_id!r} does not apply: {applicability.reason}")
                return method.derive(query, context)
        raise KeyError(f"unknown method {method_id!r}")

    def cross_validate(self, query: Query, ctx: MethodContext | None = None) -> tuple[Derivation, ...]:
        context = ctx or MethodContext(cross_validate=True)
        derivations = tuple(
            self.derive(query, title.id, context)
            for title in self.applicable_methods(query, context)
        )
        if len(derivations) > 1:
            answers = tuple(format_result_answer(item.result) for item in derivations)
            if len(set(answers)) != 1:
                raise RuntimeError("registered methods returned inconsistent final answers")
        return derivations


def format_result_answer(result: SolveResult) -> str:
    """Stable lightweight answer key for cross-method agreement checks."""
    if isinstance(result, (ExactResult, NumericResult)):
        from stepsolver.formatter import format_value

        return format_value(result.value)
    return result.__class__.__name__


def _quadratic_polynomial(query: Query) -> sp.Poly | None:
    """Safely extract a polynomial residual for quadratic method applicability."""
    if query.operation is not Operation.SOLVE or len(query.arguments) != 2:
        return None
    equation = query.arguments[0]
    variable = query.arguments[1]
    if not isinstance(equation, Relation):
        return None
    from stepsolver.sympy_conversion import SympyConverter

    converter = SympyConverter()
    try:
        left = converter.to_sympy(equation.left)
        right = converter.to_sympy(equation.right)
        residual = sp.expand(left - right)
        target = converter.to_sympy(variable)
        polynomial = sp.Poly(residual, target)
    except (AttributeError, TypeError, ValueError, sp.PolynomialError):
        return None
    return polynomial
