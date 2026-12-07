"""Henter boligpriser og geografi fra Danmarks Statistik og SCB og skriver registret (feature 014e, T201;
014g, T313).

    uv run python scripts/hent_boligpriser.py          # Danmark og Sverige
    uv run python scripts/hent_boligpriser.py dk       # kun Danmark (boligpriser.toml)
    uv run python scripts/hent_boligpriser.py se       # kun Sverige (boligpriser_se.toml)

Skriver `src/pensionskerne/register/boligpriser.toml` med:
- EJ56 (prisindeks for ejendomssalg, kvartaler fra 1992) pr. område og ejendomskategori, rå tal,
- PRIS8 (forbrugerprisindeks, årsgennemsnit),
- nomenklaturen "Regioner, landsdele og kommuner, v1:2007-": kommune → landsdel og landsdel → region.

Sverige (research-014g R307): SCB's fastighetsprisindex for permanente småhuse pr. län (FastpiPSLanAr) og
for fritidshuse pr. region (FastpiFritidRegAr), årlige tal, og KPI som årsgennemsnit af månedstal
(KPItotM til 2025, derefter KPI2020M1980 på samme basis 1980 = 100). Licens CC0.

Udtrækket committes (SC-005, research-014e R201–R204). Kun standardbiblioteket. Der sendes ingen
persondata, kun tabel-id'er.
"""
from __future__ import annotations

import csv
import io
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ROD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROD / "src"))

from pensionskerne.register import kommune_noegle, normaliser_kommune  # noqa: E402

UD = ROD / "src" / "pensionskerne" / "register" / "boligpriser.toml"
UD_SE = ROD / "src" / "pensionskerne" / "register" / "boligpriser_se.toml"
SATSAAR = 2026
API = "https://api.statbank.dk/v1/data"
EJ56 = f"{API}/EJ56/CSV?lang=da&OMR%C3%85DE=*&EJENDOMSKATE=*&TAL=100&Tid=*&delimiter=Semicolon&valuePresentation=Code"
PRIS8 = f"{API}/PRIS8/CSV?lang=da&Tid=*&delimiter=Semicolon&valuePresentation=Code"
NUTS = "https://www.dst.dk/klassifikationsbilag/5d18d1e0-400b-4505-92ad-6782915980a3csv_da"
KATEGORIER = {"0111": "Enfamiliehuse", "0801": "Sommerhuse", "2103": "Ejerlejligheder"}
# DST's navn → registrets kommune, hvor navnene er forskellige (research-014e R203).
NAVNE = {"Vesthimmerlands": "Vesthimmerland"}
IKKE_KOMMUNER = {"Christiansø"}


def hent(url: str) -> list[dict]:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "boligpriser-udtraek"})) as svar:
        tekst = svar.read().decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(tekst), delimiter=";"))


def tal(v: str) -> float | None:
    v = v.strip().replace(",", ".")
    return None if v in ("", "..", "-") else float(v)


def main_dk() -> None:
    ej56, pris8, nuts = hent(EJ56), hent(PRIS8), hent(NUTS)

    omraader: dict[str, str] = {"000": "Hele landet"}
    landsdel: dict[str, str] = {}
    region: dict[str, str] = {}
    aktuel_region = aktuel_landsdel = None
    for r in nuts:
        kode, navn = r["KODE"], r["TITEL"]
        if r["NIVEAU"] == "1":
            aktuel_region, omraader[kode] = kode, navn
        elif r["NIVEAU"] == "2":
            aktuel_landsdel, omraader[kode] = kode, navn
            region[kode] = aktuel_region
        elif r["NIVEAU"] == "3" and navn not in IKKE_KOMMUNER:
            noegle = kommune_noegle(SATSAAR, NAVNE.get(navn, navn))
            if noegle is None:
                raise SystemExit(f"Ukendt kommune i nomenklaturen: {navn} ({normaliser_kommune(navn)})")
            landsdel[noegle] = aktuel_landsdel
    if len(landsdel) != 98:
        raise SystemExit(f"Forventede 98 kommuner, fik {len(landsdel)}")

    serier: dict[str, dict[str, list[tuple[str, float]]]] = {k: {} for k in KATEGORIER}
    for r in ej56:
        v = tal(r["INDHOLD"])
        if v is not None:
            serier[r["EJENDOMSKATE"]].setdefault(r["OMRÅDE"], []).append((r["TID"], v))
    seneste = max(t for s in serier.values() for x in s.values() for t, _ in x)
    fpi = [(int(r["TID"]), tal(r["INDHOLD"])) for r in pris8 if int(r["TID"]) >= 1992]

    l = [
        "# Boligpriser og geografi fra Danmarks Statistik (feature 014e). Skrevet af scripts/hent_boligpriser.py;",
        "# ret ikke i hånden. Kvartaler, hvor DST ikke offentliggør et tal (for få handler), er udeladt.",
        "",
        f'hentet = "{date.today().isoformat()}"',
        'status = "verificeret"',
        f'kilde_ej56 = "Danmarks Statistik, Statistikbanken EJ56: Prisindeks for ejendomssalg efter område, '
        f'ejendomskategori, enhed og tid (enhed: indeks), 1992K1–{seneste}. De seneste fire kvartaler er foreløbige tal."',
        'kilde_pris8 = "Danmarks Statistik, Statistikbanken PRIS8: Forbrugerprisindeks, årsgennemsnit (1900 = 100)"',
        'kilde_geografi = "Danmarks Statistik, nomenklaturen Regioner, landsdele og kommuner, v1:2007- (NUTS)"',
        "",
        "# Forbrugerprisindeks, årsgennemsnit: [år, indeks]",
        f"pris8 = [{', '.join(f'[{a}, {v:g}]' for a, v in fpi)}]",
        "",
        "[omraader]",
        *(f'"{k}" = "{v}"' for k, v in omraader.items()),
        "",
        "[kategorier]",
        *(f'"{k}" = "{v}"' for k, v in KATEGORIER.items()),
        "",
        "# Landsdel → region",
        "[region]",
        *(f'"{k}" = "{v}"' for k, v in region.items()),
        "",
        "# Kommune (registrets nøgle) → landsdel",
        "[landsdel]",
        *(f'{k} = "{v}"' for k, v in sorted(landsdel.items())),
        "",
    ]
    for kat, pr_omraade in serier.items():
        l.append(f'# EJ56 {KATEGORIER[kat]}: [kvartal, indeks]')
        l.append(f'[ej56."{kat}"]')
        for omr in omraader:
            if omr in pr_omraade:
                par = ", ".join('["%s", %g]' % (t, v) for t, v in pr_omraade[omr])
                l.append(f'"{omr}" = [{par}]')
        l.append("")
    UD.write_text("\n".join(l), encoding="utf-8")
    print(f"Skrev {UD.relative_to(ROD)}: {len(landsdel)} kommuner, {sum(len(s) for s in serier.values())} serier, "
          f"EJ56 til {seneste}, PRIS8 til {fpi[-1][0]}")


# ── Sverige (014g, research-014g R307) ─────────────────────────────────────────
SCB = "https://api.scb.se/OV0104/v1/doris/sv/ssd"
SCB_SMAAHUS = ("BO/BO0501/BO0501A/FastpiPSLanAr", "Lan", "BO0501R5")
SCB_FRITID = ("BO/BO0501/BO0501A/FastpiFritidRegAr", "Region", "BO0501O1")
SCB_KPI = (("PR/PR0101/PR0101A/KPItotM", "000004VU"), ("PR/PR0101/PR0101A/KPI2020M1980", "000007MM"))
# Fritidshusregioner, der svarer præcist til hele län (R307). Andre län bruger Riket.
FRITID_REGION = {"01": "01", "10": "RIKS4", "12": "RIKS4", "24": "RIKS8", "25": "RIKS8"}


def _scb_hent(tabel: str, data: bytes | None) -> dict:
    """SCB tillader højst ti kald pr. ti sekunder og lukker ellers forbindelsen: pause og op til fem forsøg."""
    headers = {"User-Agent": "Mozilla/5.0 (boligpriser-udtraek)", "Content-Type": "application/json"}
    for forsoeg in range(5):
        time.sleep(1.5 * (forsoeg + 1))
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{SCB}/{tabel}", data=data, headers=headers), timeout=60) as svar:
                return json.loads(svar.read().decode("utf-8-sig"))
        except (urllib.error.URLError, ConnectionError) as e:
            fejl = e
    raise SystemExit(f"SCB svarer ikke for {tabel}: {fejl}")


def scb(tabel: str, query: list[dict]) -> dict:
    return _scb_hent(tabel, json.dumps({"query": query, "response": {"format": "json"}}).encode())


def scb_meta(tabel: str) -> dict:
    return _scb_hent(tabel, None)


def scb_index(tabel: str, var: str, indhold: str) -> tuple[dict[str, str], dict[str, list[tuple[int, float]]]]:
    meta = next(v for v in scb_meta(tabel)["variables"] if v["code"] == var)
    navne = dict(zip(meta["values"], meta["valueTexts"]))
    d = scb(tabel, [{"code": var, "selection": {"filter": "all", "values": ["*"]}},
                    {"code": "ContentsCode", "selection": {"filter": "item", "values": [indhold]}}])
    serier: dict[str, list[tuple[int, float]]] = {}
    for r in d["data"]:
        v = tal(r["values"][0])
        if v is not None:
            serier.setdefault(r["key"][0], []).append((int(r["key"][1]), v))
    return navne, serier


def scb_kpi() -> list[tuple[int, float]]:
    """KPI-årsgennemsnit (1980 = 100) af hele år. Den gamle tabel har forrang; den nye fortsætter efter 2025."""
    maaned: dict[str, float] = {}
    for tabel, indhold in SCB_KPI:
        d = scb(tabel, [{"code": "ContentsCode", "selection": {"filter": "item", "values": [indhold]}}])
        for r in d["data"]:
            v = tal(r["values"][0])
            if v is not None:
                maaned.setdefault(r["key"][0], v)
    pr_aar: dict[int, list[float]] = {}
    for m, v in maaned.items():
        pr_aar.setdefault(int(m[:4]), []).append(v)
    return [(a, round(sum(x) / 12, 4)) for a, x in sorted(pr_aar.items()) if len(x) == 12]


def main_se() -> None:
    laen, smaahus = scb_index(*SCB_SMAAHUS)
    regioner, fritid = scb_index(*SCB_FRITID)
    kpi = scb_kpi()
    seneste = max(a for s in (*smaahus.values(), *fritid.values()) for a, _ in s)
    l = [
        "# Boligpriser i Sverige fra SCB (feature 014g, research-014g R307). Skrevet af",
        "# scripts/hent_boligpriser.py se; ret ikke i hånden. Licens CC0.",
        "",
        f'hentet = "{date.today().isoformat()}"',
        'status = "verificeret"',
        f'kilde_smaahus = "SCB, Statistikdatabasen {SCB_SMAAHUS[0]}: Fastighetsprisindex för permanenta småhus '
        f'(1990 = 100) efter län, 1990–{seneste}"',
        f'kilde_fritid = "SCB, Statistikdatabasen {SCB_FRITID[0]}: Fastighetsprisindex för fritidshus (1981 = 100) '
        f'efter region, 1975–{seneste}"',
        f'kilde_kpi = "SCB, Statistikdatabasen {SCB_KPI[0][0]} og {SCB_KPI[1][0]}: KPI, fastställda tal '
        f'(1980 = 100), årsgennemsnit"',
        "",
        "# KPI, årsgennemsnit af hele år: [år, indeks]",
        f"kpi = [{', '.join(f'[{a}, {v:g}]' for a, v in kpi)}]",
        "",
        "# Län (SCB's koder); \"00\" er Riket",
        "[laen]",
        *(f'"{k}" = "{v}"' for k, v in laen.items()),
        "",
        "# Fritidshusregioner",
        "[fritid_regioner]",
        *(f'"{k}" = "{v}"' for k, v in regioner.items()),
        "",
        "# Län → fritidshusregion, kun hvor regionen er præcis de hele län (R307)",
        "[fritid_region]",
        *(f'"{k}" = "{v}"' for k, v in FRITID_REGION.items()),
        "",
        "# Permanente småhuse pr. län: [år, indeks]",
        "[smaahus]",
        *(f'"{k}" = [{", ".join(f"[{a}, {v:g}]" for a, v in s)}]' for k, s in smaahus.items()),
        "",
        "# Fritidshuse pr. region: [år, indeks]",
        "[fritid]",
        *(f'"{k}" = [{", ".join(f"[{a}, {v:g}]" for a, v in s)}]' for k, s in fritid.items()),
        "",
    ]
    UD_SE.write_text("\n".join(l), encoding="utf-8")
    print(f"Skrev {UD_SE.relative_to(ROD)}: {len(smaahus)} län, {len(fritid)} fritidsregioner, "
          f"indeks til {seneste}, KPI til {kpi[-1][0]}")


if __name__ == "__main__":
    valg = sys.argv[1:] or ["dk", "se"]
    if "dk" in valg:
        main_dk()
    if "se" in valg:
        main_se()
