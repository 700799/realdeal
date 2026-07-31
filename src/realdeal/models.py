"""Typed data models for the realdeal verification pipeline."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class VerificationState(StrEnum):
    """States of the verification state machine.

    INITIALIZED -> PLANNING -> EXECUTING -> VERIFYING
    -> (FAILED | SUCCEEDED | RETRYING -> EXECUTING -> VERIFYING ...)
    """

    INITIALIZED = "INITIALIZED"
    PLANNING = "PLANNING"
    EXECUTING = "EXECUTING"
    VERIFYING = "VERIFYING"
    RETRYING = "RETRYING"
    FAILED = "FAILED"
    SUCCEEDED = "SUCCEEDED"


class StepStatus(StrEnum):
    """Outcome of a single pipeline step for one attempt."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED_NOT_IMPLEMENTED = "skipped_not_implemented"


class VerificationRequest(BaseModel):
    """Parsed and validated input to :func:`realdeal.verify`."""

    model_config = ConfigDict(frozen=True)

    prompt: str
    llm: str = "claude"
    run_tests: bool = True
    verify_facts: bool = True
    verify_citations: bool = True
    retries: int = Field(default=3, ge=0)


class VerificationPlan(BaseModel):
    """Output of the "Build Verification Plan" pipeline stage.

    ``steps_skipped`` always includes every pipeline stage this milestone
    does not implement yet, regardless of the request's flag values -
    only the recorded detail differs between "requested but not
    implemented" and "not requested, not implemented".
    """

    model_config = ConfigDict(frozen=True)

    request: VerificationRequest
    steps_to_run: list[str]
    steps_skipped: list[str]


class PipelineStepResult(BaseModel):
    """Result of a single verification step within one attempt."""

    model_config = ConfigDict(frozen=True)

    name: str
    status: StepStatus
    detail: str
    duration_seconds: float
    data: dict[str, object] = Field(default_factory=dict)


class AttemptRecord(BaseModel):
    """Full record of one execute-verify attempt."""

    model_config = ConfigDict(frozen=True)

    attempt_number: int
    state_before: VerificationState
    llm_output: str | None
    steps: list[PipelineStepResult]
    confidence_score: float
    state_after: VerificationState
    started_at: datetime
    finished_at: datetime


class VerificationReport(BaseModel):
    """Final, typed report returned by :func:`realdeal.verify`."""

    model_config = ConfigDict(frozen=True)

    request: VerificationRequest
    plan: VerificationPlan
    final_state: VerificationState
    attempts: list[AttemptRecord]
    confidence_score: float
    succeeded: bool
    warnings: list[str] = Field(default_factory=list)
    total_duration_seconds: float


__all__ = [
    "VerificationState",
    "StepStatus",
    "VerificationRequest",
    "VerificationPlan",
    "PipelineStepResult",
    "AttemptRecord",
    "VerificationReport",
]
