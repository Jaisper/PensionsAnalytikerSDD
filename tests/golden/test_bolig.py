"""014a T003 og T008: boliger i fremskrivningen. Boligskatterne pr. år står på `Aarsresultat`;
hovedtallet og det disponible beløb er uændrede (FR-007, SC-001).

Inflation og satsregulering 0, så satserne er 2026-satserne hvert år. Parcelhus i Aarhus med
ejendomsværdi 3.000.000 og grundværdi 1.000.000 kr.:
  ejendomsværdiskat 2.400.000 × 5,1 ‰ = 12.240 (ESL §§ 13, 22); grundskyld 800.000 × 6,00 ‰ = 4.800 (§ 28).
"""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Antagelser, Bolig, Loen, Partner, Pensionsprofil, UgyldigtInput, beregn
from pensionskerne.register.opslag import Regelopslag
from pensionskerne.regler.ejendomsskat import pensionistnedslag
from tests.conftest import BEREGNINGSDATO

NUL = Antagelser(afkast_efter_pal=0.0, inflation=0.0)
HUS = Bolig(id="hus", type="parcelhus", ejendomsvaerdi=3_000_000, grundvaerdi=1_000_000)
O = Regelopslag(2026, 2026, 0.0)


def pensionist(*boliger, **kw):
    kw = {"atp_aarlig": 15_000, **kw}
    return Pensionsprofil(foedselsdato=date(1958, 2, 1), civilstand="enlig", kommune="aarhus", boliger=boliger, **kw)


def yngre(*boliger, **kw):
    return Pensionsprofil(foedselsdato=date(1970, 5, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=15_000,
                          loen=Loen(aarlig=500_000, stop_alder=60), boliger=boliger, **kw)


def nedslagsindkomst(a) -> float:
    return a.personlig_indkomst + a.kapitalindkomst + a.aktieindkomst


# ── SC-001 og FR-007 ─────────────────────────────────────────────────────────

def test_uden_boliger_er_alt_uaendret():
    uden = beregn(pensionist(), NUL, 2026, BEREGNINGSDATO)
    assert all(a.boliger == () and a.boligskat == 0 for a in uden.aar)


def test_boliger_aendrer_hverken_hovedtal_eller_disponibel():
    uden = beregn(pensionist(), NUL, 2026, BEREGNINGSDATO)
    med = beregn(pensionist(HUS), NUL, 2026, BEREGNINGSDATO)
    assert [a.disponibel for a in med.aar] == [a.disponibel for a in uden.aar]
    assert [j.jaevn for j in med.jaevn.aar] == [j.jaevn for j in uden.jaevn.aar]


# ── T008: skatterne pr. år ───────────────────────────────────────────────────

def test_pensionist_under_graensen_faar_fuldt_nedslag():
    a = beregn(pensionist(HUS), NUL, 2026, BEREGNINGSDATO).aar[0]
    assert nedslagsindkomst(a) < 239_800
    b = a.boliger[0]
    assert (b.bolig_id, b.ejendomsvaerdiskat, b.pensionistnedslag, b.grundskyld) == ("hus", 6_240, 6_000, 4_800)
    assert a.boligskat == pytest.approx(12_240 - 6_000 + 4_800)


def test_pensionistnedslaget_bruger_aarets_indkomst():
    rig = pensionist(HUS, atp_aarlig=100_000)
    a = beregn(rig, NUL, 2026, BEREGNINGSDATO).aar[0]
    forventet = pensionistnedslag("helaar", nedslagsindkomst(a), False, O)
    assert 0 < forventet < 6_000
    assert a.boliger[0].pensionistnedslag == pytest.approx(forventet)


def test_ingen_pensionistnedslag_foer_folkepensionsalderen():
    res = beregn(yngre(HUS), NUL, 2026, BEREGNINGSDATO)
    for a in res.aar:
        nedslag = a.boliger[0].pensionistnedslag
        if a.alder < res.folkepensionsalder:
            assert nedslag == 0 and a.boligskat == pytest.approx(17_040)
        else:
            assert nedslag > 0


def test_ejerandel_halverer_skatten():
    hel = beregn(pensionist(HUS), NUL, 2026, BEREGNINGSDATO).aar[0]
    halv = beregn(pensionist(replace(HUS, ejerandel=0.5)), NUL, 2026, BEREGNINGSDATO).aar[0]
    assert halv.boligskat == pytest.approx(hel.boligskat / 2)


def test_aegtefaelle_paa_folkepension_giver_nedslag_med_samlet_indkomst():
    partner = Partner(foedselsdato=date(1958, 2, 1), nedslagsindkomst_pr_aar={2026: 300_000})
    profil = replace(yngre(HUS), civilstand="gift", partner=partner)
    a = beregn(profil, NUL, 2026, BEREGNINGSDATO).aar[0]
    assert a.alder < 67
    forventet = pensionistnedslag("helaar", nedslagsindkomst(a) + 300_000, True, O)
    assert a.boliger[0].pensionistnedslag == pytest.approx(forventet)


def test_fritidsbolig_faar_det_lille_nedslag():
    sommerhus = Bolig(id="sh", type="sommerhus", anvendelse="fritid", ejendomsvaerdi=2_000_000)
    a = beregn(pensionist(HUS, sommerhus), NUL, 2026, BEREGNINGSDATO).aar[0]
    sh = next(b for b in a.boliger if b.bolig_id == "sh")
    assert sh.pensionistnedslag == 2_000
    assert sh.ejendomsvaerdiskat == pytest.approx(1_600_000 * 0.0051 - 2_000)


def test_1998_og_rabat():
    gammel = replace(HUS, erhvervet_senest_1998=True, skatterabat=1_000)
    b = beregn(pensionist(gammel), NUL, 2026, BEREGNINGSDATO).aar[0].boliger[0]
    # 12.240 − 3.600 (§§ 23–24) − 6.000 (§ 25) + 4.800 − 1.000
    assert b.nedslag_1998 == 3_600
    assert b.betalt == pytest.approx(12_240 - 3_600 - 6_000 + 4_800 - 1_000)


def test_vurderingen_foelger_inflationen():
    ant = Antagelser(afkast_efter_pal=0.0, inflation=0.02)
    res = beregn(yngre(HUS), ant, 2026, BEREGNINGSDATO)
    a0, a1 = res.aar[0], res.aar[1]
    assert a1.boliger[0].ejendomsvaerdi == pytest.approx(3_000_000 * 1.02)
    assert a0.boliger[0].ejendomsvaerdi == 3_000_000
    assert a1.boligskat == pytest.approx(a0.boligskat * 1.02)
    assert "forenkling:bolig_vurdering_foelger_inflation" in a0.flag


# ── T007: indefrysning over tre år (SC-002) ──────────────────────────────────

def test_indefrysning_over_tre_aar():
    frys = replace(HUS, indefrysning_aar=1_000, indefrosset_gaeld=10_000)
    res = beregn(pensionist(frys), NUL, 2026, BEREGNINGSDATO)
    # Renten af hovedstolen, ingen renters rente (ESL § 61, stk. 1). Golden case ændret 2026-12-09 fra 13.727,36
    # (rentes rente) til 13.712,80 (research-014v R1006).
    gaeld = hovedstol = 10_000
    for a in res.aar[:3]:
        b = a.boliger[0]
        gaeld += hovedstol * 0.0216 + 1_000
        hovedstol += 1_000
        assert b.indefrosset == 1_000
        assert b.indefrosset_gaeld == pytest.approx(gaeld)
        assert b.betalt == pytest.approx(12_240 - 6_000 + 4_800 - 1_000)
    assert res.aar[2].boliger[0].indefrosset_gaeld == pytest.approx(13_712.80, abs=0.01)


def test_indefrysning_under_bagatelgraensen_laanes_ikke():
    frys = replace(HUS, indefrysning_aar=300)
    b = beregn(pensionist(frys), NUL, 2026, BEREGNINGSDATO).aar[0].boliger[0]
    assert b.indefrosset == 0 and b.indefrosset_gaeld == 0


def test_indefrysningen_foelger_skattens_stigning():
    # Skatten før pensionistnedslag stiger med inflationen; forskelsbeløbet stiger med samme kronebeløb.
    ant = Antagelser(afkast_efter_pal=0.0, inflation=0.02)
    frys = replace(HUS, indefrysning_aar=1_000)
    res = beregn(yngre(frys), ant, 2026, BEREGNINGSDATO)
    stigning = (12_240 + 4_800) * 0.02
    assert res.aar[1].boliger[0].indefrosset == pytest.approx(1_000 + stigning)


# ── T003: validering ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("boliger,felt", [
    ((HUS, replace(HUS, id="hus2")), "boliger[hus2].anvendelse"),
    ((HUS, HUS), "boliger[hus]"),
    ((replace(HUS, ejerandel=0),), "boliger[hus].ejerandel"),
    ((replace(HUS, ejerandel=1.2),), "boliger[hus].ejerandel"),
    ((replace(HUS, ejendomsvaerdi=-1),), "boliger[hus].ejendomsvaerdi"),
    ((replace(HUS, skatterabat=-1),), "boliger[hus].skatterabat"),
    ((replace(HUS, land="NO"),), "boliger[hus].land"),          # 014g: kun DK, SE og "andet"
    ((replace(HUS, type="slot"),), "boliger[hus].type"),
    ((replace(HUS, kommune="Atlantis"),), "boliger[hus].kommune"),
])
def test_ugyldige_boliger_giver_fejl_ved_feltet(boliger, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        beregn(pensionist(*boliger), NUL, 2026, BEREGNINGSDATO)
    assert fejl.value.felt == felt


def test_sporingen_viser_satserne():
    a = beregn(pensionist(HUS), NUL, 2026, BEREGNINGSDATO).aar[0]
    assert {"ejendom.evs.sats", "ejendom.pensionistnedslag.helaar", "grundskyld.aarhus"} <= set(a.sporing)


# ── FR-003: værdi og friværdi; advarsler, når rabat og indefrysning ikke er oplyst ──

def test_vaerdi_og_frivaerdi():
    hus = replace(HUS, vaerdi=4_000_000, ejerandel=0.5, indefrysning_aar=1_000, indefrosset_gaeld=10_000)
    b = beregn(pensionist(hus), NUL, 2026, BEREGNINGSDATO).aar[0].boliger[0]
    assert b.vaerdi == 4_000_000 and b.ejerandel == 0.5
    # din andel af værdien minus din andel af den indefrosne gæld
    assert b.frivaerdi == pytest.approx(2_000_000 - b.indefrosset_gaeld)


def test_uden_skoen_er_vaerdien_ejendomsvaerdien():
    b = beregn(pensionist(HUS), NUL, 2026, BEREGNINGSDATO).aar[0].boliger[0]
    assert b.vaerdi == 3_000_000


def test_advarsler_naar_rabat_og_indefrysning_ikke_er_oplyst():
    koder = {a.kode for a in beregn(pensionist(HUS), NUL, 2026, BEREGNINGSDATO).advarsler}
    assert {"BOLIG_RABAT_UKENDT", "BOLIG_INDEFRYSNING_UKENDT"} <= koder
    oplyst = replace(HUS, skatterabat=0, indefrysning_aar=0)
    koder = {a.kode for a in beregn(pensionist(oplyst), NUL, 2026, BEREGNINGSDATO).advarsler}
    assert not koder & {"BOLIG_RABAT_UKENDT", "BOLIG_INDEFRYSNING_UKENDT"}
