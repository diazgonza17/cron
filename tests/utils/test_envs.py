"""Tests for environment variable parsing and validation.

`monkeypatch.setenv/delenv` lets us control env vars just for the duration of a
test. The autouse fixture clears every var the module reads, so ambient shell
values (a real DATABASE_URL, etc.) never leak into the tests.
"""
from datetime import date

import pytest

from utils.envs import get_envs

_ENV_NAMES = [
    "FORCE_REFRESH", "START_DATE", "END_DATE",
    "TWELVEDATA_API_KEY", "DATABASE_URL", "RUN_ID",
]


@pytest.fixture(autouse=True)
def _clear_env(monkeypatch):
    for name in _ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_defaults_when_unset():
    envs = get_envs()
    assert envs.force_refresh is False
    assert envs.start_date is None
    assert envs.end_date is None
    assert envs.twelvedata_api_key is None
    assert envs.database_url is None
    assert envs.run_id is None


@pytest.mark.parametrize("raw,expected", [
    ("true", True), ("1", True), ("yes", True), ("on", True),
    ("false", False), ("0", False), ("no", False), ("off", False),
])
def test_force_refresh_parsing(monkeypatch, raw, expected):
    monkeypatch.setenv("FORCE_REFRESH", raw)
    assert get_envs().force_refresh is expected


def test_invalid_bool_raises(monkeypatch):
    monkeypatch.setenv("FORCE_REFRESH", "maybe")
    with pytest.raises(ValueError):
        get_envs()


def test_required_env_missing_raises():
    with pytest.raises(ValueError):
        get_envs(required_envs=["DATABASE_URL"])


def test_dates_are_parsed(monkeypatch):
    monkeypatch.setenv("START_DATE", "2026-01-01")
    monkeypatch.setenv("END_DATE", "2026-01-31")
    envs = get_envs()
    assert envs.start_date == date(2026, 1, 1)
    assert envs.end_date == date(2026, 1, 31)


@pytest.mark.parametrize("var_to_set", ["START_DATE", "END_DATE"])
def test_only_one_date_set_raises(monkeypatch, var_to_set):
    # START_DATE and END_DATE must be set together; either one alone is invalid.
    monkeypatch.setenv(var_to_set, "2026-01-01")
    with pytest.raises(ValueError):
        get_envs()


def test_start_after_end_raises(monkeypatch):
    monkeypatch.setenv("START_DATE", "2026-02-01")
    monkeypatch.setenv("END_DATE", "2026-01-01")
    with pytest.raises(ValueError):
        get_envs()


def test_secrets_are_not_logged(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgres://user:supersecret@host/db")
    get_envs(log_envs=True)
    printed = capsys.readouterr().out
    assert "supersecret" not in printed   # secret masked
    assert "FORCE_REFRESH" in printed       # public env shown
