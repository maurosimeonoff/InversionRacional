import importlib.util
import unittest


class UnitDependenciesTests(unittest.TestCase):
    def test_unit_tier_has_data_libraries_without_browser_or_model_stacks(self):
        for module in ("numpy", "pandas", "requests", "openpyxl", "lxml"):
            with self.subTest(module=module):
                self.assertIsNotNone(importlib.util.find_spec(module))
        for module in ("playwright", "argostranslate", "sentence_transformers",
                       "transformers", "sentencepiece"):
            with self.subTest(module=module):
                self.assertIsNone(importlib.util.find_spec(module))


if __name__ == "__main__":
    unittest.main()
