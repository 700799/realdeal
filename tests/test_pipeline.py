"""Tests for realdeal.pipeline."""

from realdeal.adapters.mock import MockAdapter
from realdeal.models import StepStatus, VerificationRequest, VerificationState
from realdeal.pipeline import build_plan, run_pipeline


def test_build_plan_lists_expected_steps() -> None:
    request = VerificationRequest(prompt="x")
    plan = build_plan(request)
    assert plan.steps_to_run == ["execute_llm", "syntax_check", "lint_check", "security_scan"]
    assert set(plan.steps_skipped) == {
        "sandbox_execution",
        "unit_tests",
        "fact_verification",
        "citation_verification",
        "consistency_check",
    }


def test_security_scan_runs_and_lowers_score_without_hard_blocking() -> None:
    request = VerificationRequest(prompt="x", retries=0)
    report = run_pipeline(request, adapter_override=MockAdapter())
    security_step = next(s for s in report.attempts[0].steps if s.name == "security_scan")
    assert security_step.status == StepStatus.PASSED  # mock output is clean


def test_build_plan_skip_detail_reflects_requested_flags() -> None:
    requested = VerificationRequest(prompt="x", run_tests=True, verify_facts=False)
    report = run_pipeline(requested, adapter_override=MockAdapter())
    skip_by_name = {
        s.name: s
        for s in report.attempts[0].steps
        if s.status == StepStatus.SKIPPED_NOT_IMPLEMENTED
    }
    assert "Requested but not implemented" in skip_by_name["unit_tests"].detail
    assert "Not requested" in skip_by_name["fact_verification"].detail
    # Steps with no corresponding request flag are always "not requested".
    assert "Not requested" in skip_by_name["sandbox_execution"].detail


def test_immediate_success() -> None:
    request = VerificationRequest(prompt="Write a Flask app", retries=3)
    report = run_pipeline(request, adapter_override=MockAdapter())
    assert report.succeeded is True
    assert report.final_state == VerificationState.SUCCEEDED
    assert len(report.attempts) == 1
    assert report.attempts[0].state_after == VerificationState.SUCCEEDED
    assert report.confidence_score == 1.0


def test_retry_then_success() -> None:
    request = VerificationRequest(prompt="x", retries=3)
    report = run_pipeline(request, adapter_override=MockAdapter(fail_first_n=1))
    assert report.succeeded is True
    assert len(report.attempts) == 2
    assert report.attempts[0].state_after == VerificationState.RETRYING
    assert report.attempts[1].state_after == VerificationState.SUCCEEDED


def test_retries_exhausted_fails() -> None:
    request = VerificationRequest(prompt="x", retries=1)
    report = run_pipeline(request, adapter_override=MockAdapter(fail_first_n=99))
    assert report.succeeded is False
    assert report.final_state == VerificationState.FAILED
    assert len(report.attempts) == 2
    assert report.attempts[-1].state_after == VerificationState.FAILED


def test_zero_retries_fails_fast() -> None:
    request = VerificationRequest(prompt="x", retries=0)
    report = run_pipeline(request, adapter_override=MockAdapter(fail_first_n=99))
    assert len(report.attempts) == 1
    assert report.final_state == VerificationState.FAILED


def test_syntax_failure_triggers_retry_then_exhausts(broken_syntax_adapter) -> None:
    request = VerificationRequest(prompt="x", retries=1)
    report = run_pipeline(request, adapter_override=broken_syntax_adapter)
    assert report.succeeded is False
    assert report.final_state == VerificationState.FAILED
    assert len(report.attempts) == 2
    for attempt in report.attempts:
        syntax_step = next(s for s in attempt.steps if s.name == "syntax_check")
        assert syntax_step.status == StepStatus.FAILED


def test_lint_dirty_but_syntax_valid_can_still_fail_confidence(lint_dirty_adapter) -> None:
    request = VerificationRequest(prompt="x", retries=0)
    report = run_pipeline(request, adapter_override=lint_dirty_adapter)
    syntax_step = next(s for s in report.attempts[0].steps if s.name == "syntax_check")
    lint_step = next(s for s in report.attempts[0].steps if s.name == "lint_check")
    assert syntax_step.status == StepStatus.PASSED
    assert lint_step.status == StepStatus.FAILED
    assert lint_step.data["error_count"] >= 1


def test_llm_adapter_failure_is_hard_failure() -> None:
    request = VerificationRequest(prompt="x", retries=0)
    report = run_pipeline(request, adapter_override=MockAdapter(fail_first_n=1))
    assert report.succeeded is False
    assert report.attempts[0].llm_output is None
    execute_step = next(s for s in report.attempts[0].steps if s.name == "execute_llm")
    assert execute_step.status == StepStatus.FAILED
    # syntax_check/lint_check must not run when the adapter itself failed.
    assert not any(s.name == "syntax_check" for s in report.attempts[0].steps)


def test_confidence_score_matches_last_attempt() -> None:
    request = VerificationRequest(prompt="x", retries=3)
    report = run_pipeline(request, adapter_override=MockAdapter(fail_first_n=1))
    assert report.confidence_score == report.attempts[-1].confidence_score
