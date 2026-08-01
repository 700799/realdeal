"""Adapter that returns caller-supplied code verbatim.

Backs :func:`realdeal.verify_code` - the direct-verification path for code
the caller already has (from any LLM, a teammate, anywhere) that never
involves an LLM call.
"""

from __future__ import annotations

from realdeal.adapters.base import LLMResponse


class PassthroughAdapter:
    """An :class:`~realdeal.adapters.base.LLMAdapter` wrapping fixed code.

    Not registered with :func:`realdeal.adapters.get_adapter` because it
    requires the code at construction time; it is passed explicitly via
    ``run_pipeline``'s ``adapter_override``.
    """

    name = "passthrough"

    def __init__(self, code: str) -> None:
        self._code = code

    def generate(self, prompt: str) -> LLMResponse:
        return LLMResponse(text=self._code, model=self.name, succeeded=True)


__all__ = ["PassthroughAdapter"]
