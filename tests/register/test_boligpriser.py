"""014e T202: boligpriserne og geografien fra Danmarks Statistik i registret (SC-005, research-014e R201–R204)."""
import pytest

from pensionskerne.register import boligpriser, kommuneregister
from pensionskerne.register.opslag import Regelopslag

LANDSDELE = [f"{i:02d}" for i in range(1, 12)]


def test_alle_kommuner_har_en_landsdel_og_en_region():
    b = boligpriser()
    assert set(b.landsdel) == set(kommuneregister(2026).satser)
    assert set(b.landsdel.values()) == set(LANDSDELE)
    assert all(b.region[l] in b.omraader for l in LANDSDELE)
    assert b.landsdel["aarhus"] == "09" and b.region["09"] == "082"
    assert b.landsdel["bornholm"] == "04" and b.region["04"] == "084"


def test_ej56_har_tre_kategorier_og_de_kendte_huller():
    b = boligpriser()
    assert set(b.ej56) == {"0111", "0801", "2103"}
    hus = b.ej56["0111"]
    assert set(hus) == {"000", *LANDSDELE, "081", "082", "083", "084", "085"}
    assert hus["000"][0] == ("1992K1", pytest.approx(hus["000"][0][1]))
    assert hus["04"][0][0].startswith("2006")                 # Bornholm først fra 2006
    assert "04" not in b.ej56["2103"]                          # ingen ejerlejligheder på Bornholm
    assert "01" not in b.ej56["0801"] and "02" not in b.ej56["0801"]  # ingen sommerhuse i København


def test_pris8_daekker_hele_ej56_serien():
    b = boligpriser()
    assert min(b.pris8) <= 1992 and max(b.pris8) >= 2025
    assert all(b.pris8[a] < b.pris8[a + 1] * 1.2 for a in range(1992, 2025))


def test_opslag_registreres_i_sporingen_med_kilde():
    o = Regelopslag(2026, 2026, 0.0)
    assert o.landsdel("Aarhus") == "09"
    o.boligpriser()
    assert {"boligpriser.geografi", "boligpriser.ej56", "boligpriser.pris8"} <= set(o.brugt)
    assert not [f for f in o.flag if f.startswith(("sekundaer:", "uverificeret:"))]
