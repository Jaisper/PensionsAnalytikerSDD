"""014a T010–T011: boliger gennem oversættelse, visning og indgang. Boligerne er husstandens og står én gang i
guidens JSON; hver persons profil får sin egen ejerandel. Visningen omformaterer kun kernens tal."""
import json

import pytest

from pensionsoverblik import app
from pensionsoverblik.katalog import ADVARSLER
from pensionsoverblik.oversaet import til_husstand, til_kerne
from tests.app.test_husstand_app import IDAG, PAR
from tests.app.test_oversaet import GUIDE

HUS = {"id": "hus", "type": "parcelhus", "anvendelse": "helaar", "navn": "Huset", "ejendomsvaerdi": 3000000,
       "grundvaerdi": 1000000, "kommune": "", "erhvervet_senest_1998": False, "vaerdi": 4000000,
       "skatterabat": None, "indefrysning_aar": None, "indefrosset_gaeld": None}


def med(guide, *boliger):
    return {**guide, "boliger": list(boliger)}


def test_bolig_oversaettes_med_egen_andel():
    profil, _ = til_kerne(med(GUIDE, HUS))
    b, = profil.boliger
    assert (b.id, b.type, b.ejendomsvaerdi, b.ejerandel, b.kommune, b.skatterabat) == (
        "hus", "parcelhus", 3000000, 1.0, None, None)


def test_par_deler_boligen_efter_ejerandel():
    hus = {**HUS, "ejerandel_pct": 50, "ejerandel_partner_pct": 50}
    a, _, b, _ = til_husstand(med(PAR, hus))
    assert a.boliger[0].ejerandel == 0.5 and b.boliger[0].ejerandel == 0.5


def test_en_bolig_kun_partneren_ejer_staar_kun_hos_partneren():
    hus = {**HUS, "ejerandel_pct": 0, "ejerandel_partner_pct": 100}
    a, _, b, _ = til_husstand(med(PAR, hus))
    assert a.boliger == () and b.boliger[0].ejerandel == 1.0


def test_ejerandele_over_100_procent_er_en_fejl_ved_feltet():
    hus = {**HUS, "ejerandel_pct": 60, "ejerandel_partner_pct": 60}
    r = app.beregn(json.dumps(med(PAR, hus)), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "boliger[hus].ejerandel_pct"


def test_kernens_feltfejl_peger_paa_boligens_felt():
    r = app.beregn(json.dumps(med(GUIDE, {**HUS, "ejendomsvaerdi": -1})), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "boliger[hus].ejendomsvaerdi"


def test_uden_boliger_ingen_boligvisning_og_samme_hovedtal():
    uden = app.beregn(json.dumps(GUIDE), IDAG)["data"]
    med_hus = app.beregn(json.dumps(med(GUIDE, HUS)), IDAG)["data"]
    assert uden["boliger"] is None and "bolig" not in uden["hovedtal"]
    assert med_hus["hovedtal"]["maaned"] == uden["hovedtal"]["maaned"]


def test_visningen_viser_boligen_i_dagens_kroner():
    v = app.beregn(json.dumps(med(GUIDE, HUS)), IDAG)["data"]
    b, = v["boliger"]["liste"]
    n = len(v["boliger"]["aldre"])
    assert b["id"] == "hus" and len(b["skat_maaned"]) == n and len(b["frivaerdi"]) == n
    aar0 = v["aar"][0]
    assert b["skat_maaned"][0] == pytest.approx(aar0["boligskat"] * aar0["realfaktor"] / 12)
    assert b["frivaerdi"][0] == pytest.approx(4000000)  # ingen gæld; værdien følger inflationen
    assert v["boliger"]["aldre"][0] == v["aar"][0]["alder"]


def test_hovedtallet_faar_heraf_til_bolig_og_tilbage():
    v = app.beregn(json.dumps(med(GUIDE, HUS)), IDAG)["data"]
    h = v["hovedtal"]
    fra = next(a for a in v["aar"] if a["alder"] == h["fra_alder"])
    heraf = round(fra["boligskat"] * fra["realfaktor"] / 12, -2)
    assert h["bolig"] == {"maaned": heraf, "tilbage": h["maaned"] - heraf, "alder": h["fra_alder"]}


def test_satserne_viser_grundskyldspromillen():
    v = app.beregn(json.dumps(med(GUIDE, HUS)), IDAG)["data"]
    s = next(x for x in v["satser"] if x["id"] == "grundskyld.aarhus")
    assert s["vaerdi"] == 0.006 and s["status"] == "verificeret"


def test_advarslerne_staar_ved_boligerne():
    v = app.beregn(json.dumps(med(GUIDE, HUS)), IDAG)["data"]
    assert {a["kode"] for a in v["boliger"]["advarsler"]} == {"BOLIG_RABAT_UKENDT", "BOLIG_INDEFRYSNING_UKENDT"}
    assert all(ADVARSLER[k]["placering"] == "bolig" for k in ("BOLIG_RABAT_UKENDT", "BOLIG_INDEFRYSNING_UKENDT"))
    oplyst = {**HUS, "skatterabat": 0, "indefrysning_aar": 0}
    v = app.beregn(json.dumps(med(GUIDE, oplyst)), IDAG)["data"]
    assert v["boliger"]["advarsler"] == []


def test_samlet_for_par_har_boligskat_pr_person():
    hus = {**HUS, "ejerandel_pct": 50, "ejerandel_partner_pct": 50}
    v = app.beregn(json.dumps(med(PAR, hus)), IDAG)["data"]
    assert v["boliger"] and v["husstand"]["partner"]["boliger"]


# ── 014b T109: lån ───────────────────────────────────────────────────────────
LAAN = {"id": "l1", "type": "fast", "restgaeld": 1000000, "rente_pct": 3, "bidrag_pct": 0.5,
        "restloebetid_aar": 20, "afdragsfri_til_aar": None}


def test_laan_oversaettes_med_procenter():
    profil, _ = til_kerne(med(GUIDE, {**HUS, "laan": [LAAN]}))
    l, = profil.boliger[0].laan
    assert (l.id, l.type, l.restgaeld, l.restloebetid_aar, l.afdragsfri_til_aar) == ("l1", "fast", 1000000, 20, None)
    assert (l.rente, l.bidragssats) == pytest.approx((0.03, 0.005))


def test_laanets_feltfejl_peger_paa_laanet():
    r = app.beregn(json.dumps(med(GUIDE, {**HUS, "laan": [{**LAAN, "restloebetid_aar": 0}]})), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "boliger[hus].laan[l1].restloebetid_aar"


def test_heraf_til_bolig_med_ydelse_og_panelet_med_restgaeld():
    v = app.beregn(json.dumps(med(GUIDE, {**HUS, "laan": [LAAN]})), IDAG)["data"]
    h = v["hovedtal"]
    fra = next(a for a in v["aar"] if a["alder"] == h["fra_alder"])
    assert h["bolig"]["maaned"] == round(fra["boligudgift"] * fra["realfaktor"] / 12, -2)
    assert fra["boligudgift"] > fra["boligskat"] and fra["renteudgifter"] > 0
    b, = v["boliger"]["liste"]
    assert len(b["ydelse_maaned"]) == len(b["restgaeld"]) == len(v["boliger"]["aldre"])
    assert b["restgaeld"][0] > 0 and b["ydelse_maaned"][0] > 0


def test_csv_har_renteudgifter_og_boligudgifter():
    d = app.eksport(json.dumps(med(GUIDE, {**HUS, "laan": [LAAN]})), IDAG)["data"]
    hoved = d["csv"].splitlines()[0].split(";")
    assert "Renter og bidrag" in hoved and "Boligudgifter" in hoved


def test_boligkortet_har_fuld_opdeling_pr_maaned():
    v = app.beregn(json.dumps(med(GUIDE, {**HUS, "erhvervet_senest_1998": True, "skatterabat": 1000, "laan": [LAAN]})), IDAG)["data"]
    b, = v["boliger"]["liste"]
    i = 0
    poster = b["poster"]
    navne = [p["noegle"] for p in poster]
    assert navne == ["ejendomsvaerdiskat", "nedslag", "modregnet", "udenlandsk_skat", "grundskyld", "skatterabat",
                     "indefrosset", "pensionistlaan", "rente_bidrag", "tilskrevet", "afdrag", "husleje", "boligafgift"]   # 014g og 014c: 0 uden udland og leje
    i_alt = sum(p["maaned"][i] for p in poster)
    assert i_alt == pytest.approx(b["skat_maaned"][i] + b["ydelse_maaned"][i])
    assert next(p for p in poster if p["noegle"] == "nedslag")["maaned"][i] < 0


# ── 014b T112: variabel rente 2 procentpoint højere ─────────────────────────────

def test_rentestress_uden_variabel_rente_er_tom():
    r = app.rentestress(json.dumps(med(GUIDE, {**HUS, "laan": [LAAN]})), IDAG)
    assert r["ok"] and r["data"] is None


def test_rentestress_viser_boligudgiften_foer_og_efter():
    guide = med(GUIDE, {**HUS, "laan": [{**LAAN, "type": "variabel"}]})
    normal = app.beregn(json.dumps(guide), IDAG)["data"]
    r = app.rentestress(json.dumps(guide), IDAG)
    assert r["ok"]
    d = r["data"]
    assert d["stigning"] == 0.02
    dig = d["dig"]
    assert dig["foer"] == normal["hovedtal"]["bolig"]
    assert dig["efter"]["maaned"] > dig["foer"]["maaned"]
    assert dig["efter"]["tilbage"] < dig["foer"]["tilbage"]
    assert d["partner"] is None
    # Hovedtallet i beregningen er uændret: stigningen er et scenarie (T112).
    assert app.beregn(json.dumps(guide), IDAG)["data"]["hovedtal"] == normal["hovedtal"]


# ── 014e T207: historisk prisudvikling gennem app og visning ──────────────────

def test_prisudvikling_oversaettes_og_vises():
    guide = med(GUIDE, HUS)
    guide["antagelser"] = {**(guide.get("antagelser") or {}), "boligpris": "historisk", "boligpris_vindue": 20}
    _, a = til_kerne(guide)
    assert (a.boligpris, a.boligpris_vindue) == ("historisk", 20)
    v = app.beregn(json.dumps(guide), IDAG)["data"]
    x = v["boliger"]["liste"][0]
    assert len(x["vaerdi_lav"]) == len(x["vaerdi"]) == len(x["vaerdi_hoej"]) == len(x["frivaerdi_lav"])
    assert x["vaerdi_lav"][-1] < x["vaerdi"][-1] < x["vaerdi_hoej"][-1]
    p = x["prisudvikling"]
    assert p["omraade_navn"] == "Landsdel Østjylland" and p["fra"] == p["til"] - 20 and p["aarsag"] is None
    assert p["serie"][0][0] == 1992 and p["serie"][0][1] == 100        # realt indeks, første år = 100
    assert p["hentet"] and "EJ56" in p["kilde"]                          # kilden vises ved grafen
    koder = [a["kode"] for a in v["boliger"]["advarsler"]]
    assert "BOLIGPRIS_HISTORIK" in koder


def test_uden_valg_ingen_prisudvikling():
    v = app.beregn(json.dumps(med(GUIDE, HUS)), IDAG)["data"]
    x = v["boliger"]["liste"][0]
    assert x["prisudvikling"] is None and x["vaerdi_lav"] == x["vaerdi"]


# ── 014g T307: boliger i udlandet gennem app og visning ───────────────────────

SVENSK = {"id": "se", "type": "sommerhus", "anvendelse": "fritid", "navn": "Sommerhus Sverige", "land": "SE",
          "ejendomsvaerdi": 1500000, "taxeringsvaerdi": 1000000, "vaerdi": 2500000, "dbo_fritaget": False,
          "laan": [{"id": "l1", "type": "fast", "restgaeld": 500000, "rente_pct": 3, "bidragssats_pct": 0,
                    "restloebetid_aar": 20}]}
SPANSK = {"id": "es", "type": "sommerhus", "anvendelse": "fritid", "land": "andet", "valuta": "EUR",
          "ejendomsvaerdi": 1000000, "lokal_skat_aar": 1000, "vaerdi": 200000, "dbo_fritaget": True}


def test_udland_oversaettes():
    profil, _ = til_kerne(med(GUIDE, HUS, SVENSK, SPANSK))
    _, se, es = profil.boliger
    assert (se.land, se.valuta, se.taxeringsvaerdi, se.lokal_skat_aar) == ("SE", "SEK", 1000000, None)
    assert (es.land, es.valuta, es.lokal_skat_aar, es.dbo_fritaget) == ("andet", "EUR", 1000, True)
    assert profil.boliger[0].valuta == "DKK"


def test_udland_vises_med_poster_og_kurs():
    v = app.beregn(json.dumps(med(GUIDE, HUS, SVENSK, SPANSK)), IDAG)["data"]
    b = {x["id"]: x for x in v["boliger"]["liste"]}
    noegler = [p["noegle"] for p in b["se"]["poster"]]
    assert {"udenlandsk_skat", "modregnet"} <= set(noegler)
    for x in b.values():          # posterne summerer til boligskat plus ydelse
        for i in range(len(v["boliger"]["aldre"])):
            assert sum(p["maaned"][i] for p in x["poster"]) == pytest.approx(
                x["skat_maaned"][i] + x["ydelse_maaned"][i], abs=0.01)
    k = v["boliger"]["valuta"]
    assert set(k["kurser"]) == {"SEK", "EUR"} and k["dato"] and "Nationalbank" in k["kilde"]
    koder = [a["kode"] for a in v["boliger"]["advarsler"]]
    assert koder.count("UDLAND_GRUNDLAG") == 2 and "UDLAND_DBO" in koder
    assert any(s["id"] == "valuta.kurser" for s in v["satser"])


def test_danske_boliger_har_ingen_valutadel():
    v = app.beregn(json.dumps(med(GUIDE, HUS)), IDAG)["data"]
    assert v["boliger"]["valuta"] is None


# ── 014c T406: salg, køb og leje gennem app og visning ────────────────────────

def test_salg_og_koeb_oversaettes_og_vises():
    hus = {**HUS, "salgsaar": 2030, "salgspris": None, "salgsomkostninger": 80000, "provenu_i_plan": False,
           "husleje_maaned": None}
    ny = {"id": "ny", "type": "ejerlejlighed", "anvendelse": "helaar", "ejendomsvaerdi": 1600000, "grundvaerdi": 300000,
          "koebsaar": 2031, "koebspris": 2000000}
    profil, _ = til_kerne(med(GUIDE, hus, ny))
    h, n = profil.boliger
    assert (h.salgsaar, h.salgsomkostninger, h.provenu_i_plan) == (2030, 80000, False)
    assert (n.koebsaar, n.koebspris) == (2031, 2000000)
    v = app.beregn(json.dumps(med(GUIDE, hus, ny)), IDAG)["data"]
    b = {x["id"]: x for x in v["boliger"]["liste"]}
    assert max(b["hus"]["provenu"]) > 0 and max(b["ny"]["koebt"]) > 0
    assert len(b["hus"]["provenu"]) == len(v["boliger"]["aldre"])


def test_leje_er_en_post_og_en_boligudgift():
    hus = {**HUS, "salgsaar": 2030, "husleje_maaned": 8000}
    v = app.beregn(json.dumps(med(GUIDE, hus)), IDAG)["data"]
    x, = v["boliger"]["liste"]
    leje = next(p for p in x["poster"] if p["noegle"] == "husleje")
    assert leje["titel"] == "Husleje" and max(leje["maaned"]) == pytest.approx(8000, rel=0.01)
    for i in range(len(v["boliger"]["aldre"])):
        assert sum(p["maaned"][i] for p in x["poster"]) == pytest.approx(
            x["skat_maaned"][i] + x["ydelse_maaned"][i] + x["husleje_maaned"][i], abs=0.01)


LEJEBOLIG = {"id": "leje", "type": "leje", "anvendelse": "helaar", "navn": "Lejligheden", "husleje_maaned": 6000,
             "areal_m2": 60, "ejerandel_pct": 100}


def test_lejebolig_oversaettes_uden_ejendomsvaerdi():
    """014f T506: en lejebolig har husleje og areal; ejendomsværdien er 0."""
    profil, _ = til_kerne(med(GUIDE, LEJEBOLIG))
    b, = profil.boliger
    assert (b.type, b.husleje_maaned, b.areal_m2, b.ejendomsvaerdi) == ("leje", 6000, 60, 0)


def test_boligydelse_er_et_kort_og_vises_ved_boligen():
    """014f T506: kortet "Boligydelse" i grafen og sammensætningen; boligpanelet har ydelsen pr. måned."""
    svar = med(GUIDE, LEJEBOLIG)
    v = app.beregn(json.dumps(svar), IDAG)["data"]
    b = v["boliger"]
    x, = b["liste"]
    assert max(next(p for p in x["poster"] if p["noegle"] == "husleje")["maaned"]) == pytest.approx(6000, rel=0.01)
    assert len(b["boligydelse_maaned"]) == len(b["aldre"])
    assert max(b["boligydelse_maaned"]) > 0
    assert "BOLIGYDELSE_FORBEHOLD" in {a["kode"] for a in b["advarsler"]}
    kort = {k["noegle"] for k in v["kort"]}
    assert "boligydelse" in kort


TILLAEGSLAAN = {"id": "t", "type": "fast", "restgaeld": 400000, "rente_pct": 4, "bidrag_pct": 0.5,
                "restloebetid_aar": 20, "optaget_aar": 2028, "provenu_i_plan": False}
NEDSPARING = {"id": "n", "type": "nedsparing", "rente_pct": 5, "bidrag_pct": 1, "optaget_aar": 2027,
              "udbetaling_aar": 60000, "udbetaling_antal_aar": 5}


def test_frivaerdilaan_oversaettes():
    """014d T606: tillægslån og nedsparingslån fra guiden."""
    profil, _ = til_kerne(med(GUIDE, {**HUS, "laan": [TILLAEGSLAAN, NEDSPARING]}))
    t, n = profil.boliger[0].laan
    assert (t.type, t.restgaeld, t.optaget_aar, t.provenu_i_plan) == ("fast", 400000, 2028, False)
    assert (n.type, n.restgaeld, n.udbetaling_aar, n.udbetaling_antal_aar, n.optaget_aar) == ("nedsparing", 0, 60000, 5, 2027)
    assert n.rente == pytest.approx(0.05)


def test_frivaerdilaan_vises_ved_boligen():
    """014d T606: posten "Renter lagt til gælden" og pengene fra lånet pr. år; posterne summer til boligudgiften."""
    v = app.beregn(json.dumps(med(GUIDE, {**HUS, "laan": [NEDSPARING]})), IDAG)["data"]
    x, = v["boliger"]["liste"]
    tilskrevet = next(p for p in x["poster"] if p["noegle"] == "tilskrevet")
    assert tilskrevet["titel"] == "Renter lagt til gælden" and min(tilskrevet["maaned"]) < 0
    assert max(x["laanepenge"]) == pytest.approx(60000 / 1.02, rel=0.01)   # i dagens kroner (2 % inflation, 1 år ude)
    for i in range(len(v["boliger"]["aldre"])):
        assert sum(p["maaned"][i] for p in x["poster"]) == pytest.approx(
            x["skat_maaned"][i] + x["ydelse_maaned"][i] + x["husleje_maaned"][i], abs=0.01)
    assert "FRIVAERDI_FORBEHOLD" in {a["kode"] for a in v["boliger"]["advarsler"]}
    # Over grænsen: fejlen står ved lånets felt
    r = app.beregn(json.dumps(med(GUIDE, {**HUS, "laan": [{**NEDSPARING, "udbetaling_aar": 900000}]})), IDAG)
    assert r["fejl"]["felt"] == "boliger[hus].laan[n].udbetaling_aar"


ANDELSBOLIG = {"id": "andel", "type": "andel", "anvendelse": "helaar", "navn": "Andelen", "ejendomsvaerdi": 1500000,
               "boligafgift_maaned": 5000, "ejerandel_pct": 100,
               "laan": [{"id": "l", "type": "bank", "restgaeld": 300000, "rente_pct": 5, "restloebetid_aar": 20}]}


def test_andelsbolig_oversaettes():
    """014h T704: andelsværdien, boligafgiften og banklånet fra guiden."""
    profil, _ = til_kerne(med(GUIDE, ANDELSBOLIG))
    b, = profil.boliger
    assert (b.type, b.ejendomsvaerdi, b.boligafgift_maaned, b.grundvaerdi, b.laan[0].type) == (
        "andel", 1500000, 5000, 0, "bank")


def test_andelsbolig_vises_med_boligafgift_og_uden_boligskat():
    """014h T704: posten "Boligafgift" pr. måned; ingen boligskat; forbeholdet om foreningen."""
    v = app.beregn(json.dumps(med(GUIDE, ANDELSBOLIG)), IDAG)["data"]
    x, = v["boliger"]["liste"]
    afgift = next(p for p in x["poster"] if p["noegle"] == "boligafgift")
    assert afgift["titel"] == "Boligafgift" and afgift["maaned"][0] == pytest.approx(5000, rel=0.01)
    assert max(x["skat_maaned"]) == 0
    for i in range(len(v["boliger"]["aldre"])):
        assert sum(p["maaned"][i] for p in x["poster"]) == pytest.approx(
            x["ydelse_maaned"][i] + afgift["maaned"][i], abs=0.01)
    koder = {a["kode"] for a in v["boliger"]["advarsler"]}
    assert "ANDEL_FORBEHOLD" in koder and "BOLIG_RABAT_UKENDT" not in koder


# ── 014g, del 1: prisforløbet står på hvert boligkort (ingen stille fallback) ─

def prisforloeb(g, boligpris=None):
    if boligpris:
        g = {**g, "antagelser": {**(g.get("antagelser") or {}), "boligpris": boligpris}}
    v = app.beregn(json.dumps(g), IDAG)["data"]
    return {x["id"]: x["prisforloeb"] for x in v["boliger"]["liste"]}


def test_prisforloeb_inflation_er_valgt():
    p = prisforloeb(med(GUIDE, HUS, SVENSK))
    assert p["hus"] == p["se"] == {"type": "inflation", "omraade_navn": None, "aarsag": "valgt", "land": None}


def test_prisforloeb_historisk_for_dansk_og_svensk_og_inflation_for_andet_land_med_aarsag():
    p = prisforloeb(med(GUIDE, HUS, SVENSK, SPANSK), "historisk")
    assert p["hus"] == {"type": "historisk", "omraade_navn": "Landsdel Østjylland", "aarsag": None, "land": None}
    assert p["se"] == {"type": "historisk", "omraade_navn": "Riket", "aarsag": None, "land": None}   # T314
    assert p["es"] == {"type": "inflation", "omraade_navn": None, "aarsag": "land_uden_data", "land": "andet"}


def test_prisforloeb_andelsbolig_foelger_inflationen_med_aarsag():
    p = prisforloeb(med(GUIDE, ANDELSBOLIG), "historisk")
    assert p["andel"] == {"type": "inflation", "omraade_navn": None, "aarsag": "andelsbolig", "land": None}


def test_udland_uden_laan_har_konstant_frivaerdi_i_dagens_kroner():
    se = {**SVENSK, "laan": []}
    v = app.beregn(json.dumps(med(GUIDE, se)), IDAG)["data"]
    f = v["boliger"]["liste"][0]["frivaerdi"]
    assert max(f) - min(f) < 1        # værdien følger inflationen (forenkling udland_foelger_inflation)


# ── 014g T314: Sverige med historisk prisudvikling gennem app og visning ─────

def test_laenslisten_starter_med_riket():
    l = app.laen()
    assert l[0] == {"kode": "00", "navn": "Riket"} and len(l) == 21
    assert {"kode": "12", "navn": "Skåne län"} in l


def test_laen_oversaettes():
    profil, _ = til_kerne(med(GUIDE, {**SVENSK, "laen": "12"}))
    assert profil.boliger[0].laen == "12"
    assert til_kerne(med(GUIDE, SVENSK))[0].boliger[0].laen is None


def test_sverige_historisk_vises_med_scb_som_kilde():
    p = prisforloeb(med(GUIDE, HUS, {**SVENSK, "laen": "12"}, SPANSK), "historisk")
    assert p["se"] == {"type": "historisk", "omraade_navn": "Sydsverige", "aarsag": None, "land": None}
    assert p["es"]["aarsag"] == "land_uden_data"
    g = {**med(GUIDE, {**SVENSK, "laen": "12"}), "antagelser": {**(GUIDE.get("antagelser") or {}), "boligpris": "historisk"}}
    x = app.beregn(json.dumps(g), IDAG)["data"]["boliger"]["liste"][0]["prisudvikling"]
    assert "SCB" in x["kilde"] and "KPI" in x["kilde"] and x["hentet"] == "2026-12-07"
    assert x["serie"][0] == [1980, 100]


def test_ugyldigt_laen_ved_feltet():
    r = app.beregn(json.dumps(med(GUIDE, {**SVENSK, "laen": "99"})), IDAG)
    assert not r["ok"] and r["fejl"]["felt"] == "boliger[se].laen"
