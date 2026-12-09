import csv
import unittest
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "sp500_forward_eps_lseg_1990_2026.csv"


def months_between(start_year, start_month, end_year, end_month):
    result = []
    year, month = start_year, start_month
    while (year, month) <= (end_year, end_month):
        result.append(f"{year}-{month:02d}-01")
        month += 1
        if month == 13:
            year += 1
            month = 1
    return result


class TestSp500ForwardEpsLseg(unittest.TestCase):
    def test_cobertura_fechas_y_segmentacion(self):
        with DATA.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))

        self.assertEqual(len(rows), 442)
        expected = months_between(1990, 1, 2026, 10)
        dates = [row["fecha"] for row in rows]
        self.assertEqual(dates, expected)
        self.assertEqual(len(set(dates)), len(dates))

        principal = [r for r in rows if r["uso"] == "principal_hasta_2017-05"]
        overlap = [r for r in rows if r["uso"] == "control_solapamiento_factset"]
        self.assertEqual(len(principal), 329)
        self.assertEqual(len(overlap), 113)
        self.assertEqual(principal[0]["fecha"], "1990-01-01")
        self.assertEqual(principal[-1]["fecha"], "2017-05-01")
        self.assertEqual(overlap[0]["fecha"], "2017-06-01")
        self.assertEqual(overlap[-1]["fecha"], "2026-10-01")

    def test_precio_pe_eps_alineados_y_clasificados(self):
        with DATA.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))

        for row in rows:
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
            self.assertEqual(row["fuente_forward_pe"], "LSEG/IBES · Reserva Federal")
            self.assertEqual(row["fuente_precio"], "S&P 500 Price Index · Yahoo Finance (^GSPC)")
            self.assertIn("cierre mensual", row["convencion_fecha"])
            self.assertTrue(row["url_forward_pe"].startswith("https://www.federalreserve.gov/"))
            self.assertTrue(row["url_precio"].startswith("https://finance.yahoo.com/"))


if __name__ == "__main__":
    unittest.main()
