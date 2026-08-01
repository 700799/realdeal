"""Public realdeal API."""

from __future__ import annotations

from realdeal.adapters import PassthroughAdapter
from realdeal.models import VerificationReport, VerificationRequest
from realdeal.pipeline import run_pipeline


def verify(
    prompt: str,
    llm: str = "claude",
    run_tests: bool = True,
    verify_facts: bool = True,
    verify_citations: bool = True,
    retries: int = 3,
) -> VerificationReport:
    """Verify an AI-generated response to ``prompt``.

    See REALDEAL_SPEC.md for the full pipeline. In this milestone, the
    implemented checks are: executing the (mocked) LLM, ast-based syntax
    validation, and ruff-based lint validation. Requesting
    ``run_tests``/``verify_facts``/``verify_citations`` never raises - each
    corresponding stage is recorded as an honest, typed "not yet
    implemented" step in the returned report rather than silently skipped
    or faked as passing.
    """
    request = VerificationRequest(
        prompt=prompt,
        llm=llm,
        run_tests=run_tests,
        verify_facts=verify_facts,
        verify_citations=verify_citations,
        retries=retries,
    )
    return run_pipeline(request)


def verify_code(
    code: str,
    run_tests: bool = True,
    verify_facts: bool = True,
    verify_citations: bool = True,
    label: str = "direct code verification",
) -> VerificationReport:
    """Verify code the caller already has - no LLM call involved.

    Runs the same verification pipeline as :func:`verify` (syntax, lint,
    security scan, confidence scoring) against ``code`` directly. There are
    no ``llm`` or ``retries`` parameters: nothing generates new output, so
    retrying identical input would be a no-op.
    """
    request = VerificationRequest(
        prompt=label,
        llm="direct",
        run_tests=run_tests,
        verify_facts=verify_facts,
        verify_citations=verify_citations,
        retries=0,
    )
    return run_pipeline(request, adapter_override=PassthroughAdapter(code))


__all__ = ["verify", "verify_code"]
