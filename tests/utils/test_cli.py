"""Tests for the entry-point helper that decides how the process exits."""
import pytest

from utils.cli import run_entrypoint
from utils.errors import ValidationError


def test_returns_the_value_on_success():
    assert run_entrypoint(lambda: 42) == 42


def test_domain_error_exits_cleanly_with_code_1(capsys):
    def boom():
        raise ValidationError("bad CSV")

    with pytest.raises(SystemExit) as exc_info:
        run_entrypoint(boom)

    assert exc_info.value.code == 1
    assert "bad CSV" in capsys.readouterr().out  # message printed, no traceback


def test_unexpected_error_propagates_as_is():
    # A non-domain error is a real bug: let it bubble up with its traceback
    # rather than swallowing it into a clean exit.
    def boom():
        raise RuntimeError("something unexpected broke")

    with pytest.raises(RuntimeError):
        run_entrypoint(boom)
