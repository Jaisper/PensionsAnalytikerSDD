"""014g T301: Nationalbankens officielle kurser i registret (FR-012, research-014g R304)."""
import pytest

from pensionskerne.register import valutakurser
from pensionskerne.register.opslag import Regelopslag

VALUTAER = {"EUR", "SEK", "NOK", "GBP", "USD", "CHF"}


def test_kurserne_er_kroner_pr_enhed_med_dato_og_kilde():
    v = valutakurser()
    assert set(v.kurser) == VALUTAER
    assert v.kurser["EUR"] == pytest.approx(7.46, abs=0.05)      # fastkurspolitikken: 746,038 ± 2,25 %
    assert 0.4 < v.kurser["SEK"] < 1.0 and 0.4 < v.kurser["NOK"] < 1.0
    assert v.dato and v.hentet and "Nationalbank" in v.kilde


def test_opslaget_spores_og_kroner_er_en():
    o = Regelopslag(2026, 2026, 0.0)
    assert o.valutakurs("DKK") == 1.0
    assert "valuta.kurser" not in o.brugt
    assert o.valutakurs("SEK") == valutakurser().kurser["SEK"]
    assert "valuta.kurser" in o.brugt


def test_ukendt_valuta_giver_keyerror():
    with pytest.raises(KeyError):
        Regelopslag(2026, 2026, 0.0).valutakurs("XYZ")
