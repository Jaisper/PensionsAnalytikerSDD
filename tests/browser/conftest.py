"""Browsertests af den byggede side (feature 005). Kræver `scripts/byg_side.py` og Playwright.

Køres med `uv run pytest -m browser`. Uden _site/ eller browser springes de over.
"""
import functools
import http.server
import threading
from pathlib import Path

import pytest

SITE = Path(__file__).resolve().parents[2] / "_site"
AXE_URL = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.9.1/axe.min.js"
AXE_STI = "/__test__/axe.min.js"


@functools.cache
def _axe() -> bytes:
    import urllib.request
    return urllib.request.urlopen(AXE_URL, timeout=60).read()


def indlaes_axe(page):
    """axe-core i siden fra testserverens egen adresse. Sidens CSP blokerer scripts fra andre domæner (M5)."""
    page.add_script_tag(url=AXE_STI)


@pytest.fixture(scope="session")
def base_url():
    if not (SITE / "index.html").exists():
        pytest.skip("Byg siden først: uv run python scripts/byg_side.py")
    class Stille(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            # Kun i testserveren: axe-core fra sidens egen adresse, så sidens CSP (M5) tillader den. Den
            # kommer aldrig i den byggede side.
            if self.path == AXE_STI:
                data = _axe()
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            super().do_GET()

    handler = functools.partial(Stille, directory=str(SITE))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome")  # lokalt: installeret Chrome
        except Exception:
            try:
                b = p.chromium.launch()  # CI: playwright install chromium
            except Exception as e:
                pytest.skip(f"Ingen browser: {e}")
        yield b
        b.close()


@pytest.fixture
def side(browser, base_url):
    """Siden indlæst med motoren klar. Alle requests (også fra workeren) logges i side.requests."""
    ctx = browser.new_context(locale="da-DK")
    page = ctx.new_page()
    page.requests = []
    page.fejl = []
    ctx.on("request", lambda r: page.requests.append((r.method, r.url, r.post_data_buffer)))
    page.on("pageerror", lambda e: page.fejl.append(str(e)))
    page.goto(base_url)
    page.evaluate("motorKlar")
    # Testene før 035 er skrevet til egne antagelser (afkast- og inflationsskyderne). Branchestandarden,
    # som siden altid starter med (035b), testes for sig (test_branchestandard.py).
    vaelg_grundlag(page, "egne")
    yield page
    ctx.close()


def vaelg_grundlag(page, grundlag):
    """Som borgeren i guidens trin 5 (036): "Jeg vil bruge mine egne forventninger"."""
    page.evaluate("g => { const b = document.querySelector('#egne-valg'); b.checked = g === 'egne';"
                  " b.dispatchEvent(new Event('change')); }", grundlag)


@pytest.fixture
def ny_side(browser, base_url):
    """En tom side, som testen selv indlæser (fx med forsinket eller blokeret motor)."""
    ctx = browser.new_context(locale="da-DK")
    page = ctx.new_page()
    page.fejl = []
    page.on("pageerror", lambda e: page.fejl.append(str(e)))
    page.base_url = base_url
    yield page
    ctx.close()


def koer_guide(page, pdf_sti=None, stop=None):
    """Guiden som en borger: evt. upload af rapporten, kommune, ordninger og resultat."""
    if pdf_sti is not None:
        page.set_input_files("#pdf-fil", str(pdf_sti))
        page.wait_for_selector("#pdf-status p")
    page.fill("#kommune", "Aarhus")
    page.click("#naeste")
    for felt in page.query_selector_all(".ordning input[id$='-saldo']"):
        if not felt.input_value():
            felt.fill("0")
    for felt in page.query_selector_all(".ordning input[id$='-udbetaling_start_alder']"):
        if not felt.input_value():
            felt.fill("70")
    page.click("#naeste")                       # trin 4: opsparing (013)
    page.click("#naeste")                       # trin 6: boliger (014a)
    page.click("#naeste")                       # trin 5: forventninger
    if stop:
        page.fill("#stop-alder", stop)          # står ved planens slutning (2026-12-01)
    page.click("#naeste")
    page.wait_for_selector("#resultat:not([hidden])")


@pytest.fixture
def bedste_plan(side, tmp_path):
    """Resultatsiden for den syntetiske rapport med den bedste plan, som siden selv har fundet (007b)."""
    from tests.app.pensionsinfo_syntetisk import RAPPORT_PDF

    pdf = tmp_path / "rapport.pdf"
    pdf.write_bytes(RAPPORT_PDF)
    koer_guide(side, pdf)
    vent_paa_planen(side)
    return side


@pytest.fixture
def resultat(bedste_plan):
    """Resultatsiden for den syntetiske rapport med borgerens egen plan (som før 007b)."""
    side = bedste_plan
    if side.evaluate("tilstand.planer !== null"):
        side.get_by_role("button", name="Brug min egen plan").click()
        side.wait_for_function("() => tilstand.v.hovedtal.maaned === tilstand.planer.egenMaaned"
                               " && document.querySelector('#hovedtal-plan button')?.textContent === 'Brug den bedste plan'")
    return side


def vent_paa_planen(page, timeout=60000):
    """Feature 007b: den bedste plan findes og vises automatisk efter første resultat."""
    page.wait_for_selector("body[data-plan=klar]", timeout=timeout)
