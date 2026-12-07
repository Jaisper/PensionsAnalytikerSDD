"""014h T701–T703: andelsboligen (research-014h R701–R704a; spec Session 2026-12-07).

Inflation og afkast 0, satser 2026. Pensionist født 1958 i Aarhus. Andelen er 1.500.000 kr. værd, og
boligafgiften er 5.000 kr. pr. måned = 60.000 kr. om året.
"""
from dataclasses import replace

import pytest

from pensionskerne import Antagelser, Bolig, Laan, UgyldigtInput, beregn
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig import NUL, pensionist
from tests.golden.test_bolig_salg import aar, aeldrecheck, bolig, formue, regn

ANDEL = Bolig(id="andel", type="andel", ejendomsvaerdi=1_500_000, boligafgift_maaned=5_000)
BANKLAAN = Laan(id="l", type="bank", restgaeld=300_000, rente=0.05, bidragssats=0.0, restloebetid_aar=20)


def koder(res):
    return {a.kode for a in res.advarsler}


# ── T701: validering ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("andel,felt", [
    (replace(ANDEL, grundvaerdi=100_000), "boliger[andel].grundvaerdi"),
    (replace(ANDEL, anvendelse="fritid"), "boliger[andel].anvendelse"),
    (replace(ANDEL, land="SE", valuta="SEK"), "boliger[andel].land"),
    (replace(ANDEL, erhvervet_senest_1998=True), "boliger[andel].erhvervet_senest_1998"),
    (replace(ANDEL, skatterabat=1_000), "boliger[andel].skatterabat"),
    (replace(ANDEL, indefrysning_aar=1_000), "boliger[andel].indefrysning_aar"),
    (replace(ANDEL, boligafgift_maaned=-1), "boliger[andel].boligafgift_maaned"),
    (replace(ANDEL, laan=(replace(BANKLAAN, type="fast"),)), "boliger[andel].laan[l].type"),
    (replace(ANDEL, laan=(Laan(id="l", type="nedsparing", restgaeld=0, rente=0.05, bidragssats=0.0,
                               restloebetid_aar=1, optaget_aar=2027, udbetaling_aar=50_000,
                               udbetaling_antal_aar=5),)), "boliger[andel].laan[l].type"),
])
def test_ugyldig_andel(andel, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        regn(andel)
    assert fejl.value.felt == felt


def test_boligafgift_kun_for_andel():
    with pytest.raises(UgyldigtInput) as fejl:
        regn(Bolig(id="hus", type="parcelhus", ejendomsvaerdi=3_000_000, boligafgift_maaned=1_000))
    assert fejl.value.felt == "boliger[hus].boligafgift_maaned"


# ── T702: skat, boligafgift og værdi ─────────────────────────────────────────

def test_ingen_boligskat_og_boligafgiften_er_en_boligudgift():
    r = regn(ANDEL)
    b, a = bolig(r, 2026, "andel"), aar(r, 2026)
    assert (b.ejendomsvaerdiskat, b.grundskyld, b.pensionistnedslag, b.betalt) == (0, 0, 0, 0)
    assert b.boligafgift == pytest.approx(60_000)
    assert a.boligskat == 0 and a.boligudgift == pytest.approx(60_000)
    assert b.vaerdi == pytest.approx(1_500_000) and b.frivaerdi == pytest.approx(1_500_000)


def test_hovedtallet_og_aeldrechecken_er_uaendrede():
    uden, med = regn(), regn(ANDEL)
    assert [a.disponibel for a in med.aar] == [a.disponibel for a in uden.aar]
    assert [aeldrecheck(med, k) for k in range(2026, 2040)] == [aeldrecheck(uden, k) for k in range(2026, 2040)]
    assert aeldrecheck(med, 2026) > 0          # andelsværdien er ikke likvid formue (PSL § 14 b, stk. 2)


def test_vaerdi_og_afgift_foelger_inflationen_ogsaa_med_historisk_prisudvikling():
    ant = Antagelser(afkast_efter_pal=0.0, inflation=0.02, boligpris="historisk")
    r = beregn(pensionist(ANDEL), ant, 2026, BEREGNINGSDATO)
    b = bolig(r, 2036, "andel")
    assert b.vaerdi == pytest.approx(1_500_000 * 1.02 ** 10)
    assert b.vaerdi_lav == pytest.approx(b.vaerdi) and b.vaerdi_hoej == pytest.approx(b.vaerdi)
    assert b.boligafgift == pytest.approx(60_000 * 1.02 ** 10)
    assert "andel" not in r.prisudvikling


def test_andelen_har_et_forbehold():
    r = regn(ANDEL)
    assert "ANDEL_FORBEHOLD" in koder(r)
    assert "forenkling:andel_foelger_inflation" in r.aar[0].flag
    assert "ANDEL_FORBEHOLD" not in koder(regn(Bolig(id="hus", type="parcelhus", ejendomsvaerdi=3_000_000)))


# ── Lån ──────────────────────────────────────────────────────────────────────

def test_banklaan_i_andelen_giver_ydelse_og_fradrag():
    uden, med = regn(ANDEL), regn(replace(ANDEL, laan=(BANKLAAN,)))
    b = bolig(med, 2026, "andel")
    assert b.rente == pytest.approx(15_000, rel=0.02) and b.restgaeld > 0   # af den faldende restgæld i året
    assert aar(med, 2026).renteudgifter > aar(uden, 2026).renteudgifter
    assert aar(med, 2026).boligudgift == pytest.approx(60_000 + b.ydelse)


def test_tillaegslaan_i_andelen_har_ingen_belaaningsgraense():
    laan = replace(BANKLAAN, restgaeld=1_400_000, optaget_aar=2027)        # 93 % af andelens værdi
    r = regn(replace(ANDEL, laan=(laan,)))
    assert bolig(r, 2027, "andel").laanepenge == pytest.approx(1_400_000)
    assert "FRIVAERDI_FORBEHOLD" in koder(r)


# ── Salg og køb ──────────────────────────────────────────────────────────────

def test_salg_af_andelen_uden_salgsomkostninger():
    r = regn(replace(ANDEL, salgsaar=2030, provenu_i_plan=False))
    assert bolig(r, 2030, "andel").provenu == pytest.approx(1_500_000)
    assert formue(r, 2031)[1] == pytest.approx(1_500_000)
    assert bolig(r, 2031, "andel") is None


def test_egne_salgsomkostninger():
    r = regn(replace(ANDEL, salgsaar=2030, salgsomkostninger=20_000))
    assert bolig(r, 2030, "andel").provenu == pytest.approx(1_480_000)


def test_koeb_af_andel_uden_skoedeafgift():
    hus = Bolig(id="hus", type="parcelhus", ejendomsvaerdi=3_000_000, grundvaerdi=1_000_000, salgsaar=2030)
    ny = replace(ANDEL, koebsaar=2031, koebspris=1_200_000)
    r = regn(hus, ny)
    assert bolig(r, 2031, "andel").koebt == pytest.approx(1_200_000)
    med_laan = regn(hus, replace(ny, laan=(BANKLAAN,)))
    assert bolig(med_laan, 2031, "andel").koebt == pytest.approx(1_200_000 + 1_825 + 0.0125 * 300_000 - 300_000)

