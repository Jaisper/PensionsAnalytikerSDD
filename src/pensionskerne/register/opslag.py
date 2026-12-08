"""Regelopslag: eneste vej fra beregningen ind i registret (research T5).

Hvert opslag registreres i sporingen, flag for ikke-verificerede poster sættes
automatisk, og streng tilstand afviser dem. Beløb med `reguleres = true` fremskrives
med satsreguleringen fra satsåret til kalenderåret (FR-060).
"""
from __future__ import annotations

from typing import Any

from ..model import UverificeretRegel
from . import Boligpriser, BoligpriserSE, boligpriser, boligpriser_se, kommuneregister, kommune_noegle, post, valutakurser


class Regelopslag:
    def __init__(self, satsaar: int, kalenderaar: int, satsregulering: float, streng: bool = False):
        self.satsaar = satsaar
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
        return (1 + self.satsregulering) ** max(0, self.kalenderaar - self.satsaar)

    # ── opslag ───────────────────────────────────────────────────────────
    def v(self, id: str) -> Any:
        """Værdien for kalenderåret (satsreguleret, hvis posten er et beløb, der reguleres)."""
        if id in self._vaerdier:  # allerede registreret i sporingen
            return self._vaerdier[id]
        p = post(self.satsaar, id)
        self._registrer(p.id, p.status, p.kilde)
        vaerdi = p.vaerdi * self.reguleringsfaktor if p.reguleres else p.vaerdi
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
