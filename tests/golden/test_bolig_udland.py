"""014g T303 og T306: boliger i udlandet i fremskrivningen (spec US6, scenarier 1–6; research-014g).

Inflation 0, satser 2026, kurs fra registret. Pensionist i Aarhus under nedslagsgrænsen.
"""
from dataclasses import replace

import pytest

from pensionskerne import Bolig, Laan, UgyldigtInput, beregn
from pensionskerne.register import valutakurser
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig import HUS, NUL, pensionist, yngre

SEK = valutakurser().kurser["SEK"]
EUR = valutakurser().kurser["EUR"]
SVENSK = Bolig(id="se", type="sommerhus", anvendelse="fritid", land="SE", valuta="SEK", navn="Sommerhus Sverige",
               ejendomsvaerdi=1_500_000, taxeringsvaerdi=1_000_000, vaerdi=2_500_000)
SPANSK = Bolig(id="es", type="sommerhus", anvendelse="fritid", land="andet", valuta="EUR",
               ejendomsvaerdi=1_000_000, lokal_skat_aar=1_000, vaerdi=200_000)
DANSK_FRITID = Bolig(id="dk2", type="sommerhus", anvendelse="fritid", ejendomsvaerdi=1_200_000, grundvaerdi=400_000)


def foerste(*boliger, profil=pensionist, antagelser=NUL):
    return beregn(profil(*boliger), antagelser, 2026, BEREGNINGSDATO).aar[0]


# ── T303: validering ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("bolig,felt", [
    (replace(SVENSK, land="NO"), "boliger[se].land"),
    (replace(SVENSK, valuta="EUR"), "boliger[se].valuta"),
    (replace(SVENSK, taxeringsvaerdi=None), "boliger[se].taxeringsvaerdi"),
    (replace(SVENSK, taxeringsvaerdi=-1), "boliger[se].taxeringsvaerdi"),
    (replace(SVENSK, type="ejerlejlighed"), "boliger[se].type"),      # bostadsrätt venter til 014h
    (replace(SPANSK, valuta="XYZ"), "boliger[es].valuta"),
    (replace(SPANSK, lokal_skat_aar=-1), "boliger[es].lokal_skat_aar"),
    (replace(HUS, valuta="SEK"), "boliger[hus].valuta"),
])
def test_ugyldige_udenlandske_boliger(bolig, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        foerste(bolig)
    assert fejl.value.felt == felt


# ── Scenarie 2: svensk fritidsbolig ──────────────────────────────────────────

def test_svensk_fritidsbolig():
    b = foerste(SVENSK).boliger[0]
    avgift = 7_500 * SEK
    dansk = 1_500_000 * 0.0051 - 2_000                      # pensionistnedslag for fritidsbolig
    assert b.udenlandsk_skat == pytest.approx(avgift)
    assert b.modregnet == pytest.approx(avgift)
    assert b.ejendomsvaerdiskat == pytest.approx(dansk - avgift)
    assert b.grundskyld == 0
    assert b.betalt == pytest.approx(dansk)                 # i alt den danske skat, når den svenske er lavere
    assert b.vaerdi == pytest.approx(2_500_000 * SEK) and b.frivaerdi == pytest.approx(2_500_000 * SEK)


# ── Scenarie 5: andet land og DBO-fritagelse ─────────────────────────────────

def test_andet_land_modregnes_hoejst_den_danske():
    b = foerste(SPANSK, profil=yngre).boliger[0]
    assert b.udenlandsk_skat == pytest.approx(1_000 * EUR)
    assert b.modregnet == pytest.approx(5_100) and b.ejendomsvaerdiskat == 0
    assert b.betalt == pytest.approx(1_000 * EUR)
    assert b.vaerdi == pytest.approx(200_000 * EUR)


def test_dbo_fritaget():
    b = foerste(replace(SPANSK, dbo_fritaget=True), profil=yngre).boliger[0]
    assert b.ejendomsvaerdiskat == 0 and b.modregnet == 0
    assert b.betalt == pytest.approx(1_000 * EUR)


# ── Scenarie 1 og 3: tre boliger og sameje ───────────────────────────────────

def test_tre_boliger_og_sameje():
    a = foerste(HUS, DANSK_FRITID, replace(SVENSK, ejerandel=0.5))
    assert [b.bolig_id for b in a.boliger] == ["hus", "dk2", "se"]
    se = a.boliger[2]
    hel = foerste(SVENSK).boliger[0]
    assert se.betalt == pytest.approx(hel.betalt * 0.5)
    assert se.frivaerdi == pytest.approx(hel.frivaerdi * 0.5)
    assert a.boligskat == pytest.approx(sum(b.betalt for b in a.boliger))


# ── Scenarie 6: lån i SEK ────────────────────────────────────────────────────

def test_laan_i_sek_omregnes_til_kroner():
    laan = Laan(id="l", type="fast", restgaeld=1_000_000, rente=0.03, bidragssats=0.0, restloebetid_aar=20)
    i_sek = beregn(pensionist(replace(SVENSK, laan=(laan,))), NUL, 2026, BEREGNINGSDATO)
    dansk = beregn(pensionist(replace(HUS, laan=(replace(laan, restgaeld=1_000_000 * SEK),))), NUL, 2026,
                   BEREGNINGSDATO)
    b = i_sek.aar[0].boliger[0]
    d = dansk.aar[0].boliger[0]
    assert (b.rente, b.afdrag, b.restgaeld) == pytest.approx((d.rente, d.afdrag, d.restgaeld))


# ── Prisudvikling: Sverige historisk (T314, produktejer 2026-12-07); andre lande følger inflationen ──
# Ændret golden case: før T314 fulgte også Sverige inflationen med "historisk" (beslutning 3). Nu bruger
# Sverige SCB's indeks (research-014g R307); andre lande end Danmark og Sverige følger stadig inflationen.

def test_sverige_er_historisk_og_andre_lande_foelger_inflationen():
    from pensionskerne import boligpris as bp
    hist = replace(NUL, boligpris="historisk")
    r = beregn(pensionist(HUS, replace(SVENSK, laen="12"), SPANSK), hist, 2026, BEREGNINGSDATO)
    assert set(r.prisudvikling) == {"hus", "se"}
    p = r.prisudvikling["se"]
    assert (p.land, p.omraade, p.omraade_navn, p.aarsag) == ("SE", "RIKS4", "Sydsverige", None)
    se = [a.boliger[1] for a in r.aar]
    for t, b in enumerate(se):
        assert b.vaerdi == pytest.approx(2_500_000 * SEK * bp.vaekstfaktor(p, t, "forventet"))
        assert b.vaerdi_lav <= b.vaerdi <= b.vaerdi_hoej
    es = [a.boliger[2] for a in r.aar]
    assert all(b.vaerdi_lav == b.vaerdi == b.vaerdi_hoej == pytest.approx(200_000 * EUR) for b in es)


def test_svensk_fritidsbolig_uden_laen_bruger_riket():
    r = beregn(pensionist(SVENSK), replace(NUL, boligpris="historisk"), 2026, BEREGNINGSDATO)
    assert (r.prisudvikling["se"].omraade, r.prisudvikling["se"].aarsag) == ("00", None)


def test_svensk_fritidsbolig_i_et_laen_uden_region_faar_aarsag_og_advarsel():
    r = beregn(pensionist(replace(SVENSK, laen="03")), replace(NUL, boligpris="historisk"), 2026, BEREGNINGSDATO)
    assert r.prisudvikling["se"].aarsag == "ikke_pr_laen"
    a = next(x for x in r.advarsler if x.kode == "BOLIGPRIS_FAA_HANDLER")
    assert "län" in a.besked and "Riket" in a.besked


def test_markeringer_for_sverige_med_historisk():
    r = beregn(pensionist(SVENSK), replace(NUL, boligpris="historisk"), 2026, BEREGNINGSDATO)
    flag = set(r.aar[0].flag)
    assert {"forenkling:udland_kurs_fast", "forenkling:udland_svensk_real_vaekst"} <= flag
    assert "forenkling:udland_foelger_inflation" not in flag
    assert "boligpriser_se.smaahus" in r.sporing_samlet or "boligpriser_se.fritid" in r.sporing_samlet


@pytest.mark.parametrize("bolig,felt", [
    (replace(SVENSK, laen="99"), "boliger[se].laen"),
    (replace(SPANSK, laen="12"), "boliger[es].laen"),
    (replace(HUS, laen="12"), "boliger[hus].laen"),
])
def test_ugyldigt_laen(bolig, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        foerste(bolig)
    assert fejl.value.felt == felt


def test_markeringer_for_udlandet():
    a = foerste(SVENSK)
    assert {"forenkling:udland_kurs_fast", "forenkling:udland_foelger_inflation"} <= set(a.flag)
    assert "valuta.kurser" in a.sporing


def test_danske_boliger_uaendrede():
    assert foerste(HUS).boliger[0].betalt == pytest.approx(12_240 - 6_000 + 4_800)
