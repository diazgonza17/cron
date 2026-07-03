"""Tests for cache-path generation and freshness checks."""
import os
import time

from utils.cache import (
    CACHE_TTL_SECONDS,
    _safe_token,
    cache_age_seconds,
    generate_cache_path,
    is_cache_fresh,
)


def test_safe_token_replaces_slash_and_dot():
    assert _safe_token("USD/ARS") == "USD_ARS"
    assert _safe_token("AAPL.BA") == "AAPL_BA"


def test_cache_path_is_deterministic_regardless_of_dict_order(tmp_path):
    p1 = generate_cache_path(tmp_path, prefix="AAPL.BA", parts={"period": "1mo", "interval": "1d"})
    p2 = generate_cache_path(tmp_path, prefix="AAPL.BA", parts={"interval": "1d", "period": "1mo"})
    assert p1 == p2
    # keys are sorted, tokens sanitized (dot -> underscore)
    assert p1.name == "AAPL_BA__interval-1d__period-1mo.csv"


def test_cache_path_renders_none_as_none(tmp_path):
    p = generate_cache_path(tmp_path, prefix="X", parts={"exchange": None})
    assert p.name == "X__exchange-none.csv"


def test_cache_path_creates_base_dir(tmp_path):
    base = tmp_path / "new_cache_dir"
    generate_cache_path(base, prefix="X", parts={})
    assert base.is_dir()


def test_missing_file_is_infinitely_old_and_not_fresh(tmp_path):
    missing = tmp_path / "missing.csv"
    assert cache_age_seconds(missing) == float("inf")
    assert is_cache_fresh(missing) is False


def test_freshly_written_file_is_fresh(tmp_path):
    p = tmp_path / "c.csv"
    p.write_text("data")
    assert is_cache_fresh(p) is True


def test_backdated_file_is_stale(tmp_path):
    p = tmp_path / "c.csv"
    p.write_text("data")
    # Move its modification time to just past the TTL.
    old = time.time() - (CACHE_TTL_SECONDS + 10)
    os.utime(p, (old, old))
    assert is_cache_fresh(p) is False
