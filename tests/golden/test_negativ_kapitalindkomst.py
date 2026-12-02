"""014b T103–T104: negativ nettokapitalindkomst i skatten (SC-004), regnet i hånden.

Personskatteloven (LBK nr. 1284/2021) og satserne for 2026:
- Kommune- og kirkeskat af den skattepligtige indkomst, hvor negativ kapitalindkomst er trukket fra.
- Bundskat af personlig indkomst + kun positiv nettokapitalindkomst (§ 6, stk. 1). For gifte modregnes
  den enes negative i den andens positive (§ 6, stk. 3).
- Skattenedslag 8 % af den negative nettokapitalindkomst op til 50.000 kr. (§ 11, stk. 1–2). For gifte
  forhøjes grænsen med ægtefællens ubrugte del, efter at ægtefællens positive er modregnet (§ 11, stk. 3).
Kommuneskat Aarhus 24,52 %, ingen kirkeskat. Personlig indkomst 300.000 kr. (under mellemskattegrænsen).
"""
import pytest

from pensionskerne.register.opslag import Regelopslag
from pensionskerne.regler.skat import beregn_skat

O = Regelopslag(2026, 2026, 0.0)
K = 0.2452
PI = 300_000


def besparelse(ki, **kw):
    """Skattens fald i kr. med kapitalindkomsten `ki` i forhold til ingen kapitalindkomst."""
    return -beregn_skat(PI, K, 0.0, O, kapitalindkomst=ki, **kw).skat_kapitalindkomst


def test_rentefradrag_under_graensen():
    # 30.000 × 24,52 % + 30.000 × 8 %
    assert besparelse(-30_000) == pytest.approx(30_000 * K + 30_000 * 0.08)


def test_rentefradrag_over_graensen():
    # 80.000 × 24,52 % + 50.000 × 8 %
    assert besparelse(-80_000) == pytest.approx(80_000 * K + 50_000 * 0.08)


def test_bundskatten_aendres_ikke():
    med = beregn_skat(PI, K, 0.0, O, kapitalindkomst=-30_000)
    uden = beregn_skat(PI, K, 0.0, O)
    assert med.fordeling["bundskat"] == pytest.approx(uden.fordeling["bundskat"])
    assert med.fordeling["kommuneskat"] == pytest.approx(uden.fordeling["kommuneskat"] - 30_000 * K)


def test_positiv_og_negativ_modregnes_foer_skatten():
    # Bufferens afkast 20.000 og renter 30.000 giver −10.000 netto.
    assert besparelse(-10_000) == pytest.approx(10_000 * K + 10_000 * 0.08)


def test_skatten_bliver_aldrig_negativ():
    s = beregn_skat(50_000, K, 0.0, O, kapitalindkomst=-30_000)
    assert s.total >= 0
    assert s.total + 1e-9 >= 0 and -s.skat_kapitalindkomst <= beregn_skat(50_000, K, 0.0, O).total + 1e-9


def test_et_fradrag_saenker_aldrig_skatten_mere_end_fradraget():
    for ki in range(-200_000, 1, 10_000):
        assert 0 <= besparelse(ki) <= -ki + 1e-6


def test_uden_kapitalindkomst_er_alt_som_foer():
    assert beregn_skat(PI, K, 0.0, O, kapitalindkomst=0.0) == beregn_skat(PI, K, 0.0, O)


# ── Gifte (T104) ─────────────────────────────────────────────────────────────

def test_aegtefaellens_ubrugte_graense_laegges_til():
    # Du: −80.000. Ægtefællen: −10.000, så 40.000 af hans eller hendes grænse er ubrugt: grænse 90.000.
    assert besparelse(-80_000, partner_kapitalindkomst=-10_000) == pytest.approx(80_000 * K + 80_000 * 0.08)


def test_aegtefaellens_positive_modregnes_foer_nedslaget():
    # Du: −30.000. Ægtefællen: +20.000. Nedslaget af 10.000; kommuneskatten af hele fradraget.
    assert besparelse(-30_000, partner_kapitalindkomst=20_000) == pytest.approx(30_000 * K + 10_000 * 0.08)


def test_aegtefaellens_negative_saenker_din_bundskat():
    # Du: +20.000 (under bundfradraget). Ægtefællen: −15.000. Bundskat af kun 5.000 kapitalindkomst (§ 6, stk. 3).
    med = beregn_skat(PI, K, 0.0, O, kapitalindkomst=20_000, partner_kapitalindkomst=-15_000)
    uden = beregn_skat(PI, K, 0.0, O, kapitalindkomst=20_000)
    bund = O.v("skat.bundskat")
    assert uden.fordeling["bundskat"] - med.fordeling["bundskat"] == pytest.approx(15_000 * bund)


def test_ugift_uden_partner_er_som_foer():
    assert beregn_skat(PI, K, 0.0, O, kapitalindkomst=20_000, partner_kapitalindkomst=None) == \
        beregn_skat(PI, K, 0.0, O, kapitalindkomst=20_000)
