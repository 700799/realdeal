"""Deterministic, no-network LLM adapter used by tests, examples, and docs."""

from __future__ import annotations

from realdeal.adapters.base import LLMResponse


def _deterministic_code_for_prompt(prompt: str) -> str:
    """Return real, syntactically valid, ruff-clean Python for any prompt.

    This is not a placeholder: the returned code is actually parsed and
    linted by the validation pipeline, producing genuine pass/fail signal.
    """
    escaped = prompt.replace('"""', '\\"\\"\\"')
    return (
        f'"""Generated in response to: {escaped}"""\n\n'
        "\n"
        "def main() -> None:\n"
        "    print('hello from realdeal mock adapter')\n"
        "\n"
        "\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )


class MockAdapter:
    """A deterministic :class:`~realdeal.adapters.base.LLMAdapter`.

    Given the same prompt, always returns the same output. Supports a
    ``fail_first_n`` knob purely to exercise retry paths in tests.
    """

    name = "mock"

    def __init__(self, fail_first_n: int = 0) -> None:
        self._fail_first_n = fail_first_n
        self._call_count = 0

    def generate(self, prompt: str) -> LLMResponse:
        self._call_count += 1
        if self._call_count <= self._fail_first_n:
            return LLMResponse(
                text="",
                model=self.name,
                succeeded=False,
                error="mock forced failure",
            )
        return LLMResponse(
            text=_deterministic_code_for_prompt(prompt),
            model=self.name,
            succeeded=True,
        )


__all__ = ["MockAdapter"]
