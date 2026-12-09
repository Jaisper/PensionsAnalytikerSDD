"""Hvad hvis min partner dør? (feature 022)

Partneren dør 1. januar i dødsåret X. Den efterlevende regnes som før til og med X − 1 og som enlig fra X, og
planen lægges om fra X (plan.md, T001). Kilder: research-022.

- LSP § 48: efterlevelsespension i 3 måneder med begges sociale pension, når begge modtager social pension. Kernen
  regner i hele år: 3/12 × (afdødes sociale pension + egen som par − egen som enlig) i år X
  (forenkling `efterlevelsespension_aarsbasis`).
- PBL § 20, stk. 1, nr. 1–2: afdødes rater og livrente til en begunstiget er personlig indkomst. Raterne fortsætter
  som afdøde havde planlagt; livrenten kun med en dækning til efterlevende (aftalens vilkår, R9).
- PBL § 25, stk. 1, nr. 6: kapitalpension efter død med 40 % afgift. PBL § 25 A: aldersopsparing skattefri.
- BAL § 3, stk. 1, litra a: en ægtefælle arver den frie opsparing uden boafgift. BAL § 1 og § 3, stk. 1, litra b:
  en samlever betaler boafgift af kapitalpensionen over bundfradraget og arver ikke uden testamente (clarify).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import date

from .fremskrivning import beregn
from .husstand import Husstand, beregn_husstand, partner_fra
from .model import (Advarsel, Antagelser, Bolig, Efterladtinput, Fremskrivning, Partner, Pensionsprofil,
                    UgyldigtInput)
from .register.opslag import Regelopslag

MAANEDER = 12
SOCIAL = ("grundbeloeb", "pensionstillaeg")


@dataclass(frozen=True)
class Efterladt:
    efter: Fremskrivning            # den efterlevendes beregning med dødsfaldet
    foer: Fremskrivning             # den efterlevendes beregning i husstanden uden dødsfald
    foer_maaned: float              # hovedtallet uden dødsfald (dagens kroner pr. måned)
    foer_maaned_husstand: float     # husstandens to faste beløb uden dødsfald
    efter_maaned: float             # det faste beløb fra dødsåret (dagens kroner pr. måned)
    efterlevelsespension: float     # nominelt i dødsåret
    arv: float                      # nominelt i bufferen i dødsåret, efter afgift og boafgift
    boafgift: float
    boligudgift: float              # den efterlevendes boligudgift i dødsåret (nominelt)
    advarsler: tuple[Advarsel, ...]


def _brutto(a, *typer) -> float:
    return sum(k.brutto for k in a.kilder if k.type in typer)


def _fast_maaned(res: Fremskrivning, fra_kalenderaar: int | None = None) -> float:
    """Det laveste faste beløb pr. måned i dagens kroner i udjævningen (som visningens hovedtal)."""
    if not res.jaevn:
        return 0.0
    fra, til = res.jaevn_fra_alder or res.aar[0].alder, res.jaevn_til_alder or res.aar[-1].alder
    real = [j.jaevn / j.vaegt * a.realfaktor / MAANEDER for j, a in zip(res.jaevn.aar, res.aar)
            if fra <= a.alder <= til and j.vaegt > 0
            and (fra_kalenderaar is None or a.kalenderaar >= fra_kalenderaar)]
    return round(min(real), -2) if real else 0.0


def _foer_doedsfaldet(partner: Partner, doedsaar: int) -> Partner:
    """Partnerens tal kun i årene før dødsfaldet."""
    def klip(m):
        return {k: v for k, v in m.items() if k < doedsaar}
    return replace(partner, indkomst_pr_aar=klip(partner.indkomst_pr_aar), formue_pr_aar=klip(partner.formue_pr_aar),
                   kapitalindkomst_pr_aar=klip(partner.kapitalindkomst_pr_aar),
                   uudnyttet_personfradrag_pr_aar=klip(partner.uudnyttet_personfradrag_pr_aar),
                   aktieindkomst_pr_aar=klip(partner.aktieindkomst_pr_aar),
                   nedslagsindkomst_pr_aar=klip(partner.nedslagsindkomst_pr_aar))


def _boliger(profil: Pensionsprofil, afdoede: Pensionsprofil, doedsaar: int, i_aar: int, gift: bool,
             advarsler: list[Advarsel]) -> tuple[Bolig, ...]:
    """Afdødes ejerandel går til en ægtefælle fra dødsåret, og boligskattegælden følger med (ESL § 60, stk. 1;
    research R7). En samlevers andel går ikke videre uden testamente."""
    egne = {b.id: b for b in profil.boliger}
    afdoedes = list(afdoede.boliger)
    if not gift:
        if any(b.type != "leje" for b in afdoedes):
            advarsler.append(Advarsel(
                "EFTERLADT_SAMLEVER_BOLIG",
                "Som samlever arver du ikke din partners del af boligen uden et testamente. Regnestykket viser kun "
                "din egen del."))
        return tuple(profil.boliger)
    ud = dict(egne)
    for b in afdoedes:
        if b.id in egne:
            egen = egne[b.id]
            ud[b.id] = replace(egen, ejerandel_fra={**egen.ejerandel_fra,
                                                    doedsaar: min(1.0, egen.ejerandel + b.ejerandel)})
        else:
            ud[b.id] = replace(b, ejerandel_fra={i_aar: 0.0, doedsaar: b.ejerandel})
    return tuple(ud.values())


def forventet_levealder(foedselsdato: date, beregningsdato: date, satsaar: int) -> int:
    """Standardalderen for dødsfaldet: alderen i dag plus middellevetiden fra registrets tabel (tabel 16 til
    venteprocenten), i hele år rundet op. Uden for tabellens aldre bruges den nærmeste alder i tabellen."""
    tabel = Regelopslag(satsaar, beregningsdato.year, 0.0).v("opsat.middellevetid_livsvarig")
    maaneder = (beregningsdato.year - foedselsdato.year) * MAANEDER + beregningsdato.month - foedselsdato.month         - (beregningsdato.day < foedselsdato.day)
    alder, maaned = divmod(maaneder, MAANEDER)
    aldre = sorted(int(k) for k in tabel)
    ref = min(max(alder, aldre[0]), aldre[-1])
    maaned = maaned if ref == alder else 0
    return max(alder + 1, math.ceil(ref + (maaned + tabel[str(ref)][maaned]) / MAANEDER))


def efterladt(
    profil: Pensionsprofil,
    antagelser: Antagelser,
    afdoede: Pensionsprofil,
    antagelser_afdoede: Antagelser,
    doedsaar: int,
    satsaar: int,
    beregningsdato: date,
    husstand: Husstand | None = None,
) -> Efterladt:
    """`profil` er den efterlevende, `afdoede` partneren, der dør 1. januar i `doedsaar`. `husstand` er den
    beregnede husstand med den efterlevende som `a` (ellers regnes den her)."""
    if doedsaar < beregningsdato.year:
        raise UgyldigtInput("doedsaar", "Året kan ikke ligge før i år")
    h = husstand or beregn_husstand(profil, antagelser, afdoede, antagelser_afdoede, satsaar, beregningsdato)
    basis, afd = h.a, h.b
    foedselsaar = profil.foedselsdato.year
    if doedsaar - foedselsaar > basis.aar[-1].alder:
        raise UgyldigtInput("doedsaar", "Året ligger efter planens slutning")
    gift = profil.civilstand == "gift"
    advarsler: list[Advarsel] = []

    # Afdødes løbende pensioner (PBL § 20): raterne som planlagt, livrenten med dækningen.
    indkomst: dict[int, dict[str, float]] = {}
    livrenter = {o.id: o for o in afdoede.ordninger if o.type == "livsvarig"}
    ophoerer = False
    for a in afd.aar:
        if a.kalenderaar < doedsaar:
            continue
        aar = indkomst.setdefault(a.kalenderaar, {})
        rate = _brutto(a, "ratepension")
        if rate > 0:
            aar["efterladt_rate"] = rate
        for k in a.kilder:
            if k.type != "livsvarig" or k.brutto <= 0:
                continue
            ordning = livrenter.get(k.kilde_id)
            daekning = ordning.efterlevende if ordning else None
            if daekning is None:
                ophoerer = True
            elif daekning.aar is None or a.kalenderaar < doedsaar + daekning.aar:
                aar["efterladt_livrente"] = aar.get("efterladt_livrente", 0.0) + daekning.procent * k.brutto
    if ophoerer:
        advarsler.append(Advarsel(
            "EFTERLADT_LIVRENTE_OPHOERER",
            "Din partners livrente stopper ved dødsfaldet, fordi der ikke er oplyst en dækning til efterlevende. "
            "Se i pensionsaftalen, om der er en."))

    # Engangsbeløb til bufferen: kapitalpension og aldersopsparing, der ikke er udbetalt (PBL § 25 og § 25 A).
    o = Regelopslag(satsaar, doedsaar, antagelser.effektiv_satsregulering)
    kapital = 0.0
    alders = 0.0
    for ordning in afdoede.ordninger:
        saldo = afd.saldo_primo.get(ordning.id, {}).get(doedsaar)
        if saldo is None or saldo <= 0:
            continue
        if ordning.type == "kapitalpension":
            kapital += saldo if ordning.afgift_betalt else saldo * (1 - o.v("ordning.kapitalpension.afgift"))
        elif ordning.type == "aldersopsparing":
            alders += saldo
    boafgift = 0.0
    fri = 0.0
    if gift:  # BAL § 3, stk. 1, litra a
        # Afdødes opsparing uden for pension (bufferen og opsparingen, 013) går i den efterlevendes buffer. Den
        # faste formue (`likvid_formue`) er husstandens fælles og står der i forvejen.
        fri = afd.formue_primo().get(doedsaar - afdoede.foedselsdato.year, 0.0)
    else:  # uden testamente arver en samlever ikke
        boafgift = o.v("boafgift.sats") * max(0.0, kapital - o.v("boafgift.bundfradrag"))  # BAL § 1
        advarsler.append(Advarsel(
            "EFTERLADT_SAMLEVER_TESTAMENTE",
            "Som samlever arver du ikke din partners opsparing uden et testamente, og du betaler boafgift af "
            "kapitalpensionen. Regnestykket viser kun de pensioner, du er indsat som begunstiget til."))
    til_buffer = kapital - boafgift + alders + fri

    # Hovedtallets faste beløb til og med året før dødsfaldet; planen lægges om fra dødsåret.
    fast_foer = {}
    if basis.jaevn:
        fra = basis.jaevn_fra_alder or basis.aar[0].alder
        fast_foer = {a.kalenderaar: j.jaevn for j, a in zip(basis.jaevn.aar, basis.aar)
                     if fra <= a.alder and a.kalenderaar < doedsaar}

    partner = _foer_doedsfaldet(partner_fra(afd, afdoede, antagelser_afdoede), doedsaar)
    civilstand_fra = {**profil.civilstand_fra, doedsaar: "enlig"}
    boliger = _boliger(profil, afdoede, doedsaar, beregningsdato.year, gift, advarsler)

    def regn(indkomst_pr_aar) -> Fremskrivning:
        inp = Efterladtinput(doedsaar=doedsaar, indkomst_pr_aar=indkomst_pr_aar, arv=til_buffer, fast_foer=fast_foer)
        return beregn(replace(profil, partner=partner, civilstand_fra=civilstand_fra, efterladt=inp, boliger=boliger),
                      antagelser, satsaar, beregningsdato)

    efter = regn(indkomst)

    # LSP § 48: ægtefæller og samlevere, når begge modtager social pension ved dødsfaldet.
    efterlevelse = 0.0
    din_par = next((_brutto(a, *SOCIAL) for a in basis.aar if a.kalenderaar == doedsaar), 0.0)
    afdoedes = next((_brutto(a, *SOCIAL) for a in afd.aar if a.kalenderaar == doedsaar), 0.0)
    if din_par > 0 and afdoedes > 0:
        din_enlig = next((_brutto(a, *SOCIAL) for a in efter.aar if a.kalenderaar == doedsaar), 0.0)
        efterlevelse = max(0.0, o.v("efterlevelsespension.maaneder") / MAANEDER * (afdoedes + din_par - din_enlig))
    if efterlevelse > 0:
        indkomst = {**indkomst, doedsaar: {**indkomst.get(doedsaar, {}), "efterlevelsespension": efterlevelse}}
        efter = regn(indkomst)

    return Efterladt(
        efter=efter,
        foer=basis,
        foer_maaned=_fast_maaned(basis),
        foer_maaned_husstand=_fast_maaned(basis) + _fast_maaned(afd),
        efter_maaned=_fast_maaned(efter, doedsaar),
        efterlevelsespension=efterlevelse,
        arv=til_buffer,
        boafgift=boafgift,
        boligudgift=next((a.boligudgift for a in efter.aar if a.kalenderaar == doedsaar), 0.0),
        advarsler=tuple(efter.advarsler) + tuple(advarsler),
    )
