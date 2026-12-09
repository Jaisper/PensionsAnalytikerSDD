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
ejes. Grænsen er 80 % eller 60 % for nedsparingslån. Og lånet er ikke "kan være svær at få" det år, det etableres.

**Lånbarhed** (FR-012, research-014i R805–R806): gældsfaktor og rådighedsbeløb med rentestress det år, et nyt lån
etableres. Vejledende, ikke en afgørelse: grænserne er Finanstilsynets praksis og vejledning, ikke lov. Over
gældsfaktorgrænsen er status "usikker" (en formue kan opveje); et negativt rådighedsbeløb med rentestress giver
"kan være svær at få". Nedsparingslån vurderes på sikkerheden, og pensionistlån kræver ingen kreditvurdering.

Kun helårsboligen i Danmark med realkreditlån (spec'ens forslag). Ingen tilfældighed: samme input giver samme svar.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from . import register
from .fremskrivning import beregn
from .model import Aarsresultat, Aktiv, Antagelser, Bolig, Fremskrivning, Laan, Pensionsprofil, UgyldigtInput
from .optimering import BUFFER_NUL_KR, BUFFER_TOLERANCE_MAANEDER, _Reference, _buffer_real, _reference_for, fast_niveau, maal_niveau
from .register.opslag import Regelopslag

REALKREDIT = ("fast", "variabel")
ALDER_FRIVAERDI = 85  # spec'ens visning: friværdi og restgæld ved 85 år


@dataclass(frozen=True)
class Laanbarhed:
    """Lånbarhedsindikatoren det år, strategiens lån etableres (FR-012). Vejledende.

    `status`: "laanbar", "usikker" (gældsfaktoren over grænsen), "svaer" (negativt rådighedsbeløb med rentestress),
    "sikkerhed" (nedsparingslån: vurderes på sikkerheden) eller "uden_kreditvurdering" (pensionistlån)."""
    aar: int
    status: str
    gaeldsfaktor: float | None = None
    graense: float | None = None
    raadighed: float | None = None      # kr. om året efter skat, boligskat og den stressede ydelse (nominelt)
    raadighed_real: float | None = None # det samme i dagens kroner
    stressrente: float | None = None
    pensionist: bool = False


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
    laanbarhed: Laanbarhed | None = None   # None: strategien giver intet nyt lån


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
    aar = pensionsaar + trin.get("fra_pension_aar", 0)   # foer_stop: året før du stopper (R807)
    if aar < pensionsaar and profil.loen is None:
        return [], "Du har ingen løn, så der er intet år, før du stopper"
    if aar < i_aar:
        return [], "Du er allerede stoppet med at arbejde"
    if bolig.salgsaar is not None and bolig.salgsaar < aar:
        return [], "Du sælger boligen, før lånet kan lægges om"
    kandidater = []
    for loebetid in trin["loebetid_aar"]:
        laan, nogen = [], False
        for l in bolig.laan:
            rest = l.restloebetid_aar - (aar - i_aar)
            if l.type in REALKREDIT and l.optaget_aar is None and l.restgaeld > 0 and rest > 0:
                n = loebetid or rest
                laan.append(replace(l, omlaegning_aar=aar, omlaegning_loebetid_aar=n,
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
        nye_laan = tuple(replace(l, restgaeld=laan[l.id]) if l.id in laan else l
                         for l in bolig.laan if laan.get(l.id, 1.0) > 0)
        kandidater.append(_fra_banken(_med_bolig(profil, bolig, laan=nye_laan), bank, beloeb))
    return kandidater, "Du har ingen bankopsparing at betale af med"


def _fra_banken(profil: Pensionsprofil, bank: list[Aktiv], beloeb: float) -> Pensionsprofil:
    """Beløbet hæves i bankopsparingen: opsparingen i planen før den urørte (research-014i R803)."""
    rest, saldo = beloeb, {}
    for a in sorted(bank, key=lambda a: (not a.i_plan, a.id)):
        af = min(rest, a.saldo)
        saldo[a.id], rest = a.saldo - af, rest - af
    return replace(profil, opsparing=tuple(replace(a, saldo=saldo[a.id]) if a.id in saldo else a
                                           for a in profil.opsparing))


def _pensionistlaan(profil: Pensionsprofil, bolig: Bolig):
    """Pensionistlån til grundskylden fra folkepensionsalderen (014k, FR-014). Kun én ejendom."""
    if bolig.pensionistlaan:
        return [], "Du har allerede valgt pensionistlån"
    if any(b.pensionistlaan for b in profil.boliger):
        return [], "Du har pensionistlån til en anden bolig, og det kan kun gives til én"
    return [_med_bolig(profil, bolig, pensionistlaan=True)], None


def _betal_boligskat(profil: Pensionsprofil, bolig: Bolig, trin: dict, i_aar: int):
    """Fravælg indefrysning fra i år og/eller indfri boligskattegælden med bankopsparingen (FR-014, R808). Den dyreste
    gæld først: indefrysningslån (rentes rente), pensionistlån, de gamle rentefri lån."""
    dele = [("indefrosset_gaeld", bolig.indefrosset_gaeld or 0.0), ("pensionistlaan_gaeld", bolig.pensionistlaan_gaeld or 0.0),
            ("indefrosset_gaeld_gammel", bolig.indefrosset_gaeld_gammel or 0.0)]
    gaeld = sum(v for _, v in dele)
    fryser = bool(bolig.indefrysning_aar) and (bolig.indefrysning_stop_aar is None or bolig.indefrysning_stop_aar > i_aar)
    bank = [a for a in profil.opsparing if a.type == "bank" and a.saldo > 0]
    muligt = min(sum(a.saldo for a in bank), gaeld)
    if not fryser and not muligt:
        return [], ("Du har ingen boligskattegæld og indefryser ikke" if not gaeld
                    else "Du har ingen bankopsparing at betale af med")
    kandidater = []
    for stop in trin["stop"]:
        if stop and not fryser:
            continue
        for andel in trin["andele"]:
            if (andel and not muligt) or not (stop or andel):
                continue
            rest, kw = andel * muligt, {}
            for navn, v in dele:
                af = min(rest, v)
                if af:
                    kw[navn], rest = v - af, rest - af
            if stop:
                kw["indefrysning_stop_aar"] = i_aar
            kandidater.append(_fra_banken(_med_bolig(profil, bolig, **kw), bank, andel * muligt))
    return kandidater, None


def _prioritet(profil: Pensionsprofil, bolig: Bolig, i_aar: int):
    """Omlægning til et prioritetslån med borgerens tilbud i år (FR-013, R807): realkredit- og banklånene indfries, og
    det nye lån er et banklån (tolv terminer, intet bidrag) på restgælden plus gebyrerne."""
    t = bolig.prioritetstilbud
    gamle = {l.id for l in bolig.laan if l.optaget_aar is None and l.type != "nedsparing" and l.restgaeld > 0}
    beloeb = sum(l.restgaeld for l in bolig.laan if l.id in gamle) + t.gebyr
    ids = {l.id for l in bolig.laan} - gamle
    nid = next(f"prioritet{n or ''}" for n in range(len(ids) + 1) if f"prioritet{n or ''}" not in ids)
    ny = Laan(id=nid, type="bank", restgaeld=beloeb, rente=t.rente, bidragssats=0.0, restloebetid_aar=t.loebetid_aar,
              afdragsfri_til_aar=i_aar + t.afdragsfri_aar - 1 if t.afdragsfri_aar else None)
    return [_med_bolig(profil, bolig, laan=(*(l for l in bolig.laan if l.id not in gamle), ny))], None


def laanbarhed(res: Fremskrivning, aar: int, rente: float, o: Regelopslag) -> Laanbarhed:
    """Gældsfaktor og rådighedsbeløb med rentestress i kalenderåret `aar` (FR-012, research-014i R805–R806).

    Gældsfaktor = restgælden på dine boliglån (din andel, ikke boligskattegæld) / årets bruttoindkomst. Grænsen er
    registrets for pensionister (ingen løn i året) eller andre. Rådighedsbeløbet er årets indkomst efter skat minus
    boligskat, husleje og boligafgift og minus ydelsen på al boliggælden som et fastforrentet lån med afdrag over
    registrets løbetid til renten `rente` + tillægget, dog mindst minimum. Før leveomkostninger."""
    a = next((x for x in res.aar if x.kalenderaar >= aar), res.aar[-1])   # tabellen kan begynde senere end i år
    brutto = sum(k.brutto for k in a.kilder)
    gaeld = sum(b.restgaeld for b in a.boliger)
    pensionist = not any(k.type == "loen" and k.brutto > 0 for k in a.kilder)
    graense = o.v("bolig.laanbarhed.gaeldsfaktor_pensionist" if pensionist else "bolig.laanbarhed.gaeldsfaktor_oevrige")
    stress = max(rente + o.v("bolig.laanbarhed.rentestress_tillaeg"), o.v("bolig.laanbarhed.rentestress_min"))
    n = int(o.v("bolig.laanbarhed.stress_loebetid_aar"))
    ydelse = gaeld * stress / (1 - (1 + stress) ** -n)
    raadighed = a.netto_i_alt - sum(b.betalt + b.husleje + b.boligafgift for b in a.boliger) - ydelse
    gf = gaeld / brutto if brutto > 0 else (0.0 if not gaeld else float("inf"))
    status = "svaer" if raadighed < 0 else "usikker" if gf > graense else "laanbar"
    return Laanbarhed(aar, status, gf, graense, raadighed, raadighed * a.realfaktor, stress, pensionist)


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


def _strategiens_laanbarhed(greb: tuple, p: Pensionsprofil, bolig: Bolig, res: Fremskrivning, rente: float,
                            o: Regelopslag) -> Laanbarhed | None:
    """Indikatoren det år, strategiens nye lån etableres; None uden nyt lån (behold, indfri, betal boligskatten)."""
    if greb == ("pensionistlaan",):
        return Laanbarhed(res.aar[0].kalenderaar, "uden_kreditvurdering")
    if greb == ("nedsparing",):
        aar = min(l.optaget_aar for l in bolig.laan if l.type == "nedsparing")
        return Laanbarhed(aar, "sikkerhed")
    if greb == ("omlaegning",):
        aar = min(l.omlaegning_aar for l in bolig.laan if l.omlaegning_aar is not None)
        return laanbarhed(res, aar, rente, o)
    if greb == ("prioritetslaan",):
        return laanbarhed(res, res.aar[0].kalenderaar, bolig.prioritetstilbud.rente, o)
    return None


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
    rente = max((l for l in bolig.laan if l.type in REALKREDIT), key=lambda l: (l.restgaeld, l.id)).rente
    resultater, evalueret = [], 0
    for trin in register.boligstrategier():
        sid, greb = trin["id"], tuple(trin["greb"])
        if greb == ("prioritetslaan",) and bolig.prioritetstilbud is None:
            continue   # vises kun med et tilbud (FR-013)
        if not greb:
            kandidater, aarsag = [profil], None
        elif greb == ("omlaegning",):
            kandidater, aarsag = _afdragsfri(profil, bolig, trin, pensionsaar, i_aar, o)
        elif greb == ("nedsparing",):
            kandidater, aarsag = _nedsparing(profil, bolig, trin, pensionsaar)
        elif greb == ("ekstraordinaert_afdrag",):
            kandidater, aarsag = _indfri(profil, bolig, trin)
        elif greb == ("pensionistlaan",):
            kandidater, aarsag = _pensionistlaan(profil, bolig)
        elif greb == ("betal_boligskat",):
            kandidater, aarsag = _betal_boligskat(profil, bolig, trin, i_aar)
        elif greb == ("prioritetslaan",):
            kandidater, aarsag = _prioritet(profil, bolig, i_aar)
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
            ny = next(b for b in p.boliger if b.id == bolig.id)
            robust, brudt = _robusthed(res, ny, o, foedselsaar)
            lb = _strategiens_laanbarhed(greb, p, ny, res, rente, o)
            robust = robust and (lb is None or lb.status != "svaer")
            if bedste is None or (robust, round(m)) > bedste[:2]:
                bedste = (robust, round(m), m, p, res, brudt, lb)
        if bedste is None:
            resultater.append(Strategiresultat(sid, trin["navn"], False, aarsag, kandidater=len(kandidater)))
            continue
        robust, _, m, p, res, brudt, lb = bedste
        ydelse, fri85, rest85 = _tal(res, bolig.id, ref.vindue)
        resultater.append(Strategiresultat(sid, trin["navn"], True, None, m, None, ydelse, fri85, rest85, robust, brudt,
                                           p, len(kandidater), lb))
    behold = next(r for r in resultater if r.id == "behold")
    resultater = [replace(r, forskel=round(r.maaned) - round(behold.maaned)) if r.mulig else r for r in resultater]
    kandidater = [r for r in resultater if r.mulig and r.robust]
    vinder = max(kandidater, key=lambda r: (round(r.maaned), r.id == "behold"), default=None)
    return Boligstrategier(bolig.id, tuple(resultater), vinder.id if vinder else None, evalueret)


__all__ = ["sammenlign", "laanbarhed", "Boligstrategier", "Laanbarhed", "Strategiresultat"]
