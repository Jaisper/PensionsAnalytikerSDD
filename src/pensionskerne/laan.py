"""Låneplanen år for år (feature 014b, research-014b R103).

Matematik og markedspraksis, ikke lov: et realkreditlån betales i fire terminer om året og et banklån i
tolv. Ydelsen før bidrag er en annuitet med terminsrente = rente / terminer over restløbetiden; bidraget er
bidragssats / terminer af restgælden ved hver termin. Under afdragsfrihed betales kun rente og bidrag, og
bagefter er ydelsen en annuitet over den resterende løbetid. Renten er fast (også for variabel rente:
borgerens nuværende rente, produktejer 2026-12-01). Beløbene er nominelle.

Antallet af terminer er en modelkonstant her, som udjævningens konstanter i `jaevn.py` (Princip II gælder
satser fra lovgivningen).
"""
from __future__ import annotations

from dataclasses import dataclass

TERMINER = {"fast": 4, "variabel": 4, "bank": 12}
LAANETYPER = tuple(TERMINER)


@dataclass(frozen=True)
class LaanAar:
    rente: float
    bidrag: float
    afdrag: float
    restgaeld: float    # ved årets udgang

    @property
    def ydelse(self) -> float:
        return self.rente + self.bidrag + self.afdrag


def _annuitet(restgaeld: float, r: float, n: int) -> float:
    if n <= 0:
        return restgaeld
    return restgaeld / n if r == 0 else restgaeld * r / (1 - (1 + r) ** -n)


def laaneplan(restgaeld: float, rente: float, bidragssats: float, restloebetid_aar: int, afdragsfri_aar: int,
              type_: str, antal_aar: int) -> list[LaanAar]:
    """`antal_aar` år fra i dag. `afdragsfri_aar` er antallet af år fra i dag med kun rente og bidrag."""
    t = TERMINER[type_]
    r, b = rente / t, bidragssats / t
    n_i_alt = max(0, restloebetid_aar) * t
    fri = min(max(0, afdragsfri_aar), max(0, restloebetid_aar)) * t
    gaeld = max(0.0, restgaeld)
    ydelse = None
    plan = []
    termin = 0
    for _ in range(antal_aar):
        aarets = [0.0, 0.0, 0.0]
        for _ in range(t):
            if gaeld <= 0 or termin >= n_i_alt:
                break
            rente_t, bidrag_t = gaeld * r, gaeld * b
            if termin < fri:
                afdrag_t = 0.0
            else:
                if ydelse is None:  # annuiteten fastlægges ved første termin med afdrag
                    ydelse = _annuitet(gaeld, r, n_i_alt - termin)
                afdrag_t = min(gaeld, ydelse - rente_t)
            gaeld -= afdrag_t
            aarets[0] += rente_t
            aarets[1] += bidrag_t
            aarets[2] += afdrag_t
            termin += 1
        if termin >= n_i_alt:
            gaeld = 0.0 if abs(gaeld) < 1e-6 else gaeld
        plan.append(LaanAar(aarets[0], aarets[1], aarets[2], gaeld))
    return plan
