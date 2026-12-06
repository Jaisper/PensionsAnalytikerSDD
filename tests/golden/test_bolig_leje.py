"""014f T503–T505: lejebolig og boligydelse i fremskrivningen (spec US5; research-014f).

Inflation og afkast 0, satser 2026. Pensionist født 1958 i Aarhus (folkepension fra 2025) med ATP. Lejebolig med
husleje 6.000 kr. om måneden uden forbrug og 60 m². Boligydelsen regnes af husstandsindkomsten uden ældrecheck og
mediecheck (LBK 995 § 8, stk. 1) og er skattefri (LL § 7 F).
"""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Bolig, Ordning, Partner, Pensionsprofil, UgyldigtInput, beregn
from pensionskerne.regler.boligydelse import boligudgift, boligydelse, formuetillaeg
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig import HUS, NUL, O, pensionist, yngre
from tests.golden.test_bolig_salg import aar, bolig, regn, udbetalt

LEJE = Bolig(id="leje", type="leje", ejendomsvaerdi=0, husleje_maaned=6_000, areal_m2=60)


def ydelse(res, kalenderaar):
    return sum(k.brutto for k in aar(res, kalenderaar).kilder if k.type == "boligydelse")


def husstandsindkomst(a):
    checks = sum(k.brutto for k in a.kilder if k.type in ("aeldrecheck", "mediecheck"))
    return a.personlig_indkomst - checks + max(0.0, a.nettokapitalindkomst) + a.aktieindkomst


# ── T503: validering ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("b,felt", [
    (replace(LEJE, husleje_maaned=None), "boliger[leje].husleje_maaned"),
    (replace(LEJE, husleje_maaned=0), "boliger[leje].husleje_maaned"),
    (replace(LEJE, areal_m2=None), "boliger[leje].areal_m2"),
    (replace(LEJE, areal_m2=0), "boliger[leje].areal_m2"),
    (replace(LEJE, ejendomsvaerdi=1_000_000), "boliger[leje].ejendomsvaerdi"),
    (replace(LEJE, anvendelse="fritid"), "boliger[leje].anvendelse"),
    (replace(LEJE, salgsaar=2030), "boliger[leje].salgsaar"),
    (replace(HUS, salgsaar=2030, husleje_maaned=6_000, areal_m2=-1), "boliger[hus].areal_m2"),
])
def test_ugyldig_lejebolig(b, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        regn(b)
    assert fejl.value.felt == felt


def test_lejebolig_og_ejerbolig_er_to_helaarsboliger():
    with pytest.raises(UgyldigtInput) as fejl:
        regn(HUS, LEJE)
    assert fejl.value.felt == "boliger[leje].anvendelse"


# ── T504: boligydelsen ───────────────────────────────────────────────────────

def test_uden_leje_er_alt_uaendret():
    a, b = regn(), regn(HUS)
    assert ydelse(a, 2030) == ydelse(b, 2030) == 0


def test_lejer_med_lav_pension_faar_boligydelse():
    r = regn(LEJE)
    a = aar(r, 2030)
    forventet = boligydelse(boligudgift(72_000, 60, 1, O), husstandsindkomst(a), O)
    assert forventet > 0
    assert ydelse(r, 2030) == pytest.approx(forventet)
    k = next(k for k in a.kilder if k.type == "boligydelse")
    assert k.skat == 0 and k.netto == k.brutto                      # skattefri
    # Den skattefri ydelse hæver det faste beløb; huslejen er en boligudgift
    assert udbetalt(r) == pytest.approx(udbetalt(regn()) + sum(ydelse(r, x.kalenderaar) for x in r.aar), abs=50)
    assert bolig(r, 2030, "leje").husleje == pytest.approx(72_000)
    assert a.boligudgift == pytest.approx(72_000)


def test_boligydelsen_falder_naar_pensionen_stiger():
    lav = regn(LEJE)
    hoej = beregn(pensionist(LEJE, ordninger=(Ordning("liv", "livsvarig", 1_000_000, 68),)), NUL, 2026, BEREGNINGSDATO)
    assert 0 < ydelse(hoej, 2030) < ydelse(lav, 2030)


def test_areal_over_65_m2_nedsaetter_boligudgiften():
    stor = regn(replace(LEJE, areal_m2=90))
    a = aar(stor, 2030)
    assert ydelse(stor, 2030) == pytest.approx(boligydelse(72_000 * 65 / 90, husstandsindkomst(a), O))


def test_formuetillaeg():
    r = beregn(pensionist(LEJE, likvid_formue=1_560_300), NUL, 2026, BEREGNINGSDATO)
    a = aar(r, 2030)
    assert formuetillaeg(1_560_300, O) == pytest.approx(50_000)
    assert ydelse(r, 2030) == pytest.approx(boligydelse(72_000, husstandsindkomst(a) + 50_000, O))
    assert ydelse(r, 2030) < ydelse(regn(LEJE), 2030)


def test_ingen_boligydelse_foer_folkepensionen():
    r = beregn(yngre(LEJE), NUL, 2026, BEREGNINGSDATO)
    fp = 1970 + 69                                                    # folkepensionsalder 69 for årgang 1970
    assert all(ydelse(r, x.kalenderaar) == 0 for x in r.aar if x.kalenderaar < fp)
    assert bolig(r, 2027, "leje").husleje == pytest.approx(72_000)    # huslejen er der fra i dag


def test_leje_efter_salg_giver_boligydelse_fra_aaret_efter():
    r = regn(replace(HUS, salgsaar=2030, husleje_maaned=6_000, areal_m2=60))
    assert ydelse(r, 2030) == 0
    # Provenuet (ca. 2,9 mio.) giver et stort formuetillæg, så ydelsen kan være 0; reglen skal stadig køres.
    a = aar(r, 2032)
    assert ydelse(r, 2032) == pytest.approx(boligydelse(72_000, husstandsindkomst(a) + formuetillaeg(
        a.detaljer.formue_primo or 0.0, O), O))


def test_par_deler_boligydelsen_efter_andelen():
    partner = Partner(foedselsdato=date(1958, 6, 1))
    leje = replace(LEJE, ejerandel=0.5, areal_m2=80)
    p = Pensionsprofil(foedselsdato=date(1958, 2, 1), civilstand="gift", kommune="aarhus", atp_aarlig=15_000,
                       boliger=(leje,), partner=partner)
    r = beregn(p, NUL, 2026, BEREGNINGSDATO)
    a = aar(r, 2030)
    hele = boligydelse(boligudgift(72_000, 80, 2, O), husstandsindkomst(a), O)   # partneren uden indkomst
    assert hele > 0
    assert ydelse(r, 2030) == pytest.approx(hele * 0.5)
    assert bolig(r, 2030, "leje").husleje == pytest.approx(36_000)


# ── T505: optimeringen ser boligydelsen (US5 scenarie 2) ─────────────────────

def test_optimeringens_maal_indregner_boligydelsen():
    """Målet er det faste beløb efter boligudgifter (FR-007). Med en lejebolig falder det med huslejen minus
    boligydelsen, så "Find bedste plan" vejer udbetalinger, der mindsker ydelsen."""
    from pensionskerne.optimering import optimer
    ordninger = (Ordning("r", "ratepension", 1_500_000, 64, udbetaling_aar=10),
                 Ordning("a", "aldersopsparing", 300_000, 64))

    def maal(*boliger):
        p = Pensionsprofil(foedselsdato=date(1962, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=15_000,
                           ordninger=ordninger, boliger=boliger)
        return optimer(p, NUL, 2026, BEREGNINGSDATO).udgangspunkt_maaned

    uden, med = maal(), maal(LEJE)
    assert uden - 6_000 < med < uden
