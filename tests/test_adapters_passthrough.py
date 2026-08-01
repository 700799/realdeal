"""Tests for realdeal.adapters.passthrough."""

import pytest

from realdeal.adapters import PassthroughAdapter, get_adapter
from realdeal.exceptions import UnknownAdapterError


def test_returns_wrapped_code_verbatim() -> None:
    code = "def f() -> int:\n    return 42\n"
    adapter = PassthroughAdapter(code)
    response = adapter.generate("this prompt is ignored")
    assert response.text == code
    assert response.succeeded is True
    assert response.model == "passthrough"


def test_deterministic_across_calls() -> None:
    adapter = PassthroughAdapter("x = 1\n")
    assert adapter.generate("a").text == adapter.generate("b").text


@pytest.mark.parametrize("name", ["direct", "passthrough"])
def test_not_registered_in_get_adapter(name: str) -> None:
    with pytest.raises(UnknownAdapterError):
        get_adapter(name)
