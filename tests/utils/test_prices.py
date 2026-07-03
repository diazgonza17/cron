"""Tests for the diff logic that decides inserts vs updates vs unchanged.

This is the most important pure function in the pipeline: given the prices we
just fetched and the prices already in the DB, it classifies each one.
"""
from datetime import date
from decimal import Decimal

from utils.prices import PriceRow, diff_prices


def _row(price: str, *, d: str = "2026-01-01", asset: str = "AAPL",
         account: str = "acc", ccy: str = "USD", source: str = "yahoo_finance") -> PriceRow:
    """Small helper to build a PriceRow without repeating every field."""
    return PriceRow(
        as_of_date=date.fromisoformat(d),
        asset_id=asset,
        account_id=account,
        quote_currency=ccy,
        price=Decimal(price),
        source=source,
    )


def _key(row: PriceRow):
    return (row.as_of_date, row.asset_id, row.account_id)


def test_insert_when_no_existing_price():
    row = _row("10.5")
    to_insert, to_update, unchanged = diff_prices([row], existing_prices={})
    assert to_insert == [row]
    assert to_update == []
    assert unchanged == 0


def test_unchanged_when_price_is_equal():
    row = _row("10.50")
    existing = {_key(row): Decimal("10.50")}
    to_insert, to_update, unchanged = diff_prices([row], existing)
    assert to_insert == []
    assert to_update == []
    assert unchanged == 1


def test_update_when_price_differs():
    row = _row("11")
    existing = {_key(row): Decimal("10")}
    to_insert, to_update, unchanged = diff_prices([row], existing)
    assert to_insert == []
    assert unchanged == 0
    assert len(to_update) == 1
    updated_row, old_price = to_update[0]
    assert updated_row is row
    assert old_price == Decimal("10")


def test_trailing_zeros_are_equal():
    # Decimal("10.5") == Decimal("10.500") -> should be treated as unchanged.
    row = _row("10.5")
    existing = {_key(row): Decimal("10.500")}
    _, to_update, unchanged = diff_prices([row], existing)
    assert to_update == []
    assert unchanged == 1


def test_precision_mismatch_is_counted_as_update():
    # Latent behavior we flagged: a full-precision fetched price vs the value a
    # fixed-scale numeric column would store rounds differently and is treated as
    # a change on every run. This test documents that BEFORE we change ingestion.
    row = _row("20309.98828125")
    existing = {_key(row): Decimal("20309.988281")}  # e.g. numeric(_, 6) storage
    to_insert, to_update, unchanged = diff_prices([row], existing)
    assert to_insert == []
    assert unchanged == 0
    assert len(to_update) == 1


def test_mixed_batch_classifies_each_row_independently():
    insert_row = _row("1", d="2026-01-01")
    update_row = _row("2", d="2026-01-02")
    same_row = _row("3", d="2026-01-03")
    existing = {
        _key(update_row): Decimal("9"),
        _key(same_row): Decimal("3"),
    }
    to_insert, to_update, unchanged = diff_prices([insert_row, update_row, same_row], existing)
    assert to_insert == [insert_row]
    assert [r for r, _ in to_update] == [update_row]
    assert unchanged == 1
