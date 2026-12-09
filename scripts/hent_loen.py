"""Henter løn og pension pr. fag, uddannelse og alder fra Danmarks Statistik og skriver udtrækket til Ung U01
(FR-102, research-U01 R1–R3).

    uv run python scripts/hent_loen.py

Læser fagkataloget `src/pensionskerne/register/ung_fag.toml` og skriver `src/pensionskerne/register/ung_loen.toml`:
- LONS20 (arbejdsfunktion, DISCO-08) for alle arbejdsfunktioner på 4 cifre, med DST's navn,
- LONS11 (uddannelse) for katalogets uddannelser og niveauer,
- LONS50 (alder) for aldersprofilen,
alle med "Standardberegnet månedsfortjeneste" (MDRSNIT), "Standardberegnet timefortjeneste" (STAND) og "Pension
inkl. ATP pr. standard time" (PENSST), seneste år, alle sektorer, time- og fastlønnede i alt, lønmodtagergrupper i
alt, mænd og kvinder i alt. Celler, som DST ikke offentliggør (".."), udelades.

Udtrækket committes (SC-101). Kun standardbiblioteket. Der sendes ingen persondata, kun tabel-id'er og koder.
Licens: frit med kildeangivelse (research-U01 R5).
"""
from __future__ import annotations

import csv
import io
import json
import sys
import tomllib
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROD = Path(__file__).resolve().parents[1]
REGISTER = ROD / "src" / "pensionskerne" / "register"
KATALOG = REGISTER / "ung_fag.toml"
UD = REGISTER / "ung_loen.toml"
API = "https://api.statbank.dk/v1"
MAAL = ("MDRSNIT", "STAND", "PENSST")
FAELLES = {"SEKTOR": "1000", "AFLOEN": "TIFA", "LONGRP": "LTOT", "LØNMÅL": ",".join(MAAL), "KØN": "MOK"}
AGENT = {"User-Agent": "loenstatistik-udtraek"}


def tabelinfo(tabel: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(f"{API}/tableinfo/{tabel}?lang=da&format=JSON", headers=AGENT)) as s:
        return json.load(s)


def seneste_aar(tabel: str) -> str:
    return next(v for v in tabelinfo(tabel)["variables"] if v["id"] == "Tid")["values"][-1]["id"]


def arbejdsfunktioner() -> dict[str, str]:
    """Alle arbejdsfunktioner på 4 cifre i LONS20 med DST's navn (DISCO-08)."""
    arbf = next(v for v in tabelinfo("LONS20")["variables"] if v["id"] == "ARBF")["values"]
    return {v["id"]: v["text"].removeprefix(v["id"]).strip() for v in arbf if len(v["id"]) == 4 and v["id"].isdigit()}


def hent(tabel: str, variabel: str, koder: list[str], aar: str) -> dict[str, dict[str, float]]:
    """kode → {lønmål: værdi}. Manglende celler er udeladt."""
    param = {variabel: ",".join(koder), **FAELLES, "Tid": aar, "delimiter": "Semicolon", "valuePresentation": "Code",
             "lang": "da"}
    url = f"{API}/data/{tabel}/CSV?{urllib.parse.urlencode(param, safe=',')}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT)) as s:
        tekst = s.read().decode("utf-8-sig")
    ud: dict[str, dict[str, float]] = {}
    for r in csv.DictReader(io.StringIO(tekst), delimiter=";"):
        v = r["INDHOLD"].strip().replace(",", ".")
        if v not in ("", "..", "-"):
            ud.setdefault(r[variabel], {})[r["LØNMÅL"]] = float(v)
    return ud


def toml_tabel(navn: str, data: dict[str, dict[str, float]], koder: list[str],
               navne: dict[str, str] | None = None) -> list[str]:
    l = [f"[{navn}]"]
    for k in koder:
        if k in data and all(m in data[k] for m in MAAL):
            tekst = f'navn = {json.dumps(navne[k], ensure_ascii=False)}, ' if navne else ""
            l.append(f'"{k}" = {{ {tekst}{", ".join(f"{m.lower()} = {data[k][m]:g}" for m in MAAL)} }}')
        else:
            l.append(f'# "{k}": ikke offentliggjort')
    return l + [""]


def main() -> None:
    katalog = tomllib.loads(KATALOG.read_text(encoding="utf-8"))
    # Alle arbejdsfunktioner (produktejer 2026-12-09), ikke kun katalogets fag.
    navne = arbejdsfunktioner()
    disco = sorted(navne | {f["disco"]: "" for f in katalog["fag"]})
    lons11 = sorted({f["lons11"] for f in (*katalog["fag"], *katalog["andet"])} | {"TOT"})
    aldre = ["-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-", "TOT"]
    aar = seneste_aar("LONS20")
    if seneste_aar("LONS11") != aar or seneste_aar("LONS50") != aar:
        raise SystemExit("LONS20, LONS11 og LONS50 har ikke samme seneste år")
    l20 = {}
    for i in range(0, len(disco), 100):  # i bidder, så URL'en ikke bliver for lang
        l20 |= hent("LONS20", "ARBF", disco[i:i + 100], aar)
    l11 = hent("LONS11", "UDDANNELSE", lons11, aar)
    l50 = hent("LONS50", "ALDER1", aldre, aar)
    if "TOT" not in l50 or "TOT" not in l11:
        raise SystemExit("Mangler totalen i LONS11 eller LONS50")

    tabel = "https://www.statistikbanken.dk/"
    linjer = [
        "# Ung U01: løn og pension fra Danmarks Statistiks lønstatistik. Skrevet af scripts/hent_loen.py;",
        "# ret ikke i hånden. mdrsnit = standardberegnet månedsfortjeneste (kr.), stand = standardberegnet",
        "# timefortjeneste (kr.), pensst = pension inkl. ATP pr. standard time (kr.). Pensionsandelen er",
        "# pensst / (stand - pensst) (research-U01 R3).",
        "",
        f"aar = {aar}",
        f'hentet = "{date.today().isoformat()}"',
        'status = "verificeret"',
        f'kilde_lons20 = "Danmarks Statistik, Statistikbanken LONS20: Løn efter arbejdsfunktion, sektor, aflønningsform, '
        f'lønmodtagergruppe, lønkomponenter og køn, {aar} (alle sektorer, time- og fastlønnede i alt, lønmodtagergrupper '
        f'i alt, køn i alt). {tabel}LONS20"',
        f'kilde_lons11 = "Danmarks Statistik, Statistikbanken LONS11: Løn efter uddannelse, sektor, aflønningsform, '
        f'lønmodtagergruppe, lønkomponenter og køn, {aar}. {tabel}LONS11"',
        f'kilde_lons50 = "Danmarks Statistik, Statistikbanken LONS50: Løn efter alder, sektor, aflønningsform, '
        f'lønmodtagergruppe, lønkomponenter og køn, {aar}. {tabel}LONS50"',
        "",
        *toml_tabel("lons20", l20, disco, navne),
        *toml_tabel("lons11", l11, lons11),
        *toml_tabel("lons50", l50, aldre),
    ]
    UD.write_text("\n".join(linjer), encoding="utf-8", newline="\n")
    mangler = [k for k in sorted({f["disco"] for f in katalog["fag"]}) if k not in l20]
    print(f"Skrev {UD.relative_to(ROD)}: {len(l20)} fag, {len(l11)} uddannelser, {len(l50)} aldre ({aar}).",
          f"Uden tal: {', '.join(mangler) or 'ingen'}", file=sys.stderr)


if __name__ == "__main__":
    main()
