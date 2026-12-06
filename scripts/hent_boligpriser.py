"""Henter boligpriser og geografi fra Danmarks Statistik og skriver registret (feature 014e, T201).

    uv run python scripts/hent_boligpriser.py

Skriver `src/pensionskerne/register/boligpriser.toml` med:
- EJ56 (prisindeks for ejendomssalg, kvartaler fra 1992) pr. område og ejendomskategori, rå tal,
- PRIS8 (forbrugerprisindeks, årsgennemsnit),
- nomenklaturen "Regioner, landsdele og kommuner, v1:2007-": kommune → landsdel og landsdel → region.

Udtrækket committes (SC-005, research-014e R201–R204). Kun standardbiblioteket. Der sendes ingen
persondata, kun tabel-id'er.
"""
from __future__ import annotations

import csv
import io
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROD / "src"))

from pensionskerne.register import kommune_noegle, normaliser_kommune  # noqa: E402

UD = ROD / "src" / "pensionskerne" / "register" / "boligpriser.toml"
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


def main() -> None:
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


if __name__ == "__main__":
    main()
