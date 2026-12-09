"""014i T802: boligstrategierne (research-014i R801–R804).

Strategierne regnes med borgerens nuværende pensionsplan (beslutning 2). Målet er det faste beløb efter skat og
boligudgifter (`maal_niveau`), og 007's værn gælder. Kun helårsboligen.
"""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Aktiv, Antagelser, Bolig, Laan, Ordning, Pensionsprofil, beregn
from pensionskerne.boligstrategi import sammenlign
from pensionskerne.optimering import maal_niveau, maalvindue
from tests.conftest import BEREGNINGSDATO

ANT = Antagelser(afkast_efter_pal=0.0, inflation=0.0)
LAAN = Laan(id="rk", type="fast", restgaeld=1_200_000, rente=0.04, bidragssats=0.007, restloebetid_aar=25)
HUS = Bolig(id="hus", type="parcelhus", ejendomsvaerdi=3_500_000, grundvaerdi=1_000_000, laan=(LAAN,))
PROFIL = Pensionsprofil(foedselsdato=date(1960, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=20_000,
                        ordninger=(Ordning("liv", "livsvarig", 1_000_000, 67),),
                        opsparing=(Aktiv("bank", 400_000),), boliger=(HUS,))


def regn(profil=PROFIL):
    return sammenlign(profil, ANT, 2026, BEREGNINGSDATO)


@pytest.fixture(scope="module")
def r():
    return regn()


def s(res, sid):
    return next(x for x in res.strategier if x.id == sid)


def test_strategierne_i_registrets_raekkefoelge(r):
    assert r.bolig_id == "hus"
    # Revision 2026-12-08 (research-014i R805–R808): tre nye strategier; "prioritet" kun med et tilbud. Højst 50
    # kandidater (før 40): 2 for "foer_stop", 1 for pensionistlån og højst 5 for at betale boligskatten.
    assert [x.id for x in r.strategier] == ["behold", "afdragsfri_pension", "nedsparing", "indfri", "foer_stop",
                                            "pensionistlaan", "betal_boligskat"]
    assert r.evalueret <= 50


def test_behold_er_borgerens_plan(r):
    res = beregn(PROFIL, ANT, 2026, BEREGNINGSDATO)
    b = s(r, "behold")
    assert b.mulig and b.forskel == 0
    assert b.maaned == pytest.approx(maal_niveau(res, maalvindue(res, PROFIL)))
    assert b.profil == PROFIL


@pytest.mark.parametrize("profil", [
    replace(PROFIL, boliger=()),
    replace(PROFIL, boliger=(replace(HUS, laan=()),)),
    replace(PROFIL, boliger=(replace(HUS, anvendelse="fritid"),)),
])
def test_uden_helaarsbolig_med_laan_er_der_ingen_strategier(profil):
    res = regn(profil)
    assert res.bolig_id is None and res.strategier == () and res.bedste is None


def test_afdragsfri_lægger_laanet_om_i_pensionsaaret(r):
    a = s(r, "afdragsfri_pension")
    assert a.mulig
    laan = a.profil.boliger[0].laan[0]
    assert laan.omlaegning_aar == 2027                       # 67 år
    assert laan.omlaegning_afdragsfri_aar == 10
    assert laan.omlaegning_loebetid_aar in (25 - 1, 30)


def test_nedsparing_bruger_det_nuvaerende_laans_rente(r):
    n = s(r, "nedsparing")
    assert n.mulig
    ny = n.profil.boliger[0].laan[-1]
    assert (ny.type, ny.rente, ny.bidragssats) == ("nedsparing", 0.04, 0.007)
    assert ny.optaget_aar >= 2027 and ny.udbetaling_antal_aar == 10 and ny.provenu_i_plan


def test_indfri_flytter_bankopsparing_til_gaelden(r):
    i = s(r, "indfri")
    assert i.mulig
    brugt = 400_000 - sum(x.saldo for x in i.profil.opsparing)
    assert brugt > 0
    assert sum(l.restgaeld for l in i.profil.boliger[0].laan) == pytest.approx(1_200_000 - brugt)


def test_indfri_uden_bankopsparing_er_ikke_mulig():
    i = s(regn(replace(PROFIL, opsparing=())), "indfri")
    assert not i.mulig and "bankopsparing" in i.aarsag
    assert i.maaned is None


def test_nogle_tal_pr_strategi(r):
    for x in r.strategier:
        if x.mulig:
            assert x.stoerste_ydelse >= 0 and x.frivaerdi_85 is not None and x.robust in (True, False)
            assert x.forskel == round(x.maaned) - round(s(r, "behold").maaned)


def test_den_bedste_er_mulig_og_robust_og_hoejest(r):
    b = s(r, r.bedste)
    assert b.mulig and b.robust
    assert all(round(b.maaned) >= round(x.maaned) for x in r.strategier if x.mulig and x.robust)


def test_samme_svar_hver_gang(r):
    assert regn() == r
