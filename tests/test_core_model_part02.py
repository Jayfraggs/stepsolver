from stepsolver import (
    DomainContext,
    ExactResult,
    ExplanationCompleteness,
    SolveOptions,
    UnsolvedResult,
    VerificationMethod,
    parse,
    solve_payload,
)


def test_solve_options_and_domain_context_are_available() -> None:
    options = SolveOptions(mode="FULL", precision=12, time_budget_ms=250)
    assert options.mode == "FULL"
    assert options.precision == 12
    assert options.time_budget_ms == 250

    context = DomainContext()
    context = context.with_restriction("x != 1")
    assert "x != 1" in context.restrictions


def test_unsolved_result_and_payload_expose_reason_code_and_explanation_status() -> None:
    result = UnsolvedResult(
        query=parse("solve(x^2 = 1, x)"),
        reason="unsupported function",
        steps=(),
        reason_code="unsupported_function",
    )
    payload = solve_payload(result)

    assert result.reason_code == "unsupported_function"
    assert payload.reason_code == "unsupported_function"
    assert payload.explanation_completeness == ExplanationCompleteness.partial


def test_verification_method_has_numeric_sampling() -> None:
    assert VerificationMethod.NUMERIC_SAMPLING.value == "numeric sampling"


def test_exact_result_remains_compatible() -> None:
    result = ExactResult(query=parse("solve(x^2 = 4, x)"), value=(), steps=())
    assert result.query.operation.value == "solve"
