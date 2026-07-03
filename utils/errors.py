"""Domain-specific exceptions for the pipeline.

Library code (validation, parsing, normalization) raises these instead of
calling SystemExit, so it stays decoupled from process-exit decisions and is
easy to assert on in tests (`with pytest.raises(ValidationError): ...`).

The entry points (fetch/sync `main()`) catch GuitrackerError and translate it
into a clean `sys.exit(1)`.
"""
from __future__ import annotations


class GuitrackerError(Exception):
    """Base class for all expected, domain-level errors in this project."""


class ValidationError(GuitrackerError):
    """Input data failed a validation check (bad CSV, bad assets.json, etc.)."""


class DataError(GuitrackerError):
    """Data returned by an upstream source was malformed or unusable."""
