"""U08 T807: siden /ung/ i browseren. Samme tal som CPython (Pyodide = CPython), under 100 ms pr. beregning,
axe uden fejl, ingen vandret rulning ved 360 px, og intet forlader browseren."""
import json
from urllib.parse import urlparse

import pytest

from pensionsoverblik import app
from tests.browser.conftest import indlaes_axe

pytestmark = pytest.mark.browser

KLAR = "() => document.body.dataset.ung === 'klar'"


@pytest.fixture
def ung(ny_side):
    s = ny_side
    s.requests = []
    s.on("request", lambda r: s.requests.append(r.url))
    s.goto(s.base_url + "ung/")
    s.evaluate("motorKlar")
    s.fill("#beloeb", "500")
    s.select_option("#foedt-maaned", "03")
    s.select_option("#foedt-aar", "2001")
    s.wait_for_function(KLAR, timeout=10000)
    return s


def idag(side):
    return side.evaluate("idag()")


def test_samme_tal_som_cpython(ung):
    svar = {"foedt": "2001-03", "maaned_beloeb": "500", "horisont": {"type": "pension"}, "scenarie": "gaeldende",
            "bankrente_pct": "1"}
    browser = ung.evaluate("s => kald('ung', s, idag())", json.dumps(svar))
    assert browser == json.loads(json.dumps(app.ung(json.dumps(svar), idag(ung))))
    d = browser["data"]
    assert ung.text_content("#ung-hovedtal") == \
        f"Som 74½-årig har du ca. {d['forloeb']['forventet']['samlet'][-1]:,} kr.".replace(",", ".")
    assert len(ung.query_selector_all("#ung-saetninger li")) == 5
    assert len(ung.query_selector_all("#ung-aktivklasser tbody tr")) == 4
    assert ung.fejl == []


def test_under_100_ms(ung):
    ms = ung.evaluate("""async () => {
      const s = JSON.stringify({foedt: '2001-03', maaned_beloeb: '750', horisont: {type: 'pension'}});
      await kald('ung', s, idag());
      const t = performance.now();
      for (let i = 0; i < 5; i++) await kald('ung', s, idag());
      return (performance.now() - t) / 5;
    }""")
    assert ms < 100


def test_valgene_regner_forfra(ung):
    foer = ung.text_content("#ung-hovedtal")
    ung.select_option("#horisont", "aar10")
    ung.wait_for_function("f => document.querySelector('#ung-hovedtal').textContent !== f && "
                          "document.body.dataset.ung === 'klar'", arg=foer)
    assert "Som 35-årig" in ung.text_content("#ung-hovedtal")
    ung.check("input[name=niveau][value=hoej]")
    assert "højt afkast" in ung.text_content("#ung-undertekst")


def test_fejl_ved_feltet_og_henvisning(ung):
    ung.select_option("#horisont", "alder")
    ung.fill("#horisont-alder", "90")
    ung.wait_for_function("() => document.body.dataset.ung === 'fejl'")
    assert ung.get_attribute("#horisont-alder", "aria-invalid") == "true"
    ung.select_option("#horisont", "pension")
    ung.wait_for_function(KLAR)
    ung.select_option("#foedt-maaned", "01")
    ung.select_option("#foedt-aar", "1985")
    ung.wait_for_function("() => !document.querySelector('#ung-henvis').hidden")
    assert ung.is_hidden("#ung-resultat")


def test_forklaringer_paa_tre_niveauer(ung):
    ung.wait_for_selector("#ung-forklaringer details")
    assert len(ung.query_selector_all("#ung-forklaringer > details")) == 3


def test_intet_forlader_browseren(ung):
    vaert = urlparse(ung.base_url).netloc
    assert {urlparse(u).netloc for u in ung.requests} == {vaert}


def test_axe_og_360(ung):
    ung.click("#ung-resultat details summary")
    indlaes_axe(ung)
    fejl = ung.evaluate("async () => (await axe.run(document, {runOnly: "
                        "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []
    ung.set_viewport_size({"width": 360, "height": 800})
    ung.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)


def test_link_fra_forsiden(ny_side):
    ny_side.goto(ny_side.base_url)
    assert ny_side.get_attribute("#ung-link", "href") == "ung/"
