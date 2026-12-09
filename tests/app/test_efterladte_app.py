"""022 T013: "Hvis din partner dør" gennem indgangslaget. Tallene er kernens (efterladte.py); indgangen vælger,
hvem der er den efterlevende, regner standardalderen fra registret og omformaterer til dagens kroner."""
import json
from datetime import date

from pensionskerne.efterladte import forventet_levealder
from pensionsoverblik import app
from pensionsoverblik.oversaet import til_husstand
from tests.app.test_husstand_app import IDAG, PAR, PARTNER_PROFIL
from tests.app.test_oversaet import GUIDE

LIVRENTE = {"id": "p2", "type": "livsvarig", "saldo": 600000, "aarlig_indbetaling": 0, "udbetaling_start_alder": 67,
            "oprettet": "2010-01-01", "efterlevende": {"procent": 60, "aar": 10}}


def regn(guide=PAR, hvem="partner", alder=None):
    return app.efterladt(json.dumps(guide), IDAG, hvem, alder)


def test_svaret_har_foer_efter_og_aendringer():
    r = regn(alder=75)
    assert r["ok"], r
    d = r["data"]
    assert d["hvem"] == "partner" and d["alder"] == 75 and d["doedsaar"] == 1965 + 75
    assert d["foer"] == app.beregn(json.dumps(PAR), IDAG)["data"]["hovedtal"]["maaned"]   # hovedtallet før
    assert d["efter"] > 0 and d["boligudgift"] >= 0
    assert {a["kode"] for a in d["aendringer"]} >= {"enlig"}
    json.dumps(r, allow_nan=False)


def test_hvis_du_doer_er_partneren_den_efterlevende():
    d = regn(hvem="dig", alder=80)["data"]
    assert d["doedsaar"] == 1963 + 80
    assert d["foer"] == app.beregn(json.dumps(PAR), IDAG)["data"]["husstand"]["partner"]["hovedtal"]["maaned"]


def test_standardalderen_er_middellevetiden():
    d = regn()["data"]
    assert d["alder"] == d["standard_alder"] == forventet_levealder(date(1965, 2, 1), date.fromisoformat(IDAG), 2026)


def test_alder_foer_i_dag_giver_fejl_paa_feltet():
    r = regn(alder=50)
    assert not r["ok"] and r["fejl"]["felt"] == "efterladt.alder"


def test_kraever_en_partner_med_profil():
    r = regn(guide=GUIDE)
    assert not r["ok"] and r["fejl"]["felt"] == "person.partner"


def test_livrentens_daekning_oversaettes():
    guide = {**PAR, "person": {**PAR["person"], "partner": {
        **PAR["person"]["partner"], "profil": {**PARTNER_PROFIL, "ordninger": PARTNER_PROFIL["ordninger"] + [LIVRENTE]}}}}
    _, _, b, _ = til_husstand(guide)
    d = next(o for o in b.ordninger if o.id == "p2").efterlevende
    assert d.procent == 0.6 and d.aar == 10
    assert "EFTERLADT_LIVRENTE_OPHOERER" not in {a["kode"] for a in regn(guide, alder=75)["data"]["advarsler"]}
