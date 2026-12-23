"""Regresión: la pantalla histórica Modelo fue retirada de la interfaz."""

import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "actualizar.py").read_text(encoding="utf-8")


class PantallaModeloRetiradaTests(unittest.TestCase):
    def test_no_quedan_panel_navegacion_ni_ruta_modelo(self):
        self.assertNotIn('id="nav7"', SOURCE)
        self.assertNotIn('id="p7"', SOURCE)
        self.assertNotIn("7:'modelo'", SOURCE)
        self.assertNotIn("function renderModeloBrecha", SOURCE)
        self.assertNotIn("function construirMuestrasModelo", SOURCE)

    def test_volatilidad_conserva_su_panel_y_ruta(self):
        self.assertIn('id="nav8"', SOURCE)
        self.assertIn('id="p8"', SOURCE)
        self.assertIn("8:'volatilidad'", SOURCE)


if __name__ == "__main__":
    unittest.main()
