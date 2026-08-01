"""Tests for the realdeal CLI."""

from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import patch

import pytest

from realdeal.cli import main


def test_check_valid_file_exits_zero(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = tmp_path / "good.py"
    file.write_text("def add(a: int, b: int) -> int:\n    return a + b\n")
    exit_code = main(["check", str(file)])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "SUCCEEDED" in out
    assert "confidence score" in out
    assert str(file) in out  # label recorded


def test_check_broken_file_exits_one(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = tmp_path / "bad.py"
    file.write_text("def f(:\n    pass\n")
    exit_code = main(["check", str(file)])
    out = capsys.readouterr().out
    assert exit_code == 1
    assert "FAILED" in out
    assert "syntax_check" in out


def test_check_stdin(capsys: pytest.CaptureFixture[str]) -> None:
    with patch("sys.stdin", io.StringIO("x = 1\n")):
        exit_code = main(["check", "-"])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "stdin" in out


def test_check_missing_file_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["check", "/nonexistent/nope.py"])
    err = capsys.readouterr().err
    assert exit_code == 2
    assert "file not found" in err


def test_verify_command(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["verify", "Write a Flask app", "--llm", "mock", "--retries", "1"])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "SUCCEEDED" in out


def test_verify_command_claude_shows_warning(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["verify", "Write a Flask app"])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "warnings:" in out
    assert "MockAdapter" in out


def test_no_command_errors() -> None:
    with pytest.raises(SystemExit):
        main([])
