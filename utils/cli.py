"""Helpers for script entry points.

Keeps the "how do we exit the process" decision in one place, so the library
code can stay pure and just raise domain exceptions.
"""
from __future__ import annotations

import sys
from typing import Callable, TypeVar

from utils.errors import GuitrackerError

T = TypeVar("T")


def run_entrypoint(main: Callable[[], T]) -> T:
    """Run a script's main(), turning an expected domain error into a clean exit(1).

    Expected problems (bad CSV, bad assets.json, unusable upstream data) print a
    one-line message and exit with status 1 — no scary traceback. Anything else
    is an unexpected bug and is allowed to propagate with its full traceback.
    """
    try:
        return main()
    except GuitrackerError as e:
        print(f"  ! {e}")
        sys.exit(1)
