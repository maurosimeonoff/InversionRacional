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

    def test_sonido_bloqueado_no_se_reproduce_tardiamente_al_navegar(self):
        context, page = self.new_page()
        self.addCleanup(context.close)
        page.evaluate("""() => {
            window.__irSoundAttempts = [];
            window.__winkStartedAt = null;
            const portrait = document.getElementById('finSplashPortrait');
            new MutationObserver(() => {
                if (portrait.classList.contains('is-winking') && window.__winkStartedAt === null) {
                    window.__winkStartedAt = performance.now();
                }
            }).observe(portrait, {attributes: true, attributeFilter: ['class']});
            HTMLMediaElement.prototype.play = function() {
                if (String(this.src).includes('cash-register.mp3') && !this.muted && !this.loop) {
                    window.__irSoundAttempts.push(performance.now());
                    return Promise.reject(new DOMException('Autoplay blocked', 'NotAllowedError'));
                }
                return Promise.reject(new DOMException('Autoplay blocked', 'NotAllowedError'));
            };
        }""")
        self.enter_app(page)
        page.wait_for_function("() => window.__winkStartedAt !== null", timeout=5000)
        intentos = page.evaluate("window.__irSoundAttempts")
        self.assertEqual(len(intentos), 1, intentos)
        self.assertLessEqual(abs(intentos[0] - page.evaluate("window.__winkStartedAt")), 200, intentos)
        # El primer clic posterior a la bienvenida no debe disparar audio atrasado.
        page.locator("#nav2").click()
        page.wait_for_timeout(150)
        self.assertEqual(page.evaluate("window.__irSoundAttempts.length"), 1)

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
        page.locator("#topCoverage").fill("50")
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
        self.assertIn("variación del período", tabla_corta["rango"])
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
        self.assertEqual(controles_antes["posiciones"], "10")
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
        self.assertGreater(medidas["ratioIzquierda"], 0.43, medidas)
        self.assertLess(medidas["ratioIzquierda"], 0.52, medidas)
        self.assertGreaterEqual(medidas["fuenteNavegacion"], 14, medidas)
        self.assertGreaterEqual(medidas["fuenteEtiquetas"], 11, medidas)
        self.assertEqual(medidas["fuenteNumeros"], medidas["fuenteEjePonderacion"], medidas)
        self.assertEqual(medidas["barras"], 3, medidas)
        self.assertEqual(medidas["apiladas"], "stack", medidas)
        self.assertEqual(medidas["cobertura"], medidas["totalPosiciones"], medidas)
        self.assertGreater(medidas["g2"]["width"], 300, medidas)
        self.assertGreater(medidas["g2"]["height"], 200, medidas)
        self.assertTrue(medidas["sinTabla"], medidas)
        self.assertTrue(medidas["controles"], medidas)

    def test_acento_de_cobertura_y_etiquetas_de_consolidado_es_claro_y_coherente(self):
        context,page=self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function("() => document.getElementById('g2')?.data?.some(t=>t.name==='Cobertura') && document.getElementById('g3')?.data?.[0]?.type==='pie'",timeout=15000)
        datos=page.evaluate("""() => {
            const gd=document.getElementById('g2'),pie=document.getElementById('g3'),line=gd.data.find(t=>t.name==='Cobertura');
            return {line:line?.line?.color,marker:line?.marker?.color,axis:gd.layout.yaxis2?.tickfont?.color,
                titleColor:gd.layout.yaxis2?.title?.font?.color,title:gd.layout.yaxis2?.title?.text,
                ticks:gd.layout.yaxis2?.ticktext,labelColor:pie.data[0]?.textfont?.color,labelSize:pie.data[0]?.textfont?.size};
        }""")
        for key in ("line","marker","axis","titleColor","labelColor"):
            self.assertEqual(datos[key],"#D7B8FF",datos)
        self.assertEqual(datos["title"],"Cobertura acumulada")
        self.assertNotIn("(%)",datos["title"])
        self.assertTrue(datos["ticks"] and all(str(x).endswith("%") for x in datos["ticks"]),datos)
        self.assertGreaterEqual(datos["labelSize"],11)
        page.locator("#consolidadoSector").click()
        page.wait_for_function("() => document.getElementById('g3')?.data?.[0]?.labels?.includes('Tecnología')",timeout=5000)
        self.assertEqual(page.evaluate("() => document.getElementById('g3').data[0].textfont.color"),"#D7B8FF")


    def test_consolidado_anillo_mantiene_el_centro_al_navegar_por_detalle(self):
        context,page=self.new_page(freeze_auto=True)
        self.addCleanup(context.close)
        self.enter_app(page)
        page.wait_for_function("() => document.getElementById('g3')?._fullLayout && document.getElementById('g3')?._fullData?.[0]?.type==='pie'",timeout=15000)
        def center():
            return page.evaluate("""() => {
                const gd=document.getElementById('g3'),s=gd?._fullLayout?._size,d=gd?._fullData?.[0]?.domain;
                if(!gd||!s||!d)return null;
                const r=gd.getBoundingClientRect();
                return {x:r.left+s.l+s.w*(d.x[0]+d.x[1])/2,y:r.top+s.t+s.h*(d.y[0]+d.y[1])/2,
                    m:{l:gd._fullLayout.margin.l,r:gd._fullLayout.margin.r,t:gd._fullLayout.margin.t,b:gd._fullLayout.margin.b}};
            }""")
        def labels():return page.evaluate("() => document.getElementById('g3').data[0].labels")
        def stable(ref,where):
            now=center()
            self.assertIsNotNone(now,where)
            self.assertAlmostEqual(now["x"],ref["x"],delta=1.0,msg=where)
            self.assertAlmostEqual(now["y"],ref["y"],delta=1.0,msg=where)
            self.assertEqual(now["m"],ref["m"],where)
        self.assertEqual(page.locator("#drillBack").count(),0)
        ref=center()
        page.locator("#consolidadoSector").click()
        page.wait_for_function("() => document.getElementById('g3')?.data?.[0]?.labels?.includes('Tecnología')",timeout=5000)
        stable(ref,"Sector")
        before=labels()
        sector=page.evaluate("""() => {
            const gd=document.getElementById('g3'),names=['Energía','Materiales','Industrial','Discrecional','Básico','Salud','Finanzas','Tecnología','Comunicación','Utilidades','Inmobiliario'];
            const label=gd.data[0].labels.find(x=>names.includes(x));if(!label||!gd.__finClickAction)throw new Error('Sector no seleccionable');gd.__finClickAction({label});return label;
        }""")
        page.wait_for_function("(p)=>JSON.stringify(document.getElementById('g3')?.data?.[0]?.labels)!==JSON.stringify(p)",arg=before,timeout=5000)
        self.assertEqual(page.locator("#consolidadoSector").get_attribute("aria-pressed"),"true")
        stable(ref,f"industrias de {sector}")
        before=labels()
        industry=page.evaluate("""() => {
            const gd=document.getElementById('g3'),label=gd.data[0].labels.find(x=>x!=='Resto');
            if(!label||!gd.__finClickAction)throw new Error('Industria no seleccionable');gd.__finClickAction({label});return label;
        }""")
        page.wait_for_function("(p)=>JSON.stringify(document.getElementById('g3')?.data?.[0]?.labels)!==JSON.stringify(p)",arg=before,timeout=5000)
        self.assertEqual(page.locator("#consolidadoIndustria").get_attribute("aria-pressed"),"true")
        stable(ref,f"empresas de {industry}")

        page.locator("#consolidadoIndustria").click()
        before=labels()
        industryGlobal=page.evaluate("""() => {
            const gd=document.getElementById('g3'),label=gd.data[0].labels.find(x=>x!=='Resto');
            if(!label||!gd.__finClickAction)throw new Error('Industria global no seleccionable');gd.__finClickAction({label});return label;
        }""")
        page.wait_for_function("(p)=>JSON.stringify(document.getElementById('g3')?.data?.[0]?.labels)!==JSON.stringify(p)",arg=before,timeout=5000)
        stable(ref,f"empresas de {industryGlobal}")

        page.locator("#consolidadoGlobal").click()
        page.wait_for_function("() => ['SPY','QQQ','BRK'].some(x=>document.getElementById('g3')?.data?.[0]?.labels?.includes(x))",timeout=5000)
        self.assertEqual(page.locator("#consolidadoGlobal").get_attribute("aria-pressed"),"true")
        stable(ref,"Global")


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
                self.assertAlmostEqual(m["ratio"],0.5,delta=0.08,msg=f"{label}: {m}")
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
            ("nav7", "Modelo"),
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
                efficiency:document.getElementById('spxEfficiency')?.innerText||'',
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
        self.assertIn("Ventaja compuesta vs. SPY", datos["efficiency"])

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
            "&& t.some(x=>x.uid==='ust-real') && t.some(x=>x.uid==='percentile-median') && t.some(x=>x.uid==='rolling-bars') && t.some(x=>x.uid==='rolling-current') && !!g._fullLayout.yaxis4; }",
            timeout=30000,
        )
        datos = page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),t=g._fullData||[];
            const find=uid=>t.find(x=>x.uid===uid);
            const price=find('price'),earnings=find('earnings'),brecha=find('brecha'),cash=find('ust-real');
            const rolling=find('rolling-bars'),rollingCurrent=find('rolling-current');
            const median=find('percentile-median'),eff=document.getElementById('spxEfficiency');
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
                efficiencyCards:[...eff.children].filter(x=>!x.classList.contains('eff-note')).length,
                efficiencyTop:eff.getBoundingClientRect().top,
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
        self.assertEqual(datos["variationAxisTitle"], "Variación n semanas", datos)
        self.assertTrue(datos["hasFourthRightAxis"], datos)
        self.assertEqual(datos["earningsAxis"], "y4", datos)
        self.assertEqual(datos["earningsAxisType"], "log", datos)
        self.assertEqual(datos["earningsAxisSide"], "right", datos)
        self.assertEqual(datos["earningsAxisTitle"], "Ganancia", datos)
        self.assertEqual(datos["rollingBarsAxis"], "y5", datos)
        self.assertGreater(datos["rollingBarCount"], 1000, datos)
        self.assertLess(datos["rollingBarCount"], 5000, datos)
        self.assertEqual(datos["rollingN"], "5", datos)
        self.assertGreater(int(datos["rollingMax"]), 1000, datos)
        self.assertLess(int(datos["rollingMax"]), 5000, datos)
        self.assertEqual(datos["rollingCurrentColor"], "#FF50A0", datos)
        self.assertEqual(datos["rollingCurrentDash"], "dot", datos)
        self.assertGreater(datos["rateCount"], 1000, datos)
        self.assertEqual(datos["rateName"], "Letra del Tesoro de Estados Unidos a 3 meses", datos)
        self.assertIn("Total histórico", datos["medianName"])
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
        self.assertEqual(datos["efficiencyCards"], 4, datos)
        self.assertLess(datos["efficiencyTop"], datos["controlsTop"], datos)
        self.assertLess(datos["controlsTop"], datos["graphTop"], datos)
        self.assertGreater(datos["chartHeight"], 250, datos)
        self.assertIn("Brecha", datos["summary"])
        self.assertRegex(datos["summary"], r"Percentil \d+")
        self.assertEqual(datos["rangeGap"], 3, datos)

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


    def test_ganancias_tbill3m_muestra_mediana_historica_total_y_tarjetas_antes_del_grafico(self):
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
            const eff=document.getElementById('spxEfficiency');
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
                tarjetas:[...eff.children].filter(x=>!x.classList.contains('eff-note')).length,
                tarjetasAntes:eff.getBoundingClientRect().top<controls.getBoundingClientRect().top,
                controlesAntes:controls.getBoundingClientRect().top<chart.top,
                altoGrafico:chart.height,
                ejeDerecho:g._fullLayout.yaxis2?.overlaying==='y'&&g._fullLayout.yaxis2?.side==='right'
            };
        }""")
        self.assertIn("Total histórico",datos["mediana"],datos)
        self.assertGreater(datos["medianaPuntos"],100,datos)
        self.assertEqual(datos["tasa"],"tbill3m",datos)
        self.assertTrue(datos["tasaOculta"],datos)
        self.assertEqual(datos["ventana"],"total",datos)
        self.assertTrue(datos["ventanaOculta"] and datos["estadisticosOcultos"],datos)
        self.assertIsNone(datos["proyeccion"],datos)
        self.assertTrue(datos["proyeccionVisible"],datos)
        self.assertEqual(datos["tarjetas"],4,datos)
        self.assertTrue(datos["tarjetasAntes"] and datos["controlesAntes"],datos)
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
            "() => document.getElementById('spxCombined')?._fullLayout "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.name==='Brecha') "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.uid==='rolling-bars')",
            timeout=30000,
        )
        page.wait_for_function(
            "() => { const t=document.getElementById('spxCombined')?._fullData||[]; "
            "return t.some(x=>x.uid==='ust-real'&&x.name==='Letra del Tesoro de Estados Unidos a 3 meses') "
            "&& t.some(x=>x.uid==='brecha') && t.some(x=>x.uid==='percentile-median'); }",
            timeout=30000,
        )
        datos=page.evaluate("""async () => {
            const payload=await fetch('/InversionRacional/ultima_publicacion.json').then(r=>r.json());
            const diario=payload.SPX?.daily_price_series||[],semanas=new Map();
            for(const r of diario){
                const fecha=new Date(r.date+'T00:00:00Z'),desplazamiento=(fecha.getUTCDay()+6)%7;
                const lunes=new Date(Date.UTC(fecha.getUTCFullYear(),fecha.getUTCMonth(),fecha.getUTCDate()-desplazamiento));
                semanas.set(lunes.toISOString().slice(0,10),r);
            }
            const semanal=[...semanas.values()],fuenteValores=semanal.map(r=>Number(r.price)),fuenteRetornos=[];
            for(let i=5;i<fuenteValores.length;i++)fuenteRetornos.push((fuenteValores[i]/fuenteValores[i-5]-1)*100);
            const fechaInicio=payload.SPX?.series?.[0]?.date||'',preciosEsperados=semanal.filter(r=>r.date>=fechaInicio);
            const g=document.getElementById('spxCombined'),t=g._fullData||[],sh=g._fullLayout.shapes||[];
            const real=t.find(x=>x.uid==='ust-real'),brecha=t.find(x=>x.uid==='brecha');
            const barras=t.find(x=>x.uid==='rolling-bars'),linea=t.find(x=>x.uid==='rolling-current'),precio=t.find(x=>x.uid==='price');
            const precioRaw=(g.data||[]).find(x=>x.uid==='price');
            const seriePrecio=(precio?.y||[]).map(Number),retornosPrecio=[];
            const serieRaw=(precioRaw?.y||[]).map(Number),retornosRaw=[];
            for(let i=5;i<seriePrecio.length;i++)retornosPrecio.push((seriePrecio[i]/seriePrecio[i-5]-1)*100);
            for(let i=5;i<serieRaw.length;i++)retornosRaw.push((serieRaw[i]/serieRaw[i-5]-1)*100);
            return {real:real?.y?.length||0,brecha:brecha?.y?.length||0,
                rollingCount:barras?.y?.length||0,rollingPositive:barras?.y?.filter(v=>v>=0).length||0,
                rollingNegative:barras?.y?.filter(v=>v<0).length||0,rollingMin:Math.min(...(barras?.y||[])),rollingMax:Math.max(...(barras?.y||[])),
                priceNegative5w:retornosPrecio.filter(v=>v<0).length,priceMin5w:Math.min(...retornosPrecio),priceMax5w:Math.max(...retornosPrecio),
                sourceDailyCount:diario.length,sourceWeeklyCount:semanal.length,sourceNegative5w:fuenteRetornos.filter(v=>v<0).length,sourceMin5w:Math.min(...fuenteRetornos),sourceMax5w:Math.max(...fuenteRetornos),
                sourceFirst:semanal[0],sourceLast:semanal.at(-1),expectedPriceCount:preciosEsperados.length,rawCount:serieRaw.length,rawNegative5w:retornosRaw.filter(v=>v<0).length,rawMin5w:Math.min(...retornosRaw),rawMax5w:Math.max(...retornosRaw),
                priceFirstDate:precio?.x?.[0],priceLastDate:precio?.x?.at(-1),priceFirst:precio?.y?.[0],priceLast:precio?.y?.at(-1),
                rollingAxis:barras?.yaxis||'',currentLineColor:linea?.line?.color||'',currentLineDash:linea?.line?.dash||'',
                priceStart:precio?.x?.[0]||'',rollingStart:barras?.x?.[0]||'',
                percentileUids:t.filter(x=>String(x.uid||'').startsWith('percentile-')).map(x=>x.uid),
                positionFills:sh.filter(x=>String(x.fillcolor).includes('rgba(239,98,98,0.055)')||String(x.fillcolor).includes('rgba(69,193,122,0.035)')).length,
                markers:(g.layout.annotations||[]).filter(x=>x.text==='▼'||x.text==='▲').length};
        }""")
        self.assertGreater(datos["real"],1000,datos)
        self.assertGreater(datos["brecha"],100,datos)
        self.assertEqual(datos["percentileUids"],["percentile-median"],datos)
        self.assertTrue(datos["priceStart"].startswith("1979"),datos)
        self.assertTrue(datos["rollingStart"].startswith("1979"),datos)
        self.assertGreater(datos["positionFills"],0,datos)
        self.assertGreater(datos["markers"],0,datos)
        self.assertGreater(datos["sourceWeeklyCount"],1000,datos)
        self.assertLess(datos["sourceWeeklyCount"],5000,datos)
        self.assertGreater(datos["sourceNegative5w"],0,datos)
        self.assertGreater(datos["rawNegative5w"],0,datos)
        self.assertEqual(datos["rawCount"],datos["expectedPriceCount"],datos)
        self.assertGreater(datos["rawCount"],1000,datos)
        self.assertLess(datos["rawCount"],5000,datos)
        self.assertGreater(datos["rollingCount"],1000,datos)
        self.assertLess(datos["rollingCount"],5000,datos)
        self.assertGreater(datos["rollingPositive"],0,datos)
        self.assertGreater(datos["rollingNegative"],0,datos)
        self.assertEqual(datos["rollingAxis"],"y5",datos)
        rejillas = page.evaluate("""() => {const l=document.getElementById('spxCombined')._fullLayout;return [l.xaxis.showgrid,l.yaxis.showgrid,l.yaxis2.showgrid,l.yaxis4.showgrid,l.yaxis5.showgrid];}""")
        self.assertEqual(rejillas,[False,False,False,False,False],rejillas)
        self.assertEqual(datos["currentLineColor"],"#FF50A0",datos)
        self.assertEqual(datos["currentLineDash"],"dot",datos)
        semanas_control=page.locator("#spxRollingN")
        self.assertEqual(semanas_control.input_value(),"5")
        self.assertGreater(int(semanas_control.get_attribute("max")),1000)
        self.assertLess(int(semanas_control.get_attribute("max")),5000)
        semanas_control.fill("1")
        semanas_control.press("Tab")
        page.wait_for_function("() => document.getElementById('spxCombined')._fullData?.find(t=>t.uid==='rolling-bars')?.name==='Variación 1 semana'",timeout=15000)
        calculo=page.evaluate("""() => {
            const g=document.getElementById('spxCombined'),b=g._fullData.find(t=>t.uid==='rolling-bars');
            const [n,base,cierre]=b.customdata.at(-1);
            const esperado=(Number(cierre)/Number(base)-1)*100;
            const fechas=b.customdata.at(-1).slice(3),semana=d=>{const f=new Date(d+'T00:00:00Z'),dias=(f.getUTCDay()+6)%7;return new Date(Date.UTC(f.getUTCFullYear(),f.getUTCMonth(),f.getUTCDate()-dias)).toISOString().slice(0,10);};
            const semanaInicio=semana(fechas[0]),semanaFin=semana(fechas[1]),saltoSemanas=(Date.parse(semanaFin)-Date.parse(semanaInicio))/86400000;
            return {n,base,cierre,esperado,observado:Number(b.y.at(-1)),actual:Number(g._fullData.find(t=>t.uid==='rolling-current').y.at(-1)),saltoSemanas};
        }""")
        self.assertEqual(calculo["n"],1,msg=str(calculo))
        self.assertGreater(calculo["base"],0,msg=str(calculo))
        self.assertGreater(calculo["cierre"],0,msg=str(calculo))
        self.assertAlmostEqual(calculo["observado"],calculo["esperado"],places=8,msg=str(calculo))
        self.assertAlmostEqual(calculo["actual"],calculo["esperado"],places=8,msg=str(calculo))
        self.assertEqual(calculo["saltoSemanas"],7,msg=str(calculo))
        boton=page.locator("#spxRollingToggle")
        boton.click()
        self.assertEqual(boton.get_attribute("aria-pressed"),"false")
        page.wait_for_function("() => {const g=document.getElementById('spxCombined'),d=g._fullLayout.yaxis?.domain||[],t=g._fullData||[];return !t.some(x=>x.uid==='rolling-bars'||x.uid==='rolling-current')&&d.length===2&&d[0]<=0.001&&d[1]>=0.999;}",timeout=15000)
        boton.click()
        page.wait_for_function("() => {const g=document.getElementById('spxCombined');return g._fullLayout.yaxis5?.visible!==false&&g._fullData?.some(t=>t.uid==='rolling-bars');}",timeout=15000)
        self.assertEqual(page.locator("#spxSignalTenor").input_value(),"tbill3m")
        self.assertEqual(page.locator("#spxStatsWindow").input_value(),"total")
        self.assertEqual(page.locator("#spxShowProjection").count(),0)


    def test_ganancias_establecer_persiste_preferencia_para_siguiente_sesion(self):
        preferencia_antigua = {
            "version": 6, "period": "5y", "buyThreshold": 1.2, "sellThreshold": -0.8,
            "signalTenor": "10y", "defensiveTenor": "10y", "showProjection": True,
            "statsWindow": "5y", "showStats": False, "earningsMode": "forward"
        }
        context, page = self.new_page(storage={"ir_ganancias_preferencia_v2": preferencia_antigua})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function(
            "() => document.getElementById('spxCombined')?._fullLayout "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.uid==='ust-real') "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.uid==='percentile-median')",
            timeout=30000,
        )
        self.assertEqual(page.locator("#spxSignalTenor").input_value(),"tbill3m")
        self.assertEqual(page.locator("#spxStatsWindow").input_value(),"total")
        self.assertEqual(page.locator("#spxShowProjection").count(),0)
        self.assertEqual(page.locator("#spxStatsToggle").get_attribute("aria-pressed"),"true")
        self.assertTrue(page.locator("#spxSignalTenor").evaluate("(el)=>el.type==='hidden'"))
        self.assertTrue(page.locator("#spxStatsWindow").evaluate("(el)=>el.type==='hidden'"))
        self.assertTrue(page.locator("#spxStatsToggle").evaluate("(el)=>getComputedStyle(el).display==='none'"))
        self.assertEqual(page.locator("#spxRollingN").input_value(),"5")
        self.assertEqual(page.locator("#spxRollingToggle").get_attribute("aria-pressed"),"true")

        establecer=page.locator("#spxEstablecer")
        self.assertTrue(establecer.is_disabled())
        page.locator("#spxRollingN").fill("20")
        page.locator("#spxRollingToggle").click()
        page.locator("#spxBuyThreshold").fill("1.3")
        self.assertFalse(establecer.is_disabled())
        establecer.click()
        page.wait_for_function(
            "() => document.getElementById('spxEstablecer')?.textContent === 'Establecido'",
            timeout=5000,
        )
        guardada=page.evaluate("() => JSON.parse(localStorage.getItem('ir_ganancias_preferencia_v2'))")
        self.assertEqual(guardada["version"],7)
        self.assertEqual(guardada["rollingN"],20)
        self.assertFalse(guardada["rollingEnabled"])
        self.assertEqual(guardada["period"],"5y")
        self.assertEqual(guardada["buyThreshold"],1.3)
        self.assertEqual(guardada["sellThreshold"],-0.8)
        self.assertEqual(guardada["signalTenor"],"tbill3m")
        self.assertEqual(guardada["defensiveTenor"],"tbill3m")
        self.assertNotIn("showProjection",guardada)
        self.assertEqual(guardada["statsWindow"],"total")
        self.assertTrue(guardada["showStats"])

        context.close()
        context,page=self.new_page(storage={"ir_ganancias_preferencia_v2":guardada})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav6").click()
        page.wait_for_function(
            "() => document.getElementById('spxCombined')?._fullLayout "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.name==='Letra del Tesoro de Estados Unidos a 3 meses') "
            "&& document.getElementById('spxCombined')._fullData?.some(t=>t.uid==='percentile-median')",
            timeout=30000,
        )
        self.assertEqual(page.locator("#spxBuyThreshold").input_value(),"1.3")
        self.assertEqual(page.locator("#spxSellThreshold").input_value(),"-0.8")
        self.assertEqual(page.locator("#spxSignalTenor").input_value(),"tbill3m")
        self.assertEqual(page.locator("#spxShowProjection").count(),0)
        self.assertEqual(page.locator("#spxStatsWindow").input_value(),"total")
        self.assertEqual(page.locator("#spxStatsToggle").get_attribute("aria-pressed"),"true")
        self.assertEqual(page.locator("#spxRollingN").input_value(),"20")
        self.assertEqual(page.locator("#spxRollingToggle").get_attribute("aria-pressed"),"false")
        self.assertFalse(page.locator("#spxCombined").evaluate("(el)=>el._fullData?.some(t=>t.uid==='rolling-bars')"))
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


    def test_modelo_brecha_usa_fases_independientes_y_muestra_tres_horizontes(self):
        context, page = self.new_page(freeze_auto=True, viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav7").click()
        page.wait_for_function("""() => [1,2,3].every(h => {
            const g=document.getElementById('modeloChart'+h);
            return g?._fullLayout && (g._fullData||[]).some(t=>t.mode==='markers' && t.x?.length);
        })""", timeout=30000)
        datos = page.evaluate("""() => [1,2,3].map(h => {
            const g=document.getElementById('modeloChart'+h),t=g._fullData||[];
            return {
                points:t.filter(x=>x.mode==='markers').reduce((n,x)=>n+(x.x?.length||0),0),
                phases:t.filter(x=>x.mode==='markers').length,
                starts:t.filter(x=>x.mode==='markers').map(x=>(x.text||[]).map(Number)),
                equations:(g._fullLayout.annotations||[]).map(a=>a.text),
                chart:g.getBoundingClientRect().toJSON()
            };
        })""")
        self.assertGreater(datos[0]["points"], 20, datos)
        self.assertGreaterEqual(datos[1]["phases"], 2, datos)
        self.assertGreaterEqual(datos[2]["phases"], 3, datos)
        for horizonte, item in enumerate(datos, start=1):
            self.assertGreater(item["points"], 0, datos)
            self.assertTrue(any("Y =" in equation for equation in item["equations"]), datos)
            self.assertGreater(item["chart"]["width"], 200, datos)
            for fase in item["starts"]:
                self.assertTrue(all(b - a >= horizonte for a, b in zip(fase, fase[1:])), (horizonte, fase, datos))
        page.locator("#modeloModo").select_option("past")
        page.wait_for_function(
            "() => document.getElementById('modeloCobertura')?.textContent.includes('pasada')",
            timeout=10000,
        )
        self.assertFalse(page.locator("#modeloError").is_visible())
        page.locator("#modeloModo").select_option("forward")
        page.wait_for_function(
            "() => document.getElementById('modeloCobertura')?.textContent.includes('futura')",
            timeout=10000,
        )
        self.assertFalse(page.locator("#modeloError").is_visible())



    def test_volatilidad_pantalla_y_umbral_dinamico(self):
        context, page = self.new_page(freeze_auto=True, viewport={"width": 1280, "height": 680})
        self.addCleanup(context.close)
        self.enter_app(page)
        page.locator("#nav8").click()
        page.wait_for_function("() => document.getElementById('volThreshold') && !document.getElementById('p8').hidden")
        controles = page.evaluate("""() => ['volSeries','volThreshold','volThresholdRange','volCurrent','volShowSPX','volHeatHorizon'].every(id => !!document.getElementById(id))""")
        self.assertTrue(controles)
        estructura = page.evaluate("""() => ({
            anidado: document.getElementById('p6').contains(document.getElementById('p8')),
            visible: getComputedStyle(document.getElementById('p8')).display !== 'none'
        })""")
        self.assertFalse(estructura["anidado"], estructura)
        self.assertTrue(estructura["visible"], estructura)
        if page.locator("#volError").is_visible():
            self.assertIn("histórico", page.locator("#volError").inner_text().lower())
            return
        page.wait_for_function("() => document.getElementById('volChart')?._fullLayout && document.getElementById('volDiffChart')?._fullLayout")
        antes = page.locator("#volMainTable").inner_text()
        page.locator("#volThreshold").fill("50")
        page.locator("#volThreshold").press("Tab")
        despues = page.locator("#volMainTable").inner_text()
        self.assertNotEqual(antes, despues)
        self.assertIn("Diferencial", despues)

if __name__ == "__main__":
    unittest.main()
