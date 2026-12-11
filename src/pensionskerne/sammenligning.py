"""Nøgletal for en plan og forskellen mellem to planer (feature 043).

Regner kun på kernens resultater: ingen satser og ingen nye regler. `sammenlign` og `daekning` tager cachede
nøgletal, så gemte scenarier ikke skal regnes om, når den nuværende plan ændres (043 FR-003).
Alle beløb er i dagens kroner.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .model import Fremskrivning

MAANEDER = 12
FOLKEPENSION = ("grundbeloeb", "pensionstillaeg")
# Et behov regnes som dækket, når årets beløb højst er en halv krone under (afrundingsstøj, ikke en regel).
DAEKNING_TOLERANCE = 0.5


@dataclass(frozen=True)
class Noegletal:
    fast_maaned: float              # det laveste faste beløb pr. måned efter skat (hovedtallet, uafrundet)
    fra_alder: int | None           # udjævningens første og sidste år (None for husstanden)
    til_alder: int | None
    foerste_aar: int                # kalenderår
    sidste_aar: int
    pr_aar: Mapping[int, float]     # kalenderår → årets faste beløb pr. måned (grafens linje)
    skat_i_alt: float               # indkomstskat og skat af opsparing til planens slutning
    folkepension_i_alt: float       # grundbeløb og pensionstillæg før skat til planens slutning
    formue_slut: float              # opsparing uden for pension ved planens slutning
    foedselsaar: int | None = None
    lav_maaned: float | None = None  # det samme ved lavt afkast (035's lave forløb eller 018's)
    lav_pr_aar: Mapping[int, float] | None = None


@dataclass(frozen=True)
class Forskel:
    """b − a for hvert nøgletal; `lav_maaned` er None, hvis en af dem mangler det lave forløb."""
    fast_maaned: float
    foerste_aar: int
    sidste_aar: int
    pr_aar: Mapping[int, float]
    skat_i_alt: float
    folkepension_i_alt: float
    formue_slut: float
    lav_maaned: float | None


@dataclass(frozen=True)
class Daekning:
    daekket: bool
    mangler_maaned: float           # den største mangel pr. måned (0, når behovet er dækket)
    fra_aar: int | None             # første kalenderår, behovet ikke dækkes
    fra_alder: int | None
    lavt: bool                      # målt mod det lave forløb (ellers det forventede)


def _faste(res: Fremskrivning) -> tuple[float, int, int, dict[int, float]]:
    """(fast beløb, fra alder, til alder, kalenderår → årets beløb) som visningens hovedtal og graf."""
    if res.jaevn:
        fra = res.jaevn_fra_alder or res.aar[0].alder
        til = res.jaevn_til_alder or res.aar[-1].alder
        par = [(j, a) for j, a in zip(res.jaevn.aar, res.aar) if fra <= a.alder <= til]
        niveau = [j.jaevn / j.vaegt * a.realfaktor / MAANEDER for j, a in par if j.vaegt > 0]
        return min(niveau), fra, til, {a.kalenderaar: j.jaevn * a.realfaktor / MAANEDER for j, a in par}
    foerste = next((a for a in res.aar if a.alder > res.folkepensionsalder), res.aar[-1])
    pr_aar = {a.kalenderaar: a.netto_real / MAANEDER for a in res.aar if a.alder >= foerste.alder}
    return foerste.netto_real / MAANEDER, foerste.alder, res.aar[-1].alder, pr_aar


def noegletal(res: Fremskrivning, lav: Fremskrivning | None = None) -> Noegletal:
    """Planens nøgletal. Lavt afkast fra branchestandardens lave forløb, ellers fra `lav` (egne antagelser)."""
    fast, fra, til, pr_aar = _faste(res)
    foedt = res.aar[0].kalenderaar - res.aar[0].alder
    til_slut = [a for a in res.aar if a.alder <= til]
    formue = next((f for f in res.formue if f.alder == til), res.formue[-1] if res.formue else None)
    lav = (res.prognose or {}).get("lav") or lav
    lav_fast, _, _, lav_pr_aar = _faste(lav) if lav is not None else (None, None, None, None)
    return Noegletal(
        fast_maaned=fast, fra_alder=fra, til_alder=til, foerste_aar=foedt + fra, sidste_aar=foedt + til,
        pr_aar=pr_aar,
        skat_i_alt=sum((a.skat_i_alt + a.skat_opsparing) * a.realfaktor for a in til_slut),
        folkepension_i_alt=sum(k.brutto * a.realfaktor for a in til_slut for k in a.kilder if k.type in FOLKEPENSION),
        formue_slut=(formue.i_plan + formue.uden_for_plan) * formue.realfaktor if formue else 0.0,
        foedselsaar=foedt, lav_maaned=lav_fast, lav_pr_aar=lav_pr_aar)


def _sum(a: Mapping[int, float], b: Mapping[int, float]) -> dict[int, float]:
    return {k: a.get(k, 0.0) + b.get(k, 0.0) for k in sorted(a.keys() | b.keys())}


def samlet(a: Noegletal, b: Noegletal) -> Noegletal:
    """Husstandens nøgletal: summerne, og årene fra den tidligste til den seneste (som 012's samlede visning)."""
    begge_lav = a.lav_pr_aar is not None and b.lav_pr_aar is not None
    return Noegletal(
        fast_maaned=a.fast_maaned + b.fast_maaned, fra_alder=None, til_alder=None,
        foerste_aar=min(a.foerste_aar, b.foerste_aar), sidste_aar=max(a.sidste_aar, b.sidste_aar),
        pr_aar=_sum(a.pr_aar, b.pr_aar), skat_i_alt=a.skat_i_alt + b.skat_i_alt,
        folkepension_i_alt=a.folkepension_i_alt + b.folkepension_i_alt, formue_slut=a.formue_slut + b.formue_slut,
        lav_maaned=a.lav_maaned + b.lav_maaned if begge_lav else None,
        lav_pr_aar=_sum(a.lav_pr_aar, b.lav_pr_aar) if begge_lav else None)


def sammenlign(a: Noegletal, b: Noegletal) -> Forskel:
    """Forskellen fra a til b (b − a). Antisymmetrisk, og 0 for en plan sammenlignet med sig selv (SC-002)."""
    return Forskel(
        fast_maaned=b.fast_maaned - a.fast_maaned,
        foerste_aar=b.foerste_aar - a.foerste_aar, sidste_aar=b.sidste_aar - a.sidste_aar,
        pr_aar={k: b.pr_aar.get(k, 0.0) - a.pr_aar.get(k, 0.0) for k in sorted(a.pr_aar.keys() | b.pr_aar.keys())},
        skat_i_alt=b.skat_i_alt - a.skat_i_alt, folkepension_i_alt=b.folkepension_i_alt - a.folkepension_i_alt,
        formue_slut=b.formue_slut - a.formue_slut,
        lav_maaned=None if a.lav_maaned is None or b.lav_maaned is None else b.lav_maaned - a.lav_maaned)


def daekning(n: Noegletal, behov_maaned: float) -> Daekning:
    """Borgerens behov pr. måned mod årets beløb ved lavt afkast, år for år (US4, FR-006). Uden et lavt
    forløb bruges det forventede."""
    lavt = n.lav_pr_aar is not None
    mangler = {k: behov_maaned - v for k, v in sorted((n.lav_pr_aar if lavt else n.pr_aar).items())
               if v < behov_maaned - DAEKNING_TOLERANCE}
    if not mangler:
        return Daekning(True, 0.0, None, None, lavt)
    fra = min(mangler)
    return Daekning(False, max(mangler.values()), fra, fra - n.foedselsaar if n.foedselsaar is not None else None, lavt)
