"""Tests for Yahoo Finance's _normalize (raw yfinance DataFrame -> clean rows)."""
from datetime import date

import pandas as pd
import pytest

from utils.errors import DataError
from yahoo_finance.fetch import _normalize


def _df(closes, dates):
    df = pd.DataFrame({"Close": closes}, index=pd.to_datetime(dates))
    df.index.name = "Date"
    return df


def test_normalize_produces_expected_columns_and_values():
    out = _normalize(_df([10.0, 11.0], ["2026-01-01", "2026-01-02"]), "AAPL.BA")
    assert list(out.columns) == ["as_of_date", "price", "yfinance_symbol"]
    assert out["as_of_date"].tolist() == [date(2026, 1, 1), date(2026, 1, 2)]
    assert out["price"].tolist() == [10.0, 11.0]
    assert (out["yfinance_symbol"] == "AAPL.BA").all()


def test_normalize_drops_non_positive_and_missing_prices():
    out = _normalize(
        _df([10.0, -1.0, None, 5.0],
            ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"]),
        "AAPL.BA",
    )
    # The two bad rows (-1 and None) are removed; the surviving rows must keep
    # their prices paired with the CORRECT dates (no shifting/corruption).
    assert out["price"].tolist() == [10.0, 5.0]
    assert out["as_of_date"].tolist() == [date(2026, 1, 1), date(2026, 1, 4)]


def test_normalize_flattens_multiindex_columns():
    # yfinance returns columns like ('Close', 'AAPL.BA'); _normalize keeps the first level.
    df = pd.DataFrame(
        [[10.0]],
        index=pd.to_datetime(["2026-01-01"]),
        columns=pd.MultiIndex.from_tuples([("Close", "AAPL.BA")]),
    )
    df.index.name = "Date"
    out = _normalize(df, "AAPL.BA")
    assert out["price"].tolist() == [10.0]


def _without_close():
    # Has a Date (from the index) but no Close column.
    df = pd.DataFrame({"Open": [10.0]}, index=pd.to_datetime(["2026-01-01"]))
    df.index.name = "Date"
    return df


def _without_date():
    # Has a Close, but the index is named "Foo", so no Date column appears
    # after reset_index (and there's no "index" column to rename either).
    df = pd.DataFrame({"Close": [10.0]}, index=pd.to_datetime(["2026-01-01"]))
    df.index.name = "Foo"
    return df


@pytest.mark.parametrize("make_df", [_without_close, _without_date],
                         ids=["no_close", "no_date"])
def test_normalize_missing_required_column_raises(make_df):
    with pytest.raises(DataError):
        _normalize(make_df(), "AAPL.BA")
