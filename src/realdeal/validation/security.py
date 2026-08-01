"""bandit-based static security scanning of verified code.

bandit performs static analysis only - the scanned code is never executed -
so this stage does not require the sandbox planned for later milestones.
"""

from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404
import tempfile
import time
from pathlib import Path

from realdeal.exceptions import ToolingError
from realdeal.models import PipelineStepResult, StepStatus

STEP_NAME = "security_scan"

_ERROR_TIER_SEVERITIES = frozenset({"MEDIUM", "HIGH"})


def run_security_scan(code: str, timeout: float = 15.0) -> PipelineStepResult:
    """Run ``bandit`` against ``code`` (via a temp file) and report the result."""
    start = time.monotonic()
    bandit_path = shutil.which("bandit")
    if bandit_path is None:
        raise ToolingError("bandit binary not found on PATH")

    tmp = tempfile.NamedTemporaryFile(  # noqa: SIM115
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    )
    try:
        tmp.write(code)
        tmp.close()
        try:
            # bandit_path is resolved via shutil.which and the argv is a
            # fixed list (shell=False); no untrusted input reaches a shell.
            result = subprocess.run(  # nosec B603
                [bandit_path, "-f", "json", "-q", tmp.name],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return PipelineStepResult(
                name=STEP_NAME,
                status=StepStatus.FAILED,
                detail=f"bandit scan timed out after {timeout}s",
                duration_seconds=time.monotonic() - start,
                data={"timed_out": True},
            )
    finally:
        Path(tmp.name).unlink(missing_ok=True)

    try:
        report = json.loads(result.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise ToolingError(
            f"bandit produced unparseable output (exit={result.returncode}): {exc}"
        ) from exc

    findings = [
        {
            "test_id": f.get("test_id"),
            "issue_text": f.get("issue_text"),
            "line": f.get("line_number"),
            "issue_severity": f.get("issue_severity"),
            "severity": (
                "error" if f.get("issue_severity") in _ERROR_TIER_SEVERITIES else "warning"
            ),
        }
        for f in report.get("results", [])
    ]
    error_count = sum(1 for f in findings if f["severity"] == "error")
    warning_count = sum(1 for f in findings if f["severity"] == "warning")

    duration = time.monotonic() - start
    if not findings:
        return PipelineStepResult(
            name=STEP_NAME,
            status=StepStatus.PASSED,
            detail="bandit reported zero security findings",
            duration_seconds=duration,
            data={"violations": [], "error_count": 0, "warning_count": 0},
        )
    return PipelineStepResult(
        name=STEP_NAME,
        status=StepStatus.FAILED,
        detail=f"bandit reported {len(findings)} security finding(s)",
        duration_seconds=duration,
        data={
            "violations": findings,
            "error_count": error_count,
            "warning_count": warning_count,
        },
    )


__all__ = ["run_security_scan"]
