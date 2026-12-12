"""U01 T104–T106: lønkurve, indbetaling, depot og udbetaling via kernen (SC-101, SC-102, SC-103)."""
from datetime import date

import pytest

from pensionskerne import fremtid, register
from pensionskerne.fremtid import Loenkurve, aldersprofil, depot, din_fremtid, fag, udbetaling
from pensionskerne.model import UgyldigtInput

IDAG = date(2026, 12, 9)
SATSAAR = 2027
FOEDT = date(2001, 1, 1)   # folkepension ved 74½ år (forventet), første hele år som 75-årig


# ── SC-101: snapshot fra det fastfrosne udtræk ───────────────────────────────

@pytest.mark.parametrize("id, disco", [("sygeplejerske", "2221"), ("laege", "2211"), ("sosu_assistent", "5321")])
def test_loen_og_pensionsandel_genberegnes_fra_udtraekket(id, disco):
    r = register.ung_loen()["lons20"][disco]
    f = fag(id)
    assert f.kilde == "lons20" and f.kode == disco and not f.fra_uddannelse
    assert f.maanedsloen == pytest.approx(r["mdrsnit"] * (r["stand"] - r["pensst"]) / r["stand"])
    assert f.pensionsandel == pytest.approx(r["pensst"] / (r["stand"] - r["pensst"]))


def test_sygeplejerske_som_i_research():
    # research R1: 51.754 kr./md. inkl. pension og 14,1 % pension (LONS20, 2025)
    f = fag("sygeplejerske")
    assert round(f.pensionsandel, 3) == 0.141
    assert f.maanedsloen * (1 + f.pensionsandel) == pytest.approx(51_753.5)


def test_fag_uden_tal_bruger_uddannelsen(monkeypatch):
    l = dict(register.ung_loen())
    l["lons20"] = {k: v for k, v in l["lons20"].items() if k != "2221"}
    monkeypatch.setattr(register, "ung_loen", lambda: l)
    f = fag("sygeplejerske")
    assert f.fra_uddannelse and f.kilde == "lons11" and f.kode == "H5089"


def test_andet_bruger_uddannelsesniveauet():
    f = fag("andet_lvu")
    assert f.kilde == "lons11" and f.kode == "H70" and not f.fra_uddannelse


def test_ukendt_fag():
    with pytest.raises(UgyldigtInput) as e:
        fag("astronaut")
    assert e.value.felt == "fag"


# ── Aldersprofil og lønkurve (R2) ────────────────────────────────────────────

def test_aldersprofilen_rammer_gruppernes_midtpunkter():
    l50 = register.ung_loen()["lons50"]
    i_alt = l50["TOT"]["mdrsnit"]
    assert aldersprofil(42.5) == pytest.approx(l50["40-44"]["mdrsnit"] / i_alt)
    assert aldersprofil(22.5) == pytest.approx(l50["20-24"]["mdrsnit"] / i_alt)
    assert aldersprofil(70) == aldersprofil(62.5)
    assert aldersprofil(10) == aldersprofil(18)
    assert aldersprofil(25) == pytest.approx((aldersprofil(22.5) + aldersprofil(27.5)) / 2)


def test_lonkurven_uden_rettelser_er_statistikken():
    k = Loenkurve(40_000, 25, 25, 0.012)
    assert k(25) == pytest.approx(40_000 * aldersprofil(25))
    assert k(35) == pytest.approx(40_000 * aldersprofil(35) * 1.012 ** 10)


def test_rettelser_ved_start_og_40_aar():
    k = Loenkurve(40_000, 25, 25, 0.012, startloen=30_000, loen_40=60_000)
    assert k(25) == pytest.approx(30_000)
    assert k(40) == pytest.approx(60_000)
    # efter 40 år følger kurven profilen (samme faktor som ved 40)
    assert k(50) / k.statistik(50) == pytest.approx(60_000 / k.statistik(40))
    # kun én rettelse: den anden ende er statistikken
    assert Loenkurve(40_000, 25, 25, 0.012, startloen=30_000)(40) == pytest.approx(k.statistik(40))


# ── Depot (FR-002): håndregnet ───────────────────────────────────────────────

def test_depot_som_annuitet_ved_fast_loen_og_afkast():
    r = 0.03
    rm = (1 + r) ** (1 / 12) - 1
    loen, andel, n = 30_000.0, 0.10, 120
    saldo, _ = depot(lambda a: loen, andel, 0.0, [r] * 10, 300, 300, 300 + n, 300 + n)
    assert saldo == pytest.approx(loen * andel * ((1 + rm) ** n - 1) / rm)


def test_depot_atp_traekkes_ud_og_afkast_efter_sidste_indbetaling():
    saldo, _ = depot(lambda a: 30_000.0, 0.10, 12 * 297, [0.0] * 20, 300, 300, 312, 324)
    assert saldo == pytest.approx(12 * (3_000 - 297))
    med_afkast, _ = depot(lambda a: 30_000.0, 0.10, 0.0, [0.0, 0.10], 300, 300, 312, 324)
    assert med_afkast == pytest.approx(12 * 3_000 * 1.10, rel=1e-9)


# ── Udbetalingen via kernen (FR-104) ─────────────────────────────────────────

def test_uden_depot_kun_folkepension_og_atp():
    u, _ = udbetaling(0.0, FOEDT, 75, 0.02, 0.0, SATSAAR, IDAG)
    assert u.arbejdsmarkedspension == 0 and u.folkepension > 0 and u.atp > 0
    assert u.netto == pytest.approx(u.folkepension + u.atp)


def test_mere_depot_giver_mere_men_modregnes():
    uden, _ = udbetaling(0.0, FOEDT, 75, 0.02, 0.0, SATSAAR, IDAG)
    med, _ = udbetaling(1_000_000.0, FOEDT, 75, 0.02, 0.0, SATSAAR, IDAG)
    assert med.netto > uden.netto
    assert med.offentlige_brutto < uden.offentlige_brutto      # pensionstillægget modregnes
    assert med.netto - uden.netto < med.brutto_pension          # skat og modregning


# ── Hele svaret ──────────────────────────────────────────────────────────────

# SC-102: golden cases, født 2001:1, satsår 2027, Rådets forudsætninger i registret. Kr./md. efter skat i dagens
# kroner, første hele år med folkepension (75 år). Låst 2026-12-09; en ændring kræver begrundelse (Princip IV).
GOLDEN = {
    "sosu_assistent": {"lav": 30612, "forventet": 38197, "hoej": 47598, "modregning": 9907, "mere": 2463},
    "sygeplejerske": {"lav": 33554, "forventet": 45412, "hoej": 63720, "modregning": 15070, "mere": 2463},
    "laege": {"lav": 42655, "forventet": 73574, "hoej": 108683, "modregning": 19919, "mere": 3119},
}
UDEN_PENSION = 25916


@pytest.mark.parametrize("id", GOLDEN)
def test_golden(id):
    r = din_fremtid(FOEDT, IDAG, id, SATSAAR)
    g = GOLDEN[id]
    assert r.folkepensionsalder == 74.5 and r.status == "forventet" and r.udbetaling_alder == 75
    assert r.tidligste_udbetaling == 71.5
    for n in ("lav", "forventet", "hoej"):
        assert round(r.pension[n].netto) == pytest.approx(g[n], abs=1), n
    assert round(r.modregning["forventet"]) == pytest.approx(g["modregning"], abs=1)
    assert round(r.en_ting["mere"]) == pytest.approx(g["mere"], abs=1)
    assert round(r.uden_pension.netto) == pytest.approx(UDEN_PENSION, abs=1)


def test_lav_forventet_hoej_og_hoejere_loen_giver_ikke_mindre():
    lav = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR)
    hoej = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR, startloen=60_000, loen_40=80_000)
    assert lav.pension["lav"].netto <= lav.pension["forventet"].netto <= lav.pension["hoej"].netto
    for n in ("lav", "forventet", "hoej"):
        assert hoej.pension[n].netto >= lav.pension[n].netto
    assert hoej.egne == ("startloen", "loen_40")


def test_sc103_en_ting_giver_mindre_ved_lav_livsindkomst():
    lav = din_fremtid(FOEDT, IDAG, "sosu_assistent", SATSAAR)
    hoej = din_fremtid(FOEDT, IDAG, "laege", SATSAAR)
    assert lav.en_ting["ekstra"] == hoej.en_ting["ekstra"] == 1_000
    assert lav.en_ting["mere"] < hoej.en_ting["mere"]


def test_ingen_arbejdsgiverpension():
    r = din_fremtid(FOEDT, IDAG, "butik", SATSAAR, pensionsandel=0.0)
    assert r.depot["forventet"] == 0 and r.pension["forventet"].arbejdsmarkedspension == 0
    assert r.pension["forventet"].netto == pytest.approx(r.uden_pension.netto)
    assert r.en_ting["mere"] > 0 and "pensionsandel" in r.egne


def test_foerste_job_efter_uddannelsen_eller_nu():
    foedt = date(2008, 6, 1)   # 18 år
    studerende = din_fremtid(foedt, IDAG, "laege", SATSAAR)
    assert studerende.start_job == 19 + 6
    arbejder = din_fremtid(foedt, IDAG, "laege", SATSAAR, arbejder_allerede=True)
    assert arbejder.start_job == pytest.approx(18.5)
    assert arbejder.depot["forventet"] > studerende.depot["forventet"]


def test_henvisning_over_35_og_foer_1971():
    assert din_fremtid(date(1985, 1, 1), IDAG, "laege", SATSAAR).henvis
    assert not din_fremtid(date(1995, 1, 1), IDAG, "laege", SATSAAR).henvis


@pytest.mark.parametrize("kw, felt", [({"startloen": 5_000}, "startloen"), ({"loen_40": 500_000}, "loen_40"),
                                      ({"pensionsandel": 0.4}, "pensionsandel"), ({"pensionsandel": -0.1}, "pensionsandel")])
def test_fejl_ved_feltet(kw, felt):
    with pytest.raises(UgyldigtInput) as e:
        din_fremtid(FOEDT, IDAG, "laege", SATSAAR, **kw)
    assert e.value.felt == felt


def test_forenklingerne_markeres():
    r = din_fremtid(FOEDT, IDAG, "laege", SATSAAR)
    for f in ("ung_faelles_aldersprofil", "ung_enlig", "ung_livsvarig_hele_depotet", "ung_satser_foelger_loennen",
              "ung_gennemsnitskommune", "ung_pensionsandel_fra_foerste_job", "ung_loen_statistikaar"):
        assert f"forenkling:{f}" in r.flag
    assert "forenkling:ung_fag_fra_uddannelse" not in r.flag


def test_gennemsnitskommunen_findes():
    assert fremtid.gennemsnitskommune(SATSAAR) in register.kommuneregister(SATSAAR).satser


# ── Samlet ung-side (2026-12-09): U08's beløb er den ekstra opsparing i "Spar ekstra op" ──────────────

def test_ekstra_opsparing_er_borgerens_beloeb():
    standard = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR)
    halv = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR, ekstra_maaned=500)
    assert halv.en_ting["ekstra"] == 500
    assert 0 < halv.en_ting["mere"] < standard.en_ting["mere"]
    assert halv.pension["forventet"].netto == standard.pension["forventet"].netto   # hovedtallet er uden ekstra


def test_ingen_ekstra_opsparing_giver_intet_mere():
    r = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR, ekstra_maaned=0)
    assert r.en_ting == {"ekstra": 0, "startsaldo": 0, "mere": 0, "mere_niveau": {"lav": 0, "forventet": 0, "hoej": 0}}


def test_negativ_ekstra_opsparing_afvises():
    with pytest.raises(UgyldigtInput) as e:
        din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR, ekstra_maaned=-1)
    assert e.value.felt == "maaned_beloeb"


# ── Alle arbejdsfunktioner i LONS20 (produktejer 2026-12-09) ──────────────────────────────────────

def test_kataloget_har_alle_arbejdsfunktioner_uden_dubletter():
    k = fremtid.fagkatalog()
    l20 = register.ung_loen()["lons20"]
    kuraterede = {f["disco"] for f in register.ung_fag()["fag"]}
    disco = {x["id"].removeprefix("disco_") for x in k if x["id"].startswith("disco_")}
    assert disco == set(l20) - kuraterede                     # hver arbejdsfunktion én gang
    assert len(k) > 300 and len({x["id"] for x in k}) == len(k)
    assert next(x for x in k if x["id"] == "disco_7114")["navn"] == l20["7114"]["navn"]


@pytest.mark.parametrize("disco, andet", [("2111", "andet_lvu"), ("3113", "andet_kvu"), ("7114", "andet_eud"),
                                          ("9313", "andet_grundskole"), ("1411", "andet_kvu"), ("1120", "andet_lvu"),
                                          ("0110", "andet_lvu"), ("0210", "andet_eud"), ("0310", "andet_grundskole")])
def test_dst_fag_faar_niveau_fra_disco_hovedgruppen(disco, andet):
    # ILO, ISCO-08: hovedgruppe 2 er skill level 4, 3 er 3, 4–8 er 2, 9 er 1; ledere 11–13 er 4 og 14 er 3.
    f = fag(f"disco_{disco}")
    a = next(x for x in register.ung_fag()["andet"] if x["id"] == andet)
    r = register.ung_loen()["lons20"][disco]
    assert (f.niveau, f.uddannelse_aar) == (a["niveau"], a["uddannelse_aar"])
    assert f.kilde == "lons20" and f.kode == disco and f.uddannelse_fra_disco
    assert f.maanedsloen == pytest.approx(r["mdrsnit"] * (r["stand"] - r["pensst"]) / r["stand"])


def test_dst_fag_markerer_forenklingen():
    assert "forenkling:ung_uddannelse_fra_disco" in din_fremtid(FOEDT, IDAG, "disco_7114", SATSAAR).flag
    assert "forenkling:ung_uddannelse_fra_disco" not in din_fremtid(FOEDT, IDAG, "laege", SATSAAR).flag


def test_ukendt_disco_afvises():
    with pytest.raises(UgyldigtInput):
        fag("disco_0000")


def test_en_ting_for_hvert_afkast():
    # Produktejer 2026-12-10: "Så får du X mere" følger afkastvalget i "Spar ekstra op".
    r = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR)
    m = r.en_ting["mere_niveau"]
    assert set(m) == {"lav", "forventet", "hoej"}
    assert m["forventet"] == r.en_ting["mere"]
    assert 0 < m["lav"] < m["forventet"] < m["hoej"]


# ── Det opsparede tæller med i "mere om måneden" (produktejer 2026-12-12) ──────────────────────────

def test_opsparet_taeller_med_i_mere():
    uden = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR, ekstra_maaned=500)
    med = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR, ekstra_maaned=500, startsaldo=50_000)
    assert med.en_ting["startsaldo"] == 50_000 and uden.en_ting["startsaldo"] == 0
    for n in ("lav", "forventet", "hoej"):
        assert med.en_ting["mere_niveau"][n] > uden.en_ting["mere_niveau"][n]
    assert med.pension["forventet"].netto == uden.pension["forventet"].netto   # hovedtallet er uden


def test_kun_opsparet_giver_mere():
    r = din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR, ekstra_maaned=0, startsaldo=50_000)
    assert r.en_ting["ekstra"] == 0 and r.en_ting["mere"] > 0


def test_negativ_opsparet_afvises():
    with pytest.raises(UgyldigtInput) as e:
        din_fremtid(FOEDT, IDAG, "sygeplejerske", SATSAAR, startsaldo=-1)
    assert e.value.felt == "startsaldo"
