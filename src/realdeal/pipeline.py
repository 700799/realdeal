"""Verification pipeline orchestrator.

Drives the state machine through Parse Request -> Build Verification Plan
-> Execute LLM -> Validate Output -> Static Analysis -> Confidence Score
-> Retry? -> Return Report, per REALDEAL_SPEC.md's Program Flow. Stages not
yet implemented (Sandbox Execution, Unit Tests, Fact/Citation/Consistency
Verification) are recorded as explicit SKIPPED_NOT_IMPLEMENTED steps on
every attempt rather than silently omitted.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime

from realdeal.adapters import LLMAdapter, LLMResponse, get_adapter
from realdeal.confidence import compute_confidence
from realdeal.models import (
    AttemptRecord,
    PipelineStepResult,
    StepStatus,
    VerificationPlan,
    VerificationReport,
    VerificationRequest,
    VerificationState,
)
from realdeal.state_machine import VerificationStateMachine
from realdeal.validation import run_lint_check, run_security_scan, run_syntax_check

CONFIDENCE_THRESHOLD = 0.75

# (step_name, target_milestone) for every spec pipeline stage not yet
# implemented. Always recorded as skipped in this milestone, independent of
# the request's flags - only the recorded detail message reflects whether
# the corresponding flag was requested.
_SKIPPED_STEPS: tuple[tuple[str, int], ...] = (
    ("sandbox_execution", 4),
    ("unit_tests", 4),
    ("fact_verification", 6),
    ("citation_verification", 6),
    ("consistency_check", 6),
)

_REQUEST_FLAG_FOR_STEP: dict[str, str] = {
    "unit_tests": "run_tests",
    "fact_verification": "verify_facts",
    "citation_verification": "verify_citations",
}


def build_plan(request: VerificationRequest) -> VerificationPlan:
    """Build Verification Plan stage: decide which steps run vs. are skipped."""
    return VerificationPlan(
        request=request,
        steps_to_run=["execute_llm", "syntax_check", "lint_check", "security_scan"],
        steps_skipped=[name for name, _ in _SKIPPED_STEPS],
    )


def _skipped_step_result(
    name: str, milestone: int, request: VerificationRequest
) -> PipelineStepResult:
    flag_name = _REQUEST_FLAG_FOR_STEP.get(name)
    requested = bool(flag_name and getattr(request, flag_name))
    if requested:
        detail = f"Requested but not implemented until Milestone {milestone}."
    else:
        detail = f"Not requested; not implemented until Milestone {milestone} regardless."
    return PipelineStepResult(
        name=name,
        status=StepStatus.SKIPPED_NOT_IMPLEMENTED,
        detail=detail,
        duration_seconds=0.0,
    )


def _execute_llm_step(response: LLMResponse) -> PipelineStepResult:
    if response.succeeded:
        return PipelineStepResult(
            name="execute_llm",
            status=StepStatus.PASSED,
            detail=f"Adapter {response.model!r} returned output.",
            duration_seconds=0.0,
        )
    return PipelineStepResult(
        name="execute_llm",
        status=StepStatus.FAILED,
        detail=response.error or "LLM adapter reported failure with no error message.",
        duration_seconds=0.0,
    )


def run_pipeline(
    request: VerificationRequest, adapter_override: LLMAdapter | None = None
) -> VerificationReport:
    """Execute the full realdeal verification pipeline for ``request``.

    ``adapter_override`` supplies an adapter instance directly, bypassing
    :func:`realdeal.adapters.get_adapter`. It is a first-class extension
    point: :func:`realdeal.api.verify_code` uses it to run the pipeline
    over a ``PassthroughAdapter`` wrapping caller-supplied code, and tests
    use it to inject adapters that return broken output.
    """
    pipeline_start = time.monotonic()
    state_machine = VerificationStateMachine()
    state_machine.transition(VerificationState.PLANNING)
    plan = build_plan(request)
    state_machine.transition(VerificationState.EXECUTING)

    warnings: list[str] = []
    adapter = adapter_override if adapter_override is not None else get_adapter(request.llm)
    if adapter_override is None and request.llm == "claude":
        warnings.append(
            "llm='claude' requested but no real Anthropic adapter is implemented in "
            "this milestone; using deterministic MockAdapter."
        )

    attempts: list[AttemptRecord] = []
    max_attempts = request.retries + 1
    final_score = 0.0

    for attempt_number in range(1, max_attempts + 1):
        attempt_start = datetime.now(UTC)
        state_before = state_machine.state
        step_results: list[PipelineStepResult] = []

        llm_response = adapter.generate(request.prompt)
        step_results.append(_execute_llm_step(llm_response))
        state_machine.transition(VerificationState.VERIFYING)

        if llm_response.succeeded:
            step_results.append(run_syntax_check(llm_response.text))
            step_results.append(run_lint_check(llm_response.text))
            step_results.append(run_security_scan(llm_response.text))

        for name, milestone in _SKIPPED_STEPS:
            step_results.append(_skipped_step_result(name, milestone, request))

        score = compute_confidence(step_results)
        final_score = score

        syntax_failed = any(
            step.name == "syntax_check" and step.status == StepStatus.FAILED
            for step in step_results
        )
        hard_failure = (not llm_response.succeeded) or syntax_failed
        succeeded_this_attempt = score >= CONFIDENCE_THRESHOLD and not hard_failure
        is_last_attempt = attempt_number == max_attempts

        if succeeded_this_attempt:
            state_after = VerificationState.SUCCEEDED
        elif is_last_attempt:
            state_after = VerificationState.FAILED
        else:
            state_after = VerificationState.RETRYING
        state_machine.transition(state_after)

        attempts.append(
            AttemptRecord(
                attempt_number=attempt_number,
                state_before=state_before,
                llm_output=llm_response.text if llm_response.succeeded else None,
                steps=step_results,
                confidence_score=score,
                state_after=state_after,
                started_at=attempt_start,
                finished_at=datetime.now(UTC),
            )
        )

        if state_after != VerificationState.RETRYING:
            break
        state_machine.transition(VerificationState.EXECUTING)

    return VerificationReport(
        request=request,
        plan=plan,
        final_state=state_machine.state,
        attempts=attempts,
        confidence_score=final_score,
        succeeded=state_machine.state == VerificationState.SUCCEEDED,
        warnings=warnings,
        total_duration_seconds=time.monotonic() - pipeline_start,
    )


__all__ = ["build_plan", "run_pipeline", "CONFIDENCE_THRESHOLD"]
