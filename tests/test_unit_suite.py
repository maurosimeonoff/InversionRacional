import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_unit_suite import build_unit_suite, unit_test_files


class BrowserOnlyStub(unittest.TestCase):
    __module__ = "test_welcome_browser"

    def test_browser_flow(self):
        pass


class UnitSuiteTests(unittest.TestCase):
    def test_unit_runner_excludes_only_the_browser_module(self):
        discovered = unittest.TestSuite([
            self,
            unittest.defaultTestLoader.loadTestsFromTestCase(BrowserOnlyStub),
        ])
        selected = list(build_unit_suite(discovered))
        self.assertEqual(selected, [self])
        self.assertTrue(all(test.id().split(".", 1)[0] != "test_welcome_browser" for test in selected))

    def test_unit_discovery_does_not_import_browser_module(self):
        names = {path.name for path in unit_test_files()}
        self.assertIn("test_actualizar.py", names)
        self.assertIn("test_narrativa.py", names)
        self.assertIn("test_unit_suite.py", names)
        self.assertNotIn("test_welcome_browser.py", names)


if __name__ == "__main__":
    unittest.main()
