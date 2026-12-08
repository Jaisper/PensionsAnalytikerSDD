"""Regelopslag: eneste vej fra beregningen ind i registret (research T5).

Hvert opslag registreres i sporingen, flag for ikke-verificerede poster sættes
automatisk, og streng tilstand afviser dem. Beløb med `reguleres = true` fremskrives
med satsreguleringen fra satsåret til kalenderåret (FR-060).

Satserne for året (044): kalenderåret bruger det nyeste satsår i registret, der hverken ligger
efter kalenderåret eller efter det ønskede satsår. Mangler satsåret en post (satsen er ikke
offentliggjort endnu), bruges posten fra det nyeste tidligere satsår. Et beløb reguleres altid fra
det år, posten kommer fra.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from ..model import UverificeretRegel
from . import (Boligpriser, BoligpriserSE, boligpriser, boligpriser_se, kommuneregister, kommune_noegle,
               post_med_aar, satsaar as registrerede_satsaar, valutakurser)


@lru_cache(maxsize=None)
def aarets_satsaar(satsaar: int, kalenderaar: int) -> int:
    """Det satsår, kalenderåret bruger: det nyeste registrerede år ≤ både satsåret og kalenderåret.
    Ligger kalenderåret før registret, bruges det ældste år. Et ukendt satsår gives videre uændret,
    så opslaget fejler som før."""
    aar = registrerede_satsaar()
    if satsaar not in aar:
        return satsaar
    kandidater = [a for a in aar if a <= min(satsaar, kalenderaar)]
    return max(kandidater) if kandidater else aar[0]


class Regelopslag:
    def __init__(self, satsaar: int, kalenderaar: int, satsregulering: float, streng: bool = False):
        self.satsaar = aarets_satsaar(satsaar, kalenderaar)
        self.kalenderaar = kalenderaar
        self.satsregulering = satsregulering
        self.streng = streng
        self.brugt: list[str] = []
        self.flag: list[str] = []
        self._vaerdier: dict[str, Any] = {}  # samme post giver altid samme værdi for samme år

    # ── intern registrering ──────────────────────────────────────────────
    def _registrer(self, id: str, status: str, kilde: str) -> None:
        if self.streng and status != "verificeret":
            raise UverificeretRegel(id, kilde, status)
        if id not in self.brugt:
            self.brugt.append(id)
        if status != "verificeret":
            self.marker(f"{status}:{id}")

    def marker(self, flag: str) -> None:
        if flag not in self.flag:
            self.flag.append(flag)

    @property
    def reguleringsfaktor(self) -> float:
        return self._faktor(self.satsaar)

    def _faktor(self, fra_aar: int) -> float:
        return (1 + self.satsregulering) ** max(0, self.kalenderaar - fra_aar)

    def postens_aar(self, id: str) -> int:
        """Det satsår, postens værdi kommer fra (kan være ældre end `satsaar`, hvis posten er arvet)."""
        return post_med_aar(self.satsaar, id)[0]

    # ── opslag ───────────────────────────────────────────────────────────
    def v(self, id: str) -> Any:
        """Værdien for kalenderåret (satsreguleret, hvis posten er et beløb, der reguleres)."""
        if id in self._vaerdier:  # allerede registreret i sporingen
            return self._vaerdier[id]
        fra_aar, p = post_med_aar(self.satsaar, id)
        self._registrer(p.id, p.status, p.kilde)
        vaerdi = p.vaerdi * self._faktor(fra_aar) if p.reguleres else p.vaerdi
        self._vaerdier[id] = vaerdi
        return vaerdi

    def husk(self, noegle: str, lav):
        """Afledte værdier (fx listen af skattetrin), lavet én gang pr. år af `lav()` — kun ud fra
        opslag i dette år, så de registreres i sporingen første gang."""
        if noegle not in self._vaerdier:
            self._vaerdier[noegle] = lav()
        return self._vaerdier[noegle]

    def antagelse(self, navn: str, vaerdi: Any) -> Any:
        id = f"antagelse.{navn}"
        if id not in self.brugt:
            self.brugt.append(id)
        return vaerdi

    def kommuneskat(self, navn: str) -> float:
        reg, noegle = self._kommune(navn)
        self._registrer(f"kommune.{noegle}", reg.status, reg.kilde)
        return reg.satser[noegle]

    def kirkeskat(self, navn: str) -> float:
        reg, noegle = self._kommune(navn)
        self._registrer(f"kirkeskat.{noegle}", reg.status, reg.kilde)
        return reg.kirkeskat[noegle]

    def grundskyld(self, navn: str) -> float:
        """Kommunens grundskyldspromille som brøk (ESL § 28; feature 014a)."""
        reg, noegle = self._kommune(navn)
        self._registrer(f"grundskyld.{noegle}", reg.status, reg.kilde)
        return reg.grundskyld[noegle]

    def boligpriser(self) -> Boligpriser:
        """EJ56 og PRIS8 fra Danmarks Statistik (feature 014e)."""
        b = boligpriser()
        self._registrer("boligpriser.ej56", b.status, b.kilder["ej56"])
        self._registrer("boligpriser.pris8", b.status, b.kilder["pris8"])
        return b

    def boligpriser_se(self) -> BoligpriserSE:
        """SCB's fastighetsprisindex og KPI (feature 014g, research-014g R307)."""
        b = boligpriser_se()
        for k in ("smaahus", "fritid", "kpi"):
            self._registrer(f"boligpriser_se.{k}", b.status, b.kilder[k])
        return b

    def valutakurs(self, valuta: str) -> float:
        """Kroner pr. enhed af valutaen efter Nationalbankens kurs (feature 014g). Kroner er 1."""
        if valuta == "DKK":
            return 1.0
        v = valutakurser()
        kurs = v.kurser[valuta]
        self._registrer("valuta.kurser", v.status, f"{v.kilde}, kurs {v.dato}")
        return kurs

    def landsdel(self, kommune: str) -> str:
        """Kommunens landsdel efter DST's nomenklatur (feature 014e)."""
        b = boligpriser()
        _, noegle = self._kommune(kommune)
        self._registrer("boligpriser.geografi", b.status, b.kilder["geografi"])
        return b.landsdel[noegle]

    def _kommune(self, navn: str):
        reg = kommuneregister(self.satsaar)
        noegle = kommune_noegle(self.satsaar, navn)
        if noegle is None:
            raise KeyError(navn)
        return reg, noegle

    def overtag(self, andet: "Regelopslag") -> None:
        for id in andet.brugt:
            if id not in self.brugt:
                self.brugt.append(id)
        for f in andet.flag:
            self.marker(f)
