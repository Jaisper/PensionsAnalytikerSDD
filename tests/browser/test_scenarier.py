"""043a T4308: scenarier i browseren. Gem A, "Hvad hvis", forskellen, højst tre, fjern, behov, gem lokalt, axe og
360 px. Tallene er de samme som i CPython (Pyodide = CPython). Syntetisk rapport (conftest.bedste_plan)."""
import json
import math

import pytest

from pensionsoverblik import app
from tests.browser.conftest import indlaes_axe

pytestmark = pytest.mark.browser

A_KLAR = "() => tilstand.scenarier.length >= 1 && tilstand.scenarier[0].tal"


def gem(side, antal):
    side.click("#gem-scenarie")
    side.wait_for_function(f"() => tilstand.scenarier.length === {antal} && tilstand.scenarier.every(s => s.tal || s.fejl)")


def hvad_hvis(side, id_):
    foer = side.evaluate("JSON.stringify(tilstand.vDig.noegletal)")
    side.wait_for_selector(f"#hvad-hvis-{id_}:not([disabled])")
    side.click(f"#hvad-hvis-{id_}")
    side.wait_for_function("f => JSON.stringify(tilstand.vDig.noegletal) !== f", arg=foer, timeout=60000)


@pytest.fixture
def med_a(bedste_plan):
    gem(bedste_plan, 1)
    return bedste_plan


def test_gem_som_scenarie_giver_kort_og_linje(med_a):
    s = med_a
    assert s.is_visible("#scenarier-panel")
    assert s.locator("#scenarie-kort .scenarie[data-bogstav=A]").count() == 1
    assert s.evaluate("tilstand.graf.data.datasets.filter(d => d.$spoegelse === 'A').length") == 1
    s.wait_for_function("() => tilstand.graf.$spoegelseEtiketter?.length === 1")
    s.wait_for_selector("#scenarie-forskel:not([hidden])")
    assert s.text_content("#scenarie-forskel") == "Samme faste beløb som A."
    assert "1 af 3 gemt" in s.text_content("#scenarie-antal")
    assert s.fejl == []


def test_samme_tal_som_cpython(med_a):
    svar, idag = med_a.evaluate("JSON.stringify(tilstand.scenarier[0].svar)"), med_a.evaluate("idag()")
    browser = med_a.evaluate("tilstand.scenarier[0].tal")
    cpython = json.loads(json.dumps(app.scenarie_tal(svar, idag, "forventet")["data"]))
    assert forskelle(browser, cpython) == []


def forskelle(a, b, sti=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [f for k in a.keys() | b.keys() for f in forskelle(a.get(k), b.get(k), f"{sti}.{k}")]
    if isinstance(a, float) and isinstance(b, float):  # sidste bit kan afvige (platformens libm)
        return [] if math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-6) else [(sti, a, b)]
    return [] if a == b else [(sti, a, b)]


def test_hvad_hvis_viser_forskellen_til_a(med_a):
    s = med_a
    hvad_hvis(s, "udskyd_folkepension")
    s.wait_for_function("() => !document.querySelector('#scenarie-forskel').textContent.startsWith('Samme')")
    a, nu = s.evaluate("JSON.stringify(tilstand.scenarier[0].tal.dig)"), s.evaluate("JSON.stringify(tilstand.vDig.noegletal.dig)")
    f = app.sammenlign(a, nu)["data"]["fast_maaned"]
    tekst = s.text_content("#scenarie-forskel")
    assert f"{abs(round(f / 100) * 100):,.0f}".replace(",", ".") in tekst and "mod A" in tekst
    s.wait_for_selector("#scenarie-aendringer:not([hidden])")
    opsat = s.evaluate("tilstand.scenarier[0].svar.antagelser.folkepension_opsaettelse_aar || 0")
    assert f"Udskudt folkepension: {opsat} år → {opsat + 1} år" in s.text_content("#scenarie-aendringer-liste")
    assert s.evaluate("tilstand.scenarier.length") == 1  # A var gemt i forvejen
    assert s.locator("#side-om-side tbody tr").count() == 6
    assert s.locator("#side-om-side thead th").count() == 3  # nøgletal, A og nu


def test_hoejst_tre_og_fjern(med_a):
    s = med_a
    hvad_hvis(s, "udskyd_folkepension")
    gem(s, 2)
    hvad_hvis(s, "udskyd_folkepension")  # B er planen før og er gemt i forvejen
    assert s.evaluate("tilstand.scenarier.length") == 2
    gem(s, 3)
    s.click("#gem-scenarie")
    s.wait_for_function("() => document.querySelector('#scenarie-besked').textContent.includes('Fjern ét først')")
    assert s.locator("#scenarie-kort .scenarie--ledig").count() == 0
    s.get_by_role("button", name="Fjern B", exact=False).click()
    s.wait_for_function("() => tilstand.scenarier.length === 2")
    assert s.evaluate("tilstand.scenarier.map(x => x.bogstav)") == ["A", "B"]
    assert s.locator("#scenarie-kort .scenarie--ledig").count() == 1


def test_lavt_afkast_bliver_et_scenarie(med_a):
    s = med_a
    s.wait_for_selector("#hvad-hvis-lavt_afkast:not([disabled])")
    s.click("#hvad-hvis-lavt_afkast")
    s.wait_for_function("() => tilstand.scenarier.length === 2 && tilstand.scenarier[1].tal")
    b = s.evaluate("tilstand.scenarier[1]")
    a = s.evaluate("tilstand.scenarier[0]")
    assert b["navn"] == "Lavt afkast"
    # Som pensionsselskaberne: det lave forløb. Med egne forventninger: afkastet 1 procentpoint lavere.
    assert b["udfald"] == ("lav" if a["tal"]["grundlag"] == "branchestandard" else "forventet")
    assert b["tal"]["dig"]["fast_maaned"] == pytest.approx(a["tal"]["dig"]["lav_maaned"])


def test_behov(bedste_plan):
    s = bedste_plan
    s.fill("#behov", "1.000.000")
    s.wait_for_function("() => document.querySelector('#behov-svar').textContent.includes('mangler')")
    assert "fra" in s.text_content("#behov-svar")
    s.fill("#behov", "1.000")
    s.wait_for_function("() => document.querySelector('#behov-svar').textContent.includes('nok i alle år')")
    s.fill("#behov", "")
    s.wait_for_function("() => document.querySelector('#behov-svar').textContent === ''")


def test_gemmes_i_den_krypterede_fil(med_a):
    d = med_a.evaluate("gemData()")
    assert [x["bogstav"] for x in d["scenarier"]] == ["A"] and "tal" not in d["scenarier"][0]
    assert d["scenarier"][0]["svar"] == med_a.evaluate("tilstand.scenarier[0].svar")


def test_axe_og_360(med_a):
    s = med_a
    hvad_hvis(s, "udskyd_folkepension")
    s.wait_for_selector("#scenarie-aendringer:not([hidden])")
    indlaes_axe(s)
    for omraade in ("#scenarie-hero", "#hvad-hvis", "#scenarier-panel"):
        fejl = s.evaluate("async o => (await axe.run(o, {runOnly: ['wcag2a','wcag2aa','wcag21aa','wcag22aa']}))"
                          ".violations.map(v => v.id)", omraade)
        assert fejl == [], omraade
    s.set_viewport_size({"width": 360, "height": 800})
    s.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)
