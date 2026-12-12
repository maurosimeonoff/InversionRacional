import unittest
from pathlib import Path
from unittest.mock import patch

from ci_scope import (_range_fits, css_span, chart_label_span, chart_label_test_methods, CHART_LABEL_TEST, classify, hunks_fit, method_span, method_name_at,
                      relevant_files, workflow_outputs, classify_browser_tier,
                      without_ci_scope_markers, text_hunks, unit_test_result,
                      isolated_unit_test_path, WELCOME_SCREEN_SMOKE_TESTS,
                      welcome_source_spans, hunks_fit_regions, is_welcome_browser_method)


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

    def test_css_span_uses_page_template_not_earlier_preview_style(self):
        source = (
            "<style>preview</style>\n"
            "HTML_T = r'''\n"
            "<style>\n"
            "a{}\n"
            "</style>\n"
            "'''"
        )
        self.assertEqual(css_span(source), (3, 5))

    def test_welcome_test_span_stops_before_next_method(self):
        source = (
            "class T:\n"
            "    def test_bienvenida_escritorio_equilibra_retrato_cita_y_controles_en_un_eje(self):\n"
            "        self.assertTrue(True)\n"
            "    def test_otro(self):\n"
            "        pass\n"
        )
        self.assertEqual(method_span(source, "test_bienvenida_escritorio_equilibra_retrato_cita_y_controles_en_un_eje"), (2, 3))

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
    def test_css_changes_select_the_smallest_safe_browser_tier(self):
        self.assertEqual(classify_browser_tier(True, True, True), "micro")
        self.assertEqual(classify_browser_tier(True, True, False), "ui")
        self.assertEqual(classify_browser_tier(True, False, True), "smoke")
        self.assertEqual(classify_browser_tier(True, False, False), "ui")
        self.assertIsNone(classify_browser_tier(False, True, True))

    def test_push_sin_cambios_nuevos_no_repite_la_validacion_integral(self):
        with patch("ci_scope.git_text", return_value=""):
            plan = classify("same", "same", event_name="push")
        self.assertEqual(plan["tier"], "noop")
        self.assertFalse(plan["publish"])
        self.assertFalse(plan["refresh_industries"])

        # Una ejecución manual sin diff conserva el comportamiento integral.
        with patch("ci_scope.git_text", return_value=""):
            manual = classify("same", "same", event_name="workflow_dispatch")
        self.assertEqual(manual["tier"], "full")
        self.assertTrue(manual["publish"])
        self.assertTrue(manual["refresh_industries"])

    def test_narrativa_usa_suite_unitaria_sin_refresh_de_industrias(self):
        base_source = "def cluster():\n    return 1\n"
        head_source = "def cluster():\n    return 2\n"

        def fake_git_text(*args):
            if args[:2] == ("diff", "--name-only"):
                return "narrativa.py\n"
            if args[0] == "show" and args[1] == "base:narrativa.py":
                return base_source
            if args[0] == "show" and args[1] == "head:narrativa.py":
                return head_source
            raise AssertionError(f"Comando Git inesperado: {args!r}")

        with patch("ci_scope.git_text", side_effect=fake_git_text):
            plan = classify("base", "head")

        self.assertEqual(plan["tier"], "logic")
        self.assertTrue(plan["publish"])
        self.assertFalse(plan["refresh_industries"])

    def test_cambios_en_varios_modulos_unitarios_no_escalan_a_suite_de_navegador(self):
        def fake_git_text(*args):
            if args[:2] == ("diff", "--name-only"):
                return "tests/test_actualizar.py\ntests/test_narrativa.py\n"
            raise AssertionError(f"Comando Git inesperado: {args!r}")

        with patch("ci_scope.git_text", side_effect=fake_git_text):
            plan = classify("base", "head")

        self.assertEqual(plan["tier"], "logic")
        self.assertFalse(plan["publish"])
        self.assertFalse(plan["refresh_industries"])

    def test_clasificador_envia_cambio_de_etiquetas_a_regresion_puntual(self):
        base_source = (
            "/* CI_SCOPE:CSS_BEGIN */\n"
            "a{}\n"
            "/* CI_SCOPE:CSS_END */\n"
            "const pie=()=>({\n"
            "  /* CI_SCOPE:CHART_LABEL_STYLE_BEGIN */ textfont:{size:labelSize}, /* CI_SCOPE:CHART_LABEL_STYLE_END */\n"
            "  texttemplate:'%{text}',\n"
            "})"
        )
        head_source = base_source.replace(
            "textfont:{size:labelSize}",
            "textfont:{size:labelSize,color:'#D7B8FF'}",
        )

        def fake_git_text(*args):
            if args[:2] == ("diff", "--name-only"):
                return "actualizar.py\n"
            if args[0] == "show" and args[1] == "base:actualizar.py":
                return base_source
            if args[0] == "show" and args[1] == "head:actualizar.py":
                return head_source
            raise AssertionError(f"Comando Git inesperado: {args!r}")

        with patch("ci_scope.git_text", side_effect=fake_git_text):
            plan = classify("base", "head")

        self.assertEqual(plan["tier"], "targeted")
        self.assertEqual(plan["test_methods"], CHART_LABEL_TEST)
        self.assertTrue(plan["publish"])
        self.assertFalse(plan["refresh_industries"])

    def test_clasificador_no_acota_cambios_fuera_del_estilo_de_etiquetas(self):
        base_source = (
            "/* CI_SCOPE:CSS_BEGIN */\n"
            "a{}\n"
            "/* CI_SCOPE:CSS_END */\n"
            "const pie=()=>({\n"
            "  /* CI_SCOPE:CHART_LABEL_STYLE_BEGIN */ textfont:{size:labelSize}, /* CI_SCOPE:CHART_LABEL_STYLE_END */\n"
            "  texttemplate:'%{text}',\n"
            "})"
        )
        head_source = base_source.replace("texttemplate:'%{text}'", "texttemplate:'%{value}'")

        def fake_git_text(*args):
            if args[:2] == ("diff", "--name-only"):
                return "actualizar.py\n"
            if args[0] == "show" and args[1] == "base:actualizar.py":
                return base_source
            if args[0] == "show" and args[1] == "head:actualizar.py":
                return head_source
            raise AssertionError(f"Comando Git inesperado: {args!r}")

        with patch("ci_scope.git_text", side_effect=fake_git_text):
            plan = classify("base", "head")

        self.assertEqual(plan["tier"], "full")
        self.assertTrue(plan["refresh_industries"])

    def test_chart_label_style_automatically_selects_its_browser_regression(self):
        self.assertEqual(
            chart_label_test_methods(True, False, []),
            [CHART_LABEL_TEST],
        )
        self.assertEqual(chart_label_test_methods(True, True, []), [])
        self.assertEqual(
            chart_label_test_methods(True, True, ["test_other"]),
            ["test_other"],
        )
        self.assertEqual(chart_label_test_methods(False, False, []), [])

    def test_chart_label_style_scope_is_limited_to_its_single_property(self):
        before = (
            "const pie=()=>({\n"
            "  textfont:{size:labelSize},\n"
            "  texttemplate:'%{text}',\n"
            "})"
        )
        after = (
            "const pie=()=>({\n"
            "  /* CI_SCOPE:CHART_LABEL_STYLE_BEGIN */ textfont:{size:labelSize,color:'#D7B8FF'}, "
            "/* CI_SCOPE:CHART_LABEL_STYLE_END */\n"
            "  texttemplate:'%{text}',\n"
            "})"
        )
        normalized_before = without_ci_scope_markers(before)
        normalized_after = without_ci_scope_markers(after)
        changes = text_hunks(normalized_before, normalized_after)
        self.assertEqual(chart_label_span(normalized_before), (2, 2))
        self.assertEqual(chart_label_span(normalized_after), (2, 2))
        self.assertTrue(hunks_fit(
            changes, chart_label_span(normalized_before), chart_label_span(normalized_after)
        ))

        # Earlier CSS markers are stripped too; both the diff and its safe span
        # must use the same normalized line coordinates.
        prefixed_before = "/* CI_SCOPE:CSS_BEGIN */\na{}\n/* CI_SCOPE:CSS_END */\n" + before
        prefixed_after = "/* CI_SCOPE:CSS_BEGIN */\na{}\n/* CI_SCOPE:CSS_END */\n" + after
        normalized_prefixed_before = without_ci_scope_markers(prefixed_before)
        normalized_prefixed_after = without_ci_scope_markers(prefixed_after)
        prefixed_changes = text_hunks(normalized_prefixed_before, normalized_prefixed_after)
        self.assertTrue(hunks_fit(
            prefixed_changes,
            chart_label_span(normalized_prefixed_before),
            chart_label_span(normalized_prefixed_after),
        ))

        outside = after.replace("texttemplate:'%{text}'", "texttemplate:'%{value}'")
        outside_before = without_ci_scope_markers(after)
        outside_after = without_ci_scope_markers(outside)
        outside_changes = text_hunks(outside_before, outside_after)
        self.assertFalse(hunks_fit(
            outside_changes, chart_label_span(outside_before), chart_label_span(outside_after)
        ))

    def test_ci_scope_markers_do_not_create_product_diff(self):
        before = "<style>\n#w{}\n</style>"
        after = "<style>\n/* CI_SCOPE:CSS_BEGIN */\n#w{}\n/* CI_SCOPE:CSS_END */\n</style>"
        self.assertEqual(text_hunks(without_ci_scope_markers(before),
                                    without_ci_scope_markers(after)), [])

    def test_normalized_text_hunks_keep_insertions_and_replacements(self):
        self.assertEqual(text_hunks("a\nb\nc", "a\nx\nc"), [(2, 1, 2, 1)])
        self.assertEqual(text_hunks("a\nc", "a\nb\nc"), [(2, 0, 2, 1)])

    def test_ci_omits_optional_models_kept_in_runtime(self):
        ci = set((Path(__file__).resolve().parents[1] / "requirements-ci.txt").read_text().splitlines())
        runtime = set((Path(__file__).resolve().parents[1] / "requirements-runtime.txt").read_text().splitlines())
        optional = {"argostranslate", "sentence-transformers", "transformers<5", "sentencepiece"}
        self.assertTrue(optional.isdisjoint(ci))
        self.assertTrue(optional.issubset(runtime))

    def test_unit_requirements_exclude_browser_and_model_stacks(self):
        root = Path(__file__).resolve().parents[1]
        unit = set((root / "requirements-ci-unit.txt").read_text().splitlines())
        self.assertTrue({"numpy", "pandas", "requests", "openpyxl", "lxml", "pypdf"}.issubset(unit))
        fast = set((root / "requirements-ci-fast.txt").read_text().splitlines())
        self.assertTrue({"playwright", "pypdf"}.issubset(fast))
        self.assertTrue({
            "playwright", "argostranslate", "sentence-transformers",
            "transformers<5", "sentencepiece",
        }.isdisjoint(unit))

    def test_unit_module_allows_only_the_publication_cursor_as_extra_file(self):
        self.assertEqual(
            isolated_unit_test_path({
                "tests/test_actualizar.py",
                ".github/ultima_fuente_publicada.sha",
            }),
            "tests/test_actualizar.py",
        )
        self.assertIsNone(isolated_unit_test_path({
            "tests/test_actualizar.py",
            "tests/ci_scope.py",
            ".github/ultima_fuente_publicada.sha",
        }))
        self.assertIsNone(isolated_unit_test_path({
            "tests/test_welcome_browser.py",
            ".github/ultima_fuente_publicada.sha",
        }))

    def test_single_unit_test_module_runs_only_affected_methods(self):
        plan = unit_test_result("tests/test_actualizar.py", ["test_cartera", "test_pesos"])
        self.assertEqual(plan["tier"], "unit_targeted")
        self.assertEqual(plan["test_file"], "test_actualizar.py")
        self.assertEqual(plan["test_methods"], "test_cartera,test_pesos")
        self.assertFalse(plan["publish"])

    def test_single_unit_test_module_without_method_mapping_runs_that_file(self):
        plan = unit_test_result("tests/test_narrativa.py", [])
        self.assertEqual(plan["tier"], "unit_file")
        self.assertEqual(plan["test_file"], "test_narrativa.py")
        self.assertEqual(plan["test_methods"], "")

    def test_method_name_at_maps_changed_lines_and_ignores_nested_helpers(self):
        source = (
            "class T:\n"
            "    def test_first(self):\n"
            "        def helper():\n"
            "            return True\n"
            "        self.assertTrue(helper())\n"
            "    def test_second(self):\n"
            "        self.assertTrue(True)\n"
        )
        self.assertEqual(method_name_at(source, 4), "test_first")
        self.assertEqual(method_name_at(source, 7), "test_second")
        self.assertIsNone(method_name_at(source, 1))


    def test_welcome_regions_cover_only_its_css_html_and_javascript(self):
        before = (
            "<style>\n"
            "#w .fin-splash{position:fixed;opacity:1}\n"
            "@media(prefers-reduced-motion:reduce){\n"
            "@media(max-width:1450px),(max-height:850px){\n"
            "</style>\n"
            '<div class="fin-splash" id="finSplash">\n'
            "<p>Texto anterior</p>\n"
            '<a class="skip-link" href="#p1">Saltar</a>\n'
            "const CITA_BUFFETT_ACTUAL=await (async function(){\n"
            "const quote = 'anterior';\n"
            "pintarCuentaInicio();\nif($('spxNotes'))$('spxNotes').innerHTML='';\n"
        )
        after = before.replace("opacity:1", "opacity:.95").replace(
            "Texto anterior", "Texto nuevo"
        ).replace("quote = 'anterior'", "quote = 'nuevo'")
        after = after.replace(
            '<div class="fin-splash" id="finSplash">',
            '<!-- CI_SCOPE:WELCOME_HTML_BEGIN -->\n<div class="fin-splash" id="finSplash">',
        ).replace(
            '<a class="skip-link"',
            '<!-- CI_SCOPE:WELCOME_HTML_END -->\n<a class="skip-link"',
        ).replace(
            "const CITA_BUFFETT_ACTUAL=await (async function(){",
            "/* CI_SCOPE:WELCOME_JS_BEGIN */\nconst CITA_BUFFETT_ACTUAL=await (async function(){",
        ).replace(
            "pintarCuentaInicio();",
            "pintarCuentaInicio();\n/* CI_SCOPE:WELCOME_JS_END */",
        )
        old = without_ci_scope_markers(before)
        new = without_ci_scope_markers(after)
        hunks = text_hunks(old, new)
        self.assertTrue(all(span is not None for span in welcome_source_spans(old)))
        self.assertTrue(all(span is not None for span in welcome_source_spans(new)))
        self.assertTrue(hunks_fit_regions(
            hunks, welcome_source_spans(old), welcome_source_spans(new)
        ))
        outside = new + "def calcular_cartera(): return 2\n"
        self.assertFalse(hunks_fit_regions(
            text_hunks(old, outside), welcome_source_spans(old), welcome_source_spans(outside)
        ))

    def test_bienvenida_js_fragmentos_distribuidos_se_acotan(self):
        before = (
            "#w .fin-splash{position:fixed}\n"
            "@media(prefers-reduced-motion:reduce){\n"
            "@media(max-width:1450px),(max-height:850px){\n"
            '<div class="fin-splash" id="finSplash">\n'
            '<a class="skip-link" href="#p1">Saltar</a>\n'
            "function pintarCuentaInicio(){return 'anterior';}\n"
            "async function cargarNarrativa(){}\n"
            "const estadoInicial=$('finSplashStatus');estadoInicial.textContent='anterior';\n"
            "const AYUDA_PANTALLAS={};\n"
            "const CITA_BUFFETT_ACTUAL=await (async function(){return obtenerCita();})();\n"
            "if($('spxNotes'))$('spxNotes').innerHTML='';\n"
            "function cerrarBienvenida(){return 'anterior';}\n"
            "function avanzarCuentaInicio(ahora){}\n"
        )
        after = (
            before.replace("return 'anterior';", "return 'nueva';", 1)
            .replace("estadoInicial.textContent='anterior'", "estadoInicial.textContent='nueva'")
            .replace("obtenerCita()", "obtenerCitaVerificada()")
            .replace("function cerrarBienvenida(){return 'anterior';}",
                     "function cerrarBienvenida(){return 'nueva';}")
        )
        old, new = without_ci_scope_markers(before), without_ci_scope_markers(after)
        self.assertEqual(len(welcome_source_spans(old)), 6)
        self.assertEqual(len(welcome_source_spans(new)), 6)
        self.assertTrue(hunks_fit_regions(
            text_hunks(old, new), welcome_source_spans(old), welcome_source_spans(new)
        ))
        outside = new + "function calcular_cartera(){return 1;}\n"
        self.assertFalse(hunks_fit_regions(
            text_hunks(old, outside), welcome_source_spans(old), welcome_source_spans(outside)
        ))

    def test_cambio_de_bienvenida_ejecuta_solo_las_pruebas_de_esa_pantalla(self):
        source_before = (
            "<style>\n"
            "#w .fin-splash{position:fixed;opacity:1}\n"
            "@media(prefers-reduced-motion:reduce){\n"
            "</style>\n"
            '<div class="fin-splash" id="finSplash">\n'
            "<p>Texto anterior</p>\n"
            '<a class="skip-link" href="#p1">Saltar</a>\n'
            "const CITA_BUFFETT_ACTUAL=await (async function(){\n"
            "const quote = 'anterior';\n"
            "pintarCuentaInicio();\nif($('spxNotes'))$('spxNotes').innerHTML='';\n"
        )
        source_after = source_before.replace("opacity:1", "opacity:.95").replace(
            "Texto anterior", "Texto nuevo"
        ).replace("quote = 'anterior'", "quote = 'nuevo'")
        browser_before = (
            "class WelcomeTests:\n"
            "    def test_pausa_responde_durante_la_carga_y_los_controles_no_se_mueven(self):\n"
            "        return 'anterior'\n"
        )
        browser_after = browser_before.replace("'anterior'", "'nuevo'")
        browser_method = "test_pausa_responde_durante_la_carga_y_los_controles_no_se_mueven"

        def fake_git_text(*args):
            if args[:2] == ("diff", "--name-only"):
                return "actualizar.py\ntests/test_welcome_browser.py\n"
            if args[0] == "show":
                ref, path = args[1].split(":", 1)
                if path == "actualizar.py":
                    return source_before if ref == "base" else source_after
                if path == "tests/test_welcome_browser.py":
                    return browser_before if ref == "base" else browser_after
            if args[0] == "diff" and "--unified=0" in args:
                return "@@ -3 +3 @@\n"
            raise AssertionError(f"Comando Git inesperado: {args!r}")

        with patch("ci_scope.git_text", side_effect=fake_git_text):
            plan = classify("base", "head", event_name="push")

        self.assertEqual(plan["tier"], "targeted")
        self.assertEqual(plan["test_methods"], browser_method)
        self.assertTrue(plan["publish"])
        self.assertFalse(plan["refresh_industries"])

    def test_cambio_de_bienvenida_sin_pruebas_modificadas_usa_smoke_de_esa_pantalla(self):
        before = (
            "<style>\n#w .fin-splash{position:fixed;opacity:1}\n"
            "@media(prefers-reduced-motion:reduce){\n</style>\n"
            '<div class="fin-splash" id="finSplash">\n'
            "<p>Texto anterior</p>\n"
            '<a class="skip-link" href="#p1">Saltar</a>\n'
            "const CITA_BUFFETT_ACTUAL=await (async function(){\n"
            "const quote = 'anterior';\npintarCuentaInicio();\nif($('spxNotes'))$('spxNotes').innerHTML='';\n"
        )
        after = before.replace("Texto anterior", "Texto nuevo")

        def fake_git_text(*args):
            if args[:2] == ("diff", "--name-only"):
                return "actualizar.py\n"
            if args[0] == "show":
                return before if args[1] == "base:actualizar.py" else after
            raise AssertionError(f"Comando Git inesperado: {args!r}")

        with patch("ci_scope.git_text", side_effect=fake_git_text):
            plan = classify("base", "head", event_name="push")

        self.assertEqual(plan["tier"], "targeted")
        self.assertEqual(plan["test_methods"], ",".join(WELCOME_SCREEN_SMOKE_TESTS))
        self.assertFalse(plan["refresh_industries"])

    def test_cambios_fuera_de_la_bienvenida_no_se_acotan_a_esa_pantalla(self):
        before = (
            "<style>\n#w .fin-splash{position:fixed;opacity:1}\n"
            "@media(prefers-reduced-motion:reduce){\n</style>\n"
            '<div class="fin-splash" id="finSplash">\n'
            "<p>Texto anterior</p>\n"
            '<a class="skip-link" href="#p1">Saltar</a>\n'
            "const CITA_BUFFETT_ACTUAL=await (async function(){\n"
            "const quote = 'anterior';\n"
            "pintarCuentaInicio();\nif($('spxNotes'))$('spxNotes').innerHTML='';\n"
            "def calcular_cartera(): return 1\n"
        )
        after = before.replace("calcular_cartera(): return 1", "calcular_cartera(): return 2")

        def fake_git_text(*args):
            if args[:2] == ("diff", "--name-only"):
                return "actualizar.py\n"
            if args[0] == "show":
                return before if args[1] == "base:actualizar.py" else after
            raise AssertionError(f"Comando Git inesperado: {args!r}")

        with patch("ci_scope.git_text", side_effect=fake_git_text):
            plan = classify("base", "head", event_name="push")

        self.assertEqual(plan["tier"], "full")
        self.assertTrue(plan["refresh_industries"])



    def test_retrato_transition_se_clasifica_como_prueba_de_bienvenida(self):
        self.assertTrue(
            is_welcome_browser_method(
                "test_retrato_permanece_estatico_durante_lectura_y_guina_al_ingresar"
            )
        )

    def test_presentacion_con_cambio_unitario_no_refresca_industrias(self):
        base_source = (
            "HTML_T = r'''\n"
            "<style>\n"
            "#w .fin-splash{position:fixed;opacity:1}\n"
            "@media(max-width:1450px),(max-height:850px){\n"
            "</style>\n"
            "'''\n"
        )
        head_source = base_source.replace("opacity:1", "opacity:.95")

        def fake_git_text(*args):
            if args[:2] == ("diff", "--name-only"):
                return (
                    "actualizar.py\n"
                    "tests/test_actualizar.py\n"
                    ".github/workflows/publicar.yml\n"
                    ".github/workflows/backfill_factset_ttm.yml\n"
                )
            if args[0] == "show" and args[1] == "base:actualizar.py":
                return base_source
            if args[0] == "show" and args[1] == "head:actualizar.py":
                return head_source
            raise AssertionError(f"Comando Git inesperado: {args!r}")

        with patch("ci_scope.git_text", side_effect=fake_git_text):
            plan = classify("base", "head")

        self.assertEqual(plan["tier"], "logic")
        self.assertTrue(plan["publish"])
        self.assertFalse(plan["refresh_industries"])

if __name__ == "__main__":
    unittest.main()
