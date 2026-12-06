"""Ejendomsskat i udlandet pr. land (feature 014g, FR-011; research-014g R302–R303).

Én regel pr. land, så nye lande kan tilføjes her uden at ændre fremskrivningen. Beløbet er for hele boligen
i kroner og modregnes i den danske ejendomsværdiskat efter ESL § 27.

- Sverige: kommunal fastighetsavgift = sats · taxeringsvärdet, højst takbeloppet (SEK), omregnet med
  Nationalbankens kurs.
- Andet land: borgerens oplyste årlige ejendomsskat i lokal valuta, omregnet.
- Danmark: ingen.

Beløbene i lokal valuta følger `vaekst` (den danske inflation) og kursen står fast (forenklingerne
`udland_foelger_inflation` og `udland_kurs_fast`).
"""
from __future__ import annotations

from ..model import Bolig
from ..register.opslag import Regelopslag

DANMARK = "DK"
SVERIGE = "SE"
ANDET = "andet"
LANDE = (DANMARK, SVERIGE, ANDET)


def _sverige(bolig: Bolig, vaekst: float, o: Regelopslag) -> float:
    sek = min(o.v("ejendom.se.fastighetsavgift.sats") * max(0.0, bolig.taxeringsvaerdi or 0.0),
              o.v("ejendom.se.fastighetsavgift.takbelopp"))
    return sek * vaekst * o.valutakurs(bolig.valuta)


def _andet(bolig: Bolig, vaekst: float, o: Regelopslag) -> float:
    if not bolig.lokal_skat_aar:
        return 0.0
    return bolig.lokal_skat_aar * vaekst * o.valutakurs(bolig.valuta)


REGLER = {SVERIGE: _sverige, ANDET: _andet}


def lokal_skat(bolig: Bolig, vaekst: float, o: Regelopslag) -> float:
    """Årets ejendomsskat i udlandet for hele boligen i kroner (0 for Danmark)."""
    regel = REGLER.get(bolig.land)
    return regel(bolig, vaekst, o) if regel else 0.0
