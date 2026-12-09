"""U08 T805: Ung gennem indgangen. Svaret er i dagens kroner, afrundet til hele kroner, med kilde og dato for
afkastet og folkepensionsalderen. Visningen omformaterer kun."""
import json

import pytest

from pensionsoverblik import app

IDAG = "2026-10-25"
SVAR = {"foedt": "2001-03", "maaned_beloeb": 500, "horisont": {"type": "pension"}, "scenarie": "gaeldende"}


def ung(**kw):
    return app.ung(json.dumps({**SVAR, **kw}), IDAG)


def test_svaret():
    r = ung()
    assert r["ok"], r
    d = r["data"]
    assert d["henvis"] is False
    h = d["horisont"]
    assert (h["folkepensionsalder"], h["status"], h["tidligste_udbetaling"], h["slutalder"]) == (74.5, "forventet", 71.5, 74.5)
    assert h["anden_folkepensionsalder"] == 72 and "DREAM" in h["kilde"]
    f = d["forloeb"]
    assert set(f) == {"lav", "forventet", "hoej"}
    assert len(f["forventet"]["alder"]) == len(f["forventet"]["indbetalt"]) == len(f["forventet"]["afkast"])
    assert f["forventet"]["indbetalt"][-1] == 500 * d["horisont"]["maaneder"]
    assert all(isinstance(x, int) for x in f["forventet"]["samlet"])
    assert d["afkast"]["kilde"].startswith("Rådet for Afkastforventninger") and d["afkast"]["dato"] == "2026-11-02"
    assert 0 < d["afkast"]["pr_aar"]["forventet"] < 0.05
    s = d["sammenligninger"]
    assert s["afkast"] == f["forventet"]["afkast"][-1] and s["en_krone"] > 1
    assert s["omkostning"] > 1000 and s["omkostning_sats"] == 0.005 and s["udskydelse_aar"] == 10
    assert d["aktivklasser"]["horisonter"] == [5, 10, 20, 40]
    assert [k["id"] for k in d["aktivklasser"]["klasser"]] == ["bank", "obligationer", "blandet", "aktier"]


def test_anbefalingen_giver_forskel_i_kroner():
    d = ung()["data"]
    assert d["kommission"]["slutalder"] == 72 and d["kommission"]["forskel"] > 0


def test_horisont_og_bankrente():
    d = ung(horisont={"type": "aar", "vaerdi": 5}, bankrente_pct=3)["data"]
    assert d["horisont"]["maaneder"] == 60 and d["kommission"] is None
    bank = d["aktivklasser"]["klasser"][0]
    assert bank["real_aar_1"] == pytest.approx(1.03 / 1.018 - 1, abs=1e-4)


@pytest.mark.parametrize("kw,felt", [
    ({"foedt": "2001-13"}, "foedt"), ({"foedt": ""}, "foedt"), ({"maaned_beloeb": "x"}, "maaned_beloeb"),
    ({"horisont": {"type": "alder", "vaerdi": 90}}, "horisont"),
])
def test_fejl_ved_feltet(kw, felt):
    r = ung(**kw)
    assert not r["ok"] and r["fejl"]["felt"] == felt


def test_henvisning_over_35():
    d = ung(foedt="1985-01")["data"]
    assert d["henvis"] is True and d["forloeb"] is None


def test_det_du_allerede_har_sparet_op():
    # Produktejer 2026-12-09: en saldo uden produkt; den regnes med som en del af den ekstra opsparing.
    uden, med = ung()["data"], ung(startsaldo="25.000")["data"]
    assert med["forloeb"]["forventet"]["indbetalt"][0] == 25_000
    assert med["forloeb"]["forventet"]["indbetalt"][-1] == uden["forloeb"]["forventet"]["indbetalt"][-1] + 25_000
    assert "Det, du allerede har sparet op" in [f["titel"] for f in med["forenklinger"]]
    assert "Det, du allerede har sparet op" not in [f["titel"] for f in uden["forenklinger"]]
    for v in ("x", "-5"):
        r = ung(startsaldo=v)
        assert not r["ok"] and r["fejl"]["felt"] == "startsaldo"
