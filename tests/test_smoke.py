"""Smoke test: proves the package installs and imports correctly."""

import sentinel


def test_package_imports() -> None:
    assert sentinel.__name__ == "sentinel"
