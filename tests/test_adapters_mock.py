"""Tests for realdeal.adapters."""

import ast

import pytest

from realdeal.adapters import MockAdapter, get_adapter
from realdeal.exceptions import UnknownAdapterError


def test_mock_adapter_is_deterministic() -> None:
    adapter = MockAdapter()
    first = adapter.generate("Write a Flask app")
    second = adapter.generate("Write a Flask app")
    assert first.text == second.text
    assert first.succeeded is True
    assert first.model == "mock"


def test_mock_adapter_output_is_valid_python() -> None:
    adapter = MockAdapter()
    response = adapter.generate("Write a Flask app")
    ast.parse(response.text)  # must not raise


def test_mock_adapter_different_prompts_embed_prompt_text() -> None:
    adapter = MockAdapter()
    response = adapter.generate("Write a Flask app")
    assert "Write a Flask app" in response.text


def test_mock_adapter_fail_first_n_exact_call_counts() -> None:
    adapter = MockAdapter(fail_first_n=2)
    first = adapter.generate("x")
    second = adapter.generate("x")
    third = adapter.generate("x")
    assert first.succeeded is False
    assert first.error == "mock forced failure"
    assert second.succeeded is False
    assert third.succeeded is True


def test_mock_adapter_fail_first_n_zero_never_fails() -> None:
    adapter = MockAdapter(fail_first_n=0)
    response = adapter.generate("x")
    assert response.succeeded is True


def test_get_adapter_mock() -> None:
    adapter = get_adapter("mock")
    assert isinstance(adapter, MockAdapter)


def test_get_adapter_claude_resolves_to_mock() -> None:
    adapter = get_adapter("claude")
    assert isinstance(adapter, MockAdapter)


def test_get_adapter_unknown_raises() -> None:
    with pytest.raises(UnknownAdapterError):
        get_adapter("gpt-nonexistent")
