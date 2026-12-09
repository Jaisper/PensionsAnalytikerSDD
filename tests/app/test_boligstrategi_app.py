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


TILBUD = {"rente_pct": 3.5, "loebetid_aar": 20, "afdragsfri_aar": 5, "gebyr": 15000}
PRIORITET = {**GUIDE_LAAN, "boliger": [{**GUIDE_LAAN["boliger"][0], "prioritetstilbud": TILBUD}]}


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
    bolig.update(aendring["bolig"])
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
    # Revision 2026-12-08: "foer_stop", "pensionistlaan" og "betal_boligskat"; "prioritet" kun med et tilbud
    assert [s["id"] for s in d["strategier"]] == ["behold", "afdragsfri_pension", "nedsparing", "indfri", "foer_stop",
                                                  "pensionistlaan", "betal_boligskat"]
    behold = d["strategier"][0]
    assert behold["aendring"] == {"laan": {}, "nye_laan": [], "fjern_laan": [], "opsparing": {}, "bolig": {}}
    assert behold["laanbarhed"] is None
    for s in d["strategier"]:
        if s["mulig"]:
            assert s["maaned"] % 100 == 0 and isinstance(s["robust"], bool)


@pytest.mark.parametrize("sid", ["afdragsfri_pension", "nedsparing", "indfri", "pensionistlaan", "prioritet"])
def test_anvend_giver_strategiens_maal(sid):
    d = strategier(PRIORITET if sid == "prioritet" else GUIDE_LAAN)
    s = next(x for x in d["strategier"] if x["id"] == sid)
    assert s["mulig"]
    efter = anvend(PRIORITET if sid == "prioritet" else GUIDE_LAAN, s["aendring"])
    if sid == "prioritet":   # uden realkreditlån er der ingen strategier; lånet er tilbuddets
        (l,) = til_kerne(efter)[0].boliger[0].laan
        assert (l.type, l.rente, l.bidragssats, l.restgaeld) == ("bank", 0.035, 0.0, 1_515_000)
        assert strategier(efter)["strategier"] == []
        return
    efter = strategier(efter)
    assert next(x for x in efter["strategier"] if x["id"] == "behold")["maaned"] == s["maaned"]


def test_kernens_fejl_ved_feltet():
    guide = med(GUIDE, {**HUS, "laan": [{**LAAN, "omlaegning_aar": 2028, "omlaegning_loebetid_aar": 40}]})
    r = app.boligstrategier(json.dumps(guide), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "boliger[hus].laan[l1].omlaegning_loebetid_aar"


def test_prioritetstilbuddet_oversaettes():
    t = til_kerne(PRIORITET)[0].boliger[0].prioritetstilbud
    assert (t.rente, t.loebetid_aar, t.afdragsfri_aar, t.gebyr, t.variabel) == (0.035, 20, 5, 15_000, True)
    assert til_kerne({**PRIORITET, "boliger": [{**PRIORITET["boliger"][0], "prioritetstilbud": {"loebetid_aar": 20}}]}
                     )[0].boliger[0].prioritetstilbud is None


def test_prioritetstilbud_valideres():
    guide = {**PRIORITET, "boliger": [{**PRIORITET["boliger"][0], "prioritetstilbud": {**TILBUD, "afdragsfri_aar": 25}}]}
    r = app.boligstrategier(json.dumps(guide), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "boliger[hus].prioritetstilbud.afdragsfri_aar"


def test_laanbarheden_i_guidens_form():
    s = next(x for x in strategier(PRIORITET)["strategier"] if x["id"] == "prioritet")
    l = s["laanbarhed"]
    assert l["status"] in {"laanbar", "usikker", "svaer"} and l["raadighed_maaned"] % 100 == 0
    assert l["stressrente_pct"] == 4.5 and isinstance(l["gaeldsfaktor"], float)
