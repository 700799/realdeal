"""Human-readable rendering of verification reports."""

from __future__ import annotations

from realdeal.models import StepStatus, VerificationReport

_STATUS_MARKS = {
    StepStatus.PASSED: "PASS",
    StepStatus.FAILED: "FAIL",
    StepStatus.SKIPPED_NOT_IMPLEMENTED: "SKIP",
}


def render_report(report: VerificationReport) -> str:
    """Render ``report`` as a human-readable multi-line summary."""
    lines = [
        f"realdeal verification: {'SUCCEEDED' if report.succeeded else 'FAILED'}",
        f"  input:            {report.request.prompt}",
        f"  final state:      {report.final_state.value}",
        f"  confidence score: {report.confidence_score:.2f}",
        f"  attempts:         {len(report.attempts)}",
        f"  total duration:   {report.total_duration_seconds:.2f}s",
    ]
    for attempt in report.attempts:
        lines.append(
            f"  attempt {attempt.attempt_number} (confidence {attempt.confidence_score:.2f}):"
        )
        for step in attempt.steps:
            mark = _STATUS_MARKS[step.status]
            lines.append(f"    [{mark}] {step.name}: {step.detail}")
    if report.warnings:
        lines.append("  warnings:")
        lines.extend(f"    - {warning}" for warning in report.warnings)
    return "\n".join(lines)


__all__ = ["render_report"]
