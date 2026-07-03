"""Tests for Twelve Data's _normalize (raw JSON payload -> clean rows)."""
from datetime import date

from twelvedata.fetch import _normalize


def test_normalize_parses_and_sorts_by_date():
    payload = {
        "meta": {"symbol": "AAPL"},
        "values": [
            {"datetime": "2026-01-02", "close": "11.0"},
            {"datetime": "2026-01-01", "close": "10.0"},
        ],
    }
    out = _normalize(payload, "AAPL", "NASDAQ")
    assert list(out.columns) == ["as_of_date", "price", "twelvedata_symbol"]
    assert out["as_of_date"].tolist() == [date(2026, 1, 1), date(2026, 1, 2)]  # ascending
    assert (out["twelvedata_symbol"] == "AAPL").all()


def test_normalize_empty_values_returns_empty_df():
    assert _normalize({"values": []}, "AAPL", None).empty


def test_normalize_drops_non_positive_and_missing_prices():
    payload = {
        "meta": {"symbol": "X"},
        "values": [
            {"datetime": "2026-01-01", "close": "10"},
            {"datetime": "2026-01-02", "close": "-1"},
            {"datetime": "2026-01-03", "close": None},
        ],
    }
    out = _normalize(payload, "X", None)
    # Bad rows removed; the surviving price stays paired with its correct date.
    assert out["price"].tolist() == [10.0]
    assert out["as_of_date"].tolist() == [date(2026, 1, 1)]


def test_normalize_prefers_meta_symbol_over_argument():
    payload = {"meta": {"symbol": "REAL"}, "values": [{"datetime": "2026-01-01", "close": "10"}]}
    out = _normalize(payload, "ARG_FALLBACK", None)
    assert (out["twelvedata_symbol"] == "REAL").all()
