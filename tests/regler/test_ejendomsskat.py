"""014a T004–T007: boligskatternes regler, golden cases regnet i hånden (SC-002).

Satser 2026 (Skatteministeriet, satser og beløbsgrænser, ejendomsskatteloven):
  grundlag 80 % (ESL § 13, stk. 2, § 17, stk. 2); 5,1 ‰ op til 9.007.000 kr. og 14 ‰ over (§ 22);
  1998-nedslag 1 ‰ og 2,1 ‰ med loft 1.200 kr., ikke ejerlejligheder (§§ 23–24);
  pensionistnedslag 6.000 / 2.000 kr., aftrappet med 5 % over 239.800 kr. (enlig) og 368.800 kr. (par) (§§ 25–26);
  grundskyld efter kommunens promille (§ 28): Aarhus 6,00 ‰, Frederiksberg 3,10 ‰;
  bagatelgrænse 322 kr. (§ 51, stk. 3); rente på indefrysningslån 2,16 % (§ 61, stk. 3).
"""
import itertools

import pytest

from pensionskerne.register.opslag import Regelopslag
from pensionskerne.regler.ejendomsskat import (
    Boligskattegaeld,
    boligskat, ejendomsvaerdiskat, grundskyld, indefrysning, nedslag_1998, pensionistnedslag,
)

O = Regelopslag(2026, 2026, 0.0)


# ── T004: ejendomsværdiskat og 1998-nedslag ──────────────────────────────────

def test_under_progressionsgraensen():
    # 3.000.000 × 80 % = 2.400.000; × 5,1 ‰ = 12.240
    assert ejendomsvaerdiskat(3_000_000, O) == pytest.approx(12_240)


def test_over_progressionsgraensen():
    # 15.000.000 × 80 % = 12.000.000; 9.007.000 × 5,1 ‰ = 45.935,70; 2.993.000 × 14 ‰ = 41.902
    assert ejendomsvaerdiskat(15_000_000, O) == pytest.approx(87_837.70)


def test_1998_nedslag_parcelhus_med_loft():
    # 2.400.000 × 1 ‰ = 2.400; 2.400.000 × 2,1 ‰ = 5.040, loft 1.200
    assert nedslag_1998(3_000_000, "parcelhus", O) == pytest.approx(3_600)


def test_1998_nedslag_ejerlejlighed_kun_paragraf_23():
    assert nedslag_1998(3_000_000, "ejerlejlighed", O) == pytest.approx(2_400)


def test_1998_nedslag_under_loftet():
    # 500.000 × 80 % = 400.000; 400 + 840
    assert nedslag_1998(500_000, "sommerhus", O) == pytest.approx(1_240)


# ── T005: pensionistnedslag ──────────────────────────────────────────────────

@pytest.mark.parametrize("anvendelse,indkomst,gift,forventet", [
    ("helaar", 200_000, False, 6_000),          # under grænsen
    ("helaar", 300_000, False, 2_990),          # 6.000 − 5 % × 60.200
    ("helaar", 400_000, False, 0),              # 6.000 − 5 % × 160.200 < 0
    ("helaar", 400_000, True, 4_440),           # par: 6.000 − 5 % × 31.200
    ("fritid", 200_000, False, 2_000),
    ("fritid", 260_000, False, 990),            # 2.000 − 5 % × 20.200
])
def test_pensionistnedslag(anvendelse, indkomst, gift, forventet):
    assert pensionistnedslag(anvendelse, indkomst, gift, O) == pytest.approx(forventet)


def test_pensionistnedslag_falder_ikke_naar_indkomsten_falder():
    for anvendelse, gift in itertools.product(("helaar", "fritid"), (False, True)):
        vaerdier = [pensionistnedslag(anvendelse, i, gift, O) for i in range(0, 600_001, 5_000)]
        assert all(a >= b for a, b in zip(vaerdier, vaerdier[1:]))
        assert all(v >= 0 for v in vaerdier)


def test_skatten_bliver_aldrig_negativ_af_pensionistnedslaget():
    # 1.000.000 × 80 % × 5,1 ‰ = 4.080 < 6.000
    s = boligskat(1_000_000, 0, None, "parcelhus", "helaar", False, True, 0.0, False, None, O)
    assert s.ejendomsvaerdiskat == 0
    assert s.pensionistnedslag == pytest.approx(4_080)


# ── T006: grundskyld og skatterabat ──────────────────────────────────────────

def test_grundskyld_i_to_kommuner():
    # 1.000.000 × 80 % = 800.000; × 6,00 ‰ og × 3,10 ‰
    assert grundskyld(1_000_000, O.grundskyld("aarhus"), O) == pytest.approx(4_800)
    assert grundskyld(1_000_000, O.grundskyld("Frederiksberg"), O) == pytest.approx(2_480)


def test_skatterabat_traekkes_fra_den_samlede_skat():
    # 12.240 + 4.800 − 3.000
    s = boligskat(3_000_000, 1_000_000, "aarhus", "parcelhus", "helaar", False, False, 0.0, False, 3_000, O)
    assert (s.ejendomsvaerdiskat, s.grundskyld, s.skatterabat) == pytest.approx((12_240, 4_800, 3_000))
    assert s.skat == pytest.approx(14_040)


def test_skatterabat_stoerre_end_skatten_giver_nul():
    s = boligskat(3_000_000, 1_000_000, "aarhus", "parcelhus", "helaar", False, False, 0.0, False, 20_000, O)
    assert s.skat == 0
    assert s.skatterabat == pytest.approx(17_040)


def test_skatten_stiger_med_vurderingen():
    skatter = [boligskat(v, v / 3, "aarhus", "parcelhus", "helaar", False, False, 0.0, False, None, O).skat
               for v in range(0, 20_000_001, 500_000)]
    assert all(b >= a >= 0 for a, b in zip(skatter, skatter[1:]))


# ── T007: indefrysning ───────────────────────────────────────────────────────

@pytest.mark.parametrize("forskel,forventet", [(300, 0), (322, 0), (323, 323), (5_000, 5_000), (-100, 0)])
def test_bagatelgraensen(forskel, forventet):
    assert indefrysning(forskel, O) == pytest.approx(forventet)


def test_gaelden_forrentes_af_hovedstolen():
    # ESL § 61, stk. 1: ingen renters rente (research-014v R1006). År 1: 10.000 × 1,0216 + 1.000; år 2: + 11.000 × 2,16 %
    g = Boligskattegaeld(indefrysning=10_000)
    g.aar(O, 1_000, 0.0)
    assert g.indefrysning == pytest.approx(11_216)
    g.aar(O, 0.0, 0.0)
    assert g.indefrysning == pytest.approx(11_216 + 237.6)
