"""Din fremtid på 2 minutter (feature Ung U01, research R1–R4).

Lønkurve → indbetaling → depot → udbetaling efter skat. Lønnen og pensionsandelen pr. fag kommer fra det
fastfrosne udtræk af lønstatistikken (`ung_loen.toml`), fagene fra `ung_fag.toml` og antagelserne fra `ung.toml`.
Depotet bruger pensionens tre reale stier fra U08 (035), og udbetalingen regnes af kernen `beregn` (FR-104): skat,
folkepension, modregning og ATP. Alle beløb er i dagens kroner.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date

from . import register
from .model import Antagelser, Ordning, Pensionsprofil, UgyldigtInput
from .opsparing import (FOERSTE_UNG, MAANEDER, NIVEAUER, forventet_folkepensionsalder, pensionens_afkast, u)
from .register.opslag import Regelopslag

# LONS50's aldersgrupper og deres midtpunkt i år (profilen interpoleres lineært mellem midtpunkterne).
ALDERSGRUPPER = (("-19", 18.0), ("20-24", 22.5), ("25-29", 27.5), ("30-34", 32.5), ("35-39", 37.5),
                 ("40-44", 42.5), ("45-49", 47.5), ("50-54", 52.5), ("55-59", 57.5), ("60-", 62.5))
ALDER_40 = 40                     # borgeren kan rette lønnen ved 40 år (spec, Q2)
FOLKEPENSION = ("grundbeloeb", "pensionstillaeg", "aeldrecheck", "mediecheck")
MODREGNES = ("pensionstillaeg", "aeldrecheck")   # de indtægtsafhængige ydelser


# ── Fag og løn (R1–R3) ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class Fag:
    id: str
    navn: str
    niveau: str
    uddannelse_aar: float
    maanedsloen: float            # standardberegnet månedsfortjeneste uden pension, kr.
    pensionsandel: float          # pension inkl. ATP i procent af lønnen uden pension (brøk)
    kilde: str                    # "lons20" eller "lons11"
    kode: str                     # DISCO- eller uddannelseskoden, tallene kommer fra
    fra_uddannelse: bool          # faget har ikke tal i LONS20; uddannelsesniveauet bruges (edge case)
    uddannelse_fra_disco: bool = False  # en arbejdsfunktion fra LONS20 uden for kataloget: niveau fra DISCO-gruppen


def _tal(raekke: dict) -> tuple[float, float]:
    """Månedsløn uden pension og pensionsandelen fra en række i udtrækket (R3)."""
    uden = raekke["stand"] - raekke["pensst"]
    return raekke["mdrsnit"] * uden / raekke["stand"], raekke["pensst"] / uden


DISCO = "disco_"


def _dst_fag() -> dict[str, str]:
    """Arbejdsfunktionerne i LONS20, som kataloget ikke har som fag: kode → DST's navn."""
    kuraterede = {f["disco"] for f in register.ung_fag()["fag"]}
    return {kode: r["navn"] for kode, r in register.ung_loen()["lons20"].items() if kode not in kuraterede}


def fagkatalog() -> list[dict]:
    """Fag, alle øvrige arbejdsfunktioner fra lønstatistikken og "andet": id, navn, søgeord."""
    k = register.ung_fag()
    return ([{"id": f["id"], "navn": f["navn"], "soeg": f.get("soeg", [])} for f in k["fag"]]
            + [{"id": DISCO + kode, "navn": navn, "soeg": []} for kode, navn in _dst_fag().items()]
            + [{"id": f["id"], "navn": f["navn"], "soeg": f.get("soeg", [])} for f in k["andet"]])


def _fra_disco(kode: str) -> Fag:
    """En arbejdsfunktion uden for kataloget: lønnen fra LONS20, uddannelsen fra ILO's skill level (forenkling)."""
    k, l = register.ung_fag(), register.ung_loen()
    navn = _dst_fag().get(kode)
    if navn is None:
        raise UgyldigtInput("fag", "Vælg et fag på listen eller \"andet\"")
    niveauer = k["disco_niveau"]
    praefiks = max((p for p in niveauer["skill_level"] if kode.startswith(p)), key=len)
    andet = next(x for x in k["andet"] if x["id"] == niveauer["andet"][str(niveauer["skill_level"][praefiks])])
    loen, andel = _tal(l["lons20"][kode])
    return Fag(DISCO + kode, navn, andet["niveau"], float(andet["uddannelse_aar"]), loen, andel, "lons20", kode, False,
               uddannelse_fra_disco=True)


def fag(id: str) -> Fag:
    if id.startswith(DISCO):
        return _fra_disco(id.removeprefix(DISCO))
    k, l = register.ung_fag(), register.ung_loen()
    f = next((x for x in (*k["fag"], *k["andet"]) if x["id"] == id), None)
    if f is None:
        raise UgyldigtInput("fag", "Vælg et fag på listen eller \"andet\"")
    if f.get("disco") in l["lons20"]:
        kilde, kode, fra_udd = "lons20", f["disco"], False
    else:
        kilde, kode, fra_udd = "lons11", f["lons11"], "disco" in f
    loen, andel = _tal(l[kilde][kode])
    return Fag(f["id"], f["navn"], f["niveau"], float(f["uddannelse_aar"]), loen, andel, kilde, kode, fra_udd)


def aldersprofil(alder: float) -> float:
    """Lønnen ved `alder` i forhold til alle aldre (LONS50, alder i alt = 1), lineært mellem gruppernes midtpunkter
    og fast uden for dem (R2, forenkling `ung_faelles_aldersprofil`)."""
    l50 = register.ung_loen()["lons50"]
    i_alt = l50["TOT"]["mdrsnit"]
    punkter = [(m, l50[g]["mdrsnit"] / i_alt) for g, m in ALDERSGRUPPER]
    if alder <= punkter[0][0]:
        return punkter[0][1]
    for (a0, v0), (a1, v1) in zip(punkter, punkter[1:]):
        if alder <= a1:
            return v0 + (v1 - v0) * (alder - a0) / (a1 - a0)
    return punkter[-1][1]


@dataclass(frozen=True)
class Loenkurve:
    """Månedsløn uden pension i dagens kroner pr. alder: fagets niveau × aldersprofil × real lønvækst, med
    borgerens rettelser ved start og ved 40 år (lineært imellem; efter 40 år følger kurven profilen)."""
    niveau: float                 # fagets månedsløn (alle aldre)
    alder_nu: float
    start: float                  # alder ved første job
    vaekst: float
    startloen: float | None = None
    loen_40: float | None = None

    def statistik(self, alder: float) -> float:
        return self.niveau * aldersprofil(alder) * (1 + self.vaekst) ** (alder - self.alder_nu)

    def _faktor(self, alder: float) -> float:
        fs = self.startloen / self.statistik(self.start) if self.startloen else 1.0
        f40 = self.loen_40 / self.statistik(ALDER_40) if self.loen_40 else 1.0
        if self.start >= ALDER_40:
            return fs if self.startloen else f40
        if alder <= self.start:
            return fs
        if alder >= ALDER_40:
            return f40
        return fs + (f40 - fs) * (alder - self.start) / (ALDER_40 - self.start)

    def __call__(self, alder: float) -> float:
        return self.statistik(alder) * self._faktor(alder)


# ── Depot (FR-002) ───────────────────────────────────────────────────────────

def depot(kurve: Loenkurve, andel: float, atp_aar: float, real_pr_aar: list[float], alder_m: int, start_m: int,
          slut_m: int, vaekst_m: int, ekstra_maaned: float = 0.0,
          startsaldo: float = 0.0) -> tuple[float, list[tuple[float, float, float]]]:
    """Depotet måned for måned i dagens kroner. Indbetaling sidst i måneden = løn × andel − ATP-bidraget (ATP regnes
    af kernen), fra første job (`start_m`) til folkepensionsalderen (`slut_m`), plus `ekstra_maaned` fra nu;
    afkastet fortsætter til `vaekst_m` (udbetalingens start). `startsaldo` står i depotet fra i dag. Måneder regnes
    fra fødslen.
    Returnerer depotet og (alder, løn pr. år, depot) ved hver hel alder."""
    saldo, punkter = float(startsaldo), []
    for m in range(alder_m, vaekst_m):
        k = (m - alder_m) // MAANEDER
        saldo *= (1 + real_pr_aar[min(k, len(real_pr_aar) - 1)]) ** (1 / MAANEDER)
        alder = m / MAANEDER
        loen = kurve(alder) if start_m <= m < slut_m else 0.0
        if m < slut_m:
            saldo += max(0.0, loen * andel - atp_aar / MAANEDER) + ekstra_maaned
        if m % MAANEDER == 0 or m == alder_m:
            punkter.append((alder, loen * MAANEDER, saldo))
    return saldo, punkter


# ── Udbetalingen via kernen (FR-104) ─────────────────────────────────────────

def gennemsnitskommune(satsaar: int) -> str:
    """Kommunen med skatteprocenten nærmest landsgennemsnittet (uvægtet; forenkling `ung_gennemsnitskommune`)."""
    satser = register.kommuneregister(satsaar).satser
    snit = sum(satser.values()) / len(satser)
    return min(sorted(satser), key=lambda k: abs(satser[k] - snit))


@dataclass(frozen=True)
class Udbetaling:
    """Det første hele år med folkepension og pension, pr. måned i dagens kroner."""
    netto: float
    folkepension: float           # netto
    atp: float                    # netto
    arbejdsmarkedspension: float  # netto
    brutto_pension: float         # arbejdsmarkedspensionen før skat
    offentlige_brutto: float      # pensionstillæg og ældrecheck før skat (det, der kan modregnes)


def udbetaling(depot_ved_start: float, foedselsdato: date, start_alder: int, afkast_efter: float, vaekst: float,
               satsaar: int, beregningsdato: date) -> tuple[Udbetaling, tuple[str, ...]]:
    """Kernen `beregn` for en enlig pensionist med hele depotet som livsvarig pension fra `start_alder` (Q3).
    Uden inflation og med satser, der følger lønnen (`vaekst`), så alt er i dagens kroner. Depotet står stille, til
    udbetalingen begynder, og forrentes derefter med `afkast_efter`."""
    from .fremskrivning import beregn

    start_aar = foedselsdato.year + start_alder
    ordning = Ordning("arbejdsmarkedspension", "livsvarig", depot_ved_start, start_alder,
                      afkast_forloeb={a: 0.0 for a in range(beregningsdato.year, start_aar)})
    profil = Pensionsprofil(foedselsdato=foedselsdato, civilstand="enlig", kommune=gennemsnitskommune(satsaar),
                            ordninger=(ordning,) if depot_ved_start > 0 else ())
    antagelser = Antagelser(afkast_efter_pal=afkast_efter, inflation=0.0, satsregulering=vaekst)
    f = beregn(profil, antagelser, satsaar, beregningsdato, med_spaend=False)
    aar = next(a for a in f.aar if a.alder == start_alder)
    netto = {t: sum(k.netto for k in aar.kilder if k.type == t) / MAANEDER for t in {k.type for k in aar.kilder}}
    brutto = {t: sum(k.brutto for k in aar.kilder if k.type == t) / MAANEDER for t in {k.type for k in aar.kilder}}
    return Udbetaling(
        netto=aar.netto_real / MAANEDER,
        folkepension=sum(netto.get(t, 0.0) for t in FOLKEPENSION),
        atp=netto.get("atp", 0.0),
        arbejdsmarkedspension=netto.get("livsvarig", 0.0),
        brutto_pension=brutto.get("livsvarig", 0.0),
        offentlige_brutto=sum(brutto.get(t, 0.0) for t in MODREGNES),
    ), tuple(aar.flag)


# ── Hele svaret (U01) ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DinFremtid:
    henvis: bool
    fag: Fag | None = None
    alder: float = 0.0
    folkepensionsalder: float = 0.0
    status: str = ""
    tidligste_udbetaling: float = 0.0
    udbetaling_alder: int = 0           # første hele år med pension
    start_job: float = 0.0
    startloen: float = 0.0              # månedsløn ved første job (dagens kroner)
    loen_40: float = 0.0                # månedsløn ved 40 år
    pensionsandel: float = 0.0
    egne: tuple[str, ...] = ()          # felter, borgeren selv har rettet
    loen: list = field(default_factory=list)          # [(alder, årsløn)]
    depot: dict = field(default_factory=dict)         # niveau → depot ved udbetalingen
    forloeb: dict = field(default_factory=dict)       # niveau → [(alder, depot)]
    pension: dict = field(default_factory=dict)       # niveau → Udbetaling
    modregning: dict = field(default_factory=dict)    # niveau → kr./md. før skat
    uden_pension: Udbetaling | None = None
    en_ting: dict = field(default_factory=dict)       # {"ekstra": kr./md., "mere": kr./md. netto (forventet),
    #                                                    "mere_niveau": {niveau: kr./md. netto}}
    flag: tuple = ()
    sporing: tuple = ()


def din_fremtid(foedselsdato: date, beregningsdato: date, fag_id: str, satsaar: int, *,
                startloen: float | None = None, loen_40: float | None = None, pensionsandel: float | None = None,
                arbejder_allerede: bool = False, scenarie: str = "gaeldende",
                ekstra_maaned: float | None = None, startsaldo: float = 0.0) -> DinFremtid:
    """Pensionen om måneden efter skat i dagens kroner, lav/forventet/høj, og "én ting, der flytter mest" (U01).
    `startloen` og `loen_40` er månedsløn uden pension; `pensionsandel` er en brøk (0 = ingen arbejdsgiverpension).
    `ekstra_maaned`: den ekstra opsparing pr. måned fra nu i "Spar ekstra op" (den samlede ung-side); None =
    registrets beløb (`ung.ekstra_opsparing`). `startsaldo`: det, der allerede er sparet op; det tæller med i "mere
    om måneden" sammen med den ekstra opsparing (produktejer 2026-12-12)."""
    o = Regelopslag(satsaar, beregningsdato.year, 0.0)
    alder_m = (beregningsdato.year - foedselsdato.year) * MAANEDER + beregningsdato.month - foedselsdato.month
    if foedselsdato < FOERSTE_UNG or alder_m // MAANEDER > u("ung.maks_alder"):
        return DinFremtid(henvis=True)
    g = u("ung.graenser")
    for navn, v in (("startloen", startloen), ("loen_40", loen_40)):
        if v is not None and not g["loen_min_maaned"] <= v <= g["loen_max_maaned"]:
            raise UgyldigtInput(navn, f"Skriv en månedsløn mellem {g['loen_min_maaned']:,} og "
                                      f"{g['loen_max_maaned']:,} kr.".replace(",", "."))
    if ekstra_maaned is not None and ekstra_maaned < 0:
        raise UgyldigtInput("maaned_beloeb", "Beløbet kan ikke være negativt")
    if startsaldo < 0:
        raise UgyldigtInput("startsaldo", "Beløbet kan ikke være negativt")
    if pensionsandel is not None and not 0 <= pensionsandel <= g["pension_max"]:
        raise UgyldigtInput("pensionsandel", f"Skriv en procent mellem 0 og {round(g['pension_max'] * 100)}")
    f = fag(fag_id)
    if f.fra_uddannelse:
        o.marker("forenkling:ung_fag_fra_uddannelse")
    if f.uddannelse_fra_disco:
        o.marker("forenkling:ung_uddannelse_fra_disco")

    fp, status = forventet_folkepensionsalder(foedselsdato, o, scenarie)
    tidligste = fp - o.v("ordning.udbetalingsalder.fra_2018")["aar_foer_fp"]
    # Folkepensionen udbetales fra måneden efter, at alderen er nået; det første hele kalenderår med folkepension
    # er det år, pensionen og depotet ses i. Måneder regnes fra fødselsmåneden.
    foerste = foedselsdato.month - 1 + round(fp * MAANEDER) + 1       # første måned med folkepension (fra januar i fødselsåret)
    start_alder = math.ceil(foerste / MAANEDER)
    alder = alder_m / MAANEDER
    fj = u("ung.foerste_job")
    start_job = alder if arbejder_allerede else max(alder, fj["start_alder"][f.niveau] + f.uddannelse_aar,
                                                    fj["min_alder"])
    start_m = math.ceil(start_job * MAANEDER)
    slut_m = round(fp * MAANEDER)
    vaekst_m = start_alder * MAANEDER - (foedselsdato.month - 1)        # 1. januar i året med den første hele pension
    vaekst = u("ung.real_loenvaekst")
    atp = u("ung.atp_bidrag")
    andel = f.pensionsandel if pensionsandel is None else pensionsandel
    kurve = Loenkurve(f.maanedsloen, alder, start_job, vaekst, startloen, loen_40)
    o.marker("forenkling:ung_faelles_aldersprofil")
    o.marker("forenkling:ung_loen_statistikaar")
    o.marker("forenkling:ung_enlig")
    o.marker("forenkling:ung_livsvarig_hele_depotet")
    o.marker("forenkling:ung_satser_foelger_loennen")
    o.marker("forenkling:ung_gennemsnitskommune")
    o.marker("forenkling:ung_pensionsandel_fra_foerste_job")
    o.marker("forenkling:ung_aarlige_stier_fordelt_paa_maaneder")

    aar = math.ceil((vaekst_m - alder_m) / MAANEDER)
    stier = pensionens_afkast(foedselsdato, beregningsdato, aar, o)
    depoter, forloeb, pension, modregning, kerneflag = {}, {}, {}, {}, []
    uden, fl = udbetaling(0.0, foedselsdato, start_alder, 0.0, vaekst, satsaar, beregningsdato)
    kerneflag += fl
    for n in NIVEAUER:
        saldo, punkter = depot(kurve, andel, atp, stier[n], alder_m, start_m, slut_m, vaekst_m)
        depoter[n], forloeb[n] = saldo, [(a, d) for a, _, d in punkter]
        if n == "forventet":
            loen = [(a, l) for a, l, _ in punkter if l > 0]
        pension[n], fl = udbetaling(saldo, foedselsdato, start_alder, stier[n][-1], vaekst, satsaar, beregningsdato)
        modregning[n] = max(0.0, uden.offentlige_brutto - pension[n].offentlige_brutto)
        kerneflag += fl
    ekstra = u("ung.ekstra_opsparing") / MAANEDER if ekstra_maaned is None else ekstra_maaned
    # Hvor meget mere om måneden med den ekstra opsparing og det, der allerede er sparet op, for hvert afkast
    # (produktejer 2026-12-10 og 2026-12-12).
    mere = dict.fromkeys(NIVEAUER, 0.0)
    if ekstra > 0 or startsaldo > 0:
        if startsaldo > 0:
            o.marker("forenkling:ung_startsaldo_som_ekstra")
        for n in NIVEAUER:
            saldo_ekstra, _ = depot(kurve, andel, atp, stier[n], alder_m, start_m, slut_m, vaekst_m, ekstra, startsaldo)
            med_ekstra, _ = udbetaling(saldo_ekstra, foedselsdato, start_alder, stier[n][-1], vaekst, satsaar,
                                       beregningsdato)
            mere[n] = med_ekstra.netto - pension[n].netto
    egne = tuple(n for n, v in (("startloen", startloen), ("loen_40", loen_40), ("pensionsandel", pensionsandel))
                 if v is not None)
    return DinFremtid(
        henvis=False, fag=f, alder=alder, folkepensionsalder=fp, status=status, tidligste_udbetaling=tidligste,
        udbetaling_alder=start_alder, start_job=start_job, startloen=kurve(start_job), loen_40=kurve(ALDER_40),
        pensionsandel=andel, egne=egne, loen=loen, depot=depoter,
        forloeb=forloeb, pension=pension, modregning=modregning, uden_pension=uden,
        en_ting={"ekstra": ekstra, "startsaldo": startsaldo, "mere": mere["forventet"], "mere_niveau": mere},
        flag=tuple(dict.fromkeys([*o.flag, *kerneflag])), sporing=tuple(o.brugt))
