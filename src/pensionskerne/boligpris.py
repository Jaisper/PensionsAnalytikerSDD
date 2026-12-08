"""Boligprisernes udvikling (feature 014e; spec "Boligværdi og prisudvikling", beslutningerne 2026-12-06).

Data er Danmarks Statistiks EJ56 og PRIS8 i registret. Real serie = EJ56-årsgennemsnit over hele år /
PRIS8. I vinduet [fra, til]:

- forventet = KRYMPNING · ((s[til] / s[fra])^(1 / (til − fra)) − 1): krympning mod 0 % realt, fordi
  stigningerne under rentefaldet efter 1993 ikke kan gentages (research-014e R205),
- σ = standardafvigelsen af de årlige reale ændringer,
- lav og høj t år frem = (1 + forventet ∓ Z · σ / √t)^t: 10. og 90. percentil for et gennemsnit over t
  uafhængige år (forenkling `boligpris_uafhaengige_aar`).

Området er kommunens landsdel. Dækker landsdelen ikke hele vinduet for boligtypen (for få handler), bruges
regionen og ellers hele landet (research R206).

Sverige (014g, research-014g R307): SCB's fastighetsprisindex / KPI-årsgennemsnit. Småhuse pr. län; fritidshuse
pr. region, hvor regionen er hele län, ellers Riket (årsag "ikke_pr_laen"). Mangler länet data for vinduet,
bruges Riket. Samme krympning, Z og vinduer.

Krympning, Z og vinduer er modelvalg i koden (spec FR-005), som udjævningens konstanter i `jaevn.py`.
"""
from __future__ import annotations

import statistics

from .model import Prisudvikling
from .register.opslag import Regelopslag

KRYMPNING = 0.5
Z_10_90 = 1.28
HELE_LANDET = "000"
KVARTALER = 4
VINDUER = (None, 20, 10)   # hele serien, de seneste 20 eller 10 år
KATEGORI = {"parcelhus": "0111", "raekkehus": "0111", "ejerlejlighed": "2103", "sommerhus": "0801"}
SE_KATEGORI = {"parcelhus": "smaahus", "raekkehus": "smaahus", "sommerhus": "fritid"}   # 014g
RIKET = "00"


def _real_serie(omraade: str, kategori: str, o: Regelopslag) -> dict[int, float]:
    b = o.boligpriser()
    pr_aar: dict[int, list[float]] = {}
    for kvartal, v in b.ej56[kategori].get(omraade, []):
        pr_aar.setdefault(int(kvartal.split("K")[0]), []).append(v)
    return {a: sum(q) / KVARTALER / b.pris8[a] for a, q in sorted(pr_aar.items())
            if len(q) == KVARTALER and a in b.pris8}


def _real_serie_se(omraade: str, kategori: str, o: Regelopslag) -> dict[int, float]:
    b = o.boligpriser_se()
    return {a: v / b.kpi[a] for a, v in sorted(b.serier[kategori].get(omraade, [])) if a in b.kpi}


def _serie(land: str, omraade: str, kategori: str, o: Regelopslag) -> dict[int, float]:
    return _real_serie_se(omraade, kategori, o) if land == "SE" else _real_serie(omraade, kategori, o)


def _vindue(vindue: int | None, o: Regelopslag, kategori: str, land: str = "DK") -> tuple[int, int]:
    landet = _serie(land, RIKET if land == "SE" else HELE_LANDET, kategori, o)
    til = max(landet)
    return (min(landet) if vindue is None else til - vindue), til


def _daekker(s: dict[int, float], fra: int, til: int) -> bool:
    return bool(s) and min(s) <= fra and til in s and all(a in s for a in range(fra, til + 1))


def prisudvikling_for(omraade: str, kategori: str, vindue: int | None, o: Regelopslag,
                      aarsag: str | None = None, land: str = "DK") -> Prisudvikling:
    """Niveauerne for et bestemt område (uden fald tilbage)."""
    s = _serie(land, omraade, kategori, o)
    fra, til = _vindue(vindue, o, kategori, land)
    geo = (s[til] / s[fra]) ** (1 / (til - fra)) - 1
    aendringer = [s[a] / s[a - 1] - 1 for a in range(fra + 1, til + 1)]
    navn = o.boligpriser_se().navn(kategori, omraade) if land == "SE" else o.boligpriser().omraader[omraade]
    return Prisudvikling(omraade=omraade, omraade_navn=navn, kategori=kategori, aarsag=aarsag, fra=fra, til=til,
                         forventet=KRYMPNING * geo, sigma=statistics.stdev(aendringer), serie=s, land=land)


def prisudvikling(kommune: str, boligtype: str, vindue: int | None, o: Regelopslag) -> Prisudvikling:
    """Kommunens landsdel; mangler data for vinduet, regionen og ellers hele landet."""
    kategori = KATEGORI[boligtype]
    landsdel = o.landsdel(kommune)
    fra, til = _vindue(vindue, o, kategori)
    aarsag = None
    for omraade in (landsdel, o.boligpriser().region[landsdel], HELE_LANDET):
        s = _real_serie(omraade, kategori, o)
        if _daekker(s, fra, til):
            return prisudvikling_for(omraade, kategori, vindue, o, aarsag)
        aarsag = aarsag or ("ingen_data" if not s else "faa_aar")
    raise KeyError((kommune, boligtype))


def prisudvikling_se(laen: str | None, boligtype: str, vindue: int | None, o: Regelopslag) -> Prisudvikling:
    """Svensk bolig (014g): länet for småhuse; for fritidshuse regionen, hvis den er hele länet, ellers Riket
    med årsag. Mangler området data for vinduet, Riket."""
    kategori = SE_KATEGORI[boligtype]
    laen = laen or RIKET
    b = o.boligpriser_se()
    aarsag = None
    if kategori == "smaahus":
        omraade = laen
    elif laen in b.fritid_region:
        omraade = b.fritid_region[laen]
    else:
        omraade, aarsag = RIKET, (None if laen == RIKET else "ikke_pr_laen")
    fra, til = _vindue(vindue, o, kategori, "SE")
    for omr in dict.fromkeys((omraade, RIKET)):
        s = _real_serie_se(omr, kategori, o)
        if _daekker(s, fra, til):
            return prisudvikling_for(omr, kategori, vindue, o, aarsag, land="SE")
        aarsag = aarsag or ("ingen_data" if not s else "faa_aar")
    raise KeyError((laen, boligtype))


def vaekstfaktor(p: Prisudvikling, t: int, niveau: str) -> float:
    """Den reale værdifaktor t år frem for niveauet "lav", "forventet" eller "hoej"."""
    if t <= 0:
        return 1.0
    d = Z_10_90 * p.sigma / t ** 0.5
    r = {"lav": p.forventet - d, "forventet": p.forventet, "hoej": p.forventet + d}[niveau]
    return (1 + r) ** t
