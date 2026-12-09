"""014i, revision 2026-12-08: lånbarhed, pensionistlån, betal boligskatten, før du stopper og prioritetslån
(spec-014i US4–US6, FR-012–FR-014, SC-007–SC-008; research-014i R805–R808).

Kilder:
- Gældsfaktor = samlet gæld / bruttoindkomst. "Er kunden gået på pension, må gældsfaktoren maksimalt være 2, for at
  kunden kan få klassifikationen 2a", ellers 3,5. En "anseelig reel formue" kan opveje det, og det er ikke en
  kreditpolitik (Finanstilsynet, notat "Boliglån til ældre kunder", 16.8.2022). Over grænsen er status derfor
  "usikker", ikke "kan være svær at få".
- Rådighedsbeløbet med "en fast rente, der er 1 procentpoint højere end den aktuelle faste rente, dog minimum 4 pct.,
  og med afvikling af realkreditgæld over højst 30 år" (VEJ nr. 9299 af 20.4.2023 pkt. 1). Negativt rådighedsbeløb
  giver "kan være svær at få".
- Nedsparingslån vurderes på sikkerheden: udgangspunktet om fast rente og afdrag "kan dog fraviges ved lån til
  nedsparingsformål", når salgsprovenuet kan indfri lånet (notatet). Pensionistlån kræver ingen kreditvurdering,
  kun friværdi (014k).

Inflation og afkast 0, satser 2026, Aarhus.
"""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Aktiv, Antagelser, Bolig, Laan, Loen, Ordning, Pensionsprofil, beregn
from pensionskerne.boligstrategi import laanbarhed, sammenlign
from pensionskerne.model import Prioritetstilbud
from pensionskerne.register.opslag import Regelopslag
from tests.conftest import BEREGNINGSDATO

NUL = Antagelser(afkast_efter_pal=0.0, inflation=0.0)


def regn(profil, ant=NUL):
    return sammenlign(profil, ant, 2026, BEREGNINGSDATO)


def strategi(r, sid):
    return next(x for x in r.strategier if x.id == sid)


def hus(restgaeld, rente=0.04, **kw):
    return Bolig(id="hus", type="parcelhus", ejendomsvaerdi=4_000_000, grundvaerdi=1_200_000,
                 laan=(Laan(id="rk", type="fast", restgaeld=restgaeld, rente=rente, bidragssats=0.007,
                            restloebetid_aar=25),), **kw)


# Folkepensionist født 1956 med livsvarig pension på 3.000.000 kr. (ca. 180.000 kr. om året)
def pensionist(restgaeld, pension=3_000_000, **kw):
    return Pensionsprofil(foedselsdato=date(1956, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=20_000,
                          ordninger=(Ordning("liv", "livsvarig", pension, 67),), boliger=(hus(restgaeld, **kw),))


# Lønmodtager født 1962 med 600.000 kr. i løn til 67 år (2029), derefter folkepension og livsvarig pension
LOENMODTAGER = Pensionsprofil(
    foedselsdato=date(1962, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=20_000,
    loen=Loen(600_000, stop_alder=67), ordninger=(Ordning("liv", "livsvarig", 1_500_000, 67),),
    boliger=(hus(1_600_000),))


# ── FR-012: indikatoren ───────────────────────────────────────────────────────

def test_gaeldsfaktor_og_raadighed_regnes_efter_kilderne():
    profil = pensionist(400_000)
    res = beregn(profil, NUL, 2026, BEREGNINGSDATO)
    o = Regelopslag(2026, 2026, 0.0)
    l = laanbarhed(res, 2026, 0.04, o)
    a = res.aar[0]
    brutto = sum(k.brutto for k in a.kilder)
    gaeld = a.boliger[0].restgaeld
    assert l.pensionist and l.graense == 2
    assert l.gaeldsfaktor == pytest.approx(gaeld / brutto)
    stress = 0.05                                     # 4 % + 1 procentpoint
    ydelse = gaeld * stress / (1 - (1 + stress) ** -30)
    assert l.raadighed == pytest.approx(a.netto_i_alt - a.boliger[0].betalt - ydelse)


def test_rentestress_mindst_fire_procent():
    res = beregn(pensionist(400_000, ), NUL, 2026, BEREGNINGSDATO)
    o = Regelopslag(2026, 2026, 0.0)
    assert laanbarhed(res, 2026, 0.01, o).stressrente == pytest.approx(0.04)
    assert laanbarhed(res, 2026, 0.035, o).stressrente == pytest.approx(0.045)


# ── SC-007: en pensionist under og over gældsfaktor 2 ──────────────────────────

def test_pensionist_under_gaeldsfaktor_2_er_laanbar():
    l = strategi(regn(pensionist(250_000)), "afdragsfri_pension").laanbarhed
    assert l.pensionist and l.gaeldsfaktor < 2
    assert l.status == "laanbar"


def test_pensionist_over_gaeldsfaktor_2_er_usikker():
    l = strategi(regn(pensionist(700_000)), "afdragsfri_pension").laanbarhed
    assert l.pensionist and 2 < l.gaeldsfaktor
    assert l.raadighed >= 0
    assert l.status == "usikker"


def test_negativt_raadighedsbeloeb_er_svaert_og_ikke_robust():
    s = strategi(regn(pensionist(3_000_000, pension=500_000)), "afdragsfri_pension")
    assert s.laanbarhed.raadighed < 0
    assert s.laanbarhed.status == "svaer"
    assert s.robust is False


# ── SC-007: samme lån før og efter stop (foer_stop) ──────────────────────────

def test_afdragsfrihed_foer_stop_ser_bedre_ud_end_efter():
    r = regn(LOENMODTAGER)
    efter, foer = strategi(r, "afdragsfri_pension"), strategi(r, "foer_stop")
    assert (efter.laanbarhed.aar, foer.laanbarhed.aar) == (2029, 2028)
    assert efter.laanbarhed.pensionist and not foer.laanbarhed.pensionist
    assert foer.laanbarhed.gaeldsfaktor < efter.laanbarhed.gaeldsfaktor
    assert foer.laanbarhed.status == "laanbar"
    assert efter.laanbarhed.status != "laanbar"


def test_foer_stop_er_ikke_mulig_efter_stop():
    stoppet = replace(LOENMODTAGER, loen=Loen(600_000, stop_alder=64))
    s = strategi(regn(stoppet), "foer_stop")
    assert not s.mulig and "stoppet" in s.aarsag
    assert not strategi(regn(pensionist(700_000)), "foer_stop").mulig     # ingen løn


def test_nedsparing_vurderes_paa_sikkerheden():
    r = regn(LOENMODTAGER)
    n = strategi(r, "nedsparing")
    assert n.mulig and n.laanbarhed.status == "sikkerhed"


def test_uden_nyt_laan_ingen_indikator():
    r = regn(LOENMODTAGER)
    assert strategi(r, "behold").laanbarhed is None


# ── SC-008: pensionistlånet vinder ──────────────────────────────────────────────

def test_pensionistlaan_vinder_for_folkepensionisten():
    # Lånet er 65 % af værdien og afdragsfrit til 2040 (ingen nedsparing), og der er ingen bankopsparing (ingen
    # indfrielse). Afdragsfrihed kan være svær at få (negativt rådighedsbeløb med rentestress); pensionistlånet kræver
    # ingen kreditvurdering.
    p0 = pensionist(2_600_000, pension=300_000)
    h = p0.boliger[0]
    profil = replace(p0, boliger=(replace(h, laan=(replace(h.laan[0], afdragsfri_til_aar=2040),)),))
    r = regn(profil)
    p, b = strategi(r, "pensionistlaan"), strategi(r, "behold")
    assert not strategi(r, "nedsparing").mulig
    assert strategi(r, "afdragsfri_pension").laanbarhed.status == "svaer"
    assert r.bedste == "pensionistlaan"
    assert p.forskel > 0
    assert p.frivaerdi_85 < b.frivaerdi_85            # prisen: friværdien og arven falder
    assert p.laanbarhed.status == "uden_kreditvurdering"
    assert p.profil.boliger[0].pensionistlaan


def test_pensionistlaan_ikke_mulig_naar_det_er_valgt():
    s = strategi(regn(pensionist(250_000, pensionistlaan=True)), "pensionistlaan")
    assert not s.mulig and "allerede" in s.aarsag


# ── SC-008: betal boligskatten vinder (lavt afkast, ingen fradrag for renten på 2,16 %) ──

# Født 1964, sælger huset i 2030 og har 400.000 kr. i banken uden afkast. Realkreditlånet er afdragsfrit med 1 % rente,
# så det koster mindre end boligskattegælden (2,16 % uden fradrag, 014k).
BOLIGSKAT = Pensionsprofil(
    foedselsdato=date(1964, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=20_000,
    loen=Loen(500_000, stop_alder=67), ordninger=(Ordning("liv", "livsvarig", 1_500_000, 67),),
    opsparing=(Aktiv("bank", 400_000),),
    boliger=(Bolig(id="hus", type="parcelhus", ejendomsvaerdi=4_000_000, grundvaerdi=1_200_000,
                   indefrysning_aar=3_000, indefrosset_gaeld=250_000, salgsaar=2030, salgspris=4_000_000,
                   salgsomkostninger=100_000, husleje_maaned=10_000,
                   laan=(Laan(id="rk", type="fast", restgaeld=500_000, rente=0.01, bidragssats=0.005,
                              restloebetid_aar=25, afdragsfri_til_aar=2035),)),))


def test_betal_boligskat_vinder_ved_lavt_afkast():
    r = regn(BOLIGSKAT)
    s = strategi(r, "betal_boligskat")
    assert r.bedste == "betal_boligskat"
    assert s.forskel > 0
    hus_efter = s.profil.boliger[0]
    assert (hus_efter.indefrosset_gaeld or 0) < 250_000 or hus_efter.indefrysning_stop_aar == 2026
    assert s.laanbarhed is None


def test_betal_boligskat_ikke_mulig_uden_boligskattegaeld():
    s = strategi(regn(pensionist(250_000)), "betal_boligskat")
    assert not s.mulig


# ── FR-013: prioritetslån med borgerens tilbud ──────────────────────────────

def test_prioritet_vises_kun_med_et_tilbud():
    assert all(s.id != "prioritet" for s in regn(LOENMODTAGER).strategier)


def test_prioritetslaan_med_tilbuddet():
    tilbud = Prioritetstilbud(rente=0.03, loebetid_aar=20, afdragsfri_aar=5, gebyr=20_000)
    profil = replace(LOENMODTAGER, boliger=(replace(LOENMODTAGER.boliger[0], prioritetstilbud=tilbud),))
    s = strategi(regn(profil), "prioritet")
    assert s.mulig
    (laan,) = s.profil.boliger[0].laan
    assert (laan.type, laan.rente, laan.bidragssats, laan.restloebetid_aar) == ("bank", 0.03, 0.0, 20)
    assert laan.restgaeld == pytest.approx(1_600_000 + 20_000)
    assert laan.afdragsfri_til_aar == 2030
    assert s.laanbarhed.aar == 2026 and s.laanbarhed.stressrente == pytest.approx(0.04)
