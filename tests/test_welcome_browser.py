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
            env=os.environ.copy(),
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

    def new_page(self, storage=None, freeze_auto=False, viewport=None, hold_payload=False, hold_quotes=False):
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
                const chartReady = (document.getElementById('g2')?._fullData || []).some(trace => trace.type === 'bar')
                    && (document.getElementById('g3')?._fullData || []).some(trace => trace.type === 'pie');
                const controlsReady = ['topN', 'topCoverage', 'es'].every(id => document.getElementById(id));
                if (
                    timing.appContentReadyMs === null &&
                    root?.classList.contains('app-preparing') &&
                    page && getComputedStyle(page).display !== 'none' &&
                    nav?.getAttribute('aria-selected') === 'true' &&
                    summary && chartReady && controlsReady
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
            window.__irSoundAttempts = [];
            window.__irSoundPlayCalls = 0;
            window.__irMutedSoundPreparedAt = null;
            window.__irSoundUnmutedAt = null;
            const mutedDescriptor = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'muted');
            Object.defineProperty(HTMLMediaElement.prototype, 'muted', {{
                configurable: true,
                get() {{ return this.__irMutedOverride ?? mutedDescriptor.get.call(this); }},
                set(value) {{
                    this.__irMutedOverride = !!value;
                    mutedDescriptor.set.call(this, value);
                    if (String(this.src).includes('cash-register.mp3') && !value) {{
                        window.__irSoundUnmutedAt = performance.now();
                    }}
                }}
            }});
            HTMLMediaElement.prototype.play = function() {{
                const audioUrl = String(this.src);
                if (audioUrl.includes('cash-register.mp3')) window.__irSoundPlayCalls++;
                if (audioUrl.includes('cash-register.mp3') && this.muted && this.loop) {{
                    window.__irMutedSoundPreparedAt = performance.now();
                    return Promise.resolve();
                }}
                if (audioUrl.includes('cash-register.mp3') && !this.muted && !this.loop) {{
                    window.__irSoundAttempts.push(performance.now());
                    return Promise.resolve();
                }}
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

    def capture_visual(self, page, name):
        captures = ROOT / "artifacts" / "visual"
        captures.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(captures / f"{name}.png"), animations="disabled")

    def test_sonido_se_precarga_en_silencio_y_suena_en_guino_sin_click(self):
        context, page = self.new_page()
        self.addCleanup(context.close)
        page.evaluate("""() => {
            window.__winkStartedAt = null;
            const portrait = document.getElementById('finSplashPortrait');
            new MutationObserver(() => {
                if (portrait.classList.contains('is-winking') && window.__winkStartedAt === null) {
                    window.__winkStartedAt = performance.now();
                }
            }).observe(portrait, {attributes: true, attributeFilter: ['class']});
        }""")
        self.enter_app(page)
        page.wait_for_function("() => window.__winkStartedAt !== null", timeout=5000)
        timeline = page.evaluate("""() => ({
            prepared: window.__irMutedSoundPreparedAt,
            unmuted: window.__irSoundUnmutedAt,
            playCalls: window.__irSoundPlayCalls,
            attempts: window.__irSoundAttempts,
            wink: window.__winkStartedAt,
            clicks: window.__entryClicks
        })""")
        self.assertEqual(timeline["clicks"], 0, timeline)
        self.assertIsNotNone(timeline["prepared"], timeline)
        self.assertLess(timeline["prepared"], timeline["wink"], timeline)
        self.assertIsNotNone(timeline["unmuted"], timeline)
        self.assertLessEqual(abs(timeline["unmuted"] - timeline["wink"]), 200, timeline)
        # La pista se inicia una sola vez en silencio y se vuelve audible sin
        # emitir una segunda orden play() que el navegador pueda bloquear.
        self.assertEqual(timeline["playCalls"], 1, timeline)
        self.assertEqual(len(timeline["attempts"]), 0, timeline)
        # El primer clic posterior no debe repetir ni retrasar el efecto sonoro.
        page.locator("#nav2").click()
        page.wait_for_timeout(150)
        self.assertEqual(page.evaluate("window.__irSoundPlayCalls"), 1)


    def test_berkshire_es_encabezado_oficial_y_privados_abre_sin_recargar(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        encabezado = page.locator(".nav-heading-link")
        self.assertEqual(encabezado.inner_text().casefold(), "berkshire hathaway")
        self.assertEqual(encabezado.get_attribute("href"), "https://www.berkshirehathaway.com/")
        self.assertEqual(page.locator("#nav4").locator("xpath=..").get_attribute("class"), "nav-group")
        self.assertEqual(page.locator("#nav5").locator("xpath=..").get_attribute("class"), "nav-group")
        self.assertFalse(page.get_by_text("Mercado", exact=True).count())
        etiqueta = page.locator("#g2 .xtick text").filter(has_text="Privados").first
        etiqueta.wait_for(state="visible", timeout=15000)
        tiempo_origen_antes = page.evaluate("performance.timeOrigin")
        etiqueta.click(force=True)
        page.wait_for_function(
            "() => document.getElementById('nav4')?.getAttribute('aria-selected') === 'true'",
            timeout=5000,
        )
        self.assertEqual(page.evaluate("performance.timeOrigin"), tiempo_origen_antes)
        self.assertTrue(page.locator("#p4").is_visible())
        self.assertTrue(page.locator("#privadosTitle").inner_text().startswith("Privados"))
        page.locator("#nav5").click()
        self.assertEqual(page.locator("#brkFinTitle").inner_text(), "Resultados")
        self.assertEqual(page.locator("#p5 .brk-fin-brand").inner_text(), "Berkshire Hathaway")

    def test_encabezados_principales_homologados_en_14_y_22_pulgadas(self):
        context, page = self.new_page(
            freeze_auto=True, viewport={"width": 1280, "height": 680}
        )
        self.addCleanup(context.close)
        self.enter_app(page)
        pantallas = (
            ("nav1", "p1", "#p1 .section-head h1", "cartera"),
            ("nav2", "p2", "#p2 > .section-head h1", "comparativa"),
            ("nav4", "p4", "#p4 .section-head h1", "privados"),
            ("nav5", "p5", "#p5 .section-head h1", "resultados"),
            ("nav6", "p6", "#p6 .section-head h1", "ganancias"),
            ("nav8", "p8", "#p8 .section-head h1", "volatilidad"),
        )
        for width, height, etiqueta in ((1280, 680, "14 pulgadas"), (1920, 1080, "22 pulgadas")):
            page.set_viewport_size({"width": width, "height": height})
            medidas = []
            for nav, panel, selector, nombre in pantallas:
                page.locator(f"#{nav}").click()
                titulo = page.locator(selector)
                titulo.wait_for(state="visible", timeout=10000)
                page.wait_for_function(
                    "(id) => { const panel=document.getElementById(id); return !!panel && panel.getAnimations().every(a => a.playState === 'finished'); }",
                    arg=panel,
                    timeout=5000,
                )
                dato = page.evaluate("""(selector) => {
                    const title=document.querySelector(selector);
                    const head=title?.closest('.section-head');
                    const sub=head?.querySelector(':scope > .sub');
                    const r=title?.getBoundingClientRect();
                    const h=head?.getBoundingClientRect();
                    const css=title&&getComputedStyle(title);
                    const sr=sub?.getBoundingClientRect();
                    return {
                        text:title?.textContent.trim(),
                        fontSize:parseFloat(css?.fontSize||'0'),
                        fontWeight:css?.fontWeight||'',
                        left:r?.left,
                        top:r?.top,
                        right:r?.right,
                        headerLeft:h?.left,
                        headerTop:h?.top,
                        headerRight:h?.right,
                        subtitleFont:sub?parseFloat(getComputedStyle(sub).fontSize):0,
                        subtitleRight:sr?.right,
                        viewportWidth:document.documentElement.clientWidth,
                        documentWidth:document.documentElement.scrollWidth,
                        documentHeight:document.documentElement.scrollHeight,
                        viewportHeight:document.documentElement.clientHeight
                    };
                }""", selector)
                self.assertTrue(dato["text"], (nombre, dato))
                self.assertGreater(dato["subtitleFont"], 0, (nombre, dato))
                self.assertLess(dato["subtitleFont"], dato["fontSize"], (nombre, dato))
                self.assertLessEqual(dato["right"], dato["viewportWidth"] + 1, (nombre, dato))
                self.assertLessEqual(dato["documentWidth"], dato["viewportWidth"] + 1, (nombre, dato))
                self.assertLessEqual(dato["documentHeight"], dato["viewportHeight"] + 1, (nombre, dato))
                if nombre == "resultados":
                    self.assertEqual(page.locator("#p5 .brk-fin-brand").inner_text(), "Berkshire Hathaway")
                medidas.append((nombre, dato))
                self.capture_visual(page, f"encabezados-{nombre}-{width}x{height}")

            fuentes = {round(d["fontSize"], 2) for _, d in medidas}
            pesos = {d["fontWeight"] for _, d in medidas}
            lefts = [d["left"] for _, d in medidas]
            tops = [d["top"] for _, d in medidas]
            self.assertEqual(len(fuentes), 1, (etiqueta, medidas))
            self.assertEqual(len(pesos), 1, (etiqueta, medidas))
            self.assertLessEqual(max(lefts) - min(lefts), 1.0, (etiqueta, medidas))
            self.assertLessEqual(max(tops) - min(tops), 1.0, (etiqueta, medidas))

            resultado = dict(medidas)["resultados"]
            self.assertEqual(resultado["text"], "Resultados", (etiqueta, medidas))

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


    def test_cobertura_ponderacion_modifica_posiciones_y_eje_solo_muestra_enteros(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function(
            "() => document.getElementById('g2')?._fullLayout?.yaxis2?.tickvals?.length > 0 "
            "&& document.getElementById('g2')?._fullData?.some(t => t.name === 'Cobertura')",
            timeout=15000,
        )
        marks = page.evaluate("() => document.getElementById('g2')._fullLayout.yaxis2.tickvals")
        self.assertTrue(marks)
        self.assertTrue(all(isinstance(value, (int, float)) and float(value).is_integer() for value in marks))
        self.assertEqual(marks[0], 0)
        self.assertEqual(marks[-1] % 25, 0)
        antes = int(page.locator("#topN").input_value())
        campo_cobertura = page.locator("#topCoverage")
        campo_cobertura.fill("")
        self.assertEqual(campo_cobertura.input_value(), "")
        self.assertEqual(int(page.locator("#topN").input_value()), antes)
        campo_cobertura.fill("50")
        page.wait_for_function(
            """() => {
                const chart = document.getElementById('g2');
                const cantidad = Number(document.getElementById('topN')?.value);
                const cobertura = Number(document.getElementById('topCoverage')?.value);
                return chart?._fullData?.filter(t => t.type === 'bar').length === 3
                    && Number.isFinite(cantidad) && Number.isFinite(cobertura)
                    && chart._fullData.find(t => t.type === 'bar')?.x?.length === cantidad
                    && cobertura >= 50;
            }""",
            timeout=10000,
        )
        despues = int(page.locator("#topN").input_value())
        cobertura_real = float(page.locator("#topCoverage").input_value())
        self.assertGreaterEqual(cobertura_real, 50)
        self.assertGreaterEqual(despues, 1)
        self.assertLessEqual(despues, 536)
        self.assertTrue(antes >= 1)

    def test_optimo_de_comparativa_aplica_pesos_validos_en_cartera(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav2").click()
        for periodo in ("1d", "1m"):
            page.locator(f"#rangeControls button[data-period='{periodo}']").click()
            page.wait_for_function("""() => {
                const nombres = (document.getElementById('cch')?._fullData || []).map(serie => serie.name);
                return nombres.includes('Óptimo') && nombres.includes('Igual');
            }""", timeout=15000)
        tamanos = page.evaluate("""() => [...document.querySelectorAll(
            '#p2 .cmp-toolbar #chips .chip, #p2 .cmp-toolbar .it, #p2 .cmp-toolbar select, ' +
            '#p2 .chart-panel .date-controls label, #p2 .chart-panel .range-controls button, ' +
            '#p2 .chart-panel .signal-toggle'
        )].filter(el => el.getClientRects().length).map(el => ({
            etiqueta: el.textContent.trim(),
            px: parseFloat(getComputedStyle(el).fontSize)
        }))""")
        self.assertTrue(tamanos, "No se encontraron controles visibles en Comparativa")
        self.assertGreaterEqual(min(x["px"] for x in tamanos), 9, tamanos)
        # La tabla de resultados debe mostrar el retorno diario incluso sin entrenamiento.
        page.locator("#rangeControls button[data-period='1d']").click()
        page.locator("#trainPct").evaluate("""el => {
            el.value = '0';
            el.dispatchEvent(new Event('input', {bubbles:true}));
            el.dispatchEvent(new Event('change', {bubbles:true}));
        }""")
        page.wait_for_function("""() => {
            const fila = [...document.querySelectorAll('#ct tbody tr')].find(r => r.cells[0]?.textContent.trim() === 'SPY');
            return fila && fila.cells[1]?.textContent.trim() !== '-';
        }""", timeout=15000)
        tabla_corta = page.evaluate("""() => {
            const fila = [...document.querySelectorAll('#ct tbody tr')].find(r => r.cells[0]?.textContent.trim() === 'SPY');
            return {retorno: fila?.cells[1]?.textContent.trim(), rango: document.getElementById('cs')?.textContent || ''};
        }""")
        self.assertTrue(tabla_corta["retorno"] not in (None, "-"), tabla_corta)
        self.assertRegex(tabla_corta["rango"], r"^\d{2}/\d{2}/\d{4} a \d{2}/\d{2}/\d{4} · \d+\.\d años$")
        page.locator("#trainPct").evaluate("""el => {
            el.value = '70';
            el.dispatchEvent(new Event('input', {bubbles:true}));
            el.dispatchEvent(new Event('change', {bubbles:true}));
        }""")
        page.wait_for_function("""() => {
            const nombres = (document.getElementById('cch')?._fullData || []).map(serie => serie.name);
            return nombres.includes('Óptimo') && nombres.includes('Igual');
        }""", timeout=15000)
        estado_optimo = page.evaluate("""() => ({
            optimo: document.querySelector('#chips input[data-k=OPT]')?.checked,
            igual: document.querySelector('#chips input[data-k=EQ]')?.checked,
            ajuste: document.getElementById('trainPct')?.value
        })""")
        self.assertTrue(estado_optimo["optimo"], estado_optimo)
        self.assertTrue(estado_optimo["igual"], estado_optimo)
        self.assertEqual(estado_optimo["ajuste"], "70")
        page.locator("#nav1").click()

        boton = page.locator("#applyOpt")
        boton.wait_for(state="visible", timeout=5000)
        self.assertFalse(boton.is_disabled())
        controles_antes = page.evaluate("""() => ({
            posiciones: document.getElementById('topN')?.value,
            cobertura: document.getElementById('topCoverage')?.value
        })""")
        self.assertEqual(controles_antes["posiciones"], "15")
        self.assertTrue(controles_antes["cobertura"].isdigit())
        boton.click()
        page.wait_for_function("""() => {
            const valores = ['nS', 'nQ', 'nB'].map(id => Number(document.getElementById(id)?.value));
            return valores.every(Number.isFinite)
                && valores.every(value => value >= 0 && value <= 100)
                && valores.reduce((sum, value) => sum + value, 0) === 100
                && document.getElementById('applyOpt')?.getAttribute('aria-pressed') === 'true';
        }""", timeout=45000)
        pesos = page.evaluate("""() => ['nS', 'nQ', 'nB'].map(id => Number(document.getElementById(id).value))""")
        self.assertEqual(sum(pesos), 100)
        controles_despues = page.evaluate("""() => ({
            posiciones: document.getElementById('topN')?.value,
            cobertura: document.getElementById('topCoverage')?.value
        })""")
        self.assertEqual(controles_despues["posiciones"], controles_antes["posiciones"])
        self.assertTrue(controles_despues["cobertura"].isdigit(), controles_despues)
        self.assertGreaterEqual(int(controles_despues["cobertura"]), 1)
        self.assertLessEqual(int(controles_despues["cobertura"]), 100)

    def test_optimo_distribucion_es_un_anillo_centrado_con_etiquetas(self):
        context, page = self.new_page(freeze_auto=True, viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav2").click()
        page.locator("#rangeControls button[data-period='all']").click()
        page.wait_for_function("""() => {
            const panel = document.getElementById("optWeightsOverlay");
            const gd = document.getElementById("optWeightDonut");
            if(!panel || panel.hidden || !gd?._fullLayout || gd?._fullData?.[0]?.type !== "pie")return false;
            const r=gd.getBoundingClientRect(),z=gd._fullLayout._size,space=gd.parentElement.getBoundingClientRect();
            const centro=r.top+z.t+z.h/2,centroEspacio=space.top+space.height/2;
            return Math.abs(centro-centroEspacio)<=3;
        }""", timeout=45000)
        datos = page.evaluate("""() => {
            const panel = document.getElementById("optWeightsOverlay");
            const gd = document.getElementById("optWeightDonut");
            const t = gd._fullData[0], d = t.domain;
            const r = gd.getBoundingClientRect(), z = gd._fullLayout._size;
            const centro = {
                x: r.left + z.l + z.w * (d.x[0] + d.x[1]) / 2,
                y: r.top + z.t + z.h * (d.y[0] + d.y[1]) / 2
            };
            const centroDisponible = {
                x: r.left + z.l + z.w / 2,
                y: r.top + z.t + z.h / 2
            };
            const espacio=gd.parentElement.getBoundingClientRect();
            const centroEspacio={x:espacio.left+espacio.width/2,y:espacio.top+espacio.height/2};
            return {
                visible: !panel.hidden,
                deltaEspacioX:Math.abs(centroDisponible.x-centroEspacio.x),
                deltaEspacioY:Math.abs(centroDisponible.y-centroEspacio.y),
                tipo: t.type,
                labels: t.labels || [],
                valores: t.values || [],
                textposition: t.textposition,
                texttemplate: t.texttemplate,
                showlegend: t.showlegend,
                domain: d,
                deltaCentroX: Math.abs(centro.x - centroDisponible.x),
                deltaCentroY: Math.abs(centro.y - centroDisponible.y),
                leyendaLateral: !!panel.querySelector(".opt-w-grid, .opt-w-item"),
                anchoPanel: panel.getBoundingClientRect().width
            };
        }""")
        self.assertTrue(datos["visible"], datos)
        self.assertEqual(datos["tipo"], "pie", datos)
        self.assertGreaterEqual(len(datos["labels"]), 1, datos)
        self.assertAlmostEqual(sum(datos["valores"]), 100, delta=0.1, msg=str(datos))
        self.assertEqual(datos["textposition"], "outside", datos)
        self.assertIn("%{value:.0f}%", datos["texttemplate"], datos)
        self.assertFalse(datos["showlegend"], datos)
        self.assertFalse(datos["leyendaLateral"], datos)
        self.assertLessEqual(datos["deltaCentroX"], 1.0, datos)
        self.assertLessEqual(datos["deltaCentroY"], 1.0, datos)
        self.assertLessEqual(datos["deltaEspacioX"], 3.0, datos)
        self.assertLessEqual(datos["deltaEspacioY"], 3.0, datos)
        self.assertGreater(datos["anchoPanel"], 300, datos)


    def test_cartera_14_pulgadas_mantiene_jerarquia_y_barras_visibles(self):
        context, page = self.new_page(freeze_auto=True, viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function(
            "() => document.getElementById('g2')?._fullData?.filter(t => t.type === 'bar').length === 3 "
            "&& document.getElementById('g3')?._fullData?.[0]?.type === 'pie'",
            timeout=15000,
        )
        medidas = page.evaluate("""() => {
            const paneles = [...document.querySelectorAll('#p1>.gr>div')].slice(0, 2);
            const rects = paneles.map(element => element.getBoundingClientRect());
            const g2 = document.getElementById('g2');
            const barras = (g2?._fullData || []).filter(trace => trace.type === 'bar');
            const cobertura = (g2?._fullData || []).find(trace => trace.name === 'Cobertura');
            return {
                ratioIzquierda: rects[0].width / (rects[0].width + rects[1].width),
                fuenteNavegacion: parseFloat(getComputedStyle(document.querySelector('#w .nav button')).fontSize),
                espacioRaiz: getComputedStyle(document.getElementById('w')).gap,
                espacioCartera: getComputedStyle(document.querySelector('#p1>.gr.cartera-grid')).gap,
                rellenoCartera: getComputedStyle(document.querySelector('#p1>.gr.cartera-grid')).paddingTop,
                rellenoPanel: getComputedStyle(paneles[0]).paddingTop,
                colorPositivo: getComputedStyle(document.getElementById('w')).getPropertyValue('--positive').trim(),
                colorNegativo: getComputedStyle(document.getElementById('w')).getPropertyValue('--negative').trim(),
                coloresSemanticos: (() => {
                    const root = document.getElementById('w');
                    const add = (parent, className) => {
                        const node = document.createElement('span');
                        node.className = className;
                        node.style.cssText = 'position:absolute;visibility:hidden';
                        parent.appendChild(node);
                        return node;
                    };
                    const warning = add(root, 'w');
                    const volatility = document.getElementById('p8');
                    const volPositive = add(volatility, 'vol-positive');
                    const volNegative = add(volatility, 'vol-negative');
                    const volError = add(volatility, 'vol-error');
                    let brkHost = document.getElementById('brkFinSub');
                    if (!brkHost) {
                        brkHost = document.createElement('div');
                        brkHost.id = 'brkFinSub';
                        document.getElementById('p5').appendChild(brkHost);
                    }
                    const brkPositive = add(brkHost, 'brk-delta-pos');
                    const brkNegative = add(brkHost, 'brk-delta-neg');
                    const colors = {
                        warning: getComputedStyle(warning).color,
                        volPositive: getComputedStyle(volPositive).color,
                        volNegative: getComputedStyle(volNegative).color,
                        volError: getComputedStyle(volError).color,
                        brkPositive: getComputedStyle(brkPositive).color,
                        brkNegative: getComputedStyle(brkNegative).color
                    };
                    [warning, volPositive, volNegative, volError, brkPositive, brkNegative].forEach(node => node.remove());
                    return colors;
                })(),
                fuenteEtiquetas: Number(document.getElementById('g3')._fullData[0]?.textfont?.size||0),
                fuenteNumeros: Number(g2?._fullData?.find(t=>t.mode==='text')?.textfont?.size||0),
                fuenteEjePonderacion: Number(g2?._fullLayout?.xaxis?.tickfont?.size||0),
                barras: barras.length,
                apiladas: g2?._fullLayout?.barmode,
                cobertura: cobertura?.y?.length,
                totalPosiciones: barras[0]?.x?.length,
                g2: g2?.getBoundingClientRect().toJSON(),
                sinTabla: !document.getElementById('weightTable'),
                controles: ['topN','topCoverage','topNRange','topCoverageRange'].every(id => !!document.getElementById(id))
            };
        }""")
        self.assertAlmostEqual(medidas["ratioIzquierda"], 0.5, delta=0.03, msg=str(medidas))
        self.assertGreaterEqual(medidas["fuenteNavegacion"], 14, medidas)
        self.assertEqual(medidas["espacioRaiz"], "12px", medidas)
        self.assertEqual(medidas["espacioCartera"], "12px", medidas)
        self.assertEqual(medidas["rellenoCartera"], "12px", medidas)
        self.assertEqual(medidas["rellenoPanel"], "12px", medidas)
        self.assertEqual(medidas["colorPositivo"], "#45C17A", medidas)
        self.assertEqual(medidas["colorNegativo"], "#E7838D", medidas)
        colores = medidas["coloresSemanticos"]
        self.assertEqual(colores["warning"], "rgb(231, 131, 141)", colores)
        self.assertEqual(colores["volPositive"], "rgb(69, 193, 122)", colores)
        self.assertEqual(colores["volNegative"], "rgb(231, 131, 141)", colores)
        self.assertEqual(colores["volError"], "rgb(231, 131, 141)", colores)
        self.assertEqual(colores["brkPositive"], "rgb(69, 193, 122)", colores)
        self.assertEqual(colores["brkNegative"], "rgb(231, 131, 141)", colores)
        self.assertGreaterEqual(medidas["fuenteEtiquetas"], 11, medidas)
        self.assertEqual(medidas["fuenteNumeros"], medidas["fuenteEjePonderacion"], medidas)
        self.assertEqual(medidas["barras"], 3, medidas)
        self.assertEqual(medidas["apiladas"], "stack", medidas)
        self.assertEqual(medidas["cobertura"], medidas["totalPosiciones"], medidas)
        self.assertGreater(medidas["g2"]["width"], 300, medidas)
        self.assertGreater(medidas["g2"]["height"], 200, medidas)
        self.assertTrue(medidas["sinTabla"], medidas)
        self.assertTrue(medidas["controles"], medidas)

    def test_sankey_resultados_encuadre_y_etiquetas_completas_en_14_y_22(self):
        context, page = self.new_page(
            freeze_auto=True, viewport={"width": 1280, "height": 680}
        )
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav5").click()
        page.wait_for_function("""() => {
            const flow=document.getElementById('brkFlow');
            return flow?.data?.some(t=>t.type==='sankey')
                && flow.querySelectorAll('.sankey text').length>=12;
        }""", timeout=20000)

        for width, height, pantalla in ((1280, 680, "14 pulgadas"), (1920, 1080, "22 pulgadas")):
            with self.subTest(pantalla=pantalla):
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_function("""() => {
                    const flow=document.getElementById('brkFlow');
                    return !!flow?._fullLayout
                        && Math.abs(flow._fullLayout.height-flow.clientHeight)<5
                        && Math.abs(flow._fullLayout.width-flow.clientWidth)<5
                        && flow.querySelectorAll('.sankey text').length>=12;
                }""", timeout=10000)
                metricas = page.evaluate("""() => {
                    const flow=document.getElementById('brkFlow'),box=flow.getBoundingClientRect();
                    const trace=flow.data.find(t=>t.type==='sankey');
                    const labels=[...flow.querySelectorAll('.sankey text')].map(e=>{
                        const r=e.getBoundingClientRect();
                        return {text:e.textContent.trim(),left:r.left,right:r.right,top:r.top,bottom:r.bottom};
                    });
                    const longLabel=trace.node.label.find(x=>x.startsWith('Seguros corporativos y otros · '));
                    const sourceLabel=trace.node.customdata.find(x=>x?.[0]==='Seguros, corporativo y otros');
                    const formatted=trace.node.label.filter(x=>x.includes('<br>')||x.includes('<b>')||x.includes('</b>'));
                    const outside=labels.filter(x=>
                        x.left<box.left+2 || x.right>box.right-2 ||
                        x.top<box.top+2 || x.bottom>box.bottom-2
                    );
                    const overlaps=[];
                    for(let i=0;i<labels.length;i++)for(let j=i+1;j<labels.length;j++){
                        const a=labels[i],b=labels[j];
                        if(a.left<b.right-2&&a.right>b.left+2&&a.top<b.bottom-2&&a.bottom>b.top+2)overlaps.push([a.text,b.text]);
                    }
                    return {
                        width:box.width,height:box.height,overlaps,
                        scrollWidth:document.documentElement.scrollWidth,
                        viewportWidth:document.documentElement.clientWidth,
                        scrollHeight:document.documentElement.scrollHeight,
                        viewportHeight:document.documentElement.clientHeight,
                        labels,outside,longLabel,sourceLabel,formatted,hovertemplate:trace.node.hovertemplate,
                        linkHovertemplate:trace.link.hovertemplate,
                        variacionesVisibles:trace.node.label.every(x=>x.includes(' i.a.')&&(x.includes('%')||x.includes('s/d'))),
                        chartHeight:flow._fullLayout.height,chartWidth:flow._fullLayout.width,clientWidth:flow.clientWidth,
                        background:flow._fullLayout.paper_bgcolor
                    };
                }""")
                self.assertGreater(metricas["width"], 800, metricas)
                self.assertAlmostEqual(metricas["chartWidth"],metricas["clientWidth"],delta=5,msg=str(metricas))
                self.assertGreaterEqual(metricas["height"], height - 140, metricas)
                self.assertLessEqual(metricas["height"], height + 1, metricas)
                self.assertLessEqual(metricas["scrollWidth"], metricas["viewportWidth"] + 1, metricas)
                self.assertLessEqual(metricas["scrollHeight"], metricas["viewportHeight"] + 1, metricas)
                self.assertGreaterEqual(len(metricas["labels"]), 12, metricas)
                self.assertEqual(metricas["overlaps"],[],metricas)
                self.assertEqual(metricas["outside"], [], metricas)
                self.assertTrue(metricas["longLabel"].startswith("Seguros corporativos y otros · "), metricas)
                self.assertTrue(any(x["text"].startswith("Seguros corporativos y otros · ") for x in metricas["labels"]), metricas)
                self.assertIsNotNone(metricas["sourceLabel"], metricas)
                self.assertEqual(metricas["sourceLabel"][0], "Seguros, corporativo y otros")
                self.assertEqual(metricas["formatted"], [], metricas)
                self.assertTrue(metricas["variacionesVisibles"], metricas)
                self.assertIn("Variación interanual:", metricas["hovertemplate"])
                self.assertNotIn("Actual:", metricas["hovertemplate"])
                self.assertNotIn("Anterior:", metricas["hovertemplate"])
                self.assertIn("Variación interanual:", metricas["linkHovertemplate"])
                self.assertNotIn("Actual:", metricas["linkHovertemplate"])
                self.assertNotIn("Anterior:", metricas["linkHovertemplate"])
                self.assertEqual(metricas["background"], "#0E0B14")
                self.capture_visual(page,f"sankey-{width}x{height}")

    def test_selectores_cartera_integran_porcentaje_y_colores_sin_desbordamiento_en_14_y_22(self):
        context, page = self.new_page(freeze_auto=True, viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function(
            "() => ['rS','rQ','rB'].every(id => document.getElementById(id)?.value !== '')",
            timeout=15000,
        )
        for width, height, etiqueta in ((1280, 680, "14 pulgadas"), (1920, 1080, "22 pulgadas")):
            with self.subTest(pantalla=etiqueta):
                page.set_viewport_size({"width": width, "height": height})
                medidas = page.evaluate("""() => {
                    const ctl=document.querySelector('#p1>.ctl');
                    const rect=e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,width:r.width};};
                    const assets=[...ctl.querySelectorAll('.asset-control')].map(e=>{
                        const input=e.querySelector('input[type=number]'),pct=e.querySelector('.asset-percent');
                        const range=e.querySelector('input[type=range]');
                        return {
                            name:e.dataset.asset,rect:rect(e),color:getComputedStyle(e).color,
                            number:rect(input),percent:rect(pct),percentText:pct.textContent,
                            fill:range.style.getPropertyValue('--ir-range-fill'),
                            rangeTrack:getComputedStyle(range).backgroundImage
                        };
                    });
                    const buttons=['spy100','qqq100','brk100'].map(id=>{
                        const e=document.getElementById(id),c=getComputedStyle(e);
                        return {id,color:c.color,background:c.backgroundColor,selected:e.classList.contains('preset-selected')};
                    });
                    const box=rect(ctl);
                    return {box,scrollWidth:ctl.scrollWidth,clientWidth:ctl.clientWidth,
                        documentWidth:document.documentElement.scrollWidth,
                        viewportWidth:document.documentElement.clientWidth,assets,buttons};
                }""")
                self.assertEqual([a["name"] for a in medidas["assets"]], ["SPY", "QQQ", "BRK"], medidas)
                self.assertLessEqual(medidas["scrollWidth"], medidas["clientWidth"] + 1, medidas)
                self.assertLessEqual(medidas["documentWidth"], medidas["viewportWidth"] + 1, medidas)
                for activo in medidas["assets"]:
                    with self.subTest(pantalla=etiqueta, activo=activo["name"]):
                        self.assertGreater(activo["rect"]["width"], 120, medidas)
                        self.assertLessEqual(activo["rect"]["right"], medidas["box"]["right"] + 1, medidas)
                        self.assertEqual(activo["percentText"], "%", medidas)
                        self.assertGreaterEqual(activo["percent"]["left"], activo["number"]["right"] - 1, medidas)
                        self.assertLess(activo["percent"]["left"] - activo["number"]["right"], 12, medidas)
                        self.assertTrue(activo["fill"].endswith("%"), medidas)
                        self.assertIn("linear-gradient", activo["rangeTrack"], medidas)
                self.assertEqual(
                    [a["color"] for a in medidas["assets"]],
                    ["rgb(161, 0, 255)", "rgb(255, 80, 160)", "rgb(230, 230, 220)"],
                    medidas,
                )
                self.assertEqual(
                    [b["color"] for b in medidas["buttons"]],
                    ["rgb(217, 178, 255)", "rgb(255, 154, 198)", "rgb(230, 230, 220)"],
                    medidas,
                )

        page.locator("#nS").fill("60")
        page.locator("#nS").press("Tab")
        page.wait_for_function("() => document.getElementById('nS').value === '60'")
        pesos = page.evaluate("""() => ['S','Q','B'].map(k=>Number(document.getElementById('n'+k).value))""")
        self.assertEqual(sum(pesos), 100, pesos)
        self.assertEqual(page.locator("#rS").input_value(), "60")

        page.locator("#rQ").evaluate("""e=>{e.value='25';e.dispatchEvent(new Event('input',{bubbles:true}));}""")
        page.wait_for_function("() => document.getElementById('nQ').value === '25'")
        pesos = page.evaluate("""() => ['S','Q','B'].map(k=>Number(document.getElementById('n'+k).value))""")
        self.assertEqual(sum(pesos), 100, pesos)
        self.assertEqual(page.locator("#rQ").input_value(), "25")

        page.locator("#qqq100").click()
        page.wait_for_function("""() => document.getElementById('nS').value === '0'
            && document.getElementById('nQ').value === '100'
            && document.getElementById('nB').value === '0'""")
        self.assertTrue(page.locator("#qqq100").evaluate("e=>e.classList.contains('preset-selected')"))
        self.assertEqual(
            page.evaluate("() => getComputedStyle(document.getElementById('qqq100')).color"),
            "rgb(255, 154, 198)",
        )

    def test_consolidado_y_ponderacion_mantienen_anchos_en_niveles_y_resoluciones(self):
        context,page=self.new_page(freeze_auto=True,viewport={"width":1280,"height":680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function("() => document.getElementById('g2')?.data?.some(t=>t.name==='Cobertura') && document.getElementById('g3')?._fullData?.[0]?.type==='pie'",timeout=15000)

        def esperar_grafico(tipo, uid=None):
            page.wait_for_function("""(arg) => {
                const chart=document.getElementById('g3'),r=chart?.getBoundingClientRect();
                const trace=chart?._fullData?.[0];
                return trace?.type===arg.tipo && (!arg.uid || trace.uid===arg.uid)
                    && chart?._fullLayout?._size?.w > (r?.width||0)*.75;
            }""",arg={"tipo":tipo,"uid":uid},timeout=10000)

        def anchos_paneles(pantalla,nivel,referencia=None):
            page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
            medidas=page.evaluate("""() => {
                const ancho=selector=>document.querySelector(selector)?.getBoundingClientRect().width;
                return {consolidado:ancho('#p1 .consolidado-panel'),ponderacion:ancho('#p1 .ponderacion-panel')};
            }""")
            self.assertIsNotNone(medidas["consolidado"],(pantalla,nivel,medidas))
            self.assertIsNotNone(medidas["ponderacion"],(pantalla,nivel,medidas))
            self.assertGreater(medidas["consolidado"],300,(pantalla,nivel,medidas))
            self.assertGreater(medidas["ponderacion"],300,(pantalla,nivel,medidas))
            self.assertLessEqual(abs(medidas["consolidado"]-medidas["ponderacion"]),1.0,(pantalla,nivel,medidas))
            if referencia:
                self.assertLessEqual(abs(medidas["consolidado"]-referencia["consolidado"]),1.0,(pantalla,nivel,medidas,referencia))
                self.assertLessEqual(abs(medidas["ponderacion"]-referencia["ponderacion"]),1.0,(pantalla,nivel,medidas,referencia))
            return medidas

        for width,height,pantalla in ((1280,680,"14 pulgadas"),(1920,1080,"22 pulgadas")):
            with self.subTest(pantalla=pantalla):
                page.set_viewport_size({"width":width,"height":height})
                esperar_grafico("pie")
                anchos_global=anchos_paneles(pantalla,"Global · anillo")

                datos=page.evaluate("""() => {
                    const gd=document.getElementById('g2'),pie=document.getElementById('g3'),line=gd.data.find(t=>t.name==='Cobertura');
                    return {line:line?.line?.color,marker:line?.marker?.color,axis:gd.layout.yaxis2?.tickfont?.color,
                        titleColor:gd.layout.yaxis2?.title?.font?.color,title:gd.layout.yaxis2?.title?.text,
                        ticks:gd.layout.yaxis2?.ticktext,labelColor:pie._fullData[0]?.textfont?.color,labelSize:pie._fullData[0]?.textfont?.size};
                }""")
                for key in ("line","marker","axis","titleColor"):
                    self.assertEqual(datos[key],"#D7B8FF",datos)
                self.assertEqual(datos["labelColor"],"#F0E6FA",datos)
                self.assertEqual(datos["title"],"Cobertura acumulada")
                self.assertNotIn("(%)",datos["title"])
                self.assertTrue(datos["ticks"] and all(str(x).endswith("%") for x in datos["ticks"]),datos)
                self.assertGreaterEqual(datos["labelSize"],11)

                page.locator("#consolidadoSector").click()
                page.wait_for_function("""() => {
                    const chart=document.getElementById('g3'),r=chart?.getBoundingClientRect();
                    return chart?._fullData?.[0]?.type==='treemap'
                        && chart._fullData[0].labels?.includes('Tecnología de la información')
                        && chart?._fullLayout?._size?.w > (r?.width||0)*.75;
                }""",timeout=10000)
                anchos_sector=anchos_paneles(pantalla,"Sector",anchos_global)
                self.assertTrue(page.evaluate("""() => {
                    const c=document.getElementById('g3')._fullData[0].textfont.color;
                    return Array.isArray(c) && c.length>0 && c.every(x=>['#171321','#FFFFFF'].includes(x));
                }"""))

                page.evaluate("""() => {
                    const graph=document.getElementById('g3'),trace=graph._fullData[0];
                    const i=trace.labels.indexOf('Tecnología de la información');
                    if(i<0||!graph.__finClickAction)throw new Error('Sector no seleccionable');
                    graph.__finClickAction({label:trace.labels[i],customdata:trace.customdata[i]});
                }""")
                esperar_grafico("treemap","cartera-industrias")
                anchos_industria=anchos_paneles(pantalla,"Industria",anchos_global)

                page.evaluate("""() => {
                    const graph=document.getElementById('g3'),trace=graph._fullData[0],i=trace.labels.findIndex(x=>x!=='Resto');
                    if(i<0||!graph.__finClickAction)throw new Error('Industria no seleccionable');
                    graph.__finClickAction({label:trace.labels[i],customdata:trace.customdata[i]});
                }""")
                esperar_grafico("treemap","cartera-empresas")
                anchos_empresas=anchos_paneles(pantalla,"Empresas",anchos_global)

                # Medir ambos sentidos de la transición entre anillo global y mapa de áreas.
                page.locator("#consolidadoGlobal").click()
                esperar_grafico("pie")
                anchos_regreso=anchos_paneles(pantalla,"Regreso al anillo",anchos_global)

                page.locator("#consolidadoSector").click()
                page.wait_for_function("""() => {
                    const chart=document.getElementById('g3'),r=chart?.getBoundingClientRect();
                    return chart?._fullData?.[0]?.type==='treemap'
                        && chart._fullData[0].labels?.includes('Tecnología de la información')
                        && chart?._fullLayout?._size?.w > (r?.width||0)*.75;
                }""",timeout=10000)
                anchos_transicion=anchos_paneles(pantalla,"Regreso al mapa",anchos_global)

                page.locator("#consolidadoGlobal").click()
                esperar_grafico("pie")
                anchos_finales=anchos_paneles(pantalla,"Transición final al anillo",anchos_global)
                self.capture_visual(page,f"cartera-paneles-{width}x{height}")

    def test_consolidado_global_anillo_sector_industria_treemap(self):
        context,page=self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function("() => document.getElementById('g3')?._fullLayout && document.getElementById('g3')?._fullData?.[0]?.type==='pie'",timeout=15000)
        def center():
            return page.evaluate("""() => {
                const gd=document.getElementById('g3'),s=gd?._fullLayout?._size,d=gd?._fullData?.[0]?.domain;
                if(!gd||!s||!d)return null;
                const r=gd.getBoundingClientRect();
                return {x:r.left+s.l+s.w*(d.x[0]+d.x[1])/2,y:r.top+s.t+s.h*(d.y[0]+d.y[1])/2};
            }""")
        def click_first(label_exclude='Resto'):
            return page.evaluate("""(excluded) => {
                const gd=document.getElementById('g3'),t=gd.data[0];
                const i=(t.labels||[]).findIndex(x=>x!==excluded);
                if(i<0||!gd.__finClickAction)throw new Error('Elemento del treemap no seleccionable');
                gd.__finClickAction({label:t.labels[i],customdata:t.customdata?.[i]});
                return t.labels[i];
            }""",label_exclude)
        self.assertEqual(page.locator("#drillBack").count(),0)
        ref=center()
        page.locator("#consolidadoSector").click()
        page.wait_for_function("() => document.getElementById('g3')?.data?.[0]?.type==='treemap' && document.getElementById('g3')?.data?.[0]?.labels?.includes('Tecnología de la información')",timeout=5000)
        resumen_sector = page.locator("#s3").inner_text()
        self.assertEqual(resumen_sector, "11 sectores GICS · Efectivo · Privados")
        self.assertTrue(page.evaluate("""() => {
            const labels = document.getElementById('g3')?.data?.[0]?.labels || [];
            return labels.includes('Efectivo') && labels.includes('Privados');
        }"""))
        page.evaluate("""() => {
            const gd=document.getElementById('g3'),t=gd.data[0],i=t.labels.indexOf('Tecnología de la información');
            if(i<0||!gd.__finClickAction)throw new Error('Sector no seleccionable');
            gd.__finClickAction({label:t.labels[i],customdata:t.customdata?.[i]});
        }""")
        page.wait_for_function("() => document.getElementById('consolidadoIndustria')?.getAttribute('aria-pressed')==='true' && document.getElementById('g3')?.data?.[0]?.uid==='cartera-industrias' && document.getElementById('g3')?.data?.[0]?.labels?.length>0",timeout=5000)
        industria=click_first()
        page.wait_for_function("() => document.getElementById('g3')?.data?.[0]?.uid==='cartera-empresas'",timeout=5000)
        self.assertEqual(page.locator("#consolidadoIndustria").get_attribute("aria-pressed"),"true")

        page.locator("#consolidadoIndustria").click()
        page.wait_for_function("() => document.getElementById('consolidadoIndustria')?.getAttribute('aria-pressed')==='true' && document.getElementById('g3')?.data?.[0]?.type==='treemap'",timeout=5000)
        industria_global=click_first()
        page.wait_for_function("() => document.getElementById('g3')?.data?.[0]?.uid==='cartera-empresas'",timeout=5000)

        page.locator("#consolidadoGlobal").click()
        page.wait_for_function("() => document.getElementById('g3')?.data?.[0]?.type==='pie' && ['SPY','QQQ','BRK'].some(x=>document.getElementById('g3')?.data?.[0]?.labels?.includes(x))",timeout=5000)
        self.assertEqual(page.locator("#consolidadoGlobal").get_attribute("aria-pressed"),"true")
        now=center()
        self.assertAlmostEqual(now["x"],ref["x"],delta=1.0)
        self.assertAlmostEqual(now["y"],ref["y"],delta=1.0)
        self.assertTrue(industria and industria_global)

    def test_cartera_14_y_22_pulgadas_conserva_proporcion_y_graficos_visibles(self):
        context,page=self.new_page(viewport={"width":1280,"height":680},freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function("() => document.getElementById('g2')?._fullLayout&&document.getElementById('g3')?._fullLayout",timeout=15000)
        for width,height,label in ((1280,680,"14 pulgadas"),(1920,1080,"22 pulgadas")):
            with self.subTest(pantalla=label):
                page.set_viewport_size({"width":width,"height":height})
                page.evaluate("() => ['g2','g3'].forEach(id=>{const el=document.getElementById(id);if(el&&window.Plotly)Plotly.Plots.resize(el);})")
                page.wait_for_timeout(250)
                m=page.evaluate("""() => {
                    const box=id=>{const r=document.getElementById(id).getBoundingClientRect();return {w:r.width,h:r.height,right:r.right};};
                    const g3=box('g3'),g2=box('g2'),c=document.querySelector('#p1 .consolidado-panel').getBoundingClientRect(),p=document.querySelector('#p1 .ponderacion-panel').getBoundingClientRect();
                    return {g3,g2,ratio:c.width/p.width,v:document.documentElement.clientWidth,s:document.documentElement.scrollWidth,
                        c:{left:c.left,right:c.right},tabs:[...document.querySelectorAll('.consolidado-tab')].map(e=>{const r=e.getBoundingClientRect();return {l:r.left,r:r.right};}),
                        fit:g3.right<=c.right+1&&g2.right<=p.right+1};
                }""")
                self.assertLessEqual(m["s"],m["v"]+1,m)
                self.assertAlmostEqual(m["ratio"],1.0,delta=0.08,msg=f"{label}: {m}")
                self.assertGreater(m["g3"]["w"],220,m)
                self.assertGreater(m["g2"]["w"],420,m)
                self.assertGreater(m["g3"]["h"],160,m)
                self.assertGreater(m["g2"]["h"],160,m)
                self.assertTrue(m["fit"],m)
                self.assertEqual(len(m["tabs"]),3,m)
                self.assertTrue(all(t["l"]>=m["c"]["left"]-1 and t["r"]<=m["c"]["right"]+1 for t in m["tabs"]),m)


    def test_ayuda_superpuesta_en_todas_las_pantallas_cabe_en_notebook(self):
        context, page = self.new_page(viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)

        pantallas = (
            ("nav1", "Cartera"),
            ("nav2", "Comparativa"),
            ("nav6", "Ganancias del S&P 500"),
            ("nav8", "Volatilidad"),
            ("nav5", "Resultados de Berkshire Hathaway"),
            ("nav4", "Privados"),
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
                                links:body ? [...body.querySelectorAll("a")].map(a=>({text:a.textContent.trim(),href:a.href})) : [],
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
                    if nav == "nav1":
                        enlaces_qqq = medidas["cards"][3]["links"]
                        self.assertTrue(any("dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/QQQ/holdings/fund" in link["href"] and "interval=monthly" in link["href"] for link in enlaces_qqq), medidas)
                        self.assertTrue(any("https://www.invesco.com/qqq-etf/en/about.html" in link["href"] for link in enlaces_qqq), medidas)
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


    def test_ganancia_pasada_disponible_y_sin_proyecciones(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)

        page.locator("#nav6").click()
        page.wait_for_function(
            "() => document.getElementById('spxCombined')?._fullLayout "
            "&& (document.getElementById('spxCombined')._fullData||[]).some(t=>t.name==='Ganancia futura')",
            timeout=30000,
        )
        page.locator("#spxEarningsMode").select_option("past")
        page.wait_for_function(
            "() => { const g=document.getElementById('spxCombined'),t=g?._fullData||[]; "
            "return !!g?._fullLayout && t.some(x=>x.name==='Ganancia pasada') "
            "&& t.some(x=>x.name==='Brecha') && !t.some(x=>x.uid==='earnings-projection'); }",
            timeout=30000,
        )
        datos = page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),t=g._fullData||[];
            const e=t.find(x=>x.uid==='earnings'),b=t.find(x=>x.uid==='brecha');
            return {
                first:String(e?.x?.[0]||'').slice(0,10),
                last:String(e?.x?.at(-1)||'').slice(0,10),
                count:e?.x?.length||0,
                axis:g._fullLayout.yaxis?.title?.text||'',
                rightAxis:g._fullLayout.yaxis2?.title?.text||'',
                summary:document.getElementById('spxSummary')?.textContent||'',
                optimizerPanelAbsent:!document.getElementById('spxEfficiency'),
                optimizerButtonAbsent:!document.getElementById('spxOptimo'),
                gapCount:b?.x?.length||0,
                lowerAxis:g._fullLayout.xaxis2?.matches||'',
                rightAxisOverlay:g._fullLayout.yaxis2?.overlaying||'',
                rightAxisSide:g._fullLayout.yaxis2?.side||'',
                emptyError:document.getElementById('spxError')?.hidden===true
            };
        }""")
        self.assertGreaterEqual(datos["first"], "1979-04-30", datos)
        self.assertGreater(datos["count"], 50, datos)
        self.assertGreater(datos["gapCount"], 50, datos)
        self.assertEqual(datos["axis"], "Precio", datos)
        self.assertEqual(datos["rightAxis"], "Brecha y tasa", datos)
        self.assertEqual(datos["lowerAxis"], "x", datos)
        self.assertEqual(datos["rightAxisOverlay"], "y", datos)
        self.assertEqual(datos["rightAxisSide"], "right", datos)
        self.assertTrue(datos["emptyError"], datos)
        self.assertIn("Ganancia pasada", datos["summary"])
        self.assertTrue(datos["optimizerPanelAbsent"] and datos["optimizerButtonAbsent"], datos)

        page.locator("#spxEarningsMode").select_option("forward")
        page.wait_for_function(
            "() => (document.getElementById('spxCombined')._fullData||[]).some(t=>t.name==='Ganancia futura')",
            timeout=30000,
        )

    def test_macro_click_100_y_boton_global_restaura_cartera_previa(self):
        context,page=self.new_page(storage={
            "cg_pesos_v1":{"S":37,"Q":33,"B":30},
            "cg_preset_activo_v1":"spy100",
            "cg_ponderacion_posiciones_v1":12,
        },freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        self.assertEqual(page.locator("#restore").get_attribute("aria-pressed"),"true")
        self.assertEqual(page.locator("#spy100").get_attribute("aria-pressed"),"false")
        page.wait_for_function("() => document.getElementById('g3')?.data?.[0]?.type==='pie'",timeout=15000)
        self.assertEqual(page.evaluate("() => document.getElementById('g3').data[0].customdata"),[
            "SPDR S&P 500 ETF Trust","Invesco QQQ Trust","Berkshire Hathaway Inc."
        ])
        self.assertTrue(page.locator("#es").is_disabled())
        page.evaluate("""() => {
            const graph=document.getElementById('g3');
            if(typeof graph.emit!=='function')throw new Error('Plotly event emitter unavailable');
            graph.emit('plotly_click',{points:[{label:'SPY',pointNumber:0}]});
        }""")
        page.wait_for_function("() => document.getElementById('nS').value==='100'&&document.getElementById('nQ').value==='0'&&document.getElementById('nB').value==='0'",timeout=5000)
        self.assertEqual(page.locator("#spy100").get_attribute("aria-pressed"),"true")
        self.assertFalse(page.locator("#es").is_disabled())
        page.locator("#consolidadoGlobal").click()
        page.wait_for_function("() => document.getElementById('nS').value==='37'&&document.getElementById('nQ').value==='33'&&document.getElementById('nB').value==='30'",timeout=5000)
        self.assertEqual(page.locator("#restore").get_attribute("aria-pressed"),"true")
        self.assertFalse(page.locator("#spy100").get_attribute("aria-pressed")=="true")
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

        page.locator("#topN").fill("16")
        page.wait_for_function("() => !document.getElementById('es').disabled")
        save.click()
        page.wait_for_function("() => document.getElementById('es').disabled")
        saved = page.evaluate("() => JSON.parse(localStorage.getItem('cg_cartera_config_v1'))")
        self.assertEqual(saved["posiciones"], 16)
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
        self.assertEqual(primera["contador"], "134 ideas")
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
            "() => { const g=document.getElementById('spxCombined'),t=g?._fullData||[]; "
            "return !!g?._fullLayout && t.some(x=>x.uid==='brecha') "
            "&& t.some(x=>x.uid==='ust-real') && t.some(x=>x.uid==='percentile-median') && t.some(x=>x.uid==='rolling-bars') && t.some(x=>x.uid==='rolling-reference') && !!g._fullLayout.yaxis4; }",
            timeout=30000,
        )
        datos = page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),t=g._fullData||[];
            const find=uid=>t.find(x=>x.uid===uid);
            const price=find('price'),earnings=find('earnings'),brecha=find('brecha'),cash=find('ust-real');
            const rolling=find('rolling-bars'),rollingCurrent=find('rolling-reference');
            const median=find('percentile-median');
            const controls=document.querySelector('#p6 .spx-controls');
            const graph=document.getElementById('spxCombined');
            const box=e=>{const r=e?.getBoundingClientRect(),c=e&&getComputedStyle(e);return r?{height:r.height,top:r.top,bottom:r.bottom,display:c.display,heightCss:c.height,flex:c.flex}:null;};
            return {
                layout:{root:box(document.getElementById('w')),pages:box(document.querySelector('#w .pages')),p6:box(document.getElementById('p6')),card:box(document.querySelector('#p6 .spx-card')),chart:box(graph)},
                firstBrechaDate:String(brecha?.x?.[0]||'').slice(0,10),
                lastBrechaDate:String(brecha?.x?.at(-1)||'').slice(0,10),
                firstPrice:Number(price?.y?.[0]),
                leftScale:g._fullLayout.yaxis?.type,
                rateAxis:cash?.yaxis||'',
                rightAxisOverlay:g._fullLayout.yaxis2?.overlaying||'',
                rightAxisSide:g._fullLayout.yaxis2?.side||'',
                earningsAxis:earnings?.yaxis||'',
                earningsAxisType:g._fullLayout.yaxis4?.type||'',
                earningsAxisSide:g._fullLayout.yaxis4?.side||'',
                earningsAxisTitle:g._fullLayout.yaxis4?.title?.text||'',
                rollingBarsAxis:rolling?.yaxis||'',
                variationAxisTitle:g._fullLayout.yaxis5?.title?.text||'',
                rollingBarCount:rolling?.y?.length||0,
                rollingN:document.getElementById('spxRollingN')?.value,
                rollingMax:document.getElementById('spxRollingN')?.max,
                rollingCurrentColor:rollingCurrent?.line?.color||'',
                rollingCurrentDash:rollingCurrent?.line?.dash||'',
                rollingCurrentValue:rollingCurrent?.y?.at(-1),
                rollingBarLast:rolling?.y?.at(-1),
                rollingName:rolling?.name||'',
                noLegacyReference:!t.some(x=>x.uid==='rolling-threshold'||x.uid==='rolling-current'),
                rateScale:g._fullLayout.yaxis2?.type,
                rateTickFormat:g._fullLayout.yaxis2?.tickformat||'',
                rateAxisTitle:g._fullLayout.yaxis2?.title?.text||'',
                hasRollingAxis:t.some(x=>x.yaxis==='y3'),
                hasFourthRightAxis:g._fullLayout.yaxis4?.type==='log'&&g._fullLayout.yaxis4?.side==='right',
                hasFifthRightAxis:g._fullLayout.yaxis5?.overlaying==='y'&&g._fullLayout.yaxis5?.side==='right',
                rateCount:cash?.x?.length||0,
                rateName:cash?.name||'',
                medianName:median?.name||'',
                statsCount:t.filter(x=>String(x.uid||'').startsWith('percentile-')).length,
                statsLastDates:t.filter(x=>String(x.uid||'').startsWith('percentile-')).map(x=>String(x.x?.at(-1)||'').slice(0,10)),
                latestBrecha:String(brecha?.x?.at(-1)||'').slice(0,10),
                buyMarkers:find('signal-buy-price')?.x?.length||0,
                sellMarkers:find('signal-sell-price')?.x?.length||0,
                buyLine:find('cheap-band')?.y?.map(Number)||[],
                sellLine:find('expensive-band')?.y?.map(Number)||[],
                projectionBrecha:!!find('brecha-projection'),
                projectionPrice:!!find('price-projection'),
                projectionEarnings:!!find('earnings-projection'),
                showFuture:document.getElementById('spxShowProjection')?.value??null,
                signalRate:document.getElementById('spxSignalTenor')?.value,
                signalRateHidden:document.getElementById('spxSignalTenor')?.type==='hidden',
                statsWindow:document.getElementById('spxStatsWindow')?.value,
                statsWindowHidden:document.getElementById('spxStatsWindow')?.type==='hidden',
                statsToggleHidden:getComputedStyle(document.getElementById('spxStatsToggle')).display==='none',
                statsTogglePressed:document.getElementById('spxStatsToggle')?.getAttribute('aria-pressed'),
                buyValue:document.getElementById('spxBuyThreshold')?.value,
                sellValue:document.getElementById('spxSellThreshold')?.value,
                optimizerPanelAbsent:!document.getElementById('spxEfficiency'),
                optimizerButtonAbsent:!document.getElementById('spxOptimo'),
                controlsTop:controls.getBoundingClientRect().top,
                graphTop:graph.getBoundingClientRect().top,
                chartHeight:graph.getBoundingClientRect().height,
                summary:document.getElementById('spxSummary')?.textContent||'',
                rangeGap:parseFloat(getComputedStyle(document.getElementById('spxRangeControls')).columnGap)
            };
        }""")
        self.assertEqual(datos["firstBrechaDate"][:4], "1979", datos)
        self.assertGreaterEqual(datos["lastBrechaDate"], "2026-12-10", datos)
        self.assertGreater(datos["firstPrice"], 90, datos)
        self.assertLess(datos["firstPrice"], 130, datos)
        self.assertEqual(datos["leftScale"], "log", datos)
        self.assertEqual(datos["rateAxis"], "y2", datos)
        self.assertEqual(datos["rightAxisOverlay"], "y", datos)
        self.assertEqual(datos["rightAxisSide"], "right", datos)
        self.assertEqual(datos["rateScale"], "linear", datos)
        self.assertEqual(datos["rateTickFormat"], ",.0f", datos)
        self.assertEqual(datos["rateAxisTitle"], "Brecha y tasa", datos)
        self.assertFalse(datos["hasRollingAxis"], datos)
        self.assertTrue(datos["hasFifthRightAxis"], datos)
        self.assertEqual(datos["variationAxisTitle"], "Variación del precio · 52 semanas", datos)
        self.assertTrue(datos["hasFourthRightAxis"], datos)
        self.assertEqual(datos["earningsAxis"], "y4", datos)
        self.assertEqual(datos["earningsAxisType"], "log", datos)
        self.assertEqual(datos["earningsAxisSide"], "right", datos)
        self.assertEqual(datos["earningsAxisTitle"], "Ganancia", datos)
        self.assertEqual(datos["rollingBarsAxis"], "y5", datos)
        self.assertGreater(datos["rollingBarCount"], 1000, datos)
        self.assertLess(datos["rollingBarCount"], 5000, datos)
        self.assertEqual(datos["rollingN"], "52", datos)
        self.assertGreater(int(datos["rollingMax"]), 1000, datos)
        self.assertLess(int(datos["rollingMax"]), 5000, datos)
        self.assertEqual(datos["rollingCurrentColor"], "#45C17A" if datos["rollingCurrentValue"] >= 0 else "#E7838D", datos)
        self.assertEqual(datos["rollingCurrentDash"], "dot", datos)
        self.assertAlmostEqual(datos["rollingCurrentValue"], datos["rollingBarLast"], places=8, msg=str(datos))
        self.assertIn("(actual: ", datos["rollingName"], datos)
        self.assertNotIn("%%", datos["rollingName"], datos)
        self.assertTrue(datos["rollingName"].endswith("%)"), datos)
        self.assertTrue(datos["noLegacyReference"], datos)
        self.assertGreater(datos["rateCount"], 1000, datos)
        self.assertEqual(datos["rateName"], "Letra del Tesoro de Estados Unidos a 3 meses", datos)
        self.assertEqual(datos["medianName"], "Mediana histórica de brecha")
        self.assertGreater(datos["statsCount"], 0, datos)
        self.assertTrue(all(fecha <= datos["latestBrecha"] for fecha in datos["statsLastDates"]), datos)
        self.assertGreater(datos["buyMarkers"], 0, datos)
        self.assertGreater(datos["sellMarkers"], 0, datos)
        self.assertEqual(datos["buyLine"], [0.5, 0.5], datos)
        self.assertEqual(datos["sellLine"], [-0.5, -0.5], datos)
        self.assertTrue(datos["projectionBrecha"], datos)
        self.assertTrue(datos["projectionPrice"], datos)
        self.assertTrue(datos["projectionEarnings"], datos)
        self.assertIsNone(datos["showFuture"], datos)
        self.assertEqual(datos["signalRate"], "tbill3m", datos)
        self.assertTrue(datos["signalRateHidden"], datos)
        self.assertEqual(datos["statsWindow"], "total", datos)
        self.assertTrue(datos["statsWindowHidden"] and datos["statsToggleHidden"], datos)
        self.assertEqual(datos["statsTogglePressed"], "true", datos)
        self.assertEqual(datos["buyValue"], "0.5", datos)
        self.assertEqual(datos["sellValue"], "-0.5", datos)
        self.assertTrue(datos["optimizerPanelAbsent"] and datos["optimizerButtonAbsent"], datos)
        self.assertLess(datos["controlsTop"], datos["graphTop"], datos)
        self.assertGreater(datos["chartHeight"], 250, datos)
        self.assertIn("Brecha", datos["summary"])
        self.assertRegex(datos["summary"], r"Percentil \d+")
        self.assertEqual(datos["rangeGap"], 4, datos)

        for uid, etiqueta in (("expensive-band", "Venta"), ("cheap-band", "Compra")):
            page.locator("#spxCombined .legend .traces").filter(has_text=etiqueta).click()
            page.wait_for_function(
                "(uid) => (document.getElementById('spxCombined')._fullData||[]).some(t=>t.uid===uid&&t.visible==='legendonly')",
                arg=uid, timeout=10000,
            )
            page.locator("#spxCombined .legend .traces").filter(has_text=etiqueta).click()
            page.wait_for_function(
                "(uid) => (document.getElementById('spxCombined')._fullData||[]).some(t=>t.uid===uid&&t.visible!=='legendonly')",
                arg=uid, timeout=10000,
            )

        self.assertEqual(page.locator("#spxShowProjection").count(), 0)
        page.wait_for_function(
            "() => (document.getElementById('spxCombined')._fullData||[]).some(x=>x.uid==='brecha-projection')",
            timeout=30000,
        )
        page.locator("#spxBuyThreshold").fill("1.0")
        page.locator("#spxSellThreshold").fill("-0.8")
        page.wait_for_function(
            "() => { const t=document.getElementById('spxCombined')._fullData||[]; "
            "const b=t.find(x=>x.uid==='cheap-band'),v=t.find(x=>x.uid==='expensive-band'); "
            "return b?.y?.[0]===1&&v?.y?.[0]===-0.8 "
            "&&t.some(x=>x.uid==='percentile-median'); }",
            timeout=30000,
        )
        self.assertFalse(errores_browser, errores_browser)
        page.locator("#nav2").click()
        page.wait_for_function("() => document.getElementById('cch')?._fullLayout", timeout=30000)
        self.assertEqual(page.evaluate("() => document.getElementById('cch')._fullLayout.yaxis.type"), "log")


    def test_ganancias_tipografia_y_ancho_util_en_14_y_22_pulgadas(self):
        context,page=self.new_page(freeze_auto=True,viewport={"width":1280,"height":680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function(
            "() => document.getElementById('spxCombined')?._fullLayout "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.uid==='rolling-reference')",
            timeout=30000,
        )
        for width,height,label,min_chart in ((1280,680,"14 pulgadas",650),(1920,1080,"22 pulgadas",1100)):
            with self.subTest(pantalla=label):
                page.set_viewport_size({"width":width,"height":height})
                page.wait_for_timeout(300)
                medidas=page.evaluate("""() => {
                    const root=document.documentElement,chart=document.getElementById('spxCombined');
                    const style=selector=>parseFloat(getComputedStyle(document.querySelector(selector)).fontSize);
                    const layout=chart._fullLayout;
                    const r=chart.getBoundingClientRect();
                    return {
                        viewport:{width:root.clientWidth,height:root.clientHeight},
                        document:{width:root.scrollWidth,height:root.scrollHeight},
                        chart:{width:r.width,height:r.height},
                        summaryFont:style('#spxSummary'),
                        dateLabelFont:style('.spx-date-controls label'),
                        dateInputFont:style('#spxDateFromText'),
                        rangeFont:style('#spxRangeControls button'),
                        signalLabelFont:style('.spx-signals label'),
                        signalInputFont:style('#spxBuyThreshold'),
                        signalButtonFont:style('#spxEstablecer'),
                        fixedFont:style('.spx-fixed-setting'),
                        xDomain:layout.xaxis.domain,
                        axisPositions:[layout.yaxis2.position,layout.yaxis5.position,layout.yaxis4.position]
                    };
                }""")
                self.assertLessEqual(medidas["document"]["width"],medidas["viewport"]["width"]+1,medidas)
                self.assertLessEqual(medidas["document"]["height"],medidas["viewport"]["height"]+1,medidas)
                self.assertGreater(medidas["chart"]["width"],min_chart,medidas)
                self.assertGreater(medidas["chart"]["height"],230,medidas)
                for key in ("summaryFont","dateLabelFont","dateInputFont","rangeFont","signalLabelFont","signalInputFont","signalButtonFont","fixedFont"):
                    self.assertGreaterEqual(medidas[key],10.5,(key,medidas))
                self.assertGreaterEqual(medidas["xDomain"][1]-medidas["xDomain"][0],0.85,medidas)
                self.assertEqual(medidas["axisPositions"],[0.9,0.95,0.995],medidas)
                self.capture_visual(page,f"ganancias-{width}x{height}")

    def test_ganancias_tbill3m_muestra_mediana_y_senales_manuales_antes_del_grafico(self):
        context, page = self.new_page(freeze_auto=True, viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function(
            "() => { const g=document.getElementById('spxCombined'),t=g?._fullData||[]; "
            "return !!g?._fullLayout && t.some(x=>x.uid==='percentile-median') "
            "&& t.some(x=>x.uid==='brecha-projection'); }",
            timeout=30000,
        )
        datos=page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),t=g._fullData||[];
            const mediana=t.find(x=>x.uid==='percentile-median');
            const controls=document.querySelector('#p6 .spx-controls');
            const chart=g.getBoundingClientRect();
            const box=e=>{const r=e?.getBoundingClientRect(),c=e&&getComputedStyle(e);return r?{height:r.height,top:r.top,bottom:r.bottom,display:c.display,heightCss:c.height,flex:c.flex}:null;};
            return {
                layout:{root:box(document.getElementById('w')),pages:box(document.querySelector('#w .pages')),p6:box(document.getElementById('p6')),card:box(document.querySelector('#p6 .spx-card')),chart:box(g)},
                mediana:mediana?.name||'',
                medianaPuntos:mediana?.x?.length||0,
                tasa:document.getElementById('spxSignalTenor')?.value,
                tasaOculta:document.getElementById('spxSignalTenor')?.type==='hidden',
                ventana:document.getElementById('spxStatsWindow')?.value,
                ventanaOculta:document.getElementById('spxStatsWindow')?.type==='hidden',
                estadisticosOcultos:getComputedStyle(document.getElementById('spxStatsToggle')).display==='none',
                proyeccion:document.getElementById('spxShowProjection')?.value??null,
                proyeccionVisible:t.some(x=>x.uid==='brecha-projection'),
                optimizerPanelAbsent:!document.getElementById('spxEfficiency'),
                optimizerButtonAbsent:!document.getElementById('spxOptimo'),
                controlesAntes:controls.getBoundingClientRect().top<chart.top,
                altoGrafico:chart.height,
                ejeDerecho:g._fullLayout.yaxis2?.overlaying==='y'&&g._fullLayout.yaxis2?.side==='right'
            };
        }""")
        self.assertEqual(datos["mediana"],"Mediana histórica de brecha",datos)
        self.assertGreater(datos["medianaPuntos"],100,datos)
        self.assertEqual(datos["tasa"],"tbill3m",datos)
        self.assertTrue(datos["tasaOculta"],datos)
        self.assertEqual(datos["ventana"],"total",datos)
        self.assertTrue(datos["ventanaOculta"] and datos["estadisticosOcultos"],datos)
        self.assertIsNone(datos["proyeccion"],datos)
        self.assertTrue(datos["proyeccionVisible"],datos)
        self.assertTrue(datos["optimizerPanelAbsent"] and datos["optimizerButtonAbsent"],datos)
        self.assertTrue(datos["controlesAntes"],datos)
        self.assertGreater(datos["altoGrafico"],250,datos)
        self.assertTrue(datos["ejeDerecho"],datos)

        # En una pantalla alta, el gráfico debe absorber el espacio adicional sin quedar limitado.
        page.set_viewport_size({"width": 1920, "height": 1080})
        page.wait_for_timeout(250)
        alto_22 = page.evaluate("""() => {
            const r=document.getElementById('spxCombined').getBoundingClientRect();
            return {alto:r.height,bottom:r.bottom,viewport:window.innerHeight};
        }""")
        self.assertGreater(alto_22["alto"], datos["altoGrafico"] + 250, alto_22)
        self.assertLessEqual(alto_22["bottom"], alto_22["viewport"] + 1, alto_22)


    def test_ganancias_tbill3m_grafica_brecha_percentiles_y_senales(self):
        context, page = self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function(
            "() => { const g=document.getElementById('spxCombined'),t=g?._fullData||[]; "
            "return !!g?._fullLayout && t.some(x=>x.uid==='rolling-bars') "
            "&& t.some(x=>x.uid==='rolling-reference') && t.some(x=>x.uid==='tbill3m-projection'); }",
            timeout=30000,
        )
        datos=page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),t=g._fullData||[],l=g._fullLayout;
            const bars=t.find(x=>x.uid==='rolling-bars'),ref=t.find(x=>x.uid==='rolling-reference');
            const rate=t.find(x=>x.uid==='tbill3m-projection'),real=t.find(x=>x.uid==='ust-real');
            const earnings=t.find(x=>x.uid==='earnings-projection');
            return {bars:bars?.y?.length||0,first:bars?.x?.[0]||'',name:bars?.name||'',axis:bars?.yaxis||'',
                legend:bars?.showlegend,group:bars?.legendgroup,
                refY:ref?.y,refColor:ref?.line?.color,refDash:ref?.line?.dash,refLegend:ref?.showlegend,refHover:ref?.hoverinfo,
                rateProjection:{points:rate?.y?.length||0,start:String(rate?.x?.[0]||'').slice(0,10),
                    end:String(rate?.x?.at(-1)||'').slice(0,10),firstValue:Number(rate?.y?.[0]),
                    minValue:Math.min(...(rate?.y||[]).map(Number)),maxValue:Math.max(...(rate?.y||[]).map(Number)),
                    color:rate?.line?.color||'',dash:rate?.line?.dash||'',axis:rate?.yaxis||'',
                    realDate:String(real?.x?.at(-1)||'').slice(0,10),realValue:Number(real?.y?.at(-1)),
                    earningsStart:String(earnings?.x?.[0]||'').slice(0,10),
                    earningsEnd:String(earnings?.x?.at(-1)||'').slice(0,10)},
                median:t.find(x=>x.uid==='percentile-median')?.name||'',
                domain:l.xaxis?.domain,signalZones:(l.shapes||[]).map(x=>String(x.fillcolor||'').replace(/\s/g,'')),positions:[l.yaxis2?.position,l.yaxis5?.position,l.yaxis4?.position],
                tickformat:l.yaxis5?.tickformat,suffix:l.yaxis5?.ticksuffix,title:l.yaxis5?.title?.text,
                axisRange:l.yaxis5?.range,axisLabels:l.yaxis5?.showticklabels,
                axisAnnotations:(l.annotations||[]).filter(a=>a.name==='spx-rolling-axis-tick').map(a=>({value:Number(a.y),color:a.font?.color,text:a.text})),
                axisTicks:[l.yaxis?.nticks,l.yaxis2?.nticks,l.yaxis4?.tickvals?.length]};
        }""")
        self.assertGreater(datos["bars"],1000,datos)
        self.assertTrue(datos["first"].startswith("1980"),datos)
        self.assertTrue(datos["name"].startswith("Variación del precio · 52 semanas (actual: "),datos)
        self.assertEqual(datos["axis"],"y5",datos)
        self.assertTrue(datos["legend"],datos)
        self.assertEqual(datos["group"],"variacion",datos)
        tasa=datos["rateProjection"]
        self.assertGreaterEqual(tasa["points"],2,datos)
        self.assertEqual(tasa["start"],tasa["realDate"],datos)
        self.assertEqual(tasa["start"],tasa["earningsStart"],datos)
        self.assertEqual(tasa["end"],tasa["earningsEnd"],datos)
        self.assertAlmostEqual(tasa["firstValue"],tasa["realValue"],places=8,msg=str(datos))
        self.assertAlmostEqual(tasa["minValue"],tasa["maxValue"],places=8,msg=str(datos))
        self.assertEqual(tasa["color"],"#FF50A0",datos)
        self.assertEqual(tasa["dash"],"dot",datos)
        self.assertEqual(tasa["axis"],"y2",datos)
        self.assertEqual(datos["refY"],[datos["refY"][0],datos["refY"][0]],datos)
        self.assertEqual(datos["refColor"],"#45C17A" if datos["refY"][0] >= 0 else "#E7838D",datos)
        self.assertEqual(datos["refDash"],"dot",datos)
        self.assertFalse(datos["refLegend"],datos)
        self.assertEqual(datos["refHover"],"skip",datos)
        self.assertIn("Mediana histórica de brecha",datos["median"])
        self.assertIn("52 semanas",datos["title"])
        # Las etiquetas del eje se dibujan como anotaciones bicolores; no usan marcas nativas.
        self.assertEqual(datos["suffix"],"%",datos)
        self.assertAlmostEqual(datos["domain"][1],0.88,places=3,msg=str(datos))
        self.assertEqual(datos["positions"],[0.9,0.95,0.995],datos)
        self.assertFalse(datos["axisLabels"],datos)
        self.assertAlmostEqual(datos["axisRange"][0],-datos["axisRange"][1],places=8,msg=str(datos))
        self.assertTrue(any(x["value"]>0 and x["color"]=="#45C17A" for x in datos["axisAnnotations"]),datos)
        self.assertTrue(any(x["value"]<0 and x["color"]=="#E7838D" for x in datos["axisAnnotations"]),datos)
        self.assertTrue(any(x["value"]==0 and x["color"]=="#D8CEE1" for x in datos["axisAnnotations"]),datos)
        self.assertTrue(any(x == "rgba(231,131,141,0.055)" for x in datos["signalZones"]),datos)
        self.assertTrue(any(x == "rgba(69,193,122,0.035)" for x in datos["signalZones"]),datos)
        self.assertFalse(any("239,98,98" in x for x in datos["signalZones"]),datos)
        self.assertEqual(len(set(datos["axisTicks"])),1,datos)
        self.assertEqual(page.locator("#spxRollingN").input_value(),"52")
        self.assertEqual(page.locator("#spxRollingToggle").count(),0)
        self.assertIn("Semanas",page.locator("#spxRollingN").evaluate("(el)=>el.parentElement.innerText"))

        self.assertEqual(page.locator("#spxOptimo").count(),0)
        self.assertEqual(page.locator("#spxEfficiency").count(),0)
        self.assertEqual(page.locator("#spxBuyThreshold").input_value(),"0.5")
        self.assertEqual(page.locator("#spxSellThreshold").input_value(),"-0.5")
        self.assertEqual(page.locator("#spxSignalTenor").input_value(),"tbill3m")
        self.assertEqual(page.locator("#spxStatsWindow").input_value(),"total")
        self.assertEqual(page.locator("#spxShowProjection").count(),0)

        visual_dir=ROOT/"artifacts"/"visual"
        visual_dir.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(visual_dir/"ganancias-dtb3-1280x680.png"))
        page.set_viewport_size({"width":1920,"height":1080})
        page.wait_for_timeout(400)
        page.screenshot(path=str(visual_dir/"ganancias-dtb3-1920x1080.png"))

        # Apagar las capas sin ocultar las series base ni modificar parámetros.
        page.locator("#spxSignalsToggle").click()
        page.wait_for_function("""() => {
            const g=document.getElementById('spxCombined'),ids=['expensive-band','cheap-band','rolling-bars','rolling-reference','signal-buy-price','signal-sell-price','percentile-median'];
            const ocultas=ids.every(uid=>{const t=(g?._fullData||[]).find(x=>x.uid===uid);return !t||t.visible==='legendonly';});
            return ocultas&&(g._fullLayout?.shapes||[]).length===0
                && document.getElementById('spxSignalsToggle')?.textContent==='Mostrar todo';
        }""",timeout=10000)
        self.assertTrue(page.locator("#spxCombined").evaluate("""g =>
            ['price','earnings','brecha'].every(uid=>{
                const t=(g._fullData||[]).find(x=>x.uid===uid);
                return !!t&&t.visible!=='legendonly'&&t.visible!==false;
            })"""))
        self.assertEqual(page.locator("#spxRollingN").input_value(),"52")
        page.locator("#spxSignalsToggle").click()
        page.wait_for_function("""() => {
            const g=document.getElementById('spxCombined'),ids=['expensive-band','cheap-band','rolling-bars','rolling-reference','percentile-median'];
            return ids.every(uid=>{
                const t=(g?._fullData||[]).find(x=>x.uid===uid);
                return !!t&&t.visible!=='legendonly'&&t.visible!==false;
            }) && (g._fullLayout?.shapes||[]).length>0
                && document.getElementById('spxSignalsToggle')?.textContent==='Apagar todo';
        }""",timeout=10000)

        semanas=page.locator("#spxRollingN")
        semanas.fill("1")
        semanas.press("Tab")
        page.wait_for_function("() => document.getElementById('spxCombined')._fullData?.find(t=>t.uid==='rolling-bars')?.name.startsWith('Variación del precio · 1 semana (actual: ')",timeout=15000)
        calculo=page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),b=g._fullData.find(t=>t.uid==='rolling-bars');
            const [n,base,cierre,desde,hasta]=b.customdata.at(-1);
            const esperado=(Number(cierre)/Number(base)-1)*100;
            const lunes=d=>{const f=new Date(d+'T00:00:00Z'),n=(f.getUTCDay()+6)%7;return Date.UTC(f.getUTCFullYear(),f.getUTCMonth(),f.getUTCDate()-n);};
            return {n,esperado,observado:Number(b.y.at(-1)),actual:Number(g._fullData.find(t=>t.uid==='rolling-reference').y.at(-1)),dias:(lunes(hasta)-lunes(desde))/86400000};
        }""")
        self.assertEqual(calculo["n"],1,msg=str(calculo))
        self.assertAlmostEqual(calculo["observado"],calculo["esperado"],places=8,msg=str(calculo))
        self.assertAlmostEqual(calculo["actual"],calculo["esperado"],places=8,msg=str(calculo))
        self.assertEqual(calculo["dias"],7,msg=str(calculo))

    def test_ganancias_establecer_persiste_preferencia_para_siguiente_sesion(self):
        antigua={"version":6,"period":"5y","buyThreshold":1.2,"sellThreshold":-0.8,"signalTenor":"10y","defensiveTenor":"10y","showProjection":True,"statsWindow":"5y","showStats":False,"earningsMode":"forward"}
        context,page=self.new_page(storage={"ir_ganancias_preferencia_v2":antigua})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function("() => document.getElementById('spxCombined')?._fullLayout && document.getElementById('spxCombined')._fullData?.some(t=>t.uid==='rolling-bars')",timeout=30000)
        self.assertEqual(page.locator("#spxRollingN").input_value(),"52")
        self.assertEqual(page.locator("#spxRollingToggle").count(),0)
        self.assertEqual(page.locator("#spxSignalTenor").input_value(),"tbill3m")
        self.assertEqual(page.locator("#spxStatsWindow").input_value(),"total")
        self.assertEqual(page.locator("#spxShowProjection").count(),0)
        establecer=page.locator("#spxEstablecer")
        self.assertTrue(establecer.is_disabled())
        page.locator("#spxRollingN").fill("20")
        page.locator("#spxBuyThreshold").fill("1.3")
        self.assertFalse(establecer.is_disabled())
        establecer.click()
        page.wait_for_function("() => document.getElementById('spxEstablecer')?.textContent === 'Establecido'",timeout=5000)
        guardada=page.evaluate("() => JSON.parse(localStorage.getItem('ir_ganancias_preferencia_v2'))")
        self.assertEqual(guardada["version"],10)
        self.assertEqual(guardada["rollingN"],20)
        self.assertNotIn("rollingEnabled",guardada)
        self.assertEqual(guardada["buyThreshold"],1.3)
        self.assertEqual(guardada["sellThreshold"],-0.8)
        self.assertEqual(guardada["signalTenor"],"tbill3m")
        self.assertEqual(guardada["defensiveTenor"],"tbill3m")
        self.assertNotIn("showProjection",guardada)
        context.close()
        context,page=self.new_page(storage={"ir_ganancias_preferencia_v2":guardada})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function("() => document.getElementById('spxCombined')?._fullLayout && document.getElementById('spxCombined')._fullData?.some(t=>t.uid==='rolling-bars')",timeout=30000)
        self.assertEqual(page.locator("#spxRollingN").input_value(),"20")
        self.assertTrue(page.locator("#spxCombined").evaluate("(el)=>el._fullData?.some(t=>t.uid==='rolling-bars'&&t.name.startsWith('Variación del precio · 20 semanas (actual: '))"))
        self.assertTrue(page.locator("#spxCombined").evaluate("(el)=>el._fullData?.some(t=>t.uid==='rolling-reference')"))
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


    def test_cartera_y_resultados_muestran_grafico_util_en_movil(self):
        context, page = self.new_page(
            freeze_auto=True, viewport={"width": 390, "height": 844}
        )
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function(
            "() => document.getElementById('g2')?._fullData?.some(t => t.type === 'bar') "
            "&& document.getElementById('g3')?._fullData?.[0]?.type === 'pie'",
            timeout=15000,
        )
        cartera = page.evaluate("""() => {
            const g2 = document.getElementById('g2').getBoundingClientRect();
            const g3 = document.getElementById('g3').getBoundingClientRect();
            return {
                anchoPantalla: document.documentElement.scrollWidth,
                anchoViewport: innerWidth,
                barras: document.getElementById('g2')._fullData.filter(t => t.type === 'bar').length,
                widthG2: g2.width,
                widthG3: g3.width,
                sinTablaPonderacion: !document.getElementById('weightTable')
            };
        }""")
        self.assertLessEqual(cartera["anchoPantalla"], cartera["anchoViewport"], cartera)
        self.assertEqual(cartera["barras"], 3, cartera)
        self.assertGreater(cartera["widthG2"], 300, cartera)
        self.assertGreater(cartera["widthG3"], 300, cartera)
        self.assertTrue(cartera["sinTablaPonderacion"], cartera)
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
                width: rect.width,
                rows: table.querySelectorAll('tbody tr').length,
                documentWidth: document.documentElement.scrollWidth
            };
        }""")
        self.assertLessEqual(brk["documentWidth"], 390, brk)
        self.assertGreater(brk["rows"], 3, brk)
        self.assertGreater(brk["width"], 300, brk)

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
                chart_bars: (document.getElementById('g2')?._fullData || []).filter(t => t.type === 'bar').length,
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
        self.assertEqual(metricas["chart_bars"], 3, metricas)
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
            const mutedDescriptor = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'muted');
            Object.defineProperty(HTMLMediaElement.prototype, 'muted', {
                configurable: true,
                get() { return mutedDescriptor.get.call(this); },
                set(value) {
                    const estabaSilenciado = this.muted;
                    mutedDescriptor.set.call(this, value);
                    if (String(this.src).includes('cash-register.mp3') && estabaSilenciado && !value) {
                        timeline.sound = performance.now();
                        // La pista ya fue preparada en silencio; el ingreso la vuelve audible
                        // cambiando muted, sin una segunda llamada a play().
                        window.setTimeout(() => this.dispatchEvent(new Event('ended')), 300);
                    }
                }
            });
        }""")
        page.wait_for_function(
            "() => !document.getElementById('w').classList.contains('app-preparing')",
            timeout=30000,
        )
        observed = page.evaluate("window.__welcomeTexts")
        timeline = page.evaluate("() => ({...window.__winkTimeline, sound: window.__irSoundUnmutedAt ?? window.__winkTimeline.sound})")
        self.assertIn("Ingresando", observed)
        self.assertEqual(page.evaluate("window.__entryClicks"), 0)
        self.assertIsNotNone(timeline["sound"], timeline)
        self.assertIsNotNone(timeline["start"], timeline)
        self.assertIsNotNone(timeline["end"], timeline)
        self.assertIsNotNone(timeline["hidden"], timeline)
        inicio_guino = timeline["start"] - timeline["sound"]
        self.assertLessEqual(abs(inicio_guino), 200, timeline)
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
            const mutedDescriptor = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'muted');
            Object.defineProperty(HTMLMediaElement.prototype, 'muted', {
                configurable: true,
                get() { return mutedDescriptor.get.call(this); },
                set(value) {
                    const estabaSilenciado = this.muted;
                    mutedDescriptor.set.call(this, value);
                    if (String(this.src).includes('cash-register.mp3') && estabaSilenciado && !value) {
                        timeline.sound = performance.now();
                        // La pista ya fue preparada en silencio; el ingreso la vuelve audible
                        // cambiando muted, sin una segunda llamada a play().
                        window.setTimeout(() => this.dispatchEvent(new Event('ended')), 300);
                    }
                }
            });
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
        timeline = page.evaluate("() => ({...window.__resumeTimeline, sound: window.__irSoundUnmutedAt ?? window.__resumeTimeline.sound})")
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
        self.assertLessEqual(abs(inicio_guino), 200, timeline)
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
        self.assertEqual(geometria["countText"], "134 ideas")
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


    def test_ayudas_no_recortan_y_conservan_cuerpo_12px_en_14_y_22_pulgadas(self):
        context,page=self.new_page(freeze_auto=True,viewport={"width":1280,"height":680})
        self.addCleanup(context.close)
        self.enter_app(page)
        for width,height in ((1280,680),(1920,1080)):
            page.set_viewport_size({"width":width,"height":height})
            for nav in ("nav1","nav2","nav4","nav5","nav6","nav8"):
                page.locator("#"+nav).click()
                page.locator("#screenHelpButton").click()
                page.locator("#screenHelpBackdrop").wait_for(state="visible")
                medida=page.evaluate("""() => {
                    const d=document.querySelector(".screen-help-dialog");
                    const g=document.querySelector(".screen-help-grid");
                    const cards=[...document.querySelectorAll(".screen-help-card")];
                    const cuerpo=[...document.querySelectorAll(
                        ".screen-help-card-body p,.screen-help-card-body li"
                    )].filter(e=>e.getClientRects().length>0);
                    const tamanos=cuerpo.map(e=>parseFloat(getComputedStyle(e).fontSize));
                    return {alto:d.clientHeight,contenido:d.scrollHeight,gridBottom:g.getBoundingClientRect().bottom,
                        dialogBottom:d.getBoundingClientRect().bottom,
                        cardBottom:Math.max(...cards.map(x=>x.getBoundingClientRect().bottom)),
                        cuerpoCantidad:cuerpo.length,cuerpoMinimo:tamanos.length?Math.min(...tamanos):null};
                }""")
                self.assertLessEqual(medida["contenido"],medida["alto"]+1,(nav,width,height,medida))
                self.assertLessEqual(medida["cardBottom"],medida["dialogBottom"]+1,(nav,width,height,medida))
                self.assertGreater(medida["cuerpoCantidad"],0,(nav,width,height,medida))
                self.assertGreaterEqual(medida["cuerpoMinimo"],12,(nav,width,height,medida))
                page.locator("#screenHelpClose").click()
                page.locator("#screenHelpBackdrop").wait_for(state="hidden")

    def test_volatilidad_pantalla_solo_vix_y_umbral_dinamico(self):
        context,page=self.new_page(freeze_auto=True,viewport={"width":1280,"height":680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav8").click()
        page.wait_for_function("() => document.getElementById('volThreshold') && !document.getElementById('p8').hidden")
        self.assertEqual(page.locator("#volSeries").count(),0)
        self.assertFalse(page.get_by_text("VXO",exact=False).count())
        self.assertEqual(page.locator("#volHeatHorizon").count(),0)
        self.assertEqual(page.locator("#volHeatmap").count(),0)
        self.assertEqual(page.locator("#volBucketsTable").count(),0)
        self.assertEqual(page.locator("#volBucketMode").count(),0)
        self.assertEqual(page.locator("#volBucketHorizon").count(),0)
        self.assertEqual(page.locator("#volTableMode").count(),0)
        self.assertFalse(page.locator("#volError").is_visible(),page.locator("#volError").inner_text())
        self.assertEqual(page.locator("#volDiffHorizon").input_value(),"252")
        page.wait_for_function("() => document.getElementById('volChart')?._fullLayout && document.getElementById('volDiffChart')?._fullLayout && document.querySelectorAll('#volMainTable tbody tr.vol-row-band').length===5",timeout=30000)
        page.locator("#volShowSPX").check()
        page.wait_for_function("() => document.getElementById('volChart')?._fullLayout?.yaxis2?.tickfont?.size===12",timeout=10000)
        datos=page.evaluate("""() => {
            const cobertura=document.getElementById('volCoverage').textContent;
            const ultimo=document.getElementById('volLatest').textContent.match(/Último VIX ([\\d,.]+) · (\\d{2}\\/\\d{2}\\/\\d{4})/);
            const filas=[...document.querySelectorAll('#volMainTable tbody tr')];
            const historico=filas.find(r=>r.classList.contains('vol-row-diff'));
            const condiciones=filas.filter(r=>r.classList.contains('vol-row-threshold'));
            const estres=filas.filter(r=>r.classList.contains('vol-row-stress'));
            const grupos=filas.filter(r=>r.classList.contains('vol-row-band'));
            const casos=grupos.reduce((s,r)=>s+Number((r.cells[2]?.textContent||'0').replace(/,/g,'')),0);
            const bordeUI={rangos:[...document.querySelectorAll('#volMainTable tbody tr.vol-row-band')].map(r=>r.cells[1]?.textContent.trim()),conteos:[...document.querySelectorAll('#volMainTable tbody tr.vol-row-band')].map(r=>Number((r.cells[2]?.textContent||'0').replace(/,/g,'')))};
            const tablaWrap=document.querySelector('#p8 .vol-table-scroll');
            const tablaMedida={visible:tablaWrap?.clientWidth||0,scroll:tablaWrap?.scrollWidth||0,ancho:document.getElementById('volMainTable').getBoundingClientRect().width};
            const barras=document.getElementById('volDiffChart')._fullData?.[0];
            const vix=document.getElementById('volChart')._fullLayout,diff=document.getElementById('volDiffChart')._fullLayout;
            const fuentesEjes=[vix?.xaxis?.tickfont?.size,vix?.yaxis?.tickfont?.size,vix?.yaxis2?.tickfont?.size,
                diff?.xaxis?.tickfont?.size,diff?.yaxis?.tickfont?.size];
            const ejePrecio={modo:vix?.yaxis2?.tickmode,valores:vix?.yaxis2?.tickvals,textos:vix?.yaxis2?.ticktext};
            return {
                fuentesEjes,
                actual:ultimo?Math.round(Number(ultimo[1].replace(/,/g,''))):NaN,
                valor:ultimo?Number(ultimo[1].replace(/,/g,'')):NaN,
                fechaUltima:ultimo?ultimo[2]:'',
                fechaCobertura:(cobertura.split(' – ')[1]||'').trim(),
                fechaSubtitulo:(document.getElementById('volSubtitle').textContent.split(' – ').at(-1)||'').trim(),
                umbral:Number(document.getElementById('volThreshold').value),
                encabezados:[...document.querySelectorAll('#volMainTable thead tr:last-child th')].map(x=>x.textContent.trim()),
                etiquetas:grupos.map(r=>r.cells[0]?.textContent.trim()),
                rangos:grupos.map(r=>r.cells[1]?.textContent.trim()),
                participaciones:grupos.map(r=>r.cells[3]?.textContent.trim()),
                acumulados:grupos.map(r=>r.cells[4]?.textContent.trim()),
                filas:grupos.length,casos,
                historico:historico?{
                    label:historico.cells[0]?.textContent.trim(),
                    casos:Number((historico.cells[1]?.textContent||'0').replace(/,/g,'')),
                    frecuencia:historico.cells[2]?.textContent.trim(),
                    acumulado:historico.cells[3]?.textContent.trim(),
                    medias:[...historico.cells].slice(4).map(c=>c.textContent.trim())
                }:null,
                estres:estres.map(r=>({nombre:r.cells[0]?.textContent.trim(),casos:Number((r.cells[2]?.textContent||'0').replace(/,/g,'')),share:r.cells[3]?.textContent.trim()})),
                condiciones:condiciones.map(r=>r.cells[0]?.textContent.trim()),
                bordes:bordeUI,tablaMedida,ejePrecio,
                barras:barras?.x?.length||0,barrasEtiquetas:barras?.x||[],
                overflow:document.getElementById('p8').scrollHeight-document.getElementById('p8').clientHeight,
                alturaGrafico:document.getElementById('volChart').getBoundingClientRect().height,
                titulo:document.getElementById('volMainTitle').textContent.trim(),
                tituloDiferencial:document.getElementById('volDiffTitle').textContent.trim(),
                actualActivo:document.getElementById('volCurrent').getAttribute('aria-pressed')
            };
        }""")
        self.assertEqual(datos["fechaUltima"],datos["fechaCobertura"],datos)
        self.assertEqual(datos["fechaUltima"],datos["fechaSubtitulo"],datos)
        self.assertEqual(datos["umbral"],datos["actual"],datos)
        self.assertEqual(datos["actualActivo"],"true",datos)
        self.assertEqual(datos["fuentesEjes"],[12,12,12,12,12],datos)
        self.assertEqual(datos["titulo"],"Bloques de volatilidad y estrés acumulado",datos)
        self.assertIn("Diferencia frente a la media histórica",datos["tituloDiferencial"])
        self.assertEqual(datos["encabezados"],["Bloque","Rango VIX","Casos","% muestra","Acum. ≤","1 día","1 semana","1 mes","3 meses","6 meses","1 año","2 años","3 años","4 años","5 años","10 años"],datos)
        self.assertEqual(datos["filas"],5,datos)
        self.assertEqual(datos["etiquetas"],["VIX hasta 20","VIX superior a 20 y hasta 30","VIX superior a 30 y hasta 40","VIX superior a 40 y hasta 50","VIX superior a 50"],datos)
        self.assertEqual(datos["rangos"],["VIX ≤ 20","20 < VIX ≤ 30","30 < VIX ≤ 40","40 < VIX ≤ 50","VIX > 50"],datos)
        self.assertEqual(datos["bordes"]["rangos"],datos["rangos"],datos)
        self.assertEqual(sum(datos["bordes"]["conteos"]),datos["casos"],datos)
        self.assertEqual(datos["casos"],datos["historico"]["casos"],datos)
        self.assertEqual(datos["historico"]["frecuencia"],"100%",datos)
        self.assertEqual(datos["historico"]["acumulado"],"100%",datos)
        self.assertEqual(datos["acumulados"][-1],"100%",datos)
        participacion_total=sum(float(x.replace("%","").replace(",","")) for x in datos["participaciones"])
        acumulados=[float(x.replace("%","").replace(",","")) for x in datos["acumulados"]]
        self.assertAlmostEqual(participacion_total,100,delta=2, msg=str(datos))
        self.assertEqual(acumulados,sorted(acumulados),datos)
        self.assertEqual(len(datos["historico"]["medias"]),11,datos)
        self.assertEqual([x["nombre"] for x in datos["estres"]],["Estrés acumulado ≥ 20","Estrés acumulado ≥ 30","Estrés acumulado ≥ 40","Estrés acumulado ≥ 50"],datos)
        self.assertGreaterEqual(datos["estres"][0]["casos"],datos["estres"][1]["casos"],datos)
        self.assertGreaterEqual(datos["estres"][1]["casos"],datos["estres"][2]["casos"],datos)
        self.assertGreaterEqual(datos["estres"][2]["casos"],datos["estres"][3]["casos"],datos)
        self.assertEqual(datos["condiciones"],[f"Mayor ≥ {datos['actual']}",f"Menor < {datos['actual']}"],datos)
        self.assertEqual(datos["barras"],5,datos)
        self.assertEqual(datos["barrasEtiquetas"],["≤20","20–30","30–40","40–50",">50"],datos)
        self.assertEqual(datos["ejePrecio"]["modo"],"array",datos)
        self.assertEqual(datos["ejePrecio"]["valores"],[250,500,1000,2000,4000,7000],datos)
        self.assertEqual(datos["ejePrecio"]["textos"],["250","500","1.000","2.000","4.000","7.000"],datos)
        self.assertLessEqual(datos["overflow"],1,datos)
        self.assertLessEqual(datos["tablaMedida"]["scroll"],datos["tablaMedida"]["visible"]+1,datos)
        self.assertLessEqual(datos["tablaMedida"]["ancho"],datos["tablaMedida"]["visible"]+1,datos)
        self.assertGreaterEqual(datos["alturaGrafico"],175,datos)
        self.assertIn(f"{datos['valor']:.2f}",page.locator("#volLatest").inner_text())

        page.locator("#volDiffHorizon").select_option("1")
        page.wait_for_function("() => document.getElementById('volDiffTitle').textContent.includes('1 día')")
        self.assertGreater(page.locator("#volMainTable .vol-horizon-active").count(),0)
        page.locator("#volDiffHorizon").select_option("1260")
        page.wait_for_function("() => document.getElementById('volDiffTitle').textContent.includes('5 años')")
        self.assertEqual(page.locator("#volDiffHorizon").input_value(),"1260")
        self.assertGreater(page.locator("#volMainTable .vol-horizon-active").count(),0)
        page.locator("#volThreshold").fill("50")
        page.locator("#volThreshold").press("Tab")
        page.wait_for_function("() => document.querySelector('#volMainTable tbody tr.vol-row-threshold')?.innerText.includes('Mayor ≥ 50')")
        despues=page.locator("#volMainTable").inner_text()
        self.assertIn("Mayor ≥ 50",despues)
        self.assertIn("Menor < 50",despues)
        self.assertNotIn("Volatilidad elevada",despues)
        self.assertEqual(page.locator("#volCurrent").get_attribute("aria-pressed"),"false")
        frecuencia=page.evaluate("""() => {
            const c=document.getElementById("volThresholdShare").textContent;
            const m=c.match(/Mayor o igual a 50 · ([\\d.]+)% \\(([\\d,]+)\\/([\\d,]+)\\)/);
            return m?{pct:m[1],sobre:m[2],n:m[3],texto:c}:{pct:"",sobre:"",n:"",texto:c};
        }""")
        self.assertTrue(frecuencia["pct"],frecuencia)
        self.assertEqual(frecuencia["n"].replace(",",""),str(datos["casos"]),frecuencia)
        self.assertEqual(float(frecuencia["pct"]),round(100*int(frecuencia["sobre"].replace(",",""))/datos["casos"]))
        page.locator("#volCurrent").click()
        self.assertEqual(int(float(page.locator("#volThreshold").input_value())),datos["actual"])
        self.assertEqual(page.locator("#volCurrent").get_attribute("aria-pressed"),"true")

        for width, height, label in ((1280, 680, "14 pulgadas"), (1920, 1080, "22 pulgadas")):
            with self.subTest(pantalla=label):
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_timeout(250)
                medidas = page.evaluate("""() => {
                    const root=document.documentElement;
                    const panel=document.querySelector('#p8');
                    const chart=panel?.querySelector('#volChart');
                    const diffChart=panel?.querySelector('#volDiffChart');
                    const table=panel?.querySelector('#volMainTable');
                    const rect=e=>{const r=e?.getBoundingClientRect();return r?{width:r.width,height:r.height,top:r.top,bottom:r.bottom}:null;};
                    return {
                        viewport:{width:root.clientWidth,height:root.clientHeight},
                        document:{width:root.scrollWidth,height:root.scrollHeight},
                        panel:rect(panel),chart:rect(chart),diffChart:rect(diffChart),table:rect(table),
                        bodyOverflowX:getComputedStyle(document.body).overflowX
                    };
                }""")
                self.assertLessEqual(medidas["document"]["width"], medidas["viewport"]["width"] + 1, medidas)
                self.assertLessEqual(medidas["document"]["height"], medidas["viewport"]["height"] + 1, medidas)
                self.assertIsNotNone(medidas["chart"], medidas)
                self.assertGreater(medidas["chart"]["width"], 300, medidas)
                self.assertGreater(medidas["chart"]["height"], 120, medidas)
                self.assertIsNotNone(medidas["diffChart"], medidas)
                self.assertGreater(medidas["diffChart"]["width"], 300, medidas)
                self.assertGreater(medidas["diffChart"]["height"], 120, medidas)
                self.assertIsNotNone(medidas["table"], medidas)
                self.assertGreater(medidas["table"]["width"], 500, medidas)
                self.capture_visual(page,f"volatilidad-{width}x{height}")

    def test_comparativa_flechas_entrenamiento_respetan_pasos_y_limites(self):
        context,page=self.new_page(freeze_auto=True,viewport={"width":1280,"height":680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav2").click()
        selector=page.locator("#trainPct")
        selector.wait_for(state="attached")
        valor=page.locator("#trainPctValue")
        valor.wait_for(state="visible")
        self.assertEqual(selector.get_attribute("type"),"hidden")
        self.assertEqual(page.locator("select#trainPct").count(),0)
        self.assertFalse(selector.is_visible())
        self.assertEqual(selector.input_value(),"70")
        self.assertEqual(valor.inner_text(),"70%")
        tamano=page.locator("#trainPctUp").evaluate("e=>({w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height})")
        self.assertLessEqual(tamano["w"],14,tamano)
        self.assertLessEqual(tamano["h"],10,tamano)
        self.assertEqual(page.locator("#trainPctUp").get_attribute("aria-label"),"Aumentar entrenamiento 10 puntos")
        self.assertEqual(page.locator("#trainPctDown").get_attribute("aria-label"),"Reducir entrenamiento 10 puntos")

        page.locator("#trainPctUp").click()
        self.assertEqual(selector.input_value(),"80")
        self.assertEqual(valor.inner_text(),"80%")
        page.locator("#trainPctDown").click()
        self.assertEqual(selector.input_value(),"70")
        self.assertEqual(valor.inner_text(),"70%")

        page.locator("#trainPctUp").click()
        page.locator("#trainPctUp").click()
        self.assertEqual(selector.input_value(),"90")
        self.assertEqual(valor.inner_text(),"90%")
        page.locator("#trainPctUp").click()
        self.assertEqual(selector.input_value(),"90")
        for _ in range(9):
            page.locator("#trainPctDown").click()
        self.assertEqual(selector.input_value(),"0")
        self.assertEqual(valor.inner_text(),"0%")
        page.locator("#trainPctDown").click()
        self.assertEqual(selector.input_value(),"0")
        self.assertEqual(valor.inner_text(),"0%")

    def test_comparativa_metrica_derecha_es_opcional_y_separada_por_unidades(self):
        context, page = self.new_page(freeze_auto=True, viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav2").click()
        page.locator("#cmpMetric").wait_for(state="visible")
        self.assertEqual(page.locator("#cmpMetric").input_value(), "")
        page.wait_for_function(
            "() => document.getElementById('cch')?._fullData?.some(t=>t.type==='scatter')",
            timeout=45000,
        )
        contexto = page.evaluate("""() => ({
            titulo:document.querySelector('#p2 .stats-overlay h2')?.textContent?.trim(),
            rango:document.getElementById('cs')?.textContent||'',
            prueba:document.getElementById('cf')?.textContent||'',
            anchoDocumento:document.documentElement.scrollWidth,
            anchoViewport:document.documentElement.clientWidth
        })""")
        self.assertEqual(contexto["titulo"], "RESULTADOS", contexto)
        self.assertIn("años", contexto["rango"], contexto)
        self.assertIn("Evaluación fuera de muestra", contexto["prueba"], contexto)
        self.assertNotIn("años", contexto["prueba"], contexto)
        anchos=page.locator("#ct thead th").evaluate_all("els=>els.slice(1).map(e=>e.getBoundingClientRect().width)")
        self.assertLessEqual(max(anchos)-min(anchos),1.5,anchos)
        base=page.locator("#cch").evaluate("g=>(g.layout?.shapes||[]).some(s=>s.type==='line'&&s.yref==='y'&&Math.abs(Number(s.y0)-100)<1e-8&&s.line.dash==='dot')")
        self.assertTrue(base,"Debe verse la referencia punteada Base 100")

        for width, height, label in ((1280, 680, "14 pulgadas"), (1920, 1080, "22 pulgadas")):
            with self.subTest(pantalla=label):
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_timeout(150)
                overflow = page.evaluate("""() => ({
                    documentWidth:document.documentElement.scrollWidth,
                    viewportWidth:document.documentElement.clientWidth,
                    chartWidth:document.getElementById('cch').getBoundingClientRect().width,
                    chartHeight:document.getElementById('cch').getBoundingClientRect().height
                })""")
                self.assertLessEqual(overflow["documentWidth"], overflow["viewportWidth"] + 1, overflow)
                self.assertGreater(overflow["chartWidth"], 250, overflow)
                self.assertGreater(overflow["chartHeight"], 180, overflow)

        selector = page.locator("#cmpMetric")
        selector.select_option("rr")
        page.wait_for_function(
            "() => document.getElementById('cch')?._fullData?.some(t=>t.uid==='metric-SPY')"
            " && document.getElementById('cch')._fullLayout?.yaxis2?.title?.text==='Eficiencia (%)'",
            timeout=30000,
        )
        ejes = page.evaluate("""() => {
            const g=document.getElementById('cch'),l=g._fullLayout;
            return {left:l.yaxis.nticks,right:l.yaxis2.nticks,title:l.yaxis2.title.text,
                trace:g._fullData.find(t=>t.uid==='metric-SPY')};
        }""")
        self.assertEqual(ejes["title"], "Eficiencia (%)", ejes)
        self.assertEqual(ejes["left"], ejes["right"], ejes)
        self.assertEqual(ejes["trace"]["line"]["dash"], "dot", ejes)

        selector.select_option("mdd")
        page.wait_for_function(
            "() => document.getElementById('cch')?._fullLayout?.yaxis2?.title?.text==='Máx. caída (%)'",
            timeout=30000,
        )
        self.assertEqual(
            page.locator("#cch").evaluate("(g)=>g._fullLayout.yaxis2.title.text"),
            "Máx. caída (%)",
        )

        selector.select_option("")
        page.wait_for_function(
            "() => !document.getElementById('cch')?._fullData?.some(t=>t.uid?.startsWith('metric-'))",
            timeout=30000,
        )
        self.assertIsNone(
            page.locator("#cch").evaluate("(g)=>g._fullLayout.yaxis2?.title?.text||null")
        )


    def test_tipografia_compacta_respeta_minimo_10px_en_14_y_22_pulgadas(self):
        context,page=self.new_page(
            freeze_auto=True,viewport={"width":1280,"height":680}
        )
        self.addCleanup(context.close)
        self.enter_app(page)

        def medir(selectores):
            return page.evaluate("""(selectores) => {
                const salida={};
                for (const [nombre,selector] of Object.entries(selectores)) {
                    const elementos=[...document.querySelectorAll(selector)]
                        .filter(e=>e.getClientRects().length>0);
                    const tamanos=elementos.map(e=>parseFloat(getComputedStyle(e).fontSize));
                    salida[nombre]={cantidad:elementos.length,minimo:tamanos.length?Math.min(...tamanos):null};
                }
                return salida;
            }""",selectores)

        def verificar(pantalla,width,selectores):
            medidas=medir(selectores)
            for grupo,medida in medidas.items():
                with self.subTest(pantalla=pantalla,ancho=width,grupo=grupo):
                    self.assertGreater(medida["cantidad"],0,(pantalla,width,grupo,medidas))
                    self.assertGreaterEqual(medida["minimo"],10,(pantalla,width,grupo,medidas))
            return medidas

        pantallas=(
            ("Cartera",{
                "acciones":"#p1 > .ctl button",
            }),
            ("Comparativa",{
                "chips":"#p2 .cmp-toolbar #chips .chip",
                "selectores":"#p2 .cmp-toolbar select",
                "controles":"#p2 .cmp-toolbar .it",
                "acciones":"#p2 .cmp-actions button",
                "periodos":"#p2 .chart-panel #rangeControls button",
                "fechas":"#p2 .chart-panel .date-controls label",
                "encabezados":"#p2 .stats-overlay #ct th",
                "celdas":"#p2 .stats-overlay #ct td",
            }),
            ("Privados",{
                "cuerpo":"#p4 .sb",
            }),
            ("Ganancias",{
                "introduccion":"#p6 .spx-intro",
                "etiquetas":"#p6 .spx-signals label",
                "fechas":"#p6 .spx-date-controls label",
                "periodos":"#p6 #spxRangeControls button",
            }),
            ("Resultados BRK",{
                "metadatos":"#p5 #brkFinSub",
                "nota":"#p5 #brkFinNote",
            }),
            ("Volatilidad",{
                "encabezados":"#p8 #volMainTable th",
                "valores":"#p8 #volMainTable tbody td",
                "detalle":"#p8 #volMainTable tbody td small",
            }),
        )
        for width,height in ((1280,680),(1920,1080)):
            page.set_viewport_size({"width":width,"height":height})
            verificar("Navegación",width,{"encabezados":"#w .nav-heading"})

            for nombre,selectores in pantallas:
                nav={"Cartera":"#nav1","Comparativa":"#nav2","Privados":"#nav4",
                     "Ganancias":"#nav6","Resultados BRK":"#nav5","Volatilidad":"#nav8"}[nombre]
                page.locator(nav).click()
                if nombre=="Cartera":
                    page.wait_for_function(
                        "() => document.querySelectorAll('#p1 > .ctl button').length>=7"
                    )
                elif nombre=="Comparativa":
                    page.wait_for_function(
                        "() => document.getElementById('cch')?._fullData?.some(t=>t.type==='scatter')",
                        timeout=45000,
                    )
                    page.wait_for_function(
                        "() => document.querySelectorAll('#p2 .cmp-toolbar #chips .chip').length>0"
                        " && document.querySelectorAll('#p2 .stats-overlay #ct th').length>0",
                        timeout=30000,
                    )
                elif nombre=="Privados":
                    page.wait_for_function(
                        "() => document.querySelector('#p4 .sb')?.getClientRects().length>0",
                        timeout=15000,
                    )
                elif nombre=="Ganancias":
                    page.wait_for_function(
                        "() => !!document.getElementById('spxCombined')?._fullLayout"
                        " && document.querySelector('#p6 .spx-intro')?.getClientRects().length>0"
                        " && document.querySelectorAll('#p6 .spx-signals label').length>0",
                        timeout=45000,
                    )
                elif nombre=="Resultados BRK":
                    page.wait_for_function(
                        "() => !!document.querySelector('#p5 #brkFinSub')?.textContent.trim()"
                        " && !!document.querySelector('#p5 #brkFinNote')?.textContent.trim()",
                        timeout=30000,
                    )
                else:
                    page.wait_for_function(
                        "() => document.querySelectorAll('#p8 #volMainTable tbody tr').length>=5",
                        timeout=30000,
                    )
                medidas=verificar(nombre,width,selectores)
                if nombre=="Privados":
                    self.assertGreaterEqual(
                        medidas["cuerpo"]["minimo"],12,(nombre,width,medidas)
                    )
                if nombre=="Ganancias":
                    self.assertGreaterEqual(
                        medidas["introduccion"]["minimo"],12,(nombre,width,medidas)
                    )
                    for grupo in ("etiquetas","fechas"):
                        self.assertGreaterEqual(
                            medidas[grupo]["minimo"],11,(nombre,width,grupo,medidas)
                        )
                if nombre=="Volatilidad":
                    tabla=medir({
                        "encabezados":"#p8 #volMainTable th",
                        "valores":"#p8 #volMainTable tbody td",
                    })
                    for grupo,medida in tabla.items():
                        self.assertGreaterEqual(medida["minimo"],11,(width,height,grupo,tabla))
                if nombre=="Comparativa":
                    tabla=medir({
                        "encabezados":"#p2 .stats-overlay #ct th",
                        "valores":"#p2 .stats-overlay #ct td",
                    })
                    for grupo,medida in tabla.items():
                        self.assertGreaterEqual(
                            medida["minimo"],11,(width,height,grupo,tabla)
                        )
                    minimo_optimo=page.locator("#p2 #optWeightsOverlay").evaluate(
                        "(e)=>parseFloat(getComputedStyle(e).fontSize)"
                    )
                    self.assertGreaterEqual(minimo_optimo,10,(width,height,minimo_optimo))

                    alturas=page.evaluate("""() => {
                        const medir = selector => [...document.querySelectorAll(selector)]
                            .filter(e => e.getClientRects().length > 0)
                            .map(e => e.getBoundingClientRect().height);
                        const grupos = {
                            chips: medir("#p2 .cmp-toolbar #chips .chip"),
                            selectores: medir("#p2 .cmp-toolbar select"),
                            acciones: medir("#p2 .cmp-actions button")
                        };
                        return Object.fromEntries(Object.entries(grupos).map(([nombre,valores]) => [
                            nombre,
                            {cantidad:valores.length,minimo:valores.length?Math.min(...valores):null,
                             maximo:valores.length?Math.max(...valores):null}
                        ]));
                    }""")
                    for grupo,medida in alturas.items():
                        with self.subTest(width=width,height=height,control=grupo):
                            self.assertGreater(medida["cantidad"],0,(width,height,grupo,alturas))
                            self.assertGreaterEqual(medida["minimo"],27,(width,height,grupo,alturas))
                            self.assertLessEqual(medida["maximo"]-medida["minimo"],1,
                                                 (width,height,grupo,alturas))




    def test_microtextos_visibles_respetan_piso_tipografico(self):
        context,page=self.new_page(freeze_auto=True,viewport={"width":1280,"height":680})
        self.addCleanup(context.close)
        self.enter_app(page)

        for width,height in ((1280,680),(1920,1080)):
            page.set_viewport_size({"width":width,"height":height})
            page.wait_for_function(
                "() => document.querySelector('#w .nav button.brand span')?.getClientRects().length>0"
            )
            tamano_marca=page.locator("#w .nav button.brand span").evaluate(
                "(e)=>parseFloat(getComputedStyle(e).fontSize)"
            )
            self.assertGreaterEqual(tamano_marca,10,(width,height,tamano_marca))

            page.locator("#screenHelpButton").click()
            page.locator("#screenHelpBackdrop").wait_for(state="visible")
            tamano_ayuda=page.locator(".screen-help-kicker").evaluate(
                "(e)=>parseFloat(getComputedStyle(e).fontSize)"
            )
            self.assertGreaterEqual(tamano_ayuda,10,(width,height,tamano_ayuda))
            page.locator("#screenHelpClose").click()
            page.locator("#screenHelpBackdrop").wait_for(state="hidden")

        page.set_viewport_size({"width":900,"height":680})
        page.locator("#nav1").click()
        page.wait_for_function(
            "() => [...document.querySelectorAll('#p1 .consolidado-tab')]"
            ".some(e=>e.getClientRects().length>0)"
        )
        minimo=page.locator("#p1 .consolidado-tab").evaluate_all(
            "(es)=>Math.min(...es.filter(e=>e.getClientRects().length)"
            ".map(e=>parseFloat(getComputedStyle(e).fontSize)))"
        )
        self.assertGreaterEqual(minimo,10,(900,680,minimo))

if __name__ == "__main__":
    unittest.main()
