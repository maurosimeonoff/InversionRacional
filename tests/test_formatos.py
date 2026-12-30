import unittest

from inversion_racional.comunes.formatos import fmt_mil_millones


class FormatosNumericosTests(unittest.TestCase):
    def test_formatea_importes_en_miles_de_millones(self):
        self.assertEqual(fmt_mil_millones(12_345_678_901), "US$ 12.3 mil millones")

    def test_conserva_separadores_de_miles(self):
        self.assertEqual(fmt_mil_millones(1_234_567_890_123), "US$ 1,234.6 mil millones")

    def test_admite_importes_negativos_y_cero(self):
        self.assertEqual(fmt_mil_millones(-2_360_000_000), "US$ -2.4 mil millones")
        self.assertEqual(fmt_mil_millones(0), "US$ 0.0 mil millones")


if __name__ == "__main__":
    unittest.main()
