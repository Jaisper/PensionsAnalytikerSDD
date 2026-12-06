"""014b T105–T107: lån i fremskrivningen. Renter og bidrag er negativ kapitalindkomst i skatten; ydelsen
trækkes ikke fra det faste beløb (FR-007), men står i boligudgiften. Pensionstillægget og pensionistnedslaget
bruger kun positiv nettokapitalindkomst (LSP § 29, stk. 1, nr. 1; ESL § 26).

Pensionist i Aarhus (24,52 %, ingen kirkeskat) uden opsparing, så nettokapitalindkomsten er −renterne.
"""
from dataclasses import replace

import pytest

from pensionskerne import Antagelser, Bolig, Laan, UgyldigtInput, beregn
from pensionskerne.laan import laaneplan
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig import HUS, NUL, pensionist, yngre

LAAN = Laan(id="l1", type="fast", restgaeld=1_000_000, rente=0.03, bidragssats=0.005, restloebetid_aar=20)
MED = replace(HUS, laan=(LAAN,))


def par(laan=LAAN, andel=1.0, til=None):
    hus = replace(HUS, ejerandel=andel, laan=(replace(laan, afdragsfri_til_aar=til),))
    return beregn(pensionist(HUS), NUL, 2026, BEREGNINGSDATO), beregn(pensionist(hus), NUL, 2026, BEREGNINGSDATO)


def test_laanets_aar_som_laaneplanen():
    _, med = par()
    plan = laaneplan(1_000_000, 0.03, 0.005, 20, 0, "fast", 3)
    for a, p in zip(med.aar, plan):
        b = a.boliger[0]
        assert (b.rente, b.bidrag, b.afdrag, b.restgaeld) == pytest.approx((p.rente, p.bidrag, p.afdrag, p.restgaeld))
        assert a.renteudgifter == pytest.approx(p.rente + p.bidrag)


def test_ejerandelen_deler_laanet():
    _, hel = par()
    _, halv = par(andel=0.5)
    assert halv.aar[0].boliger[0].restgaeld == pytest.approx(hel.aar[0].boliger[0].restgaeld / 2)
    assert halv.aar[0].renteudgifter == pytest.approx(hel.aar[0].renteudgifter / 2)


def test_rentefradraget_hæver_det_disponible_beloeb():
    uden, med = par()
    a, b = uden.aar[0], med.aar[0]
    renter = b.renteudgifter
    assert renter < 50_000
    # 24,52 % kommuneskat + 8 % nedslag (PSL § 11)
    assert b.disponibel - a.disponibel == pytest.approx(renter * (0.2452 + 0.08))
    assert med.jaevn.aar[0].jaevn > uden.jaevn.aar[0].jaevn


def test_laanet_aendrer_ikke_pensionstillaegget_eller_pensionistnedslaget():
    uden, med = par()
    for a, b in zip(uden.aar, med.aar):
        assert b.indtaegtsgrundlag == pytest.approx(a.indtaegtsgrundlag)
        assert b.boliger[0].pensionistnedslag == pytest.approx(a.boliger[0].pensionistnedslag)


def test_frivaerdi_og_boligudgift():
    _, med = par()
    a = med.aar[0]
    b = a.boliger[0]
    assert b.frivaerdi == pytest.approx(b.vaerdi - b.restgaeld - b.indefrosset_gaeld)
    assert b.ydelse == pytest.approx(b.rente + b.bidrag + b.afdrag)
    assert a.boligudgift == pytest.approx(a.boligskat + b.ydelse)


def test_uden_laan_er_alt_som_i_014a():
    uden, med = par()
    a = beregn(pensionist(replace(HUS, laan=())), NUL, 2026, BEREGNINGSDATO)
    assert [x.disponibel for x in a.aar] == [x.disponibel for x in uden.aar]
    assert all(x.renteudgifter == 0 and x.boliger[0].restgaeld == 0 for x in a.aar)


# ── T107: afdragsfrihed ──────────────────────────────────────────────────────

def test_afdragsfrihed_der_slutter_efter_pensionsstart_giver_en_advarsel():
    _, med = par(til=2030)
    adv = next(a for a in med.advarsler if a.kode == "AFDRAGSFRIHED_UDLOEBER")
    assert "72" in adv.besked and "kr. om måneden" in adv.besked
    assert med.aar_ved(72).boliger[0].afdrag == 0 and med.aar_ved(73).boliger[0].afdrag > 0


def test_afdragsfrihed_der_slutter_foer_pensionsstart_giver_ingen_advarsel():
    res = beregn(yngre(replace(HUS, laan=(replace(LAAN, afdragsfri_til_aar=2028),))), NUL, 2026, BEREGNINGSDATO)
    assert "AFDRAGSFRIHED_UDLOEBER" not in {a.kode for a in res.advarsler}


# ── T105: validering ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("laan,felt", [
    (replace(LAAN, restgaeld=-1), "boliger[hus].laan[l1].restgaeld"),
    (replace(LAAN, rente=0.25), "boliger[hus].laan[l1].rente"),
    (replace(LAAN, bidragssats=-0.01), "boliger[hus].laan[l1].bidragssats"),
    (replace(LAAN, restloebetid_aar=0), "boliger[hus].laan[l1].restloebetid_aar"),
    (replace(LAAN, restloebetid_aar=41), "boliger[hus].laan[l1].restloebetid_aar"),
    (replace(LAAN, type="kviklaan"), "boliger[hus].laan[l1].type"),
    (replace(LAAN, afdragsfri_til_aar=2050), "boliger[hus].laan[l1].afdragsfri_til_aar"),
])
def test_ugyldige_laan_giver_fejl_ved_feltet(laan, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        beregn(pensionist(replace(HUS, laan=(laan,))), NUL, 2026, BEREGNINGSDATO)
    assert fejl.value.felt == felt


def test_to_laan_med_samme_id_er_en_fejl():
    with pytest.raises(UgyldigtInput) as fejl:
        beregn(pensionist(replace(HUS, laan=(LAAN, LAAN))), NUL, 2026, BEREGNINGSDATO)
    assert fejl.value.felt == "boliger[hus].laan[l1]"


def test_laanet_foelger_ikke_inflationen():
    ant = Antagelser(afkast_efter_pal=0.0, inflation=0.02)
    res = beregn(yngre(MED), ant, 2026, BEREGNINGSDATO)
    plan = laaneplan(1_000_000, 0.03, 0.005, 20, 0, "fast", 2)
    assert res.aar[1].boliger[0].rente == pytest.approx(plan[1].rente)


# ── T104: et par, hvor kun den ene har lånet (PSL § 11, stk. 3) ─────────────

def test_par_kun_den_ene_har_laan_faar_aegtefaellens_graense():
    from datetime import date

    from pensionskerne import Partner, Pensionsprofil
    from pensionskerne.husstand import beregn_husstand

    stort = replace(LAAN, restgaeld=2_500_000)  # renter og bidrag ca. 86.000 kr. det første år
    a = Pensionsprofil(foedselsdato=date(1958, 2, 1), civilstand="gift", kommune="aarhus", atp_aarlig=15_000,
                       boliger=(replace(HUS, laan=(stort,)),), partner=Partner(foedselsdato=date(1959, 6, 1)))
    b = Pensionsprofil(foedselsdato=date(1959, 6, 1), civilstand="gift", kommune="aarhus", atp_aarlig=15_000,
                       partner=Partner(foedselsdato=date(1958, 2, 1)))
    h = beregn_husstand(a, NUL, b, NUL, 2026, BEREGNINGSDATO)
    assert h.konvergeret
    x = h.a.aar[0]
    renter = x.renteudgifter
    assert 50_000 < renter < 100_000
    assert x.nettokapitalindkomst == pytest.approx(-renter)
    # Ægtefællen har ingen negativ kapitalindkomst: grænsen er 50.000 + 50.000, og hele fradraget får nedslag.
    assert -x.skat_kapitalindkomst == pytest.approx(renter * 0.2452 + renter * 0.08)
    # Ægtefællen ser din negative kapitalindkomst (til § 6, stk. 3, og § 11, stk. 3).
    assert h.b.aar[0].kapitalindkomst == 0


# ── 014b T112: variabel rente 2 procentpoint højere fra næste år ──────────────

def test_rentestigning_rammer_kun_variabel_rente_fra_naeste_aar():
    variabel = replace(LAAN, id="l2", type="variabel")
    hus = replace(HUS, laan=(LAAN, variabel))
    normal = beregn(pensionist(hus), NUL, 2026, BEREGNINGSDATO)
    stress = beregn(pensionist(hus), replace(NUL, rentestigning_variabel=0.02), 2026, BEREGNINGSDATO)
    plan_fast = laaneplan(1_000_000, 0.03, 0.005, 20, 0, "fast", 3)
    plan_var = laaneplan(1_000_000, 0.03, 0.005, 20, 0, "variabel", 3, rentetillaeg=0.02, tillaeg_fra_aar=2)
    for a, f, v in zip(stress.aar, plan_fast, plan_var):
        assert a.boliger[0].rente == pytest.approx(f.rente + v.rente)
    assert stress.aar[0].boligudgift == pytest.approx(normal.aar[0].boligudgift)
    assert stress.aar[1].boligudgift > normal.aar[1].boligudgift
    assert "forenkling:laan_rentestigning_fra_naeste_aar" in stress.aar[0].flag
    assert "forenkling:laan_rentestigning_fra_naeste_aar" not in normal.aar[0].flag
