from stepsolver import ExactResult, SolveOptions, Solver, solve_payload


def test_preview_and_explain_are_available() -> None:
    solver = Solver()
    preview = solver.preview("solve(x^2 = 4, x)")
    assert preview.status == "exact"
    assert preview.result_latex
    assert preview.reason is None

    explained = solver.explain("solve(x^2 = 4, x)")
    assert isinstance(explained, ExactResult)
    assert preview.result_latex == solve_payload(explained).result_latex

    result = solver.solve("solve(x^2 = 4, x)", options=SolveOptions(mode="RESULT_ONLY"))
    assert isinstance(result, ExactResult)
