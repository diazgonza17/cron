"""Shared pytest fixtures.

Anything defined here with @pytest.fixture is automatically available to every
test under tests/ without importing it. We'll grow this file as later phases
need shared sample data (assets, payloads, CSVs).
"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo_root() -> Path:
    """Absolute path to the repository root."""
    return REPO_ROOT
