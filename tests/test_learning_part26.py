"""Tests for Part 26 Learning Aids: hints, error-model step checking, verified practice generation, and local SQLite progress."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from stepsolver import (
    HINT_LIBRARY,
    ExactResult,
    ProgressStore,
    Solver,
    check_step,
    format_value,
    hint,
    practice,
    practice_batch,
)
from stepsolver.learning import (
    DifficultyFeatures,
    DifficultyTier,
    PracticeTopic,
    compute_difficulty_score,
)


def test_contextual_three_level_hints_never_leak_answer_before_last_level() -> None:
    solver = Solver()
    cases = [
        ("solve(2*x + 3 = 11, x)", "4"),
        ("solve(x^2 - 5*x + 6 = 0, x)", "[x = 2, x = 3]"),
        ("factor(x^2 + 5*x + 6)", "(x + 2)*(x + 3)"),
        ("diff(x^3 + 2*x, x)", "3*x^2 + 2"),
        ("integrate(3*x^2, x)", "x^3"),
        ("limit((x^2 - 4)/(x - 2), x, 2)", "4"),
    ]
    for problem, answer_tok in cases:
        h1 = solver.hint(problem, level=1)
        h2 = solver.hint(problem, level=2)
        h3 = solver.hint(problem, level=3)
        assert h1.level == 1
        assert h1.reveals_answer is False
        assert h2.level == 2
        assert h2.reveals_answer is False
        assert h3.level == 3
        assert answer_tok not in h1.text
        assert answer_tok not in h2.text
        assert h1.text != h2.text

    # Library includes misconception-specific keys
    h_misc = hint(
        "solve(2*x + 3 = 11, x)",
        level=2,
        misconception="sign_error",
        problem_family="linear_equation",
    )
    assert "sign" in h_misc.text.lower()
    assert ("linear.isolate", "linear_equation", "*") in HINT_LIBRARY

    with pytest.raises(ValueError, match="hint level must be 1, 2, or 3"):
        hint("solve(x = 1, x)", level=4)


def test_check_step_valid_cannot_tell_and_all_five_misconception_models() -> None:
    solver = Solver()

    # Valid steps: equation, inequality, expression
    assert (
        solver.check_step("solve(2*x + 3 = 11, x)", "2*x + 3 = 11", "2*x = 8").status
        == "valid_equivalent"
    )
    assert (
        check_step("solve_inequality(-2*x <= 6, x)", "-2*x <= 6", "x >= -3").status
        == "valid_equivalent"
    )
    assert check_step("simplify(2*(x + 3))", "2*(x + 3)", "2*x + 6").status == "valid_equivalent"

    # Cannot tell on syntax error or new unbound symbols
    assert check_step("solve(x = 1, x)", "x = 1", "x = ???").status == "cannot_tell"
    assert check_step("solve(x = 1, x)", "x = 1", "x + z = 1").status == "cannot_tell"

    # 1. Sign error (equation term move & inequality flip missed)
    sig1 = solver.check_step("solve(2*x + 3 = 11, x)", "2*x + 3 = 11", "2*x = 14")
    assert sig1.status == "not_equivalent"
    assert sig1.misconception == "sign_error"
    assert sig1.hint is not None

    sig_ineq = check_step("solve_inequality(-2*x <= 6, x)", "-2*x <= 6", "x <= -3")
    assert sig_ineq.status == "not_equivalent"
    assert sig_ineq.misconception == "sign_error"

    # 2. Forgot to distribute
    dist_eq = check_step("solve(2*(x + 3) = 10, x)", "2*(x + 3) = 10", "2*x + 3 = 10")
    assert dist_eq.status == "not_equivalent"
    assert dist_eq.misconception == "forgot_to_distribute"

    dist_expr = check_step("simplify(-(x + 4))", "-(x + 4)", "-x + 4")
    assert dist_expr.status == "not_equivalent"
    assert dist_expr.misconception == "forgot_to_distribute"

    # 3. Dropped restriction (clearing denominator or simplifying removable hole without domain note)
    drop_eq = check_step("solve(x/(x - 1) = 1/(x - 1), x)", "x/(x - 1) = 1/(x - 1)", "x = 1")
    assert drop_eq.status == "not_equivalent"
    assert drop_eq.misconception == "dropped_restriction"

    drop_expr = check_step("simplify((x^2 - 4)/(x - 2))", "(x^2 - 4)/(x - 2)", "x + 2")
    assert drop_expr.status == "not_equivalent"
    assert drop_expr.misconception == "dropped_restriction"

    # 4. Squared both sides without checking (radical equation)
    sq = check_step("solve(sqrt(x + 2) = x, x)", "sqrt(x + 2) = x", "x + 2 = x^2")
    assert sq.status == "not_equivalent"
    assert sq.misconception == "squared_without_checking"

    # 5. Cancelled a term instead of a factor
    canc = check_step("simplify((x + 3)/x)", "(x + 3)/x", "1 + 3")
    assert canc.status == "not_equivalent"
    assert canc.misconception == "cancelled_term_not_factor"


@pytest.mark.parametrize(
    "topic",
    [
        "linear_equation",
        "quadratic_factoring",
        "fractions",
        "inequality",
        "derivative",
        "integral",
        "limit",
        "word_problem",
    ],
)
def test_practice_generation_seeded_verified_and_non_degenerate(topic: PracticeTopic) -> None:
    solver = Solver()
    tiers: tuple[DifficultyTier, ...] = ("easy", "medium", "hard")
    for diff in tiers:
        problems = practice_batch(
            topic,
            difficulty=diff,
            count=2,
            seed=100 + (0 if diff == "easy" else 50),
            solver=solver,
        )
        # Reproducibility with same seed
        again = practice(
            topic,
            difficulty=diff,
            seed=100 + (0 if diff == "easy" else 50),
            solver=solver,
        )
        assert problems[0] == again
        for p in problems:
            assert p.difficulty_score > 0.0
            res = solver.solve(p.query)
            assert isinstance(res, ExactResult)
            assert format_value(res.value) == p.answer_ascii
            if topic == "word_problem":
                assert p.word_problem_schema is not None
                assert "template" in p.word_problem_schema


def test_difficulty_score_monotonic_in_documented_features() -> None:
    base = DifficultyFeatures(
        coefficient_magnitude=3, expected_steps=2, method_tier=1, has_fraction=False
    )
    bigger_coeff = DifficultyFeatures(
        coefficient_magnitude=30, expected_steps=2, method_tier=1, has_fraction=False
    )
    more_steps = DifficultyFeatures(
        coefficient_magnitude=3, expected_steps=4, method_tier=1, has_fraction=False
    )
    higher_tier = DifficultyFeatures(
        coefficient_magnitude=3, expected_steps=2, method_tier=3, has_fraction=False
    )
    with_frac = DifficultyFeatures(
        coefficient_magnitude=3, expected_steps=2, method_tier=1, has_fraction=True
    )

    s_base = compute_difficulty_score(base)
    assert compute_difficulty_score(bigger_coeff) > s_base
    assert compute_difficulty_score(more_steps) > s_base
    assert compute_difficulty_score(higher_tier) > s_base
    assert compute_difficulty_score(with_frac) > s_base


def test_progress_store_mastery_repeated_errors_export_and_delete(tmp_path: Path) -> None:
    db_file = tmp_path / "progress.sqlite"
    with ProgressStore(db_file) as store:
        # Under min attempts (2 < 3) cannot claim mastery even at 100%
        store.record_attempt(
            topic_tags=["linear_equation"],
            problem_source="solve(2*x = 6, x)",
            correct=True,
            hints_used=0,
            elapsed_seconds=4.2,
        )
        store.record_attempt(
            topic_tags=["linear_equation"],
            problem_source="solve(3*x - 1 = 8, x)",
            correct=False,
            hints_used=1,
            elapsed_seconds=8.0,
            error_tag="sign_error",
        )
        early = store.mastery("linear_equation")
        assert early.attempts == 2
        assert early.mastered is False

        # Reach mastery after clean subsequent attempts
        for src in (
            "solve(4*x = 12, x)",
            "solve(5*x + 5 = 15, x)",
            "solve(x - 7 = 2, x)",
            "solve(2*x + 2 = 10, x)",
        ):
            store.record_attempt(
                topic_tags=["linear_equation"],
                problem_source=src,
                correct=True,
                hints_used=0,
                elapsed_seconds=3.5,
            )
        mastered_report = store.mastery("linear_equation")
        assert mastered_report.attempts == 6
        assert mastered_report.mastered is True

        # Repeated error aggregation
        store.record_attempt(
            topic_tags=["inequality"],
            problem_source="solve_inequality(-x <= 4, x)",
            correct=False,
            hints_used=2,
            elapsed_seconds=6.5,
            error_tag="sign_error",
        )
        errs = store.repeated_errors(min_count=2)
        assert len(errs) == 1
        assert errs[0].error_tag == "sign_error"
        assert errs[0].count == 2
        assert errs[0].topics == ("inequality", "linear_equation")

        # Export JSON determinism & structure
        exported = json.loads(store.export_json())
        assert exported["version"] == 1
        assert len(exported["attempts"]) == 7

    # Re-open persisted file and verify delete_all() removes everything
    with ProgressStore(db_file) as store2:
        assert store2.mastery("linear_equation").attempts == 6
        deleted = store2.delete_all()
        assert deleted == 7
        assert store2.mastery("linear_equation").attempts == 0
        assert json.loads(store2.export_json())["attempts"] == []


def test_learning_edge_branches_and_fallbacks() -> None:
    # Unsolved hint fallback & direct right-side term cancellation bug
    unsolved_hint = hint("solve(exp(x) + x = 5, x)", level=1)
    assert unsolved_hint.reveals_answer is False
    assert (
        check_step("simplify((3 + x)/x)", "(3 + x)/x", "3 + 1").misconception
        == "cancelled_term_not_factor"
    )

    # Constant, multi-variable, mixed relation, generic expression step checks
    assert check_step("solve(2 = 2, x)", "2 = 2", "2 = 2").status == "valid_equivalent"
    assert check_step("solve(2 = 2, x)", "2 = 2", "2 = 3").status == "not_equivalent"
    assert check_step("solve(x + y = 3, x)", "x + y = 3", "y + x = 3").status == "valid_equivalent"
    assert check_step("solve(x + y = 3, x)", "x + y = 3", "x + y = 4").status == "cannot_tell"
    assert (
        check_step("solve_inequality(x + y < 2, x)", "x + y < 2", "x + y < 3").status
        == "cannot_tell"
    )
    assert (
        check_step("solve_inequality(2*x <= 4, x)", "2*x <= 4", "x = 2").status == "not_equivalent"
    )
    assert check_step("solve(2*x = 4, x)", "2*x = 4", "x").status == "not_equivalent"
    assert check_step("simplify(x + 2)", "x + 2", "-(x + 2)").misconception == "sign_error"
    assert check_step("simplify(x + 2)", "x + 2", "x + 99").status == "not_equivalent"

    # Cover all 5 structured word-problem templates across seeds
    seen_templates: set[object] = set()
    for idx in range(25):
        wp = practice("word_problem", difficulty="medium", seed=idx)
        assert wp.word_problem_schema is not None
        seen_templates.add(wp.word_problem_schema["template"])
    assert {"speed_distance_time", "ratio", "age", "percentage", "mixture"}.issubset(seen_templates)

    # Progress validation & empty mastery
    with ProgressStore(":memory:") as store:
        assert store.mastery("unseen").attempts == 0
        with pytest.raises(ValueError, match="non-negative"):
            store.record_attempt(
                topic_tags=["algebra"], problem_source="x", correct=True, hints_used=-1
            )
