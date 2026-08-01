"""Tests for realdeal.validation.syntax."""

from realdeal.models import StepStatus
from realdeal.validation.syntax import run_syntax_check


def test_valid_code_passes() -> None:
    result = run_syntax_check("def f() -> int:\n    return 1\n")
    assert result.status == StepStatus.PASSED
    assert result.name == "syntax_check"
    assert result.data == {}


def test_broken_syntax_fails_with_details() -> None:
    result = run_syntax_check("def f(:\n    return 1\n")
    assert result.status == StepStatus.FAILED
    assert "SyntaxError" in result.detail
    assert result.data["lineno"] == 1
    assert result.data["msg"] is not None


def test_empty_string_is_valid_python() -> None:
    result = run_syntax_check("")
    assert result.status == StepStatus.PASSED
