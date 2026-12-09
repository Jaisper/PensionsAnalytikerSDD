"""014i T803: hver strategi vinder for sin husstand (SC-003), og robustheden holder (SC-004).

Inflation og afkast 0, satser 2026, Aarhus. Kilderne er de samme som for lånene: 014b (renter og bidrag med
fradrag, LL § 5), 014d (nedsparing højst 60 % inkl. renter; lånet er ikke indkomst) og research-014i
R801–R804. Ældrechecken gælder kun likvid formue (LSP § 72 d), så et afdrag med bankopsparing kan give den.
"""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Aktiv, Antagelser, Bolig, Laan, Ordning, Pensionsprofil, beregn
from pensionskerne.boligstrategi import sammenlign
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig_salg import aeldrecheck

NUL = Antagelser(afkast_efter_pal=0.0, inflation=0.0)


def regn(profil, ant=NUL):
    return sammenlign(profil, ant, 2026, BEREGNINGSDATO)


def strategi(r, sid):
    return next(x for x in r.strategier if x.id == sid)


# Nedsparing: født 1960, livsvarig pension 1.000.000 kr. fra 67 år, 400.000 kr. i banken. Huset er 3.500.000 kr.
# værd med et lån på 1.200.000 kr. (34 %). Pengene fra lånet er ikke indkomst og modregnes ikke.
NEDSPARING = Pensionsprofil(
    foedselsdato=date(1960, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=20_000,
    ordninger=(Ordning("liv", "livsvarig", 1_000_000, 67),), opsparing=(Aktiv("bank", 400_000),),
    boliger=(Bolig(id="hus", type="parcelhus", ejendomsvaerdi=3_500_000, grundvaerdi=1_000_000,
                   laan=(Laan(id="rk", type="fast", restgaeld=1_200_000, rente=0.04, bidragssats=0.007,
                              restloebetid_aar=25),)),))

# Indfri: folkepensionist født 1956 med 150.000 kr. i banken, over ældrecheckens formuegrænse. Lånet på
# 1.300.000 kr. (65 %) er afdragsfrit til 2035, så nedsparing ikke er mulig (over 60 %).
INDFRI = Pensionsprofil(
    foedselsdato=date(1956, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=15_000,
    opsparing=(Aktiv("bank", 150_000),),
    boliger=(Bolig(id="hus", type="parcelhus", ejendomsvaerdi=2_000_000, grundvaerdi=600_000,
                   laan=(Laan(id="rk", type="fast", restgaeld=1_300_000, rente=0.05, bidragssats=0.008,
                              restloebetid_aar=30, afdragsfri_til_aar=2035),)),))

# Behold: født 1960, livsvarig pension 2.000.000 kr., ingen opsparing. Lånet er 78 % af værdien, så nedsparing
# ikke giver noget, og afdragsfrihed fra pension giver en højere ydelse bagefter.
BEHOLD = Pensionsprofil(
    foedselsdato=date(1960, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=20_000,
    ordninger=(Ordning("liv", "livsvarig", 2_000_000, 67),),
    boliger=(Bolig(id="hus", type="parcelhus", ejendomsvaerdi=3_500_000, grundvaerdi=1_000_000,
                   laan=(Laan(id="rk", type="fast", restgaeld=2_730_000, rente=0.04, bidragssats=0.007,
                              restloebetid_aar=30),)),))


def test_nedsparing_vinder_naer_modregningen():
    r = regn(NEDSPARING)
    assert r.bedste == "nedsparing"
    n = strategi(r, "nedsparing")
    assert n.forskel > 1_000
    assert n.frivaerdi_85 < strategi(r, "behold").frivaerdi_85      # prisen: friværdi og arv
    assert n.restgaeld_85 > strategi(r, "behold").restgaeld_85


def test_indfri_vinder_og_giver_aeldrecheck():
    r = regn(INDFRI)
    assert r.bedste == "indfri"
    assert not strategi(r, "nedsparing").mulig
    assert "60 %" in strategi(r, "nedsparing").aarsag
    i = strategi(r, "indfri")
    assert i.forskel > 0 and i.stoerste_ydelse < strategi(r, "behold").stoerste_ydelse
    foer, efter = beregn(INDFRI, NUL, 2026, BEREGNINGSDATO), beregn(i.profil, NUL, 2026, BEREGNINGSDATO)
    assert aeldrecheck(foer, 2026) == 0 and aeldrecheck(efter, 2026) > 0


def test_behold_vinder_ved_hoej_belaaning():
    # Revision 2026-12-08 (spec-014i FR-014): pensionistlånet er kommet til som strategi. Det sænker boligudgiften fra
    # folkepensionsalderen uden kreditvurdering og slår derfor "behold" her. Af lånestrategierne vinder "behold" stadig.
    r = regn(BEHOLD)
    assert r.bedste == "pensionistlaan"
    laan = [x for x in r.strategier if x.id in ("afdragsfri_pension", "nedsparing", "indfri", "foer_stop") and x.mulig]
    assert all(x.forskel <= 0 for x in laan)
    assert strategi(r, "afdragsfri_pension").forskel < 0
    assert not strategi(r, "indfri").mulig
    assert strategi(r, "nedsparing").forskel <= 0


# ── SC-004: robusthed ────────────────────────────────────────────────────────

@pytest.mark.parametrize("profil", [NEDSPARING, INDFRI, BEHOLD])
@pytest.mark.parametrize("boligpris", ["inflation", "historisk"])
def test_en_robust_strategi_holder_graensen_i_det_lave_forloeb(profil, boligpris):
    ant = replace(NUL, boligpris=boligpris)
    r = regn(profil, ant)
    for x in r.strategier:
        if not (x.mulig and x.robust):
            continue
        res = beregn(x.profil, ant, 2026, BEREGNINGSDATO)
        nedsparing = next((l.optaget_aar for b in x.profil.boliger for l in b.laan if l.type == "nedsparing"), None)
        for a in res.aar:
            for b in a.boliger:
                graense = 0.60 if nedsparing and a.kalenderaar >= nedsparing else 0.80
                assert b.restgaeld <= graense * b.vaerdi_lav * b.ejerandel + 1


def test_det_lave_forloeb_vaelger_et_mindre_robust_laan():
    """Med historisk prisudvikling (014e) er det store lån ikke robust. Strategien vælger et mindre, robust lån."""
    hus = replace(NEDSPARING.boliger[0], laan=(replace(NEDSPARING.boliger[0].laan[0], restgaeld=1_500_000),))
    profil = replace(NEDSPARING, boliger=(hus,))

    def nedsparing(ant):
        n = strategi(regn(profil, ant), "nedsparing")
        return n, next(l for l in n.profil.boliger[0].laan if l.type == "nedsparing")

    (n0, l0), (n1, l1) = nedsparing(NUL), nedsparing(replace(NUL, boligpris="historisk"))
    assert n0.robust and n1.robust
    assert (l1.udbetaling_aar, -l1.optaget_aar) < (l0.udbetaling_aar, -l0.optaget_aar)
    assert 0 < n1.forskel < n0.forskel
