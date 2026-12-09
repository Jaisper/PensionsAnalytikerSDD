"""Regelregister: alle lovbestemte satser som data (Forfatningens Princip II).

Én TOML-fil pr. satsår (`<år>.toml`) plus `kommuner_<år>.toml`. Forenklingerne ligger i
`forenklinger.toml` (feature 020). Kun læsning.
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Any

from ..model import UgyldigtInput

STATUSSER = ("verificeret", "sekundaer", "uverificeret")
ENHEDER = ("brok", "kr_aar", "sek_aar", "aar", "antal", "dato", "tabel")  # sek_aar: svenske kroner (014g)


@dataclass(frozen=True)
class Registerpost:
    id: str
    vaerdi: Any
    enhed: str
    kilde: str
    status: str
    reguleres: bool


@dataclass(frozen=True)
class Forenkling:
    """En forenkling i beregningen (feature 020, FR-005)."""
    id: str
    omfang: str                 # "markeret" (kun når kernen markerer den) eller "altid"
    titel: str
    beskrivelse: str
    begrundelse: str
    betydning: str
    kilde: str


@dataclass(frozen=True)
class Kommuneregister:
    satser: dict[str, float]
    kirkeskat: dict[str, float]
    navne: dict[str, str]
    aliaser: dict[str, str]
    kilde: str
    status: str
    grundskyld: dict[str, float]  # promille som brøk (feature 014a)


@dataclass(frozen=True)
class Boligpriser:
    """Boligpriser og geografi fra Danmarks Statistik (feature 014e, `boligpriser.toml`)."""
    omraader: dict[str, str]                                 # kode → navn
    kategorier: dict[str, str]                               # EJ56-kategori → navn
    region: dict[str, str]                                   # landsdel → region
    landsdel: dict[str, str]                                 # kommunenøgle → landsdel
    pris8: dict[int, float]                                  # år → forbrugerprisindeks (årsgennemsnit)
    ej56: dict[str, dict[str, list[tuple[str, float]]]]      # kategori → område → [(kvartal, indeks)]
    hentet: str
    status: str
    kilder: dict[str, str]


def normaliser_kommune(navn: str) -> str:
    return (navn.strip().lower()
            .replace("æ", "ae").replace("ø", "o").replace("å", "a")
            .replace("-", "").replace(" ", "").replace(".", ""))


def _filer() -> list[str]:
    return [f.name for f in resources.files(__package__).iterdir() if f.name.endswith(".toml")]


def satsaar() -> list[int]:
    return list(_satsaar())


@lru_cache(maxsize=None)
def _satsaar() -> tuple[int, ...]:
    return tuple(sorted(int(n.removesuffix(".toml")) for n in _filer() if n.removesuffix(".toml").isdigit()))


def _laes(navn: str) -> dict:
    return tomllib.loads(resources.files(__package__).joinpath(navn).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _poster(aar: int) -> dict[str, Registerpost]:
    if aar not in _satsaar():
        raise UgyldigtInput("satsaar", f"Satsår {aar} findes ikke i regelregistret (findes: {satsaar()})")
    data = _laes(f"{aar}.toml")
    poster: dict[str, Registerpost] = {}
    for p in data["post"]:
        post = Registerpost(
            id=p["id"], vaerdi=p["vaerdi"], enhed=p["enhed"], kilde=p["kilde"],
            status=p["status"], reguleres=bool(p.get("reguleres", False)),
        )
        if post.status not in STATUSSER:
            raise ValueError(f"{post.id}: ukendt status {post.status}")
        if post.enhed not in ENHEDER:
            raise ValueError(f"{post.id}: ukendt enhed {post.enhed}")
        if post.id in poster:
            raise ValueError(f"{post.id}: dubleret id")
        poster[post.id] = post
    return poster


@lru_cache(maxsize=None)
def ung_poster() -> dict[str, Registerpost]:
    """Ungs forventninger og modelparametre (feature U08, `ung.toml`): ikke lov, derfor uden for satsregistret."""
    poster: dict[str, Registerpost] = {}
    for p in _laes("ung.toml")["post"]:
        post = Registerpost(id=p["id"], vaerdi=p["vaerdi"], enhed=p["enhed"], kilde=p["kilde"], status=p["status"],
                            reguleres=False)
        if post.status not in STATUSSER or post.enhed not in ENHEDER or post.id in poster:
            raise ValueError(f"{post.id}: ugyldig post i ung.toml")
        poster[post.id] = post
    return poster


@lru_cache(maxsize=None)
def ung_fag() -> dict:
    """Ungs fagkatalog (feature U01, `ung_fag.toml`): fag med DISCO- og LONS11-kode, niveau og uddannelseslængde."""
    return _laes("ung_fag.toml")


@lru_cache(maxsize=None)
def ung_loen() -> dict:
    """Det fastfrosne udtræk fra lønstatistikken (feature U01, `ung_loen.toml`, scripts/hent_loen.py)."""
    return _laes("ung_loen.toml")


@lru_cache(maxsize=None)
def boligstrategier() -> tuple[dict, ...]:
    """Boligstrategierne og deres søgetrin (feature 014i, `boligstrategier.toml`)."""
    return tuple(_laes("boligstrategier.toml")["strategi"])


@lru_cache(maxsize=None)
def forenklinger() -> tuple[Forenkling, ...]:
    return tuple(Forenkling(**p) for p in _laes("forenklinger.toml")["forenkling"])


@lru_cache(maxsize=None)
def post_med_aar(aar: int, id: str) -> tuple[int, Registerpost]:
    """Posten og det satsår, den kommer fra (044). Et satsår behøver ikke at have alle poster: mangler
    en post (fx fordi satsen ikke er offentliggjort endnu), arves den fra det nyeste tidligere satsår."""
    _poster(aar)  # validerer satsåret
    for a in sorted((a for a in _satsaar() if a <= aar), reverse=True):
        if id in _poster(a):
            return a, _poster(a)[id]
    raise KeyError(f"Registerpost '{id}' findes ikke for satsår {aar}")


def post(aar: int, id: str) -> Registerpost:
    return post_med_aar(aar, id)[1]


def egne_poster(aar: int) -> list[Registerpost]:
    """Kun de poster, der står i satsårets egen fil."""
    return list(_poster(aar).values())


def poster_med_aar(aar: int) -> list[tuple[int, Registerpost]]:
    """Alle poster, der gælder for satsåret, med det år, de kommer fra (arvede poster med)."""
    ids = dict.fromkeys(i for a in satsaar() if a <= aar for i in _poster(a))
    return [post_med_aar(aar, i) for i in ids]


def poster(aar: int) -> list[Registerpost]:
    """Alle poster, der gælder for satsåret, også dem, der er arvet fra et tidligere satsår."""
    return [p for _, p in poster_med_aar(aar)]


@lru_cache(maxsize=None)
def kommuneregister(aar: int) -> Kommuneregister:
    _poster(aar)  # validerer satsåret
    data = _laes(f"kommuner_{aar}.toml")
    return Kommuneregister(
        satser=dict(data["satser"]), kirkeskat=dict(data["kirkeskat"]), navne=dict(data["navne"]), aliaser=dict(data.get("aliaser", {})),
        kilde=data["kilde"], status=data["status"], grundskyld=dict(data["grundskyld"]),
    )


@lru_cache(maxsize=None)
def boligpriser() -> Boligpriser:
    data = _laes("boligpriser.toml")
    return Boligpriser(
        omraader=dict(data["omraader"]), kategorier=dict(data["kategorier"]), region=dict(data["region"]),
        landsdel=dict(data["landsdel"]), pris8={int(a): float(v) for a, v in data["pris8"]},
        ej56={kat: {omr: [(t, float(v)) for t, v in serie] for omr, serie in pr.items()}
              for kat, pr in data["ej56"].items()},
        hentet=data["hentet"], status=data["status"],
        kilder={"ej56": data["kilde_ej56"], "pris8": data["kilde_pris8"], "geografi": data["kilde_geografi"]},
    )


@dataclass(frozen=True)
class BoligpriserSE:
    """Boligpriser i Sverige fra SCB (feature 014g, research-014g R307, `boligpriser_se.toml`)."""
    laen: dict[str, str]                                     # länkode → navn ("00" = Riket)
    fritid_regioner: dict[str, str]                          # fritidshusregion → navn
    fritid_region: dict[str, str]                            # län → fritidshusregion, hvor den er hele län
    kpi: dict[int, float]                                    # år → KPI (årsgennemsnit, 1980 = 100)
    serier: dict[str, dict[str, list[tuple[int, float]]]]    # "smaahus"/"fritid" → område → [(år, indeks)]
    hentet: str
    status: str
    kilder: dict[str, str]

    def navn(self, kategori: str, omraade: str) -> str:
        return (self.laen if kategori == "smaahus" else self.fritid_regioner)[omraade]


@lru_cache(maxsize=None)
def boligpriser_se() -> BoligpriserSE:
    data = _laes("boligpriser_se.toml")
    return BoligpriserSE(
        laen=dict(data["laen"]), fritid_regioner=dict(data["fritid_regioner"]),
        fritid_region=dict(data["fritid_region"]), kpi={int(a): float(v) for a, v in data["kpi"]},
        serier={k: {omr: [(int(a), float(v)) for a, v in serie] for omr, serie in data[k].items()}
                for k in ("smaahus", "fritid")},
        hentet=data["hentet"], status=data["status"],
        kilder={"smaahus": data["kilde_smaahus"], "fritid": data["kilde_fritid"], "kpi": data["kilde_kpi"]},
    )


@dataclass(frozen=True)
class Valutakurser:
    """Nationalbankens officielle kurser i kroner pr. enhed (feature 014g, FR-012)."""
    kurser: dict[str, float]
    dato: str
    hentet: str
    status: str
    kilde: str


@lru_cache(maxsize=None)
def valutakurser() -> Valutakurser:
    data = _laes("valuta.toml")
    return Valutakurser(kurser={v: float(k) / 100 for v, k in data["pr_100"].items()}, dato=data["dato"],
                        hentet=data["hentet"], status=data["status"], kilde=data["kilde"])


def kommuner(aar: int) -> dict[str, float]:
    reg = kommuneregister(aar)
    return {**reg.satser, **{alias: reg.satser[maal] for alias, maal in reg.aliaser.items()}}


def kommunenavne(aar: int) -> dict[str, str]:
    """Kanonisk kommunenøgle → officielt navn (til visning)."""
    return dict(kommuneregister(aar).navne)


def kommune_noegle(aar: int, navn: str) -> str | None:
    """Kanonisk kommunenøgle (aliaser opløst) eller None, hvis kommunen er ukendt."""
    reg = kommuneregister(aar)
    n = normaliser_kommune(navn)
    n = reg.aliaser.get(n, n)
    return n if n in reg.satser else None
