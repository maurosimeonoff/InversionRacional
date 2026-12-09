import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "sp500_forward_eps_yardeni_1979_1989_samples.csv"

class TestYardeniVisualSamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with DATA.open(encoding="utf-8-sig", newline="") as file:
            cls.rows = list(csv.DictReader(file))

    def test_fechas_trimestrales_y_cobertura(self):
        expected = [f"{y}-{m:02d}-01" for y in range(1979, 1990) for m in (1,4,7,10)]
        dates = [r["fecha"] for r in self.rows]
        self.assertEqual(len(dates), 44)
        self.assertEqual(dates, expected)
        self.assertEqual(len(set(dates)), 44)
        self.assertEqual(sum(d < "1988-01-01" for d in dates), 36)
        self.assertEqual(sum(d >= "1988-01-01" for d in dates), 8)

    def test_calidad_trazabilidad_y_precision(self):
        for r in self.rows:
            v = float(r["eps_operativo_forward_yardeni_usd_estimado"])
            self.assertGreater(v, 0)
            self.assertEqual(v, int(v))
            self.assertEqual(float(r["incertidumbre_absoluta_usd"]), 1.5)
            self.assertEqual(r["frecuencia_muestra"], "trimestral")
            self.assertEqual(r["frecuencia_fuente"], "mensual")
            self.assertEqual(r["tipo_dato"], "aproximado_digitalizado")
            self.assertEqual(r["escala_vertical"], "logaritmica")
            self.assertEqual(r["figura"], "Figura 2")
            self.assertEqual(r["pagina_pdf"], "1")
            self.assertIn("curva roja", r["metodo"])
            self.assertTrue(r["url_fuente"].endswith("/ts85cc.pdf"))
            self.assertTrue(r["url_control_secundario"].endswith("June-2009.pdf"))

    def test_control_fed_solo_en_meses_de_solapamiento(self):
        for r in self.rows:
            overlap = r["fecha"] >= "1988-01-01"
            self.assertEqual(bool(r["control_fed_eps_implicito_mismo_mes_usd"]), overlap)
            self.assertEqual(bool(r["diferencia_yardeni_vs_fed_pct_sin_calibrar"]), overlap)
            if overlap:
                self.assertGreater(float(r["control_fed_eps_implicito_mismo_mes_usd"]), 0)
                self.assertEqual(r["uso"], "control_visual_solapamiento_fed_1988_1989")
            else:
                self.assertEqual(r["uso"], "muestra_yardeni_pre1988")

if __name__ == "__main__":
    unittest.main()
