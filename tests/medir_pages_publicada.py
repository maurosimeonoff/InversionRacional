#!/usr/bin/env python3
"""Measure the live GitHub Pages site from a real Chromium browser."""

import json
from datetime import datetime, timezone

from playwright.sync_api import sync_playwright

URL = "https://maurosimeonoff.github.io/InversionRacional/"
READY_TEXT = "Ingresando automáticamente al terminar la lectura"

INIT_SCRIPT = r"""
(() => {
  window.__irControl = {
    welcomeReadyMs: null,
    entryClickMs: null,
    appOperationalMs: null
  };
  const sample = () => {
    const state = window.__irControl;
    const status = document.getElementById('finSplashStatus');
    const root = document.getElementById('w');
    const nav = document.querySelector('.nav');
    const pages = document.querySelector('.pages');
    if (state.welcomeReadyMs === null &&
        status?.textContent.trim() === 'Ingresando automáticamente al terminar la lectura') {
      state.welcomeReadyMs = performance.now();
    }
    if (state.entryClickMs !== null && state.appOperationalMs === null &&
        root && !root.classList.contains('app-preparing') &&
        nav && !nav.hasAttribute('inert') &&
        pages && !pages.hasAttribute('inert')) {
      state.appOperationalMs = performance.now();
    }
    if (state.welcomeReadyMs === null || state.appOperationalMs === null) {
      requestAnimationFrame(sample);
    }
  };
  document.addEventListener('click', event => {
    if (event.target?.closest?.('#finSplashEnter')) {
      window.__irControl.entryClickMs ??= performance.now();
      requestAnimationFrame(sample);
    }
  }, true);
  new MutationObserver(sample).observe(document, {
    subtree: true, childList: true, characterData: true, attributes: true
  });
  requestAnimationFrame(sample);
})();
"""

def normalized_headers(headers):
    wanted = {
        "cache-control", "content-encoding", "content-length", "content-type",
        "etag", "age", "last-modified", "date", "server", "vary",
        "strict-transport-security"
    }
    return {
        str(k).lower(): str(v)
        for k, v in (headers or {}).items()
        if str(k).lower() in wanted
    }

def summarize_response(record):
    if not record:
        return None
    response = record.get("response", {})
    headers = normalized_headers(response.get("headers", {}))
    return {
        "url": record.get("url"),
        "status": response.get("status"),
        "mime_type": response.get("mimeType"),
        "headers": headers,
        "from_disk_cache": bool(response.get("fromDiskCache", False)),
        "from_service_worker": bool(response.get("fromServiceWorker", False)),
        "encoded_body_bytes_cdp": record.get("encoded_bytes"),
    }

def main():
    cycles = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            device_scale_factor=1
        )
        page = context.new_page()
        page.add_init_script(INIT_SCRIPT)

        current_cycle = {"name": "cold"}
        requests = {}
        responses = {}

        cdp = context.new_cdp_session(page)
        cdp.send("Network.enable")

        def on_request(event):
            requests[event["requestId"]] = {
                "url": event.get("request", {}).get("url"),
                "cycle": current_cycle["name"]
            }

        def on_response(event):
            request_id = event["requestId"]
            item = requests.setdefault(request_id, {
                "url": event.get("response", {}).get("url"),
                "cycle": current_cycle["name"]
            })
            item["response"] = event.get("response", {})

        def on_finished(event):
            request_id = event["requestId"]
            item = requests.get(request_id)
            if item is not None:
                item["encoded_bytes"] = event.get("encodedDataLength", 0)

        cdp.on("Network.requestWillBeSent", on_request)
        cdp.on("Network.responseReceived", on_response)
        cdp.on("Network.loadingFinished", on_finished)

        for cycle_name in ("cold", "warm_reload"):
            current_cycle["name"] = cycle_name
            if cycle_name == "cold":
                main_response = page.goto(URL, wait_until="domcontentloaded", timeout=90000)
            else:
                main_response = page.reload(wait_until="domcontentloaded", timeout=90000)

            if main_response is None or not main_response.ok:
                status = None if main_response is None else main_response.status
                raise RuntimeError(f"{cycle_name}: el documento principal devolvió HTTP {status}")

            page.wait_for_function(
                "() => document.getElementById('finSplashEnter') && "
                "document.getElementById('finSplashStatus')?.textContent.trim() === "
                "'Ingresando automáticamente al terminar la lectura'",
                timeout=120000
            )
            page.locator("#finSplashEnter").click(timeout=15000)
            page.wait_for_function(
                "() => window.__irControl?.appOperationalMs !== null",
                timeout=60000
            )
            page.wait_for_load_state("load", timeout=60000)

            timings = page.evaluate("""() => {
              const nav = performance.getEntriesByType('navigation')[0];
              const paints = performance.getEntriesByType('paint');
              const fcp = paints.find(x => x.name === 'first-contentful-paint');
              const resources = performance.getEntriesByType('resource');
              const payload = resources.filter(x => /ultima_publicacion\\.json(?:\\?|$)/.test(x.name));
              const state = window.__irControl;
              const ms = x => Number.isFinite(x) ? Math.round(x * 10) / 10 : null;
              return {
                ttfb_ms: nav ? ms(nav.responseStart - nav.requestStart) : null,
                fcp_ms: fcp ? ms(fcp.startTime) : null,
                dom_content_loaded_ms: nav ? ms(nav.domContentLoadedEventEnd) : null,
                load_event_ms: nav ? ms(nav.loadEventEnd) : null,
                welcome_ready_ms: ms(state.welcomeReadyMs),
                entry_click_ms: ms(state.entryClickMs),
                app_operational_ms: ms(state.appOperationalMs),
                click_to_operational_ms: state.entryClickMs !== null && state.appOperationalMs !== null
                  ? ms(state.appOperationalMs - state.entryClickMs) : null,
                document_bytes: nav ? {
                  transfer_size: nav.transferSize,
                  encoded_body_size: nav.encodedBodySize,
                  decoded_body_size: nav.decodedBodySize
                } : null,
                payload: payload.map(x => ({
                  transfer_size: x.transferSize,
                  encoded_body_size: x.encodedBodySize,
                  decoded_body_size: x.decodedBodySize,
                  duration_ms: ms(x.duration),
                  response_end_ms: ms(x.responseEnd)
                })),
                all_resource_timing: {
                  count: resources.length,
                  transfer_size_bytes: resources.reduce((a, x) => a + x.transferSize, 0),
                  encoded_body_bytes: resources.reduce((a, x) => a + x.encodedBodySize, 0),
                  decoded_body_bytes: resources.reduce((a, x) => a + x.decodedBodySize, 0)
                }
              };
            }""")

            cycle_requests = [
                {"url": item.get("url"), "encoded_bytes": item.get("encoded_bytes", 0),
                 "response": item.get("response", {})}
                for item in requests.values()
                if item.get("cycle") == cycle_name and item.get("response")
            ]
            total_encoded = sum(item["encoded_bytes"] for item in cycle_requests)
            document_record = next(
                (item for item in cycle_requests if item.get("url", "").rstrip("/") == URL.rstrip("/")),
                None
            )
            payload_record = next(
                (item for item in cycle_requests if "ultima_publicacion.json" in item.get("url", "")),
                None
            )
            cycles.append({
                "cycle": cycle_name,
                "main_document": summarize_response(document_record),
                "payload": summarize_response(payload_record),
                "network_response_bytes_cdp": total_encoded,
                "completed_response_count": len(cycle_requests),
                "timings": timings
            })

        print("IR_PAGES_LIVE_MEASUREMENT " + json.dumps({
            "measured_at_utc": datetime.now(timezone.utc).isoformat(),
            "url": URL,
            "browser": "Chromium via GitHub Actions",
            "method": "CDP encodedDataLength + Navigation/Resource Timing",
            "cycles": cycles
        }, ensure_ascii=False, separators=(",", ":")))
        context.close()
        browser.close()

if __name__ == "__main__":
    main()
