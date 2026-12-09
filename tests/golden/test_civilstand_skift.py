"""022 T002: civilstand pr. år (`Pensionsprofil.civilstand_fra`).

Den efterlevende er gift til og med året før dødsfaldet og enlig fra dødsåret (clarify 2026-12-09: dødsfaldet sker
1. januar). Kilder (research-022):
- LSP § 49, stk. 1, nr. 2 og 5: pensionstillæg og fradragsbeløb for enlige og for gifte og samlevende.
- LSP § 39, stk. 5: pensionen omregnes til enlig efter dødsfaldet.
- PSL § 10, stk. 3: overførsel af personfradrag kræver samliv med ægtefællen ved indkomstårets udløb.
"""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Partner, PartnerIndkomst, UgyldigtInput, beregn
from tests.conftest import BEREGNINGSDATO, enlig_profil

SKIFT = 2030


def _partner():
    aar = range(2026, 2070)
    return Partner(date(1956, 6, 1), {k: PartnerIndkomst(oevrig_indkomst=60_000) for k in aar},
                   uudnyttet_personfradrag_pr_aar={k: 3_000.0 for k in aar})


def _gift(**kw):
    return enlig_profil(foedselsdato=date(1958, 2, 1), civilstand="gift", ordninger=(), atp_aarlig=20_000,
                        partner=_partner(), **kw)


def _tillaeg(a):
    return sum(k.brutto for k in a.kilder if k.type == "pensionstillaeg")


def test_gift_til_skiftet_og_enlig_derefter(nul_antagelser):
    gift = beregn(_gift(), nul_antagelser, 2026, BEREGNINGSDATO)
    enlig = beregn(enlig_profil(foedselsdato=date(1958, 2, 1), ordninger=(), atp_aarlig=20_000), nul_antagelser,
                   2026, BEREGNINGSDATO)
    skift = beregn(_gift(civilstand_fra={SKIFT: "enlig"}), nul_antagelser, 2026, BEREGNINGSDATO)
    for a, g, e in zip(skift.aar, gift.aar, enlig.aar):
        facit = g if a.kalenderaar < SKIFT else e
        assert _tillaeg(a) == pytest.approx(_tillaeg(facit)), a.kalenderaar        # LSP § 49
        assert a.skat_i_alt == pytest.approx(facit.skat_i_alt), a.kalenderaar      # PSL § 10, stk. 3
    # Gift giver lavere tillæg end enlig; ellers tester skiftet intet.
    assert _tillaeg(gift.aar_ved(SKIFT - 1958)) < _tillaeg(enlig.aar_ved(SKIFT - 1958))


def test_uden_skift_er_alt_uaendret(nul_antagelser):
    a = beregn(_gift(), nul_antagelser, 2026, BEREGNINGSDATO)
    b = beregn(_gift(civilstand_fra={}), nul_antagelser, 2026, BEREGNINGSDATO)
    assert [x.netto_i_alt for x in a.aar] == [x.netto_i_alt for x in b.aar]


@pytest.mark.parametrize("skift,felt", [({2020: "enlig"}, "civilstand_fra"), ({SKIFT: "enke"}, "civilstand_fra")])
def test_ugyldigt_skift_afvises(nul_antagelser, skift, felt):
    with pytest.raises(UgyldigtInput) as e:
        beregn(_gift(civilstand_fra=skift), nul_antagelser, 2026, BEREGNINGSDATO)
    assert e.value.felt == felt
