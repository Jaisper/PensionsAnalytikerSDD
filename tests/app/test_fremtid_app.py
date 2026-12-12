"""U01 T107: Din fremtid gennem indgangen. Svaret er i dagens kroner pr. måned, afrundet, med kilde og år for
lønnen og folkepensionsalderen. Visningen omformaterer kun."""
import json

import pytest

from pensionsoverblik import app

IDAG = "2026-12-09"
SVAR = {"foedt": "2001-01", "fag": "sygeplejerske"}


def fremtid(**kw):
    return app.din_fremtid(json.dumps({**SVAR, **kw}), IDAG)


def test_svaret():
    r = fremtid()
    assert r["ok"], r
    d = r["data"]
    assert d["henvis"] is False
    assert d["fag"]["navn"] == "Sygeplejerske" and d["fag"]["aar"] == 2025 and "LONS20" in d["fag"]["kilde"]
    h = d["horisont"]
    assert (h["folkepensionsalder"], h["status"], h["tidligste_udbetaling"], h["udbetaling_alder"]) == (74.5, "forventet", 71.5, 75)
    assert "DREAM" in h["kilde"]
    p = d["pension"]
    assert set(p) == {"lav", "forventet", "hoej"}
    assert p["lav"]["netto"] <= p["forventet"]["netto"] <= p["hoej"]["netto"]
    assert all(isinstance(v, int) for v in p["forventet"].values())
    assert p["forventet"]["netto"] == pytest.approx(
        p["forventet"]["folkepension"] + p["forventet"]["atp"] + p["forventet"]["arbejdsmarkedspension"], abs=2)
    assert d["uden_pension"] < p["lav"]["netto"]
    assert d["en_ting"]["ekstra"] == 1000 and d["en_ting"]["mere"] > 0
    l = d["loen"]
    assert l["egne"] == [] and 0.14 < l["pensionsandel"] < 0.15 and l["vaekst"] == 0.012
    assert len(l["kurve"]["alder"]) == len(l["kurve"]["maaned"]) > 40
    assert d["depot"]["forventet"]["depot"][-1] > 0
    assert d["afkast"]["kilde"].startswith("Rådet for Afkastforventninger")
    assert "forenkling:ung_enlig" in d["flag"]
    assert "Regnet som enlig" in [f["titel"] for f in d["forenklinger"]]


def test_rettelser_er_mine_og_regnes_med():
    d = fremtid(startloen="40.000", loen_40="55000", pension_pct="12,5")["data"]
    l = d["loen"]
    assert l["egne"] == ["startloen", "loen_40", "pensionsandel"]
    assert l["pensionsandel"] == 0.125 and l["loen_40"] == 55_000


def test_ingen_arbejdsgiverpension():
    d = fremtid(har_pension=False)["data"]
    assert d["pension"]["forventet"]["arbejdsmarkedspension"] == 0
    assert d["pension"]["forventet"]["netto"] == d["uden_pension"]


def test_henvisning():
    assert fremtid(foedt="1980-05")["data"] == {"henvis": True}


@pytest.mark.parametrize("kw, felt", [({"foedt": ""}, "foedt"), ({"fag": ""}, "fag"), ({"fag": "astronaut"}, "fag"),
                                      ({"startloen": "abc"}, "startloen"), ({"loen_40": "1000"}, "loen_40"),
                                      ({"pension_pct": "40"}, "pensionsandel")])
def test_fejl_ved_feltet(kw, felt):
    r = fremtid(**kw)
    assert not r["ok"] and r["fejl"]["felt"] == felt and r["fejl"]["besked"]


def test_fagkataloget():
    r = app.fagkatalog()
    fag = r["data"]["fag"]
    # Produktejer 2026-12-09: de kuraterede fag, alle øvrige arbejdsfunktioner i LONS20 og "andet".
    assert r["ok"] and 300 <= len(fag) <= 450
    assert {"id": "sygeplejerske", "navn": "Sygeplejerske", "soeg": ["sygeplejerske", "sygepleje"]} in fag


def test_json_uden_nan():
    json.dumps(fremtid(), allow_nan=False)


def test_ekstra_beloeb_fra_siden():
    import json
    from pensionsoverblik import app
    svar = {"foedt": "2001-01", "fag": "sygeplejerske", "ekstra_maaned": "750"}
    d = app.din_fremtid(json.dumps(svar), "2026-12-09")["data"]
    assert d["en_ting"]["ekstra"] == 750 and d["en_ting"]["mere"] > 0
    fejl = app.din_fremtid(json.dumps({**svar, "ekstra_maaned": "-5"}), "2026-12-09")
    assert fejl["ok"] is False and fejl["fejl"]["felt"] == "maaned_beloeb"


def test_en_ting_for_hvert_afkast():
    m = fremtid()["data"]["en_ting"]["mere_niveau"]
    assert set(m) == {"lav", "forventet", "hoej"} and all(isinstance(v, int) for v in m.values())
    assert m["lav"] < m["forventet"] < m["hoej"]


def test_opsparet_fra_siden_taeller_med():
    uden = fremtid(ekstra_maaned="0")["data"]["en_ting"]
    med = fremtid(ekstra_maaned="0", startsaldo="50.000")["data"]["en_ting"]
    assert uden["mere"] == 0 and med["startsaldo"] == 50000 and med["mere"] > 0
    fejl = fremtid(startsaldo="-5")
    assert fejl["ok"] is False and fejl["fejl"]["felt"] == "startsaldo"
