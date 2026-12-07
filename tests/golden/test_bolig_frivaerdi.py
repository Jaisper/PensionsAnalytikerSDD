"""014d T603–T605: lån i friværdien (spec US7; research-014d).

Inflation og afkast 0, satser 2026. Pensionist født 1958 med parcelhuset (værdi 3.000.000 kr., ingen lån).
Pantafgift (tinglysningsafgiftsloven § 5): 1.825 kr. + 1,25 % af pantets beløb.
"""
from dataclasses import replace

import pytest

from pensionskerne import Laan, UgyldigtInput
from tests.golden.test_bolig import HUS
from tests.golden.test_bolig_salg import PROVENU, aar, bolig, formue, regn, udbetalt

TILLAEG = Laan(id="t", restgaeld=500_000, rente=0.04, restloebetid_aar=20, bidragssats=0.005, optaget_aar=2028)
NED = Laan(id="n", type="nedsparing", restgaeld=0, rente=0.05, restloebetid_aar=1, bidragssats=0.01,
           optaget_aar=2027, udbetaling_aar=100_000, udbetaling_antal_aar=2)


def pant(beloeb):
    return 1_825 + 0.0125 * beloeb


def hus(*laan, **kw):
    return replace(HUS, laan=laan, **kw)


# ── T603: validering og grænser ──────────────────────────────────────────────

@pytest.mark.parametrize("b,felt", [
    (hus(replace(TILLAEG, optaget_aar=2020)), "boliger[hus].laan[t].optaget_aar"),
    (hus(replace(NED, optaget_aar=None)), "boliger[hus].laan[n].optaget_aar"),
    (hus(replace(NED, udbetaling_aar=None)), "boliger[hus].laan[n].udbetaling_aar"),
    (hus(replace(NED, udbetaling_antal_aar=0)), "boliger[hus].laan[n].udbetaling_antal_aar"),
    (hus(replace(NED, restgaeld=100_000)), "boliger[hus].laan[n].restgaeld"),
    (hus(replace(TILLAEG, optaget_aar=2031), salgsaar=2030), "boliger[hus].laan[t].optaget_aar"),
])
def test_ugyldigt_frivaerdilaan(b, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        regn(b)
    assert fejl.value.felt == felt


def test_tillaegslaan_over_realkreditgraensen_afvises():
    regn(hus(replace(TILLAEG, restgaeld=2_400_000)))                                 # 80 % af 3 mio.
    with pytest.raises(UgyldigtInput) as fejl:
        regn(hus(replace(TILLAEG, restgaeld=2_500_000)))
    assert fejl.value.felt == "boliger[hus].laan[t].restgaeld" and "80 %" in fejl.value.besked
    with pytest.raises(UgyldigtInput):                                                 # fritid: 75 %
        regn(HUS, hus(replace(TILLAEG, restgaeld=2_300_000), id="fri", type="sommerhus", anvendelse="fritid"))


def test_nedsparingslaan_over_60_procent_inkl_renter_afvises():
    with pytest.raises(UgyldigtInput) as fejl:
        regn(hus(replace(NED, udbetaling_aar=600_000, udbetaling_antal_aar=3)))      # 1,8 mio. + renter > 60 %
    assert fejl.value.felt == "boliger[hus].laan[n].udbetaling_aar" and "60 %" in fejl.value.besked


# ── T604: tillægslån ─────────────────────────────────────────────────────────

def test_tillaegslaan_fra_optagelsesaaret():
    r = regn(hus(TILLAEG))
    assert bolig(r, 2027).restgaeld == 0 and bolig(r, 2027).ydelse == 0
    assert 0 < bolig(r, 2028).restgaeld < 500_000 and bolig(r, 2028).ydelse > 0
    assert aar(r, 2028).renteudgifter > 0                                             # fradrag
    assert udbetalt(r) > udbetalt(regn(HUS))                                          # pengene bruges i planen


def test_tillaegslaan_uroert_staar_paa_opsparingen():
    r = regn(hus(replace(TILLAEG, provenu_i_plan=False)))
    assert formue(r, 2028)[1] == pytest.approx(500_000 - pant(500_000))
    assert formue(r, 2027)[1] == 0


# ── T604: nedsparingslån ─────────────────────────────────────────────────────

def test_nedsparingslaan_gaelden_vokser_og_der_betales_intet():
    r = regn(hus(NED))
    assert [round(bolig(r, x).restgaeld, 2) for x in (2027, 2028, 2029)] == [106_000, 218_360, 231_461.6]
    assert bolig(r, 2027).ydelse == pytest.approx(0) and bolig(r, 2027).tilskrevet == pytest.approx(6_000)
    assert aar(r, 2027).renteudgifter == pytest.approx(6_000)                        # fradrag for tilskrevne renter
    assert aar(r, 2027).boligudgift == pytest.approx(aar(regn(HUS), 2027).boligudgift)
    assert udbetalt(r) > udbetalt(regn(HUS))


def test_nedsparingslaan_uroert():
    r = regn(hus(replace(NED, provenu_i_plan=False)))
    assert formue(r, 2027)[1] == pytest.approx(100_000 - pant(200_000))
    assert formue(r, 2028)[1] == pytest.approx(200_000 - pant(200_000))


def test_salg_indfrier_nedsparingslaanet():
    r = regn(hus(NED, salgsaar=2030))
    gaeld = bolig(r, 2030).restgaeld
    assert gaeld > 231_461
    assert bolig(r, 2030).provenu == pytest.approx(PROVENU - gaeld)


def test_forbehold():
    assert "FRIVAERDI_FORBEHOLD" in {a.kode for a in regn(hus(NED)).advarsler}
    assert "FRIVAERDI_FORBEHOLD" not in {a.kode for a in regn(HUS).advarsler}
