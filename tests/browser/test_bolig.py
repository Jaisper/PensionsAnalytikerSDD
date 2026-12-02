"""014a T013–T014: boligerne på deres egen side i guiden og i resultatet (FR-010, FR-014, SC-007)."""
import json
import time

import pytest

from pensionsoverblik import app
from tests.browser.conftest import indlaes_axe
from tests.browser.test_opsparing import IDAG, til_opsparingstrinnet

pytestmark = pytest.mark.browser


def til_boligtrinnet(side, civilstand="enlig"):
    til_opsparingstrinnet(side, civilstand)
    side.click("#naeste")
    assert side.locator('.trin[data-trin="6"]').is_visible()


def tilfoej_hus(side, vaerdi="3.000.000", grund="1.000.000"):
    side.select_option("#ny-bolig-type", "parcelhus")
    side.click("#tilfoej-bolig")
    bid = side.evaluate("tilstand.boliger.at(-1).id")
    assert side.evaluate("document.activeElement.id") == f"{bid}-ejendomsvaerdi"
    side.fill(f"#{bid}-ejendomsvaerdi", vaerdi)
    side.fill(f"#{bid}-grundvaerdi", grund)
    return bid


def til_resultat_fra_bolig(side):
    side.click("#naeste")                       # trin 5: forventninger
    side.click("#naeste")
    side.wait_for_selector("#resultat:not([hidden])")


def test_boligen_har_sin_egen_side_efter_opsparingen(side):
    til_boligtrinnet(side)
    trin = side.locator(".fremdrift li:not([hidden])").all_inner_texts()
    assert [t.split(maxsplit=1)[1] for t in trin] == ["Om dig", "Dine ordninger", "Opsparing", "Bolig", "Forventninger"]
    assert side.locator('.fremdrift li[data-trin="6"]').get_attribute("aria-current") == "step"
    side.click("#tilbage")
    assert side.locator('.trin[data-trin="4"]').is_visible()


def test_siden_kan_springes_over(side):
    til_boligtrinnet(side)
    til_resultat_fra_bolig(side)
    assert side.evaluate("tilstand.aktuelleSvar.boliger") == []
    assert side.locator("#hovedtal-bolig").is_hidden() and side.locator("#boliger-panel").is_hidden()
    assert side.locator('.tl-raekke[data-type="bolig"]').count() == 0


def test_ejendomsvaerdien_skal_staa(side):
    til_boligtrinnet(side)
    side.click("#tilfoej-bolig")
    bid = side.evaluate("tilstand.boliger[0].id")
    side.click("#naeste")
    side.wait_for_selector(f'[data-felt~="boliger[{bid}].ejendomsvaerdi"] .felt__fejl')
    assert side.get_attribute(f"#{bid}-ejendomsvaerdi", "aria-invalid") == "true"


def test_fjern_flytter_fokus_til_tilfoej(side):
    til_boligtrinnet(side)
    tilfoej_hus(side)
    side.get_by_role("button", name="Fjern parcelhus 1").click()
    assert side.evaluate("tilstand.boliger.length") == 0
    assert side.evaluate("document.activeElement.id") == "ny-bolig-type"


def test_resultatet_viser_boligskatten_uden_at_aendre_hovedtallet(side):
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    til_resultat_fra_bolig(side)
    svar = side.evaluate("tilstand.aktuelleSvar")
    assert svar["boliger"][0]["ejendomsvaerdi"] == 3000000 and svar["boliger"][0]["skatterabat"] is None
    h = side.evaluate("tilstand.v.hovedtal")
    assert side.locator("#hovedtal-bolig").is_visible()
    tekst = side.inner_text("#hovedtal-bolig")
    assert "boligskat" in tekst and "Tilbage efter boligskat" in tekst
    uden = dict(svar, boliger=[])
    assert h["maaned"] == app.beregn(json.dumps(uden), IDAG)["data"]["hovedtal"]["maaned"]
    # Panelet under grafen og advarslerne om rabat og indefrysning
    assert side.locator("#boliger-panel .bolig-kort").count() == 1
    assert "Friværdi" in side.inner_text("#boliger-panel")
    assert side.locator("#bolig-advarsler > *").count() == 2
    # Tidslinjen: én række, kun visning
    raekke = side.locator(f'.tl-raekke[data-id="bolig-{bid}"]')
    assert raekke.count() == 1 and "boligskat" in raekke.inner_text()
    assert raekke.locator('[role="slider"]').count() == 0
    assert side.fejl == []


def test_samme_som_cpython_og_hurtigt_med_tre_boliger(side):
    til_boligtrinnet(side)
    tilfoej_hus(side)
    for _ in range(2):
        side.select_option("#ny-bolig-type", "sommerhus")
        side.click("#tilfoej-bolig")
        bid = side.evaluate("tilstand.boliger.at(-1).id")
        assert side.evaluate(f"tilstand.boliger.find((b) => b.id === '{bid}').anvendelse") == "fritid"
        side.fill(f"#{bid}-ejendomsvaerdi", "1.500.000")
    til_resultat_fra_bolig(side)
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    start = time.perf_counter()
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    assert time.perf_counter() - start < 2.0
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]
    assert len(b["data"]["boliger"]["liste"]) == 3
    for x, y in zip(b["data"]["boliger"]["liste"], c["data"]["boliger"]["liste"]):
        assert x["skat_maaned"] == pytest.approx(y["skat_maaned"])


def test_par_deler_boligen(side, tmp_path):
    from tests.app.pensionsinfo_syntetisk import RAPPORT_PDF
    pdf = tmp_path / "rapport.pdf"
    pdf.write_bytes(RAPPORT_PDF)
    side.set_input_files("#pdf-fil", str(pdf))
    side.wait_for_selector("#pdf-status p")
    side.fill("#kommune", "Aarhus")
    side.check("input[name=civilstand][value=gift]")
    side.check("input[name=partnerdata][value=fuld]")
    side.click("#naeste")
    for felt in side.query_selector_all("#ordninger input[id$='-udbetaling_start_alder']"):
        if not felt.input_value():
            felt.fill("70")
    side.click("#naeste")
    side.fill("#p-foedselsdato", "1965-02-01")
    side.click("#naeste")                       # opsparing
    side.click("#naeste")                       # boliger
    assert side.inner_text('.fremdrift li[data-trin="6"] span') == "5"
    bid = tilfoej_hus(side)
    assert side.input_value(f"#{bid}-ejerandel_pct") == "50" and side.input_value(f"#{bid}-ejerandel_partner_pct") == "50"
    side.fill(f"#{bid}-ejerandel_partner_pct", "60")
    side.click("#naeste")
    side.click("#naeste")
    side.wait_for_selector(f'[data-felt~="boliger[{bid}].ejerandel_pct"] .felt__fejl')


def test_gem_og_aabn_med_boliger(side):
    til_boligtrinnet(side)
    tilfoej_hus(side)
    data = side.evaluate("gemData()")
    assert data["boliger"][0]["ejendomsvaerdi"] == "3.000.000"


def test_axe_og_360_paa_boligsiden(side):
    til_boligtrinnet(side)
    tilfoej_hus(side)
    indlaes_axe(side)
    fejl = side.evaluate("async () => (await axe.run(document, {runOnly: "
                         "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)
