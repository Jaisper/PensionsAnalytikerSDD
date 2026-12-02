"""Feature 042 T008 — opdelt ratepension i brugerfladen: "Del op i flere forløb" på ratepensionens kort, forløbene
på tidslinjen, fejl ved forløbets felt, "Saml igen", CPython-paritet, axe og smalle skærme."""
import json

import pytest

from pensionsoverblik import app
from tests.browser.conftest import indlaes_axe
from tests.browser.test_opsparing import IDAG, hovedtal, til_resultat
from tests.browser.test_tidslinje import marker_resultat, vent_paa_ny_beregning

pytestmark = pytest.mark.browser


def til_ratepension(side):
    """Guiden til ordningstrinnet med én ratepension på 10 mio. kr. fra 67 år over 10 år. Returnerer id'et."""
    side.fill("#foedselsdato", "1960-05-01")
    side.fill("#kommune", "Aarhus")
    side.check("input[name=civilstand][value=enlig]")
    side.click("#naeste")
    side.select_option("#ny-type", "ratepension")
    side.click("#tilfoej-ordning")
    oid = side.evaluate("tilstand.ordninger[0].id")
    side.fill(f"#{oid}-saldo", "10.000.000")
    side.fill(f"#{oid}-udbetaling_start_alder", "67")
    side.fill(f"#{oid}-udbetaling_aar", "10")
    return oid


def fokus(side):
    return side.evaluate("document.activeElement.id")


def del_op(side, oid):
    side.click(f"#{oid}-del-op")
    assert fokus(side) == f"{oid}-1-andel_pct"
    assert side.locator(f'.ordning [data-forloeb]').count() == 2
    assert "I alt 100 % af saldoen" in side.inner_text(".opdeling__sum")
    assert not side.locator(f"#{oid}-udbetaling_start_alder").count()   # forløbene har hver deres start


def test_del_op_og_regn(side):
    oid = til_ratepension(side)
    del_op(side, oid)
    assert side.input_value(f"#{oid}-2-udbetaling_start_alder") == "77"
    side.click("#naeste")                       # trin 4: opsparing
    til_resultat(side)
    svar = side.evaluate("tilstand.aktuelleSvar")
    assert svar["ordninger"][0]["opdeling"] == [
        {"andel_pct": 50, "udbetaling_start_alder": 67, "udbetaling_aar": 10},
        {"andel_pct": 50, "udbetaling_start_alder": 77, "udbetaling_aar": 10}]
    # Samme tal som CPython (SC-006).
    assert hovedtal(side) == app.beregn(json.dumps(svar), IDAG)["data"]["hovedtal"]["maaned"]
    # Tidslinjen: én række pr. forløb, skelnet med tekst.
    for nr in (1, 2):
        raekke = side.locator(f'.tl-raekke[data-id="{oid}#{nr}"]')
        assert raekke.count() == 1 and f"forløb {nr}" in raekke.inner_text()
    assert side.locator(f'.tl-raekke[data-id="{oid}"]').count() == 0
    # Flyt forløb 2 et år med tastaturet; guiden følger med.
    marker_resultat(side)
    side.locator(f'[data-kontrol="{oid}#2:start"]').focus()
    side.keyboard.press("ArrowRight")
    vent_paa_ny_beregning(side)
    assert side.evaluate("tilstand.aktuelleSvar.ordninger[0].opdeling[1].udbetaling_start_alder") == 78
    assert side.evaluate("tilstand.ordninger[0].opdeling[1].udbetaling_start_alder") == 78
    assert side.fejl == []


def test_fejl_ved_forloebets_felt(side):
    oid = til_ratepension(side)
    del_op(side, oid)
    side.fill(f"#{oid}-2-udbetaling_aar", "7")
    side.click("#naeste")
    til_resultat_eller_fejl(side)
    felt = side.locator(f"#{oid}-2-udbetaling_aar")
    felt.wait_for()
    assert felt.get_attribute("aria-invalid") == "true"
    assert "mindst 10 år" in side.inner_text(f'[data-felt="ordninger[{oid}#2].udbetaling_aar"]')


def til_resultat_eller_fejl(side):
    side.click("#naeste")
    side.click("#naeste")
    side.click("#naeste")
    side.wait_for_selector(".felt--fejl")


def test_andelene_skal_give_100(side):
    oid = til_ratepension(side)
    del_op(side, oid)
    side.fill(f"#{oid}-1-andel_pct", "60")
    assert "I alt 110 % af saldoen – skal være 100 %" in side.inner_text(".opdeling__sum")


def test_tilfoej_fjern_og_saml_igen(side):
    oid = til_ratepension(side)
    del_op(side, oid)
    side.click("text=Tilføj forløb")
    assert side.locator(".ordning [data-forloeb]").count() == 3
    assert side.locator("text=Tilføj forløb").count() == 0              # højst tre
    side.click(f'[aria-label="Fjern forløb 3"]')
    assert side.locator(".ordning [data-forloeb]").count() == 2
    side.click(f"#{oid}-saml")
    assert fokus(side) == f"{oid}-del-op"
    assert side.input_value(f"#{oid}-udbetaling_start_alder") == "67"
    assert side.evaluate("tilstand.ordninger[0].opdeling") == []


def test_axe_og_smalle_skaerme(side):
    oid = til_ratepension(side)
    del_op(side, oid)
    side.click("text=Tilføj forløb")
    indlaes_axe(side)
    fejl = side.evaluate("async () => (await axe.run('.trin[data-trin=\"2\"]')).violations.map((v) => v.id)")
    assert fejl == []
    for bredde in (360, 320):
        side.set_viewport_size({"width": bredde, "height": 800})
        side.wait_for_function(f"() => document.documentElement.scrollWidth <= {bredde}", timeout=5000)


def test_hvorfor_dele_op(side):
    # Rationalet står ved feltet, før og efter delingen: skat og tillæg følger udbetalingsåret, ikke forbruget.
    oid = til_ratepension(side)
    for delt in (False, True):
        if delt:
            side.click(f"#{oid}-del-op")
        boks = side.locator(".opdeling details.laes")
        assert boks.count() == 1 and boks.locator("summary").inner_text() == "Hvorfor dele op?"
        boks.locator("summary").click()
        tekst = boks.inner_text()
        assert "udbetales i året" in tekst and "pensionstillæg" in tekst and "pause" in tekst
        assert "det faste beløb" in tekst


def test_find_bedste_plan_flytter_forloebene(side):
    # Den bedste plan (007b, automatisk) må flytte forløbene; andelene og antallet ligger fast.
    oid = til_ratepension(side)
    del_op(side, oid)
    side.click("#naeste")
    til_resultat(side)
    from tests.browser.conftest import vent_paa_planen
    vent_paa_planen(side, timeout=180000)
    dele = side.evaluate("tilstand.aktuelleSvar.ordninger[0].opdeling")
    assert [d["andel_pct"] for d in dele] == [50, 50]
    assert all(d["udbetaling_aar"] >= 10 for d in dele)
    linjer = side.locator(".forslag__liste li").all_text_contents()   # listen kan være foldet sammen
    assert linjer and any("forløb" in li for li in linjer)              # forløbene er flyttet og har deres navn
    assert all("Folkepension" in li or "forløb" in li for li in linjer)
    assert side.fejl == []


def test_find_bedste_plan_foreslaar_en_opdeling(side):
    # 042 US3: en ratepension på 5 mio. kr. fra 65 år; den bedste plan deler den op (app-testen viser hvorfor).
    side.fill("#foedselsdato", "1966-05-01")
    side.fill("#kommune", "Aarhus")
    side.check("input[name=civilstand][value=enlig]")
    side.click("#naeste")
    side.select_option("#ny-type", "ratepension")
    side.click("#tilfoej-ordning")
    oid = side.evaluate("tilstand.ordninger[0].id")
    side.fill(f"#{oid}-saldo", "5.000.000")
    side.fill(f"#{oid}-udbetaling_start_alder", "65")
    side.fill(f"#{oid}-udbetaling_aar", "10")
    side.click("#naeste")
    til_resultat(side)
    from tests.browser.conftest import vent_paa_planen
    vent_paa_planen(side, timeout=240000)
    dele = side.evaluate("tilstand.aktuelleSvar.ordninger[0].opdeling")
    assert len(dele) == 2 and sum(d["andel_pct"] for d in dele) == 100
    assert side.evaluate("tilstand.ordninger[0].opdeling.length") == 2        # guiden viser forløbene
    linjer = side.locator(".forslag__liste li").all_text_contents()
    assert any("del op i 2 forløb" in li and "pensionsselskab" in li for li in linjer)
    assert side.locator(f'.tl-raekke[data-id="{oid}#1"]').count() == 1
    # Tilbage til egen plan: ordningen er samlet igen.
    side.get_by_role("button", name="Brug min egen plan").click()
    side.wait_for_function("() => tilstand.aktuelleSvar.ordninger[0].opdeling.length === 0")
    assert side.evaluate("tilstand.ordninger[0].opdeling.length") == 0
    assert side.fejl == []
