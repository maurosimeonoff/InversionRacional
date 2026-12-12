from pathlib import Path
import unittest


class UnitDependenciesTests(unittest.TestCase):
    def test_unit_tier_declares_data_libraries_without_browser_or_model_packages(self):
        root = Path(__file__).resolve().parents[1]
        requirements = {
            line.strip().lower()
            for line in (root / "requirements-ci-unit.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        self.assertTrue({"numpy", "pandas", "requests", "openpyxl", "lxml", "pypdf"}.issubset(requirements))
        fast_requirements = {
            line.strip().lower()
            for line in (root / "requirements-ci-fast.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        self.assertTrue({"playwright", "pypdf"}.issubset(fast_requirements))
        self.assertTrue({
            "playwright", "argostranslate", "sentence-transformers",
            "transformers<5", "sentencepiece",
        }.isdisjoint(requirements))


if __name__ == "__main__":
    unittest.main()
