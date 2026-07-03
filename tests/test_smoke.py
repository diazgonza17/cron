"""Smoke test: confirms the test infrastructure and imports are wired correctly.

If this passes, pytest can find the packages (pythonpath is set) and the modules
import cleanly. It does not test behavior yet.
"""


def test_packages_import():
    import utils.assets
    import utils.cache
    import utils.csv
    import utils.envs
    import utils.log
    import utils.prices
    import utils.retry

    # Reference something so linters don't flag the imports as unused.
    assert hasattr(utils.cache, "generate_cache_path")
