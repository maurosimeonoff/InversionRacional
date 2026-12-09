import csv
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "sp500_forward_pe_fed_1988_1989.csv"


class TestSp500FedForwardPe1988_1989(unittest.TestCase):
    def test_cobertura_mensual_y_trazabilidad_por_fuente(self):
        with DATA.open(encoding="utf-8-sig", newline="") as archivo:
            rows = list(csv.DictReader(archivo))

        self.assertEqual(len(rows), 24)
        fechas = [row["fecha"] for row in rows]
        esperadas = [
            f"{year}-{month:02d}-01"
            for year in (1988, 1989)
            for month in range(1, 13)
        ]
        self.assertEqual(fechas, esperadas)
        self.assertEqual(len(set(fechas)), len(fechas))

        for row in rows:
            self.assertGreater(float(row["forward_pe"]), 0)
            self.assertEqual(row["frecuencia"], "mensual")
            self.assertEqual(row["tipo_dato"], "tabular")
            self.assertTrue(row["url"].startswith("https://www.federalreserve.gov/"))

        for row in rows[:12]:
            self.assertEqual(row["fuente"], "Reserva Federal · Powell 28/11/2018")
            self.assertTrue(row["url"].endswith("/speech/powell20181128a1.htm"))

        for row in rows[12:]:
            self.assertEqual(row["fuente"], "Reserva Federal · Financial Stability Report May 2025")
            self.assertTrue(row["url"].endswith("/publications/2025-financial-stability-report-accessibility-tables.htm"))

        self.assertEqual(rows[0]["forward_pe"], "10.33")
        self.assertEqual(rows[-1]["forward_pe"], "11.8814382162163")
        self.assertGreater(len(rows[12]["forward_pe"].split(".")[1]), 2)


if __name__ == "__main__":
    unittest.main()
