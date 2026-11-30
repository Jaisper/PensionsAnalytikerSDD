"""Feature 042 T001–T002 — opdelt ratepension: én ordning delt i 2–3 delordninger med hver sit forløb (PBL § 41,
stk. 1, nr. 3 og § 11 A; specs/042-opdelt-ratepension/research.md). Afkast 0, så raterne er håndregnede: saldo
divideret med antal år (`rateplan`, § 11 A). Skatten regnes af summen, fordi delordningerne er almindelige
ordninger i samme år."""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Antagelser, Ordning, Pensionsprofil, UgyldigtInput, beregn
from pensionskerne.model import Delordning
from tests.conftest import BEREGNINGSDATO

ANT = Antagelser(afkast_efter_pal=0.0, inflation=0.0)
MIO10 = 10_000_000
# Født 1964: 62 år på beregningsdatoen.
PROFIL = Pensionsprofil(foedselsdato=date(1964, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=15_000,
                        ordninger=(Ordning("rate", "ratepension", MIO10, 63, oprettet=date(2010, 1, 1),
                                           udbetaling_aar=10),))


def delt(*dele, **felter):
    o = replace(PROFIL.ordninger[0], opdeling=tuple(Delordning(*d) for d in dele), **felter)
    return replace(PROFIL, ordninger=(o,))


def regn(profil, ant=ANT):
    return beregn(profil, ant, 2026, BEREGNINGSDATO)


def rater(res):
    """Ratepensionens brutto pr. alder, summeret over delordningerne."""
    ud = {}
    for a in res.aar:
        for k in a.kilder:
            if k.kilde_id.startswith("rate"):
                ud[a.alder] = ud.get(a.alder, 0.0) + k.brutto
    return {alder: round(x, 6) for alder, x in ud.items() if x}


def test_ingen_opdeling_er_uaendret():
    assert PROFIL.ordninger[0].opdeling == ()
    res = regn(PROFIL)
    assert rater(res) == {alder: 1_000_000 for alder in range(63, 73)}


def test_samme_forloeb_giver_samme_resultat():
    # SC-002: to halvdele med samme start og varighed er den uopdelte ordning (inden for 1 kr. pr. år).
    hel, halv = regn(PROFIL), regn(delt((0.5, 63, 10), (0.5, 63, 10)))
    assert [a.alder for a in hel.aar] == [a.alder for a in halv.aar]
    for x, y in zip(hel.aar, halv.aar):
        assert y.netto_i_alt == pytest.approx(x.netto_i_alt, abs=1)
    assert [j.jaevn for j in halv.jaevn.aar] == pytest.approx([j.jaevn for j in hel.jaevn.aar], abs=1)


def test_stafet():
    # 50/50 i 63–72 og 73–82: 5 mio. / 10 år = 500.000 kr. om året i 20 år.
    assert rater(regn(delt((0.5, 63, 10), (0.5, 73, 10)))) == {alder: 500_000 for alder in range(63, 83)}


def test_pause():
    # 40/60 i 63–72 og 76–85: 400.000 i 10 år, intet som 73–75-årig, så 600.000 i 10 år.
    r = rater(regn(delt((0.4, 63, 10), (0.6, 76, 10))))
    assert r == {**{a: 400_000 for a in range(63, 73)}, **{a: 600_000 for a in range(76, 86)}}


def test_overlap_og_skat_af_summen():
    # 50/50 i 63–72 og 66–80 (15 år): 500.000 + 333.333,33 som 66–72-årig.
    res = regn(delt((0.5, 63, 10), (0.5, 66, 15)))
    r = rater(res)
    assert r[63] == 500_000 and r[66] == pytest.approx(500_000 + 5_000_000 / 15)
    assert r[73] == pytest.approx(5_000_000 / 15) and 81 not in r
    # Skatten af summen: det samme som to selvstændige ordninger.
    to = replace(PROFIL, ordninger=(Ordning("rate#1", "ratepension", MIO10 / 2, 63, oprettet=date(2010, 1, 1), udbetaling_aar=10),
                                    Ordning("rate#2", "ratepension", MIO10 / 2, 66, oprettet=date(2010, 1, 1), udbetaling_aar=15)))
    for x, y in zip(regn(to).aar, res.aar):
        assert y.skat_i_alt == pytest.approx(x.skat_i_alt, abs=1e-6)


def test_tre_delordninger():
    r = rater(regn(delt((0.3, 63, 10), (0.3, 73, 10), (0.4, 70, 12))))
    assert r[63] == 300_000 and r[70] == pytest.approx(300_000 + 4_000_000 / 12)
    assert r[73] == pytest.approx(300_000 + 4_000_000 / 12)


def test_delordningerne_vises_med_kilden():
    res = regn(delt((0.5, 63, 10), (0.5, 73, 10)))
    ider = {k.kilde_id for a in res.aar for k in a.kilder if k.kilde_id.startswith("rate")}
    assert ider == {"rate#1", "rate#2"}


def test_forbehold_om_selskabet():
    assert any(a.kode == "OPDELING_TJEK_SELSKAB" for a in regn(delt((0.5, 63, 10), (0.5, 73, 10))).advarsler)
    assert not any(a.kode == "OPDELING_TJEK_SELSKAB" for a in regn(PROFIL).advarsler)


def test_indbetaling_fordeles_efter_andel_som_forenkling():
    flag = "forenkling:opdeling_indbetaling_efter_andel"
    p = delt((0.5, 63, 10), (0.5, 73, 10), aarlig_indbetaling=20_000)
    assert any(flag in a.flag for a in regn(p).aar)
    assert not any(flag in a.flag for a in regn(delt((0.5, 63, 10), (0.5, 73, 10))).aar)


def test_stopalderen_er_den_foerste_delordnings():
    # Ordningens egen start (63) bruges ikke, når den er delt: første forløb begynder som 65-årig.
    res = regn(delt((0.5, 65, 10), (0.5, 75, 10)))
    assert res.aar[0].alder == 65


# ── Validering (T002) ─────────────────────────────────────────────────────────────

def fejl(profil):
    with pytest.raises(UgyldigtInput) as e:
        regn(profil)
    return e.value.felt


def test_andelene_skal_summere_til_100():
    assert fejl(delt((0.5, 63, 10), (0.4, 73, 10))) == "ordninger[rate].opdeling"


def test_mindst_to_og_hoejst_tre():
    assert fejl(delt((1.0, 63, 10))) == "ordninger[rate].opdeling"
    assert fejl(delt(*[(0.25, 63, 10)] * 4)) == "ordninger[rate].opdeling"


def test_andele_er_positive():
    assert fejl(delt((1.2, 63, 10), (-0.2, 73, 10))) == "ordninger[rate].opdeling"


def test_kun_ratepension():
    o = replace(PROFIL.ordninger[0], type="livsvarig", udbetaling_aar=None,
                opdeling=(Delordning(0.5, 67, 10), Delordning(0.5, 70, 10)))
    assert fejl(replace(PROFIL, ordninger=(o,))) == "ordninger[rate].opdeling"


def test_ikke_under_udbetaling():
    # Startet som 60-årig, før i dag (62): § 41, stk. 10 ligger uden for modellen.
    o = replace(PROFIL.ordninger[0], udbetaling_start_alder=60,
                opdeling=(Delordning(0.5, 63, 10), Delordning(0.5, 73, 10)))
    assert fejl(replace(PROFIL, ordninger=(o,))) == "ordninger[rate].opdeling"
    assert fejl(delt((0.5, 61, 10), (0.5, 73, 10))) == "ordninger[rate].opdeling"


def test_paragraf_11_a_gaelder_hver_delordning():
    assert fejl(delt((0.5, 63, 10), (0.5, 73, 7))) == "ordninger[rate#2].udbetaling_aar"
