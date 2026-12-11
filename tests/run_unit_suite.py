#!/usr/bin/env python3
"""Ejecuta todas las pruebas unitarias sin importar ni ejecutar pruebas de navegador."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
sys.path[:0] = [str(ROOT), str(TESTS)]
BROWSER_MODULE = "test_welcome_browser.py"


def unit_test_files() -> list[Path]:
    """Devuelve módulos unitarios; el navegador queda fuera desde el descubrimiento."""
    return [
        path for path in sorted(TESTS.glob("test_*.py"))
        if path.name != BROWSER_MODULE
    ]


def flatten_tests(suite: unittest.TestSuite):
    """Aplana suites anidadas para aplicar un único filtro verificable."""
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten_tests(item)
        else:
            yield item


def is_browser_test(test: unittest.TestCase) -> bool:
    return test.id().split(".", 1)[0] == "test_welcome_browser"


def build_unit_suite(discovered: unittest.TestSuite) -> unittest.TestSuite:
    return unittest.TestSuite(test for test in flatten_tests(discovered) if not is_browser_test(test))


def discover_unit_suite() -> unittest.TestSuite:
    loader = unittest.TestLoader()
    discovered = unittest.TestSuite()
    for path in unit_test_files():
        discovered.addTests(loader.discover(
            start_dir=str(TESTS),
            pattern=path.name,
            top_level_dir=str(TESTS),
        ))
    return build_unit_suite(discovered)


def main() -> int:
    result = unittest.TextTestRunner(verbosity=2).run(discover_unit_suite())
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
