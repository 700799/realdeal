"""ruff-based static analysis (lint) validation."""

from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404
import time

from realdeal.exceptions import ToolingError
from realdeal.models import PipelineStepResult, StepStatus

STEP_NAME = "lint_check"

# Ruff rule-code prefixes treated as hard/error-tier for confidence scoring
# (see realdeal.confidence); everything else is treated as warning-tier.
_ERROR_TIER_PREFIXES = ("E", "F")


def _severity_for_code(code: str) -> str:
    return "error" if code.startswith(_ERROR_TIER_PREFIXES) else "warning"


def run_lint_check(code: str, timeout: float = 10.0) -> PipelineStepResult:
    """Run ``ruff check`` against ``code`` (fed via stdin) and report the result."""
    start = time.monotonic()
    ruff_path = shutil.which("ruff")
    if ruff_path is None:
        raise ToolingError("ruff binary not found on PATH")

    try:
        # ruff_path is resolved via shutil.which and the argv is a fixed list
        # (shell=False); no untrusted input reaches the shell.
        result = subprocess.run(  # nosec B603
            [
                ruff_path,
                "check",
                "--output-format=json",
                "--stdin-filename=generated.py",
                "-",
            ],
            input=code,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return PipelineStepResult(
            name=STEP_NAME,
            status=StepStatus.FAILED,
            detail=f"ruff check timed out after {timeout}s",
            duration_seconds=time.monotonic() - start,
            data={"timed_out": True},
        )

    try:
        raw_violations = json.loads(result.stdout or "[]")
    except json.JSONDecodeError as exc:
        raise ToolingError(
            f"ruff produced unparseable output (exit={result.returncode}): {exc}"
        ) from exc

    violations = [
        {
            "code": v.get("code"),
            "message": v.get("message"),
            "line": (v.get("location") or {}).get("row"),
            "severity": _severity_for_code(v.get("code") or ""),
        }
        for v in raw_violations
    ]
    error_count = sum(1 for v in violations if v["severity"] == "error")
    warning_count = sum(1 for v in violations if v["severity"] == "warning")

    duration = time.monotonic() - start
    if not violations:
        return PipelineStepResult(
            name=STEP_NAME,
            status=StepStatus.PASSED,
            detail="ruff reported zero violations",
            duration_seconds=duration,
            data={"violations": [], "error_count": 0, "warning_count": 0},
        )
    return PipelineStepResult(
        name=STEP_NAME,
        status=StepStatus.FAILED,
        detail=f"ruff reported {len(violations)} violation(s)",
        duration_seconds=duration,
        data={
            "violations": violations,
            "error_count": error_count,
            "warning_count": warning_count,
        },
    )


__all__ = ["run_lint_check"]
