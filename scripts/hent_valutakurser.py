"""Henter Danmarks Nationalbanks officielle valutakurser og skriver registret (feature 014g, T301).

    uv run python scripts/hent_valutakurser.py

Skriver `src/pensionskerne/register/valuta.toml` med kurserne (kr. pr. 100 enheder) for de valutaer,
boliger i udlandet typisk har, kursdatoen og hentedatoen. Udtrækket committes (FR-012, research-014g
R304). Kun standardbiblioteket. Der sendes ingen persondata.
"""
from __future__ import annotations

import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

UD = Path(__file__).resolve().parents[1] / "src" / "pensionskerne" / "register" / "valuta.toml"
URL = "https://www.nationalbanken.dk/api/currencyratesxml?lang=da"
VALUTAER = ("EUR", "SEK", "NOK", "GBP", "USD", "CHF")


def main() -> None:
    with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "pensionsoverblik"})) as svar:
        rod = ET.fromstring(svar.read())
    dag = rod.find("dailyrates")
    kurser = {c.get("code"): (c.get("desc"), float(c.get("rate").replace(",", "."))) for c in dag}
    linjer = [
        "# Danmarks Nationalbanks officielle valutakurser (feature 014g, FR-012). Skrevet af",
        "# scripts/hent_valutakurser.py; ret ikke i hånden.",
        f'hentet = "{date.today().isoformat()}"',
        f'dato = "{dag.get("id")}"',
        'status = "verificeret"',
        f'kilde = "Danmarks Nationalbank, officielle valutakurser ({URL})"',
        "",
        "# kr. pr. 100 enheder",
        "[pr_100]",
        *(f'{v} = {kurser[v][1]}  # {kurser[v][0]}' for v in VALUTAER),
        "",
    ]
    UD.write_text("\n".join(linjer), encoding="utf-8")
    print(f"skrev {UD} ({dag.get('id')})")


if __name__ == "__main__":
    main()
