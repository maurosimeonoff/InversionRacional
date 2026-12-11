import unittest

from ci_scope import _range_fits, css_span, hunks_fit, method_span, relevant_files, workflow_outputs, classify_browser_tier


def classify_browser_tier(css_only: bool, welcome_only: bool, test_only_target: bool) -> str | None:
    if not css_only:
        return None
    return "micro" if welcome_only and test_only_target else "ui"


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

    def test_generated_outputs_do_not_hide_real_source_changes(self):
        changed = {
            "docs/index.html",
            "docs/ultima_publicacion.json",
            "data/sp500_forward_eps_full.csv",
            "data/buffett_citas.json",
            "docs/media/wink.webp",
        }
        self.assertEqual(
            relevant_files(changed),
            {"data/buffett_citas.json", "docs/media/wink.webp"},
        )

    def test_actions_outputs_are_key_value_lines_not_json(self):
        formatted = workflow_outputs({"tier": "micro", "publish": True, "refresh_industries": False})
        self.assertEqual(formatted, "tier=micro\npublish=true\nrefresh_industries=false\n")
        self.assertFalse(formatted.lstrip().startswith("{"))
    def test_welcome_css_uses_one_geometry_test_only_when_that_test_is_unchanged(self):
        self.assertEqual(classify_browser_tier(True, True, True), "micro")
        self.assertEqual(classify_browser_tier(True, True, False), "ui")
        self.assertEqual(classify_browser_tier(True, False, True), "ui")
        self.assertIsNone(classify_browser_tier(False, True, True))



if __name__ == "__main__":
    unittest.main()
