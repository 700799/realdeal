"""Tests for realdeal.validation.lint."""

import subprocess
from unittest.mock import patch

import pytest

from realdeal.exceptions import ToolingError
from realdeal.models import StepStatus
from realdeal.validation.lint import run_lint_check


def test_clean_code_passes_real_ruff() -> None:
    """Real (non-mocked) ruff invocation - integration check."""
    result = run_lint_check("def f() -> int:\n    return 1\n")
    assert result.status == StepStatus.PASSED
    assert result.data["error_count"] == 0
    assert result.data["warning_count"] == 0


def test_dirty_code_fails_real_ruff() -> None:
    """Unused import is a real (non-mocked) ruff F401 violation."""
    result = run_lint_check("import os\n\n\ndef f() -> int:\n    return 1\n")
    assert result.status == StepStatus.FAILED
    assert result.data["error_count"] >= 1
    codes = {v["code"] for v in result.data["violations"]}
    assert "F401" in codes


def test_ruff_not_found_raises_tooling_error() -> None:
    with (
        patch("realdeal.validation.lint.shutil.which", return_value=None),
        pytest.raises(ToolingError, match="ruff binary not found"),
    ):
        run_lint_check("x = 1\n")


def test_ruff_timeout_returns_failed_step() -> None:
    with (
        patch("realdeal.validation.lint.shutil.which", return_value="/usr/bin/ruff"),
        patch(
            "realdeal.validation.lint.subprocess.run",
            side_effect=subprocess.TimeoutExpired(cmd="ruff", timeout=10.0),
        ),
    ):
        result = run_lint_check("x = 1\n", timeout=10.0)
    assert result.status == StepStatus.FAILED
    assert result.data["timed_out"] is True


def test_unparseable_ruff_output_raises_tooling_error() -> None:
    fake_result = subprocess.CompletedProcess(
        args=["ruff"], returncode=1, stdout="not json", stderr=""
    )
    with (
        patch("realdeal.validation.lint.shutil.which", return_value="/usr/bin/ruff"),
        patch("realdeal.validation.lint.subprocess.run", return_value=fake_result),
        pytest.raises(ToolingError, match="unparseable"),
    ):
        run_lint_check("x = 1\n")


def test_non_error_tier_violation_classified_as_warning_severity() -> None:
    """SIM108 (not E/F-prefixed) must classify as warning-tier, not error-tier."""
    code = (
        "def f(y: int) -> int:\n    if y:\n        a = 1\n    else:\n        a = 2\n    return a\n"
    )
    result = run_lint_check(code)
    assert result.status == StepStatus.FAILED
    assert result.data["error_count"] == 0
    assert result.data["warning_count"] == 1
    (violation,) = result.data["violations"]
    assert violation["code"] == "SIM108"
    assert violation["severity"] == "warning"
