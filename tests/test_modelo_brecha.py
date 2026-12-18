"""Pruebas deterministas del cálculo estadístico de la pantalla Modelo."""

import json
import pathlib
import re
import shutil
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "actualizar.py").read_text(encoding="utf-8")


class ModeloBrechaTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js es necesario para ejecutar el cálculo JavaScript")
    def test_regresion_recupera_pendiente_y_estadisticos(self):
        # Ejecuta las mismas funciones estadísticas que usa el navegador.
        match = re.search(
            r"(function modeloGammaLog\(z\).*?)(?=function construirMuestrasModelo\()",
            SOURCE,
            re.S,
        )
        self.assertIsNotNone(match)
        datos = [
            {"year": 2000 + i, "x": float(i - 4), "y": 4.0 + 1.7 * (i - 4) + ruido}
            for i, ruido in enumerate([0.4, -0.7, 0.2, 0.8, -0.3, 0.5, -0.4, 0.1, -0.2, 0.6, -0.5, 0.3])
        ]
        script = (
            match.group(1)
            + "\nconst result=modeloFit("
            + json.dumps(datos)
            + "); console.log(JSON.stringify(result));"
        )
        result = json.loads(subprocess.run(
            ["node", "-e", script], capture_output=True, text=True, check=True
        ).stdout)
        self.assertEqual(result["n"], len(datos))
        self.assertAlmostEqual(result["b"], 1.7, delta=0.12)
        self.assertGreater(result["r2"], 0.95)
        self.assertGreater(result["se"], 0)
        self.assertGreaterEqual(result["p"], 0)
        self.assertLessEqual(result["p"], 1)
        self.assertEqual(len(result["ci"]), 2)
        self.assertEqual(len(result["years"]), 2)
        self.assertTrue(result["see"] >= 0)

    def test_pantalla_modelo_reutiliza_brecha_y_retorno_total_existentes(self):
        self.assertIn('id="nav7"', SOURCE)
        self.assertIn('id="p7"', SOURCE)
        self.assertIn("7:'modelo'", SOURCE)
        self.assertIn("function construirMuestrasModelo(modo)", SOURCE)
        self.assertIn("const prices=spxPrecioBacktest()", SOURCE)
        self.assertIn("SPX.past_brecha_band:SPX.brecha_band", SOURCE)
        self.assertIn("series_tbill3m", SOURCE)
        self.assertIn("if(tab===7)renderModeloBrecha()", SOURCE)
        self.assertIn("No se elige la más favorable", SOURCE)
        self.assertNotIn("docs/index.html", SOURCE[SOURCE.index("function renderModeloBrecha"):SOURCE.index("function renderSPX()")])


if __name__ == "__main__":
    unittest.main()
