"""Shared pytest fixtures for the realdeal test suite."""

from __future__ import annotations

import pytest

from realdeal.adapters.base import LLMResponse


class BrokenSyntaxAdapter:
    """Test-only adapter that always returns syntactically invalid code."""

    name = "broken-syntax"

    def generate(self, prompt: str) -> LLMResponse:
        return LLMResponse(text="def f(:\n    pass\n", model=self.name, succeeded=True)


class LintDirtyAdapter:
    """Test-only adapter that returns valid but lint-dirty code."""

    name = "lint-dirty"

    def generate(self, prompt: str) -> LLMResponse:
        return LLMResponse(
            text="import os\n\n\ndef f() -> int:\n    return 1\n",
            model=self.name,
            succeeded=True,
        )


@pytest.fixture
def broken_syntax_adapter() -> BrokenSyntaxAdapter:
    return BrokenSyntaxAdapter()


@pytest.fixture
def lint_dirty_adapter() -> LintDirtyAdapter:
    return LintDirtyAdapter()


@pytest.fixture
def valid_code_sample() -> str:
    return "def f() -> int:\n    return 1\n"


@pytest.fixture
def syntax_broken_code_sample() -> str:
    return "def f(:\n    pass\n"


@pytest.fixture
def lint_dirty_code_sample() -> str:
    return "import os\n\n\ndef f() -> int:\n    return 1\n"
