"""014c T403: provenu og købsomkostninger (research-014c R402–R403). Satser 2026."""
import pytest

from pensionskerne.register.opslag import Regelopslag
from pensionskerne.regler.boligsalg import koebsomkostninger, provenu, salgsomkostninger


def o():
    return Regelopslag(2026, 2026, 0.0)


def test_provenu():
    assert provenu(3_000_000, 120_000, 1_000_000, 50_000) == 1_830_000
    assert provenu(1_000_000, 40_000, 1_500_000, 0) == -540_000          # gæld større end værdien


def test_salgsomkostninger_som_andel_eller_eget_beloeb():
    assert salgsomkostninger(2_500_000, None, o()) == pytest.approx(100_000)
    assert salgsomkostninger(2_500_000, 60_000, o()) == 60_000


def test_koebsomkostninger_skoede_og_pant():
    assert koebsomkostninger(2_000_000, (), o()) == pytest.approx(1_850 + 12_000)
    assert koebsomkostninger(2_000_000, (1_000_000, 200_000), o()) == pytest.approx(
        1_850 + 12_000 + 2 * 1_825 + 0.0125 * 1_200_000)


def test_sporing():
    r = o()
    koebsomkostninger(1, (1,), r)
    salgsomkostninger(1, None, r)
    assert {"tinglysning.skoede.fast", "tinglysning.skoede.sats", "tinglysning.pant.fast", "tinglysning.pant.sats",
            "bolig.salg.omkostninger_andel"} <= set(r.brugt)
