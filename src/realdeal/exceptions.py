"""Exception hierarchy for realdeal."""

from __future__ import annotations


class RealdealError(Exception):
    """Base class for all realdeal-specific errors."""


class ToolingError(RealdealError):
    """Raised when an external tool required by a pipeline step is unavailable
    or fails in an unexpected way (e.g. the ``ruff`` binary is missing)."""


class UnknownAdapterError(RealdealError):
    """Raised when :func:`realdeal.adapters.get_adapter` is asked for an
    unrecognized ``llm`` identifier."""


__all__ = ["RealdealError", "ToolingError", "UnknownAdapterError"]
