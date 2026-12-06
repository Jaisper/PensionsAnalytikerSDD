"""014f T502: boligydelse til folkepensionister, der lejer (LBK 995 §§ 8 a, 12, 14, 21, 23, 24, 33).
Satser 2026 (bm.dk). Tallene er regnet i hånden."""
import pytest

from pensionskerne.register.opslag import Regelopslag
from pensionskerne.regler.boligydelse import boligudgift, boligydelse, formuetillaeg


def o():
    return Regelopslag(2026, 2026, 0.0)


def test_formuetillaeg_0_10_og_20_procent():
    assert formuetillaeg(500_000, o()) == 0
    assert formuetillaeg(1_060_300, o()) == 0
    assert formuetillaeg(1_560_300, o()) == pytest.approx(50_000)                 # 10 % af 500.000
    assert formuetillaeg(3_120_800, o()) == pytest.approx(106_050 + 200_000)      # 10 % af 1.060.500 + 20 % af 1.000.000


def test_boligudgift_areal_og_loft():
    # 65 m² for én; 85 m² for to (§ 12, stk. 2)
    assert boligudgift(72_000, 60, 1, o()) == 72_000
    assert boligudgift(72_000, 90, 1, o()) == pytest.approx(72_000 * 65 / 90)
    assert boligudgift(72_000, 90, 2, o()) == pytest.approx(72_000 * 85 / 90)
    assert boligudgift(72_000, None, 1, o()) == 72_000                              # areal ukendt: ingen nedsættelse
    assert boligudgift(150_000, 60, 1, o()) == 113_000                              # § 14


def test_enlig_med_lav_indkomst():
    # 75 % × 72.000 + 8.500 − 22,5 % × (220.000 − 201.400) = 54.000 + 8.500 − 4.185 = 58.315
    # Egenbetaling mindst 11 % × 220.000 = 24.200 → højst 72.000 − 24.200 = 47.800; deleligt med 12 → 47.796
    assert boligydelse(72_000, 220_000, o()) == 47_796


def test_formlen_naar_egenbetalingen_ikke_binder():
    # Leje 60.000, indkomst 260.000: 45.000 + 8.500 − 22,5 % × 58.600 = 40.315; egenbetaling 28.600 → højst 31.400
    assert boligydelse(60_000, 260_000, o()) == 31_392
    # Leje 90.000, indkomst 300.000: 67.500 + 8.500 − 22.185 = 53.815; egenbetaling 33.000 → højst 57.000
    assert boligydelse(90_000, 300_000, o()) == 53_808


def test_mindste_egenbetaling_og_loft():
    # Indkomst 150.000: 11 % = 16.500 < 21.300 → egenbetaling 21.300
    assert boligydelse(60_000, 150_000, o()) == 38_700 - 38_700 % 12
    # Høj husleje og lav indkomst: loftet 59.628 (§ 23)
    assert boligydelse(113_000, 100_000, o()) == 59_628


def test_under_minimum_og_hoej_indkomst_giver_nul():
    # 45.000 + 8.500 − 22,5 % × 198.600 = 8.815; egenbetaling 44.000 → højst 16.000; deleligt med 12
    assert boligydelse(60_000, 400_000, o()) == 8_808
    assert boligydelse(55_000, 420_000, o()) == 0      # 41.250 + 8.500 − 49.185 = 565 < 4.380 (§ 33)
    assert boligydelse(40_000, 400_000, o()) == 0      # 38.500 − 44.235 < 0
    assert boligydelse(30_000, 300_000, o()) == 0      # 22.500 + 8.500 − 22.185 = 8.815; egenbetaling 33.000 → 0


def test_sporing():
    r = o()
    boligydelse(72_000, 220_000, r)
    assert "boligydelse.indkomstgraense" in r.brugt
