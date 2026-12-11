#!/usr/bin/env python3
"""Ejecuta todas las pruebas unitarias, excluyendo solo las pruebas de navegador."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
sys.path[:0] = [str(ROOT), str(TESTS)]


def flatten_tests(suite: unittest.TestSuite):
    """Aplana suites anidadas para aplicar un único filtro verificable."""
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten_tests(item)
        else:
            yield item


def is_browser_test(test: unittest.TestCase) -> bool:
    """El resto de módulos conserva cobertura unitaria completa."""
    return test.id().split(".", 1)[0] == "test_welcome_browser"


def build_unit_suite(discovered: unittest.TestSuite) -> unittest.TestSuite:
    return unittest.TestSuite(test for test in flatten_tests(discovered) if not is_browser_test(test))


def main() -> int:
    loader = unittest.TestLoader()
    discovered = loader.discover(
        start_dir=str(TESTS),
        pattern="test_*.py",
        top_level_dir=str(TESTS),
    )
    suite = build_unit_suite(discovered)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
