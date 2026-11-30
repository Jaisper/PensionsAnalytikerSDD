"""Opdelt ratepension (feature 042): én ordning delt i 2–3 delordninger med hver sit forløb.

Delingen er en (del)overførsel fra en ratepension til en anden for samme person før første udbetaling, som
ikke beskattes (PBL § 41, stk. 1, nr. 3). Hver delordning følger § 11 A for sig; det kontrollerer `valider`, når
delordningerne er udfoldet til almindelige ordninger. Kilder: specs/042-opdelt-ratepension/research.md.

Modelparametre, ikke lov: højst `MAKS_DELORDNINGER` forløb, og andelene skal summere til 1 inden for
`ANDEL_TOLERANCE`. Indbetaling og gebyr fordeles efter andel (forenkling `opdeling_indbetaling_efter_andel`).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date

from .model import Ordning, Pensionsprofil, UgyldigtInput

MIN_DELORDNINGER = 2
MAKS_DELORDNINGER = 3
ANDEL_TOLERANCE = 1e-4  # 0,01 %-point
# "Find bedste plan" afprøver en opdeling, når ratepensionens saldo i dag er mindst dette (dagens kroner).
# Produktejerens valg 2026-11-30; under det er gevinsten typisk lille, og søgningen bliver kortere.
OPDELING_FORSLAG_FRA_KR = 3_000_000


def valider_opdeling(profil: Pensionsprofil, beregningsdato: date) -> None:
    """Opdelingens form. § 11 A pr. delordning kontrolleres af `valider` efter `udfold`."""
    alder_nu = beregningsdato.year - profil.foedselsdato.year
    for o in profil.ordninger:
        if not o.opdeling:
            continue
        felt = f"ordninger[{o.id}].opdeling"
        if o.type != "ratepension":
            raise UgyldigtInput(felt, "Kun en ratepension kan deles op i flere forløb")
        if not MIN_DELORDNINGER <= len(o.opdeling) <= MAKS_DELORDNINGER:
            raise UgyldigtInput(felt, f"En ratepension kan deles op i {MIN_DELORDNINGER} eller {MAKS_DELORDNINGER} forløb")
        if any(d.andel <= 0 for d in o.opdeling):
            raise UgyldigtInput(felt, "Hvert forløb skal have en andel over 0 %")
        if abs(sum(d.andel for d in o.opdeling) - 1.0) > ANDEL_TOLERANCE:
            raise UgyldigtInput(felt, "Andelene skal give 100 % tilsammen")
        if o.udbetaling_start_alder < alder_nu or any(d.udbetaling_start_alder < alder_nu for d in o.opdeling):
            raise UgyldigtInput(felt, "En ordning, der allerede udbetaler, kan ikke deles op her. Spørg dit "
                                      "pensionsselskab")


def udfold(profil: Pensionsprofil) -> Pensionsprofil:
    """Delordningerne som almindelige ordninger `<id>#1..n`. Uden opdeling er profilen den samme."""
    if not any(o.opdeling for o in profil.ordninger):
        return profil
    ordninger: list[Ordning] = []
    for o in profil.ordninger:
        if not o.opdeling:
            ordninger.append(o)
            continue
        for i, d in enumerate(o.opdeling, start=1):
            ordninger.append(replace(
                o, id=f"{o.id}#{i}", saldo=o.saldo * d.andel, aarlig_indbetaling=o.aarlig_indbetaling * d.andel,
                gebyr_pr_aar=o.gebyr_pr_aar * d.andel, udbetaling_start_alder=d.udbetaling_start_alder,
                udbetaling_aar=d.udbetaling_aar, opdeling=(), del_af=o.id))
    return replace(profil, ordninger=tuple(ordninger))
