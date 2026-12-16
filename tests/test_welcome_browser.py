import functools
import json
import os
import importlib.util
import threading
import subprocess
import sys
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PLAYWRIGHT_AVAILABLE = importlib.util.find_spec("playwright") is not None
if PLAYWRIGHT_AVAILABLE:
    from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
HTML_PATH = ROOT / "docs" / "index.html"


class QuietHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Simulate GitHub Pages: /InversionRacional/ is served from the local docs/ folder.
        if path.startswith("/InversionRacional/"):
            path = "/docs/" + path[len("/InversionRacional/"):]
        elif path.rstrip("/") == "/InversionRacional":
            path = "/docs/"
        return super().translate_path(path)

    def log_message(self, format, *args):
        pass


@unittest.skipUnless(PLAYWRIGHT_AVAILABLE, "Playwright is required for browser regression tests")
class TestWelcomeBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Browser tests must use HTML rendered from the current actualizar.py,
        # not the last committed docs/index.html (which may be stale before CI build).
        build = subprocess.run(
            [sys.executable, str(ROOT / "actualizar.py"), "--build-from-cache"],
            cwd=str(ROOT), capture_output=True, text=True,
            env={**os.environ, "IR_SKIP_NARRATIVA": "1"},
        )
        if build.returncode:
            raise RuntimeError("Could not generate current browser-test page: " + build.stdout + build.stderr)
        if not HTML_PATH.is_file():
            raise RuntimeError(f"Missing generated page: {HTML_PATH}")
        payload_path = ROOT / "docs" / "ultima_publicacion.json"
        payload_debug = json.loads(payload_path.read_text(encoding="utf-8"))
        spx_debug = payload_debug.get("SPX", {})
        series_debug = spx_debug.get("series") or []
        ust_debug = spx_debug.get("ust10y_series") or []
        brecha_debug = [r for r in series_debug if r.get("brecha_pp") is not None]
        print("IR_SPX_BUILD_DIAGNOSTICO " + json.dumps({
            "error": spx_debug.get("error"),
            "latest": spx_debug.get("latest"),
            "count": spx_debug.get("count"),
            "series": len(series_debug),
            "ust10y": len(ust_debug),
            "brecha": len(brecha_debug),
            "first_brecha": brecha_debug[0] if brecha_debug else None,
            "last_brecha": brecha_debug[-1] if brecha_debug else None,
            "brecha_band_count": (spx_debug.get("brecha_band") or {}).get("count"),
        }, ensure_ascii=False))
        print("IR_SPX_BUILD_SALIDA " + (build.stdout or "")[-2500:])
        print("IR_SPX_BUILD_ERRORES " + (build.stderr or "")[-2500:])
        handler = functools.partial(QuietHandler, directory=str(ROOT))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(
            headless=True, channel=os.environ.get("IR_BROWSER_CHANNEL") or None)

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "browser", None):
            cls.browser.close()
        if getattr(cls, "playwright", None):
            cls.playwright.stop()
        if getattr(cls, "server", None):
            cls.server.shutdown()
            cls.server.server_close()
        if getattr(cls, "server_thread", None):
            cls.server_thread.join(timeout=2)

    def new_page(self, storage=None, freeze_auto=False, viewport=None, hold_payload=False, hold_quotes=False, hold_narrative=False):
        context = self.browser.new_context(
            viewport=viewport or {"width": 1280, "height": 680},
            device_scale_factor=1,
        )
        page = context.new_page()
        # Seed localStorage before app code runs and simulate a browser that rejects autoplay.
        seed = json.dumps(storage or {}, ensure_ascii=False)
        freeze = "true" if freeze_auto else "false"
        hold = "true" if hold_payload else "false"
        hold_quote = "true" if hold_quotes else "false"
        hold_news = "true" if hold_narrative else "false"
        page.add_init_script(f"""
            const seed = {seed};
            for (const [key, value] of Object.entries(seed)) localStorage.setItem(key, JSON.stringify(value));
            if ({freeze}) {{
                const nativeSetTimeout = window.setTimeout.bind(window);
                window.setTimeout = (fn, delay, ...args) =>
                    nativeSetTimeout(fn, delay === 4200 ? 60000 : delay, ...args);
            }}
            const nativeFetch = window.fetch.bind(window);
            window.fetch = (url, ...args) => {{
                const target = String(url);
                if ({hold_quote} && target.includes('buffett_citas.json')) {{
                    return new Promise((resolve, reject) => {{
                        window.__irReleaseQuotes = () => nativeFetch(url, ...args).then(resolve, reject);
                    }});
                }}
                if ({hold_news} && target.includes('narrativa.json')) {{
                    return new Promise((resolve, reject) => {{
                        window.__irReleaseNarrative = () => nativeFetch(url, ...args).then(resolve, reject);
                    }});
                }}
                if ({hold} && target.includes('ultima_publicacion.json')) {{
                    return new Promise((resolve, reject) => {{
                        window.__irReleasePayload = () => nativeFetch(url, ...args).then(resolve, reject);
                    }});
                }}
                return nativeFetch(url, ...args);
            }};
            window.__welcomeTexts = [];
            window.__entryClicks = 0;
            window.__irTimings = {{
                welcomeReadyMs: null,
                appContentReadyMs: null,
                firstUsableFrameMs: null,
                firstUsableBehindSplash: false
            }};
            const sampleWelcome = () => {{
                const status = document.getElementById('finSplashStatus');
                if (
                    window.__irTimings.welcomeReadyMs === null &&
                    status?.textContent.trim() === 'Ingresás en unos segundos'
                ) window.__irTimings.welcomeReadyMs = performance.now();
                if (window.__irTimings.welcomeReadyMs === null) requestAnimationFrame(sampleWelcome);
            }};
            const sampleFirstUsableFrame = () => {{
                const timing = window.__irTimings;
                const root = document.getElementById('w');
                const page = document.getElementById('p1');
                const nav = document.getElementById('nav1');
                const summary = document.getElementById('st')?.textContent.trim();
                const tableRows = document.querySelectorAll('#tf tbody tr').length;
                const controlsReady = ['topN', 'topCoverage', 'es'].every(id => document.getElementById(id));
                if (
                    timing.appContentReadyMs === null &&
                    root?.classList.contains('app-preparing') &&
                    page && getComputedStyle(page).display !== 'none' &&
                    nav?.getAttribute('aria-selected') === 'true' &&
                    summary && tableRows > 0 && controlsReady
                ) {{
                    timing.appContentReadyMs = performance.now();
                    requestAnimationFrame(() => requestAnimationFrame(() => {{
                        timing.firstUsableFrameMs = performance.now();
                        timing.firstUsableBehindSplash = root.classList.contains('app-preparing')
                            && !!document.getElementById('finSplash');
                    }}));
                }}
                if (timing.appContentReadyMs === null) requestAnimationFrame(sampleFirstUsableFrame);
            }};
            requestAnimationFrame(sampleWelcome);
            requestAnimationFrame(sampleFirstUsableFrame);
            const observeWelcome = () => {{
                const label = document.getElementById('finSplashPauseLabel');
                if (label) window.__welcomeTexts.push(label.textContent.trim());
                const root = document.documentElement;
                new MutationObserver(() => {{
                    const current = document.getElementById('finSplashPauseLabel');
                    if (current) window.__welcomeTexts.push(current.textContent.trim());
                }}).observe(root, {{subtree: true, childList: true, characterData: true}});
            }};
            document.addEventListener('DOMContentLoaded', observeWelcome, {{once: true}});
            HTMLMediaElement.prototype.play = function() {{
                return Promise.reject(new DOMException('Autoplay blocked in regression test', 'NotAllowedError'));
            }};
        """)
        # La URL pública usa la ruta del sitio GitHub Pages; mapearla al payload local del build.
        payload_path = ROOT / "docs" / "ultima_publicacion.json"
        payload_gzip_path = ROOT / "docs" / "ultima_publicacion.json.gz"

        def fulfill_payload(route):
            compressed = route.request.url.split("?", 1)[0].endswith(".gz")
            route.fulfill(
                path=str(payload_gzip_path if compressed else payload_path),
                content_type="application/gzip" if compressed else "application/json",
            )

        page.route("**/InversionRacional/ultima_publicacion.json*", fulfill_payload)
        page.goto(f"{self.base_url}/docs/index.html", wait_until="domcontentloaded")
        page.locator("#finSplashPause").wait_for(state="visible", timeout=10000)
        if hold_payload:
            page.wait_for_function("() => typeof window.__irReleasePayload === 'function'", timeout=10000)
        else:
            # Esperar a que el JSON se verifique y la cita se inicialice antes de leer el estado.
            page.wait_for_function(
                "() => document.getElementById('finSplashStatus')?.textContent === "
                "'Ingresás en unos segundos'",
                timeout=10000,
            )
        return context, page


    def enter_app(self, page):
        page.wait_for_function(
            "() => !document.getElementById('w').classList.contains('app-preparing')",
            timeout=30000,
        )

    def test_animacion_oraculo_permanece_visible_al_menos_1_8_segundos(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        page.wait_for_function(
            "() => document.getElementById('finSplashLoader') === null",
            timeout=5000,
        )
        elapsed = page.evaluate(
            "() => performance.now() - window.__IR_SPLASH_LOADER_STARTED_AT"
        )
        self.assertGreaterEqual(elapsed, 1790, f"El loader duró {elapsed:.0f} ms.")
        self.assertTrue(page.locator("#finSplashQuote .fin-splash-quote-text").is_visible())


    def test_filtro_qqq_conserva_0_5_y_eje_cobertura_solo_muestra_enteros(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function(
            "() => document.getElementById('g2')?.layout?.yaxis2?.tickvals?.length > 0",
            timeout=15000,
        )
        marks = page.evaluate("() => document.getElementById('g2').layout.yaxis2.tickvals")
        self.assertTrue(marks)
        self.assertTrue(all(isinstance(value, (int, float)) and float(value).is_integer() for value in marks))
        self.assertEqual(marks[0], 0)
        self.assertEqual(marks[-1] % 25, 0)

        field = page.locator('input[data-filter="minQ"]')
        field.fill("0.5")
        self.assertEqual(field.input_value(), "0.5")
        # Applying on Enter/blur must not rebuild on the intermediate decimal keystroke.
        field.press("Enter")
        page.wait_for_function(
            "() => document.querySelector('input[data-filter=\"minQ\"]')?.value === '0.5'",
            timeout=5000,
        )
        self.assertEqual(page.locator('input[data-filter="minQ"]').input_value(), "0.5")

    def test_acento_de_cobertura_y_etiquetas_de_consolidado_es_claro_y_coherente(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function(
            "() => document.getElementById('g2')?.data?.some(t => t.name === 'Cobertura') "
            "&& document.getElementById('g3')?.data?.[0]?.type === 'pie'",
            timeout=15000,
        )

        colores = page.evaluate("""() => {
            const cobertura = document.getElementById('g2');
            const dona = document.getElementById('g3');
            const traza = cobertura.data.find(t => t.name === 'Cobertura');
            return {
                linea: traza?.line?.color,
                marcador: traza?.marker?.color,
                eje: cobertura.layout.yaxis2?.tickfont?.color,
                titulo: cobertura.layout.yaxis2?.title?.font?.color,
                macro: dona.data[0]?.textfont?.color
            };
        }""")
        for elemento, color in colores.items():
            self.assertEqual(color, "#D7B8FF", {**colores, "elemento": elemento})

        # La misma etiqueta lavanda se conserva al alternar a la vista sectorial.
        page.locator("#drillBack").click()
        page.wait_for_function(
            "() => document.getElementById('g3')?.data?.[0]?.labels?.[0] !== 'SPY'",
            timeout=5000,
        )
        sector_color = page.evaluate(
            "() => document.getElementById('g3').data[0].textfont.color"
        )
        self.assertEqual(sector_color, "#D7B8FF")

    def test_consolidado_anillo_mantiene_el_centro_al_navegar_por_detalle(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function(
            "() => document.getElementById('g3')?._fullLayout "
            "&& document.getElementById('g3')?._fullData?.[0]?.type === 'pie'",
            timeout=15000,
        )

        def centro():
            return page.evaluate("""() => {
                const gd = document.getElementById('g3');
                const size = gd?._fullLayout?._size;
                const domain = gd?._fullData?.[0]?.domain;
                if (!gd || !size || !domain) return null;
                const rect = gd.getBoundingClientRect();
                return {
                    x: rect.left + size.l + size.w * (domain.x[0] + domain.x[1]) / 2,
                    y: rect.top + size.t + size.h * (domain.y[0] + domain.y[1]) / 2,
                    margin: {
                        l: gd._fullLayout.margin.l,
                        r: gd._fullLayout.margin.r,
                        t: gd._fullLayout.margin.t,
                        b: gd._fullLayout.margin.b,
                    },
                };
            }""")

        def etiquetas():
            return page.evaluate("() => document.getElementById('g3').data[0].labels")

        def comprobar_centro(referencia, nivel):
            actual = centro()
            self.assertIsNotNone(actual, f"No se pudo medir el anillo en {nivel}.")
            self.assertAlmostEqual(actual["x"], referencia["x"], delta=1.0, msg=f"Desplazamiento horizontal en {nivel}.")
            self.assertAlmostEqual(actual["y"], referencia["y"], delta=1.0, msg=f"Desplazamiento vertical en {nivel}.")
            self.assertEqual(actual["margin"], referencia["margin"], f"Los márgenes cambiaron en {nivel}.")

        titulo_previo = page.evaluate("""() => {
            const boton = document.getElementById('drillBack');
            const titulo = boton.title;
            boton.click();  // Cancela la transición automática antes de medir el centro.
            return titulo;
        }""")
        if titulo_previo.startswith("Ver distribución por sectores"):
            page.wait_for_function(
                "() => document.getElementById('g3')?.data?.[0]?.labels?.some(label => "
                "['Energía','Materiales','Industrial','Discrecional','Básico','Salud','Finanzas','Tecnología','Comunicación','Utilidades','Inmobiliario'].includes(label))",
                timeout=5000,
            )
        else:
            page.wait_for_function(
                "() => ['SPY','QQQ','BRK'].some(label => document.getElementById('g3')?.data?.[0]?.labels?.includes(label))",
                timeout=5000,
            )
        macro = page.evaluate(
            "() => ['SPY','QQQ','BRK'].some(label => document.getElementById('g3').data[0].labels.includes(label))"
        )
        if not macro:
            page.locator("#drillBack").click()
            page.wait_for_function(
                "() => ['SPY','QQQ','BRK'].some(label => document.getElementById('g3')?.data?.[0]?.labels?.includes(label))",
                timeout=5000,
            )
        referencia = centro()
        self.assertIsNotNone(referencia, "No se pudo medir el centro inicial del anillo.")

        page.locator("#drillBack").click()
        page.wait_for_function(
            "() => document.getElementById('g3')?.data?.[0]?.labels?.some(label => "
            "['Energía','Materiales','Industrial','Discrecional','Básico','Salud','Finanzas','Tecnología','Comunicación','Utilidades','Inmobiliario'].includes(label))",
            timeout=5000,
        )
        comprobar_centro(referencia, "vista por sectores")
        etiquetas_sector = etiquetas()

        sector = page.evaluate("""() => {
            const gd = document.getElementById('g3');
            const sectores = ['Energía','Materiales','Industrial','Discrecional','Básico','Salud','Finanzas','Tecnología','Comunicación','Utilidades','Inmobiliario'];
            const label = gd.data[0].labels.find(value => sectores.includes(value));
            if (!label || !gd.__finClickAction) throw new Error('No se encontró un sector seleccionable.');
            gd.__finClickAction({label});
            return label;
        }""")
        page.wait_for_function(
            "(previas) => JSON.stringify(document.getElementById('g3')?.data?.[0]?.labels) !== JSON.stringify(previas)",
            arg=etiquetas_sector,
            timeout=5000,
        )
        comprobar_centro(referencia, f"detalle de {sector}")
        etiquetas_industria = etiquetas()

        industria = page.evaluate("""() => {
            const gd = document.getElementById('g3');
            const label = gd.data[0].labels.find(value => value !== 'Resto');
            if (!label || !gd.__finClickAction) throw new Error('No se encontró una industria seleccionable.');
            gd.__finClickAction({label});
            return label;
        }""")
        page.wait_for_function(
            "(previas) => JSON.stringify(document.getElementById('g3')?.data?.[0]?.labels) !== JSON.stringify(previas)",
            arg=etiquetas_industria,
            timeout=5000,
        )
        comprobar_centro(referencia, f"detalle de {industria}")

        page.locator("#drillBack").click()
        page.wait_for_function(
            "(esperadas) => JSON.stringify(document.getElementById('g3')?.data?.[0]?.labels) === JSON.stringify(esperadas)",
            arg=etiquetas_industria,
            timeout=5000,
        )
        comprobar_centro(referencia, "regreso al sector")
        page.locator("#drillBack").click()
        page.wait_for_function(
            "(esperadas) => JSON.stringify(document.getElementById('g3')?.data?.[0]?.labels) === JSON.stringify(esperadas)",
            arg=etiquetas_sector,
            timeout=5000,
        )
        comprobar_centro(referencia, "regreso a sectores")
        page.locator("#drillBack").click()
        page.wait_for_function(
            "() => ['SPY','QQQ','BRK'].some(label => document.getElementById('g3')?.data?.[0]?.labels?.includes(label))",
            timeout=5000,
        )
        comprobar_centro(referencia, "regreso a macrocartera")



    def test_ayuda_superpuesta_en_todas_las_pantallas_cabe_en_notebook(self):
        context, page = self.new_page(viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)

        pantallas = (
            ("nav1", "Cartera"),
            ("nav2", "Comparativa"),
            ("nav6", "Ganancias del S&P 500"),
            ("nav5", "Resultados de Berkshire Hathaway"),
            ("nav4", "Privados"),
            ("nav7", "Narrativa de cartera"),
        )
        encabezados = (
            "Para qué sirve",
            "Cómo interpretar la información",
            "Premisas y limitaciones",
            "Fuentes y fechas",
        )
        viewports = (
            (1280, 680, "portátil de 14 pulgadas"),
            (1366, 768, "portátil de 14 pulgadas HD"),
        )

        for width, height, etiqueta in viewports:
            page.set_viewport_size({"width": width, "height": height})
            for nav, titulo in pantallas:
                with self.subTest(pantalla=etiqueta, seccion=titulo):
                    page.locator(f"#{nav}").click()
                    page.wait_for_function(
                        "(id) => document.getElementById(id)?.getAttribute('aria-selected') === 'true'",
                        arg=nav,
                        timeout=5000,
                    )
                    page.locator("#screenHelpButton").click()
                    page.locator("#screenHelpBackdrop").wait_for(state="visible", timeout=3000)

                    medidas = page.evaluate("""() => {
                        const rect = el => {
                            const r = el.getBoundingClientRect();
                            return {left:r.left, top:r.top, right:r.right, bottom:r.bottom,
                                width:r.width, height:r.height};
                        };
                        const backdrop = document.getElementById("screenHelpBackdrop");
                        const dialog = backdrop.querySelector(".screen-help-dialog");
                        const grid = dialog.querySelector(".screen-help-grid");
                        const cards = [...grid.querySelectorAll(".screen-help-card")].map(card => {
                            const body = card.querySelector(".screen-help-card-body");
                            return {
                                title:card.querySelector("h3")?.textContent.trim(),
                                text:body?.innerText.trim() || "",
                                rect:rect(card),
                                overflowX:card.scrollWidth-card.clientWidth,
                                overflowY:card.scrollHeight-card.clientHeight,
                                bodyOverflowX:body ? body.scrollWidth-body.clientWidth : 999,
                                bodyOverflowY:body ? body.scrollHeight-body.clientHeight : 999
                            };
                        });
                        const style = getComputedStyle(backdrop);
                        return {
                            backdrop:{...rect(backdrop),position:style.position,
                                zIndex:Number(style.zIndex),filter:style.backdropFilter || style.webkitBackdropFilter},
                            dialog:{...rect(dialog),overflowX:dialog.scrollWidth-dialog.clientWidth,
                                overflowY:dialog.scrollHeight-dialog.clientHeight},
                            grid:{...rect(grid),overflowX:grid.scrollWidth-grid.clientWidth,
                                overflowY:grid.scrollHeight-grid.clientHeight},
                            cards,
                            title:document.getElementById("screenHelpTitle").textContent.trim()
                        };
                    }""")

                    # Cerrar antes de asertar: un fallo visual no debe bloquear las pantallas siguientes.
                    page.keyboard.press("Escape")
                    page.locator("#screenHelpBackdrop").wait_for(state="hidden", timeout=3000)
                    foco_restaurado = page.evaluate("() => document.activeElement.id")

                    self.assertEqual(medidas["title"], f"Ayuda · {titulo}", medidas)
                    self.assertEqual([c["title"] for c in medidas["cards"]], list(encabezados), medidas)
                    self.assertTrue(all(c["text"] for c in medidas["cards"]), medidas)
                    self.assertEqual(medidas["backdrop"]["position"], "fixed", medidas)
                    self.assertGreater(medidas["backdrop"]["zIndex"], 1000, medidas)
                    self.assertAlmostEqual(medidas["backdrop"]["left"], 0, delta=1, msg=str(medidas))
                    self.assertAlmostEqual(medidas["backdrop"]["top"], 0, delta=1, msg=str(medidas))
                    self.assertGreaterEqual(medidas["backdrop"]["width"], width-1, medidas)
                    self.assertGreaterEqual(medidas["backdrop"]["height"], height-1, medidas)
                    self.assertGreaterEqual(medidas["dialog"]["left"], 0, medidas)
                    self.assertGreaterEqual(medidas["dialog"]["top"], 0, medidas)
                    self.assertLessEqual(medidas["dialog"]["right"], width+1, medidas)
                    self.assertLessEqual(medidas["dialog"]["bottom"], height+1, medidas)
                    self.assertLessEqual(medidas["dialog"]["overflowX"], 1, medidas)
                    self.assertLessEqual(medidas["dialog"]["overflowY"], 1, medidas)
                    self.assertLessEqual(medidas["grid"]["overflowX"], 1, medidas)
                    self.assertLessEqual(medidas["grid"]["overflowY"], 1, medidas)
                    for i, card in enumerate(medidas["cards"]):
                        self.assertGreater(card["rect"]["width"], medidas["dialog"]["width"]*0.94, medidas)
                        self.assertLessEqual(card["overflowX"], 1, medidas)
                        self.assertLessEqual(card["overflowY"], 1, medidas)
                        self.assertLessEqual(card["bodyOverflowX"], 1, medidas)
                        self.assertLessEqual(card["bodyOverflowY"], 1, medidas)
                        if i:
                            self.assertGreaterEqual(
                                card["rect"]["top"], medidas["cards"][i-1]["rect"]["bottom"]-1, medidas
                            )

                    self.assertEqual(foco_restaurado, "screenHelpButton")


    def test_establecer_solo_se_habilita_por_diferencias_reales_persistibles(self):
        context, page = self.new_page(
            storage={
                "cg_pesos_v1": {"S": 37, "Q": 33, "B": 30},
                "cg_ponderacion_posiciones_v1": 12,
                "cg_cartera_config_v1": {
                    "pesos": {"S": 37, "Q": 33, "B": 30},
                    "posiciones": 12,
                },
            },
            freeze_auto=True,
        )
        self.addCleanup(context.close)
        self.enter_app(page)

        guardar = page.locator("#es")
        self.assertEqual(page.locator("#carteraDirtyStatus").count(), 0)
        self.assertTrue(guardar.is_disabled())

        # Navegar entre pantallas no modifica parámetros persistibles.
        page.locator("#nav2").click()
        page.locator("#nav1").click()
        self.assertTrue(guardar.is_disabled())

        # Cambiar un preset habilita Establecer; volver a lo guardado lo apaga.
        page.locator("#spy100").click()
        page.wait_for_function("() => !document.getElementById('es').disabled", timeout=5000)
        self.assertFalse(guardar.is_disabled())
        page.locator("#restore").click()
        page.wait_for_function("() => document.getElementById('es').disabled", timeout=5000)
        self.assertTrue(guardar.is_disabled())

        # La cantidad de posiciones es persistible; deshacer el cambio vuelve a apagarlo.
        page.locator("#topN").fill("15")
        page.wait_for_function("() => !document.getElementById('es').disabled", timeout=5000)
        self.assertFalse(guardar.is_disabled())
        page.locator("#topN").fill("12")
        page.wait_for_function("() => document.getElementById('es').disabled", timeout=5000)
        self.assertTrue(guardar.is_disabled())

        # Guardar un cambio actualiza la línea base.
        page.locator("#topN").fill("15")
        page.wait_for_function("() => !document.getElementById('es').disabled", timeout=5000)
        guardar.click()
        page.wait_for_function("() => document.getElementById('es').disabled", timeout=5000)
        self.assertTrue(guardar.is_disabled())
        saved = page.evaluate("() => JSON.parse(localStorage.getItem('cg_cartera_config_v1'))")
        self.assertEqual(saved["posiciones"], 15)
        self.assertEqual(saved["pesos"], {"S": 37, "Q": 33, "B": 30})
        self.assertEqual(page.locator("#carteraDirtyStatus").count(), 0)

        # Un cambio posterior vuelve a habilitarlo; restaurar los parámetros guardados lo apaga.
        page.locator("#equalWeights").click()
        page.wait_for_function("() => !document.getElementById('es').disabled", timeout=5000)
        page.locator("#restore").click()
        page.wait_for_function("() => document.getElementById('es').disabled", timeout=5000)
        self.assertTrue(guardar.is_disabled())


    def test_narrativa_integrada_y_ruta_antigua_redirige(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)

        page.locator("#nav7").click()
        page.wait_for_function(
            "() => document.getElementById('nav7')?.getAttribute('aria-selected') === 'true' "
            "&& document.getElementById('p7')?.style.display !== 'none' "
            "&& document.getElementById('narrativaRows')",
            timeout=10000,
        )
        self.assertEqual(page.locator("#nav7").inner_text(), "Noticias")
        encabezado = page.locator("#nav7").evaluate(
            "(el) => el.closest('.nav-group').querySelector('.nav-heading').innerText"
        )
        self.assertEqual(encabezado, "NARRATIVA")
        self.assertEqual(page.locator("#p7 h1").inner_text(), "Narrativa de cartera")
        headers = page.locator("#p7 thead th").all_text_contents()
        self.assertEqual(headers, ["Exposición", "Hecho oficial", "Organismo", "Publicado"])
        rows = page.locator("#narrativaRows tr[data-narrativa]")
        self.assertLessEqual(rows.count(), 8)

        metrics = page.evaluate("""() => {
            const panel = document.getElementById('p7');
            const wrap = panel.querySelector('.narrativa-table-wrap');
            return {
                panelHeight: panel.clientHeight, panelScrollHeight: panel.scrollHeight,
                tableHeight: wrap.clientHeight, tableScrollHeight: wrap.scrollHeight,
                pageHeight: document.documentElement.scrollHeight, viewportHeight: innerHeight
            };
        }""")
        self.assertLessEqual(metrics["panelScrollHeight"], metrics["panelHeight"] + 1, metrics)
        self.assertLessEqual(metrics["tableScrollHeight"], metrics["tableHeight"] + 1, metrics)
        self.assertLessEqual(metrics["pageHeight"], metrics["viewportHeight"] + 2, metrics)

        if rows.count():
            first_row = rows.first
            first_row.click()
            detail = page.locator("#narrativaDetailBackdrop")
            detail.wait_for(state="visible", timeout=3000)
            self.assertEqual(page.locator("#narrativaDetailList .narrativa-article").count(), 1)
            self.assertTrue(page.locator("#narrativaDetailList a").get_attribute("href").startswith("https://"))
            page.keyboard.press("Escape")
            detail.wait_for(state="hidden", timeout=3000)
        else:
            self.assertIn(
                "No hubo publicaciones oficiales pertinentes",
                page.locator("#narrativaRows").inner_text(),
            )

        self.assertTrue(page.url.endswith("/noticias"))
        self.assertEqual(page.locator("#nav8").count(), 0)
        self.assertEqual(page.locator("#p8").count(), 0)

        # Las rutas antiguas siguen funcionando, pero la URL canónica es /noticias.
        for legacy in ("cables", "termometro"):
            page.evaluate("""(legacy) => {
                history.pushState({}, "", "/InversionRacional/" + legacy);
                window.dispatchEvent(new PopStateEvent("popstate"));
            }""", legacy)
            page.wait_for_function(
                "() => location.pathname.endsWith('/noticias') "
                "&& document.getElementById('nav7')?.getAttribute('aria-selected') === 'true'",
                timeout=10000,
            )
            self.assertTrue(page.url.endswith("/noticias"))

        # Simula el escritorio con DevTools acoplado: el viewport cae bajo 960 px.
        # Ninguna regla de composición puede volver a mostrar una vista inactiva.
        page.set_viewport_size({"width": 926, "height": 854})
        rutas = (("ganancias", "nav6", "p6"), ("resultados", "nav5", "p5"),
                 ("privados", "nav4", "p4"), ("noticias", "nav7", "p7"))
        paneles = ("p1", "p2", "p4", "p5", "p6", "p7")
        for ruta, nav, panel in rutas:
            page.evaluate("""(ruta) => {
                history.pushState({}, "", "/InversionRacional/" + ruta);
                window.dispatchEvent(new PopStateEvent("popstate"));
            }""", ruta)
            page.wait_for_function(
                """(ids) => {
                    const [ruta, navId, activo, paneles] = ids;
                    const boton = document.getElementById(navId);
                    if (!location.pathname.endsWith('/' + ruta)
                        || boton?.getAttribute('aria-selected') !== 'true') return false;
                    return paneles.every(id => {
                        const el = document.getElementById(id);
                        if (!el) return false;
                        if (id !== activo) return el.hidden && getComputedStyle(el).display === 'none';
                        const rect = el.getBoundingClientRect();
                        return !el.hidden && getComputedStyle(el).display !== 'none'
                            && rect.width > 0 && rect.height > 0;
                    });
                }""",
                arg=[ruta, nav, panel, list(paneles)],
                timeout=10000,
            )

            # La misma garantía debe cumplirse al hacer clic, no solo al cambiar la URL.
            nav_siguiente = "nav5" if nav == "nav6" else "nav6"
            page.locator("#" + nav_siguiente).click()
            panel_siguiente = "p5" if nav_siguiente == "nav5" else "p6"
            page.wait_for_function(
                """(ids) => {
                    const [navId, activo, paneles] = ids;
                    if (document.getElementById(navId)?.getAttribute('aria-selected') !== 'true') return false;
                    return paneles.every(id => {
                        const el = document.getElementById(id);
                        if (!el) return false;
                        const visible = getComputedStyle(el).display !== 'none';
                        if (id !== activo) return !visible;
                        const rect = el.getBoundingClientRect();
                        return visible && rect.width > 0 && rect.height > 0;
                    });
                }""",
                arg=[nav_siguiente, panel_siguiente, list(paneles)],
                timeout=10000,
            )
        self.assertTrue(page.url.endswith("/ganancias"))

    def test_noticias_lentas_no_bloquean_ganancias_resultados_ni_privados(self):
        context, page = self.new_page(freeze_auto=True, hold_narrative=True)
        self.addCleanup(context.close)
        self.enter_app(page)

        # La respuesta de Noticias queda pendiente: las otras pantallas deben arrancar igual.
        self.assertTrue(page.evaluate("typeof window.__irReleaseNarrative === 'function'"))

        for ancho, alto in ((1762, 854), (926, 854)):
            page.set_viewport_size({"width": ancho, "height": alto})

            page.locator("#nav6").click()
            page.wait_for_function(
                "() => document.getElementById('nav6')?.getAttribute('aria-selected') === 'true' "
                "&& !document.getElementById('p6').hidden "
                "&& document.getElementById('spxCombined')?._fullLayout "
                "&& (document.getElementById('spxCombined')._fullData||[]).some(t=>t.name==='Brecha')",
                timeout=30000,
            )
            medidas_spx = page.evaluate("""() => {
                const panel=document.getElementById('p6').getBoundingClientRect();
                const chart=document.getElementById('spxCombined').getBoundingClientRect();
                return {panel:{width:panel.width,height:panel.height},chart:{width:chart.width,height:chart.height},
                    traces:document.getElementById('spxCombined')._fullData?.length||0};
            }""")
            self.assertGreater(medidas_spx["chart"]["height"], 180, medidas_spx)
            self.assertGreater(medidas_spx["chart"]["width"], 300, medidas_spx)
            self.assertGreater(medidas_spx["traces"], 2, medidas_spx)

            page.locator("#nav5").click()
            page.wait_for_function(
                "() => { const flow=document.getElementById('brkFlow'); "
                "return document.getElementById('nav5')?.getAttribute('aria-selected') === 'true' "
                "&& !document.getElementById('p5').hidden "
                "&& (flow?._fullLayout || flow?.querySelector('.brk-fallback')); }",
                timeout=20000,
            )
            self.assertIn("Margen operativo", page.locator("#brkFinSub").inner_text())
            medidas_brk = page.locator("#brkFlow").evaluate(
                "el => ({width:el.getBoundingClientRect().width,height:el.getBoundingClientRect().height,"
                "rendered:el.classList.contains('js-plotly-plot')||!!el.querySelector('.brk-fallback')})"
            )
            self.assertGreater(medidas_brk["width"], 300, medidas_brk)
            self.assertGreater(medidas_brk["height"], 250, medidas_brk)
            self.assertTrue(medidas_brk["rendered"], medidas_brk)

            page.locator("#nav4").click()
            page.wait_for_function(
                "() => document.getElementById('nav4')?.getAttribute('aria-selected') === 'true' "
                "&& !document.getElementById('p4').hidden "
                "&& document.querySelectorAll('#p4 .sb li').length > 0",
                timeout=10000,
            )
            self.assertIn("67 negocios privados", page.locator("#privadosTitle").inner_text())
            self.assertGreater(page.locator("#p4 .sb").evaluate("el => el.getBoundingClientRect().height"), 250)

            page.locator("#nav7").click()
            self.assertFalse(page.locator("#p7").evaluate("el => el.hidden"))
            self.assertTrue(page.evaluate(
                "() => ['p4','p5','p6','p7'].every(id => document.getElementById('w').contains(document.getElementById(id)))"
            ), "Privados, Resultados, Ganancias y Noticias deben permanecer dentro del área principal.")
            self.assertIn("Consultando publicaciones oficiales", page.locator("#narrativaState").inner_text())
            medidas_noticias = page.evaluate("""() => {
                const rect = el => {
                    if (!el) return null;
                    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
                    return {x:r.x,y:r.y,width:r.width,height:r.height,display:s.display,
                        position:s.position,minHeight:s.minHeight,heightCSS:s.height,flex:s.flex,
                        hidden:!!el.hidden,overflow:s.overflow};
                };
                const w=document.getElementById('w'), nav=document.querySelector('.nav');
                const pages=document.querySelector('.pages'), p7=document.getElementById('p7');
                return {
                    viewport:{width:innerWidth,height:innerHeight},
                    root:rect(w),nav:rect(nav),pages:rect(pages),p7:rect(p7),
                    narrative:rect(p7.querySelector('.narrativa-view')||p7),
                    children:[...p7.children].map(el=>({tag:el.tagName,id:el.id,cls:el.className,box:rect(el)})),
                    wrap:rect(p7.querySelector('.narrativa-table-wrap')),
                    panels:['p1','p2','p4','p5','p6','p7'].map(id=>({id,box:rect(document.getElementById(id))}))
                };
            }""")
            self.assertGreater(medidas_noticias["wrap"]["height"], 250, medidas_noticias)

        page.evaluate("window.__irReleaseNarrative()")
        page.wait_for_function(
            "() => !document.getElementById('narrativaState')?.textContent.includes('Consultando')",
            timeout=10000,
        )
        self.assertIn("0", page.locator("#narrativaFoot").inner_text())

    def test_macro_click_100_y_flecha_restaura_cartera_previa(self):
        context, page = self.new_page(
            storage={
                "cg_pesos_v1": {"S": 37, "Q": 33, "B": 30},
                "cg_preset_activo_v1": "spy100",
                "cg_ponderacion_posiciones_v1": 12,
            },
            freeze_auto=True,
        )
        self.addCleanup(context.close)
        self.enter_app(page)

        self.assertEqual(page.locator("#restore").get_attribute("aria-pressed"), "true")
        self.assertEqual(page.locator("#spy100").get_attribute("aria-pressed"), "false")
        page.wait_for_function(
            "() => document.getElementById('g3')?.data?.[0]?.type === 'pie'",
            timeout=15000,
        )
        descriptions = page.evaluate("() => document.getElementById('g3').data[0].customdata")
        self.assertEqual(
            descriptions,
            ["SPDR S&P 500 ETF Trust", "Invesco QQQ Trust", "Berkshire Hathaway Inc."],
        )
        self.assertTrue(page.locator("#es").is_disabled())

        page.evaluate("""() => {
            const graph = document.getElementById('g3');
            if (typeof graph.emit !== 'function') throw new Error('Plotly event emitter is not available');
            graph.emit('plotly_click', {points: [{label: 'SPY', pointNumber: 0}]});
        }""")
        page.wait_for_function(
            "() => document.getElementById('nS').value === '100' && "
            "document.getElementById('nQ').value === '0' && document.getElementById('nB').value === '0'",
            timeout=5000,
        )
        self.assertEqual(page.locator("#spy100").get_attribute("aria-pressed"), "true")
        self.assertFalse(page.locator("#es").is_disabled())
        page.wait_for_function("() => document.getElementById('drillBack').title === 'Volver a la cartera anterior'", timeout=5000)
        self.assertIn("Volver a la cartera anterior", page.locator("#drillBack").get_attribute("title"))

        page.locator("#drillBack").click()
        page.wait_for_function(
            "() => document.getElementById('nS').value === '37' && "
            "document.getElementById('nQ').value === '33' && document.getElementById('nB').value === '30'",
            timeout=5000,
        )
        self.assertEqual(page.locator("#restore").get_attribute("aria-pressed"), "true")
        self.assertFalse(page.locator("#spy100").get_attribute("aria-pressed") == "true")
        self.assertTrue(page.locator("#es").is_disabled())

    def test_establecer_guarda_pesos_y_posiciones_y_vuelve_a_deshabilitarse(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        save = page.locator("#es")
        self.assertTrue(save.is_disabled())

        page.locator("#equalWeights").click()
        page.wait_for_function(
            "() => document.getElementById('nS').value === '34' && "
            "document.getElementById('nQ').value === '33' && document.getElementById('nB').value === '33'"
        )
        self.assertFalse(save.is_disabled())
        save.click()
        page.wait_for_function("() => document.getElementById('es').disabled")
        saved = page.evaluate("() => JSON.parse(localStorage.getItem('cg_cartera_config_v1'))")
        self.assertEqual(saved["pesos"], {"S": 34, "Q": 33, "B": 33})

        page.locator("#topN").fill("15")
        page.wait_for_function("() => !document.getElementById('es').disabled")
        save.click()
        page.wait_for_function("() => document.getElementById('es').disabled")
        saved = page.evaluate("() => JSON.parse(localStorage.getItem('cg_cartera_config_v1'))")
        self.assertEqual(saved["posiciones"], 15)
        self.assertEqual(saved["pesos"], {"S": 34, "Q": 33, "B": 33})

    def test_bienvenida_no_ofrece_ingreso_manual_y_finaliza_automaticamente(self):
        context, page = self.new_page()
        self.addCleanup(context.close)
        self.assertEqual(page.evaluate("window.devicePixelRatio"), 1)
        self.assertEqual(page.locator("#finSplashEnter").count(), 0)
        self.assertTrue(page.locator("#finSplashPause").is_visible())
        overflow = page.evaluate("""() => ({
            width: document.documentElement.scrollWidth - window.innerWidth,
            height: document.documentElement.scrollHeight - window.innerHeight
        })""")
        self.assertLessEqual(overflow["width"], 1, f"Horizontal overflow at 100% zoom: {overflow}")
        self.assertLessEqual(overflow["height"], 1, f"Vertical overflow at 100% zoom: {overflow}")

        page.wait_for_function(
            "() => !document.getElementById('w').classList.contains('app-preparing')",
            timeout=30000,
        )
        self.assertIn("Ingresando", page.evaluate("window.__welcomeTexts"))
        self.assertEqual(page.evaluate("window.__entryClicks"), 0)
        self.assertFalse(page.locator(".nav").get_attribute("inert"))
        self.assertFalse(page.locator(".pages").get_attribute("inert"))


    def test_retrato_permanece_estatico_durante_lectura_y_guina_al_ingresar(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        retrato = page.locator("#finSplashPortrait")
        imagen = page.locator("#finSplashPortrait .fin-splash-figure > image")
        self.assertTrue(retrato.is_visible())
        self.assertFalse(retrato.evaluate("el => el.classList.contains('is-winking')"))
        self.assertEqual(imagen.get_attribute("href"), "media/warren-buffett.webp?v=20261205b")
        posicion_retrato = retrato.bounding_box()
        controls_height_initial = page.locator(".fin-splash-controls").bounding_box()["height"]
        boton_ingreso = page.locator("#finSplashPause").bounding_box()
        self.assertAlmostEqual(
            boton_ingreso["x"] + boton_ingreso["width"] / 2,
            page.viewport_size["width"] / 2,
            delta=2,
        )
        page.wait_for_function(
            "() => document.getElementById('finSplashPortrait')?.classList.contains('is-winking')",
            timeout=30000,
        )
        posicion_durante_ingreso = retrato.bounding_box()
        for clave in ("x", "y", "width", "height"):
            self.assertAlmostEqual(
                posicion_retrato[clave],
                posicion_durante_ingreso[clave],
                delta=1,
            )
        page.wait_for_function(
            "() => document.getElementById('finSplash')?.classList.contains('is-entering') "
            "&& getComputedStyle(document.querySelector('.fin-splash-copy')).opacity === '0'",
            timeout=5000,
        )
        estado = page.evaluate("""() => {
            const style = selector => getComputedStyle(document.querySelector(selector));
            return {
                label: document.getElementById('finSplashPauseLabel').textContent.trim(),
                portrait: getComputedStyle(document.getElementById('finSplashPortrait')).visibility,
                brandOpacity: style('.fin-splash-brand-column').opacity,
                copyOpacity: style('.fin-splash-copy').opacity,
                statusOpacity: style('.fin-splash-status').opacity,
                legalOpacity: style('.fin-splash-legal').opacity,
                controlsDisplay: style('.fin-splash-controls').display,
                controlsVisibility: style('.fin-splash-controls').visibility,
                controlsHeight: document.querySelector('.fin-splash-controls').getBoundingClientRect().height,
                buttonDisplay: style('#finSplashPause').display,
                buttonHidden: document.getElementById('finSplashPause').hidden,
                buttonAriaLabel: document.getElementById('finSplashPause').getAttribute('aria-label'),
                buttonDisabled: document.getElementById('finSplashPause').disabled
            };
        }""")
        self.assertEqual(estado["label"], "Ingresando")
        self.assertEqual(estado["portrait"], "visible")
        for elemento in ("brandOpacity", "copyOpacity", "statusOpacity", "legalOpacity"):
            self.assertEqual(estado[elemento], "0", estado)
        self.assertEqual(estado["controlsDisplay"], "flex")
        self.assertEqual(estado["controlsVisibility"], "hidden")
        self.assertEqual(estado["buttonHidden"], True)
        self.assertEqual(estado["buttonDisplay"], "none")
        self.assertAlmostEqual(controls_height_initial, estado["controlsHeight"], delta=1)
        self.assertEqual(estado["buttonAriaLabel"], "Ingresando")
        self.assertTrue(estado["buttonDisabled"])
        self.assertEqual(page.locator("#finSplashCount").evaluate("el => getComputedStyle(el).display"), "none")
        self.assertEqual(imagen.get_attribute("href"), "media/warren-buffett.webp?v=20261205b")
        page.wait_for_function(
            "() => { const e = document.getElementById('finSplashPortrait'); return e && !e.classList.contains('is-winking'); }",
            timeout=3000,
        )
    def test_bienvenida_permite_pausar_y_reanudar_con_enter_y_espacio(self):
        for tecla in ("Enter", "Space"):
            with self.subTest(tecla=tecla):
                context, page = self.new_page(freeze_auto=True)
                try:
                    boton = page.locator("#finSplashPause")
                    boton.focus()
                    self.assertEqual(
                        page.evaluate("document.activeElement.id"),
                        "finSplashPause",
                    )
                    page.keyboard.press(tecla)
                    self.assertEqual(page.locator("#finSplashPauseLabel").inner_text(), "Reanudar lectura")
                    page.keyboard.press(tecla)
                    self.assertEqual(page.locator("#finSplashPauseLabel").inner_text(), "Pausar lectura")
                    self.assertEqual(page.locator("#finSplashEnter").count(), 0)
                finally:
                    context.close()


    def test_marca_y_f5_reinician_bienvenida_con_retrato_estatico(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        page.wait_for_function(
            "() => !document.getElementById('w').classList.contains('app-preparing')",
            timeout=30000,
        )

        page.locator(".brand").click()
        page.locator("#finSplash").wait_for(state="visible", timeout=10000)
        self.assertFalse(page.locator("#finSplashPortrait").evaluate(
            "el => el.classList.contains('is-winking')"
        ))

        page.keyboard.press("F5")
        page.locator("#finSplash").wait_for(state="visible", timeout=10000)
        self.assertFalse(page.locator("#finSplashPortrait").evaluate(
            "el => el.classList.contains('is-winking')"
        ))


    def test_cita_buffett_cambia_en_cada_visita_sin_repetir_y_musica_arranca_apagada(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)

        def estado(pagina):
            return pagina.evaluate("""() => {
                const clave = 'ir_buffett_citas_v2';
                const registro = JSON.parse(localStorage.getItem(clave) || 'null');
                return {
                    clave,
                    registro,
                    vistos: Array.isArray(registro?.vistos) ? registro.vistos : [],
                    cita: document.getElementById('finSplashQuote')?.textContent || '',
                    fuente: document.querySelector('#finSplashSource a')?.getAttribute('href') || null,
                    contador: document.getElementById('finSplashQuoteCount')?.textContent || '',
                    musica: document.getElementById('musicToggle')?.getAttribute('aria-pressed') || 'false'
                };
            }""")

        primera = estado(page)
        self.assertTrue(primera["cita"].strip())
        self.assertTrue(primera["fuente"])
        self.assertEqual(primera["contador"], "125 ideas")
        self.assertEqual(primera["clave"], "ir_buffett_citas_v2")
        self.assertNotIn("ip_hash", primera["registro"])
        self.assertFalse(page.evaluate("() => performance.getEntriesByType('resource').some(x => x.name.includes('ipify'))"))
        self.assertEqual(primera["registro"]["vistos"], primera["vistos"])
        self.assertEqual(len(primera["vistos"]), 1)
        self.assertEqual(primera["musica"], "false")

        # Una visita nueva restaura el historial persistido y elige una idea aún no vista.
        segunda_context, segunda_page = self.new_page(
            storage={primera["clave"]: primera["registro"]},
            freeze_auto=True,
        )
        self.addCleanup(segunda_context.close)
        segunda = estado(segunda_page)
        self.assertNotEqual(segunda["vistos"][-1], primera["vistos"][-1])
        self.assertNotEqual(segunda["cita"], primera["cita"])
        self.assertEqual(len(segunda["vistos"]), 2)
        self.assertTrue(segunda["fuente"])
        self.assertEqual(segunda["musica"], "false")

        # Un registro diario legado no puede forzar de nuevo la primera idea ni bloquear el ciclo.
        legado_context, legado_page = self.new_page(
            storage={
                "ir_buffett_citas_v1": [0],
                "ir_buffett_cita_diaria_v1": {"fecha": "2999-12-31", "indice": 0},
            },
            freeze_auto=True,
        )
        self.addCleanup(legado_context.close)
        legado = estado(legado_page)
        self.assertEqual(len(legado["vistos"]), 2)
        self.assertNotEqual(legado["vistos"][-1], 0)
        self.assertFalse(legado_page.evaluate("() => localStorage.getItem('ir_buffett_citas_v1')"))
        self.assertTrue(legado["cita"].strip())
        self.assertTrue(legado["fuente"])
        self.assertEqual(legado["musica"], "false")

        # Al agotar las 125 ideas, comienza un ciclo nuevo y no repite la última.
        # Extraer la función real de actualizar.py: vive dentro de la IIFE de bienvenida.
        codigo = (ROOT / "actualizar.py").read_text(encoding="utf-8")
        inicio = codigo.index("function elegirIndiceCitaBuffett(")
        fin = codigo.index(chr(10) + '}' + chr(10), inicio) + 2
        selector = codigo[inicio:fin]
        ciclo = page.evaluate("""(source) => {
            const elegir = new Function('return (' + source + ')')();
            let vistos = [];
            const emitidos = [];
            for (let i = 0; i < 125; i++) {
                const seleccion = elegir(125, vistos, () => 0.5);
                emitidos.push(seleccion.indice);
                vistos = seleccion.vistos;
            }
            const siguiente = elegir(125, vistos, () => 0.5);
            return {
                cantidad: emitidos.length,
                distintos: new Set(emitidos).size,
                ultima: emitidos[emitidos.length - 1],
                siguiente: siguiente.indice,
                vistosNuevoCiclo: siguiente.vistos
            };
        }""", selector)
        self.assertEqual(ciclo["cantidad"], 125)
        self.assertEqual(ciclo["distintos"], 125)
        self.assertNotEqual(ciclo["siguiente"], ciclo["ultima"])
        self.assertEqual(ciclo["vistosNuevoCiclo"], [ciclo["siguiente"]])



    def test_pausa_responde_durante_la_carga_y_los_controles_no_se_mueven(self):
        context, page = self.new_page(hold_payload=True)
        self.addCleanup(context.close)
        page.wait_for_function("() => typeof window.__irReleasePayload === 'function'", timeout=10000)

        pausa = page.locator("#finSplashPause")
        etiqueta = page.locator("#finSplashPauseLabel")
        self.assertEqual(etiqueta.inner_text(), "Pausar lectura")
        pausa.click()
        self.assertEqual(etiqueta.inner_text(), "Reanudar lectura")
        page.wait_for_function(
            "() => document.querySelector('#finSplashQuote .fin-splash-quote-text')?.textContent.trim()",
            timeout=10000,
        )
        page.wait_for_function("() => document.getElementById('finSplashLoader') === null", timeout=3000)
        self.assertTrue(page.locator("#finSplashQuote .fin-splash-quote-text").is_visible())
        self.assertEqual(page.locator("#finSplashQuote .fin-splash-loader").count(), 0)
        self.assertTrue(page.evaluate("() => typeof window.__irReleasePayload === 'function'"))

        snapshot = lambda: page.evaluate("""() => {
            const rect = selector => {
                const r = document.querySelector(selector).getBoundingClientRect();
                return {x:r.x,y:r.y,width:r.width,height:r.height,left:r.left,right:r.right,top:r.top,bottom:r.bottom};
            };
            return {
                portrait:rect('#finSplashPortrait'), pause:rect('#finSplashPause'),
                status:rect('#finSplashStatus'), brand:rect('.fin-splash-brand-column'),
                copy:rect('.fin-splash-copy'),
                kicker:rect('.fin-splash-kicker'), quote:rect('#finSplashQuote'),
                source:rect('#finSplashSource'), viewportCenter:innerWidth/2
            };
        }""")
        antes = snapshot()
        self.assertAlmostEqual((antes["portrait"]["left"]+antes["portrait"]["right"])/2, antes["viewportCenter"], delta=1, msg=str(antes))
        page.evaluate("window.__irReleasePayload()")
        page.wait_for_function(
            "() => document.getElementById('finSplashQuote')?.textContent.trim() "
            "&& !document.getElementById('finSplashQuote').classList.contains('is-loading')",
            timeout=10000,
        )
        page.wait_for_function(
            "() => document.getElementById('finSplashStatus')?.textContent.trim() === ''",
            timeout=10000,
        )
        cuenta_pausada = page.locator("#finSplashSeconds").inner_text()
        despues = snapshot()
        for elemento in ("portrait","pause","status","brand","kicker","quote","source"):
            for coordenada in ("x","y","width","height"):
                self.assertAlmostEqual(
                    antes[elemento][coordenada], despues[elemento][coordenada], delta=1,
                    msg=f"{elemento}.{coordenada}: {antes[elemento]} vs {despues[elemento]}"
                )
        self.assertAlmostEqual((despues["portrait"]["left"]+despues["portrait"]["right"])/2, despues["viewportCenter"], delta=1, msg=str(despues))
        # En horizontal, la bienvenida conserva un único eje editorial centrado.
        self.assertLessEqual(despues["brand"]["bottom"], despues["portrait"]["top"], despues)
        self.assertGreaterEqual(despues["copy"]["top"], despues["portrait"]["bottom"]-1, despues)
        self.assertGreaterEqual(despues["pause"]["top"], despues["copy"]["bottom"], despues)
        self.assertGreaterEqual(despues["status"]["top"], despues["pause"]["bottom"]-1, despues)
        self.assertGreaterEqual(despues["status"]["bottom"], despues["pause"]["top"], despues)
        self.assertLessEqual(
            page.locator("#finSplashQuote").evaluate("el => el.scrollHeight-el.clientHeight"),
            1,
            "La cita excede el alto reservado y puede desplazar la atribución."
        )
        self.assertFalse(page.locator("#finSplashQuote").get_attribute("aria-busy"))

        page.wait_for_timeout(700)
        self.assertEqual(page.locator("#finSplashSeconds").inner_text(), cuenta_pausada)
        self.assertEqual(etiqueta.inner_text(), "Reanudar lectura")
        pausa.click()
        self.assertEqual(etiqueta.inner_text(), "Pausar lectura")
        page.wait_for_function(
            "() => Number(document.getElementById('finSplashSeconds').textContent) < " + cuenta_pausada,
            timeout=3000,
        )

        # Pausar y reanudar solo cambia la visibilidad del estado; ningún elemento debe desplazarse.
        en_marcha = snapshot()
        pausa.click()
        page.wait_for_function(
            "() => document.getElementById('finSplashStatus')?.textContent.trim() === ''",
            timeout=3000,
        )
        en_pausa = snapshot()
        self.assertEqual(
            page.locator("#finSplashStatus").evaluate("el => getComputedStyle(el).position"),
            "static",
        )
        self.assertEqual(
            page.locator("#finSplashStatus").evaluate("el => getComputedStyle(el).visibility"),
            "hidden",
        )
        for elemento in ("portrait", "pause", "status", "brand", "copy", "kicker", "quote", "source"):
            for coordenada in ("x", "y", "width", "height"):
                self.assertAlmostEqual(
                    en_marcha[elemento][coordenada], en_pausa[elemento][coordenada], delta=1,
                    msg=f"Al pausar, {elemento}.{coordenada} cambió: "
                        f"{en_marcha[elemento]} vs {en_pausa[elemento]}"
                )

        pausa.click()
        page.wait_for_function(
            "() => document.getElementById('finSplashStatus')?.textContent.startsWith('Ingresás')",
            timeout=3000,
        )
        reanudada = snapshot()
        for elemento in ("portrait", "pause", "status", "brand", "copy", "kicker", "quote", "source"):
            for coordenada in ("x", "y", "width", "height"):
                self.assertAlmostEqual(
                    en_marcha[elemento][coordenada], reanudada[elemento][coordenada], delta=1,
                    msg=f"Al reanudar, {elemento}.{coordenada} cambió: "
                        f"{en_marcha[elemento]} vs {reanudada[elemento]}"
                )


    def test_bienvenida_movil_sigue_eje_editorial_y_no_desborda(self):
        context, page = self.new_page(hold_payload=True, viewport={"width": 390, "height": 844})
        self.addCleanup(context.close)
        page.wait_for_function("() => typeof window.__irReleasePayload === 'function'", timeout=10000)
        page.wait_for_function("() => document.querySelector('#finSplashQuote .fin-splash-quote-text')?.textContent.trim()", timeout=10000)
        page.wait_for_function("() => document.getElementById('finSplashLoader') === null", timeout=3000)
        snapshot = lambda: page.evaluate("""() => {
            const rect = selector => {
                const r = document.querySelector(selector).getBoundingClientRect();
                return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};
            };
            return {
                splash:rect('#finSplash'),stage:rect('.fin-splash-main'),
                brand:rect('.fin-splash-brand-column'),portrait:rect('#finSplashPortrait'),
                copy:rect('.fin-splash-copy'),kicker:rect('.fin-splash-kicker'),
                quote:rect('#finSplashQuote'),source:rect('#finSplashSource'),
                pause:rect('#finSplashPause'),status:rect('#finSplashStatus'),
                legal:rect('.fin-splash-legal'),viewportCenter:innerWidth/2,
                documentWidth:document.documentElement.scrollWidth,
                documentHeight:document.documentElement.scrollHeight
            };
        }""")
        before = snapshot()
        self.assertAlmostEqual((before["portrait"]["left"]+before["portrait"]["right"])/2, before["viewportCenter"], delta=1, msg=str(before))
        self.assertAlmostEqual((before["copy"]["left"]+before["copy"]["right"])/2, before["viewportCenter"], delta=1, msg=str(before))
        self.assertLess(before["brand"]["bottom"], before["portrait"]["top"], before)
        self.assertGreaterEqual(before["copy"]["top"], before["portrait"]["bottom"], str(before))
        self.assertGreaterEqual(before["quote"]["top"], before["kicker"]["bottom"]-1, str(before))
        self.assertGreaterEqual(before["source"]["top"], before["quote"]["bottom"]-1, str(before))
        self.assertGreaterEqual(before["pause"]["top"], before["source"]["bottom"]-1, str(before))
        self.assertGreaterEqual(before["status"]["top"], before["pause"]["bottom"]+1, str(before))
        self.assertLessEqual(before["documentWidth"], 391, before)
        self.assertLessEqual(before["documentHeight"], 845, before)
        self.assertTrue(page.locator("#finSplashQuote .fin-splash-quote-text").is_visible())
        self.assertEqual(page.locator("#finSplashQuote .fin-splash-loader").count(), 0)
        page.evaluate("window.__irReleasePayload()")
        page.wait_for_function(
            "() => document.getElementById('finSplashQuote')?.textContent.trim() "
            "&& !document.getElementById('finSplashQuote').classList.contains('is-loading')",
            timeout=10000,
        )
        datos = json.loads((ROOT / "docs" / "ultima_publicacion.json").read_text(encoding="utf-8"))
        cita_larga = max(datos["CITAS_BUFFETT"], key=lambda cita: len(cita["text"]))["text"]
        page.evaluate("""texto => {
            const quote = document.getElementById('finSplashQuote');
            quote.textContent = '“' + texto + '”';
            quote.classList.remove('is-loading');
            quote.removeAttribute('aria-busy');
        }""", cita_larga)
        after = snapshot()
        for element in ("kicker","quote"):
            for coordinate in ("left","right","top","bottom","width","height"):
                self.assertAlmostEqual(before[element][coordinate], after[element][coordinate], delta=1,
                    msg=f"{element}.{coordinate}: {before[element]} vs {after[element]}")
        self.assertAlmostEqual((after["portrait"]["left"]+after["portrait"]["right"])/2, after["viewportCenter"], delta=1, msg=str(after))
        self.assertGreaterEqual(after["pause"]["top"], after["source"]["bottom"]-1, str(after))

    def test_bienvenida_mantiene_proporciones_en_portatil_tablet_y_pantallas_grandes(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        page.wait_for_function(
            "() => document.getElementById('finSplashQuote')?.textContent.trim() "
            "&& !document.getElementById('finSplashQuote').classList.contains('is-loading') "
            "&& document.getElementById('finSplashSource')?.textContent.trim()",
            timeout=10000,
        )
        data = json.loads((ROOT / "docs" / "ultima_publicacion.json").read_text(encoding="utf-8"))
        longest_quote = max(data["CITAS_BUFFETT"], key=lambda item: len(item["text"]))["text"]
        viewports = (
            (1366, 593, "notebook baja"),
            (1920, 1080, "monitor grande"),
            (3840, 2160, "monitor 4K de 60 pulgadas"),
            (390, 844, "móvil vertical"),
            (844, 390, "móvil apaisado"),
        )
        self.assertEqual(len(viewports), 5)
        for width, height, label in viewports:
            with self.subTest(pantalla=label, viewport=(width,height)):
                page.set_viewport_size({"width":width,"height":height})
                page.wait_for_timeout(30)
                page.evaluate("""() => {
                    const quote = document.getElementById('finSplashQuote');
                    quote.replaceChildren();
                    const loader = document.createElement('span');
                    loader.className = 'fin-splash-loader';
                    loader.innerHTML = '<svg viewBox="0 0 120 76" aria-hidden="true"></svg><span class="fin-splash-loader-label">Consultando al Oráculo de Omaha…</span>';
                    quote.append(loader);
                    quote.classList.add('is-loading');
                    quote.setAttribute('aria-busy', 'true');
                }""")
                before = page.evaluate("""() => {
                    const rect = selector => {
                        const r=document.querySelector(selector).getBoundingClientRect();
                        return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};
                    };
                    return {kicker:rect('.fin-splash-kicker'),quote:rect('#finSplashQuote')};
                }""")
                page.evaluate("""text => {
                    const quote = document.getElementById('finSplashQuote');
                    const span = document.createElement('span');
                    span.className = 'fin-splash-quote-text';
                    span.textContent = '“' + text + '”';
                    quote.replaceChildren(span);
                    quote.classList.remove('is-loading');
                    quote.removeAttribute('aria-busy');
                }""", longest_quote)
                after = page.evaluate("""() => {
                    const rect = selector => {
                        const r=document.querySelector(selector).getBoundingClientRect();
                        return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};
                    };
                    return {kicker:rect('.fin-splash-kicker'),quote:rect('#finSplashQuote')};
                }""")
                for element in ("kicker","quote"):
                    for coordinate in ("left","right","top","bottom","width","height"):
                        self.assertAlmostEqual(
                            before[element][coordinate],after[element][coordinate],delta=1,
                            msg=f"{label} {element}.{coordinate}: {before[element]} vs {after[element]}"
                        )
                metrics = page.evaluate("""() => {
                    const rect = selector => {
                        const r = document.querySelector(selector).getBoundingClientRect();
                        return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};
                    };
                    const splash=rect('#finSplash'),stage=rect('.fin-splash-main');
                    const portrait=rect('#finSplashPortrait'),figure=rect('.fin-splash-figure');
                    const copy=rect('.fin-splash-copy'),kicker=rect('.fin-splash-kicker');
                    const quote=rect('#finSplashQuote'),source=rect('#finSplashSource');
                    const pause=rect('#finSplashPause'),status=rect('#finSplashStatus');
                    const legal=rect('.fin-splash-legal');
                    const quoteText=document.querySelector('#finSplashQuote .fin-splash-quote-text');
                    const quoteRange=document.createRange();
                    if(quoteText)quoteRange.selectNodeContents(quoteText);
                    const sourceFontSize=parseFloat(getComputedStyle(document.getElementById('finSplashSource')).fontSize);
                    return {
                        splash,stage,portrait,figure,copy,kicker,quote,source,pause,status,legal,
                        sourceFontSize,quoteLines:quoteText?quoteRange.getClientRects().length:0,
                        portraitCenter:(portrait.left+portrait.right)/2,viewportCenter:innerWidth/2,
                        documentWidth:document.documentElement.scrollWidth,
                        documentHeight:document.documentElement.scrollHeight,
                        viewportWidth:innerWidth,viewportHeight:innerHeight,
                        stageFits:stage.top>=splash.top-1 && stage.bottom<=splash.bottom+1,
                        imageFrameDelta:Math.abs(figure.height-portrait.height),
                        quoteOverflow:document.getElementById('finSplashQuote').scrollHeight-document.getElementById('finSplashQuote').clientHeight,
                        legalHidden:getComputedStyle(document.querySelector('.fin-splash-legal')).display==='none'
                    };
                }""")
                self.assertLessEqual(metrics["documentWidth"],metrics["viewportWidth"]+1,(label,metrics))
                self.assertLessEqual(metrics["documentHeight"],metrics["viewportHeight"]+1,(label,metrics))
                self.assertAlmostEqual(metrics["portraitCenter"],metrics["viewportCenter"],delta=1,msg=f"{label}: {metrics}")
                for element in ("copy","kicker","quote","source","pause","status"):
                    center=(metrics[element]["left"]+metrics[element]["right"])/2
                    self.assertAlmostEqual(center,metrics["viewportCenter"],delta=2,msg=f"{label} {element}: {metrics}")
                self.assertGreaterEqual(metrics["kicker"]["top"],metrics["portrait"]["bottom"]-1,metrics)
                self.assertGreaterEqual(metrics["quote"]["top"],metrics["kicker"]["bottom"]-1,metrics)
                self.assertGreaterEqual(metrics["source"]["top"],metrics["quote"]["bottom"]-1,metrics)
                self.assertGreaterEqual(metrics["pause"]["top"],metrics["source"]["bottom"]-1,metrics)
                self.assertGreaterEqual(metrics["status"]["top"],metrics["pause"]["bottom"]+1,metrics)
                self.assertLessEqual(metrics["imageFrameDelta"],2,metrics)
                if width / height >= 5 / 4:
                    self.assertAlmostEqual(metrics["source"]["height"],metrics["sourceFontSize"]*1.7,delta=1,msg=f"{label}: {metrics}")
                else:
                    self.assertLessEqual(metrics["source"]["height"],13,metrics)
                if width >= 1366:
                    self.assertLessEqual(metrics["quoteLines"],3,(label,metrics))
                self.assertLessEqual(metrics["quoteOverflow"],1,(label,metrics))
                self.assertTrue(metrics["stageFits"],f"{label}: escenario fuera del viewport: {metrics}")
                if height<=500:
                    self.assertTrue(metrics["legalHidden"],metrics)
                else:
                    self.assertFalse(metrics["legalHidden"],metrics)
                    self.assertGreaterEqual(metrics["legal"]["top"],metrics["status"]["bottom"],metrics)

    def test_navegacion_horizontal_y_comparativa_completa_en_movil(self):
        context, page = self.new_page(
            freeze_auto=True, viewport={"width": 390, "height": 844}
        )
        self.addCleanup(context.close)
        self.enter_app(page)

        nav = page.locator(".nav")
        metrics = page.evaluate("""() => {
            const nav = document.querySelector('.nav');
            const ids = ['nav1', 'nav2', 'nav6', 'nav5', 'nav4'];
            return {
                clientWidth: nav.clientWidth,
                scrollWidth: nav.scrollWidth,
                overflowX: getComputedStyle(nav).overflowX,
                tabs: ids.map(id => {
                    const rect = document.getElementById(id).getBoundingClientRect();
                    return {id, width: rect.width};
                })
            };
        }""")
        self.assertGreater(metrics["scrollWidth"], metrics["clientWidth"] + 1, metrics)
        self.assertEqual(len(metrics["tabs"]), 5)
        self.assertTrue(all(tab["width"] >= 90 for tab in metrics["tabs"]), metrics)

        # The last tab must remain reachable inside the horizontal navigation strip.
        page.locator("#nav4").click()
        self.assertEqual(page.locator("#nav4").get_attribute("aria-selected"), "true")
        nav_scroll = nav.evaluate("(element) => element.scrollLeft")
        self.assertGreater(nav_scroll, 0, "The last tab was compressed instead of horizontally revealed.")

        page.locator("#nav2").click()
        page.wait_for_function(
            "() => document.getElementById('nav2').getAttribute('aria-selected') === 'true' "
            "&& getComputedStyle(document.getElementById('p2')).display !== 'none'",
            timeout=5000,
        )
        page.wait_for_function(
            "() => document.getElementById('cch')?._fullLayout "
            "&& document.getElementById('ct')?.querySelectorAll('tr').length >= 2",
            timeout=25000,
        )
        geometry = page.evaluate("""() => {
            const rect = selector => {
                const r = document.querySelector(selector).getBoundingClientRect();
                return {x: r.x, y: r.y, width: r.width, height: r.height};
            };
            return {
                viewport: {width: innerWidth, height: innerHeight},
                documentWidth: document.documentElement.scrollWidth,
                stats: rect('#p2 .stats-overlay'),
                table: rect('#p2 #ct'),
                chart: rect('#p2 .chart-panel'),
                plot: rect('#p2 #cch')
            };
        }""")
        self.assertLessEqual(geometry["documentWidth"], 391, geometry)
        self.assertGreaterEqual(geometry["stats"]["width"], 340, geometry)
        self.assertGreaterEqual(geometry["table"]["height"], 50, geometry)
        self.assertGreaterEqual(geometry["chart"]["width"], 340, geometry)
        self.assertGreaterEqual(geometry["chart"]["height"], 350, geometry)
        self.assertGreaterEqual(geometry["plot"]["width"], 320, geometry)


    def test_ganancias_y_comparativa_usan_valores_nominales_y_escala_log_fija(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        errores_browser = []
        page.on("pageerror", lambda error: errores_browser.append(str(error)))
        page.on("console", lambda mensaje: errores_browser.append(mensaje.text) if mensaje.type == "error" else None)
        page.locator("#nav6").click()
        page.wait_for_function(
            "() => { const g=document.getElementById('spxCombined'), t=g?._fullData||[]; "
            "return !!g?._fullLayout && t.some(x=>x.name==='Brecha') "
            "&& t.some(x=>x.name==='T-Bill 3M'); }",
            timeout=30000,
        )
        datos = page.evaluate("""() => {
            const graph=document.getElementById('spxCombined'), traces=graph._fullData||[];
            const find=name=>traces.find(t=>t.name===name);
            const price=find('Precio'),earnings=find('Ganancia futura');
            const brecha=find('Brecha'),ust=find('UST10Y');
            const realRate=traces.find(t=>t.uid==='ust-real');
            const forwardRate=traces.find(t=>t.uid==='ust-projection');
            const projectionPrice=find('Proyección de precio · 12 meses');
            const projectionEarnings=find('Proyección de ganancia · 12 meses');
            const projectionBrecha=find('Proyección de Brecha · 12 meses');
            const stats=traces.filter(t=>/^(P\\d+ histórico|Mediana histórica|Media histórica)/.test(t.name||''));
            const shapes=graph._fullLayout.shapes||[];
            return {
                firstBrechaDate:String(brecha?.x?.[0]||'').slice(0,10),
                lastBrechaDate:String(brecha?.x?.at(-1)||'').slice(0,10),
                firstPrice:Number(price?.y?.[0]),
                leftScale:graph._fullLayout.yaxis?.type,
                brechaScale:graph._fullLayout.yaxis2?.type,
                ustScale:graph._fullLayout.yaxis3?.type,
                brechaTickFormat:graph._fullLayout.yaxis2?.tickformat,
                ustTickFormat:graph._fullLayout.yaxis3?.tickformat,
                ustRange:graph._fullLayout.yaxis3?.range,
                axisOrder:graph._fullLayout.xaxis?.domain?.[1]<graph._fullLayout.yaxis2?.position
                    && graph._fullLayout.yaxis2?.position<graph._fullLayout.yaxis3?.position,
                ustTraceCount:ust?.x?.length||0,
                realRateCount:realRate?.x?.length||0,
                rateAnchorMatches:!!realRate&&!!forwardRate&&Math.abs(Number(realRate.y.at(-1))-Number(forwardRate.y[0]))<0.000001,
                rateProjectionSameColor:!!realRate&&!!forwardRate&&realRate.line?.color===forwardRate.line?.color&&forwardRate.line?.dash==='dot',
                brechaProjectionSameColor:!!brecha&&!!projectionBrecha&&brecha.line?.color===projectionBrecha.line?.color&&projectionBrecha.line?.dash==='dot',
                statsProjected:stats.length>0&&stats.every(t=>t.line?.dash==='dot'&&String(t.x?.at(-1)||'')>String(brecha?.x?.at(-1)||'')),
                shapeCount:shapes.length,
                redBands:shapes.filter(x=>String(x.fillcolor).replace(/\s/g,'').includes('239,98,98')).length,
                greenBands:shapes.filter(x=>String(x.fillcolor).replace(/\s/g,'').includes('69,193,122')).length,
                statsCount:stats.length,
                firstStatsDate:String(stats.find(t=>/^P\\d+ histórico/.test(t.name||''))?.x?.[0]||'').slice(0,10),
                brechaHover:brecha?.hovertemplate||'',
                priceGroup:price?.legendgroup,
                projectionPriceGroup:projectionPrice?.legendgroup,
                earningsGroup:earnings?.legendgroup,
                projectionEarningsGroup:projectionEarnings?.legendgroup,
                priceProjectionLegend:projectionPrice?.showlegend,
                earningsProjectionLegend:projectionEarnings?.showlegend,
                groupClick:graph._fullLayout.legend?.groupclick,
                projectionBrechaCount:projectionBrecha?.x?.length||0,
                forwardRateCount:forwardRate?.x?.length||0,
                forwardRateSource:String(forwardRate?.customdata?.[0]?.[0]||''),
                hoverMode:graph._fullLayout.hovermode,
                summary:document.getElementById('spxSummary')?.textContent||'',
                revision:document.getElementById('spxRevision')?.textContent||'',
                fromWidth:document.getElementById('spxDateFromText')?.getBoundingClientRect().width||0,
                rangeJustify:getComputedStyle(document.getElementById('spxRangeControls')).justifyContent,
                rangeGap:parseFloat(getComputedStyle(document.getElementById('spxRangeControls')).columnGap),
                controls:['spxCheapPct','spxExpensivePct','spxUstTenor','spxStatsWindow','spxStatsToggle']
                    .every(id=>!!document.getElementById(id))
            };
        }""")
        self.assertEqual(datos["firstBrechaDate"][:4], "1979", datos)
        self.assertGreaterEqual(datos["lastBrechaDate"], "2026-12-10", datos)
        self.assertAlmostEqual(datos["firstPrice"], 99.93, delta=0.2, msg=str(datos))
        self.assertEqual(datos["leftScale"], "log", datos)
        self.assertEqual(datos["brechaScale"], "linear", datos)
        self.assertEqual(datos["ustScale"], "linear", datos)
        self.assertEqual(datos["brechaTickFormat"], ".0f", datos)
        self.assertEqual(datos["ustTickFormat"], ".0f", datos)
        self.assertIsNotNone(datos["ustRange"], datos)
        self.assertGreater(datos["ustRange"][1], 10, datos)
        self.assertTrue(datos["axisOrder"], datos)
        self.assertGreater(datos["realRateCount"], 1000, datos)
        self.assertTrue(datos["rateAnchorMatches"], datos)
        self.assertTrue(datos["rateProjectionSameColor"], datos)
        self.assertTrue(datos["brechaProjectionSameColor"], datos)
        self.assertTrue(datos["statsProjected"], datos)
        self.assertGreater(datos["shapeCount"], 0, datos)
        self.assertGreater(datos["redBands"], 0, datos)
        self.assertGreater(datos["greenBands"], 0, datos)
        self.assertGreater(datos["statsCount"], 0, datos)
        self.assertTrue(datos["firstStatsDate"].startswith("1979"), datos)
        self.assertIn("Fuente:", datos["brechaHover"], datos)
        self.assertIn("Calidad:", datos["brechaHover"], datos)
        self.assertEqual(datos["priceGroup"], datos["projectionPriceGroup"], datos)
        self.assertEqual(datos["earningsGroup"], datos["projectionEarningsGroup"], datos)
        self.assertFalse(datos["priceProjectionLegend"], datos)
        self.assertFalse(datos["earningsProjectionLegend"], datos)
        self.assertEqual(datos["groupClick"], "togglegroup", datos)
        self.assertGreater(datos["projectionBrechaCount"], 0, datos)
        self.assertGreater(datos["forwardRateCount"], 0, datos)
        self.assertTrue(datos["forwardRateSource"].startswith("U.S. Treasury"), datos)
        self.assertEqual(datos["hoverMode"], "x unified", datos)
        self.assertTrue(datos["summary"].startswith("S&P 500 "), datos)
        self.assertIn("Ganancia futura", datos["summary"])
        self.assertIn("Brecha", datos["summary"])
        self.assertNotIn("Brecha s/d", datos["summary"])
        self.assertIn("UST10Y", datos["summary"])
        self.assertIn("Percentil", datos["summary"])
        self.assertIn("Revisión de ganancias futuras versus informes anteriores:", datos["revision"])
        self.assertGreaterEqual(datos["fromWidth"], 84, datos)
        self.assertIn(datos["rangeJustify"], ("flex-start", "flow-start"), datos)
        self.assertEqual(datos["rangeGap"], 3, datos)
        self.assertTrue(datos["controls"], datos)

        # Ocultar Precio o Ganancia futura también debe ocultar su proyección asociada.
        for etiqueta, grupo in (("Precio", "precio"), ("Ganancia futura", "ganancia")):
            leyenda = page.locator("#spxCombined .legend .traces").filter(has_text=etiqueta)
            leyenda.click()
            page.wait_for_function(
                "(grupo) => { const gd=document.getElementById('spxCombined'); "
                "const ts=(gd?._fullData||[]).filter(t=>t.legendgroup===grupo); "
                "return ts.length===2 && ts.every(t=>t.visible==='legendonly'); }",
                arg=grupo,
                timeout=10000,
            )
            # Mantener Precio oculto durante los redibujados siguientes y
            # comprobar que Ganancia futura puede restaurarse normalmente.
            if grupo == "ganancia":
                leyenda.click()
                page.wait_for_function(
                    "(grupo) => (document.getElementById('spxCombined')?._fullData||[])"
                    ".filter(t=>t.legendgroup===grupo).every(t=>t.visible!=='legendonly')",
                    arg=grupo,
                    timeout=10000,
                )

        # Compra/Venta conservan sus franjas verticales al alternar la leyenda.
        for uid, etiqueta in (("expensive-band", "Venta"), ("cheap-band", "Compra")):
            page.locator("#spxCombined .legend .traces").filter(has_text=etiqueta).click()
            page.wait_for_function(
                "(uid) => { const g=document.getElementById('spxCombined'),t=g?._fullData||[]; "
                "const x=t.find(z=>z.uid===uid); "
                "return !!x&&x.visible==='legendonly'&&(g.layout?.shapes||[]).length>0; }",
                arg=uid,
                timeout=10000,
            )
            page.locator("#spxCombined .legend .traces").filter(has_text=etiqueta).click()
            page.wait_for_function(
                "(uid) => { const g=document.getElementById('spxCombined'),t=g?._fullData||[]; "
                "const x=t.find(z=>z.uid===uid); "
                "return !!x&&x.visible!=='legendonly'&&(g.layout?.shapes||[]).length>0; }",
                arg=uid,
                timeout=10000,
            )

        # UST5Y debe mostrar la serie diaria observada y continuar en punteado.
        page.locator("#spxUstTenor").select_option("5y")
        page.wait_for_function(
            "() => { const t=document.getElementById('spxCombined')._fullData||[]; "
            "const r=t.find(x=>x.uid==='ust-real'),p=t.find(x=>x.uid==='ust-projection'); "
            "return !!r&&r.name==='UST5Y'&&(r.x||[]).length>0&&!!p "
            "&&(p.x||[]).length>1&&p.line?.dash==='dot'; }",
            timeout=30000,
        )

        # Cambiar vencimiento y umbrales debe recalcular las señales y los estadísticos.
        page.locator("#spxUstTenor").select_option("1y")
        page.wait_for_function(
            "() => (document.getElementById('spxCombined')._fullData||[]).some(t=>t.name==='Brecha')",
            timeout=30000,
        )
        page.locator("#spxCheapPct").fill("90")
        page.locator("#spxExpensivePct").fill("10")
        page.locator("#spxStatsWindow").select_option("5y")
        page.locator("#spxStatsToggle").click()
        page.wait_for_function(
            "() => { const g=document.getElementById('spxCombined'),t=g?._fullData||[]; "
            "return g?._fullLayout?.legend && t.some(x=>x.name==='T-Bill 3M') "
            "&& t.some(x=>x.name==='Compra ≥P90') "
            "&& t.some(x=>x.name==='Venta ≤P10') "
            "&& !t.some(x=>(x.name||'').startsWith('Mediana histórica')); }",
            timeout=30000,
        )
        cambios = page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),t=g._fullData||[];
            return {summary:document.getElementById('spxSummary').textContent,
                noStats:!t.some(x=>/^(P10|Mediana|P90|Media)/.test(x.name||'')),
                shapes:(g.layout?.shapes||[]).length,
                priceHidden:t.filter(x=>x.legendgroup==='precio').length===2
                    &&t.filter(x=>x.legendgroup==='precio').every(x=>x.visible==='legendonly'),
                signalEntries:["expensive-band","cheap-band"].every(uid=>t.some(x=>x.uid===uid)),
                signalBands:(g.layout?.shapes||[]).length>0,
                pressed:document.getElementById('spxStatsToggle').getAttribute('aria-pressed')};
        }""")
        self.assertIn("UST1Y", cambios["summary"], cambios)
        self.assertTrue(cambios["noStats"], cambios)
        self.assertGreater(cambios["shapes"], 0, cambios)
        self.assertTrue(cambios["priceHidden"], cambios)
        self.assertTrue(cambios["signalEntries"], cambios)
        self.assertTrue(cambios["signalBands"], cambios)
        self.assertEqual(cambios["pressed"], "false", cambios)
        page.locator("#spxStatsToggle").click()
        page.wait_for_function(
            "() => (document.getElementById('spxCombined')._fullData||[]).some(t=>(t.name||'').startsWith('Mediana histórica'))",
            timeout=30000,
        )
        # Restaurar filtros para no dejar dependencias de selección al resto del test.
        page.locator("#spxCombined .legend .traces").filter(has_text="Precio").click()
        page.locator("#spxCombined .legend .traces").filter(has_text="Venta").click()
        page.locator("#spxCombined .legend .traces").filter(has_text="Compra").click()

        page.locator("#nav2").click()
        page.wait_for_function(
            "() => document.getElementById('cch')?._fullLayout",
            timeout=30000,
        )
        self.assertEqual(
            page.evaluate("() => document.getElementById('cch')._fullLayout.yaxis.type"),
            "log",
        )


    def test_ganancias_tbill3m_y_ventana_movil_un_ano(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function(
            "() => document.getElementById('spxCombined')?._fullLayout "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.name==='Brecha')",
            timeout=30000,
        )
        page.locator("#spxStatsWindow").select_option("1y")
        page.wait_for_function(
            "() => { const t=document.getElementById('spxCombined')?._fullData||[]; "
            "return t.some(x=>x.uid==='ust-real'&&x.name==='T-Bill 3M') "
            "&& t.some(x=>x.name==='Brecha') "
            "&& t.some(x=>x.uid==='percentile-median'&&String(x.name).endsWith('1y')); }",
            timeout=30000,
        )
        valores=page.evaluate("""() => {
            const t=document.getElementById('spxCombined')._fullData||[];
            const real=t.find(x=>x.uid==='ust-real'),brecha=t.find(x=>x.uid==='brecha');
            const mediana=t.find(x=>x.uid==='percentile-median');
            return {tasa:real?.y?.length>1000,brechaFinita:brecha?.y?.length>0&&brecha.y.every(v=>Number.isFinite(Number(v))),
                mediana:!!mediana,resumen:document.getElementById('spxSummary')?.textContent||''};
        }""")
        self.assertTrue(valores["tasa"],valores)
        self.assertTrue(valores["brechaFinita"],valores)
        self.assertTrue(valores["mediana"],valores)
        self.assertIn("T-Bill 3M",valores["resumen"])


    def test_ganancias_tbill3m_grafica_brecha_percentiles_y_senales(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function(
            "() => document.getElementById('spxCombined')?._fullLayout "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.name==='Brecha')",
            timeout=30000,
        )
        page.wait_for_function(
            "() => { const t=document.getElementById('spxCombined')?._fullData||[]; "
            "return t.some(x=>x.uid==='ust-real'&&x.name==='T-Bill 3M') "
            "&& t.some(x=>x.uid==='brecha') && t.some(x=>x.uid==='percentile-median'); }",
            timeout=30000,
        )
        datos=page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),t=g._fullData||[],sh=g._fullLayout.shapes||[];
            const real=t.find(x=>x.uid==='ust-real'),brecha=t.find(x=>x.uid==='brecha');
            return {real:real?.y?.length||0,brecha:brecha?.y?.length||0,
                percentiles:t.filter(x=>String(x.uid||'').startsWith('percentile-')).length,
                positionFills:sh.filter(x=>String(x.fillcolor).includes('rgba(239,98,98,0.055)')||String(x.fillcolor).includes('rgba(69,193,122,0.035)')).length,
                markers:(g.layout.annotations||[]).filter(x=>x.text==='▼'||x.text==='▲').length};
        }""")
        self.assertGreater(datos["real"],1000,datos)
        self.assertGreater(datos["brecha"],100,datos)
        self.assertGreater(datos["percentiles"],0,datos)
        self.assertGreater(datos["positionFills"],0,datos)
        self.assertGreater(datos["markers"],0,datos)

    def test_ganancias_establecer_persiste_preferencia_para_siguiente_sesion(self):
            context, page = self.new_page()
            self.addCleanup(context.close)
            self.enter_app(page)
            page.locator("#nav6").click()
            page.wait_for_function(
                "() => document.getElementById('spxCombined')?._fullLayout "
                "&& document.getElementById('spxCombined')._fullData?.some(t=>t.name==='UST10Y')",
                timeout=30000,
            )
            establecer=page.locator("#spxEstablecer")
            self.assertTrue(establecer.is_disabled())
            page.locator('#spxRangeControls [data-spx-period="5y"]').click()
            page.locator("#spxCheapPct").fill("90")
            page.locator("#spxExpensivePct").fill("10")
            page.locator("#spxUstTenor").select_option("1y")
            page.locator("#spxStatsWindow").select_option("5y")
            page.locator("#spxStatsToggle").click()
            self.assertFalse(establecer.is_disabled())
            establecer.click()
            page.wait_for_function(
                "() => document.getElementById('spxEstablecer')?.textContent === 'Establecido'",
                timeout=5000,
            )
            guardada=page.evaluate(
                "() => JSON.parse(localStorage.getItem('ir_ganancias_preferencia_v2'))"
            )
            self.assertEqual(guardada["version"],3)
            self.assertEqual(guardada["period"],"5y")
            self.assertEqual(guardada["cheapPct"],90)
            self.assertEqual(guardada["expensivePct"],10)
            self.assertEqual(guardada["tenor"],"tbill3m")
            self.assertEqual(guardada["statsWindow"],"5y")
            self.assertFalse(guardada["showStats"])
    
            context.close()
            context,page=self.new_page(storage={"ir_ganancias_preferencia_v2":guardada})
            self.addCleanup(context.close)
            self.enter_app(page)
            page.locator("#nav6").click()
            page.wait_for_function(
                "() => document.getElementById('spxCombined')?._fullLayout "
                "&& document.getElementById('spxCombined')._fullData?.some(t=>t.name==='UST1Y')",
                timeout=30000,
            )
            self.assertEqual(page.locator("#spxCheapPct").input_value(),"90")
            self.assertEqual(page.locator("#spxExpensivePct").input_value(),"10")
            self.assertEqual(page.locator("#spxUstTenor").input_value(),"tbill3m")
            self.assertEqual(page.locator("#spxStatsWindow").input_value(),"5y")
            self.assertEqual(page.locator("#spxStatsToggle").get_attribute("aria-pressed"),"false")
            self.assertIn(
                "active",
                page.locator('#spxRangeControls [data-spx-period="5y"]').get_attribute("class") or "",
            )
            self.assertTrue(page.locator("#spxEstablecer").is_disabled())
    
    
        def test_comparativa_muestra_reintento_y_recupera_el_grafico(self):
            context, page = self.new_page(freeze_auto=True)
            self.addCleanup(context.close)
            self.enter_app(page)
    
            page.locator("#nav2").click()
            page.wait_for_function(
                "() => document.getElementById('cch')?._fullLayout",
                timeout=20000,
            )
            retry = page.locator("#cmpRetry")
            self.assertFalse(retry.is_visible())
    
            page.evaluate("""() => {
                window.__cmpRetryOriginal = {react: Plotly.react, newPlot: Plotly.newPlot};
                window.__cmpRetrySuccesses = 0;
                window.__cmpRetryFail = true;
                Plotly.react = function(id, ...args) {
                    if (id === 'cch' && window.__cmpRetryFail) {
                        return Promise.reject(new Error('Fallo forzado de Plotly.react'));
                    }
                    if (id === 'cch') window.__cmpRetrySuccesses++;
                    return window.__cmpRetryOriginal.react.call(Plotly, id, ...args);
                };
                Plotly.newPlot = function(id, ...args) {
                    if (id === 'cch' && window.__cmpRetryFail) {
                        return Promise.reject(new Error('Fallo forzado de Plotly.newPlot'));
                    }
                    return window.__cmpRetryOriginal.newPlot.call(Plotly, id, ...args);
                };
            }""")
            page.locator('#rangeControls [data-period="1m"]').click()
            page.wait_for_function(
                "() => !document.getElementById('cmpRetry').hidden "
                "&& document.getElementById('cs').textContent.includes('Falló el render')",
                timeout=15000,
            )
            diagnostico = retry.evaluate("""el => {
                const r = el.getBoundingClientRect(), s = getComputedStyle(el);
                return {display:s.display,visibility:s.visibility,width:r.width,height:r.height,
                    x:r.x,y:r.y,viewport:[innerWidth,innerHeight],
                    parent:getComputedStyle(el.parentElement).display};
            }""")
            self.assertTrue(retry.is_visible(), f"El botón no es visible: {diagnostico}")
            self.assertFalse(retry.is_disabled())
            self.assertIn("Las métricas se conservaron", page.locator("#cs").inner_text())
    
            page.evaluate("""() => {
                window.__cmpRetryFail = false;
                Plotly.react = function(id, ...args) {
                    if (id === 'cch') window.__cmpRetrySuccesses++;
                    return window.__cmpRetryOriginal.react.call(Plotly, id, ...args);
                };
                Plotly.newPlot = window.__cmpRetryOriginal.newPlot;
            }""")
            retry.click(timeout=5000)
            page.wait_for_function(
                "() => window.__cmpRetrySuccesses >= 1 "
                "&& document.getElementById('cch')?._fullLayout "
                "&& document.getElementById('cmpRetry').hidden",
                timeout=15000,
            )
            self.assertGreater(page.locator("#cch .main-svg").count(), 0)
            self.assertFalse(retry.is_visible())
            self.assertFalse(retry.is_disabled())
    
    
        def test_cartera_y_resultados_muestran_tablas_utiles_en_movil(self):
            context, page = self.new_page(
                freeze_auto=True, viewport={"width": 390, "height": 844}
            )
            self.addCleanup(context.close)
            self.enter_app(page)
    
            page.wait_for_function(
                "() => document.querySelectorAll('#tf tbody tr').length > 0",
                timeout=15000,
            )
            toggle = page.locator("#tfExtraColumnsToggle")
            visibility = page.evaluate("""() => {
                const e = document.getElementById('tfExtraColumnsToggle');
                const p = document.getElementById('p1');
                const r = e?.getBoundingClientRect();
                return {
                    exists: !!e, width: innerWidth, mobile: matchMedia('(max-width:760px)').matches,
                    display: e ? getComputedStyle(e).display : null,
                    visibility: e ? getComputedStyle(e).visibility : null,
                    rect: r ? {x:r.x,y:r.y,width:r.width,height:r.height} : null,
                    p1Display: getComputedStyle(p).display,
                    p1Visibility: getComputedStyle(p).visibility
                };
            }""")
            self.assertTrue(toggle.is_visible(), visibility)
            self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
            visible_headers = [value.strip() for value in page.locator("#tf thead th:visible").all_inner_texts()]
            self.assertEqual(len(visible_headers), 4, visible_headers)
            self.assertTrue(any(value.startswith("Símbolo") for value in visible_headers), visible_headers)
            self.assertTrue(any(value.startswith("Empresa") for value in visible_headers), visible_headers)
            self.assertTrue(any(value.startswith("Final") for value in visible_headers), visible_headers)
            self.assertTrue(any(value.startswith("Fuentes") for value in visible_headers), visible_headers)
    
            toggle.click()
            self.assertEqual(toggle.get_attribute("aria-expanded"), "true")
            self.assertEqual(toggle.inner_text(), "Menos columnas")
            self.assertEqual(page.locator("#tf thead th:visible").count(), 10)
            toggle.click()
            self.assertEqual(page.locator("#tf thead th:visible").count(), 4)
    
            page.locator("#nav5").click()
            page.wait_for_function(
                "() => document.getElementById('nav5').getAttribute('aria-selected') === 'true' "
                "&& document.querySelector('#brkFlow .brk-fallback table tbody tr')",
                timeout=15000,
            )
            brk = page.evaluate("""() => {
                const flow = document.getElementById('brkFlow');
                const table = flow.querySelector('.brk-fallback table');
                const rect = flow.getBoundingClientRect();
                return {
                    width: rect.width, height: rect.height,
                    rows: table.querySelectorAll('tbody tr').length,
                    hasPlotly: !!flow.querySelector('.js-plotly-plot'),
                    documentWidth: document.documentElement.scrollWidth
                };
            }""")
            self.assertGreaterEqual(brk["width"], 340, brk)
            self.assertGreaterEqual(brk["height"], 350, brk)
            self.assertGreaterEqual(brk["rows"], 6, brk)
            self.assertFalse(brk["hasPlotly"], brk)
            self.assertLessEqual(brk["documentWidth"], 391, brk)
    
        def test_mide_pintado_y_primera_vista_utilizable(self):
            context, page = self.new_page()
            self.addCleanup(context.close)
            page.wait_for_function(
                "() => window.__irTimings?.firstUsableFrameMs !== null",
                timeout=30000,
            )
            metricas = page.evaluate("""() => {
                const navegacion = performance.getEntriesByType('navigation')[0];
                const fcp = performance.getEntriesByName('first-contentful-paint')[0];
                const payload = performance.getEntriesByType('resource').find(
                    x => x.name.includes('ultima_publicacion.json')
                );
                const timing = window.__irTimings;
                const estado = document.getElementById('finSplashStatus');
                return {
                    first_contentful_paint_ms: fcp ? Math.round(fcp.startTime) : null,
                    payload_url: payload ? payload.name : null,
                    payload_uses_gzip: payload ? payload.name.includes('ultima_publicacion.json.gz') : false,
                    payload_response_end_ms: payload ? Math.round(payload.responseEnd) : null,
                    payload_encoded_body_bytes: payload ? payload.encodedBodySize : null,
                    payload_decoded_body_bytes: payload ? payload.decodedBodySize : null,
                    payload_duration_ms: payload ? Math.round(payload.duration) : null,
                    welcome_ready_ms: timing?.welcomeReadyMs === null ? null : Math.round(timing.welcomeReadyMs),
                    app_content_ready_ms: timing?.appContentReadyMs === null ? null : Math.round(timing.appContentReadyMs),
                    first_usable_frame_ms: timing?.firstUsableFrameMs === null ? null : Math.round(timing.firstUsableFrameMs),
                    welcome_to_app_content_ms: timing?.welcomeReadyMs !== null && timing?.appContentReadyMs !== null
                        ? Math.round(timing.appContentReadyMs - timing.welcomeReadyMs) : null,
                    html_encoded_body_bytes: navegacion ? navegacion.encodedBodySize : null,
                    table_rows: document.querySelectorAll('#tf tbody tr').length,
                    controls_ready: ['topN', 'topCoverage', 'es'].every(id => !!document.getElementById(id)),
                    behind_splash: timing?.firstUsableBehindSplash === true && !!document.getElementById('finSplash'),
                    welcome_ready: estado?.textContent.trim() === 'Ingresás en unos segundos'
                };
            }""")
            print("IR_WELCOME_METRICS " + json.dumps(metricas, sort_keys=True))
            self.assertTrue(metricas["welcome_ready"], metricas)
            self.assertIsNotNone(metricas["first_contentful_paint_ms"], metricas)
            self.assertIsNotNone(metricas["payload_response_end_ms"], metricas)
            self.assertTrue(metricas["payload_uses_gzip"], metricas)
            self.assertIsNotNone(metricas["welcome_ready_ms"], metricas)
            self.assertIsNotNone(metricas["app_content_ready_ms"], metricas)
            self.assertIsNotNone(metricas["first_usable_frame_ms"], metricas)
            self.assertGreater(metricas["table_rows"], 0, metricas)
            self.assertTrue(metricas["controls_ready"], metricas)
            self.assertTrue(metricas["behind_splash"], metricas)
            self.assertGreaterEqual(
                metricas["first_usable_frame_ms"], metricas["app_content_ready_ms"], metricas
            )
            self.assertGreaterEqual(metricas["welcome_to_app_content_ms"], 0, metricas)
    
        def test_cuenta_regresiva_automatica_no_simula_click_manual(self):
            context, page = self.new_page()
            self.addCleanup(context.close)
            page.evaluate("""() => {
                window.__winkTimeline = {sound: null, start: null, end: null, hidden: null};
                const timeline = window.__winkTimeline;
                const portrait = document.getElementById('finSplashPortrait');
                const splash = document.getElementById('finSplash');
                new MutationObserver(() => {
                    const now = performance.now();
                    if (portrait.classList.contains('is-winking') && window.__winkTimeline.start === null) {
                        window.__winkTimeline.start = now;
                    } else if (!portrait.classList.contains('is-winking') && window.__winkTimeline.start !== null && window.__winkTimeline.end === null) {
                        window.__winkTimeline.end = now;
                    }
                }).observe(portrait, {attributes: true, attributeFilter: ['class']});
                new MutationObserver(() => {
                    if (splash.classList.contains('is-hidden') && window.__winkTimeline.hidden === null) {
                        window.__winkTimeline.hidden = performance.now();
                    }
                }).observe(splash, {attributes: true, attributeFilter: ['class']});
                HTMLMediaElement.prototype.play = function() {
                    if (String(this.src).includes('cash-register.mp3')
                        && !this.muted && !this.loop) {
                        timeline.sound = performance.now();
                        window.setTimeout(() => this.dispatchEvent(new Event('ended')), 300);
                        return Promise.resolve();
                    }
                    return Promise.reject(new DOMException('Autoplay blocked in regression test', 'NotAllowedError'));
                };
            }""")
            page.wait_for_function(
                "() => !document.getElementById('w').classList.contains('app-preparing')",
                timeout=30000,
            )
            observed = page.evaluate("window.__welcomeTexts")
            timeline = page.evaluate("window.__winkTimeline")
            self.assertIn("Ingresando", observed)
            self.assertEqual(page.evaluate("window.__entryClicks"), 0)
            self.assertIsNotNone(timeline["sound"], timeline)
            self.assertIsNotNone(timeline["start"], timeline)
            self.assertIsNotNone(timeline["end"], timeline)
            self.assertIsNotNone(timeline["hidden"], timeline)
            inicio_guino = timeline["start"] - timeline["sound"]
            self.assertGreaterEqual(inicio_guino, 0, timeline)
            self.assertLessEqual(inicio_guino, 200, timeline)
            pausa = timeline["hidden"] - timeline["end"]
            self.assertGreaterEqual(pausa, 70, timeline)
            self.assertLessEqual(pausa, 450, timeline)
            self.assertFalse(page.locator(".nav").get_attribute("inert"))
            self.assertFalse(page.locator(".pages").get_attribute("inert"))
    
    
        def test_reanudacion_sincroniza_sonido_guino_y_fundido_final(self):
            context, page = self.new_page(freeze_auto=True, hold_payload=True)
            self.addCleanup(context.close)
            capturas = ROOT / "artifacts"
            capturas.mkdir(parents=True, exist_ok=True)
            page.locator("#finSplashPause").click()
            self.assertEqual(page.locator("#finSplashPauseLabel").inner_text(), "Reanudar lectura")
            page.evaluate("window.__irReleasePayload()")
            page.wait_for_function(
                "() => document.getElementById('finSplashQuote')?.textContent.trim() "
                "&& !document.getElementById('finSplashQuote').classList.contains('is-loading')",
                timeout=10000,
            )
            page.wait_for_function(
                "() => document.getElementById('finSplashStatus')?.textContent.trim() === ''",
                timeout=10000,
            )
            page.evaluate("""() => {
                window.__resumeTimeline = {
                    sound: null, winkStart: null, winkEnd: null, hidden: null, frames: []
                };
                const timeline = window.__resumeTimeline;
                const portrait = document.getElementById('finSplashPortrait');
                const splash = document.getElementById('finSplash');
                new MutationObserver(() => {
                    const now = performance.now();
                    if (portrait.classList.contains('is-winking') && timeline.winkStart === null) {
                        timeline.winkStart = now;
                    } else if (!portrait.classList.contains('is-winking')
                               && timeline.winkStart !== null && timeline.winkEnd === null) {
                        timeline.winkEnd = now;
                    }
                }).observe(portrait, {attributes: true, attributeFilter: ['class']});
                new MutationObserver(() => {
                    if (splash.classList.contains('is-hidden') && timeline.hidden === null) {
                        timeline.hidden = performance.now();
                    }
                }).observe(splash, {attributes: true, attributeFilter: ['class']});
                const sprite = document.getElementById('finGuino');
                new MutationObserver(() => {
                    const frame = sprite.getAttribute('viewBox');
                    if (sprite.getAttribute('visibility') === 'visible'
                        && timeline.frames.at(-1) !== frame) {
                        timeline.frames.push(frame);
                    }
                }).observe(sprite, {attributes: true, attributeFilter: ['viewBox', 'visibility']});
                HTMLMediaElement.prototype.play = function() {
                    if (String(this.src).includes('cash-register.mp3')
                        && !this.muted && !this.loop) {
                        timeline.sound = performance.now();
                        window.setTimeout(() => this.dispatchEvent(new Event('ended')), 300);
                        return Promise.resolve();
                    }
                    return Promise.reject(new DOMException('Autoplay blocked in regression test', 'NotAllowedError'));
                };
            }""")
            page.locator("#finSplashPause").click()
            self.assertEqual(page.locator("#finSplashPauseLabel").inner_text(), "Pausar lectura")
            page.wait_for_function(
                "() => document.getElementById('finSplashPortrait')?.classList.contains('is-winking')",
                timeout=30000,
            )
            page.wait_for_function(
                "() => document.getElementById('finGuino')?.getAttribute('visibility') === 'visible'",
                timeout=3000,
            )
            # Una captura de evidencia; el resto de los cuadros se registra sin frenar
            # los temporizadores reales de 90 ms de la animación.
            page.screenshot(path=str(capturas / "welcome_wink_1.png"))
            page.wait_for_function(
                "() => !document.getElementById('finSplash')",
                timeout=30000,
            )
            timeline = page.evaluate("window.__resumeTimeline")
            self.assertEqual(
                timeline["frames"],
                [f"{frame * 48} 0 48 84" for frame in range(5)],
                timeline,
            )
            self.assertIsNotNone(timeline["sound"], timeline)
            self.assertIsNotNone(timeline["winkStart"], timeline)
            self.assertIsNotNone(timeline["winkEnd"], timeline)
            self.assertIsNotNone(timeline["hidden"], timeline)
            inicio_guino = timeline["winkStart"] - timeline["sound"]
            self.assertGreaterEqual(inicio_guino, 0, timeline)
            self.assertLessEqual(inicio_guino, 200, timeline)
            pausa_final = timeline["hidden"] - timeline["winkEnd"]
            self.assertGreaterEqual(pausa_final, 70, timeline)
            self.assertLessEqual(pausa_final, 450, timeline)
            self.assertEqual(page.evaluate("window.__entryClicks"), 0)
            self.assertEqual(page.locator("#finSplashEnter").count(), 0)
            self.assertFalse(page.locator(".nav").get_attribute("inert"))
            self.assertFalse(page.locator(".pages").get_attribute("inert"))
    
    
    
        def test_bienvenida_mantiene_control_unico_estado_accesible_y_kicker_en_una_linea(self):
            context, page = self.new_page(hold_payload=True, hold_quotes=True, viewport={"width":1366,"height":768})
            self.addCleanup(context.close)
            page.wait_for_function(
                "() => typeof window.__irReleaseQuotes === 'function' && typeof window.__irReleasePayload === 'function'",
                timeout=10000,
            )
            self.assertTrue(page.locator("#finSplashQuote .fin-splash-loader").is_visible())
            self.assertEqual(page.locator("#finSplashLoader .fin-splash-loader-label").inner_text(), "Consultando al Oráculo de Omaha…")
            estado = page.locator("#finSplashStatus")
            self.assertEqual(estado.get_attribute("aria-live"), "polite")
            self.assertAlmostEqual(estado.bounding_box()["height"], 12, delta=0.5)
            boton = page.locator("#finSplashPause")
            self.assertEqual(boton.count(), 1)
            self.assertAlmostEqual(boton.bounding_box()["height"], 44, delta=0.5)
    
            page.evaluate("window.__irReleaseQuotes()")
            page.wait_for_function(
                "() => document.querySelector('#finSplashQuote .fin-splash-quote-text')?.textContent.trim() "
                "&& !document.getElementById('finSplashQuote').classList.contains('is-loading')",
                timeout=10000,
            )
            page.evaluate("window.__irReleasePayload()")
            page.wait_for_function(
                "() => document.getElementById('finSplashQuoteCount')?.textContent.trim()",
                timeout=10000,
            )
            geometria = page.evaluate("""() => {
                const kicker=document.querySelector('.fin-splash-kicker').getBoundingClientRect();
                const count=document.getElementById('finSplashQuoteCount').getBoundingClientRect();
                return {
                    kickerHeight:kicker.height,
                    countTop:count.top,
                    kickerTop:kicker.top,
                    countText:document.getElementById('finSplashQuoteCount').textContent.trim(),
                    kickerGap:parseFloat(getComputedStyle(document.querySelector('.fin-splash-kicker')).columnGap),
                    countGap:parseFloat(getComputedStyle(document.getElementById('finSplashQuoteCount')).columnGap),
                    countFlexBasis:getComputedStyle(document.getElementById('finSplashQuoteCount')).flexBasis,
                    status:document.getElementById('finSplashStatus').textContent.trim()
                };
            }""")
            self.assertLessEqual(geometria["kickerHeight"], 16, geometria)
            self.assertAlmostEqual(geometria["countTop"], geometria["kickerTop"], delta=2, msg=str(geometria))
            self.assertEqual(geometria["countText"], "125 ideas")
            self.assertEqual(geometria["countFlexBasis"], "auto", geometria)
            self.assertLess(geometria["kickerGap"], geometria["countGap"], geometria)
            self.assertEqual(geometria["status"], "Ingresás en unos segundos")
    
        def test_bienvenida_escritorio_equilibra_retrato_cita_y_controles_en_un_eje(self):
            context, page = self.new_page(freeze_auto=True, viewport={"width":1762,"height":768})
            self.addCleanup(context.close)
            page.wait_for_function(
                "() => document.getElementById('finSplashQuote')?.textContent.trim() "
                "&& !document.getElementById('finSplashQuote').classList.contains('is-loading') "
                "&& document.getElementById('finSplashSource')?.textContent.trim()",
                timeout=10000,
            )
            captures = ROOT / "artifacts"
            captures.mkdir(parents=True, exist_ok=True)
            for viewport in (
                {"width":1762,"height":768},
                {"width":1280,"height":650},
                {"width":900,"height":480},
            ):
                page.set_viewport_size(viewport)
                page.screenshot(path=str(captures / f"welcome_{viewport['width']}x{viewport['height']}.png"))
                geometry = page.evaluate("""() => {
                    const rect = selector => {
                        const r=document.querySelector(selector).getBoundingClientRect();
                        return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom,centerX:r.x+r.width/2};
                    };
                    return {
                        portrait:rect('.fin-splash-portrait'),stage:rect('.fin-splash-main'),
                        copy:rect('.fin-splash-copy'),kicker:rect('.fin-splash-kicker'),
                        quote:rect('#finSplashQuote'),source:rect('#finSplashSource'),
                        pause:rect('#finSplashPause'),status:rect('#finSplashStatus'),
                        legal:rect('.fin-splash-legal'),
                        quoteOverflow:document.getElementById('finSplashQuote').scrollHeight-document.getElementById('finSplashQuote').clientHeight,
                        copyTransform:getComputedStyle(document.querySelector('.fin-splash-copy')).transform,
                        viewportCenter:innerWidth/2,documentWidth:document.documentElement.scrollWidth,
                        documentHeight:document.documentElement.scrollHeight,
                        legalDisplay:getComputedStyle(document.querySelector('.fin-splash-legal')).display
                    };
                }""")
                self.assertAlmostEqual(geometry["portrait"]["centerX"],geometry["viewportCenter"],delta=1,msg=(viewport,geometry))
                for element in ("copy","kicker","quote","source","pause","status"):
                    self.assertAlmostEqual(geometry[element]["centerX"],geometry["viewportCenter"],delta=2,msg=(viewport,element,geometry))
                self.assertGreaterEqual(geometry["copy"]["y"],geometry["portrait"]["bottom"],(viewport,geometry))
                self.assertGreaterEqual(geometry["quote"]["y"],geometry["kicker"]["bottom"]-1,(viewport,geometry))
                self.assertGreaterEqual(geometry["source"]["y"],geometry["quote"]["bottom"]-1,(viewport,geometry))
                self.assertGreaterEqual(geometry["pause"]["y"],geometry["source"]["bottom"]-1,(viewport,geometry))
                self.assertGreaterEqual(geometry["status"]["y"],geometry["pause"]["bottom"],(viewport,geometry))
                self.assertGreaterEqual(geometry["status"]["bottom"],geometry["pause"]["y"],(viewport,geometry))
                self.assertEqual(geometry["copyTransform"],"none",(viewport,geometry))
                self.assertLessEqual(geometry["quoteOverflow"],1,(viewport,geometry))
                self.assertLessEqual(geometry["documentWidth"],viewport["width"]+1,(viewport,geometry))
                self.assertLessEqual(geometry["documentHeight"],viewport["height"]+1,(viewport,geometry))
                if viewport["height"]<=620:
                    self.assertEqual(geometry["legalDisplay"],"none",(viewport,geometry))
                else:
                    self.assertLessEqual(geometry["legal"]["bottom"],viewport["height"]+1,(viewport,geometry))
    

if __name__ == "__main__":
    unittest.main()
