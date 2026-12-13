import csv
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "sp500_forward_eps_pre_factset_1988_2017.csv"


class TestForwardEpsPreFactset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with DATA.open(encoding="utf-8-sig", newline="") as file:
            cls.rows = list(csv.DictReader(file))

    def test_353_meses_consecutivos_y_frontera_factset(self):
        self.assertEqual(len(self.rows), 353)
        dates = [r["fecha"] for r in self.rows]
        expected = []
        year, month = 1988, 1
        while (year, month) <= (2017, 5):
            expected.append(f"{year}-{month:02d}-01")
            month += 1
            if month == 13:
                year += 1
                month = 1
        self.assertEqual(dates, expected)
        self.assertEqual(len(set(dates)), len(dates))
        self.assertEqual(sum(r["proveedor_forward_pe"] == "Fed / Refinitiv-IBES" for r in self.rows), 12)
        self.assertEqual(sum(r["proveedor_forward_pe"] == "Fed / LSEG-IBES" for r in self.rows), 341)
        self.assertTrue(all(r["uso"] == "principal_pre_factset" for r in self.rows))

    def test_fuentes_clasificacion_y_formula(self):
        for row in self.rows:
            price = float(row["precio_indice"])
            pe = float(row["forward_pe"])
            eps = float(row["forward_eps"])
            self.assertGreater(price, 0, row["fecha"])
            self.assertGreater(pe, 0, row["fecha"])
            self.assertGreater(eps, 0, row["fecha"])
            self.assertAlmostEqual(eps, price / pe, delta=0.006, msg=row["fecha"])
            self.assertEqual(row["frecuencia"], "mensual")
            self.assertEqual(row["tipo_dato_forward_pe"], "tabular")
            self.assertEqual(row["tipo_dato_forward_eps"], "derivado")
            self.assertTrue(row["url_precio"].startswith("https://finance.yahoo.com/"))
            self.assertTrue(row["url_forward_pe"].startswith("https://www.federalreserve.gov/"))
        self.assertIn("Powell", self.rows[0]["fuente_forward_pe"])
        self.assertIn("May 2025", self.rows[12]["fuente_forward_pe"])
        self.assertEqual(self.rows[24]["fecha"], "1990-01-01")
        self.assertEqual(self.rows[24]["proveedor_forward_pe"], "Fed / LSEG-IBES")
        self.assertEqual(self.rows[-1]["fecha"], "2017-05-01")


if __name__ == "__main__":
    unittest.main()
