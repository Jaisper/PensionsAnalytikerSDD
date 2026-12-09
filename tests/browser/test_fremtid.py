"""U01 T109: siden /ung/fremtid/ i browseren. Samme tal som CPython (Pyodide = CPython), første svar under 1 s
(SC-104), axe uden fejl, ingen vandret rulning ved 360 px, og intet forlader browseren."""
import json
from urllib.parse import urlparse

import pytest

from pensionsoverblik import app
from tests.browser.conftest import indlaes_axe

pytestmark = pytest.mark.browser

KLAR = "() => document.body.dataset.fremtid === 'klar'"


@pytest.fixture
def fremtid(ny_side):
    s = ny_side
    s.requests = []
    s.on("request", lambda r: s.requests.append(r.url))
    s.goto(s.base_url + "ung/fremtid/")
    s.evaluate("motorKlar")
    s.wait_for_function("() => document.querySelectorAll('#fag-liste option').length > 30")
    s.select_option("#foedt-maaned", "01")
    s.select_option("#foedt-aar", "2001")
    s.fill("#fag", "Sygeplejerske")
    s.dispatch_event("#fag", "change")
    s.wait_for_function(KLAR, timeout=10000)
    return s


def test_samme_tal_som_cpython(fremtid):
    svar = {"foedt": "2001-01", "fag": "sygeplejerske", "startloen": "", "loen_40": "", "har_pension": True,
            "pension_pct": "", "arbejder_allerede": False, "scenarie": "gaeldende"}
    idag = fremtid.evaluate("idag()")
    browser = fremtid.evaluate("s => kald('din_fremtid', s, idag())", json.dumps(svar))
    assert browser == json.loads(json.dumps(app.din_fremtid(json.dumps(svar), idag)))
    d = browser["data"]
    assert fremtid.text_content("#fremtid-hovedtal") == \
        f"Du får ca. {d['pension']['forventet']['netto']:,} kr. om måneden efter skat som 75-årig".replace(",", ".")
    assert fremtid.input_value("#pension-pct") == "14,1"
    assert fremtid.fejl == []


def test_foerste_svar_under_1_s(fremtid):
    ms = fremtid.evaluate("""async () => {
      const s = JSON.stringify({foedt: '2001-01', fag: 'laege'});
      await kald('din_fremtid', s, idag());
      const t = performance.now();
      for (let i = 0; i < 3; i++) await kald('din_fremtid', s, idag());
      return (performance.now() - t) / 3;
    }""")
    assert ms < 1000


def test_rettelse_er_din_egen_og_regner_forfra(fremtid):
    foer = fremtid.text_content("#fremtid-hovedtal")
    fremtid.fill("#pension-pct", "20")
    fremtid.wait_for_function("f => document.querySelector('#fremtid-hovedtal').textContent !== f && "
                              "document.body.dataset.fremtid === 'klar'", arg=foer)
    assert fremtid.text_content("#pension-pct-hjaelp") == "Dit eget tal."
    fremtid.select_option("#har-pension", "nej")
    fremtid.wait_for_function("() => document.querySelector('#fremtid-opdeling').textContent"
                              ".includes('Pension fra arbejdsgiveren: 0 kr.')")
    assert fremtid.is_disabled("#pension-pct")


def test_fejl_ved_feltet_og_henvisning(fremtid):
    fremtid.fill("#startloen", "500")
    fremtid.wait_for_function("() => document.body.dataset.fremtid === 'fejl'")
    assert fremtid.get_attribute("#startloen", "aria-invalid") == "true"
    fremtid.fill("#startloen", "")
    fremtid.wait_for_function(KLAR)
    fremtid.select_option("#foedt-aar", "1985")
    fremtid.wait_for_function("() => !document.querySelector('#fremtid-henvis').hidden")
    assert fremtid.is_hidden("#fremtid-resultat")


def test_forklaringer_og_forenklinger(fremtid):
    fremtid.wait_for_selector("#fremtid-forklaringer details")
    assert len(fremtid.query_selector_all("#fremtid-forklaringer > details")) == 3
    assert len(fremtid.query_selector_all("#fremtid-forenklinger li")) >= 6


def test_intet_forlader_browseren(fremtid):
    vaert = urlparse(fremtid.base_url).netloc
    assert {urlparse(u).netloc for u in fremtid.requests} == {vaert}


def test_axe_og_360(fremtid):
    fremtid.click("#fremtid-resultat details summary")
    indlaes_axe(fremtid)
    fejl = fremtid.evaluate("async () => (await axe.run(document, {runOnly: "
                            "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []
    fremtid.set_viewport_size({"width": 360, "height": 800})
    fremtid.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)


def test_links_mellem_siderne(ny_side):
    ny_side.goto(ny_side.base_url + "ung/")
    assert ny_side.get_attribute("#fremtid-link", "href") == "fremtid/"
