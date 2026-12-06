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
    assert "Trinnet er valgfrit" in side.inner_text('.trin[data-trin="6"]')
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
    side.get_by_role("button", name="Fjern villa/parcelhus 1").click()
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
    assert "boligskat" in tekst and "Tilbage efter boligudgifter" in tekst
    uden = dict(svar, boliger=[])
    assert h["maaned"] == app.beregn(json.dumps(uden), IDAG)["data"]["hovedtal"]["maaned"]
    # Eget panel "Dine boliger", foldet ind som "Dine oplysninger"; det åbnes med knappen
    assert side.locator("#boliger-panel").is_visible() and side.locator("#bolig-panel-indhold").is_hidden()
    side.click("#bolig-panel-knap")
    assert side.locator("#boliger-panel .bolig-kort").count() == 1
    assert "Friværdi" in side.inner_text("#boliger-panel")
    assert side.locator("#bolig-advarsler li").count() == 2
    # Egen sektion med egne diagrammer; pensionens tidslinje har ingen boligrække (produktejer 2026-12-02)
    assert side.locator('.tl-raekke[data-type="bolig"]').count() == 0
    assert side.evaluate("tilstand.boligudgiftGraf.data.datasets.length") >= 1
    assert side.evaluate("tilstand.boligformueGraf.data.datasets[0].label") == "Friværdi"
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


def test_laan_i_boligen_og_fuld_opdeling(side):
    """014b: "Tilføj lån" i boligkortet; resultatet viser ejendomsværdiskat, grundskyld, rente og bidrag og afdrag."""
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    side.click(f"#{bid}-tilfoej-laan")
    lid = side.evaluate("tilstand.boliger[0].laan[0].id")
    assert side.evaluate("document.activeElement.id") == f"{bid}-{lid}-restgaeld"
    side.click("#naeste")                       # mangler rente og løbetid: fejl ved feltet
    side.wait_for_selector(f'[data-felt~="boliger[{bid}].laan[{lid}].restgaeld"] .felt__fejl')
    side.fill(f"#{bid}-{lid}-restgaeld", "1.500.000")
    side.fill(f"#{bid}-{lid}-rente_pct", "4")
    side.fill(f"#{bid}-{lid}-bidrag_pct", "0,6")
    side.fill(f"#{bid}-{lid}-restloebetid_aar", "25")
    til_resultat_fra_bolig(side)
    side.click("#bolig-panel-knap")
    assert side.evaluate("tilstand.aktuelleSvar.boliger[0].laan[0].rente_pct") == 4
    kort = side.inner_text("#boliger-panel .bolig-kort")
    for tekst in ("Ejendomsværdiskat", "Grundskyld", "Rente og bidrag", "Afdrag", "Boligudgift i alt", "Restgæld"):
        assert tekst in kort
    assert "boligskat og ydelse på lån" in side.inner_text("#hovedtal-bolig")
    side.click("#boliger-panel summary")
    assert side.locator("#boliger-panel tbody tr").count() > 10
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]
    assert side.fejl == []


def test_axe_med_laan(side):
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    side.click(f"#{bid}-tilfoej-laan")
    indlaes_axe(side)
    fejl = side.evaluate("async () => (await axe.run(document, {runOnly: "
                         "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)


def test_variabel_rente_viser_rentestigningen_i_boligpanelet(side):
    """014b T112: +2 procentpoint på variabel rente fra næste år står i "Dine boliger"; hovedtallet er uændret."""
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    side.click(f"#{bid}-tilfoej-laan")
    lid = side.evaluate("tilstand.boliger[0].laan[0].id")
    side.select_option(f"#{bid}-{lid}-type", "variabel")
    side.fill(f"#{bid}-{lid}-restgaeld", "1.500.000")
    side.fill(f"#{bid}-{lid}-rente_pct", "3")
    side.fill(f"#{bid}-{lid}-restloebetid_aar", "25")
    til_resultat_fra_bolig(side)
    side.click("#bolig-panel-knap")
    side.wait_for_selector("#bolig-rentestress:not([hidden])", timeout=60000)
    tekst = side.inner_text("#bolig-rentestress")
    assert "stiger 2 procentpoint fra næste år" in tekst and "tilbage efter boligudgifter" in tekst
    d = side.evaluate("tilstand.rentestress.dig")
    assert d["efter"]["maaned"] > d["foer"]["maaned"]
    assert side.evaluate("tilstand.v.hovedtal.bolig") == d["foer"]
    assert side.fejl == []


def test_historisk_prisudvikling_i_boligpanelet(side):
    """014e T209: valget i "Dine boliger", båndet for friværdien, den lille prisgraf med tekst og kilde,
    hovedtallet uændret, Pyodide = CPython, axe og 360 px."""
    til_boligtrinnet(side)
    tilfoej_hus(side)
    til_resultat_fra_bolig(side)
    side.click("#bolig-panel-knap")
    assert side.locator("#boligpris-vindue-felt").is_hidden()
    assert side.locator("[data-prisgraf]").count() == 0
    foer = side.evaluate("tilstand.v.hovedtal.maaned")
    side.select_option("#boligpris", "historisk")
    side.wait_for_selector("[data-prisgraf]", timeout=60000)
    assert side.locator("#boligpris-vindue-felt").is_visible()
    assert side.evaluate("tilstand.aktuelleSvar.antagelser.boligpris") == "historisk"
    assert side.evaluate("tilstand.v.hovedtal.maaned") == foer
    tekst = side.inner_text("[data-prisgraf] figcaption")
    assert "Boligpriserne i" in tekst and "Kilde: Danmarks Statistik, EJ56" in tekst
    assert side.locator(".bolig-kort dt", has_text="lavt og højt bud").count() == 1
    labels = side.evaluate("tilstand.boligformueGraf.data.datasets.map((d) => d.label)")
    assert {"Friværdi, lavt bud", "Friværdi, højt bud"} <= set(labels)

    side.select_option("#boligpris-vindue", "10")
    side.wait_for_function("() => tilstand.v.boliger.liste[0].prisudvikling?.til - tilstand.v.boliger.liste[0].prisudvikling?.fra === 10",
                           timeout=60000)
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]
    for felt in ("vaerdi", "vaerdi_lav", "vaerdi_hoej", "frivaerdi_lav", "frivaerdi_hoej", "skat_maaned"):
        assert b["data"]["boliger"]["liste"][0][felt] == pytest.approx(c["data"]["boliger"]["liste"][0][felt])
    pb, pc = b["data"]["boliger"]["liste"][0]["prisudvikling"], c["data"]["boliger"]["liste"][0]["prisudvikling"]
    tal = ("sigma", "forventet")     # stdev kan afvige i sidste decimal mellem Pyodide og CPython
    assert {k: v for k, v in pb.items() if k not in tal} == {k: v for k, v in pc.items() if k not in tal}
    assert (pb["sigma"], pb["forventet"]) == pytest.approx((pc["sigma"], pc["forventet"]))

    indlaes_axe(side)
    fejl = side.evaluate("async () => (await axe.run(document, {runOnly: "
                         "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)

    side.select_option("#boligpris", "inflation")
    side.wait_for_function("() => !document.querySelector('[data-prisgraf]')", timeout=60000)
    assert "boligpris" not in side.evaluate("tilstand.aktuelleSvar.antagelser")
    assert side.fejl == []


def test_boliger_i_udlandet(side):
    """014g T309: land i "Tilføj bolig", felterne pr. land, titel "Land · Type", lån i valuta, kurs og posterne
    i resultatet, Pyodide = CPython, axe og 360 px."""
    til_boligtrinnet(side)
    side.select_option("#ny-bolig-type", "sommerhus")
    side.select_option("#ny-bolig-land", "SE")
    side.click("#tilfoej-bolig")
    se = side.evaluate("tilstand.boliger.at(-1).id")
    assert side.inner_text(f"#{se}-titel") == "Sverige · Sommerhus/fritidshus"
    assert side.locator(f"#{se}-grundvaerdi").count() == 0 and side.locator(f"#{se}-kommune").count() == 0
    side.fill(f"#{se}-ejendomsvaerdi", "1.500.000")
    side.fill(f"#{se}-taxeringsvaerdi", "1.000.000")
    side.fill(f"#{se}-vaerdi", "2.500.000")
    side.click(f"#{se}-tilfoej-laan")
    assert "(SEK)" in side.inner_text(f"label[for='{se}-l1-restgaeld']")
    side.fill(f"#{se}-l1-restgaeld", "500.000")
    side.fill(f"#{se}-l1-rente_pct", "3")
    side.fill(f"#{se}-l1-restloebetid_aar", "20")

    side.select_option("#ny-bolig-type", "sommerhus")
    side.select_option("#ny-bolig-land", "andet")
    side.click("#tilfoej-bolig")
    es = side.evaluate("tilstand.boliger.at(-1).id")
    side.select_option(f"#{es}-valuta", "EUR")
    assert "(EUR, valgfrit)" in side.inner_text(f"label[for='{es}-lokal_skat_aar']")
    side.fill(f"#{es}-ejendomsvaerdi", "1.000.000")
    side.fill(f"#{es}-lokal_skat_aar", "1.000")
    side.fill(f"#{es}-navn", "Huset i Spanien")
    assert side.inner_text(f"#{es}-titel") == "Huset i Spanien"

    indlaes_axe(side)
    fejl = side.evaluate("async () => (await axe.run(document, {runOnly: "
                         "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []

    til_resultat_fra_bolig(side)
    side.click("#bolig-panel-knap")
    assert side.locator("[data-kurs='SEK']").count() == 1 and side.locator("[data-kurs='EUR']").count() == 1
    assert "Danmarks Nationalbank" in side.inner_text("[data-kurs='SEK']")
    assert side.locator(".bolig-kort dt").get_by_text("Skat i udlandet", exact=True).count() == 2
    assert side.locator(".bolig-kort dt", has_text="Fradrag for skat i udlandet").count() == 2
    assert side.locator("#bolig-advarsler li", has_text="Grundlaget for en bolig i udlandet").count() == 2

    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]
    for x, y in zip(b["data"]["boliger"]["liste"], c["data"]["boliger"]["liste"]):
        for felt in ("skat_maaned", "ydelse_maaned", "frivaerdi", "restgaeld"):
            assert x[felt] == pytest.approx(y[felt])
    assert b["data"]["boliger"]["valuta"] == c["data"]["boliger"]["valuta"]

    indlaes_axe(side)
    fejl = side.evaluate("async () => (await axe.run(document, {runOnly: "
                         "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")
    assert fejl == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)
    assert side.fejl == []
