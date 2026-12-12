#!/usr/bin/env python3
"""Selecciona validaciones de CI por alcance; ante cualquier duda, usa el nivel integral."""
from __future__ import annotations

import argparse
import difflib
import re
import subprocess

UNIT_TEST_FILES = {
    "tests/test_actualizar.py",
    "tests/test_narrativa.py",
    "tests/test_sp500_forward_eps_lseg.py",
    "tests/test_sp500_forward_eps_pre_factset.py",
    "tests/test_sp500_lseg_factset_overlap.py",
    "tests/test_sp500_pre1990_data.py",
    "tests/test_sp500_yardeni_visual_samples.py",
}
APP_SOURCE_FILES = {"actualizar.py", "narrativa.py"}

SUPPORT_FILES = {
    ".github/workflows/actualizar.yml",
    ".github/workflows/backfill-factset.yml",
    ".github/workflows/publicar.yml",
    ".github/workflows/backfill_factset_ttm.yml",  # workflow retirado; su eliminación es metadata
    ".github/ultima_fuente_publicada.sha",
    "requirements-ci.txt",
    "requirements-ci-fast.txt",
    "requirements-ci-unit.txt",
    "requirements-runtime.txt",
    "tests/ci_scope.py",
    "tests/test_ci_scope.py",
    "tests/test_ci_unit_dependencies.py",  # módulo retirado; su eliminación es metadata
    "tests/run_unit_suite.py",
    "tests/test_unit_suite.py",
    "README.md",
}
GENERATED_FILES = {
    "docs/index.html",
    "docs/ultima_publicacion.json",
    "docs/ganancias_sp500_auditoria.csv",
    "docs/narrativa.json",
    "data/sp500_dias_chequeados.csv",
    "data/sp500_factset_backfill_checks.csv",
    "data/sp500_factset_backfill_state.json",
    "data/sp500_forward_eps_full.csv",
    "data/sp500_forward_eps_integrado.csv",
    "data/sp500_forward_pe_lseg.csv",
    "data/sp500_price_monthly.csv",
}
PUBLISH_PREFIXES = ("data/", "docs/")
WELCOME_TEST = "test_bienvenida_mantiene_proporciones_en_portatil_tablet_y_pantallas_grandes"
WELCOME_SCREEN_SMOKE_TESTS = [
    "test_bienvenida_escritorio_equilibra_retrato_cita_y_controles_en_un_eje",
    "test_bienvenida_movil_sigue_eje_editorial_y_no_desborda",
    "test_bienvenida_mantiene_proporciones_en_portatil_tablet_y_pantallas_grandes",
    "test_bienvenida_mantiene_control_unico_estado_accesible_y_kicker_en_una_linea",
    "test_pausa_responde_durante_la_carga_y_los_controles_no_se_mueven",
    "test_cita_buffett_cambia_en_cada_visita_sin_repetir_y_musica_arranca_apagada",
]
WELCOME_BROWSER_PREFIXES = (
    "test_bienvenida_", "test_marca_y_f5_", "test_cita_buffett_",
    "test_pausa_responde_", "test_cuenta_regresiva_",
    "test_reanudacion_sincroniza_", "test_mide_pintado_",
    "test_retrato_permanece_",
)
CHART_LABEL_TEST = "test_acento_de_cobertura_y_etiquetas_de_consolidado_es_claro_y_coherente"
CI_SCOPE_MARKER = re.compile(
    r"(?m)^[ \t]*/\* CI_SCOPE:(?:CSS|WELCOME_CSS)_(?:BEGIN|END) \*/[ \t]*\n?"
    r"|/\* CI_SCOPE:CHART_LABEL_STYLE_(?:BEGIN|END) \*/"
    r"|<!-- CI_SCOPE:WELCOME_HTML_(?:BEGIN|END) -->[ \t]*\n?"
    r"|/\* CI_SCOPE:WELCOME_JS(?:_[A-Z]+)?_(?:BEGIN|END) \*/[ \t]*\n?"
)


def without_ci_scope_markers(text: str) -> str:
    """Remove classifier-only comments so they never count as product changes."""
    return CI_SCOPE_MARKER.sub("", text)


def text_hunks(old_text: str, new_text: str) -> list[tuple[int, int, int, int]]:
    """Diff normalized source text, keeping line spans independent of CI markers."""
    old_lines, new_lines = old_text.splitlines(), new_text.splitlines()
    hunks = []
    for tag, old_start, old_end, new_start, new_end in difflib.SequenceMatcher(
        a=old_lines, b=new_lines, autojunk=False
    ).get_opcodes():
        if tag != "equal":
            hunks.append((old_start + 1, old_end - old_start,
                          new_start + 1, new_end - new_start))
    return hunks


def git_text(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, text=True, capture_output=True).stdout


def changed_files(base: str, head: str) -> set[str]:
    return {x for x in git_text("diff", "--name-only", base, head).splitlines() if x}


def relevant_files(files: set[str]) -> set[str]:
    """Remove generated outputs; they do not represent unbuilt source changes."""
    return set(files) - GENERATED_FILES


def workflow_outputs(result: dict[str, object]) -> str:
    """Format GitHub Actions outputs as key=value lines, never raw JSON."""
    lines = []
    for key, value in result.items():
        normalized = str(value).lower() if isinstance(value, bool) else str(value)
        if "\n" in normalized or "\r" in normalized:
            raise ValueError(f"El valor de salida {key!r} contiene saltos de línea.")
        lines.append(f"{key}={normalized}")
    return "\n".join(lines) + "\n"


def diff_hunks(base: str, head: str, path: str) -> list[tuple[int, int, int, int]]:
    diff = git_text("diff", "--unified=0", base, head, "--", path)
    hunks = []
    pattern = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
    for line in diff.splitlines():
        match = pattern.match(line)
        if match:
            old_start, old_count, new_start, new_count = match.groups()
            hunks.append((
                int(old_start), int(old_count or 1),
                int(new_start), int(new_count or 1),
            ))
    return hunks


def _line_span(text: str, begin_marker: str, end_marker: str,
               fallback_begin: str | None = None,
               fallback_end: str | None = None) -> tuple[int, int] | None:
    lines = text.splitlines()
    begin = next((i + 1 for i, line in enumerate(lines) if begin_marker in line), None)
    if begin is None and fallback_begin:
        begin = next((i + 1 for i, line in enumerate(lines) if fallback_begin in line), None)
    if begin is None:
        return None
    start_index = begin - 1
    end = next((i + 1 for i, line in enumerate(lines[start_index:], start_index)
                if end_marker in line), None)
    if end is None and fallback_end:
        end = next((i + 1 for i, line in enumerate(lines[start_index:], start_index)
                    if fallback_end in line), None)
    if end is None or begin > end:
        return None
    return begin, end


def css_span(text: str) -> tuple[int, int] | None:
    # Prefer explicit markers. Before marker adoption, anchor to the page template,
    # not the smaller standalone HTML preview that appears earlier in the source.
    marked = _line_span(text, "CI_SCOPE:CSS_BEGIN", "CI_SCOPE:CSS_END")
    if marked is not None:
        return marked

    lines = text.splitlines()
    template = next((i for i, line in enumerate(lines) if "HTML_T = r'''" in line), None)
    if template is None:
        return _line_span(text, "CI_SCOPE:CSS_BEGIN", "CI_SCOPE:CSS_END",
                          fallback_begin="<style>", fallback_end="</style>")
    begin = next((i + 1 for i in range(template + 1, len(lines))
                  if "<style>" in lines[i]), None)
    if begin is None:
        return None
    end = next((i + 1 for i in range(begin, len(lines))
                if "</style>" in lines[i]), None)
    if end is None or begin > end:
        return None
    return begin, end


def welcome_css_span(text: str) -> tuple[int, int] | None:
    # El cierre actual incluye el bloque horizontal posterior al media de movimiento reducido.
    span = _line_span(
        text, "CI_SCOPE:WELCOME_CSS_BEGIN", "CI_SCOPE:WELCOME_CSS_END",
        fallback_begin="#w .fin-splash{position:fixed",
        fallback_end="@media(max-width:1450px),(max-height:850px)",
    )
    if span is not None:
        return span
    # Compatibilidad con fixtures y páginas anteriores al bloque horizontal.
    return _line_span(
        text, "CI_SCOPE:WELCOME_CSS_BEGIN", "CI_SCOPE:WELCOME_CSS_END",
        fallback_begin="#w .fin-splash{position:fixed",
        fallback_end="@media(prefers-reduced-motion:reduce)",
    )


def welcome_html_span(text: str) -> tuple[int, int] | None:
    return _line_span(
        text, "CI_SCOPE:WELCOME_HTML_BEGIN", "CI_SCOPE:WELCOME_HTML_END",
        fallback_begin='<div class="fin-splash" id="finSplash"',
        fallback_end='<a class="skip-link"',
    )


def welcome_js_span(text: str) -> tuple[int, int] | None:
    return _line_span(
        text, "CI_SCOPE:WELCOME_JS_BEGIN", "CI_SCOPE:WELCOME_JS_END",
        fallback_begin="const CITA_BUFFETT_ACTUAL=await (async function(){",
        fallback_end="if($('spxNotes'))",
    )


def welcome_source_spans(text: str) -> list[tuple[int, int]]:
    """Return each isolated CSS, HTML and JavaScript block belonging to the welcome screen."""
    spans = [
        # La fuente tipográfica de la cita vive en el <head>, fuera del CSS;
        # se clasifica dentro de la pantalla de bienvenida para mantener el CI acotado.
        _line_span(text, "Source+Serif+4:", "Source+Serif+4:"),
        welcome_css_span(text),
        welcome_html_span(text),
        welcome_js_span(text),
        _line_span(
            text, "CI_SCOPE:WELCOME_JS_EARLY_BEGIN", "CI_SCOPE:WELCOME_JS_EARLY_END",
            fallback_begin="function pintarCuentaInicio(){",
            fallback_end="async function cargarNarrativa(){",
        ),
        _line_span(
            text, "CI_SCOPE:WELCOME_JS_INIT_BEGIN", "CI_SCOPE:WELCOME_JS_INIT_END",
            fallback_begin="const estadoInicial=$('finSplashStatus');",
            fallback_end="const AYUDA_PANTALLAS={",
        ),
        _line_span(
            text, "CI_SCOPE:WELCOME_JS_CLOSE_BEGIN", "CI_SCOPE:WELCOME_JS_CLOSE_END",
            fallback_begin="function cerrarBienvenida(){",
            fallback_end="function avanzarCuentaInicio(ahora){",
        ),
    ]
    return [span for span in spans if span is not None]


def chart_label_span(text: str) -> tuple[int, int] | None:
    """Limit fast visual classification to the pie-label style property only."""
    return _line_span(
        text,
        "CI_SCOPE:CHART_LABEL_STYLE_BEGIN",
        "CI_SCOPE:CHART_LABEL_STYLE_END",
        fallback_begin="textfont:{size:labelSize",
        fallback_end="textfont:{size:labelSize",
    )


def method_span(text: str, method_name: str) -> tuple[int, int] | None:
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines)
                  if re.match(rf"\s*def {re.escape(method_name)}\(", line)), None)
    if start is None:
        return None
    end = len(lines)
    indent = len(lines[start]) - len(lines[start].lstrip())
    for i in range(start + 1, len(lines)):
        if re.match(r"\s*def ", lines[i]):
            next_indent = len(lines[i]) - len(lines[i].lstrip())
            if next_indent <= indent:
                end = i
                break
    return start + 1, end


def _range_fits(start: int, count: int, span: tuple[int, int] | None) -> bool:
    if span is None:
        return False
    low, high = span
    if count == 0:
        position = start - 1
        return low - 1 <= position <= high
    return start >= low and start + count - 1 <= high


def hunks_fit(hunks: list[tuple[int, int, int, int]],
              old_span: tuple[int, int] | None,
              new_span: tuple[int, int] | None) -> bool:
    if not hunks:
        return False
    return all(
        _range_fits(old_start, old_count, old_span)
        and _range_fits(new_start, new_count, new_span)
        for old_start, old_count, new_start, new_count in hunks
    )


def hunks_fit_regions(hunks: list[tuple[int, int, int, int]],
                      old_spans: list[tuple[int, int] | None],
                      new_spans: list[tuple[int, int] | None]) -> bool:
    """Require every changed hunk to remain inside the same named screen region."""
    if not hunks or len(old_spans) != len(new_spans):
        return False
    regions = [(old, new) for old, new in zip(old_spans, new_spans)
               if old is not None and new is not None]
    if not regions:
        return False
    return all(
        any(_range_fits(old_start, old_count, old)
            and _range_fits(new_start, new_count, new)
            for old, new in regions)
        for old_start, old_count, new_start, new_count in hunks
    )


def is_welcome_browser_method(method: str) -> bool:
    """Identify browser tests owned by the welcome screen, not by other tabs."""
    return method.startswith(WELCOME_BROWSER_PREFIXES)


def _show(ref: str, path: str) -> str:
    return git_text("show", f"{ref}:{path}")


def method_name_at(text: str, line_number: int) -> str | None:
    """Return the test method containing a 1-based source line."""
    active_name = None
    active_indent = None
    for row in text.splitlines()[:max(0, line_number)]:
        match = re.match(r"^(\s*)def (test_[A-Za-z0-9_]+)\(", row)
        if match:
            active_name = match.group(2)
            active_indent = len(match.group(1))
            continue
        other = re.match(r"^(\s*)def ", row)
        if other and active_name is not None and len(other.group(1)) <= active_indent:
            active_name = None
            active_indent = None
    return active_name


def changed_test_methods(base: str, head: str, path: str) -> list[str]:
    """Map each changed diff hunk to the test method it belongs to."""
    old_text = _show(base, path)
    new_text = _show(head, path)
    methods = set()
    for old_start, old_count, new_start, new_count in diff_hunks(base, head, path):
        if old_count:
            name = method_name_at(old_text, old_start)
            if name:
                methods.add(name)
        if new_count:
            name = method_name_at(new_text, new_start)
            if name:
                methods.add(name)
    return sorted(methods)


def classify_browser_tier(css_only: bool, welcome_only: bool, test_only_target: bool) -> str | None:
    if not css_only:
        return None
    if not test_only_target:
        return "ui"
    return "micro" if welcome_only else "smoke"


def isolated_unit_test_path(files: set[str]) -> str | None:
    """Allow the publication cursor beside one test module; reject mixed source changes."""
    candidates = set(files) - {".github/ultima_fuente_publicada.sha"}
    if len(candidates) != 1:
        return None
    path = next(iter(candidates))
    if (path.startswith("tests/test_") and path.endswith(".py")
            and path != "tests/test_welcome_browser.py"):
        return path
    return None


def unit_test_result(path: str, methods: list[str]) -> dict[str, object]:
    """Return an isolated unit-test plan for one changed test module."""
    return {
        "tier": "unit_targeted" if methods else "unit_file",
        "test_file": path.rsplit("/", 1)[-1],
        "test_methods": ",".join(methods),
        "publish": False,
        "refresh_industries": False,
        "reason": (
            f"Solo cambió {path}: ejecutar {len(methods)} prueba(s) afectada(s)."
            if methods else f"Solo cambió {path}: ejecutar ese módulo completo."
        ),
    }


def chart_label_test_methods(chart_labels_only: bool, browser_tests_changed: bool,
                            methods: list[str]) -> list[str]:
    """Run the label regression automatically for isolated pie-label style edits."""
    if chart_labels_only and not browser_tests_changed:
        return [CHART_LABEL_TEST]
    return methods


def classify(base: str, head: str, event_name: str = "workflow_dispatch") -> dict[str, object]:
    all_files = changed_files(base, head)
    if not all_files:
        if event_name == "workflow_dispatch":
            return {"tier": "full", "publish": True, "refresh_industries": True,
                    "reason": "Ejecución manual sin diff; se valida y publica el estado completo."}
        return {"tier": "noop", "publish": False, "refresh_industries": False,
                "reason": "Sin cambios nuevos: otra ejecución ya publicó el estado actual."}

    files = relevant_files(all_files)
    # CI_SCOPE comments only delimit source ranges; adding them must not trigger
    # a browser suite or mark the generated page as a product change.
    if "actualizar.py" in files:
        before = without_ci_scope_markers(_show(base, "actualizar.py"))
        after = without_ci_scope_markers(_show(head, "actualizar.py"))
        if before == after:
            files.remove("actualizar.py")
    if not files:
        return {"tier": "noop", "publish": False, "refresh_industries": False,
                "reason": "Solo cambiaron artefactos generados; la fuente ya fue validada."}

    path = isolated_unit_test_path(files)
    if path:
        try:
            methods = changed_test_methods(base, head, path)
        except subprocess.CalledProcessError:
            methods = []
        return unit_test_result(path, methods)

    publish = any(
        path in {"actualizar.py", "narrativa.py"} or path.startswith(PUBLISH_PREFIXES)
        for path in files
    )
    if files <= SUPPORT_FILES:
        return {"tier": "meta", "publish": False, "refresh_industries": False,
                "reason": "Solo cambió configuración, documentación o el selector de CI."}

    allowed = SUPPORT_FILES | APP_SOURCE_FILES | UNIT_TEST_FILES | {"tests/test_welcome_browser.py"}
    if files <= allowed:
        source_hunks = []
        css_only = False
        welcome_only = False
        chart_labels_only = False
        if "actualizar.py" in files:
            base_source_raw = _show(base, "actualizar.py")
            head_source_raw = _show(head, "actualizar.py")
            base_source = without_ci_scope_markers(base_source_raw)
            head_source = without_ci_scope_markers(head_source_raw)
            source_hunks = text_hunks(base_source, head_source)
            css_only = bool(source_hunks) and hunks_fit(
                source_hunks, css_span(base_source), css_span(head_source)
            )
            chart_labels_only = bool(source_hunks) and hunks_fit(
                source_hunks, chart_label_span(base_source), chart_label_span(head_source)
            )
            welcome_only = bool(source_hunks) and hunks_fit_regions(
                source_hunks, welcome_source_spans(base_source), welcome_source_spans(head_source)
            )

        presentation_only = css_only or chart_labels_only or welcome_only

        test_only_target = True
        test_methods = []
        browser_tests_changed = "tests/test_welcome_browser.py" in files
        if browser_tests_changed:
            base_test = _show(base, "tests/test_welcome_browser.py")
            head_test = _show(head, "tests/test_welcome_browser.py")
            test_only_target = hunks_fit(
                diff_hunks(base, head, "tests/test_welcome_browser.py"),
                method_span(base_test, WELCOME_TEST),
                method_span(head_test, WELCOME_TEST),
            )
            test_methods = changed_test_methods(base, head, "tests/test_welcome_browser.py")

        test_methods = chart_label_test_methods(
            chart_labels_only, browser_tests_changed, test_methods
        )

        # Una modificación confinada a la bienvenida valida esa pantalla, no el resto de la aplicación.
        screen_scope_files = {
            "actualizar.py", "tests/test_welcome_browser.py",
            ".github/ultima_fuente_publicada.sha",
        }
        if welcome_only and files <= screen_scope_files:
            if browser_tests_changed:
                if not test_methods or not all(is_welcome_browser_method(x) for x in test_methods):
                    test_methods = []
                else:
                    return {
                        "tier": "targeted",
                        "test_methods": ",".join(test_methods),
                        "publish": publish,
                        "refresh_industries": False,
                        "reason": "Solo cambió la bienvenida: ejecutar las pruebas de esa pantalla que cambiaron.",
                    }
            else:
                return {
                    "tier": "targeted",
                    "test_methods": ",".join(WELCOME_SCREEN_SMOKE_TESTS),
                    "publish": publish,
                    "refresh_industries": False,
                    "reason": "Solo cambió la bienvenida: ejecutar cuatro controles representativos de esa pantalla.",
                }

        if presentation_only and files & UNIT_TEST_FILES:
            return {
                "tier": "logic",
                "publish": publish,
                "refresh_industries": False,
                "reason": (
                    "Presentación acotada con cambios en pruebas unitarias: "
                    "suite unitaria y tres pruebas smoke de navegador."
                ),
            }

        if presentation_only:
            if test_methods:
                if welcome_only and WELCOME_TEST not in test_methods:
                    test_methods.insert(0, WELCOME_TEST)
                return {
                    "tier": "targeted",
                    "test_methods": ",".join(test_methods),
                    "publish": publish,
                    "refresh_industries": False,
                    "reason": "Presentación acotada y pruebas de navegador de los métodos afectados.",
                }
            tier = classify_browser_tier(presentation_only, welcome_only, test_only_target)
            return {
                "tier": tier,
                "publish": publish,
                "refresh_industries": False,
                "reason": (
                    "CSS de bienvenida: prueba geométrica puntual." if tier == "micro"
                    else "Presentación acotada: prueba smoke de carga y operación." if tier == "smoke"
                    else "El módulo de pruebas cambió fuera de métodos aislables: suite completa de navegador."
                ),
            }

        logic_files = {"narrativa.py"} | UNIT_TEST_FILES
        if files <= logic_files and files & logic_files:
            return {
                "tier": "logic",
                "publish": publish,
                "refresh_industries": False,
                "reason": (
                    "Cambios de lógica: suite unitaria completa sin repetir los navegadores, "
                    "más una prueba smoke de arranque."
                ),
            }

        if "actualizar.py" not in files and "tests/test_welcome_browser.py" in files:
            if test_methods:
                return {
                    "tier": "targeted",
                    "test_methods": ",".join(test_methods),
                    "publish": False,
                    "refresh_industries": False,
                    "reason": "Solo pruebas de navegador modificadas: ejecutar los métodos afectados.",
                }
            return {
                "tier": "ui",
                "publish": False,
                "refresh_industries": False,
                "reason": "Cambios en el módulo de navegador fuera de métodos de prueba.",
            }

    return {
        "tier": "full",
        "publish": publish,
        "refresh_industries": bool(publish and ("actualizar.py" in files or any(x.startswith("data/") for x in files))),
        "reason": "Cambio de lógica, datos o alcance no clasificable como presentación.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--event", choices=("push", "pull_request", "workflow_dispatch"),
                        default="workflow_dispatch")
    args = parser.parse_args()
    result = classify(args.base, args.head, event_name=args.event)
    print(workflow_outputs(result), end="")


if __name__ == "__main__":
    main()
