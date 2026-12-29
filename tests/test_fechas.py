import unittest

from inversion_racional.comunes.fechas import iso


class NormalizacionFechasTests(unittest.TestCase):
    def test_fecha_iso_conserva_el_dia(self):
        self.assertEqual(iso("2026-12-29"), "2026-12-29")

    def test_fecha_con_hora_y_zona_se_normaliza(self):
        self.assertEqual(iso("2026-12-29T13:25:55-03:00"), "2026-12-29")

    def test_fecha_invalida_devuelve_none(self):
        self.assertIsNone(iso("no es una fecha"))

    def test_valores_ausentes_devuelven_none(self):
        self.assertIsNone(iso(None))
        self.assertIsNone(iso(""))


if __name__ == "__main__":
    unittest.main()
