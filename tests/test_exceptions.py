"""Tests for realdeal.exceptions."""

from realdeal.exceptions import RealdealError, ToolingError, UnknownAdapterError


def test_tooling_error_is_realdeal_error() -> None:
    assert issubclass(ToolingError, RealdealError)


def test_unknown_adapter_error_is_realdeal_error() -> None:
    assert issubclass(UnknownAdapterError, RealdealError)


def test_realdeal_error_is_exception() -> None:
    assert issubclass(RealdealError, Exception)


def test_error_message_preserved() -> None:
    err = ToolingError("ruff binary not found")
    assert str(err) == "ruff binary not found"
