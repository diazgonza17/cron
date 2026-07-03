"""Tests for loading and validating assets.json."""
import json

import pytest

from utils.assets import load_assets
from utils.errors import ValidationError


def _write_assets(tmp_path, data) -> "Path":
    path = tmp_path / "assets.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.mark.parametrize("extra_fields,expected", [
    # Yahoo asset: yfinance symbol set, twelvedata fields absent.
    ({"yfinance_symbol": "AAPL.BA"},
     {"yfinance_symbol": "AAPL.BA", "twelvedata_symbol": None, "twelvedata_exchange": None}),
    # Twelve Data asset with an exchange (e.g. crypto on BINANCE).
    ({"twelvedata_symbol": "BTC/USD", "twelvedata_exchange": "BINANCE"},
     {"twelvedata_symbol": "BTC/USD", "twelvedata_exchange": "BINANCE", "yfinance_symbol": None}),
    # Twelve Data asset without an exchange (e.g. the USD/ARS FX pair).
    ({"twelvedata_symbol": "USD/ARS", "twelvedata_exchange": ""},
     {"twelvedata_symbol": "USD/ARS", "twelvedata_exchange": "", "yfinance_symbol": None}),
], ids=["yfinance_only", "twelvedata_with_exchange", "twelvedata_no_exchange"])
def test_loads_a_valid_asset(tmp_path, extra_fields, expected):
    base = {"asset_id": "X", "account_id": "acc", "quote_currency": "USD"}
    path = _write_assets(tmp_path, [{**base, **extra_fields}])

    assets = load_assets(path)
    assert len(assets) == 1
    asset = assets[0]
    for field, value in expected.items():
        assert getattr(asset, field) == value


def test_top_level_not_a_list_raises(tmp_path):
    path = _write_assets(tmp_path, {"asset_id": "AAPL"})
    with pytest.raises(ValidationError):
        load_assets(path)


@pytest.mark.parametrize("missing_key", ["asset_id", "account_id", "quote_currency"])
def test_missing_required_key_raises(tmp_path, missing_key):
    entry = {"asset_id": "AAPL", "account_id": "bm", "quote_currency": "ARS"}
    del entry[missing_key]  # drop one required key per run
    path = _write_assets(tmp_path, [entry])
    with pytest.raises(ValidationError):
        load_assets(path)


def test_unsupported_currency_raises(tmp_path):
    path = _write_assets(tmp_path, [
        {"asset_id": "AAPL", "account_id": "bm", "quote_currency": "EUR"},
    ])
    with pytest.raises(ValidationError):
        load_assets(path)


def test_non_dict_entries_are_skipped(tmp_path):
    path = _write_assets(tmp_path, [
        "garbage",
        {"asset_id": "AAPL", "account_id": "bm", "quote_currency": "ARS"},
    ])
    assets = load_assets(path)
    assert len(assets) == 1
    assert assets[0].asset_id == "AAPL"
