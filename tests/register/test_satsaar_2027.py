"""Feature 044 — satsår 2027 og satserne for året (FR-001–FR-004).

Hvert kalenderår bruger det nyeste satsår, der ikke ligger efter året. Senere år reguleres fra
det nyeste satsår. Et opslag med et ældre satsår bruger aldrig et nyere. Poster uden en
offentliggjort 2027-værdi arves fra 2026 og reguleres derfra.
"""
import pytest

from pensionskerne import register
from pensionskerne.register.opslag import Regelopslag
from pensionskerne.regler.folkepension import fradrag_forhoejelse


def test_satsaar_2027_findes():
    assert 2027 in register.satsaar()


def test_2027_poster_findes_i_2026_med_samme_enhed_og_regulering():
    a = {p.id: p for p in register.poster(2026)}
    for p in register.egne_poster(2027):
        assert p.id in a, p.id
        assert (p.enhed, p.reguleres) == (a[p.id].enhed, a[p.id].reguleres), p.id


def test_2027_gaelder_for_alle_poster_med_arv_fra_2026():
    assert {p.id for p in register.poster(2027)} == {p.id for p in register.poster(2026)}
    aar = dict((p.id, a) for a, p in register.poster_med_aar(2027))
    assert aar["skat.personfradrag"] == 2027 and aar["fp.grundbeloeb"] == 2026


def test_arvet_post_reguleres_fra_sit_eget_aar():
    o = Regelopslag(2027, 2028, 0.03)
    assert o.postens_aar("fp.grundbeloeb") == 2026
    assert o.v("fp.grundbeloeb") == pytest.approx(90_528 * 1.03 ** 2)


@pytest.mark.parametrize("gift", [False, True])
def test_forhoejelsen_aftrappes_som_foer_naar_beloebet_er_arvet(gift):
    for aar in range(2026, 2036):
        assert fradrag_forhoejelse(gift, Regelopslag(2027, aar, 0.02)) == pytest.approx(
            fradrag_forhoejelse(gift, Regelopslag(2026, aar, 0.02))), aar


def test_mindst_90_procent_verificeret_2027():
    poster = register.poster(2027)
    andel = sum(p.status == "verificeret" for p in poster) / len(poster)
    assert andel >= 0.9, [p.id for p in poster if p.status != "verificeret"]


def test_kommuner_2027_daekker_de_samme_kommuner():
    assert set(register.kommuner(2027)) == set(register.kommuner(2026))
    reg = register.kommuneregister(2027)
    assert set(reg.kirkeskat) == set(reg.satser) == set(reg.grundskyld)


@pytest.mark.parametrize("kalenderaar, forventet_satsaar", [(2020, 2026), (2026, 2026), (2027, 2027), (2040, 2027)])
def test_kalenderaaret_vaelger_satsaaret(kalenderaar, forventet_satsaar):
    assert Regelopslag(2027, kalenderaar, 0.02).satsaar == forventet_satsaar


def test_aeldre_satsaar_bruger_aldrig_nyere_satser():
    o = Regelopslag(2026, 2028, 0.03)
    assert o.satsaar == 2026
    assert o.v("skat.personfradrag") == pytest.approx(54_100 * 1.03 ** 2)


def test_2026_bruger_2026_satser_og_2027_bruger_2027_satser():
    assert Regelopslag(2027, 2026, 0.03).v("skat.personfradrag") == 54_100
    assert Regelopslag(2027, 2027, 0.03).v("skat.personfradrag") == 55_700
    assert Regelopslag(2027, 2029, 0.03).v("skat.personfradrag") == pytest.approx(55_700 * 1.03 ** 2)


def test_kommuneskat_foelger_satsaaret():
    reg26, reg27 = register.kommuneregister(2026), register.kommuneregister(2027)
    noegle = register.kommune_noegle(2027, "København")
    assert Regelopslag(2027, 2026, 0.0).kommuneskat("København") == reg26.satser[noegle]
    assert Regelopslag(2027, 2030, 0.0).kommuneskat("København") == reg27.satser[noegle]


# Stikprøver mod Skatteministeriets satsoversigter for 2027 (research-044).
@pytest.mark.parametrize("id, vaerdi", [
    ("skat.personfradrag", 55_700),
    ("skat.mellemskat.graense", 659_900),
    ("skat.topskat.graense", 800_500),
    ("skat.toptopskat.graense", 2_668_200),
    ("skat.kapitalindkomst.bundfradrag", 56_600),
    ("skat.aktieindkomst.progressionsgraense", 89_600),
    ("skat.beskaeftigelsesfradrag.maks", 65_200),
    ("skat.jobfradrag.graense", 242_100),
    ("skat.jobfradrag.maks", 3_200),
    ("ask.indskudsloft", 179_300),
    ("ordning.ratepension.indbetalingsloft", 70_700),
    ("ordning.aldersopsparing.indbetalingsloft", 10_200),
    ("ordning.aldersopsparing.indbetalingsloft_forhoejet", 66_000),
    ("ejendom.pensionistnedslag.graense_enlig", 246_800),
    ("ejendom.pensionistnedslag.graense_par", 379_600),
    ("ejendom.indefrysning.bagatelgraense", 331),
    ("ejendom.indefrysning.rente", 0.0227),
])
def test_2027_satser(id, vaerdi):
    assert register.post(2027, id).vaerdi == pytest.approx(vaerdi)
