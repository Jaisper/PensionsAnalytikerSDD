"""Rente-på-rente for Ung (feature U08, research R1–R2).

Rene funktioner. Satser og forudsætninger kommer fra registret (Princip II): Rådets afkast, standardafvigelser
og inflation, standardprofilen og PAL-skatten (035), og den forventede folkepensionsalder pr. halvårgang.
Alle beløb er i dagens kroner: indbetalingen er fast i dagens kroner, så kun det reale afkast bruges.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Sequence

from . import register
from .model import Ordning, Pensionsprofil
from .prognose import forudsaetninger, mu_sigma, ordningens_stier
from .register.opslag import Regelopslag

MAANEDER = 12
AKTIEANDEL_BLANDET = 0.5          # "50/50" er produktets definition af den blandede portefølje (U00 FR-019)
SIDSTE_AAR_KORT, SIDSTE_AAR_MELLEM = 5, 10   # Rådets perioder (henstillingen pkt. 7.2, som prognose.py)


def u(id: str):
    """En post fra Ungs register (`ung.toml`)."""
    return register.ung_poster()[id].vaerdi


def real(nominel: float, inflation: float) -> float:
    """Realt afkast: (1 + nominelt) / (1 + inflation) − 1."""
    return (1 + nominel) / (1 + inflation) - 1


def _inflation(o: Regelopslag, aar: int) -> float:
    """Rådets inflation for år `aar` i fremregningen (1 = første år)."""
    i = o.v("raadet.inflation")
    return i["aar_1_5"] if aar <= SIDSTE_AAR_KORT else i["aar_6_10"] if aar <= SIDSTE_AAR_MELLEM else i["aar_11"]


# ── Folkepensionsalderen (R1) ────────────────────────────────────────────────

def forventet_folkepensionsalder(foedselsdato: date, o: Regelopslag, scenarie: str = "gaeldende") -> tuple[float, str]:
    """Den forventede folkepensionsalder for halvårgangen og om den er "vedtaget" eller "forventet". Scenariet er
    gældende indeksering (DREAM 2025) eller Pensionskommissionens anbefaling (BM 2022). Den vedtagne alder har
    forrang, hvor tabellen ikke dækker årgangen, eller hvor den er den samme."""
    vedtaget = next(r["alder"] for r in o.v("fp.folkepensionsalder") if r["foedt_fra"] <= foedselsdato <= r["foedt_til"])
    tabel = u("fp.folkepensionsalder.forventet" if scenarie == "gaeldende" else "fp.folkepensionsalder.anbefaling")
    alder = next((r["alder"] for r in tabel if r["foedt_fra"] <= foedselsdato <= r["foedt_til"]), None)
    if alder is None or alder <= vedtaget:
        return vedtaget, "vedtaget"
    return alder, "forventet"


# ── Opsparingen måned for måned (FR-002) ─────────────────────────────────────

@dataclass(frozen=True)
class Punkt:
    maaned: int        # måneder fra i dag
    indbetalt: float
    saldo: float

    @property
    def afkast(self) -> float:
        return self.saldo - self.indbetalt


def maanedlig_opsparing(beloeb: float, real_pr_aar: Sequence[float], maaneder: int, fra: int = 0,
                        til: int | None = None, startsaldo: float = 0.0) -> list[Punkt]:
    """Saldoen ved hvert helt år og til sidst. Indbetalingen sker sidst i måned m for fra ≤ m < til, efter
    månedens rente (1 + r)^(1/12) − 1 med årets reale afkast. `startsaldo` er det, der allerede står i dag; det
    tæller med i det indbetalte."""
    til = maaneder if til is None else til
    saldo = indbetalt = float(startsaldo)
    punkter = [Punkt(0, saldo, saldo)]
    for m in range(maaneder):
        saldo *= (1 + real_pr_aar[m // MAANEDER]) ** (1 / MAANEDER)
        if fra <= m < til:
            saldo += beloeb
            indbetalt += beloeb
        if (m + 1) % MAANEDER == 0 or m + 1 == maaneder:
            punkter.append(Punkt(m + 1, indbetalt, saldo))
    return punkter


def vaerdi_af_1_kr(real_pr_aar: Sequence[float], maaneder: int) -> float:
    """Hvad 1 kr. sat ind i dag er værd efter `maaneder` måneder."""
    return math.prod((1 + real_pr_aar[m // MAANEDER]) ** (1 / MAANEDER) for m in range(maaneder))


# ── Afkastet (R2) ────────────────────────────────────────────────────────────

def pensionens_afkast(foedselsdato: date, beregningsdato: date, aar: int, o: Regelopslag) -> dict[str, list[float]]:
    """De tre reale stier (lav, forventet, høj) pr. år for en pensionsopsparing som i 035: standardprofilen med
    livscyklus frem mod udbetalingen om `aar` år, Rådets afkast minus investeringsomkostninger, PAL-skat og
    Rådets inflation. Stierne afhænger ikke af beløbet (de skalerer med indbetalingerne)."""
    alder = beregningsdato.year - foedselsdato.year
    ordning = Ordning("ung", "kapitalpension", 0.0, alder + aar, aarlig_indbetaling=float(MAANEDER))
    profil = Pensionsprofil(foedselsdato=foedselsdato, civilstand="enlig", kommune="", ordninger=(ordning,))
    stier = ordningens_stier(ordning, profil, beregningsdato, o)
    return {navn: [real(r, _inflation(o, k + 1)) for k, r in enumerate(sti[beregningsdato.year + k] for k in range(aar))]
            for navn, sti in stier.items()}


@dataclass(frozen=True)
class Aktivklasse:
    real_pr_aar: list[float]
    sigma: float           # standardafvigelse år 1–10 (Rådet)
    nominelt_aar_1: float


def aktivklassernes_afkast(o: Regelopslag, bankrente: float, aar: int) -> dict[str, Aktivklasse]:
    """Bank, obligationer, 50/50 og globale aktier pr. år før skat og omkostninger, realt med Rådets inflation
    (U00 FR-019). Fra år 11 bruger Rådet tre langsigtede klasser ('Obligationer', 'Aktier')."""
    blanding = o.v("branchestandard.blanding")
    vaegte = {"obligationer": {blanding["obligationer"]: 1.0},
              "blandet": {blanding["aktier"]: AKTIEANDEL_BLANDET, blanding["obligationer"]: 1 - AKTIEANDEL_BLANDET},
              "aktier": {blanding["aktier"]: 1.0}}

    def nominelt(w: dict[str, float], k: int) -> float:
        f = forudsaetninger(o, k)
        afkast = dict(zip(f.aktivklasser, f.afkast))
        return sum(v * afkast[f.tilknytning[n] if f.tilknytning else n] for n, v in w.items())

    f1 = forudsaetninger(o, 1)
    ud = {"bank": Aktivklasse([real(bankrente, _inflation(o, k)) for k in range(1, aar + 1)], 0.0, bankrente)}
    for navn, w in vaegte.items():
        ud[navn] = Aktivklasse([real(nominelt(w, k), _inflation(o, k)) for k in range(1, aar + 1)],
                               mu_sigma(w, f1)[1], nominelt(w, 1))
    return ud


# ── Hele siden (U08) ─────────────────────────────────────────────────────────

NIVEAUER = ("lav", "forventet", "hoej")
HORISONTTYPER = ("pension", "tidligste", "alder", "aar")
FOERSTE_UNG = date(1971, 1, 1)   # Ung er for årgange med folkepensionsalder efter den vedtagne (U00)


@dataclass(frozen=True)
class Horisont:
    type: str                    # "pension" | "tidligste" | "alder" | "aar"
    vaerdi: float | None = None  # alder eller antal år


@dataclass(frozen=True)
class Aktivklasser:
    horisonter: list[int]
    klasser: dict[str, dict]     # navn → {"saldo": [...], "daarligt_aar": [...], "real_aar_1": ..., "sigma": ...}


@dataclass(frozen=True)
class Ung:
    henvis: bool
    alder_maaneder: int = 0
    folkepensionsalder: float = 0.0
    status: str = ""
    anden_folkepensionsalder: float = 0.0     # i det andet scenarie
    tidligste_udbetaling: float = 0.0
    slutalder: float = 0.0
    maaneder: int = 0
    forloeb: dict = None                      # niveau → list[Punkt]
    afkast_pr_aar: dict = None                # niveau → gennemsnitligt realt afkast pr. år (geometrisk)
    sammenligninger: dict = None
    aktivklasser: Aktivklasser | None = None
    flag: tuple = ()
    sporing: tuple = ()


def ung(foedselsdato: date, beregningsdato: date, maaned_beloeb: float, horisont: Horisont, satsaar: int,
        scenarie: str = "gaeldende", bankrente: float | None = None, startsaldo: float = 0.0) -> Ung:
    """Rente-på-rente for Ung (U08): opsparingen til horisonten i tre forløb, de faste sammenligninger i kroner
    (U00 FR-013) og aktivklasserne side om side (FR-019). Over Ungs alder eller født før 1971: kun en henvisning.
    `startsaldo` er det, man allerede har sparet op, uden produkt; det regnes som en del af den ekstra opsparing."""
    from .model import UgyldigtInput

    o = Regelopslag(satsaar, beregningsdato.year, 0.0)
    alder_m = (beregningsdato.year - foedselsdato.year) * MAANEDER + beregningsdato.month - foedselsdato.month
    if foedselsdato < FOERSTE_UNG or alder_m // MAANEDER > u("ung.maks_alder"):
        return Ung(henvis=True, forloeb={})
    if maaned_beloeb < 0:
        raise UgyldigtInput("maaned_beloeb", "Beløbet kan ikke være negativt")
    if startsaldo < 0:
        raise UgyldigtInput("startsaldo", "Beløbet kan ikke være negativt")
    if horisont.type not in HORISONTTYPER:
        raise UgyldigtInput("horisont", "Vælg til pension, til tidligste udbetaling, til en alder eller et antal år")
    fp, status = forventet_folkepensionsalder(foedselsdato, o, scenarie)
    anden, _ = forventet_folkepensionsalder(foedselsdato, o, "anbefaling" if scenarie == "gaeldende" else "gaeldende")
    tidligste = fp - o.v("ordning.udbetalingsalder.fra_2018")["aar_foer_fp"]
    if horisont.type == "aar":
        maaneder = round((horisont.vaerdi or 0) * MAANEDER)
        slutalder = (alder_m + maaneder) / MAANEDER
    else:
        slutalder = {"pension": fp, "tidligste": tidligste}.get(horisont.type, horisont.vaerdi or 0)
        maaneder = round(slutalder * MAANEDER) - alder_m
    if maaneder < MAANEDER:
        raise UgyldigtInput("horisont", "Vælg en horisont på mindst 1 år")
    if slutalder > fp:
        raise UgyldigtInput("horisont", f"Vælg en alder til og med din forventede folkepensionsalder ({_alder(fp)} år)")
    aar = math.ceil(maaneder / MAANEDER)
    stier = pensionens_afkast(foedselsdato, beregningsdato, aar, o)
    o.marker("forenkling:ung_aarlige_stier_fordelt_paa_maaneder")
    if startsaldo > 0:
        o.marker("forenkling:ung_startsaldo_som_ekstra")
    forloeb = {n: maanedlig_opsparing(maaned_beloeb, stier[n], maaneder, startsaldo=startsaldo) for n in NIVEAUER}
    afkast = {n: vaerdi_af_1_kr(stier[n], aar * MAANEDER) ** (1 / aar) - 1 for n in NIVEAUER}
    s = u("ung.sammenligning")
    udsk = s["udskydelse_aar"] * MAANEDER
    fv = stier["forventet"]
    slut = forloeb["forventet"][-1]
    billigere = [r - s["omkostning"] for r in fv]
    sammenligninger = {
        "afkast": slut.saldo - slut.indbetalt,
        "udskydelse": (slut.saldo - maanedlig_opsparing(maaned_beloeb, fv, maaneder, fra=udsk, startsaldo=startsaldo)[-1].saldo
                       if maaneder > udsk else None),
        "foerste_10": maanedlig_opsparing(maaned_beloeb, fv, maaneder, til=udsk, startsaldo=startsaldo)[-1].saldo if maaneder > udsk else None,
        "en_krone": vaerdi_af_1_kr(fv, maaneder),
        "omkostning": slut.saldo - maanedlig_opsparing(maaned_beloeb, billigere, maaneder, startsaldo=startsaldo)[-1].saldo,
    }
    horisonter = list(s["horisonter"])
    k = aktivklassernes_afkast(o, u("ung.bankrente") if bankrente is None else bankrente, max(horisonter))
    klasser = {}
    for navn, x in k.items():
        saldi = [maanedlig_opsparing(maaned_beloeb, x.real_pr_aar, h * MAANEDER, startsaldo=startsaldo)[-1].saldo for h in horisonter]
        # Et typisk dårligt år: afkastet ca. 2 standardafvigelser under det forventede (U08 US4)
        klasser[navn] = {"saldo": saldi, "daarligt_aar": [sa * (x.nominelt_aar_1 - 2 * x.sigma) for sa in saldi],
                         "real_aar_1": x.real_pr_aar[0], "sigma": x.sigma}
    return Ung(False, alder_m, fp, status, anden, tidligste, slutalder, maaneder, forloeb, afkast, sammenligninger,
               Aktivklasser(horisonter, klasser), tuple(o.flag), tuple(o.brugt))


def _alder(x: float) -> str:
    return f"{int(x)}½" if x % 1 else str(int(x))
