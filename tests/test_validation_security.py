"""Tests for realdeal.validation.security."""

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from realdeal.exceptions import ToolingError
from realdeal.models import StepStatus
from realdeal.validation.security import run_security_scan


def test_clean_code_passes_real_bandit() -> None:
    """Real (non-mocked) bandit invocation - integration check."""
    result = run_security_scan("def add(a: int, b: int) -> int:\n    return a + b\n")
    assert result.status == StepStatus.PASSED
    assert result.data["error_count"] == 0
    assert result.data["warning_count"] == 0


def test_high_severity_finding_is_error_tier() -> None:
    """subprocess with shell=True is a real HIGH-severity bandit finding (B602)."""
    code = "import subprocess\n\n\ndef f(cmd: str) -> None:\n    subprocess.call(cmd, shell=True)\n"
    result = run_security_scan(code)
    assert result.status == StepStatus.FAILED
    assert result.data["error_count"] >= 1
    test_ids = {v["test_id"] for v in result.data["violations"]}
    assert "B602" in test_ids


def test_low_severity_finding_is_warning_tier() -> None:
    """A bare assert is a real LOW-severity bandit finding (B101)."""
    result = run_security_scan("def f(x: int) -> None:\n    assert x > 0\n")
    assert result.status == StepStatus.FAILED
    assert result.data["error_count"] == 0
    assert result.data["warning_count"] >= 1
    (violation,) = result.data["violations"]
    assert violation["test_id"] == "B101"
    assert violation["severity"] == "warning"


def test_bandit_not_found_raises_tooling_error() -> None:
    with (
        patch("realdeal.validation.security.shutil.which", return_value=None),
        pytest.raises(ToolingError, match="bandit binary not found"),
    ):
        run_security_scan("x = 1\n")


def test_bandit_timeout_returns_failed_step() -> None:
    with (
        patch("realdeal.validation.security.shutil.which", return_value="/usr/bin/bandit"),
        patch(
            "realdeal.validation.security.subprocess.run",
            side_effect=subprocess.TimeoutExpired(cmd="bandit", timeout=15.0),
        ),
    ):
        result = run_security_scan("x = 1\n", timeout=15.0)
    assert result.status == StepStatus.FAILED
    assert result.data["timed_out"] is True


def test_unparseable_bandit_output_raises_tooling_error() -> None:
    fake_result = subprocess.CompletedProcess(
        args=["bandit"], returncode=1, stdout="not json", stderr=""
    )
    with (
        patch("realdeal.validation.security.shutil.which", return_value="/usr/bin/bandit"),
        patch("realdeal.validation.security.subprocess.run", return_value=fake_result),
        pytest.raises(ToolingError, match="unparseable"),
    ):
        run_security_scan("x = 1\n")


def test_temp_file_cleaned_up(tmp_path: Path) -> None:
    captured: dict[str, str] = {}

    real_run = subprocess.run

    def spy_run(args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        captured["tmp"] = args[-1]
        return real_run(args, **kwargs)  # type: ignore[call-overload]

    with patch("realdeal.validation.security.subprocess.run", side_effect=spy_run):
        run_security_scan("x = 1\n")
    assert not Path(captured["tmp"]).exists()
