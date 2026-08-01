"""LLM adapter interface."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from pydantic import BaseModel


class LLMResponse(BaseModel):
    """Normalized response from an :class:`LLMAdapter`."""

    text: str
    model: str
    succeeded: bool
    error: str | None = None


@runtime_checkable
class LLMAdapter(Protocol):
    """Protocol every LLM adapter must implement.

    Milestone 1 ships exactly one concrete implementation
    (:class:`realdeal.adapters.mock.MockAdapter`); real network-calling
    adapters (e.g. Anthropic) are a later milestone.
    """

    name: str

    def generate(self, prompt: str) -> LLMResponse: ...


__all__ = ["LLMAdapter", "LLMResponse"]
