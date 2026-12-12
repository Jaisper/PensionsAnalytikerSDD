"""014a T013–T014: boligerne på deres egen side i guiden og i resultatet (FR-010, FR-014, SC-007)."""
import json
import time
from datetime import date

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
    assert side.locator(f"#{se}-laen option").count() == 21            # 014g T314: Riket og 20 län fra SCB
    side.select_option(f"#{se}-laen", "12")
    # research-014v R1004: indefrysning af den danske ejendomsværdiskat også i udlandet; ingen gamle lån eller pensionistlån
    side.fill(f"#{se}-indefrysning_aar", "2.000")
    assert side.locator(f"#{se}-indefrosset_gaeld").count() == 1
    assert side.locator(f"#{se}-indefrosset_gaeld_gammel").count() == 0 and side.locator(f"#{se}-pensionistlaan").count() == 0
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
    # 014g del 1: prisforløbet og "i dagens kroner" på kortet, fremtidige friværdier i hele tusinder
    assert side.locator("[data-prisforloeb='inflation']").count() == 2
    assert side.locator("[data-prisforloeb-aarsag]").count() == 0        # inflation er valgt: ingen årsag
    dt = side.locator(".bolig-kort dt", has_text="Friværdi som")
    assert all(t.endswith("i dagens kroner") for t in dt.all_inner_texts())
    assert side.locator(".bolig-kort p", has_text="i dagens kroner:").count() == 2
    for t in side.locator(".bolig-kort dt:has-text('Friværdi som') + dd").all_inner_texts()[1::2]:  # slutalderen
        assert t.replace(" ", " ").endswith(".000 kr."), t
    knap = side.locator("[data-prisforloeb] .info-knap").first
    knap.click()
    assert knap.get_attribute("aria-expanded") == "true"
    assert "som priserne i øvrigt" in side.locator("[data-prisforloeb] .kort__forklaring").first.inner_text()

    side.select_option("#boligpris", "historisk")        # ingen stille fallback for andre lande
    side.wait_for_selector("[data-prisforloeb-aarsag='land_uden_data']", timeout=60000)
    assert side.locator("[data-prisforloeb-aarsag='land_uden_data']").count() == 1     # kun det andet land
    assert "Danmark og Sverige" in side.inner_text("[data-prisforloeb-aarsag]")
    assert side.locator("[data-prisforloeb='historisk']", has_text="Historisk for Sydsverige").count() == 1
    assert "SCB" in side.inner_text("[data-prisgraf] figcaption")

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


def axe_fejl(side):
    indlaes_axe(side)
    return side.evaluate("async () => (await axe.run(document, {runOnly: "
                         "['wcag2a','wcag2aa','wcag21aa','wcag22aa']})).violations.map(v => v.id)")


def aaben_salg(side, bid):
    side.locator("#boliger > .ordning", has=side.locator(f"#{bid}-titel")) \
        .locator("summary", has_text="Salg (valgfrit)").click()


def test_salg_og_bagefter_koeb_i_guiden(side):
    """014c T408: afsnittet "Salg (valgfrit)"; "Bagefter: køb" opretter den nye bolig med købsår året efter og
    flytter fokus til købsprisen; "leje" viser huslejen. Pyodide = CPython."""
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    aaben_salg(side, bid)
    side.fill(f"#{bid}-salgsaar", "2035")
    assert side.is_checked(f"#{bid}-provenu_i_plan")
    side.select_option(f"#{bid}-efter", "leje")
    assert side.locator(f"#{bid}-husleje_maaned").is_visible()
    assert side.evaluate("document.activeElement.id") == f"{bid}-efter"
    side.select_option(f"#{bid}-efter", "koeb")
    assert side.locator(f"#{bid}-husleje_maaned").count() == 0
    ny = side.evaluate("tilstand.boliger.at(-1).id")
    assert ny != bid and side.evaluate("document.activeElement.id") == f"{ny}-koebspris"
    assert side.input_value(f"#{ny}-koebsaar") == "2036"
    assert side.locator(f"#{ny}-erhvervet_senest_1998").count() == 0   # en købt bolig har ikke 1998-nedslaget
    side.fill(f"#{ny}-koebspris", "2.000.000")
    side.fill(f"#{ny}-ejendomsvaerdi", "1.800.000")
    side.select_option(f"#{bid}-efter", "intet")
    side.select_option(f"#{bid}-efter", "koeb")                       # ingen ny bolig nummer to
    assert side.evaluate("tilstand.boliger.length") == 2
    assert axe_fejl(side) == []

    til_resultat_fra_bolig(side)
    s = side.evaluate("tilstand.aktuelleSvar.boliger")
    assert s[0]["salgsaar"] == 2035 and s[0]["provenu_i_plan"] is True and s[0]["husleje_maaned"] is None
    assert s[1]["koebsaar"] == 2036 and s[1]["koebspris"] == 2000000
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]
    for x, y in zip(b["data"]["boliger"]["liste"], c["data"]["boliger"]["liste"]):
        for felt in ("provenu", "koebt", "skat_maaned", "frivaerdi"):
            assert x[felt] == pytest.approx(y[felt])
    assert side.fejl == []


def test_salgsaaret_kan_traekkes_i_dine_boliger(side):
    """014c T409 (FR-015): bjælken i boligkortet går til salget; enden kan trækkes med musen og flyttes med
    tastatur og knapper. Der regnes forfra, fokus bliver, og Pyodide = CPython. axe og 360 px."""
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    til_resultat_fra_bolig(side)
    side.click("#bolig-panel-knap")
    greb = side.locator(f'[data-salg="{bid}"]')
    aar0 = side.evaluate("+idag().slice(0, 4)")
    maks = int(greb.get_attribute("aria-valuemax"))
    assert int(greb.get_attribute("aria-valuemin")) == aar0
    assert int(greb.get_attribute("aria-valuenow")) == maks
    assert greb.get_attribute("aria-valuetext").startswith("beholdes til og med")
    salg = f'.bolig-salg[data-bolig="{bid}"]'
    hoved = side.evaluate("tilstand.v.hovedtal")

    def vent(aar):
        side.wait_for_function("([s, a]) => document.querySelector(s)?.dataset.salgsaar === a", arg=[salg, str(aar)],
                               timeout=10000)

    greb.focus()
    side.keyboard.press("ArrowLeft")
    vent(maks - 1)
    assert side.evaluate("tilstand.aktuelleSvar.boliger[0].salgsaar") == maks - 1
    assert side.evaluate("document.activeElement.dataset.salg") == bid          # fokus bevares
    assert "sælges ved udgangen af" in side.locator(f'[data-salg="{bid}"]').get_attribute("aria-valuetext")
    assert side.evaluate("tilstand.boliger[0].salgsaar") == str(maks - 1)        # guiden følger med

    side.keyboard.press("End")
    vent(maks)
    assert side.evaluate("tilstand.aktuelleSvar.boliger[0].salgsaar") is None
    assert side.evaluate("tilstand.v.hovedtal") == hoved

    # Træk enden til venstre med musen
    boks = side.locator(f'[data-salg="{bid}"]').bounding_box()
    spor = side.locator(f"{salg} .tl-spor").bounding_box()
    pr_aar = spor["width"] / (maks - aar0 + 1)
    x, y = boks["x"] + boks["width"] / 2, boks["y"] + boks["height"] / 2
    side.mouse.move(x, y)
    side.mouse.down()
    side.mouse.move(x - pr_aar * 10, y, steps=8)
    side.mouse.up()
    vent(maks - 10)
    assert side.evaluate("tilstand.aktuelleSvar.boliger[0].salgsaar") == maks - 10
    # Provenuet bruges i planen fra året efter salget; der lånes ikke af senere år, så det hæver beløbet bagefter
    assert side.evaluate("tilstand.v.hovedtal.senere.maaned") > (hoved.get("senere") or hoved)["maaned"]

    side.get_by_role("button", name="Sælg 1 år senere").click()
    vent(maks - 9)
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]

    assert axe_fejl(side) == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)
    assert side.fejl == []


def test_lejebolig_og_boligydelse(side):
    """014f T508: "Lejebolig" i "Tilføj bolig" med husleje og areal; resultatet har kortet "Boligydelse", og
    boligkortet viser huslejen og boligydelsen. Pyodide = CPython, axe og 360 px."""
    til_boligtrinnet(side)
    side.select_option("#ny-bolig-type", "leje")
    side.click("#tilfoej-bolig")
    bid = side.evaluate("tilstand.boliger.at(-1).id")
    assert side.evaluate("document.activeElement.id") == f"{bid}-husleje_maaned"
    assert side.locator(f"#{bid}-ejendomsvaerdi").count() == 0 and side.locator(f"#{bid}-tilfoej-laan").count() == 0
    side.click("#naeste")                                                  # huslejen mangler
    side.wait_for_selector(f'[data-felt~="boliger[{bid}].husleje_maaned"] .felt__fejl')
    side.fill(f"#{bid}-husleje_maaned", "6.000")
    side.fill(f"#{bid}-areal_m2", "60")
    assert axe_fejl(side) == []
    til_resultat_fra_bolig(side)
    s = side.evaluate("tilstand.aktuelleSvar.boliger[0]")
    assert (s["type"], s["husleje_maaned"], s["areal_m2"]) == ("leje", 6000, 60)
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]
    assert b["data"]["boliger"]["boligydelse_maaned"] == pytest.approx(c["data"]["boliger"]["boligydelse_maaned"])
    side.click("#bolig-panel-knap")
    kort = side.inner_text("#boliger-panel .bolig-kort")
    assert "Husleje" in kort and "Friværdi" not in kort
    assert side.locator(f'[data-salg="{bid}"]').count() == 0
    assert max(c["data"]["boliger"]["boligydelse_maaned"]) > 0
    assert "Boligydelse som" in kort
    assert "boligydelse" in {k["noegle"] for k in c["data"]["kort"]}
    assert side.locator("#bolig-advarsler li", has_text="boligsikring").count() == 1
    assert axe_fejl(side) == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)
    assert side.fejl == []


def test_laan_i_frivaerdien(side):
    """014d T608: "Nedsparingslån" og "Tillægslån" i "Tilføj lån" med deres felter og "Brug pengene i mit faste
    beløb". Boligkortet viser "Penge fra lån" og renterne lagt til gælden. Pyodide = CPython, axe og 360 px."""
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    aar = int(IDAG[:4])
    side.click(f"#{bid}-tilfoej-laan")
    lid = side.evaluate("tilstand.boliger[0].laan[0].id")
    side.select_option(f"#{bid}-{lid}-type", "nedsparing")
    assert side.evaluate("document.activeElement.id") == f"{bid}-{lid}-type"
    assert side.locator(f"#{bid}-{lid}-restgaeld").count() == 0
    side.click("#naeste")                                                  # mangler første år
    side.wait_for_selector(f'[data-felt~="boliger[{bid}].laan[{lid}].optaget_aar"] .felt__fejl')
    side.fill(f"#{bid}-{lid}-optaget_aar", str(aar + 1))
    side.fill(f"#{bid}-{lid}-udbetaling_aar", "50.000")
    side.fill(f"#{bid}-{lid}-udbetaling_antal_aar", "5")
    side.fill(f"#{bid}-{lid}-rente_pct", "5")
    side.click(f"#{bid}-tilfoej-laan")
    lid2 = side.evaluate("tilstand.boliger[0].laan[1].id")
    side.select_option(f"#{bid}-{lid2}-type", "tillaeg")
    side.fill(f"#{bid}-{lid2}-restgaeld", "200.000")
    side.fill(f"#{bid}-{lid2}-optaget_aar", str(aar + 2))
    side.fill(f"#{bid}-{lid2}-rente_pct", "4")
    side.fill(f"#{bid}-{lid2}-restloebetid_aar", "20")
    side.uncheck(f"#{bid}-{lid2}-provenu_i_plan")
    assert axe_fejl(side) == []
    til_resultat_fra_bolig(side)
    n, t = side.evaluate("tilstand.aktuelleSvar.boliger[0].laan")
    assert (n["type"], n["udbetaling_aar"], n["udbetaling_antal_aar"], n["optaget_aar"]) == ("nedsparing", 50000, 5, aar + 1)
    assert (t["type"], t["restgaeld"], t["optaget_aar"], t["provenu_i_plan"]) == ("fast", 200000, aar + 2, False)
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]
    bb, cb = b["data"]["boliger"]["liste"][0], c["data"]["boliger"]["liste"][0]
    assert bb["laanepenge"] == pytest.approx(cb["laanepenge"]) and max(cb["laanepenge"]) > 0
    side.click("#bolig-panel-knap")
    kort = side.inner_text("#boliger-panel .bolig-kort")
    assert "Penge fra lån fra" in kort and "Renter lagt til gælden" in kort
    assert side.locator("#bolig-advarsler li", has_text="realkreditinstitut").count() == 1
    assert axe_fejl(side) == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)
    assert side.fejl == []


def test_andelsbolig(side):
    """014h T706: "Andelsbolig" i "Tilføj bolig" med andelens værdi, boligafgift og banklån. Ingen
    boligskattefelter. Boligkortet viser boligafgiften. Pyodide = CPython, axe og 360 px."""
    til_boligtrinnet(side)
    side.select_option("#ny-bolig-type", "andel")
    side.click("#tilfoej-bolig")
    bid = side.evaluate("tilstand.boliger.at(-1).id")
    assert side.evaluate("document.activeElement.id") == f"{bid}-ejendomsvaerdi"
    assert side.locator(f"#{bid}-grundvaerdi").count() == 0 and side.locator(f"#{bid}-skatterabat").count() == 0
    side.fill(f"#{bid}-ejendomsvaerdi", "1.500.000")
    side.click("#naeste")                                                  # boligafgiften mangler
    side.wait_for_selector(f'[data-felt~="boliger[{bid}].boligafgift_maaned"] .felt__fejl')
    side.fill(f"#{bid}-boligafgift_maaned", "5.000")
    side.click(f"#{bid}-tilfoej-laan")
    lid = side.evaluate("tilstand.boliger[0].laan[0].id")
    typer = side.eval_on_selector(f"#{bid}-{lid}-type", "s => [...s.options].map(o => o.value)")
    assert typer == ["bank", "tillaeg"]
    side.fill(f"#{bid}-{lid}-restgaeld", "300.000")
    side.fill(f"#{bid}-{lid}-rente_pct", "5")
    side.fill(f"#{bid}-{lid}-restloebetid_aar", "20")
    assert axe_fejl(side) == []
    til_resultat_fra_bolig(side)
    s = side.evaluate("tilstand.aktuelleSvar.boliger[0]")
    assert (s["type"], s["ejendomsvaerdi"], s["boligafgift_maaned"], s["laan"][0]["type"]) == ("andel", 1500000, 5000, "bank")
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["hovedtal"] == c["data"]["hovedtal"]
    assert b["data"]["boliger"]["liste"][0]["poster"] == c["data"]["boliger"]["liste"][0]["poster"]
    side.click("#bolig-panel-knap")
    kort = side.inner_text("#boliger-panel .bolig-kort")
    assert "Boligafgift" in kort and "Ejendomsværdiskat" not in kort
    assert side.locator("#bolig-advarsler li", has_text="foreningens regnskab").count() == 1
    assert axe_fejl(side) == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)
    assert side.fejl == []


def test_laanestrategier(side):
    """014i T807: "Sammenlign lånestrategier" i "Dine boliger" viser et kort pr. strategi med tal, robusthed og "Anvend".
    Pyodide = CPython, under 10 s (SC-005), axe og 360 px. "Anvend" lægger strategien ind og finder planen igen.
    Revision 2026-12-08 (T811): otte kort med tilbuddet på et prioritetslån, og lånbarheden ved hvert nyt lån."""
    til_opsparingstrinnet(side)
    side.fill("#bank", "300.000")
    side.click("#naeste")
    bid = tilfoej_hus(side, "3.500.000")
    side.click(f"#{bid}-tilfoej-laan")
    lid = side.evaluate("tilstand.boliger[0].laan[0].id")
    side.fill(f"#{bid}-{lid}-restgaeld", "1.200.000")
    side.fill(f"#{bid}-{lid}-rente_pct", "4")
    side.fill(f"#{bid}-{lid}-bidrag_pct", "0,7")
    side.fill(f"#{bid}-{lid}-restloebetid_aar", "25")
    assert side.locator(f"#{bid}-{lid}-omlaegning_aar").count() == 1        # omlægningen i lånets felter
    side.fill(f"#{bid}-prioritet_rente_pct", "4,5")                         # 014i FR-013: et tilbud
    side.fill(f"#{bid}-prioritet_loebetid_aar", "20")
    side.fill(f"#{bid}-prioritet_gebyr", "15.000")
    til_resultat_fra_bolig(side)
    side.wait_for_function("() => document.body.dataset.plan === 'klar'", timeout=120_000)
    side.click("#bolig-panel-knap")
    assert side.locator("#laanestrategier").is_visible()
    start = time.monotonic()
    side.click("#laanestrategier-knap")
    side.wait_for_function("(n) => document.querySelectorAll('.strategi-kort').length === n", arg=8, timeout=30_000)
    assert time.monotonic() - start < 10
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    assert side.evaluate("tilstand.boligstrategier.data") == app.boligstrategier(g, IDAG)["data"]
    tekst = side.inner_text("#laanestrategier")
    for t in ("Behold lånene", "Afdragsfri fra pension", "Nedsparing i friværdien", "Indfri med frie midler",
              "Afdragsfri før du stopper", "Pensionistlån til grundskylden", "Betal boligskatten",
              "Prioritetslån i stedet for realkredit", "★", "Robust", "Kan du få lånet?", "gange din indkomst"):
        assert t in tekst
    assert axe_fejl(side) == []
    side.set_viewport_size({"width": 360, "height": 800})
    side.wait_for_function("() => document.documentElement.scrollWidth <= 360", timeout=5000)
    side.set_viewport_size({"width": 1280, "height": 900})
    # Produktejer 2026-12-12: strategierne står i rækker, ikke i kolonner, og etiketterne brydes ikke ord for ord.
    layout = side.evaluate("""() => {
      const kort = [...document.querySelectorAll('.strategi-kort')].map((k) => k.getBoundingClientRect());
      const dt = [...document.querySelectorAll('.strategi-kort dt')];
      return {venstre: new Set(kort.map((k) => Math.round(k.left))).size,
              stigende: kort.every((k, i) => i === 0 || k.top >= kort[i - 1].bottom),
              linjer: Math.max(...dt.map((d) => { const r = document.createRange(); r.selectNodeContents(d);
                                                  return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size; }))};
    }""")
    assert layout["venstre"] == 1 and layout["stigende"], layout
    assert layout["linjer"] <= 2, layout   # skriften er bredere på CI (Linux) end lokalt
    bedste = side.evaluate("tilstand.boligstrategier.data.bedste")
    navn = side.evaluate("tilstand.boligstrategier.data.strategier.find((s) => s.id === tilstand.boligstrategier.data.bedste).navn")
    assert bedste != "behold"
    side.click(f"button[aria-label='Anvend {navn.lower()}']")
    assert "er lagt ind i dine lån" in side.inner_text("#laanestrategier-resultat")
    side.wait_for_function("(g) => tilstand.planer && JSON.stringify(tilstand.planer.egen) !== g "
                           "&& document.body.dataset.plan === 'klar'", arg=g, timeout=120_000)
    efter = side.evaluate("tilstand.planer.egen")
    foer = json.loads(g)
    assert efter["boliger"][0]["laan"] != foer["boliger"][0]["laan"] or efter["person"]["opsparing"] != foer["person"]["opsparing"]
    assert side.fejl == []


def test_boligskattegaeld_i_tre_dele_og_pensionistlaan(side):
    """014k (T906): boligkortet har de tre gældsdele, pensionistlån og stop af indefrysning. Svarene når kernen,
    gælden står i boligpanelet, og Pyodide regner som CPython."""
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    for felt in ("indefrosset_gaeld", "indefrosset_gaeld_gammel", "pensionistlaan_gaeld", "pensionistlaan",
                 "indefrysning_stop_aar"):
        assert side.locator(f"#{bid}-{felt}").count() == 1, felt
    assert "boligskattelaan.skat.dk" in side.inner_text(f'[data-felt^="boliger[{bid}].indefrosset_gaeld_gammel"]')
    side.fill(f"#{bid}-indefrosset_gaeld_gammel", "20.000")
    side.fill(f"#{bid}-indefrosset_gaeld", "30.000")
    side.fill(f"#{bid}-pensionistlaan_gaeld", "10.000")
    side.check(f"#{bid}-pensionistlaan")
    assert axe_fejl(side) == []
    til_resultat_fra_bolig(side)
    svar = side.evaluate("tilstand.aktuelleSvar.boliger[0]")
    assert (svar["indefrosset_gaeld_gammel"], svar["indefrosset_gaeld"], svar["pensionistlaan_gaeld"],
            svar["pensionistlaan"]) == (20_000, 30_000, 10_000, True)
    side.click("#bolig-panel-knap")
    assert "Indefrosset skat" in side.inner_text("#boliger-panel .bolig-kort")
    g = json.dumps(side.evaluate("tilstand.aktuelleSvar"))
    b = side.evaluate("([g, d]) => kald('beregn', g, d)", [g, IDAG])
    c = app.beregn(g, IDAG)
    assert b["data"]["boliger"] == c["data"]["boliger"]
    # Den rentefri gæld står i dagens kroner: 20.000 kr. gange årets realfaktor fra kernen
    from pensionskerne import beregn
    from pensionsoverblik.oversaet import til_kerne
    profil, ant = til_kerne(json.loads(g))
    realfaktor = beregn(profil, ant, 2026, date.fromisoformat(IDAG)).aar[0].realfaktor
    assert c["data"]["boliger"]["liste"][0]["gaeld_gammel"][0] == pytest.approx(20_000 * realfaktor)
    assert side.fejl == []


def test_felterne_strækkes_ikke_ved_en_afkrydsning(side):
    """2026-12-10 (produktejer): en afkrydsning med lang hjælpetekst i samme række strakte tekstfelterne til flere
    linjers højde. Alle tekstfelter i boligkortet har én linjes højde."""
    side.set_viewport_size({"width": 1400, "height": 900})
    til_boligtrinnet(side)
    bid = tilfoej_hus(side)
    hoejder = side.evaluate("b => [...document.querySelectorAll(`[data-felt^='boliger[${b}]'] input:not([type=checkbox])`)]"
                            ".map(i => i.getBoundingClientRect().height)", bid)
    assert hoejder and max(hoejder) < 60, hoejder
