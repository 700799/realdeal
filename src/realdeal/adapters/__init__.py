"""LLM adapter registry."""

from __future__ import annotations

from realdeal.adapters.base import LLMAdapter, LLMResponse
from realdeal.adapters.mock import MockAdapter
from realdeal.adapters.passthrough import PassthroughAdapter
from realdeal.exceptions import UnknownAdapterError

# Adapters recognized as aliases for the mock adapter in this milestone.
# "claude" maps here too since no real Anthropic adapter exists yet; callers
# get an explicit warning recorded on the report (see realdeal.pipeline).
_MOCK_ALIASES = frozenset({"mock", "claude"})


def get_adapter(llm: str) -> LLMAdapter:
    """Resolve an ``llm`` identifier to a concrete :class:`LLMAdapter`.

    Raises :class:`~realdeal.exceptions.UnknownAdapterError` for any
    unrecognized identifier - fail fast rather than silently falling back.
    """
    if llm in _MOCK_ALIASES:
        return MockAdapter()
    raise UnknownAdapterError(f"Unknown llm adapter: {llm!r}")


__all__ = ["LLMAdapter", "LLMResponse", "MockAdapter", "PassthroughAdapter", "get_adapter"]
