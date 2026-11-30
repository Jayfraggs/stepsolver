import pytest

from stepsolver import (
    EmptySolutionSet,
    ExactResult,
    FiniteSolutionSet,
    Solver,
    UniversalSolutionSet,
)


@pytest.fixture
def solver() -> Solver:
    return Solver()


def test_identity_maps_to_universal_solution_set(solver: Solver) -> None:
    result = solver.solve("solve((x^2-1)/(x-1)=x+1,x)")
    assert isinstance(result, ExactResult)
    solution_set = result.solution_set
    assert isinstance(solution_set, UniversalSolutionSet)
    assert solution_set.exclusions


def test_contradiction_maps_to_empty_solution_set(solver: Solver) -> None:
    result = solver.solve("solve([x+y=1,x+y=2],[x,y])")
    assert isinstance(result, ExactResult)
    assert isinstance(result.solution_set, EmptySolutionSet)


def test_finite_solution_set_has_domain(solver: Solver) -> None:
    result = solver.solve("solve(x^2-5*x+6=0,x)")
    assert isinstance(result, ExactResult)
    solution_set = result.solution_set
    assert isinstance(solution_set, FiniteSolutionSet)
    assert solution_set.domain.value in {"real", "complex"}
