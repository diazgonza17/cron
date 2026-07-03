"""Tests for Twelve Data's HTTP request layer, with requests.get mocked out.

No real network calls: we swap requests.get for a fake that returns a canned
response and records the params it was called with.
"""
import pytest

from twelvedata import fetch as td


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    # The error path retries with backoff; skip the real sleeps.
    monkeypatch.setattr("utils.retry.time.sleep", lambda *_: None)


def test_successful_request_returns_payload(monkeypatch):
    captured = {}

    def fake_get(url, params, headers, timeout):
        captured["params"] = params
        captured["headers"] = headers
        return FakeResponse({"meta": {"symbol": "AAPL"}, "values": [{"datetime": "2026-01-01", "close": "10"}]})

    monkeypatch.setattr(td.requests, "get", fake_get)

    payload = td._request_time_series("my-key", "AAPL", "NASDAQ", None, None)

    assert payload["meta"]["symbol"] == "AAPL"
    # Without a date range, it asks for a fixed output size and includes the exchange.
    assert captured["params"]["outputsize"] == td.OUTPUT_SIZE
    assert captured["params"]["exchange"] == "NASDAQ"
    assert captured["headers"]["Authorization"] == "apikey my-key"


def test_error_status_returns_empty_after_retries(monkeypatch):
    def fake_get(url, params, headers, timeout):
        return FakeResponse({"status": "error", "message": "invalid symbol"})

    monkeypatch.setattr(td.requests, "get", fake_get)

    # An error status makes fetch() raise; after exhausting retries the helper
    # returns None, which _request_time_series turns into an empty dict.
    payload = td._request_time_series("my-key", "BADSYM", None, None, None)
    assert payload == {}


def test_date_range_uses_start_and_end_params(monkeypatch):
    from datetime import date

    captured = {}

    def fake_get(url, params, headers, timeout):
        captured["params"] = params
        return FakeResponse({"meta": {"symbol": "AAPL"}, "values": []})

    monkeypatch.setattr(td.requests, "get", fake_get)

    td._request_time_series("k", "AAPL", None, date(2026, 1, 1), date(2026, 1, 31))

    assert captured["params"]["start_date"] == "2026-01-01"
    assert captured["params"]["end_date"] == "2026-01-31"
    assert "outputsize" not in captured["params"]  # date range replaces output size
