"""Find bedste plan (feature 007) — portering af legacy/sekventering.py til den nye kerne.

Optimeringen er en søgning over kernens egne beregninger (Princip I): hver kandidat er et
fuldt kald af `beregn` med skat, modregning i pensionstillæg og ældrecheck. Der er ingen
tilfældighed — samme input giver altid samme forslag.

**Mål** (som legacy): det faste månedsbeløb efter skat i dagens kroner, som borgeren kan leve
af HELE perioden — det laveste jævne beløb fra udgangspunktets første udbetaling (år uden
udbetaling tæller som 0). Ikke den samlede nutidsværdi, der belønner skæve, bagtunge forløb, og
heller ikke hovedtallet alene: det er niveauet efter det sidste engangsbeløb og ville belønne
at skubbe engangsbeløb sent, så de første år bliver lavere (opdaget i T003). Ved uafgjort vinder
det fladeste forløb (mindst spring op), ikke det højeste senere niveau (valgt 2026-10-28).

**Værn** i forhold til borgerens nuværende plan (legacy's fire tjek plus gulvet, tilpasset
kernens jævne model, hvor tidlige år kan "låne" af senere udbetalinger via en negativ buffer).
Alle regnes på årene fra udgangspunktets første udbetaling, i dagens kroner. "Rå" udbetaling er
den løbende nettoudbetaling uden udjævning; direkte engangsbeløb (ikke buffer) flyttes ikke og
er ens i alle kandidater, så de holdes ude af sammenligningen.

1. GULV: det faste beløb må ikke være under GULV_ANDEL af udgangspunktets.
2. DYBDE: laveste rå udbetaling må ikke være under DYBDE_TOLERANCE af udgangspunktets laveste.
3. VARIGHED: antallet af år med rå udbetaling under HARDSHIP_ANDEL af udgangspunktets faste
   beløb må ikke overstige udgangspunktets antal. (Indtil 2026-10-28 af kandidatens eget faste
   beløb: så gjorde et højere fast beløb fra bufferen flere år "lave", og planer, der skubbede
   engangsbeløb sent, vandt.)
4. BUFFERDÆKNING: den dybeste negative buffer må højst være én måneds fast beløb dybere end
   udgangspunktets.
5. BUFFER-VARIGHED: antallet af år med negativ buffer må ikke overstige udgangspunktets.

Konstanterne er modelvalg fra legacy (se dens docstring for hvorfor hvert værn er nødvendigt),
ikke lovsatser — derfor står de her og ikke i registret.

**Søgerum**: startalder pr. ordning (fra pensionsalderen, dog tidligst den lovlige alder, til
folkepensionsalderen plus den maksimale opsættelse; feature 007b), ratepensionens varighed, folkepensionens opsættelse og — for
kapitalpension (feature 009) — udbetalingsformen: engangsbeløb, portioner over 2–20 år (PBL
§ 26) eller omlægning til ratepension (10–30 år) eller livrente (PBL § 41; ikke når afgiften er
betalt). Alle grænser fra registret og kernens regler (Princip II); kombinationer, kernen
afviser (fx portioner ud over fristen), tæller som ikke gennemførlige. Engangsbeløb, der ikke
er buffer, er faste.

**Søgning**: udtømmende, hvis søgerummet er lille nok; ellers multi-start grådig
koordinatsøgning fra udgangspunktet og fra kvantilerne 0, ¼, ½, ¾ og 1 af hver dimension.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import date
from itertools import product
from typing import Callable

from .fremskrivning import beregn
from .opdeling import udfold, valider_opdeling
from .model import ENGANGSTYPER, Antagelser, Delordning, Fremskrivning, Pensionsprofil, UgyldigtInput, stopalder
from .opdeling import OPDELING_FORSLAG_FRA_KR
from .register.opslag import Regelopslag
from .regler.folkepension import folkepensionsalder
from .regler.udbetalingsalder import tidligste_udbetalingsalder

MAANEDER = 12
MAKS_EVALUERINGER = 1500
KOORDINAT_RUNDER = 3
STARTKVANTILER = (0.0, 0.25, 0.5, 0.75, 1.0)
FORM_AAR_GITTER = (2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30)  # antal år for portioner og omlagt ratepension

GULV_ANDEL = 0.70
DYBDE_TOLERANCE = 0.97
HARDSHIP_ANDEL = 0.85
BUFFER_TOLERANCE_MAANEDER = 1.0
# Bufferen går op i nul i sidste år; om det bliver -1e-9 eller +1e-9 afhænger af platformens
# regnefejl (CPython 3.11/3.12 og WebAssembly). Under 1 kr. tæller derfor som nul.
BUFFER_NUL_KR = 1.0



@dataclass(frozen=True)
class Plan:
    starter: dict[str, int]      # ordnings-id → startalder (kun ordninger i søgerummet)
    varighed: dict[str, int]     # ratepension-id → udbetalingsår
    opsaettelse: int             # folkepensionens opsættelse i år
    form: dict[str, tuple[str, int | None]] = field(default_factory=dict)  # kapitalpension → (udbetalingsform, år)
    # 042 US3: en foreslået opdeling (ordnings-id → andele); forløbenes start og varighed står under `<id>#n`.
    opdeling: dict[str, tuple[float, ...]] = field(default_factory=dict)

    def noegle(self) -> tuple:
        return (tuple(sorted(self.starter.items())), tuple(sorted(self.varighed.items())), self.opsaettelse,
                tuple(sorted(self.form.items())))


@dataclass(frozen=True)
class Optimering:
    udgangspunkt: Plan
    udgangspunkt_maaned: float   # fast beløb hele perioden (kr./md., dagens kroner); med boliger efter boligskat (014a)
    bedste: Plan | None          # None = ingen bedre gennemførlig plan fundet
    bedste_maaned: float | None
    evalueret: int
    mulige: int
    udtoemmende: bool


# ── Mål ─────────────────────────────────────────────────────────────────────────────────────────

def _jaevn_real(res: Fremskrivning) -> list[float | None]:
    """Det jævne niveau pr. år i dagens kroner i forhold til forbrugsprofilen (033): beløbet delt med
    årets vægt, altså beløbet ved 100 %. Uden profil er vægten 1. År på 0 % har intet niveau (None, 033b)."""
    return [j.jaevn / j.vaegt * a.realfaktor if j.vaegt > 0 else None for j, a in zip(res.jaevn.aar, res.aar)]


def fast_niveau(res: Fremskrivning, vindue: range) -> float:
    """Det faste beløb hele perioden (kr./md., dagens kroner): det laveste jævne beløb i vinduet, i
    forhold til forbrugsprofilen (033) — beløbet ved 100 %. År på 0 % tæller ikke med (033b)."""
    return min(_niveauer(res, vindue, False), default=0.0) / MAANEDER


def maal_niveau(res: Fremskrivning, vindue: range) -> float:
    """Optimeringens mål (kr./md., dagens kroner): som det faste beløb, men med boliger (014a) beløbet tilbage
    efter årets betalte boligskatter, så pensionistnedslagets aftrapning (ESL § 26) tæller med. Uden boliger er
    det det faste beløb. Værnene bruger stadig det faste beløb."""
    return min(_niveauer(res, vindue, True), default=0.0) / MAANEDER


def _niveauer(res: Fremskrivning, vindue: range, efter_bolig: bool) -> list[float]:
    if res.jaevn:
        pr_alder = dict(zip((a.alder for a in res.aar), _jaevn_real(res)))
        vaegt = [j.vaegt for j in res.jaevn.aar]
    else:
        pr_alder = {a.alder: a.netto_real for a in res.aar}
        vaegt = [1.0] * len(res.aar)
    if efter_bolig:
        for a, w in zip(res.aar, vaegt):
            if a.boliger and w > 0 and pr_alder.get(a.alder) is not None:
                pr_alder[a.alder] -= a.boligudgift * a.realfaktor / w  # 014b: boligskat og ydelse
    return [x for x in (pr_alder.get(alder, 0.0) for alder in vindue) if x is not None]


def vindue(res: Fremskrivning) -> range:
    """Aldrene fra udjævningens første år (første udbetaling, eller stopalderen med løn, 017) til
    planens slutning (040b; ellers tabellens)."""
    return range(res.jaevn_fra_alder or res.aar[0].alder, (res.jaevn_til_alder or res.aar[-1].alder) + 1)


def slutniveau(res: Fremskrivning) -> float:
    """Det jævne niveau efter det sidste spring (kr./md., dagens kroner) — visningens "senere"
    niveau; uden jævn udbetaling det første hele folkepensionsår."""
    if res.jaevn:
        v = vindue(res)  # arbejdsår (017) og årene efter planen (040b) tæller ikke med
        real = [x for x, a in zip(_jaevn_real(res), res.aar) if a.alder in v and x is not None]
        if not real:
            return 0.0
        ref = max([0] + [i for i in range(1, len(real)) if real[i] > real[i - 1] + MAANEDER])
        return real[ref] / MAANEDER
    foerste_hele = next((a for a in res.aar if a.alder > res.folkepensionsalder), res.aar[-1])
    return foerste_hele.netto_real / MAANEDER


def spring(res: Fremskrivning, vindue: range) -> float:
    """Forskellen mellem det højeste og det laveste jævne beløb i vinduet (kr./md., dagens kroner).
    Bruges kun ved uafgjort: det flade forløb vinder over det med mest senere (valgt 2026-10-28)."""
    if not res.jaevn:
        return 0.0
    real = [x for x, a in zip(_jaevn_real(res), res.aar) if a.alder in vindue and x is not None]
    return (max(real) - min(real)) / MAANEDER if real else 0.0


def pensionsalder(profil: Pensionsprofil, fp_alder: int) -> int:
    """Alderen, borgeren går på pension (007b, 030): den valgte stopalder, ellers den første udbetaling,
    der bruges i det faste beløb (højst folkepensionsalderen). Den bedste plan starter ingen ordning
    før, og målet regnes fra den."""
    return stopalder(profil, fp_alder)


def maalvindue(res: Fremskrivning, profil: Pensionsprofil) -> range:
    """Aldrene, målet regnes over (007b): fra pensionsalderen, hvis den er senere end vinduet."""
    v = vindue(res)
    return range(max(v.start, pensionsalder(profil, res.folkepensionsalder)), v.stop)


# ── Plan ↔ profil ───────────────────────────────────────────────────────────────────────────────

def _i_soegerum(o) -> bool:
    # En opdelt ratepension (042) søges som sine udfoldede forløb (`optimer`); selve opdelingen flyttes ikke.
    return not (o.type in ENGANGSTYPER and not o.i_buffer) and not o.opdeling


def _udgangspunkt(profil: Pensionsprofil, antagelser: Antagelser, satsaar: int | None = None) -> Plan:
    from . import register

    o = Regelopslag(satsaar or max(register.satsaar()), satsaar or max(register.satsaar()), 0.0)
    min_aar = int(o.v("ordning.ratepension.min_aar"))
    return Plan(
        starter={x.id: x.udbetaling_start_alder for x in profil.ordninger if _i_soegerum(x)},
        varighed={x.id: x.udbetaling_aar or min_aar for x in profil.ordninger if x.type == "ratepension" and _i_soegerum(x)},
        opsaettelse=antagelser.folkepension_opsaettelse_aar,
        form={x.id: _form(x) for x in profil.ordninger if x.type == "kapitalpension" and _i_soegerum(x)},
    )


def _form(o) -> tuple[str, int | None]:
    return o.udbetalingsform, (o.udbetaling_aar if o.udbetalingsform in ("portioner", "ratepension") else None)


def anvend(profil: Pensionsprofil, antagelser: Antagelser, plan: Plan) -> tuple[Pensionsprofil, Antagelser]:
    def ny(o):
        o = replace(o, udbetaling_start_alder=plan.starter.get(o.id, o.udbetaling_start_alder),
                    udbetaling_aar=plan.varighed.get(o.id, o.udbetaling_aar))
        if o.id in plan.form:
            form, aar = plan.form[o.id]
            o = replace(o, udbetalingsform=form, udbetaling_aar=aar)
        return o

    ordninger = tuple(ny(o) for o in profil.ordninger)
    return replace(profil, ordninger=ordninger), replace(antagelser, folkepension_opsaettelse_aar=plan.opsaettelse)


# ── Søgerum ─────────────────────────────────────────────────────────────────────────────────────

def soegerum(profil: Pensionsprofil, antagelser: Antagelser, satsaar: int,
             beregningsdato: date | None = None) -> tuple[Plan, list[list[tuple]]]:
    """(udgangspunkt, dimensioner) — én dimension pr. beslutning: ("start", id, alder),
    ("varighed", id, år), ("form", id, (udbetalingsform, år)) eller ("opsaet", None, år).
    Ingen ordning starter før pensionsalderen (007b); en ordning, der allerede udbetaler, flyttes ikke."""
    o = Regelopslag(satsaar, satsaar, 0.0)
    fp_alder = folkepensionsalder(profil.foedselsdato, o)
    pension = pensionsalder(profil, fp_alder)
    alder_nu = beregningsdato.year - profil.foedselsdato.year if beregningsdato else None
    opsat_maks = int(o.v("opsat.maks_aar"))
    min_aar, maks_aar = int(o.v("ordning.ratepension.min_aar")), int(o.v("ordning.ratepension.maks_aar_efter_udbetalingsalder"))
    udgangspunkt = _udgangspunkt(profil, antagelser, satsaar)

    dimensioner: list[list[tuple]] = []
    for x in profil.ordninger:
        if not _i_soegerum(x):
            continue
        if x.tidligste_udbetalingsalder is not None:
            tidligste = x.tidligste_udbetalingsalder
        else:
            tidligste, _ = tidligste_udbetalingsalder(profil.foedselsdato, x.oprettet, fp_alder, o)
        lo, hi = max(math.ceil(tidligste), pension), fp_alder + opsat_maks
        if alder_nu is not None and x.udbetaling_start_alder < alder_nu:
            aldre = {x.udbetaling_start_alder}  # udbetaler allerede
        else:
            aldre = set(range(lo, hi + 1))
            if pension <= x.udbetaling_start_alder <= hi and x.udbetaling_start_alder >= math.ceil(tidligste):
                aldre.add(x.udbetaling_start_alder)
        dimensioner.append([("start", x.id, a) for a in sorted(aldre)])
        if x.type == "ratepension":
            dimensioner.append([("varighed", x.id, n) for n in range(min_aar, maks_aar + 1)])
        if x.type == "kapitalpension":
            # Et groft gitter af år er nok til at finde den rigtige udbetalingsform; borgeren
            # finjusterer antallet af år på tidslinjen bagefter.
            seneste = int(o.v("ordning.kapitalpension.seneste_aar_efter_udbetalingsalder"))
            former = [("engangs", None)] + [("portioner", n) for n in FORM_AAR_GITTER if 2 <= n <= seneste]
            if not x.afgift_betalt:
                former += [("ratepension", n) for n in FORM_AAR_GITTER if min_aar <= n <= maks_aar] + [("livsvarig", None)]
            dimensioner.append([("form", x.id, f) for f in former])
    dimensioner.append([("opsaet", None, n) for n in range(0, opsat_maks + 1)])
    return udgangspunkt, dimensioner


def _plan(vektor: tuple, udgangspunkt: Plan) -> Plan:
    starter, varighed, opsaettelse = dict(udgangspunkt.starter), dict(udgangspunkt.varighed), udgangspunkt.opsaettelse
    form = dict(udgangspunkt.form)
    for slag, oid, v in vektor:
        if slag == "start":
            starter[oid] = v
        elif slag == "varighed":
            varighed[oid] = v
        elif slag == "form":
            form[oid] = v
        else:
            opsaettelse = v
    return Plan(starter, varighed, opsaettelse, form)


def _vektor(plan: Plan, dimensioner: list[list[tuple]]) -> tuple:
    """Udgangspunktets placering i søgerummet (nærmeste værdi, hvis det ligger uden for)."""
    ud = []
    for dim in dimensioner:
        slag, oid, _ = dim[0]
        if slag == "form":
            nu = plan.form.get(oid)
            ud.append(next((t for t in dim if t[2] == nu), dim[0]))
            continue
        nu = plan.starter.get(oid) if slag == "start" else plan.varighed.get(oid) if slag == "varighed" else plan.opsaettelse
        ud.append(min(dim, key=lambda t: (abs(t[2] - nu), t[2])))
    return tuple(ud)


# ── Værn ────────────────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class _Reference:
    vindue: range                # aldre fra udgangspunktets første udbetaling
    maaned: float
    laveste_raa: float
    hardship_aar: int
    laveste_buffer: float
    buffer_hul_aar: int
    maal: float = 0.0   # optimeringens mål for borgerens plan (014a: efter boligskat)


def _raa(res: Fremskrivning, vindue: range) -> dict[int, float]:
    pr_alder = {a.alder: a.netto_real for a in res.aar}
    return {alder: pr_alder.get(alder, 0.0) for alder in vindue}


def _buffer_real(res: Fremskrivning) -> list[float]:
    if not res.jaevn:
        return []
    return [j.buffer_rest * a.realfaktor for j, a in zip(res.jaevn.aar, res.aar)]


def _reference(res: Fremskrivning, profil: Pensionsprofil) -> _Reference:
    v = maalvindue(res, profil)
    m = fast_niveau(res, v)
    raa = _raa(res, v)
    buffer = _buffer_real(res)
    return _Reference(
        vindue=v, maaned=m, maal=maal_niveau(res, v), laveste_raa=min(raa.values()),
        hardship_aar=sum(1 for v in raa.values() if v < HARDSHIP_ANDEL * m * MAANEDER),
        laveste_buffer=min(buffer, default=0.0), buffer_hul_aar=sum(1 for b in buffer if b < -BUFFER_NUL_KR),
    )


def _reference_for(profil: Pensionsprofil, antagelser: Antagelser, satsaar: int, beregningsdato: date,
                   basis: Fremskrivning | None = None) -> _Reference:
    """Værnenes reference for borgerens plan. Med en opdelt ratepension (042a, produktejeren 2026-11-30) det mildeste
    af planen og samme ordninger uopdelt (første forløbs start, ordningens egen varighed inden for fristen), så en
    opdeling aldrig gør søgningen strengere end uden. Målet (det faste beløb og vinduet) er stadig planens eget."""
    delt = udfold(profil)
    basis = basis or beregn(delt, antagelser, satsaar, beregningsdato, med_spaend=False)
    ref = _reference(basis, delt)
    if delt is profil:
        return ref
    o = Regelopslag(satsaar, satsaar, 0.0)
    min_aar = int(o.v("ordning.ratepension.min_aar"))
    samlet = replace(profil, ordninger=tuple(
        replace(x, opdeling=(), udbetaling_start_alder=min(d.udbetaling_start_alder for d in x.opdeling),
                udbetaling_aar=max(min_aar, x.udbetaling_aar or min_aar)) if x.opdeling else x
        for x in profil.ordninger))
    try:
        res = beregn(samlet, antagelser, satsaar, beregningsdato, med_spaend=False)
    except UgyldigtInput:
        return ref  # uopdelt er den ikke gyldig (fx fristen for sidste rate): kun planens egen reference
    raa = _raa(res, ref.vindue)
    buffer = _buffer_real(res)
    return replace(
        ref, laveste_raa=min(ref.laveste_raa, min(raa.values())),
        hardship_aar=max(ref.hardship_aar, sum(1 for v in raa.values() if v < HARDSHIP_ANDEL * ref.maaned * MAANEDER)),
        laveste_buffer=min(ref.laveste_buffer, min(buffer, default=0.0)),
        buffer_hul_aar=max(ref.buffer_hul_aar, sum(1 for b in buffer if b < -BUFFER_NUL_KR)))


def _gennemfoerlig(res: Fremskrivning, ref: _Reference) -> float | None:
    """Kandidatens mål (`maal_niveau`), eller None hvis et værn brydes. Værnene bruger det faste beløb."""
    m = fast_niveau(res, ref.vindue)
    if m < GULV_ANDEL * ref.maaned:
        return None
    raa = _raa(res, ref.vindue)
    if min(raa.values()) < DYBDE_TOLERANCE * ref.laveste_raa:
        return None
    if sum(1 for v in raa.values() if v < HARDSHIP_ANDEL * ref.maaned * MAANEDER) > ref.hardship_aar:
        return None
    buffer = _buffer_real(res)
    if min(buffer, default=0.0) < ref.laveste_buffer - BUFFER_TOLERANCE_MAANEDER * m:
        return None
    if sum(1 for b in buffer if b < -BUFFER_NUL_KR) > ref.buffer_hul_aar:
        return None
    return maal_niveau(res, ref.vindue)


def _evaluer_plan(plan: Plan, profil: Pensionsprofil, antagelser: Antagelser, satsaar: int,
                  beregningsdato: date, ref: _Reference, varm: dict | None = None,
                  fast_stop: tuple[int, int] | None = None) -> tuple[float, float] | None:
    """(fast beløb, minus springet, samlet real netto) for en gennemførlig kandidat, ellers None.
    `varm` holder den forrige kandidats resultat som startgæt for bufferens fastpunkt.
    `fast_stop` = (stopalder, folkepensionsalder), når stopalderen er udledt (030): kandidaten skal have
    sin første udbetaling netop dér, så stopalderen er den samme, når forslaget bruges."""
    p, a = anvend(profil, antagelser, plan)
    if fast_stop is not None and stopalder(replace(p, loen=None), fast_stop[1]) != fast_stop[0]:
        return None
    try:
        res = beregn(p, a, satsaar, beregningsdato, buffer_start=(varm or {}).get("res"), med_spaend=False)
    except UgyldigtInput:
        return None
    if varm is not None:
        varm["res"] = res
    m = _gennemfoerlig(res, ref)
    if m is None:
        return None
    return m, -spring(res, ref.vindue), sum(x.netto_real for x in res.aar)


# ── Søgning ─────────────────────────────────────────────────────────────────────────────────────

def _ordensnoegle(v) -> tuple:
    """Deterministisk orden for værdier i søgerummet (tal eller (form, år) med år = None)."""
    if isinstance(v, tuple):
        return (v[0], v[1] if v[1] is not None else -1)
    return ("", v)


def optimer(
    profil: Pensionsprofil,
    antagelser: Antagelser,
    satsaar: int,
    beregningsdato: date,
    *,
    maks_evalueringer: int = MAKS_EVALUERINGER,
    fremdrift: Callable[[int, int], None] | None = None,
) -> Optimering:
    # 042a: en opdelt ratepension søges som sine forløb (`<id>#n`): start og varighed pr. forløb, andelene fast.
    valider_opdeling(profil, beregningsdato)
    oprindelig, profil = profil, udfold(profil)
    basis = beregn(profil, antagelser, satsaar, beregningsdato, med_spaend=False)
    ref = _reference_for(oprindelig, antagelser, satsaar, beregningsdato, basis)
    # 030: uden valgt stopalder udledes den af borgerens egen plan og ligger fast under søgningen.
    fast_stop = None
    if profil.loen is None or profil.loen.stop_alder is None:
        stop = pensionsalder(profil, basis.folkepensionsalder)
        fast_stop = (stop, basis.folkepensionsalder)
        if profil.loen is not None:
            profil = replace(profil, loen=replace(profil.loen, stop_alder=stop))
    # 042 US3: en stor ratepension, der hverken er delt eller udbetaler, kan foreslås delt op.
    alder_nu = beregningsdato.year - profil.foedselsdato.year
    kandidat = max((o for o in profil.ordninger if o.type == "ratepension" and not o.del_af
                    and o.saldo >= OPDELING_FORSLAG_FRA_KR and o.udbetaling_start_alder >= alder_nu),
                   key=lambda o: (o.saldo, o.id), default=None)
    ekstra = len(OPDELING_MOENSTRE) * len(OPDELING_ANDELE) + OPDELING_SOEGNING if kandidat else 0
    r0 = _soeg(profil, antagelser, satsaar, beregningsdato, ref, fast_stop, basis, maks_evalueringer,
               (lambda n, b: fremdrift(n, b + ekstra)) if fremdrift else None)
    if kandidat is None:
        return r0
    return _med_opdeling(r0, profil, antagelser, satsaar, beregningsdato, ref, fast_stop, kandidat.id, fremdrift)


def _soeg(profil: Pensionsprofil, antagelser: Antagelser, satsaar: int, beregningsdato: date, ref: _Reference,
          fast_stop: tuple[int, int] | None, basis: Fremskrivning, maks_evalueringer: int,
          fremdrift: Callable[[int, int], None] | None) -> Optimering:
    """Koordinatsøgningen (007) for en udfoldet profil med givne værn og fast stopalder."""
    udgangspunkt, dimensioner = soegerum(profil, antagelser, satsaar, beregningsdato)
    mulige = math.prod(len(d) for d in dimensioner)
    udtoemmende = mulige <= maks_evalueringer
    budget = mulige if udtoemmende else maks_evalueringer

    score: dict[tuple, tuple | None] = {}
    # Naboplaner har næsten samme buffer: den forrige kandidat (i en koordinatsøgning typisk
    # nabo-værdien i samme dimension) er startgæt for bufferens fastpunkt — samme deterministiske
    # rækkefølge i CPython og browseren. Det bedste forslag regnes til sidst uden startgæt.
    varm: dict = {"res": basis}

    def evaluer(vektor: tuple) -> tuple | None:
        if vektor not in score:
            r = _evaluer_plan(_plan(vektor, udgangspunkt), profil, antagelser, satsaar, beregningsdato, ref, varm, fast_stop)
            # Rangering: fast beløb hele perioden (= hovedtallet), så det mindste spring, så samlet real netto — i hele
            # kroner. Uafrundede tal ville lade forskelle i sidste decimal mellem CPython og
            # WebAssembly (research R001) afgøre uafgjorte og sende søgningen ad en anden vej.
            score[vektor] = None if r is None else (round(r[0]), round(r[1]), round(r[2]))
            if fremdrift:
                fremdrift(min(len(score), budget), budget)
        return score[vektor]

    def bedre(a: tuple | None, b: tuple | None) -> bool:
        return a is not None and (b is None or a > b)

    start = _vektor(udgangspunkt, dimensioner)
    if udtoemmende:
        for vektor in product(*dimensioner):
            evaluer(vektor)
    else:
        startpunkter = [start] + [
            tuple(d[min(len(d) - 1, round(k * (len(d) - 1)))] for d in dimensioner) for k in STARTKVANTILER
        ]
        for sp in dict.fromkeys(startpunkter):
            if len(score) >= budget:
                break
            bedste_v, bedste_s = sp, evaluer(sp)
            for _ in range(KOORDINAT_RUNDER):
                forbedret = False
                for i, dim in enumerate(dimensioner):
                    for vaerdi in dim:
                        if len(score) >= budget:
                            break
                        kandidat = bedste_v[:i] + (vaerdi,) + bedste_v[i + 1:]
                        s = evaluer(kandidat)
                        if bedre(s, bedste_s):
                            bedste_v, bedste_s, forbedret = kandidat, s, True
                if not forbedret or len(score) >= budget:
                    break
    if fremdrift:
        fremdrift(budget, budget)

    udgangspunkt_maaned = ref.maal
    gennemfoerlige = [(s, v) for v, s in score.items() if s is not None]
    if not gennemfoerlige:
        return Optimering(udgangspunkt, udgangspunkt_maaned, None, None, len(score), mulige, udtoemmende)
    (bedste_s, bedste_v) = max(gennemfoerlige, key=lambda sv: (sv[0], tuple(_ordensnoegle(t[2]) for t in sv[1])))
    bedste_plan = _plan(bedste_v, udgangspunkt)
    if bedste_s[0] <= round(udgangspunkt_maaned) or bedste_plan.noegle() == udgangspunkt.noegle():
        return Optimering(udgangspunkt, udgangspunkt_maaned, None, None, len(score), mulige, udtoemmende)
    p, a = anvend(profil, antagelser, bedste_plan)
    return Optimering(udgangspunkt, udgangspunkt_maaned, bedste_plan,
                      maal_niveau(beregn(p, a, satsaar, beregningsdato, med_spaend=False), ref.vindue), len(score), mulige, udtoemmende)


# ── Forslag om opdeling (042 US3) ──────────────────────────────────────────────────────────────
# Modelparametre, ikke lov. Startmønstre for to forløb ud fra den bedste uopdelte plans start s og varighed n:
# stafet (s i 10 år, derefter resten), overlap (et kort forløb oven i et langt) og pause (5 år mellem to forløb).
OPDELING_ANDELE = (0.3, 0.5, 0.7)
OPDELING_MOENSTRE = ("stafet", "overlap", "pause")
OPDELING_PAUSE_AAR = 5
OPDELING_SOEGNING = 600   # beregninger i søgningen fra det bedste startmønster


def _moenster(navn: str, andel: float, s: int, n: int, min_aar: int) -> tuple[Delordning, Delordning]:
    if navn == "stafet":
        return Delordning(andel, s, min_aar), Delordning(1 - andel, s + min_aar, max(min_aar, n - min_aar))
    if navn == "overlap":
        return Delordning(andel, s, min_aar), Delordning(1 - andel, s, max(min_aar, n + OPDELING_PAUSE_AAR))
    return Delordning(andel, s, min_aar), Delordning(1 - andel, s + min_aar + OPDELING_PAUSE_AAR, min_aar)


def _med_opdeling(r0: Optimering, profil: Pensionsprofil, antagelser: Antagelser, satsaar: int, beregningsdato: date,
                  ref: _Reference, fast_stop: tuple[int, int] | None, kid: str,
                  fremdrift: Callable[[int, int], None] | None) -> Optimering:
    """Den bedste uopdelte plan (`r0`) eller, hvis det hæver det faste beløb (afrundet som hovedtallet), samme plan
    med ordningen `kid` delt i to forløb. Startmønstrene afprøves med de samme værn, og det bedste søges videre."""
    plan0 = r0.bedste or r0.udgangspunkt
    m0 = r0.bedste_maaned if r0.bedste else r0.udgangspunkt_maaned
    p0, a0 = anvend(profil, antagelser, plan0)
    o = next(x for x in p0.ordninger if x.id == kid)
    min_aar = int(Regelopslag(satsaar, satsaar, 0.0).v("ordning.ratepension.min_aar"))
    n = o.udbetaling_aar or min_aar
    i_alt = r0.evalueret + len(OPDELING_MOENSTRE) * len(OPDELING_ANDELE) + OPDELING_SOEGNING
    bedste = None  # (fast beløb, udfoldet profil, resultat, andele)
    tael = 0
    for navn in OPDELING_MOENSTRE:
        for andel in OPDELING_ANDELE:
            tael += 1
            if fremdrift:
                fremdrift(r0.evalueret + tael, i_alt)
            dele = _moenster(navn, andel, o.udbetaling_start_alder, n, min_aar)
            delt = udfold(replace(p0, ordninger=tuple(replace(x, opdeling=dele) if x.id == kid else x
                                                      for x in p0.ordninger)))
            if fast_stop is not None and stopalder(replace(delt, loen=None), fast_stop[1]) != fast_stop[0]:
                continue
            try:
                res = beregn(delt, a0, satsaar, beregningsdato, med_spaend=False)
            except UgyldigtInput:
                continue  # fx fristen for sidste rate
            m = _gennemfoerlig(res, ref)
            if m is not None and (bedste is None or round(m) > round(bedste[0])):
                bedste = (m, delt, res, tuple(d.andel for d in dele))
    if bedste is None:
        return replace(r0, evalueret=r0.evalueret + tael)
    m1, delt, res, andele = bedste
    start = r0.evalueret + tael
    r1 = _soeg(delt, a0, satsaar, beregningsdato, ref, fast_stop, res, OPDELING_SOEGNING,
               (lambda k, b: fremdrift(start + k, start + b)) if fremdrift else None)
    if r1.bedste is not None:
        m1 = r1.bedste_maaned
    evalueret = r0.evalueret + tael + r1.evalueret
    if round(m1, -2) <= round(m0, -2):
        return replace(r0, evalueret=evalueret)
    plan1 = replace(r1.bedste or r1.udgangspunkt, opdeling={kid: andele})
    return Optimering(r0.udgangspunkt, r0.udgangspunkt_maaned, plan1, m1, evalueret, r0.mulige + r1.mulige, False)
