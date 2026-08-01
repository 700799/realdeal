"""End-to-end tests for the public realdeal.verify_code API."""

from __future__ import annotations

from realdeal import StepStatus, VerificationState, verify_code


def test_valid_code_succeeds_single_attempt() -> None:
    report = verify_code("def add(a: int, b: int) -> int:\n    return a + b\n")
    assert report.succeeded is True
    assert report.final_state == VerificationState.SUCCEEDED
    assert len(report.attempts) == 1
    assert report.warnings == []
    assert report.request.llm == "direct"


def test_broken_syntax_fails_without_retry() -> None:
    report = verify_code("def f(:\n    pass\n")
    assert report.succeeded is False
    assert report.final_state == VerificationState.FAILED
    assert len(report.attempts) == 1  # retries=0 by construction


def test_insecure_code_flagged_by_security_scan() -> None:
    code = "import subprocess\n\n\ndef f(cmd: str) -> None:\n    subprocess.call(cmd, shell=True)\n"
    report = verify_code(code)
    security_step = next(s for s in report.attempts[0].steps if s.name == "security_scan")
    assert security_step.status == StepStatus.FAILED
    assert security_step.data["error_count"] >= 1


def test_custom_label_recorded_as_prompt() -> None:
    report = verify_code("x = 1\n", label="snippet from PR review")
    assert report.request.prompt == "snippet from PR review"


def test_flags_still_recorded_honestly() -> None:
    report = verify_code("x = 1\n", run_tests=False, verify_facts=False, verify_citations=False)
    skipped = {
        s.name for s in report.attempts[0].steps if s.status == StepStatus.SKIPPED_NOT_IMPLEMENTED
    }
    assert "unit_tests" in skipped
    assert "fact_verification" in skipped
    assert "security_scan" not in skipped  # now a real, running stage
