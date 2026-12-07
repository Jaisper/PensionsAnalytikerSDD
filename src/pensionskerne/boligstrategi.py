"""Boligstrategier (feature 014i, research-014i R801–R804).

Boliglånet bliver endnu et sæt greb ved siden af pensionsplanen. Strategierne og deres søgetrin står i
`register/boligstrategier.toml` (FR-002). De regnes med borgerens nuværende pensionsplan: én fuld beregning pr.
kandidat (beslutning 2). Den valgte strategi lægges ind i planen, og så finder "Find bedste plan" (007)
pensionsplanen igen.

**Mål** som optimeringen: det faste beløb efter skat og boligudgifter (`maal_niveau`, FR-004). 007's to værn
for bufferen gælder (SC-004): en strategi må ikke give en dybere negativ buffer eller flere år med negativ buffer.
Værnene for rå udbetaling gælder ikke: penge fra et lån kommer gennem opsparingen og er ikke en udbetaling. En kandidat,
kernen afviser (fx gælden over belåningsgrænsen), tæller ikke med. Er ingen kandidat mulig, vises kernens årsag.

**Robust** (FR-006): gælden i boligen holder sig under grænsen i 014e's lave prisforløb, i alle år, boligen
ejes. Grænsen er 80 % eller 60 % for nedsparingslån.

Kun helårsboligen i Danmark med realkreditlån (spec'ens forslag). Ingen tilfældighed: samme input giver samme svar.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from . import register
from .fremskrivning import beregn
from .model import Aarsresultat, Antagelser, Bolig, Fremskrivning, Laan, Pensionsprofil, UgyldigtInput
from .optimering import BUFFER_NUL_KR, BUFFER_TOLERANCE_MAANEDER, _Reference, _buffer_real, _reference_for, fast_niveau, maal_niveau
from .register.opslag import Regelopslag

REALKREDIT = ("fast", "variabel")
ALDER_FRIVAERDI = 85  # spec'ens visning: friværdi og restgæld ved 85 år


@dataclass(frozen=True)
class Strategiresultat:
    id: str
    navn: str
    mulig: bool
    aarsag: str | None = None          # hvorfor strategien ikke er mulig
    maaned: float | None = None        # målet (kr./md., dagens kroner)
    forskel: int | None = None         # afrundet forskel til "behold" (kr./md.)
    stoerste_ydelse: float | None = None   # største årlige ydelse i pensionsårene (dagens kroner)
    frivaerdi_85: float | None = None      # dagens kroner; None = boligen er solgt
    restgaeld_85: float | None = None
    robust: bool | None = None
    ikke_robust_aar: int | None = None     # første år, gælden er over grænsen i det lave forløb
    profil: Pensionsprofil | None = None   # profilen med strategien (til "Anvend")
    kandidater: int = 0


@dataclass(frozen=True)
class Boligstrategier:
    bolig_id: str | None
    strategier: tuple[Strategiresultat, ...]
    bedste: str | None
    evalueret: int


def _helaarsbolig(profil: Pensionsprofil) -> Bolig | None:
    return next((b for b in profil.boliger if b.anvendelse == "helaar" and b.land == "DK" and b.type not in ("leje", "andel")
                 and any(l.type in REALKREDIT and l.optaget_aar is None and l.restgaeld > 0 for l in b.laan)), None)


def _med_bolig(profil: Pensionsprofil, bolig: Bolig, **kw) -> Pensionsprofil:
    return replace(profil, boliger=tuple(replace(b, **kw) if b.id == bolig.id else b for b in profil.boliger))


def _afdragsfri(profil: Pensionsprofil, bolig: Bolig, trin: dict, pensionsaar: int, i_aar: int, o: Regelopslag):
    fri_maks = int(o.v("bolig.realkredit.afdragsfri_maks_aar"))
    if bolig.salgsaar is not None and bolig.salgsaar < pensionsaar:
        return [], "Du sælger boligen, før du går på pension"
    kandidater = []
    for loebetid in trin["loebetid_aar"]:
        laan, nogen = [], False
        for l in bolig.laan:
            rest = l.restloebetid_aar - (pensionsaar - i_aar)
            if l.type in REALKREDIT and l.optaget_aar is None and l.restgaeld > 0 and rest > 0:
                n = loebetid or rest
                laan.append(replace(l, omlaegning_aar=pensionsaar, omlaegning_loebetid_aar=n,
                                    omlaegning_afdragsfri_aar=min(fri_maks, n)))
                nogen = True
            else:
                laan.append(l)
        if nogen:
            kandidater.append(_med_bolig(profil, bolig, laan=tuple(laan)))
    return kandidater, "Lånet er betalt, før du går på pension"


def _nedsparing(profil: Pensionsprofil, bolig: Bolig, trin: dict, pensionsaar: int):
    reference = max((l for l in bolig.laan if l.type in REALKREDIT), key=lambda l: (l.restgaeld, l.id))
    ids = {l.id for l in bolig.laan}
    nid = next(f"nedsparing{n or ''}" for n in range(len(ids) + 1) if f"nedsparing{n or ''}" not in ids)
    kandidater = []
    for start in trin["start_efter_pension_aar"]:
        aar = pensionsaar + start
        if bolig.salgsaar is not None and aar > bolig.salgsaar:
            continue
        for antal in trin["antal_aar"]:
            for beloeb in trin["beloeb_aar"]:
                ny = Laan(id=nid, type="nedsparing", restgaeld=0.0, rente=reference.rente,
                          bidragssats=reference.bidragssats, restloebetid_aar=1, optaget_aar=aar,
                          udbetaling_aar=float(beloeb), udbetaling_antal_aar=antal, provenu_i_plan=True)
                kandidater.append(_med_bolig(profil, bolig, laan=(*bolig.laan, ny)))
    return kandidater, "Du sælger boligen, før udbetalingerne kan starte"


def _indfri(profil: Pensionsprofil, bolig: Bolig, trin: dict):
    bank = [a for a in profil.opsparing if a.type == "bank" and a.saldo > 0]
    if not bank:
        return [], "Du har ingen bankopsparing at betale af med"
    gaeld = sum(l.restgaeld for l in bolig.laan if l.optaget_aar is None and l.type != "nedsparing")
    muligt = min(sum(a.saldo for a in bank), gaeld)
    kandidater = []
    for andel in trin["andele"]:
        beloeb = andel * muligt
        # Gælden med den højeste rente og bidrag først; opsparingen i planen før den urørte (research-014i R803)
        rest, laan = beloeb, {}
        for l in sorted((l for l in bolig.laan if l.optaget_aar is None and l.type != "nedsparing"),
                        key=lambda l: (-(l.rente + l.bidragssats), l.id)):
            af = min(rest, l.restgaeld)
            laan[l.id], rest = l.restgaeld - af, rest - af
        rest, saldo = beloeb, {}
        for a in sorted(bank, key=lambda a: (not a.i_plan, a.id)):
            af = min(rest, a.saldo)
            saldo[a.id], rest = a.saldo - af, rest - af
        nye_laan = tuple(replace(l, restgaeld=laan[l.id]) if l.id in laan else l
                         for l in bolig.laan if laan.get(l.id, 1.0) > 0)
        p = _med_bolig(profil, bolig, laan=nye_laan)
        kandidater.append(replace(p, opsparing=tuple(replace(a, saldo=saldo[a.id]) if a.id in saldo else a
                                                     for a in profil.opsparing)))
    return kandidater, "Du har ingen bankopsparing at betale af med"


def _gennemfoerlig(res: Fremskrivning, ref: _Reference) -> float | None:
    """Målet, eller None hvis strategien giver en dybere negativ buffer eller flere år med negativ buffer (007's
    værn 4 og 5)."""
    buffer = _buffer_real(res)
    if min(buffer, default=0.0) < ref.laveste_buffer - BUFFER_TOLERANCE_MAANEDER * fast_niveau(res, ref.vindue):
        return None
    if sum(1 for b in buffer if b < -BUFFER_NUL_KR) > ref.buffer_hul_aar:
        return None
    return maal_niveau(res, ref.vindue)


def _boligens(aar: Aarsresultat, bolig_id: str):
    return next((b for b in aar.boliger if b.bolig_id == bolig_id), None)


def _robusthed(res: Fremskrivning, bolig: Bolig, o: Regelopslag, foedselsaar: int) -> tuple[bool, int | None]:
    """Gælden i boligen under grænsen i det lave prisforløb i alle år, boligen ejes: 80 %, og fra et nedsparingslåns
    første år 60 % (som kernens tjek i 014d, research-014d R602)."""
    fra = min((l.optaget_aar for l in bolig.laan if l.type == "nedsparing"), default=None)
    for a in res.aar:
        b = _boligens(a, bolig.id)
        if b is None:
            continue
        nedsparing = fra is not None and foedselsaar + a.alder >= fra
        graense = o.v("bolig.belaaning.nedsparing" if nedsparing else "bolig.belaaning.helaar")
        if b.restgaeld > graense * b.vaerdi_lav * b.ejerandel + 1:
            return False, foedselsaar + a.alder
    return True, None


def _tal(res: Fremskrivning, bolig_id: str, vindue: range) -> tuple[float, float | None, float | None]:
    ydelser = [b.ydelse * a.realfaktor for a in res.aar if a.alder in vindue and (b := _boligens(a, bolig_id))]
    ved = next((a for a in res.aar if a.alder == ALDER_FRIVAERDI), None)
    b85 = _boligens(ved, bolig_id) if ved else None
    if b85 is None:
        return max(ydelser, default=0.0), None, None
    return max(ydelser, default=0.0), b85.frivaerdi * ved.realfaktor, b85.restgaeld * ved.realfaktor


def sammenlign(profil: Pensionsprofil, antagelser: Antagelser, satsaar: int, beregningsdato: date) -> Boligstrategier:
    """Boligstrategierne for helårsboligen med borgerens nuværende pensionsplan (research-014i R804)."""
    bolig = _helaarsbolig(profil)
    if bolig is None:
        return Boligstrategier(None, (), None, 0)
    basis = beregn(profil, antagelser, satsaar, beregningsdato, med_spaend=False)
    ref = _reference_for(profil, antagelser, satsaar, beregningsdato, basis)
    i_aar = beregningsdato.year
    foedselsaar = profil.foedselsdato.year
    pensionsaar = max(i_aar, foedselsaar + ref.vindue.start)
    o = Regelopslag(satsaar, i_aar, 0.0)
    resultater, evalueret = [], 0
    for trin in register.boligstrategier():
        sid, greb = trin["id"], tuple(trin["greb"])
        if not greb:
            kandidater, aarsag = [profil], None
        elif greb == ("omlaegning",):
            kandidater, aarsag = _afdragsfri(profil, bolig, trin, pensionsaar, i_aar, o)
        elif greb == ("nedsparing",):
            kandidater, aarsag = _nedsparing(profil, bolig, trin, pensionsaar)
        elif greb == ("ekstraordinaert_afdrag",):
            kandidater, aarsag = _indfri(profil, bolig, trin)
        else:
            raise ValueError(f"Ukendt greb i boligstrategien {sid}: {greb}")
        # Den bedste robuste kandidat; er ingen robust, den bedste af resten (vist som "ikke robust", FR-006)
        bedste = None   # (robust, afrundet mål, mål, profil, resultat, første år over grænsen)
        for p in kandidater:
            evalueret += 1
            try:
                res = basis if p is profil else beregn(p, antagelser, satsaar, beregningsdato, med_spaend=False)
            except UgyldigtInput as e:
                aarsag = e.besked
                continue
            m = _gennemfoerlig(res, ref) if p is not profil else ref.maal
            if m is None:
                aarsag = "Strategien giver år, hvor pengene ikke rækker til din plan"
                continue
            robust, brudt = _robusthed(res, next(b for b in p.boliger if b.id == bolig.id), o, foedselsaar)
            if bedste is None or (robust, round(m)) > bedste[:2]:
                bedste = (robust, round(m), m, p, res, brudt)
        if bedste is None:
            resultater.append(Strategiresultat(sid, trin["navn"], False, aarsag, kandidater=len(kandidater)))
            continue
        robust, _, m, p, res, brudt = bedste
        ydelse, fri85, rest85 = _tal(res, bolig.id, ref.vindue)
        resultater.append(Strategiresultat(sid, trin["navn"], True, None, m, None, ydelse, fri85, rest85, robust, brudt,
                                           p, len(kandidater)))
    behold = next(r for r in resultater if r.id == "behold")
    resultater = [replace(r, forskel=round(r.maaned) - round(behold.maaned)) if r.mulig else r for r in resultater]
    kandidater = [r for r in resultater if r.mulig and r.robust]
    vinder = max(kandidater, key=lambda r: (round(r.maaned), r.id == "behold"), default=None)
    return Boligstrategier(bolig.id, tuple(resultater), vinder.id if vinder else None, evalueret)


__all__ = ["sammenlign", "Boligstrategier", "Strategiresultat"]
