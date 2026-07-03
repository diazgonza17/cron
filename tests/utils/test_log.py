"""Tests for JSONL logging of sync events."""
import json
from datetime import date
from decimal import Decimal

import pandas as pd
import pytest

from utils.log import log_sync_events, make_run_id, utc_now_iso, write_jsonl
from utils.prices import PriceRow

_DATE_ENVS = ["START_DATE", "END_DATE"]


@pytest.fixture
def _clear_date_envs(monkeypatch):
    for name in _DATE_ENVS:
        monkeypatch.delenv(name, raising=False)


def _row(price: str, d: str) -> PriceRow:
    return PriceRow(
        as_of_date=date.fromisoformat(d),
        asset_id="AAPL",
        account_id="bullmarket",
        quote_currency="ARS",
        price=Decimal(price),
        source="yahoo_finance",
    )


def test_utc_now_iso_is_zulu():
    assert utc_now_iso().endswith("Z")


def test_write_jsonl_appends_one_line_per_event(tmp_path):
    path = tmp_path / "log.jsonl"
    write_jsonl(path, [{"a": 1}])
    write_jsonl(path, [{"b": 2}])  # second call appends, does not overwrite
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0]) == {"a": 1}
    assert json.loads(lines[1]) == {"b": 2}


def test_log_sync_events_emits_insert_update_and_summary(tmp_path):
    insert_row = _row("10", "2026-01-01")
    update_row = _row("12", "2026-01-02")
    df = pd.DataFrame({"as_of_date": [date(2026, 1, 1), date(2026, 1, 2)]})
    log_path = tmp_path / "sync.jsonl"

    log_sync_events(
        run_id="run-1",
        log_path=log_path,
        to_insert=[insert_row],
        to_update=[(update_row, Decimal("9"))],
        unchanged=3,
        df=df,
        existing_matched=1,
    )

    events = [json.loads(line) for line in log_path.read_text().strip().splitlines()]
    assert [e["action"] for e in events] == ["insert", "update", "summary"]

    update_event = events[1]
    assert update_event["old_price"] == "9"
    assert update_event["new_price"] == "12"

    summary = events[-1]
    assert summary["inserted"] == 1
    assert summary["updated"] == 1
    assert summary["unchanged"] == 3
    assert summary["run_id"] == "run-1"


def test_make_run_id_is_a_utc_timestamp_without_a_date_range(_clear_date_envs):
    run_id = make_run_id()
    assert run_id.endswith("Z")
    assert "__start-" not in run_id


def test_make_run_id_includes_the_backfill_range_when_set(monkeypatch, _clear_date_envs):
    monkeypatch.setenv("START_DATE", "2026-01-01")
    monkeypatch.setenv("END_DATE", "2026-01-31")
    run_id = make_run_id()
    assert "__start-2026-01-01_end-2026-01-31" in run_id
