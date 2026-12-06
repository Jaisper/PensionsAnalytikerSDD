"""014c T402 og T404–T405: salg og flytning i fremskrivningen (spec US4; research-014c).

Inflation og afkast 0, satser 2026. Pensionist født 1958 i Aarhus. Parcelhuset fra test_bolig: ejendomsværdi
3.000.000 kr. og ingen skøn, så værdien er 3.000.000 hvert år. Salg ved udgangen af 2030:
  salgsomkostninger 4 % = 120.000; provenu = 3.000.000 − 120.000 = 2.880.000 kr. fra 2031.
"""
from dataclasses import replace

import pytest

from pensionskerne import Bolig, Laan, UgyldigtInput, beregn
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig import HUS, NUL, pensionist

SALG = replace(HUS, salgsaar=2030)
PROVENU = 3_000_000 * (1 - 0.04)


def regn(*boliger):
    return beregn(pensionist(*boliger), NUL, 2026, BEREGNINGSDATO)


def aar(res, kalenderaar):
    return next(a for a in res.aar if a.kalenderaar == kalenderaar)


def bolig(res, kalenderaar, id="hus"):
    return next((b for b in aar(res, kalenderaar).boliger if b.bolig_id == id), None)


def aeldrecheck(res, kalenderaar):
    return sum(k.brutto for k in aar(res, kalenderaar).kilder if k.type == "aeldrecheck")


def udbetalt(res):
    """Det faste beløb i alt over årene (udjævningen, 010)."""
    return sum(j.jaevn for j in res.jaevn.aar)


def formue(res, kalenderaar):
    f = next(f for f in res.formue if f.alder == aar(res, kalenderaar).alder)
    return f.i_plan, f.uden_for_plan


# ── T402: validering ─────────────────────────────────────────────────────────

NY = Bolig(id="ny", type="ejerlejlighed", ejendomsvaerdi=1_600_000, grundvaerdi=300_000, koebsaar=2031,
           koebspris=2_000_000)


@pytest.mark.parametrize("boliger,felt", [
    ((replace(HUS, salgsaar=2020),), "boliger[hus].salgsaar"),
    ((replace(HUS, salgspris=-1, salgsaar=2030),), "boliger[hus].salgspris"),
    ((replace(HUS, salgsomkostninger=-1, salgsaar=2030),), "boliger[hus].salgsomkostninger"),
    ((replace(HUS, husleje_maaned=8_000),), "boliger[hus].husleje_maaned"),        # husleje kræver salg
    ((SALG, replace(NY, koebsaar=2020)), "boliger[ny].koebsaar"),
    ((SALG, replace(NY, koebspris=None)), "boliger[ny].koebspris"),
    ((SALG, replace(NY, erhvervet_senest_1998=True)), "boliger[ny].erhvervet_senest_1998"),
    ((SALG, replace(NY, koebsaar=2030)), "boliger[ny].anvendelse"),                # to helårsboliger i 2030
    ((replace(NY, salgsaar=2030),), "boliger[ny].salgsaar"),                       # sælges før den er købt
])
def test_ugyldigt_salg_og_koeb(boliger, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        regn(*boliger)
    assert fejl.value.felt == felt


# ── T404: boligens periode og provenuet ──────────────────────────────────────

def test_uden_salg_er_alt_uaendret():
    a, b = regn(HUS), regn(replace(HUS, provenu_i_plan=False))
    assert [x.disponibel for x in a.aar] == [x.disponibel for x in b.aar]


def test_boligen_findes_til_og_med_salgsaaret():
    r = regn(SALG)
    assert bolig(r, 2030).betalt > 0 and bolig(r, 2031) is None
    assert bolig(r, 2030).provenu == pytest.approx(PROVENU)


def test_provenuet_i_planen_haever_udbetalingen():
    uden, med = regn(HUS), regn(SALG)
    assert udbetalt(med) > udbetalt(uden) + PROVENU * 0.5
    assert formue(med, 2031)[0] > formue(uden, 2031)[0]


def test_urort_provenu_staar_i_formuen():
    r = regn(replace(SALG, provenu_i_plan=False))
    assert formue(r, 2031)[1] == pytest.approx(PROVENU)
    assert formue(r, 2030)[1] == 0


def test_aeldrechecken_bortfalder_efter_salget():
    r = regn(replace(SALG, provenu_i_plan=False))
    assert aeldrecheck(r, 2030) > 0 and aeldrecheck(r, 2032) == 0
    assert "SALG_AELDRECHECK" in {a.kode for a in r.advarsler}


def test_restgaeld_og_ejerandel():
    laan = Laan(id="l", type="fast", restgaeld=1_000_000, rente=0.03, bidragssats=0.0, restloebetid_aar=30)
    r = regn(replace(SALG, laan=(laan,), ejerandel=0.5))
    b = bolig(r, 2030)
    assert b.restgaeld > 0
    assert b.provenu == pytest.approx((PROVENU - b.restgaeld / 0.5) * 0.5)


def test_egen_salgspris_og_omkostninger():
    b = bolig(regn(replace(SALG, salgspris=3_500_000, salgsomkostninger=50_000)), 2030)
    assert b.provenu == pytest.approx(3_450_000)


def test_negativt_provenu_giver_advarsel():
    laan = Laan(id="l", type="fast", restgaeld=3_500_000, rente=0.03, bidragssats=0.0, restloebetid_aar=30)
    r = regn(replace(SALG, laan=(laan,)))
    assert bolig(r, 2030).provenu < 0
    assert "SALG_GAELD_STOERRE" in {a.kode for a in r.advarsler}


# ── Køb af ny bolig og leje ──────────────────────────────────────────────────

def test_koeb_af_mindre_bolig():
    r = regn(SALG, NY)
    afgift = 1_850 + 0.006 * 2_000_000
    ny = bolig(r, 2031, "ny")
    assert bolig(r, 2030, "ny") is None and ny.betalt > 0
    assert ny.koebt == pytest.approx(2_000_000 + afgift)
    assert ny.nedslag_1998 == 0
    uden_koeb = regn(SALG)          # købet betales af provenuet: der er mindre til udbetalingen
    assert udbetalt(r) < udbetalt(uden_koeb) - 1_500_000


def test_koeb_med_nyt_laan_betaler_pantafgift_og_laanet_starter_i_koebsaaret():
    laan = Laan(id="l", type="fast", restgaeld=1_000_000, rente=0.03, bidragssats=0.0, restloebetid_aar=30)
    r = regn(SALG, replace(NY, laan=(laan,)))
    ny = bolig(r, 2031, "ny")
    assert ny.koebt == pytest.approx(2_000_000 + 1_850 + 12_000 + 1_825 + 0.0125 * 1_000_000 - 1_000_000)
    assert ny.rente > 0 and bolig(r, 2030, "ny") is None


def test_1998_nedslaget_mistes_ved_koeb():
    r = regn(replace(SALG, erhvervet_senest_1998=True), NY)
    assert "SALG_1998_MISTES" in {a.kode for a in r.advarsler}


def test_leje_efter_salget_er_en_boligudgift():
    uden, med = regn(SALG), regn(replace(SALG, husleje_maaned=8_000))
    # Hovedtallet ændres kun af boligydelsen (014f; skattefri indtægt), ikke af huslejen (FR-007)
    ydelse = lambda a: sum(k.brutto for k in a.kilder if k.type == "boligydelse")  # noqa: E731
    assert [a.disponibel - ydelse(a) for a in med.aar] == pytest.approx([a.disponibel for a in uden.aar])
    b = bolig(med, 2031)
    assert b.husleje == pytest.approx(96_000) and b.vaerdi == 0 and b.betalt == 0
    assert bolig(med, 2030).husleje == 0
    assert aar(med, 2031).boligudgift == pytest.approx(96_000)


def test_fritidsbolig_salg_giver_forbehold():
    r = regn(HUS, replace(HUS, id="fri", type="sommerhus", anvendelse="fritid", salgsaar=2030))
    assert "SALG_FRITIDSBOLIG_SKAT" in {a.kode for a in r.advarsler}
