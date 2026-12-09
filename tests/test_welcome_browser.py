import functools
import importlib.util
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PLAYWRIGHT_AVAILABLE = importlib.util.find_spec("playwright") is not None
if PLAYWRIGHT_AVAILABLE:
    from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
HTML_PATH = ROOT / "docs" / "index.html"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@unittest.skipUnless(PLAYWRIGHT_AVAILABLE, "Playwright is required for browser regression tests")
class TestWelcomeBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not HTML_PATH.is_file():
            raise RuntimeError(f"Missing generated page: {HTML_PATH}")
        handler = functools.partial(QuietHandler, directory=str(ROOT))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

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

    def new_page(self):
        context = self.browser.new_context(viewport={"width": 1280, "height": 680}, device_scale_factor=1)
        page = context.new_page()
        # Simulate a browser that rejects autoplay. The entry flow must still finish,
        # and the manual minimum-visible state must be enforced independently of audio.
        page.add_init_script("""
            window.__welcomeTexts = [];
            window.__entryClicks = 0;
            document.addEventListener('click', event => {
                if (event.target && event.target.id === 'finSplashEnter') window.__entryClicks++;
            }, true);
            const observeWelcome = () => {
                const button = document.getElementById('finSplashEnter');
                if (button) window.__welcomeTexts.push(button.textContent.trim());
                const root = document.documentElement;
                new MutationObserver(() => {
                    const current = document.getElementById('finSplashEnter');
                    if (current) window.__welcomeTexts.push(current.textContent.trim());
                }).observe(root, {subtree: true, childList: true, characterData: true});
            };
            document.addEventListener('DOMContentLoaded', observeWelcome, {once: true});
            HTMLMediaElement.prototype.play = function() {
                return Promise.reject(new DOMException('Autoplay blocked in regression test', 'NotAllowedError'));
            };
        """)
        page.goto(f"{self.base_url}/docs/index.html", wait_until="domcontentloaded")
        page.locator("#finSplashEnter").wait_for(state="visible", timeout=10000)
        return context, page

    def test_clic_manual_muestra_ingresando_500ms_y_evitar_doble_ingreso(self):
        context, page = self.new_page()
        self.addCleanup(context.close)
        self.assertEqual(page.evaluate("window.devicePixelRatio"), 1)
        overflow = page.evaluate("""() => ({
            width: document.documentElement.scrollWidth - window.innerWidth,
            height: document.documentElement.scrollHeight - window.innerHeight
        })""")
        self.assertLessEqual(overflow["width"], 1, f"Horizontal overflow at 100% zoom: {overflow}")
        self.assertLessEqual(overflow["height"], 1, f"Vertical overflow at 100% zoom: {overflow}")

        button = page.locator("#finSplashEnter")
        started = page.evaluate("performance.now()")
        button.click()
        self.assertEqual(button.inner_text().strip(), "Ingresando")
        self.assertTrue(button.is_disabled())
        self.assertEqual(button.get_attribute("aria-busy"), "true")

        # A disabled DOM button must not accept a second activation.
        button.evaluate("(element) => element.click()")
        self.assertEqual(page.evaluate("window.__entryClicks"), 1)

        page.wait_for_function(
            "() => !document.getElementById('w').classList.contains('app-preparing')",
            timeout=5000,
        )
        elapsed = page.evaluate("(started) => performance.now() - started", started)
        self.assertGreaterEqual(elapsed, 490, f"Welcome state disappeared too early ({elapsed:.1f} ms)")
        self.assertFalse(page.locator(".nav").get_attribute("inert"))
        self.assertFalse(page.locator(".pages").get_attribute("inert"))

    def test_cuenta_regresiva_automatica_no_simula_click_manual(self):
        context, page = self.new_page()
        self.addCleanup(context.close)
        page.wait_for_function(
            "() => !document.getElementById('w').classList.contains('app-preparing')",
            timeout=22000,
        )
        observed = page.evaluate("window.__welcomeTexts")
        self.assertNotIn("Ingresando", observed)
        self.assertEqual(page.evaluate("window.__entryClicks"), 0)
        self.assertFalse(page.locator(".nav").get_attribute("inert"))
        self.assertFalse(page.locator(".pages").get_attribute("inert"))


if __name__ == "__main__":
    unittest.main()
