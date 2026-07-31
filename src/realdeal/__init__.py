"""realdeal: verify AI-generated code, documents, and data.

Never trust the model. Verify everything.
"""

from __future__ import annotations

from realdeal.adapters import LLMAdapter, MockAdapter
from realdeal.api import verify
from realdeal.models import (
    AttemptRecord,
    PipelineStepResult,
    StepStatus,
    VerificationPlan,
    VerificationReport,
    VerificationRequest,
    VerificationState,
)

__version__ = "0.1.0"

__all__ = [
    "verify",
    "VerificationReport",
    "VerificationRequest",
    "VerificationPlan",
    "AttemptRecord",
    "PipelineStepResult",
    "VerificationState",
    "StepStatus",
    "LLMAdapter",
    "MockAdapter",
    "__version__",
]
