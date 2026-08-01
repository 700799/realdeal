"""Tests for realdeal.confidence."""

from realdeal.confidence import compute_confidence
from realdeal.models import PipelineStepResult, StepStatus


def _step(
    name: str, status: StepStatus, data: dict[str, object] | None = None
) -> PipelineStepResult:
    return PipelineStepResult(
        name=name,
        status=status,
        detail="",
        duration_seconds=0.0,
        data=data or {},
    )


def test_empty_step_list_returns_zero() -> None:
    assert compute_confidence([]) == 0.0


def test_all_skipped_returns_zero() -> None:
    steps = [_step("sandbox_execution", StepStatus.SKIPPED_NOT_IMPLEMENTED)]
    assert compute_confidence(steps) == 0.0


def test_all_passed_returns_one() -> None:
    steps = [
        _step("execute_llm", StepStatus.PASSED),
        _step("syntax_check", StepStatus.PASSED),
        _step("lint_check", StepStatus.PASSED, {"error_count": 0, "warning_count": 0}),
    ]
    assert compute_confidence(steps) == 1.0


def test_syntax_failure_lowers_score() -> None:
    steps = [
        _step("execute_llm", StepStatus.PASSED),
        _step("syntax_check", StepStatus.FAILED),
    ]
    # weight: execute_llm=1.0 (earned), syntax_check=2.0 (not earned) -> 1/3
    assert compute_confidence(steps) == 1.0 / 3.0


def test_lint_warning_only_gets_partial_credit() -> None:
    steps = [
        _step("execute_llm", StepStatus.PASSED),
        _step("syntax_check", StepStatus.PASSED),
        _step(
            "lint_check",
            StepStatus.FAILED,
            {"error_count": 0, "warning_count": 1},
        ),
    ]
    total_weight = 1.0 + 2.0 + 1.5
    earned = 1.0 + 2.0 + 1.5 * 0.5
    assert compute_confidence(steps) == earned / total_weight


def test_lint_error_tier_gets_zero_credit() -> None:
    steps = [
        _step("execute_llm", StepStatus.PASSED),
        _step("syntax_check", StepStatus.PASSED),
        _step(
            "lint_check",
            StepStatus.FAILED,
            {"error_count": 1, "warning_count": 0},
        ),
    ]
    total_weight = 1.0 + 2.0 + 1.5
    earned = 1.0 + 2.0
    assert compute_confidence(steps) == earned / total_weight


def test_skipped_steps_excluded_from_denominator() -> None:
    without_skips = [_step("execute_llm", StepStatus.PASSED)]
    with_skips = [
        _step("execute_llm", StepStatus.PASSED),
        _step("sandbox_execution", StepStatus.SKIPPED_NOT_IMPLEMENTED),
        _step("unit_tests", StepStatus.SKIPPED_NOT_IMPLEMENTED),
        _step("fact_verification", StepStatus.SKIPPED_NOT_IMPLEMENTED),
    ]
    assert compute_confidence(without_skips) == compute_confidence(with_skips)


def test_unrecognized_step_name_uses_default_weight() -> None:
    steps = [_step("some_future_step", StepStatus.PASSED)]
    assert compute_confidence(steps) == 1.0


def test_security_scan_warning_only_gets_partial_credit() -> None:
    steps = [
        _step("execute_llm", StepStatus.PASSED),
        _step("syntax_check", StepStatus.PASSED),
        _step(
            "security_scan",
            StepStatus.FAILED,
            {"error_count": 0, "warning_count": 1},
        ),
    ]
    total_weight = 1.0 + 2.0 + 2.0
    earned = 1.0 + 2.0 + 2.0 * 0.5
    assert compute_confidence(steps) == earned / total_weight


def test_security_scan_error_tier_gets_zero_credit() -> None:
    steps = [
        _step("execute_llm", StepStatus.PASSED),
        _step("syntax_check", StepStatus.PASSED),
        _step(
            "security_scan",
            StepStatus.FAILED,
            {"error_count": 1, "warning_count": 0},
        ),
    ]
    total_weight = 1.0 + 2.0 + 2.0
    earned = 1.0 + 2.0
    assert compute_confidence(steps) == earned / total_weight
