"""Feature 042 T006 — opdelt ratepension i app-laget: oversættelse af guidens `opdeling` (andele i %), forløbene i
visningen og fejl ved forløbets felt."""
import json

from pensionsoverblik import app
from pensionsoverblik.oversaet import til_kerne
from tests.app.test_husstand_app import IDAG
from tests.app.test_oversaet import GUIDE


def delt(*dele, **felter):
    g = json.loads(json.dumps(GUIDE))
    g["ordninger"][0].update(opdeling=[{"andel_pct": p, "udbetaling_start_alder": s, "udbetaling_aar": a}
                                       for p, s, a in dele], **felter)
    return g


def test_oversaettelse():
    profil, _ = til_kerne(delt((40, 65, 10), (60, 75, 12)))
    d = profil.ordninger[0].opdeling
    assert [(x.andel, x.udbetaling_start_alder, x.udbetaling_aar) for x in d] == [(0.4, 65, 10), (0.6, 75, 12)]
    profil, _ = til_kerne(GUIDE)
    assert profil.ordninger[0].opdeling == ()
    profil, _ = til_kerne(delt())  # tom liste = uopdelt
    assert profil.ordninger[0].opdeling == ()


def test_forloebene_i_visningen():
    v = app.beregn(json.dumps(delt((50, 65, 10), (50, 75, 10))), IDAG)
    assert v["ok"]
    ider = {k["id"] for a in v["data"]["aar"] for k in a["kilder"] if k["type"] == "ratepension"}
    assert ider == {"o1#1", "o1#2"}
    alle = [a for k in ("hovedtal_advarsler", "generelle_advarsler") for a in v["data"].get(k, [])]
    kort = json.dumps(v["data"], ensure_ascii=False)
    assert "OPDELING_TJEK_SELSKAB" in kort or any(a["kode"] == "OPDELING_TJEK_SELSKAB" for a in alle)


def test_fejl_ved_forloebets_felt():
    r = app.beregn(json.dumps(delt((50, 65, 10), (50, 75, 7))), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "ordninger[o1#2].udbetaling_aar"
    r = app.beregn(json.dumps(delt((50, 65, 10), (40, 75, 10))), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "ordninger[o1].opdeling"


def test_ugyldig_andel_peger_paa_opdelingen():
    r = app.beregn(json.dumps(delt(("x", 65, 10), (50, 75, 10))), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "ordninger[o1].opdeling"


def test_sidste_rate_pr_ordning():
    # PBL § 8, stk. 1, nr. 3 og § 11 A, stk. 1, nr. 4: sidste rate senest 30 år efter pensionsudbetalingsalderen
    # for den konkrete ordning, ikke 30 år efter den valgte start.
    import math
    g = app.beregn(json.dumps(GUIDE), IDAG)["data"]["graenser"]
    o = g["ordninger"]["o1"]
    assert o["sidste_rate"] == math.ceil(o["tidligste"]) + g["ratepension_aar"]["maks"]
    g = json.loads(json.dumps(GUIDE))
    g["ordninger"][0].update(tidligste_udbetalingsalder=60, udbetaling_start_alder=69, udbetaling_aar=22)
    v = app.beregn(json.dumps(g), IDAG)
    assert v["ok"] and v["data"]["graenser"]["ordninger"]["o1"]["sidste_rate"] == 90
    g["ordninger"][0]["udbetaling_aar"] = 23
    r = app.beregn(json.dumps(g), IDAG)
    assert not r["ok"] and "90-årig" in r["fejl"]["besked"]
