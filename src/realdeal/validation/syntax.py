"""ast-based syntax validation."""

from __future__ import annotations

import ast
import time

from realdeal.models import PipelineStepResult, StepStatus

STEP_NAME = "syntax_check"


def run_syntax_check(code: str) -> PipelineStepResult:
    """Parse ``code`` with :func:`ast.parse` and report the result."""
    start = time.monotonic()
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return PipelineStepResult(
            name=STEP_NAME,
            status=StepStatus.FAILED,
            detail=f"SyntaxError: {exc.msg} at line {exc.lineno}",
            duration_seconds=time.monotonic() - start,
            data={"lineno": exc.lineno, "offset": exc.offset, "msg": exc.msg},
        )
    return PipelineStepResult(
        name=STEP_NAME,
        status=StepStatus.PASSED,
        detail="Code parsed successfully via ast.parse",
        duration_seconds=time.monotonic() - start,
    )


__all__ = ["run_syntax_check"]
