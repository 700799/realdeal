"""Confidence engine.

Computes a deterministic 0.0-1.0 confidence score from the pipeline steps
that actually ran for one attempt. Steps skipped as not-yet-implemented are
excluded entirely - never rewarded, never penalized.

This is a deliberately simple, fully-documented stand-in for the Rust
confidence engine planned for Milestone 5 (see docs/adr/0001). The function
is pure (no I/O, no hidden state) so it is trivially unit-testable and can
later be swapped for a PyO3-backed implementation without touching callers.
"""

from __future__ import annotations

from realdeal.models import PipelineStepResult, StepStatus

_DEFAULT_WEIGHT = 1.0

_STEP_WEIGHTS: dict[str, float] = {
    "execute_llm": 1.0,
    "syntax_check": 2.0,
    "lint_check": 1.5,
    "security_scan": 2.0,
}

# Steps whose FAILED results carry {error_count, warning_count} data and
# earn partial credit when every finding is warning-tier.
_SEVERITY_SCORED_STEPS = frozenset({"lint_check", "security_scan"})

# Fraction of a severity-scored step's weight awarded when every reported
# finding is warning-tier (no error-tier findings at all).
_WARNING_ONLY_CREDIT = 0.5


def _weight_for(step: PipelineStepResult) -> float:
    return _STEP_WEIGHTS.get(step.name, _DEFAULT_WEIGHT)


def _credit_for(step: PipelineStepResult) -> float:
    weight = _weight_for(step)
    if step.status == StepStatus.PASSED:
        return weight
    if step.status != StepStatus.FAILED:
        return 0.0
    if step.name in _SEVERITY_SCORED_STEPS:
        error_count = step.data.get("error_count", 0)
        warning_count = step.data.get("warning_count", 0)
        if error_count == 0 and warning_count:
            return weight * _WARNING_ONLY_CREDIT
    return 0.0


def compute_confidence(step_results: list[PipelineStepResult]) -> float:
    """Compute a 0.0-1.0 confidence score from ``step_results``.

    Steps with ``status == StepStatus.SKIPPED_NOT_IMPLEMENTED`` are excluded
    from both the numerator and the denominator. If there are no scored
    steps at all, returns ``0.0`` (no signal is treated conservatively, not
    as full confidence).
    """
    scored_steps = [s for s in step_results if s.status != StepStatus.SKIPPED_NOT_IMPLEMENTED]
    total_weight = sum(_weight_for(s) for s in scored_steps)
    if total_weight == 0.0:
        return 0.0
    earned_weight = sum(_credit_for(s) for s in scored_steps)
    return earned_weight / total_weight


__all__ = ["compute_confidence"]
