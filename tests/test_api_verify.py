"""End-to-end tests for the public realdeal.verify API."""

from __future__ import annotations

from realdeal import VerificationReport, VerificationState, verify


def test_verify_matches_spec_usage_example() -> None:
    result = verify(
        prompt="Write a Flask app",
        llm="claude",
        run_tests=True,
        verify_facts=True,
        verify_citations=True,
        retries=3,
    )
    assert isinstance(result, VerificationReport)
    assert result.succeeded is True
    assert result.final_state == VerificationState.SUCCEEDED
    assert any("claude" in w and "MockAdapter" in w for w in result.warnings)


def test_verify_with_mock_llm_has_no_adapter_warning() -> None:
    result = verify(prompt="Write a Flask app", llm="mock")
    assert result.succeeded is True
    assert result.warnings == []


def test_verify_default_prompt_only() -> None:
    result = verify(prompt="Write a function that adds two numbers")
    assert isinstance(result, VerificationReport)
    assert result.request.prompt == "Write a function that adds two numbers"


def test_verify_report_records_skipped_stages_honestly() -> None:
    result = verify(prompt="x", llm="mock")
    skipped_names = {
        step.name
        for step in result.attempts[0].steps
        if step.status.value == "skipped_not_implemented"
    }
    assert skipped_names == {
        "sandbox_execution",
        "unit_tests",
        "security_scan",
        "fact_verification",
        "citation_verification",
        "consistency_check",
    }


def test_public_exports_available() -> None:
    import realdeal

    assert realdeal.__version__ == "0.1.0"
    assert hasattr(realdeal, "MockAdapter")
    assert hasattr(realdeal, "LLMAdapter")
