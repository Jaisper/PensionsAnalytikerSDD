"""Salg og køb af bolig (feature 014c; research-014c R402–R403).

- Provenu = salgspris − salgsomkostninger − restgæld − indefrosset gæld. Lånene indfries, og den indefrosne
  gæld forfalder ved ejerskifte (ESL § 59, stk. 1). Gevinsten ved salg af en helårsbolig er skattefri
  (ejendomsavancebeskatningsloven § 8); en fritidsbolig gives som forbehold (spec, Edge Cases).
- Salgsomkostninger: borgerens beløb, ellers registrets andel af prisen (Bolius, status sekundær).
- Køb: tinglysningsafgift af skødet (tinglysningsafgiftsloven § 4) og af pant for hvert nyt lån (§ 5).
"""
from __future__ import annotations

from collections.abc import Iterable

from ..register.opslag import Regelopslag


def provenu(salgspris: float, omkostninger: float, restgaeld: float, indefrosset: float) -> float:
    return salgspris - omkostninger - restgaeld - indefrosset


def salgsomkostninger(salgspris: float, eget: float | None, o: Regelopslag) -> float:
    return eget if eget is not None else salgspris * o.v("bolig.salg.omkostninger_andel")


def pantafgift(beloeb: float, o: Regelopslag) -> float:
    """Tinglysningsafgift af pant for et nyt lån (tinglysningsafgiftsloven § 5; også lån i friværdien, 014d)."""
    return o.v("tinglysning.pant.fast") + o.v("tinglysning.pant.sats") * beloeb


def koebsomkostninger(koebspris: float, nye_laan: Iterable[float], o: Regelopslag) -> float:
    afgift = o.v("tinglysning.skoede.fast") + o.v("tinglysning.skoede.sats") * koebspris
    for laan in nye_laan:
        afgift += pantafgift(laan, o)
    return afgift
