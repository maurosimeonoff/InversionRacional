import unittest

from inversion_racional.comunes.fechas import dmy, iso


class NormalizacionFechasTests(unittest.TestCase):
    def test_dmy_formatea_fecha_y_conserva_el_anio_corto(self):
        self.assertEqual(dmy("2026-12-29"), "29/12/26")

    def test_dmy_valores_ausentes_devuelven_sd(self):
        self.assertEqual(dmy(None), "s/d")
        self.assertEqual(dmy(""), "s/d")

    def test_dmy_fecha_invalida_conserva_value_error(self):
        with self.assertRaises(ValueError):
            dmy("2026-02-30")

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
