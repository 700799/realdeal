"""realdeal: verify AI-generated code, documents, and data.

Never trust the model. Verify everything.
"""

from __future__ import annotations

from realdeal.adapters import LLMAdapter, MockAdapter, PassthroughAdapter
from realdeal.api import verify, verify_code
from realdeal.models import (
    AttemptRecord,
    PipelineStepResult,
    StepStatus,
    VerificationPlan,
    VerificationReport,
    VerificationRequest,
    VerificationState,
)
from realdeal.reporting import render_report

__version__ = "0.1.0"

__all__ = [
    "verify",
    "verify_code",
    "render_report",
    "VerificationReport",
    "VerificationRequest",
    "VerificationPlan",
    "AttemptRecord",
    "PipelineStepResult",
    "VerificationState",
    "StepStatus",
    "LLMAdapter",
    "MockAdapter",
    "PassthroughAdapter",
    "__version__",
]
