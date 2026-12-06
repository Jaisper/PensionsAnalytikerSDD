"""014d T602: nedsparingslånets plan (research-014d R601). Udbetaling primo året; renter og bidrag regnes af
gælden efter udbetalingen og lægges til gælden (tilskrevet). Ingen ydelse."""
import pytest

from pensionskerne.laan import LaanAar, nedsparingsplan


def test_udbetalinger_og_tilskrevne_renter():
    plan = nedsparingsplan(100_000, 0.05, 0.01, 2, 3)
    assert [round(a.restgaeld, 2) for a in plan] == [106_000, 218_360, 231_461.6]
    assert plan[0].rente == pytest.approx(5_000) and plan[0].bidrag == pytest.approx(1_000)
    assert plan[1].tilskrevet == pytest.approx(12_360)
    assert all(a.ydelse == pytest.approx(0) for a in plan)              # der betales intet
    assert plan[2].udbetalt == 0 and plan[0].udbetalt == 100_000


def test_ydelsen_traekker_det_tilskrevne_fra():
    assert LaanAar(10, 2, 30, 1000).ydelse == 42
    assert LaanAar(10, 2, 0, 1000, tilskrevet=12).ydelse == 0
