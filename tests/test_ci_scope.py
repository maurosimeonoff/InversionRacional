import unittest

from ci_scope import _range_fits, css_span, hunks_fit, method_span


class ScopeTests(unittest.TestCase):
    def test_insertions_inside_css_range_are_allowed(self):
        self.assertTrue(_range_fits(20, 0, (10, 30)))
        self.assertTrue(_range_fits(31, 0, (10, 30)))
        self.assertFalse(_range_fits(32, 0, (10, 30)))

    def test_replacement_must_remain_inside_region(self):
        self.assertTrue(_range_fits(12, 2, (10, 30)))
        self.assertFalse(_range_fits(29, 3, (10, 30)))

    def test_css_markers_define_the_presentation_region(self):
        source = "<style>\n/* CI_SCOPE:CSS_BEGIN */\na{}\n/* CI_SCOPE:CSS_END */\n</style>"
        self.assertEqual(css_span(source), (2, 4))

    def test_welcome_test_span_stops_before_next_method(self):
        source = (
            "class T:\n"
            "    def test_bienvenida_escritorio_equilibra_cita_atribucion_y_retrato(self):\n"
            "        self.assertTrue(True)\n"
            "    def test_otro(self):\n"
            "        pass\n"
        )
        self.assertEqual(method_span(source, "test_bienvenida_escritorio_equilibra_cita_atribucion_y_retrato"), (2, 3))

    def test_hunks_require_both_old_and_new_ranges_inside(self):
        self.assertTrue(hunks_fit([(12, 1, 12, 1)], (10, 20), (10, 20)))
        self.assertFalse(hunks_fit([(12, 1, 30, 1)], (10, 20), (10, 20)))


if __name__ == "__main__":
    unittest.main()
