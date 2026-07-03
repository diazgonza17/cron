"""Tests for the database functions using fake connection/cursor doubles.

We don't need a real Postgres here: fetch_existing_prices and upsert_prices only
use a small slice of the psycopg cursor API (execute / fetchall / executemany and
the `with` context manager). We fake exactly that, capture what the functions
pass in, and hand back canned rows. This keeps the tests fast and offline.
"""
from datetime import date
from decimal import Decimal

from utils.prices import PriceRow, fetch_existing_prices, upsert_prices


class FakeCursor:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.executed = None            # (sql, params) captured from execute()
        self.executemany_call = None    # (sql, payload) captured from executemany()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params):
        self.executed = (sql, params)

    def fetchall(self):
        return self.rows

    def executemany(self, sql, payload):
        self.executemany_call = (sql, payload)


class FakeConn:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self):
        return self._cursor


def test_fetch_existing_with_no_keys_skips_the_query():
    cursor = FakeCursor()
    result = fetch_existing_prices(FakeConn(cursor), [])
    assert result == {}
    assert cursor.executed is None  # short-circuits: no DB round-trip


def test_fetch_existing_builds_map_and_passes_parallel_lists():
    rows = [(date(2026, 1, 1), "AAPL", "bullmarket", Decimal("10.5"))]
    cursor = FakeCursor(rows=rows)
    keys = [(date(2026, 1, 1), "AAPL", "bullmarket")]

    result = fetch_existing_prices(FakeConn(cursor), keys)

    assert result == {(date(2026, 1, 1), "AAPL", "bullmarket"): Decimal("10.5")}
    # The three key components are passed as three parallel lists (for unnest()).
    _sql, params = cursor.executed
    assert params == ([date(2026, 1, 1)], ["AAPL"], ["bullmarket"])


def test_upsert_with_no_rows_does_nothing(capsys):
    cursor = FakeCursor()
    upsert_prices(FakeConn(cursor), [])
    assert cursor.executemany_call is None
    assert "No rows to upsert" in capsys.readouterr().out


def test_upsert_builds_one_payload_dict_per_row():
    cursor = FakeCursor()
    row = PriceRow(
        as_of_date=date(2026, 1, 1),
        asset_id="AAPL",
        account_id="bullmarket",
        quote_currency="ARS",
        price=Decimal("10.5"),
        source="yahoo_finance",
    )

    upsert_prices(FakeConn(cursor), [row])

    sql, payload = cursor.executemany_call
    assert "INSERT INTO prices_snapshots" in sql
    assert len(payload) == 1
    assert payload[0] == {
        "as_of_date": date(2026, 1, 1),
        "asset_id": "AAPL",
        "account_id": "bullmarket",
        "quote_currency": "ARS",
        "price": Decimal("10.5"),
        "source": "yahoo_finance",
    }
