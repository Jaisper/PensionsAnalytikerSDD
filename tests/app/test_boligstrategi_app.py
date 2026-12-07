"""014i T805: lånestrategierne gennem oversættelse og indgang. Ændringen står i guidens form, så "Anvend" kan
lægge den ind, og et anvendt forslag giver samme mål som kernens strategi."""
import json

import pytest

from pensionsoverblik import app
from pensionsoverblik.oversaet import til_kerne
from tests.app.test_bolig_app import HUS, LAAN, med
from tests.app.test_husstand_app import IDAG
from tests.app.test_oversaet import GUIDE

BANK = {"id": "b1", "type": "bank", "saldo": 300000, "i_plan": True}
STOR = {**LAAN, "restgaeld": 1500000, "restloebetid_aar": 25}
GUIDE_LAAN = {**med(GUIDE, {**HUS, "laan": [STOR]}), "person": {**GUIDE["person"], "opsparing": [BANK]}}


def strategier(guide=GUIDE_LAAN):
    r = app.boligstrategier(json.dumps(guide), IDAG)
    assert r["ok"], r
    return r["data"]


def anvend(guide, aendring):
    """Som "Anvend" i brugerfladen: felter pr. lån, nye og fjernede lån og nye saldi."""
    g = json.loads(json.dumps(guide))
    bolig = g["boliger"][0]
    bolig["laan"] = [{**l, **aendring["laan"].get(l["id"], {})} for l in bolig["laan"] if l["id"] not in aendring["fjern_laan"]]
    bolig["laan"] += aendring["nye_laan"]
    g["person"]["opsparing"] = [{**a, "saldo": aendring["opsparing"].get(a["id"], a["saldo"])} for a in g["person"]["opsparing"]]
    return g


def test_omlaegningen_oversaettes():
    profil, _ = til_kerne(med(GUIDE, {**HUS, "laan": [{**LAAN, "omlaegning_aar": 2028, "omlaegning_loebetid_aar": 30,
                                                       "omlaegning_afdragsfri_aar": 10}]}))
    l, = profil.boliger[0].laan
    assert (l.omlaegning_aar, l.omlaegning_loebetid_aar, l.omlaegning_afdragsfri_aar) == (2028, 30, 10)
    assert til_kerne(med(GUIDE, {**HUS, "laan": [LAAN]}))[0].boliger[0].laan[0].omlaegning_afdragsfri_aar == 0


def test_uden_laan_ingen_strategier():
    assert strategier(med(GUIDE, HUS)) == {"bolig_id": None, "strategier": [], "bedste": None, "evalueret": 0}


def test_strategierne_med_tal_og_aendring():
    d = strategier()
    assert d["bolig_id"] == "hus" and d["bedste"] in {s["id"] for s in d["strategier"]}
    assert [s["id"] for s in d["strategier"]] == ["behold", "afdragsfri_pension", "nedsparing", "indfri"]
    behold = d["strategier"][0]
    assert behold["aendring"] == {"laan": {}, "nye_laan": [], "fjern_laan": [], "opsparing": {}}
    for s in d["strategier"]:
        if s["mulig"]:
            assert s["maaned"] % 100 == 0 and isinstance(s["robust"], bool)


@pytest.mark.parametrize("sid", ["afdragsfri_pension", "nedsparing", "indfri"])
def test_anvend_giver_strategiens_maal(sid):
    d = strategier()
    s = next(x for x in d["strategier"] if x["id"] == sid)
    assert s["mulig"]
    efter = strategier(anvend(GUIDE_LAAN, s["aendring"]))
    assert next(x for x in efter["strategier"] if x["id"] == "behold")["maaned"] == s["maaned"]


def test_kernens_fejl_ved_feltet():
    guide = med(GUIDE, {**HUS, "laan": [{**LAAN, "omlaegning_aar": 2028, "omlaegning_loebetid_aar": 40}]})
    r = app.boligstrategier(json.dumps(guide), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "boliger[hus].laan[l1].omlaegning_loebetid_aar"
