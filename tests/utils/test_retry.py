"""Tests for the retry-with-backoff helper.

We replace time.sleep with a no-op so the backoff waits don't actually slow the
tests down. We only care about *how many times* the function is called and what
it returns, not the real timing.
"""
import pytest

from utils.retry import MAX_RETRIES, retry_with_backoff


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr("utils.retry.time.sleep", lambda *_: None)


def test_returns_immediately_on_success():
    calls = []

    def fn():
        calls.append(1)
        return "ok"

    assert retry_with_backoff(fn, identifier="x") == "ok"
    assert len(calls) == 1  # never retried


def test_retries_then_succeeds():
    calls = []

    def fn():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("transient")
        return "ok"

    assert retry_with_backoff(fn, identifier="x") == "ok"
    assert len(calls) == 3


def test_returns_none_after_exhausting_all_retries():
    calls = []

    def fn():
        calls.append(1)
        raise RuntimeError("always fails")

    assert retry_with_backoff(fn, identifier="x") is None
    assert len(calls) == MAX_RETRIES
