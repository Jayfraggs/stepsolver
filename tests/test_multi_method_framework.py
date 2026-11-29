import pytest

from stepsolver import (
    ExactResult,
    MethodRegistry,
    MethodTitle,
    Solver,
    parse,
)


def test_quadratic_methods_are_registered_and_verified() -> None:
    solver = Solver()
    query = parse("solve(x^2 - 5*x + 6 = 0, x)")
    registry = MethodRegistry.with_defaults()

    methods = registry.applicable_methods(query)
    ids = {item.id for item in methods}
    assert "quadratic-factoring" in ids
    assert "quadratic-formula" in ids

    for method in methods:
        derivation = registry.derive(query, method.id)
        assert derivation.steps


def test_registered_quadratic_methods_agree() -> None:
    registry = MethodRegistry.with_defaults()
    query = parse("solve(x^2 - 5*x + 6 = 0, x)")
    derivations = registry.cross_validate(query)
    assert len(derivations) == 2


def test_gcd_lcm_have_factoring_and_euclid_methods() -> None:
    registry = MethodRegistry.with_defaults()
    gcd_query = parse("gcd(48,18)")
    lcm_query = parse("lcm(48,18)")

    assert "integer-gcd-factorization" in {m.id for m in registry.applicable_methods(gcd_query)}
    assert "integer-gcd-euclid" in {m.id for m in registry.applicable_methods(gcd_query)}
    assert "integer-lcm-factorization" in {m.id for m in registry.applicable_methods(lcm_query)}


def test_solver_explain_supports_method_selection() -> None:
    solver = Solver()
    result = solver.solve("solve(x^2 - 5*x + 6 = 0, x)")
    assert isinstance(result, ExactResult)
    assert result.alternative_methods

    explained = solver.explain("solve(x^2 - 5*x + 6 = 0, x)", method="quadratic-formula")
    assert isinstance(explained, ExactResult)


def test_gcd_lcm_methods_cross_validate() -> None:
    registry = MethodRegistry.with_defaults()

    gcd_derivations = registry.cross_validate(parse("gcd(48,18)"))
    assert {item.method_id for item in gcd_derivations} == {
        "integer-gcd-factorization",
        "integer-gcd-euclid",
    }

    lcm_derivations = registry.cross_validate(parse("lcm(48,18)"))
    assert {item.method_id for item in lcm_derivations} == {
        "integer-lcm-factorization",
    }


def test_newton_is_registered_as_an_approximate_method() -> None:
    registry = MethodRegistry.with_defaults()
    query = parse("nsolve(cos(x)=x,x,0.7)")

    titles = registry.applicable_methods(query)
    assert "newton" in {item.id for item in titles}

    derivation = registry.derive(query, "newton")
    assert derivation.result.__class__.__name__ == "NumericResult"
