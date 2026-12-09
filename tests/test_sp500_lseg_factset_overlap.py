import csv
import statistics
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "auditoria_empalme_lseg_factset_2017_2026.csv"


class TestLsegFactsetOverlap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with DATA.open(encoding="utf-8-sig", newline="") as file:
            cls.rows = list(csv.DictReader(file))

    def test_113_meses_completos_y_regla_de_emparejamiento(self):
        self.assertEqual(len(self.rows), 113)
        self.assertEqual(self.rows[0]["month"], "2017-06")
        self.assertEqual(self.rows[-1]["month"], "2026-10")
        expected = []
        year, month = 2017, 6
        while (year, month) <= (2026, 10):
            expected.append(f"{year}-{month:02d}")
            month += 1
            if month == 13:
                year += 1
                month = 1
        self.assertEqual([r["month"] for r in self.rows], expected)
        for row in self.rows:
            self.assertTrue(row["factset_date"].startswith(row["month"]))
            self.assertGreaterEqual(int(row["dias_hasta_cierre_mes"]), 0)
            self.assertLessEqual(int(row["dias_hasta_cierre_mes"]), 27)
            self.assertGreater(float(row["factset_pe"]), 0)
            self.assertGreater(float(row["lseg_pe"]), 0)
            self.assertTrue(row["factset_url"].startswith("https://advantage.factset.com/"))

    def test_factor_pe_y_eps_en_sentidos_inversos(self):
        ratios = [float(r["pe_ratio_lseg_over_factset"]) for r in self.rows]
        eps_ratios = [float(r["eps_ratio_lseg_over_factset"]) for r in self.rows]
        for row in self.rows:
            pe_ratio = float(row["pe_ratio_lseg_over_factset"])
            pe_factor = float(row["pe_factor_lseg_to_factset"])
            eps_ratio = float(row["eps_ratio_lseg_over_factset"])
            eps_factor = float(row["eps_factor_lseg_to_factset"])
            self.assertAlmostEqual(pe_ratio * pe_factor, 1.0, delta=2e-8)
            self.assertAlmostEqual(eps_ratio * eps_factor, 1.0, delta=2e-8)
            self.assertAlmostEqual(eps_ratio, pe_factor, delta=2e-8)
            self.assertAlmostEqual(eps_factor, pe_ratio, delta=2e-8)
        self.assertAlmostEqual(statistics.median(ratios), 1.0070, delta=0.0002)
        self.assertAlmostEqual(statistics.median(ratios[:12]), 1.0071, delta=0.0005)
        self.assertAlmostEqual(min(ratios), 0.8980, delta=0.0002)
        self.assertAlmostEqual(max(ratios), 1.1241, delta=0.0002)
        self.assertAlmostEqual(statistics.stdev(ratios), 0.0285, delta=0.0002)
        self.assertAlmostEqual(statistics.median(eps_ratios), 0.9930, delta=0.0003)


if __name__ == "__main__":
    unittest.main()
