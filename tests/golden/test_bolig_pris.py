"""014e T204–T206: boligens værdi med historisk prisudvikling i fremskrivningen.

Standard er "inflation" og giver præcis det samme som før 014e. Med "historisk" vokser vurderinger og
værdi realt med områdets forventede niveau (regler/boligpris), værdien vises også ved lavt og højt niveau,
og hovedtallet er uændret (friværdi er ikke likvid, FR-004; boligskatten står i boligudgiften, FR-007).
Parcelhus i Aarhus → landsdel Østjylland.
"""
from dataclasses import replace

import pytest

from pensionskerne import beregn
from pensionskerne import boligpris as bp
from pensionskerne.register.opslag import Regelopslag
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig import HUS, NUL, pensionist

MED_VAERDI = replace(HUS, vaerdi=4_000_000)
HISTORISK = replace(NUL, boligpris="historisk")


def par(antagelser=HISTORISK, bolig=MED_VAERDI):
    return beregn(pensionist(bolig), NUL, 2026, BEREGNINGSDATO), beregn(pensionist(bolig), antagelser, 2026, BEREGNINGSDATO)


def test_inflation_er_standard_og_uaendret():
    a = beregn(pensionist(MED_VAERDI), NUL, 2026, BEREGNINGSDATO)
    assert NUL.boligpris == "inflation"
    for x in a.aar:
        b = x.boliger[0]
        assert b.vaerdi == b.vaerdi_lav == b.vaerdi_hoej == 4_000_000
        assert b.frivaerdi == b.frivaerdi_lav == b.frivaerdi_hoej
    assert a.prisudvikling == {}
    assert "forenkling:bolig_vurdering_foelger_inflation" in a.aar[0].flag


def test_historisk_vaerdi_vokser_med_det_forventede_niveau():
    _, h = par()
    p = bp.prisudvikling("aarhus", "parcelhus", None, Regelopslag(2026, 2026, 0.0))
    assert h.prisudvikling["hus"] == p
    alder_nu = BEREGNINGSDATO.year - 1958
    for x in h.aar:
        t = x.alder - alder_nu
        b = x.boliger[0]
        assert b.vaerdi == pytest.approx(4_000_000 * bp.vaekstfaktor(p, t, "forventet"))
        assert b.vaerdi_lav == pytest.approx(4_000_000 * bp.vaekstfaktor(p, t, "lav"))
        assert b.vaerdi_hoej == pytest.approx(4_000_000 * bp.vaekstfaktor(p, t, "hoej"))
        assert (b.frivaerdi_lav < b.frivaerdi < b.frivaerdi_hoej) if t > 0 else (b.frivaerdi_lav == b.frivaerdi_hoej)
        assert b.ejendomsvaerdi == pytest.approx(3_000_000 * bp.vaekstfaktor(p, t, "forventet"))


def test_historisk_hoejere_boligskat_men_samme_hovedtal():
    inf, h = par()
    assert h.aar[-1].boligskat > inf.aar[-1].boligskat
    assert [x.disponibel for x in h.aar] == pytest.approx([x.disponibel for x in inf.aar])
    assert h.jaevn.aar[0].jaevn == pytest.approx(inf.jaevn.aar[0].jaevn)


def test_markeringer_og_advarsler():
    _, h = par()
    flag = h.aar[0].flag
    assert "forenkling:boligpris_historisk" in flag and "forenkling:boligpris_uafhaengige_aar" in flag
    assert "forenkling:bolig_vurdering_foelger_inflation" not in flag
    koder = [a.kode for a in h.advarsler]
    assert "BOLIGPRIS_HISTORIK" in koder and "BOLIGPRIS_FAA_HANDLER" not in koder


def test_faa_handler_giver_advarsel():
    lejlighed = replace(MED_VAERDI, type="ejerlejlighed", kommune="bornholm")
    _, h = par(bolig=lejlighed)
    assert h.prisudvikling["hus"].omraade == "084"
    adv = next(a for a in h.advarsler if a.kode == "BOLIGPRIS_FAA_HANDLER")
    assert "Region Hovedstaden" in adv.besked


def test_vinduet_kan_vaelges():
    _, h = par(antagelser=replace(HISTORISK, boligpris_vindue=20))
    assert h.prisudvikling["hus"].fra == h.prisudvikling["hus"].til - 20


@pytest.mark.parametrize("felt,vaerdi", [("boligpris", "fremtid"), ("boligpris_vindue", 15)])
def test_ugyldigt_valg_er_en_fejl_ved_feltet(felt, vaerdi):
    from pensionskerne import UgyldigtInput
    with pytest.raises(UgyldigtInput) as e:
        beregn(pensionist(MED_VAERDI), replace(HISTORISK, **{felt: vaerdi}), 2026, BEREGNINGSDATO)
    assert e.value.felt == f"antagelser.{felt}"
