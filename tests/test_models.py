"""Tests for realdeal.models."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from realdeal.models import (
    AttemptRecord,
    PipelineStepResult,
    StepStatus,
    VerificationPlan,
    VerificationReport,
    VerificationRequest,
    VerificationState,
)


def test_verification_request_defaults() -> None:
    request = VerificationRequest(prompt="Write a Flask app")
    assert request.llm == "claude"
    assert request.run_tests is True
    assert request.verify_facts is True
    assert request.verify_citations is True
    assert request.retries == 3


def test_verification_request_negative_retries_rejected() -> None:
    with pytest.raises(ValidationError):
        VerificationRequest(prompt="x", retries=-1)


def test_verification_request_is_frozen() -> None:
    request = VerificationRequest(prompt="x")
    with pytest.raises(ValidationError):
        request.prompt = "y"  # type: ignore[misc]


def test_verification_state_enum_values() -> None:
    assert {s.value for s in VerificationState} == {
        "INITIALIZED",
        "PLANNING",
        "EXECUTING",
        "VERIFYING",
        "RETRYING",
        "FAILED",
        "SUCCEEDED",
    }


def test_step_status_enum_values() -> None:
    assert {s.value for s in StepStatus} == {
        "passed",
        "failed",
        "skipped_not_implemented",
    }


def test_pipeline_step_result_defaults() -> None:
    step = PipelineStepResult(
        name="syntax_check",
        status=StepStatus.PASSED,
        detail="ok",
        duration_seconds=0.01,
    )
    assert step.data == {}


def test_verification_plan_round_trip() -> None:
    request = VerificationRequest(prompt="x")
    plan = VerificationPlan(
        request=request,
        steps_to_run=["execute_llm", "syntax_check", "lint_check"],
        steps_skipped=["sandbox_execution"],
    )
    dumped = plan.model_dump_json()
    restored = VerificationPlan.model_validate_json(dumped)
    assert restored == plan


def test_attempt_record_and_report_construction() -> None:
    request = VerificationRequest(prompt="x")
    plan = VerificationPlan(request=request, steps_to_run=[], steps_skipped=[])
    now = datetime.now(UTC)
    attempt = AttemptRecord(
        attempt_number=1,
        state_before=VerificationState.EXECUTING,
        llm_output="print('hi')",
        steps=[],
        confidence_score=1.0,
        state_after=VerificationState.SUCCEEDED,
        started_at=now,
        finished_at=now,
    )
    report = VerificationReport(
        request=request,
        plan=plan,
        final_state=VerificationState.SUCCEEDED,
        attempts=[attempt],
        confidence_score=1.0,
        succeeded=True,
        total_duration_seconds=0.1,
    )
    assert report.warnings == []
    assert report.attempts[0].attempt_number == 1
