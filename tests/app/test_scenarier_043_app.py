"""Feature 043 T4303/T4304 — scenarier i app-laget: nøgletal, sammenligning, dækning, "Hvad hvis" og ændringer."""
import json

import pytest

from pensionsoverblik import app
from tests.app.test_husstand_app import IDAG, PAR
from tests.app.test_oversaet import GUIDE  # født 1963-05-01, afkast 3 %, inflation 2 %

LOEN = {**GUIDE, "person": {**GUIDE["person"], "loen": {"aarlig": 480000, "stop_alder": 65}}}
BRANCHE = {**LOEN, "antagelser": {**LOEN["antagelser"], "beregningsgrundlag": "branchestandard"}}


def tal(guide, udfald="forventet"):
    r = app.scenarie_tal(json.dumps(guide), IDAG, udfald)
    assert r["ok"], r
    return r["data"]


def test_beregn_giver_noegletal_til_forskellen():
    v = app.beregn(json.dumps(LOEN), IDAG)["data"]
    n = v["noegletal"]
    assert round(n["dig"]["fast_maaned"], -2) == v["hovedtal"]["maaned"]
    assert n["partner"] is None and n["samlet"] is None
    assert all(isinstance(k, str) for k in n["dig"]["pr_aar"])  # JSON-nøgler


def test_beregn_med_partner_giver_samlet():
    n = app.beregn(json.dumps(PAR), IDAG)["data"]["noegletal"]
    assert n["samlet"]["fast_maaned"] == pytest.approx(n["dig"]["fast_maaned"] + n["partner"]["fast_maaned"])


def test_scenarie_tal_med_egne_har_lavt_afkast():
    d = tal(LOEN)
    lavere = {**LOEN, "antagelser": {**LOEN["antagelser"], "afkast_efter_pal": 0.02}}
    assert d["dig"]["lav_maaned"] == pytest.approx(tal(lavere)["dig"]["fast_maaned"])
    assert d["dig"]["lav_maaned"] < d["dig"]["fast_maaned"]
    assert d["grundlag"] == "egne" and d["udfald"] == "forventet"


def test_scenarie_tal_lavt_forloeb_med_branchestandarden():
    forventet, lav = tal(BRANCHE), tal(BRANCHE, "lav")
    assert lav["dig"]["fast_maaned"] == pytest.approx(forventet["dig"]["lav_maaned"])
    assert lav["udfald"] == "lav" and lav["grundlag"] == "branchestandard"


def test_scenarie_tal_med_partner():
    d = tal(PAR)
    assert d["samlet"]["fast_maaned"] == pytest.approx(d["dig"]["fast_maaned"] + d["partner"]["fast_maaned"])
    assert d["samlet"]["lav_maaned"] == pytest.approx(d["dig"]["lav_maaned"] + d["partner"]["lav_maaned"])


def test_scenarie_tal_fejl_giver_felt():
    r = app.scenarie_tal(json.dumps({**GUIDE, "person": {**GUIDE["person"], "kommune": "Atlantis"}}), IDAG, "forventet")
    assert not r["ok"] and r["fejl"]["felt"] == "kommune"


def test_sammenlign_bruger_cachede_tal():
    a = tal(LOEN)["dig"]
    b = tal({**LOEN, "person": {**LOEN["person"], "loen": {"aarlig": 480000, "stop_alder": 66}}})["dig"]
    r = app.sammenlign(json.dumps(a), json.dumps(b))
    assert r["ok"]
    f = r["data"]
    assert f["fast_maaned"] == pytest.approx(b["fast_maaned"] - a["fast_maaned"])
    assert f["formue_slut"] == pytest.approx(b["formue_slut"] - a["formue_slut"])
    assert app.sammenlign(json.dumps(a), json.dumps(a))["data"]["fast_maaned"] == 0


def test_daekning():
    a = tal(LOEN)["dig"]
    behov = a["lav_maaned"] + 1000
    d = app.daekning(json.dumps(a), behov)["data"]
    assert not d["daekket"] and d["lavt"] and d["fra_alder"] >= 65
    assert d["mangler_maaned"] >= 1000 - 1
    assert app.daekning(json.dumps(a), 1000)["data"]["daekket"]


def knapper(guide):
    return {k["id"]: k for k in app.hvad_hvis(json.dumps(guide), IDAG)["data"]}


def test_hvad_hvis_uden_loen_viser_ikke_stopknapper():
    k = knapper(GUIDE)
    assert "stop_senere" not in k and "stop_tidligere" not in k
    assert {"udskyd_folkepension", "lavt_afkast"} <= k.keys()


def test_stop_et_aar_senere_og_tidligere():
    k = knapper(LOEN)
    assert k["stop_senere"]["mulig"] and k["stop_senere"]["svar"]["person"]["loen"]["stop_alder"] == 66
    assert k["stop_senere"]["som"] == "plan" and k["stop_senere"]["navn"] == "Stop ved 66"
    assert k["stop_tidligere"]["svar"]["person"]["loen"]["stop_alder"] == 64
    assert all(x["tekst"] for x in k.values())


def test_stop_tidligere_kan_ikke_ved_din_alder():
    nu = {**LOEN, "person": {**LOEN["person"], "loen": {"aarlig": 480000, "stop_alder": 63}}}
    k = knapper(nu)["stop_tidligere"]
    assert not k["mulig"] and k["hvorfor"] and k["svar"] is None


def test_udskyd_folkepension():
    k = knapper(GUIDE)["udskyd_folkepension"]
    assert k["mulig"] and k["svar"]["antagelser"]["folkepension_opsaettelse_aar"] == 1
    maks = {**GUIDE, "antagelser": {**GUIDE["antagelser"], "folkepension_opsaettelse_aar": 10}}
    assert not knapper(maks)["udskyd_folkepension"]["mulig"]


def test_lavt_afkast_er_et_scenarie():
    k = knapper(LOEN)["lavt_afkast"]
    assert k["som"] == "scenarie" and k["udfald"] == "forventet"
    assert k["svar"]["antagelser"]["afkast_efter_pal"] == pytest.approx(0.02)
    b = knapper(BRANCHE)["lavt_afkast"]
    assert b["udfald"] == "lav" and b["svar"] == BRANCHE


def test_hvad_hvis_er_data():
    assert all({"id", "tekst", "aendring", "betingelse"} <= set(vars(k)) for k in app.HVAD_HVIS)


def test_aendringer():
    b = {**LOEN, "person": {**LOEN["person"], "loen": {"aarlig": 480000, "stop_alder": 66}},
         "antagelser": {**LOEN["antagelser"], "afkast_efter_pal": 0.02}}
    tekster = app.aendringer(json.dumps(LOEN), json.dumps(b))["data"]
    assert "Stopalder: 65 år → 66 år" in tekster
    assert "Afkast efter PAL-skat: 3 % → 2 %" in tekster
    assert app.aendringer(json.dumps(LOEN), json.dumps(LOEN))["data"] == []
    o = {**LOEN, "ordninger": [{**LOEN["ordninger"][0], "udbetaling_start_alder": 66}]}
    assert any(t.startswith("Dine ordninger") for t in app.aendringer(json.dumps(LOEN), json.dumps(o))["data"])
