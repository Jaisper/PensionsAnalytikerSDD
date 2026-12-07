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
LAANETYPER = (*TERMINER, "nedsparing")  # 014d: nedsparingslån har ingen terminer
# T112: rentestigningen i scenariet sker fra år nummer 2, altså næste år (forenklingen
# `laan_rentestigning_fra_naeste_aar`).
RENTESTIGNING_FRA_AAR = 2


@dataclass(frozen=True)
class LaanAar:
    rente: float
    bidrag: float
    afdrag: float
    restgaeld: float    # ved årets udgang
    tilskrevet: float = 0.0   # 014d: renter og bidrag lagt til gælden (nedsparingslån); betales ikke
    udbetalt: float = 0.0     # 014d: årets udbetaling fra et nedsparingslån

    @property
    def ydelse(self) -> float:
        return self.rente + self.bidrag + self.afdrag - self.tilskrevet


def _annuitet(restgaeld: float, r: float, n: int) -> float:
    if n <= 0:
        return restgaeld
    return restgaeld / n if r == 0 else restgaeld * r / (1 - (1 + r) ** -n)


def laaneplan(restgaeld: float, rente: float, bidragssats: float, restloebetid_aar: int, afdragsfri_aar: int,
              type_: str, antal_aar: int, rentetillaeg: float = 0.0, tillaeg_fra_aar: int = 1,
              omlaeg_nr: int | None = None, omlaeg_loebetid: int = 0, omlaeg_fri: int = 0) -> list[LaanAar]:
    """`antal_aar` år fra i dag. `afdragsfri_aar` er antallet af år fra i dag med kun rente og bidrag.

    `rentetillaeg` lægges til renten fra år nummer `tillaeg_fra_aar` (1 = første år), som ved en
    rentetilpasning: ydelsen regnes om som en ny annuitet over de resterende terminer (014b T112).

    014i: fra år nummer `omlaeg_nr` er lånet omlagt: samme restgæld, `omlaeg_loebetid` års løbetid og
    `omlaeg_fri` års afdragsfrihed, derefter en ny annuitet (research-014i R801)."""
    t = TERMINER[type_]
    r, b = rente / t, bidragssats / t
    n_i_alt = max(0, restloebetid_aar) * t
    fri = min(max(0, afdragsfri_aar), max(0, restloebetid_aar)) * t
    gaeld = max(0.0, restgaeld)
    ydelse = None
    plan = []
    termin = 0
    for nr in range(1, antal_aar + 1):
        if rentetillaeg and nr == tillaeg_fra_aar:
            r, ydelse = (rente + rentetillaeg) / t, None  # ny annuitet fra næste termin med afdrag
        if nr == omlaeg_nr and gaeld > 0:
            n_i_alt, fri, ydelse = termin + omlaeg_loebetid * t, termin + omlaeg_fri * t, None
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


def nedsparingsplan(udbetaling: float, rente: float, bidragssats: float, antal_udbetalinger: int,
                    antal_aar: int) -> list[LaanAar]:
    """Et nedsparingslån (014d, research-014d R601): `udbetaling` primo hvert af de første `antal_udbetalinger`
    år; renter og bidrag af gælden efter udbetalingen lægges til gælden ved årets udgang (modelvalg: årlig
    tilskrivning). Der betales ingen ydelse; gælden indfries ved salg."""
    gaeld = 0.0
    plan = []
    for nr in range(antal_aar):
        ud = udbetaling if nr < antal_udbetalinger else 0.0
        gaeld += ud
        r, b = gaeld * rente, gaeld * bidragssats
        gaeld += r + b
        plan.append(LaanAar(r, b, 0.0, gaeld, tilskrevet=r + b, udbetalt=ud))
    return plan
