"""År-for-år-fremskrivning — orkestrerer regelmodulerne (data-model: "Rækkefølge i et år").

Pr. kalenderår:
  1. aktive private udbetalinger (§ 11 A-rater, livsvarig, engangsbeløb)
  2. indtægtsgrundlag (private S-udbetalinger, ATP, kapitalindkomst, partnerandel)
  3. pensionstillæg × ventefaktor
  4. tillægsprocent → ældrecheck og mediecheck (kræver folkepension pr. 1. januar)
  5. personlig indkomst = alle skattepligtige kilder (intet AM-bidrag)
  6. skat samlet, fordelt forholdsmæssigt på kilderne
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import date

from .model import (
    AKTIVLAG, BoligAar, Engangsbeloeb, FormueAar, JaevnAar, JaevnUdbetaling, Aarsdetaljer, SkatDetaljer,
    Aarsresultat, Advarsel, Antagelser, Fremskrivning, Indkomstkilde, Ordning,
    Partner, PartnerIndkomst, Pensionsprofil, Prisudvikling, UgyldigtInput, stopalder,
)
from . import boligpris
from .register.opslag import Regelopslag
from .regler.aktier import aktieindkomst_skat, ask_skat
from .regler.ejendomsskat import Boligskattegaeld, boligskat, indefrysning, pensionistlaan
from .regler.boligsalg import koebsomkostninger, pantafgift, provenu, salgsomkostninger
from .regler.boligydelse import boligudgift, boligydelse, formuetillaeg
from .regler.udland import DANMARK, SVERIGE, lokal_skat
from .regler.loen import ligningsmaessige_fradrag, pension_af_loen
from .regler.folkepension import (
    folkepensionsalder, foerste_aar_andel, indtaegtsgrundlag, pensionstillaeg, tillaegsregel,
)
from .regler.opsat import ventefaktor
from .regler.ordninger import engangs_netto, indbetalingsloft, livsvarig_ydelse, portioner, rateplan
from .regler.skat import beregn_skat, fordel
from .regler.udbetalingsalder import tidligste_udbetalingsalder
from .regler.ydelser import aeldrecheck, mediecheck, tillaegsprocent
from .laan import RENTESTIGNING_FRA_AAR, LaanAar, laaneplan, nedsparingsplan
from .jaevn import BUFFER_MAKS_ITERATIONER, BUFFER_TOLERANCE_KR, baand, beregn_jaevn, vaegte
from .prognose import beregn_branchestandard
from .validering import valider
from .opdeling import udfold, valider_opdeling

OVERSKUD_ID = "ratepension_overskud_livsvarig"


@dataclass
class _Plan:
    id: str
    type: str
    start: int
    rater: dict[int, float] = field(default_factory=dict)   # alder → brutto (ratepension)
    livsvarig: float = 0.0                                  # årlig ydelse fra start (livsvarig)
    engangs: dict[int, float] = field(default_factory=dict)  # alder → netto (engangsbeløb og portioner)
    i_buffer: bool = True


def _kr(beloeb: float) -> str:
    return f"{beloeb:,.0f}".replace(",", ".")


def _intervaller(aldre: list[int]) -> list[tuple[int, int]]:
    intervaller: list[tuple[int, int]] = []
    for alder in aldre:
        if intervaller and alder == intervaller[-1][1] + 1:
            intervaller[-1] = (intervaller[-1][0], alder)
        else:
            intervaller.append((alder, alder))
    return intervaller


def _partner_indkomst(partner: Partner | None, kalenderaar: int, o: Regelopslag) -> PartnerIndkomst | None:
    if partner is None:
        return None
    pr_aar = partner.indkomst_pr_aar
    if not pr_aar:
        return PartnerIndkomst()
    if kalenderaar in pr_aar:
        return pr_aar[kalenderaar]
    o.marker("forenkling:partnerindkomst_naermeste_aar")
    return pr_aar[max(pr_aar) if kalenderaar > max(pr_aar) else min(pr_aar)]


@dataclass
class _Lag:
    """Opsparing uden for pension fordelt på skattekasser (013b): bank (kapitalindkomst), frit depot
    (værdi og anskaffelsessum; gevinsten er aktieindkomst ved salg) og aktiesparekonto (lager)."""
    bank: float = 0.0
    depot: float = 0.0
    anskaffelse: float = 0.0
    ask: float = 0.0

    @property
    def total(self) -> float:
        return self.bank + self.depot + self.ask

    def indsaet(self, type_: str, beloeb: float, anskaffelse: float | None = None) -> None:
        if type_ == "depot":
            self.depot += beloeb
            self.anskaffelse += beloeb if anskaffelse is None else anskaffelse
        else:
            setattr(self, type_, getattr(self, type_) + beloeb)

    def tilfoej(self, andet: "_Lag") -> None:
        self.bank += andet.bank
        self.depot += andet.depot
        self.anskaffelse += andet.anskaffelse
        self.ask += andet.ask

    def traek(self, beloeb: float, raekkefoelge: tuple[str, ...]) -> float:
        """Træk i rækkefølgen; returnerer den realiserede gevinst fra depotet (forholdsmæssigt)."""
        gevinst = 0.0
        for type_ in raekkefoelge:
            if beloeb <= 0:
                break
            tag = min(beloeb, getattr(self, type_))
            if tag <= 0:
                continue
            if type_ == "depot":
                andel = tag / self.depot
                gevinst += tag - self.anskaffelse * andel
                self.anskaffelse -= self.anskaffelse * andel
            setattr(self, type_, getattr(self, type_) - tag)
            beloeb -= tag
        return max(0.0, gevinst)

    def vaekst(self, bank: float, depot: float, ask: float) -> None:
        self.bank *= bank
        self.depot *= depot
        self.ask *= ask


@dataclass(frozen=True)
class _Opsparingsskat:
    """Bufferens bidrag til skat og formue pr. alder (fastpunktets tilstand, 009 og 013b)."""
    ki: dict[int, float] = field(default_factory=dict)              # bankens afkast (kapitalindkomst)
    formue: dict[int, float] = field(default_factory=dict)          # pr. 1. januar
    aktieindkomst: dict[int, float] = field(default_factory=dict)   # realiseret gevinst fra depotet
    ask_afkast: dict[int, float] = field(default_factory=dict)      # aktiesparekontoens afkast


def beregn(
    profil: Pensionsprofil,
    antagelser: Antagelser,
    satsaar: int,
    beregningsdato: date,
    streng: bool = False,
    *,
    buffer_start: Fremskrivning | None = None,
    med_spaend: bool = True,
) -> Fremskrivning:
    """Fremskrivningen år for år. `buffer_start` er et gæt på bufferen (en nabos resultat) til
    fastpunktets første iteration; det ændrer kun, hvor hurtigt fastpunktet findes, ikke hvilket
    (inden for tolerancen). Optimeringen bruger det til at regne naboplaner hurtigere (009)."""
    # 042: en opdelt ratepension regnes som almindelige ordninger, ét forløb hver. Før branchestandarden, så
    # dens stier og valideringen (§ 11 A pr. delordning) ser delordningerne.
    valider_opdeling(profil, beregningsdato)
    profil = udfold(profil)
    if antagelser.beregningsgrundlag == "branchestandard":
        # 035: tre afkaststier pr. ordning (trin 1–2) og fremskrivningen på hver (trin 3).
        return beregn_branchestandard(profil, antagelser, satsaar, beregningsdato, beregn,
                                      buffer_start=buffer_start, med_spaend=med_spaend)
    valider(profil, antagelser, satsaar, beregningsdato)

    ordninger: list[Ordning] = list(profil.ordninger)
    satsregulering = antagelser.effektiv_satsregulering
    afkast = antagelser.afkast_efter_pal
    foedselsaar = profil.foedselsdato.year
    alder_nu = beregningsdato.year - foedselsaar

    def opslag(alder: int) -> Regelopslag:
        return Regelopslag(satsaar, foedselsaar + alder, satsregulering, streng)

    def afkast_i(alder: int) -> float:
        """Årets afkast efter PAL-skat (023a): forløbet, ellers det faste afkast."""
        return antagelser.afkast_i_aar(foedselsaar + alder)

    def livsvarig_afkast(ordning: Ordning, s: int, horisont: int) -> float:
        """Livrentens beregningsrente: det fælles afkast (023a: selskaberne udjævner), men med et forløb
        for ordningen (035) dets geometriske gennemsnit over horisonten."""
        if not ordning.afkast_forloeb:
            return afkast
        vaekst = 1.0
        for j in range(horisont):
            vaekst *= 1 + ordningens_afkast(ordning, s + j)
        return vaekst ** (1 / horisont) - 1

    def ordningens_afkast(ordning: Ordning, alder: int) -> float:
        """Ordningens eget forløb (branchestandarden, 035), ellers det fælles afkast."""
        return ordning.afkast_forloeb.get(foedselsaar + alder, afkast_i(alder))

    samlet = opslag(alder_nu)
    fp_alder = folkepensionsalder(profil.foedselsdato, samlet)
    advarsler: list[Advarsel] = []

    # ── 0. Løn (feature 017) ─────────────────────────────────────────────────
    # Med løn begynder tabellen i dag, og udjævningen begynder ved stopalderen. Lønnen er i dagens
    # kroner og reguleres som satserne. Uden løn er alt som før.
    loen = profil.loen
    # Lønsedlen (017c): bruttoløn og procenter bliver til lønnen inkl. firmaets pension og en
    # indbetaling, der fordeles på ordningerne med `fra_loen` efter deres egne beløb (ligeligt, hvis 0).
    loenseddel = loen is not None and loen.pension_eget + loen.pension_firma > 0
    if loenseddel:
        aarlig, i_alt = pension_af_loen(loen.aarlig, loen.pension_eget, loen.pension_firma, samlet)
        modtagere = [x for x in ordninger if x.fra_loen and x.udbetaling_start_alder > alder_nu]
        noegle = sum(x.aarlig_indbetaling for x in modtagere)
        ordninger = [replace(x, aarlig_indbetaling=i_alt * (x.aarlig_indbetaling / noegle if noegle else 1 / max(len(modtagere), 1)))
                     if x in modtagere else x for x in ordninger]
        loen = replace(loen, aarlig=aarlig, pension_eget=0.0, pension_firma=0.0)
    har_loen = loen is not None and (loen.aarlig > 0 or loen.deltid_aarlig > 0)
    stop = stopalder(profil, fp_alder)  # 030: uden valgt stopalder følger den første udbetaling
    deltid_til = (loen.deltid_til_alder or stop) if loen is not None else stop

    def loen_i_aar(alder: int) -> float:
        if not har_loen:
            return 0.0
        if alder < stop:
            return loen.aarlig
        return loen.deltid_aarlig if alder < deltid_til else 0.0

    # ── 1. Opsparing frem til udbetalingsstart ───────────────────────────────
    start = {o.id: max(o.udbetaling_start_alder, alder_nu) for o in ordninger}
    # Med løn stopper pensionsindbetalingerne, når lønnen stopper (017).
    bidrag_slut = stop if har_loen else None
    fradragsberettiget: dict[int, float] = {}  # indbetaling til rate og livsvarig pr. alder (PI-fradrag)
    saldo = {o.id: o.saldo for o in ordninger}
    rate_ids = [o.id for o in ordninger if o.type == "ratepension"]
    overskud_start = max((start[i] for i in rate_ids), default=alder_nu)
    overskud_saldo = 0.0
    foerste_overskud: tuple[int, float] | None = None
    aldersopsparing_indskud: dict[int, float] = {}  # betales af lønnen; trækkes fra rådighedsbeløbet (021)
    aldersopsparing_over_loft: int | None = None

    # 022: hver ordnings saldo 1. januar pr. kalenderår til og med udbetalingsstarten (afdødes depoter i dødsåret).
    saldo_primo: dict[str, dict[int, float]] = {x.id: {} for x in ordninger}
    for alder in range(alder_nu, max(start.values(), default=alder_nu)):
        o = opslag(alder)
        aar_frem = alder - alder_nu
        for ordning in ordninger:
            if alder < start[ordning.id]:
                saldo_primo[ordning.id][foedselsaar + alder] = saldo[ordning.id]
        indbetaling: dict[str, float] = {}
        for ordning in ordninger:
            if alder >= start[ordning.id] or ordning.aarlig_indbetaling <= 0:
                continue
            if bidrag_slut is not None and alder >= bidrag_slut:
                continue
            # Indbetalingen er i dagens kroner og reguleres som lønnen (017b); `loenvaekst` er
            # realvækst oven i.
            beloeb = ordning.aarlig_indbetaling * o.reguleringsfaktor * (
                1 + o.antagelse("loenvaekst", antagelser.loenvaekst)) ** aar_frem
            if ordning.type == "aldersopsparing":
                loft = indbetalingsloft(ordning.type, alder, fp_alder, o)
                if beloeb > loft:
                    aldersopsparing_over_loft = alder if aldersopsparing_over_loft is None else aldersopsparing_over_loft
                beloeb = min(beloeb, loft)
                if har_loen:  # betales af beskattet løn (021)
                    aldersopsparing_indskud[alder] = aldersopsparing_indskud.get(alder, 0.0) + beloeb
            indbetaling[ordning.id] = beloeb

        fradragsberettiget[alder] = sum(b for i, b in indbetaling.items()
                                        if next(x.type for x in ordninger if x.id == i) in ("ratepension", "livsvarig"))
        overskud = 0.0
        rate_sum = sum(indbetaling.get(i, 0.0) for i in rate_ids)
        if rate_sum > 0:
            loft = indbetalingsloft("ratepension", alder, fp_alder, o)
            if rate_sum > loft:
                for i in rate_ids:
                    if i in indbetaling:
                        indbetaling[i] *= loft / rate_sum
                overskud = rate_sum - loft
                foerste_overskud = foerste_overskud or (alder, overskud)

        for ordning in ordninger:
            if alder < start[ordning.id]:
                # Gebyret er uændret i dagens kroner (henstillingen pkt. 7.2); depotet bliver ikke negativt.
                saldo[ordning.id] = max(0.0, saldo[ordning.id] * (1 + ordningens_afkast(ordning, alder))
                                        + indbetaling.get(ordning.id, 0.0) - ordning.gebyr_pr_aar * o.reguleringsfaktor)
        if alder < overskud_start:
            overskud_saldo = overskud_saldo * (1 + afkast_i(alder)) + overskud
        o.antagelse("afkast_efter_pal", afkast)
        samlet.overtag(o)

    for ordning in ordninger:
        if start[ordning.id] >= alder_nu:
            saldo_primo[ordning.id][foedselsaar + start[ordning.id]] = saldo[ordning.id]
    if overskud_saldo > 0:
        ordninger.append(Ordning(OVERSKUD_ID, "livsvarig", 0.0, overskud_start))
        start[OVERSKUD_ID] = overskud_start
        saldo[OVERSKUD_ID] = overskud_saldo
        alder_o, beloeb_o = foerste_overskud
        advarsler.append(Advarsel(
            "RATEPENSION_LOFT",
            f"Indbetalingerne til ratepension overstiger loftet ({_kr(beloeb_o)} kr. for meget som "
            f"{alder_o}-årig). Det overskydende er regnet som indbetaling til livsvarig pension.",
            registerposter=("ordning.ratepension.indbetalingsloft",),
        ))

    # ── 2. Udbetalingsplaner ─────────────────────────────────────────────────
    opsaettelse = antagelser.folkepension_opsaettelse_aar
    fp_start = fp_alder + opsaettelse
    planer: list[_Plan] = []
    for ordning in ordninger:
        s = start[ordning.id]
        o = opslag(s)
        # Kapitalpension omlagt til rate eller livrente (PBL § 41) regnes som den ordning (009).
        form = ordning.udbetalingsform if ordning.type == "kapitalpension" else "engangs"
        beregnet_type = form if form in ("ratepension", "livsvarig") else ordning.type
        plan = _Plan(ordning.id, beregnet_type, s, i_buffer=ordning.i_buffer)
        if beregnet_type == "ratepension":
            aar = ordning.udbetaling_aar or o.v("ordning.ratepension.min_aar")
            resterende = aar - (alder_nu - ordning.udbetaling_start_alder) if ordning.udbetaling_start_alder < alder_nu else aar
            rate_aar = max(0, resterende)
            for i, rate in enumerate(rateplan(saldo[ordning.id], rate_aar, [ordningens_afkast(ordning, s + j) for j in range(rate_aar)])):
                plan.rater[s + i] = rate
        elif beregnet_type == "livsvarig":
            horisont = max(antagelser.livsvarig_min_aar, antagelser.livsvarig_horisont_alder - s)
            plan.livsvarig = livsvarig_ydelse(saldo[ordning.id], horisont, livsvarig_afkast(ordning, s, horisont))
        elif form == "portioner":
            portion_afkast = [ordningens_afkast(ordning, s + j) for j in range(ordning.udbetaling_aar)]
            for i, brutto_portion in enumerate(portioner(saldo[ordning.id], ordning.udbetaling_aar, portion_afkast)):
                plan.engangs[s + i] = engangs_netto(ordning.type, brutto_portion, o, ordning.afgift_betalt)
            o.v("ordning.kapitalpension.seneste_aar_efter_udbetalingsalder")
        else:
            plan.engangs[s] = engangs_netto(ordning.type, saldo[ordning.id], o, ordning.afgift_betalt)
        samlet.overtag(o)
        planer.append(plan)
    if any(o.del_af for o in ordninger):
        advarsler.append(Advarsel(
            "OPDELING_TJEK_SELSKAB",
            "Din ratepension er regnet delt op i flere forløb. Loven giver adgang til at dele den op, før "
            "udbetalingen begynder (pensionsbeskatningsloven § 41). Om dit pensionsselskab kan gøre det, hvad det "
            "koster, og hvor længe før start de skal have besked, skal du spørge selskabet om.",
        ))
    if any(o.type == "kapitalpension" and o.udbetalingsform == "portioner" for o in ordninger):
        advarsler.append(Advarsel(
            "PORTIONER_KRAEVER_AFTALE",
            "Kapitalpensionen er regnet udbetalt i portioner. Loven giver adgang til delvis udbetaling "
            "(pensionsbeskatningsloven § 26), og resten bliver i ordningen med lav skat af afkastet. "
            "Spørg dit pensionsselskab, hvordan de udbetaler i portioner.",
            registerposter=("ordning.kapitalpension.seneste_aar_efter_udbetalingsalder",),
        ))
    if any(o.type == "kapitalpension" and o.udbetalingsform in ("ratepension", "livsvarig") for o in ordninger):
        advarsler.append(Advarsel(
            "OMLAEGNING_KRAEVER_OVERFOERSEL",
            "Kapitalpensionen er regnet omlagt til ratepension eller livrente. Det sker ved en overførsel "
            "(pensionsbeskatningsloven § 41), som skal aftales med pensionsselskabet, før udbetalingen "
            "begynder. Udbetalingen beskattes derefter som personlig indkomst og nedsætter pensionstillægget.",
        ))

    tabel_start = alder_nu if har_loen else max(alder_nu, min([fp_alder] + [p.start for p in planer]))
    # Planens sidste år (019): levetidsscenarier ændrer det uden at ændre livrentens ydelse.
    plan_slut = antagelser.plan_slut_alder or antagelser.livsvarig_horisont_alder
    if antagelser.plan_slut_alder is not None:
        samlet.antagelse("plan_slut_alder", plan_slut)
    tabel_slut = max(
        [plan_slut, fp_start]
        + [max(p.rater) for p in planer if p.rater]
    )
    # Første år i udjævningen: stopalderen med løn (017), ellers første række.
    jaevn_fra = min(max(tabel_start, stop), tabel_slut) if har_loen else tabel_start
    # Udjævningens sidste år (040b): planens slutning. Udbetales en ratepension længere, går tabellen til
    # sidste rate, men opsparingen er brugt op ved planens slutning; årene efter er årets egen indkomst.
    jaevn_til = max(plan_slut, jaevn_fra)

    # ── 3. År for år ─────────────────────────────────────────────────────────
    def civilstand_i(kalenderaar: int) -> str:
        """022: civilstanden i året. `civilstand_fra` skifter den fra et år (fx enlig fra dødsåret, LSP § 39,
        stk. 5; PSL § 10, stk. 3); uden skift er den `profil.civilstand` i alle år."""
        c = profil.civilstand
        for aar in sorted(profil.civilstand_fra):
            if aar <= kalenderaar:
                c = profil.civilstand_fra[aar]
        return c

    def gift_i(kalenderaar: int) -> bool:        # par: ydelserne behandler gifte og samlevende ens
        return civilstand_i(kalenderaar) != "enlig"

    def aegtefaelle_i(kalenderaar: int) -> bool:  # kun ægtefæller: skatteoverførsler (PSL § 10, stk. 3; § 7, stk. 5)
        return civilstand_i(kalenderaar) == "gift"

    gift = gift_i(beregningsdato.year)
    aegtefaelle = aegtefaelle_i(beregningsdato.year)
    partner_fp_alder = folkepensionsalder(profil.partner.foedselsdato, samlet) if profil.partner else None
    vente = ventefaktor(fp_alder, opsaettelse, samlet)
    foerste_andel = foerste_aar_andel(profil.foedselsdato)

    aarets_opslag: dict[int, Regelopslag] = {}  # genbruges på tværs af bufferens iterationer
    # 014b: lånene år for år (hele boligen) og renter og bidrag med ejerandelen (negativ kapitalindkomst).
    laaneplaner = _laaneplaner(profil, alder_nu, tabel_slut, samlet, antagelser.rentestigning_variabel,
                               antagelser.inflation)
    # 014c: salg og køb: provenuet og købet som ind- og udbetalinger i opsparingen.
    foedselsaar_p = profil.partner.foedselsdato.year if profil.partner else None

    def pensionist_i(alder: int) -> bool:  # 014k: personen eller ægtefællen har nået folkepensionsalderen
        return alder >= fp_alder or (aegtefaelle_i(profil.foedselsdato.year + alder) and partner_fp_alder is not None
                                     and profil.foedselsdato.year + alder - foedselsaar_p >= partner_fp_alder)
    salg = _boligsalg(profil, alder_nu, tabel_slut, laaneplaner, antagelser, aarets_opslag, opslag, samlet,
                      pensionist_i)
    renteudgifter: dict[int, float] = {}
    for bolig in profil.boliger:
        for alder, la in laaneplaner.get(bolig.id, {}).items():
            renteudgifter[alder] = renteudgifter.get(alder, 0.0) + (la.rente + la.bidrag) * bolig.andel_i(foedselsaar + alder)
    leje = _leje_pr_alder(profil, alder_nu, tabel_slut, antagelser.inflation)  # 014f

    # ── 3a. Opsparing uden for pension (feature 013 og 013b) ─────────────────
    # Al opsparing forrentes som bufferen (pensionens afkast før PAL-skat); skatten afhænger af
    # typen. Bankens afkast er kapitalindkomst, depotets er kursgevinst, der beskattes som
    # aktieindkomst ved salg (PSL § 8 a), og aktiesparekontoens lagerbeskattes. Før første
    # udbetalingsår vokser banken brutto (skatten betales af lønnen, som kernen ikke kender:
    # forenkling), depotet uden skat (der sælges ikke) og aktiesparekontoen efter lagerskat (banken
    # trækker den på kontoen). Opsparing i planen indsættes i bufferen primo første udbetalingsår i
    # sit eget lag; urørt opsparing vokser videre, og skatten af dens afkast betales af udbetalingen.
    pal = samlet.v("pal.sats")
    buffer_afkast = antagelser.buffer_afkast_efter_pal  # 035c: eget afkast for bufferen
    rente_buffer = (afkast if buffer_afkast is None else buffer_afkast) / (1 - pal)
    samlet.antagelse("buffer_afkast_som_pension", rente_buffer)

    def rente_i(alder: int) -> float:
        """Bufferens og opsparingens afkast før skat i året (023a; 035c: bufferens eget afkast)."""
        return (afkast_i(alder) if buffer_afkast is None else buffer_afkast) / (1 - pal)

    ask_sats = samlet.v("ask.sats") if any(a.type == "ask" for a in profil.opsparing) else 0.0

    def vaekst_foer(alder: int) -> tuple[float, ...]:
        r = rente_i(alder)
        return 1 + r, 1 + r, 1 + r - max(0.0, r) * ask_sats  # ASK: lagerskat kun af gevinst

    def vaekst_efter(alder: int) -> tuple[float, ...]:
        return (1 + rente_i(alder),) * len(AKTIVLAG)

    def lag_i_dag(i_plan: bool) -> _Lag:
        lag = _Lag()
        for a in profil.opsparing:
            if a.i_plan != i_plan or a.saldo <= 0:
                continue
            if a.type == "depot":
                gevinst = a.urealiseret_gevinst
                if gevinst is None:
                    gevinst = a.saldo * samlet.antagelse("depot_urealiseret_andel", antagelser.depot_urealiseret_andel)
                lag.indsaet("depot", a.saldo, a.saldo - min(max(0.0, gevinst), a.saldo))
            else:
                lag.indsaet(a.type, a.saldo)
        return lag

    # Løbende indskud på opsparing, mens der er løn (013b, 021): bank og frit depot uden loft,
    # aktiesparekontoen op til loftet. De hidtidige ASK-indskud regnes lig saldoen (forenkling);
    # indskud over loftet står i frit depot. Indskuddene betales af beskattet løn, ligesom
    # aldersopsparingens indbetaling (afsnit 1).
    indskud_plan: dict[int, _Lag] = {}
    indskud_uroert: dict[int, _Lag] = {}
    indskud_i_alt: dict[int, float] = dict(aldersopsparing_indskud)
    ask_over_loft: int | None = None
    med_indskud = [a for a in profil.opsparing if a.aarligt_indskud > 0] if har_loen else []
    ask_med_indskud = [a for a in med_indskud if a.type == "ask"]
    if med_indskud:
        indskudt = sum(a.saldo for a in profil.opsparing if a.type == "ask")
        for alder in range(alder_nu, stop):
            o = opslag(alder)
            plads = max(0.0, o.v("ask.indskudsloft") - indskudt) if ask_med_indskud else 0.0
            for a in med_indskud:
                beloeb = a.aarligt_indskud * o.reguleringsfaktor
                maal = (indskud_plan if a.i_plan else indskud_uroert).setdefault(alder, _Lag())
                if a.type == "ask":
                    til_ask = min(beloeb, plads)
                    plads -= til_ask
                    indskudt += til_ask
                    maal.indsaet("ask", til_ask)
                    if beloeb > til_ask:
                        maal.indsaet("depot", beloeb - til_ask)
                        ask_over_loft = alder if ask_over_loft is None else ask_over_loft
                else:
                    maal.indsaet(a.type, beloeb)
                indskud_i_alt[alder] = indskud_i_alt.get(alder, 0.0) + beloeb
            samlet.overtag(o)
    for alder, beloeb in salg.uroert.items():  # 014c: provenu, der står urørt
        indskud_uroert.setdefault(alder, _Lag()).indsaet("bank", beloeb)
    har_depot = any(a.type == "depot" for a in profil.opsparing) or ask_over_loft is not None
    bank_foer_udbetaling = tabel_start > alder_nu and any(a.type == "bank" and a.saldo > 0 for a in profil.opsparing)

    # Opsparingen i planen frem til første udbetalingsår (ultimo hvert år).
    plan_lag = lag_i_dag(True)
    i_plan_start = plan_lag.total
    plan_foer_ultimo: dict[int, float] = {}
    for alder in range(alder_nu, tabel_start):
        if salg.plan.get(alder):  # 014c: provenu og køb før første udbetalingsår
            plan_lag.indsaet("bank", salg.plan[alder])
        plan_lag.vaekst(*vaekst_foer(alder))
        plan_foer_ultimo[alder] = plan_lag.total
    i_plan_indskud = plan_lag.total
    if i_plan_indskud:
        indskud_plan.setdefault(tabel_start, _Lag()).tilfoej(plan_lag)

    # Den urørte opsparing: deterministisk, uafhængig af udjævningen.
    uroert = lag_i_dag(False)
    uroert_start = uroert.total
    uroert_primo: dict[int, float] = {}
    uroert_ultimo: dict[int, float] = {}
    uroert_ki: dict[int, float] = {}
    uroert_ask: dict[int, float] = {}
    if uroert_start > 0 or indskud_uroert:
        for alder in range(alder_nu, tabel_slut + 1):
            uroert_primo[alder] = uroert.total
            if alder in indskud_uroert:
                uroert.tilfoej(indskud_uroert[alder])
            if alder >= tabel_start:
                uroert_ki[alder] = uroert.bank * rente_i(alder)
                uroert_ask[alder] = uroert.ask * rente_i(alder)
                uroert.vaekst(*vaekst_efter(alder))
            else:
                uroert.vaekst(*vaekst_foer(alder))
            uroert_ultimo[alder] = uroert.total

    def husstandens_formue(alder: int, kalenderaar: int, egen_buffer: dict[int, float]) -> float:
        """Likvid formue pr. 1. januar (§ 72 d, stk. 2): den faste formue, egen buffer, egen opsparing
        og — kendes partneren som fuld profil — partnerens opsparing. Banken står der 1. januar i
        første udbetalingsår; engangsbeløb udbetales i løbet af året og tæller først året efter."""
        partner = profil.partner.formue_pr_aar.get(kalenderaar, 0.0) if profil.partner and gift_i(kalenderaar) else 0.0
        egen = egen_buffer.get(alder, 0.0) + uroert_primo.get(alder, 0.0)
        if alder == tabel_start:
            egen += i_plan_indskud
        return profil.likvid_formue + egen + partner

    def _samme_buffer(gl: _Opsparingsskat, ny: _Opsparingsskat) -> bool:
        """Kapitalindkomsten, aktieindkomsten og ASK-afkastet, årene blev regnet med, er inden for
        12 × tolerancen pr. år af dem, bufferen giver, og intet år skifter side af ældrechecks
        formuegrænse. Så ændrer en ny iteration ikke den jævne udbetaling mere end tolerancen — også
        efter blot én iteration med et godt startgæt."""
        for x, y in ((gl.ki, ny.ki), (gl.aktieindkomst, ny.aktieindkomst), (gl.ask_afkast, ny.ask_afkast)):
            if max((abs(y.get(k, 0.0) - x.get(k, 0.0)) for k in y.keys() | x.keys()), default=0.0)                     >= BUFFER_TOLERANCE_KR * 12:
                return False
        formue, nye_formue = gl.formue, ny.formue
        for alder in nye_formue.keys() | formue.keys():
            o = aarets_opslag.get(alder)
            if o is None:
                continue
            graense = o.v("yd.aeldrecheck.formuegraense")
            kalenderaar = foedselsaar + alder
            if (husstandens_formue(alder, kalenderaar, formue) > graense) != (husstandens_formue(alder, kalenderaar, nye_formue) > graense):
                return False
        return True

    def aar_for_aar(bufferen: _Opsparingsskat):
        """Årene for givne kapitalindkomster, aktieindkomster, ASK-afkast og formuer fra bufferen
        (fastpunktet nedenfor)."""
        kapitalindkomst, formue = bufferen.ki, bufferen.formue
        atp_skoennet = False
        mellemskat_aldre: list[int] = []
        aktie_over_aldre: list[int] = []
        aar: list[Aarsresultat] = []

        for alder in range(tabel_start, tabel_slut + 1):
            kalenderaar = foedselsaar + alder
            # 022: civilstanden og partneren i året (enlig fra dødsåret: ingen partner i ydelser og skat).
            gift, aegtefaelle = gift_i(kalenderaar), aegtefaelle_i(kalenderaar)
            personer = 1 + (1 if gift else 0)  # ansøgeren og ægtefællen eller samleveren (LBK 995 § 7)
            partner = profil.partner if gift else None
            o = aarets_opslag.get(alder) or aarets_opslag.setdefault(alder, opslag(alder))
            kommuneskat = o.kommuneskat(profil.kommune)
            kirkeskat = o.kirkeskat(profil.kommune) if profil.folkekirkemedlem else 0.0
            if o.kalenderaar > o.satsaar:
                o.antagelse("satsregulering", satsregulering)
            if alder == tabel_start and bank_foer_udbetaling:
                o.marker("forenkling:opsparing_skat_foer_udbetaling")
            if alder == tabel_start and har_depot:
                o.marker("forenkling:aktieafkast_som_kursgevinst")
            if alder == tabel_start and ask_med_indskud:
                o.marker("forenkling:ask_indskud_lig_saldo")
            if alder == tabel_start and any(x.del_af and x.aarlig_indbetaling > 0 for x in profil.ordninger):
                o.marker("forenkling:opdeling_indbetaling_efter_andel")  # 042
            if alder == tabel_start and not har_loen and alder_nu < fp_alder:
                o.marker("forenkling:ingen_loen")

            # 1. private udbetalinger
            brutto: dict[str, tuple[str, float]] = {}
            engangs = 0.0
            for plan in planer:
                if plan.rater.get(alder):
                    brutto[plan.id] = ("ratepension", plan.rater[alder])
                    o.antagelse("afkast_efter_pal", afkast)
                elif plan.livsvarig and alder >= plan.start:
                    brutto[plan.id] = ("livsvarig", plan.livsvarig)
                    o.antagelse("afkast_efter_pal", afkast)
                    if antagelser.afkast_forloeb:  # livrenten følger det forventede afkast (023a)
                        o.marker("forenkling:livsvarig_uden_aarets_afkast")
                    o.antagelse("livsvarig_horisont_alder", antagelser.livsvarig_horisont_alder)
                elif alder in plan.engangs:
                    engangs += plan.engangs[alder]
            # 022: afdødes rater og livrente er personlig indkomst (PBL § 20) og indgår i indtægtsgrundlaget som
            # anden privat pension (LSP § 29). Efterlevelsespensionen (LSP § 48) er social pension og gør ikke.
            efterladt_aar = profil.efterladt.indkomst_pr_aar.get(kalenderaar, {}) if profil.efterladt else {}
            for type_ in ("efterladt_rate", "efterladt_livrente"):
                if efterladt_aar.get(type_, 0.0) > 0:
                    brutto[type_] = (type_, efterladt_aar[type_])
            privat_s = sum(b for _, b in brutto.values())
            if efterladt_aar.get("efterlevelsespension", 0.0) > 0:
                brutto["efterlevelsespension"] = ("efterlevelsespension", efterladt_aar["efterlevelsespension"])
            if profil.efterladt is not None and kalenderaar == profil.efterladt.doedsaar:
                o.marker("forenkling:efterladt_intet_personfradrag_doedsaar")
                o.marker("forenkling:efterlevelsespension_aarsbasis")
                o.marker("forenkling:efterladt_rater_som_planlagt")
                o.marker("forenkling:efterlevelseshjaelp_ikke_med")
                o.marker("forenkling:efterladt_atp_ophoerer")

            # ATP fra folkepensionsalderen (påvirkes ikke af opsættelse)
            atp_aar = 0.0
            if alder >= fp_alder:
                if profil.atp_aarlig is None:
                    atp_aar = o.v("atp.fallback")
                    o.marker("skoennet_atp")
                    atp_skoennet = True
                else:
                    atp_aar = profil.atp_aarlig * o.reguleringsfaktor
                andel = foerste_andel if alder == fp_alder else 1.0
                if atp_aar * andel > 0:
                    brutto["atp"] = ("atp", atp_aar * andel)

            # Løn (017): AM-bidrag af hele lønnen; pensionsindbetaling til rate og livsvarig fradrages
            # i den personlige indkomst (regnet som arbejdsgiverordning).
            loen_aar = loen_i_aar(alder) * o.reguleringsfaktor
            am = lmf = bidrag = 0.0
            if loen_aar > 0:
                am = loen_aar * o.v("skat.am_bidrag")
                bidrag = min(fradragsberettiget.get(alder, 0.0), loen_aar - am)
                if bidrag > 0:
                    o.marker("forenkling:pensionsindbetaling_som_arbejdsgiverordning")
                if loenseddel:
                    o.marker("forenkling:pensionsprocent_af_bruttoloen")
                lmf = ligningsmaessige_fradrag(loen_aar, alder, fp_alder, o)
                brutto["loen"] = ("loen", loen_aar - am - bidrag)

            # 2.–4. folkepension og tillægsstyrede ydelser
            if partner is not None and partner.pensionist_fra_aar is not None:
                partner_er_pensionist = kalenderaar >= partner.pensionist_fra_aar
            else:
                partner_er_pensionist = (
                    partner is not None and partner_fp_alder is not None
                    and kalenderaar - partner.foedselsdato.year >= partner_fp_alder
                )
            buffer_ki = kapitalindkomst.get(alder, 0.0) + uroert_ki.get(alder, 0.0)
            renter = renteudgifter.get(alder, 0.0)  # 014b
            if renter and alder == tabel_start:
                if any(l.type == "variabel" for b in profil.boliger for l in b.laan):
                    o.marker("forenkling:laan_fast_rente")
                    if antagelser.rentestigning_variabel:
                        o.marker("forenkling:laan_rentestigning_fra_naeste_aar")
                if aegtefaelle:
                    o.marker("forenkling:skattenedslag_ikke_overfoert")
            aktieindkomst = bufferen.aktieindkomst.get(alder, 0.0)
            ask_afkast = bufferen.ask_afkast.get(alder, 0.0) + uroert_ask.get(alder, 0.0)
            # Kun positiv nettokapitalindkomst i indtægtsgrundlaget (LSP § 29, stk. 1, nr. 1; 014b).
            grundlag = indtaegtsgrundlag(
                privat_s, atp_aar, max(0.0, profil.anden_kapitalindkomst + buffer_ki - renter),
                _partner_indkomst(partner, kalenderaar, o), partner_er_pensionist, o,
                aktieindkomst=aktieindkomst,
            )
            tp = 0
            tillaeg_fuldt = 0.0
            formue_primo = formuegraense = None
            if alder >= fp_start:
                andel = foerste_andel if alder == fp_start else 1.0
                brutto["grundbeloeb"] = ("grundbeloeb", o.v("fp.grundbeloeb") * vente * andel)
                regel = tillaegsregel(gift, partner_er_pensionist)
                tillaeg_fuldt = pensionstillaeg(0.0, regel, o) * vente * andel
                tillaeg = pensionstillaeg(grundlag, regel, o) * vente * andel
                if tillaeg > 0:
                    brutto["pensionstillaeg"] = ("pensionstillaeg", tillaeg)
                # Egen løn indgår ikke i pensionstillægget (L 117), men over bundfradraget i den
                # personlige tillægsprocent (017).
                arbejde = max(0.0, loen_aar - o.v("tp.arbejdsindkomst.bundfradrag")) if loen_aar > 0 else 0.0
                tp = tillaegsprocent(grundlag + arbejde, gift, o)
                if alder > fp_start:
                    formue_primo = husstandens_formue(alder, kalenderaar, formue)
                    formuegraense = o.v("yd.aeldrecheck.formuegraense")
                    for navn, beloeb in (("aeldrecheck", aeldrecheck(tp, formue_primo, o)),
                                         ("mediecheck", mediecheck(tp, o))):
                        if beloeb > 0:
                            brutto[navn] = (navn, beloeb)
                if profil.anden_kapitalindkomst > 0:
                    o.marker("forenkling:kapitalindkomst_ikke_beskattet")

            # 5.–6. personlig indkomst og skat
            pi_pr_kilde = {k: b for k, (_, b) in brutto.items()}
            pi = sum(pi_pr_kilde.values())
            overfoert = ekstra_bundfradrag = 0.0
            partner_ki = None
            if aegtefaelle and partner is not None:
                overfoert = partner.uudnyttet_personfradrag_pr_aar.get(kalenderaar, 0.0)
                if kalenderaar in partner.kapitalindkomst_pr_aar:
                    ekstra_bundfradrag = max(0.0, o.v("skat.kapitalindkomst.bundfradrag")
                                             - partner.kapitalindkomst_pr_aar[kalenderaar])
                    partner_ki = partner.kapitalindkomst_pr_aar[kalenderaar]  # 014b: § 6, stk. 3, og § 11
            skat = beregn_skat(pi, kommuneskat, kirkeskat, o, kapitalindkomst=buffer_ki - renter,
                               overfoert_personfradrag=overfoert, ekstra_ki_bundfradrag=ekstra_bundfradrag,
                               ligningsmaessige_fradrag=lmf, partner_kapitalindkomst=partner_ki)
            skat_pi = skat.total - skat.skat_kapitalindkomst
            andele = fordel(skat_pi, pi_pr_kilde)
            kilder = tuple(
                # Løn: brutto er lønnen efter pensionsindbetaling, skatten omfatter AM-bidraget.
                Indkomstkilde(k, type_, b + am, andele[k] + am, b - andele[k]) if k == "loen"
                else Indkomstkilde(k, type_, b, andele[k], b - andele[k])
                for k, (type_, b) in brutto.items()
            )
            netto = pi - skat_pi
            # 014f: boligydelse til en lejer, når husstanden modtager folkepension (LBK 995 §§ 2, 8, 21). Den er
            # skattefri (LL § 7 F) og en indtægt i det faste beløb. Indkomsten er husstandens uden ældrecheck og
            # mediecheck (§ 8, stk. 1) og med formuetillæg (§ 8 a).
            if alder in leje and (alder >= fp_start or partner_er_pensionist):
                husleje_aar, areal, andel_leje = leje[alder]
                if alder == tabel_start:
                    o.marker("forenkling:boligydelse_husleje_uden_forbrug")
                    o.marker("forenkling:boligydelse_formue_likvid")
                p_ind = _partner_indkomst(partner, kalenderaar, o)
                husstand = (pi - sum(pi_pr_kilde.get(k, 0.0) for k in ("aeldrecheck", "mediecheck"))
                            + max(0.0, profil.anden_kapitalindkomst + buffer_ki - renter) + aktieindkomst
                            + (p_ind.am_pligtig_arbejdsindkomst * (1 - o.v("skat.am_bidrag")) + p_ind.oevrig_indkomst
                               if p_ind else 0.0)
                            + formuetillaeg(husstandens_formue(alder, kalenderaar, formue), o))
                y = boligydelse(boligudgift(husleje_aar, areal, personer, o), husstand, o) * andel_leje
                if alder == fp_start and not partner_er_pensionist:
                    y *= foerste_andel
                if y > 0:
                    kilder = (*kilder, Indkomstkilde("boligydelse", "boligydelse", y, 0.0, y))
                    netto += y
            # Aktieindkomst (PSL § 8 a) beskattes særskilt; en ægtefælles uudnyttede
            # progressionsgrænse forhøjer grænsen (stk. 4). ASK-afkastet lagerbeskattes (013b).
            skat_aktier = skat_ask = 0.0
            if aktieindkomst > 0:
                graense = o.v("skat.aktieindkomst.progressionsgraense")
                ekstra = 0.0
                if aegtefaelle and partner is not None and kalenderaar in partner.aktieindkomst_pr_aar:
                    ekstra = max(0.0, graense - partner.aktieindkomst_pr_aar[kalenderaar])
                skat_aktier = aktieindkomst_skat(aktieindkomst, o, ekstra)
                if aktieindkomst > graense + min(ekstra, graense):
                    aktie_over_aldre.append(alder)
            if ask_afkast > 0:
                skat_ask = ask_skat(ask_afkast, o)
            aar_frem = kalenderaar - beregningsdato.year
            realfaktor = 1 / (1 + o.antagelse("inflation", antagelser.inflation)) ** aar_frem
            netto_real = netto * realfaktor

            if pi > o.v("skat.mellemskat.graense"):
                mellemskat_aldre.append(alder)

            aar.append(Aarsresultat(
                alder=alder, kalenderaar=kalenderaar, kilder=kilder, personlig_indkomst=pi,
                skat_i_alt=skat_pi + am, indtaegtsgrundlag=grundlag, tillaegsprocent=tp,
                netto_i_alt=netto, netto_real=netto_real, realfaktor=realfaktor, engangsbeloeb_netto=engangs,
                sporing=tuple(o.brugt), flag=tuple(o.flag),
                kapitalindkomst=buffer_ki, skat_kapitalindkomst=skat.skat_kapitalindkomst,
                uudnyttet_personfradrag=skat.uudnyttet_personfradrag,
                detaljer=Aarsdetaljer(
                    skat=SkatDetaljer(**skat.fordeling), am_bidrag=am, ligningsmaessige_fradrag=lmf,
                    pensionsindbetaling=bidrag, pensionstillaeg_foer_modregning=tillaeg_fuldt,
                    formue_primo=formue_primo, formuegraense=formuegraense,
                ),
                aktieindkomst=aktieindkomst, skat_aktieindkomst=skat_aktier, skat_aktiesparekonto=skat_ask,
                indskud_opsparing=indskud_i_alt.get(alder, 0.0), renteudgifter=renter,
            ))
            samlet.overtag(o)
        return aar, mellemskat_aldre, atp_skoennet, aktie_over_aldre

    # ── 3b. Bufferen: kapitalindkomst og formue (feature 009) ────────────────
    # Bufferen (engangsbeløb uden for pension) giver kapitalindkomst og formue, som påvirker skat,
    # pensionstillæg og ældrecheck — og dermed den jævne udbetaling og bufferen selv. Det løses
    # deterministisk ved fastpunkt-iteration med et fast loft.
    engangs_bank: dict[int, float] = {}   # engangsbeløb fra ordninger: bufferens banklag
    for p_ in planer:
        if p_.i_buffer:
            for alder, beloeb in p_.engangs.items():
                engangs_bank[alder] = engangs_bank.get(alder, 0.0) + beloeb
    for alder, beloeb in salg.plan.items():  # 014c: provenu og køb fra første udbetalingsår
        if alder >= tabel_start:
            engangs_bank[alder] = engangs_bank.get(alder, 0.0) + beloeb
    if profil.efterladt is not None and profil.efterladt.arv:
        # 022: arven fra afdøde kommer i bufferen i dødsåret; før tabellens første år vokser den med bufferens rente.
        doed = profil.efterladt.doedsaar - foedselsaar
        arv = profil.efterladt.arv
        for a_ in range(doed, tabel_start):
            arv *= 1 + rente_i(a_)
        engangs_bank[max(doed, tabel_start)] = engangs_bank.get(max(doed, tabel_start), 0.0) + arv
    engangs_i_buffer = dict(engangs_bank)
    for alder, lag in indskud_plan.items():
        engangs_i_buffer[alder] = engangs_i_buffer.get(alder, 0.0) + lag.total

    def opsparingsskat(jaevn: JaevnUdbetaling | None) -> _Opsparingsskat:
        return _lag_forloeb(jaevn, engangs_bank, indskud_plan, rente_i, rente_buffer > 0, antagelser.traekraekkefoelge)

    forbrug = antagelser.forbrugsprofil

    def vaegt(raekker: Sequence[Aarsresultat]) -> list[float] | None:
        """Forbrugsprofilens vægt pr. række (033). Båndene regnes fra stopalderen, i en husstand fra
        det fælles startår; uden profil er forløbet fladt."""
        if not forbrug.procenter:
            return None
        if forbrug.start_kalenderaar is None:
            start, aldre = stop, [a.alder for a in raekker]
        else:
            start = forbrug.start_alder
            aldre = [a.kalenderaar - forbrug.start_kalenderaar + start for a in raekker]
        pr_alder = vaegte(forbrug.procenter, start, aldre)
        return [pr_alder[x] for x in aldre]

    def rest_slut() -> float:
        """Resten ved planens slutning (040) nominelt ved udgangen af planens sidste år; i dagens kroner som
        opsparingsgrafen (`FormueAar.realfaktor`)."""
        if not antagelser.rest_ved_plan_slut:
            return 0.0
        return antagelser.rest_ved_plan_slut * (1 + antagelser.inflation) ** (jaevn_til - alder_nu)

    def i_planen(raekker: Sequence[Aarsresultat]) -> int:
        return sum(1 for a in raekker if a.alder <= jaevn_til)

    def udjaevn(aar: list[Aarsresultat]) -> JaevnUdbetaling | None:
        """Udjævning fra `jaevn_fra` (017). Årene før (arbejdsår) udjævnes ikke: det faste beløb er
        årets nettoindkomst, og opsparing i planen og engangsbeløb samles i bufferen, vokser med
        renten og indsættes ved stopalderen."""
        # 022: efter et dødsfald lægges planen om fra dødsåret; årene før har hovedtallets faste beløb.
        doed = profil.efterladt.doedsaar - foedselsaar if profil.efterladt else None
        ny_fra = max(jaevn_fra, doed) if doed is not None else jaevn_fra
        foer = [a for a in aar if a.alder < ny_fra]
        if not foer:
            return beregn_jaevn(tuple(aar), engangs_i_buffer, [rente_i(a.alder) for a in aar], antagelser.inflation,
                                beregningsdato.year, vaegt(aar), rest_slut(), i_planen(aar))
        engangs = dict(engangs_i_buffer)
        b = 0.0
        foer_aar = []
        for a in foer:
            normal = a.disponibel
            ind = engangs.pop(a.alder, 0.0)
            fast = normal
            if a.alder >= jaevn_fra:  # 022: hovedtallets faste beløb; bufferen fører forskellen
                fast = profil.efterladt.fast_foer.get(a.kalenderaar, normal)
            b = max(0.0, (b + ind + normal - fast) * (1 + rente_i(a.alder)))
            foer_aar.append(JaevnAar(alder=a.alder, jaevn=fast, normal=normal, fra_buffer=max(0.0, fast - normal),
                                     til_buffer=max(0.0, normal - fast), buffer_rest=b, ind_buffer=ind))
        engangs[ny_fra] = engangs.get(ny_fra, 0.0) + b
        efter = tuple(a for a in aar if a.alder >= ny_fra)
        j = beregn_jaevn(efter, engangs, [rente_i(a.alder) for a in efter], antagelser.inflation, beregningsdato.year,
                         vaegt(efter), rest_slut(), i_planen(efter))
        # Saldoen fra arbejdsårene føres videre ved stopalderen; den er ikke nye penge i bufferen (029).
        foerste = replace(j.aar[0], ind_buffer=j.aar[0].ind_buffer - b)
        return JaevnUdbetaling(j.niveau_foerste_aar, j.niveau_real, tuple(foer_aar) + (foerste,) + j.aar[1:])
    # Stopkriterium: den jævne udbetaling ændrer sig i intet år mere end BUFFER_TOLERANCE_KR om
    # måneden fra én iteration til den næste (hovedtallet vises afrundet til 100 kr.).
    tilstand = opsparingsskat(buffer_start.jaevn) if buffer_start else _Opsparingsskat()
    forrige: list[float] | None = None
    iteration = 0
    konvergeret = False
    while True:
        iteration += 1
        aar, mellemskat_aldre, atp_skoennet, aktie_over_aldre = aar_for_aar(tilstand)
        jaevn = udjaevn(aar)
        niveauer = [j.jaevn for j in jaevn.aar] if jaevn else []
        ny = opsparingsskat(jaevn)
        if ny == tilstand or _samme_buffer(tilstand, ny) or (
                forrige is not None and len(forrige) == len(niveauer)
                and max((abs(x - y) for x, y in zip(niveauer, forrige)), default=0.0) < BUFFER_TOLERANCE_KR * 12):
            konvergeret = True
            break
        if iteration >= BUFFER_MAKS_ITERATIONER:
            break
        tilstand, forrige = ny, niveauer

    # ── 3c. Boligskatter (feature 014a) ──────────────────────────────────────
    # Kun oplysning: skatterne lægges på årene, men ændrer ikke det disponible beløb eller udjævningen
    # (FR-007). Optimeringen trækker dem fra sit mål. Regnes fra i dag, så den indefrosne gæld er med fra
    # start, også i år før tabellen.
    if profil.boliger:
        aar, prisudvikling = _med_boliger(profil, aar, alder_nu, tabel_slut, fp_alder,
                                          partner_fp_alder if aegtefaelle else None, antagelser, aarets_opslag,
                                          opslag, samlet, laaneplaner, salg)
        # 014e: historisk prisudvikling er et aktivt valg med advarsel; et område med få handler også.
        if prisudvikling:
            advarsler.append(Advarsel(
                "BOLIGPRIS_HISTORIK",
                "Din boligs værdi følger den historiske udvikling i dit område, men kun halvt: priserne steg "
                "kraftigt efter 1993, blandt andet fordi renten faldt. Det kan ikke gentages på samme måde.",
                registerposter=("boligpriser.ej56", "boligpriser.pris8")))
            for bolig in profil.boliger:
                p = prisudvikling.get(bolig.id)   # 014g: andre lande end Danmark og Sverige følger inflationen
                if p and p.aarsag == "ikke_pr_laen":
                    advarsler.append(Advarsel(
                        "BOLIGPRIS_FAA_HANDLER",
                        f"SCB opgør ikke priserne på fritidshuse for dit län. Til {bolig.navn or bolig.id} bruger vi "
                        f"i stedet priserne for {p.omraade_navn}. Usikkerheden er stor."))
                elif p and p.aarsag:
                    omraade = "dit län" if p.land == SVERIGE else "din landsdel"
                    advarsler.append(Advarsel(
                        "BOLIGPRIS_FAA_HANDLER",
                        f"Der er for få handler i {omraade} til {bolig.navn or bolig.id}. Vi bruger i stedet "
                        f"priserne for {p.omraade_navn}. Usikkerheden er stor."))
        # 014c: salg og køb. Konsekvenserne vises som advarsler ved boligen (US4, FR-008).
        def aeldrecheck_i(alder: int) -> float:
            a = next((x for x in aar if x.alder == alder), None)
            return sum(k.brutto for k in a.kilder if k.type == "aeldrecheck") if a else 0.0

        koeber = any(b.koebsaar for b in profil.boliger)
        for bolig in profil.boliger:
            if bolig.id not in salg.provenu:
                continue
            navn = bolig.navn or bolig.id
            salgsalder = bolig.salgsaar - foedselsaar
            if bolig.anvendelse == "fritid":
                advarsler.append(Advarsel(
                    "SALG_FRITIDSBOLIG_SKAT",
                    f"Sælger du {navn} med gevinst, skal du som udgangspunkt betale skat af gevinsten, fordi det er en "
                    "fritidsbolig. Den skat har vi ikke regnet med. Det gælder ikke din helårsbolig, hvor gevinsten "
                    "er skattefri."))
            if salg.provenu[bolig.id] < 0:
                advarsler.append(Advarsel(
                    "SALG_GAELD_STOERRE",
                    f"Når du sælger {navn}, er gælden større end det, du får for boligen. Forskellen skal betales af "
                    "din opsparing."))
            # Provenuet indgår året efter salget og tæller i formuen pr. 1. januar året efter igen (§ 72 d).
            provenu_alder = salgsalder + 1
            formue_alder = provenu_alder + 1
            if aeldrecheck_i(salgsalder) > 0 and any(aeldrecheck_i(x) == 0 for x in (provenu_alder, formue_alder)
                                                     if any(a.alder == x for a in aar)):
                advarsler.append(Advarsel(
                    "SALG_AELDRECHECK",
                    f"Efter salget af {navn} har du mere i formue. Så mister du ældrechecken, fordi formuen er over "
                    "grænsen.", registerposter=("yd.aeldrecheck.formuegraense",)))
            if bolig.erhvervet_senest_1998 and koeber:
                advarsler.append(Advarsel(
                    "SALG_1998_MISTES",
                    f"{navn} giver et nedslag i ejendomsværdiskatten, fordi du har ejet den siden 1998. Nedslaget følger "
                    "ikke med til den bolig, du køber."))
        # 014g: boliger i udlandet. Grundlaget er borgerens tal fra forskudsopgørelsen; DBO-fritagelsen er et
        # aktivt valg, som borgeren skal kunne stå inde for.
        for bolig in profil.boliger:
            if bolig.land == DANMARK:
                continue
            navn = bolig.navn or bolig.id
            advarsler.append(Advarsel(
                "UDLAND_GRUNDLAG",
                f"Den danske ejendomsværdiskat af {navn} regner vi af det grundlag, du har skrevet. Det er "
                "handelsværdien på et fast tidspunkt og står på din forskudsopgørelse. Skattestyrelsen flytter "
                "tidspunktet hvert andet år. Vi lader grundlaget følge inflationen.",
                registerposter=("ejendom.evs.sats",)))
            if bolig.dbo_fritaget:
                advarsler.append(Advarsel(
                    "UDLAND_DBO",
                    f"Du har skrevet, at {navn} er fritaget for dansk ejendomsværdiskat efter en "
                    "dobbeltbeskatningsoverenskomst. Det gælder kun i bestemte lande og på bestemte betingelser, "
                    "fx i Frankrig for boliger købt før 29. november 2007. Tjek det på skat.dk."))
        # 014b: afdragsfrihed, der slutter efter, at det faste beløb begynder, med ydelsen før og efter.
        for bolig in profil.boliger:
            for laan in bolig.laan:
                if laan.afdragsfri_til_aar is None:
                    continue
                slut = laan.afdragsfri_til_aar - foedselsaar
                plan = laaneplaner[bolig.id + "#" + laan.id]
                if slut < jaevn_fra or slut + 1 not in plan:
                    continue
                inf = 1 + antagelser.inflation
                foer = plan[slut].ydelse * bolig.andel_i(foedselsaar + slut) / inf ** (slut - alder_nu) / 12
                efter = plan[slut + 1].ydelse * bolig.andel_i(foedselsaar + slut + 1) / inf ** (slut + 1 - alder_nu) / 12
                advarsler.append(Advarsel(
                    "AFDRAGSFRIHED_UDLOEBER",
                    f"Afdragsfriheden på dit lån i {bolig.navn or bolig.id} slutter, når du er {slut}. Din ydelse "
                    f"stiger fra ca. {_kr(foer)} til ca. {_kr(efter)} kr. om måneden (i dagens kroner).",
                    aldre=(slut + 1, slut + 1),
                ))
        # 014d: lån i friværdien er information, ikke rådgivning (US7 scenarie 3).
        if any(l.optaget_aar is not None for b in profil.boliger for l in b.laan):
            advarsler.append(Advarsel(
                "FRIVAERDI_FORBEHOLD",
                "Lånet i din friværdi er information, ikke rådgivning. Tjek vilkårene hos dit realkreditinstitut eller "
                "din bank. Om du kan få lånet, afhænger af din indkomst og formue. Gælden og renterne bliver trukket "
                "fra friværdien og dermed fra det, der er tilbage til arven.",
                registerposter=("bolig.belaaning.nedsparing",)))
        # 014i: en omlægning er information, ikke rådgivning (FR-009, research-014i R801).
        if any(l.omlaegning_aar is not None for b in profil.boliger for l in b.laan):
            advarsler.append(Advarsel(
                "OMLAEGNING_FORBEHOLD",
                "Omlægningen af dit lån er information, ikke rådgivning. Den kræver godkendelse hos dit "
                "realkreditinstitut. Vi regner med samme rente og bidrag som i dag og uden gebyrer og kurtage. "
                "Efter de afdragsfrie år stiger ydelsen.",
                registerposter=("bolig.realkredit.afdragsfri_maks_aar", "bolig.realkredit.loebetid_maks_aar")))
        # 014f: boligydelsen regnes kun for lejere fra folkepensionen (beslutning 4).
        if any(b.husleje_maaned and b.anvendelse == "helaar" for b in profil.boliger):
            advarsler.append(Advarsel(
                "BOLIGYDELSE_FORBEHOLD",
                "Vi regner boligydelse til din husleje fra det år, du får folkepension. Før folkepensionen kan du "
                "måske få boligsikring. Den har vi ikke regnet med. Søg boligstøtte hos Udbetaling Danmark på "
                "borger.dk.", registerposter=("boligydelse.indkomstgraense",)))
        # 014h: andelsboligen (research-014h R702–R704a).
        if any(b.type == "andel" for b in profil.boliger):
            advarsler.append(Advarsel(
                "ANDEL_FORBEHOLD",
                "Vi regner med, at boligafgiften og andelens værdi følger priserne. Foreningens økonomi kan ændre "
                "dem. Se foreningens regnskab. Boligydelse til en andelsbolig gives som lån. Den har vi ikke "
                "regnet med.", registerposter=("boligydelse.indkomstgraense",)))
        # Oplysning, ikke fejl: rabat og indefrysning kan ikke regnes af kernen (research R003, R005).
        uden_rabat = [b.navn or b.id for b in profil.boliger if b.skatterabat is None and b.type not in ("leje", "andel")]
        if uden_rabat:
            advarsler.append(Advarsel(
                "BOLIG_RABAT_UKENDT",
                f"Vi har regnet uden skatterabat for {', '.join(uden_rabat)}. Ejede du boligen før 2024, har du "
                "måske en rabat på boligskatten. Den står på din forskudsopgørelse.",
            ))
        uden_frys = [b.navn or b.id for b in profil.boliger if b.indefrysning_aar is None and b.type not in ("leje", "andel")]
        if uden_frys:
            advarsler.append(Advarsel(
                "BOLIG_INDEFRYSNING_UKENDT",
                f"Vi har regnet uden indefrysning for {', '.join(uden_frys)}. Stiger din boligskat, låner staten "
                "dig normalt stigningen, til du sælger. Beløbet står på din forskudsopgørelse.",
            ))
        # 014k: de gamle lån er rentefri, til Skattestyrelsen overtager dem (ESL §§ 66–68, § 83, stk. 3; research-014v R1005).
        gamle = [b.navn or b.id for b in profil.boliger if (b.indefrosset_gaeld_gammel or 0) > 0]
        if gamle:
            advarsler.append(Advarsel(
                "BOLIG_GAMLE_LAAN_RENTE",
                f"Dine gamle lån til grundskyld fra før 2024 ({', '.join(gamle)}) er uden rente i dag. Vi har regnet "
                "uden rente. Når Skattestyrelsen overtager lånene, kommer der rente på, og gælden vokser.", registerposter=("ejendom.indefrysning.rente_gammel",)))
        for bolig in profil.boliger:
            ingen_fri = next((x for x in aar for b in x.boliger if b.bolig_id == bolig.id and b.pensionistlaan_stoppet),
                             None)
            if bolig.pensionistlaan and ingen_fri is not None:
                advarsler.append(Advarsel(
                    "BOLIG_PENSIONISTLAAN_STOPPER",
                    f"Fra du er {ingen_fri.alder} år, er der ikke friværdi nok i {bolig.navn or bolig.id} til flere "
                    "pensionistlån. Så skal du selv betale grundskylden igen.",
                    aldre=(ingen_fri.alder, ingen_fri.alder), registerposter=("ejendom.pensionistlaan.rente",)))

    # Forbrugsprofilens bånd i personens egne aldre (033): fra stopalderen, i en husstand fra det fælles
    # startår (forskudt med aldersforskellen).
    if forbrug.start_kalenderaar is None:
        forbrug_baand = baand(stop, tabel_slut)
    else:
        forskyd = forbrug.start_kalenderaar - profil.foedselsdato.year - forbrug.start_alder
        forbrug_baand = tuple((fra + forskyd, til + forskyd)
                              for fra, til in baand(forbrug.start_alder, tabel_slut - forskyd))
    if any(x != 1.0 for x in forbrug.procenter):
        # Hvert skift i profilen; første bånd kun, når det ikke er 100 % (033b: op, ned og 0 %).
        procent = list(forbrug.procenter) + [forbrug.procenter[-1]] * len(forbrug_baand)
        trin = [f"{round(procent[i] * 100)} % fra {fra}" for i, (fra, _) in enumerate(forbrug_baand)
                if procent[i] != (procent[i - 1] if i > 0 else 1.0)]
        advarsler.append(Advarsel(
            "FORBRUGSPROFIL",
            "Du har valgt din egen fordeling over tid: " + ", ".join(trin)
            + " af det faste beløb. Det er dit eget valg, ikke en regel.",
        ))

    # ── 4. Advarsler ─────────────────────────────────────────────────────────
    for fra, til in _intervaller(mellemskat_aldre):
        advarsler.append(Advarsel(
            "MELLEMSKAT_INTERVAL",
            f"Som {fra}–{til}-årig er din personlige indkomst over mellemskattegrænsen. "
            "Hver ekstra krone beskattes derfor hårdere.",
            aldre=(fra, til), registerposter=("skat.mellemskat.graense",),
        ))
    if atp_skoennet:
        advarsler.append(Advarsel(
            "ATP_SKOENNET",
            "Din ATP er ikke oplyst. Vi har brugt ATP's gennemsnitlige udbetaling.",
            registerposter=("atp.fallback",),
        ))
    for ordning in profil.ordninger:
        if ordning.oprettet is None and ordning.tidligste_udbetalingsalder is None:
            tidligste, _ = tidligste_udbetalingsalder(profil.foedselsdato, None, fp_alder, samlet)
            if ordning.udbetaling_start_alder < tidligste:
                advarsler.append(Advarsel(
                    "UDBETALING_FOER_LOVLIG_ALDER",
                    f"Vi kender ikke oprettelsesdatoen for '{ordning.id}'. Afhængigt af den kan "
                    f"ordningen tidligst udbetales som {tidligste:g}-årig — tjek med dit pensionsselskab.",
                    registerposter=("ordning.udbetalingsalder.fra_2018",),
                ))
    if opsaettelse > 0:
        advarsler.append(Advarsel(
            "750_TIMER",
            "Opsat folkepension kræver, at du arbejder mindst 750 timer om året i opsættelsesperioden.",
            registerposter=("opsat.maks_aar",),
        ))
        advarsler.append(Advarsel(
            "OPSAT_ANDRE_FORMER",
            "Ventetillægget er regnet som et livsvarigt tillæg. Du kan også vælge et forhøjet tillæg i "
            "10 år eller et engangsbeløb — det er ikke beregnet her.",
        ))

    # ── 5. Jævn udbetaling (US7) og bufferen (009) ───────────────────────────
    if any(a.kapitalindkomst > 0 for a in aar):
        advarsler.append(Advarsel(
            "BUFFER_SOM_OPSPARING",
            "Den jævne udbetaling forudsætter, at engangsbeløb og overskud placeres som opsparing uden "
            "for pension (bank eller obligationer) med samme afkast før skat som din pension. Afkastet er "
            "regnet som kapitalindkomst: det beskattes, nedsætter pensionstillægget, og opsparingen tæller "
            "med i ældrechecks formuegrænse.",
            registerposter=("pal.sats", "skat.kapitalindkomst.bundfradrag", "yd.aeldrecheck.formuegraense"),
        ))
    for fra, til in _intervaller(aktie_over_aldre):
        advarsler.append(Advarsel(
            "AKTIEINDKOMST_OVER_GRAENSE",
            f"Som {fra}–{til}-årig sælger du så mange aktier, at gevinsten er over progressionsgrænsen "
            "for aktieindkomst. Gevinsten over grænsen beskattes hårdere. Det kan betale sig at sprede "
            "salget over flere år.",
            aldre=(fra, til),
            registerposter=("skat.aktieindkomst.progressionsgraense", "skat.aktieindkomst.sats_hoej"),
        ))
    if aldersopsparing_over_loft is not None:
        advarsler.append(Advarsel(
            "ALDERSOPSPARING_OVER_LOFT",
            f"Din indbetaling til aldersopsparing er over loftet som {aldersopsparing_over_loft}-årig. Vi har kun "
            "regnet med det, du må indbetale.",
            registerposter=("ordning.aldersopsparing.indbetalingsloft",
                            "ordning.aldersopsparing.indbetalingsloft_forhoejet"),
        ))
    if ask_over_loft is not None:
        advarsler.append(Advarsel(
            "ASK_OVER_LOFT",
            f"Dine indskud på aktiesparekontoen når loftet som {ask_over_loft}-årig. Det overskydende er "
            "regnet som indskud i frit depot.",
            registerposter=("ask.indskudsloft",),
        ))
    if bank_foer_udbetaling:
        advarsler.append(Advarsel(
            "OPSPARING_FOER_UDBETALING",
            f"Din opsparing uden for pension er regnet til at vokse med afkastet frem til første "
            f"udbetaling som {tabel_start}-årig. Skatten af afkastet i de år betales af din løn og er "
            "ikke regnet med.",
            registerposter=("pal.sats",),
        ))
    if har_loen and jaevn is not None:
        hul = [j.alder for j in jaevn.aar if j.alder >= jaevn_fra and j.jaevn < BUFFER_TOLERANCE_KR * 12]
        for fra, til in _intervaller(hul):
            advarsler.append(Advarsel(
                "INDKOMSTHUL",
                f"Fra du stopper med at arbejde, har du ingen indkomst som {fra}–{til}-årig. Du kan "
                "bruge opsparing uden for pension, begynde en udbetaling tidligere eller stoppe senere.",
                aldre=(fra, til),
            ))
    if jaevn is not None and aar and aar[-1].alder > jaevn_til:
        sidste_rate = max((max(p.rater) for p in planer if p.rater), default=0)
        hvad = (f"Din ratepension udbetales til og med {sidste_rate} år" if sidste_rate > jaevn_til
                else "Folkepensionen begynder først")
        advarsler.append(Advarsel(
            "UDBETALING_EFTER_PLAN",
            f"{hvad}, efter planens slutning som {jaevn_til}-årig. Din øvrige opsparing er regnet brugt op som "
            f"{jaevn_til}-årig. I årene efter er indkomsten det, der udbetales det år. Vil du have pengene "
            "fordelt jævnt over flere år, kan du vælge en senere slutalder.",
            aldre=(jaevn_til + 1, aar[-1].alder),
        ))
    if antagelser.rest_ved_plan_slut and jaevn is not None and aar:
        # 040: borgerens eget valg. Beløbet står i opsparingen uden for pension, så det er efter skat.
        samlet.antagelse("rest_ved_plan_slut", antagelser.rest_ved_plan_slut)
        slut_alder = min(jaevn_til, aar[-1].alder)
        advarsler.append(Advarsel(
            "REST_VED_PLAN_SLUT",
            f"Du har valgt at have {_kr(antagelser.rest_ved_plan_slut)} kr. tilbage som {slut_alder}-årig, i dagens "
            "kroner. Det er dit eget valg. Beløbet står i din opsparing uden for pension.",
        ))
        ved_slut = next(j for j in jaevn.aar if j.alder == slut_alder)
        naaet = max(0.0, ved_slut.buffer_rest) / (1 + antagelser.inflation) ** (slut_alder - alder_nu)
        if naaet < antagelser.rest_ved_plan_slut - BUFFER_TOLERANCE_KR * 12:
            advarsler.append(Advarsel(
                "REST_IKKE_MULIG",
                f"Din opsparing kan ikke nå {_kr(antagelser.rest_ved_plan_slut)} kr. som {slut_alder}-årig. "
                f"Der står ca. {_kr(naaet)} kr. tilbage.",
            ))
    if not konvergeret:
        advarsler.append(Advarsel(
            "BUFFER_IKKE_KONVERGERET",
            "Bufferens kapitalindkomst og formue kunne ikke regnes helt præcist (fx fordi formuen ligger "
            "tæt på ældrechecks formuegrænse). Tallene kan afvige lidt.",
        ))

    aldre_i_tabel = {a.alder for a in aar}
    engangsbeloeb = tuple(
        Engangsbeloeb(plan.id, plan.type, alder, beloeb, plan.i_buffer)
        for plan in planer for alder, beloeb in sorted(plan.engangs.items()) if beloeb and alder in aldre_i_tabel
    )
    return Fremskrivning(
        satsaar=satsaar, beregningsdato=beregningsdato, folkepensionsalder=fp_alder,
        aar=tuple(aar), advarsler=tuple(advarsler), antagelser=antagelser,
        sporing_samlet=tuple(samlet.brugt), jaevn=jaevn, engangsbeloeb=engangsbeloeb,
        buffer_iterationer=iteration,
        formue=_formue(alder_nu, tabel_start, aar, jaevn, plan_foer_ultimo, uroert_ultimo,
                       1 + antagelser.inflation),
        formue_start=i_plan_start + uroert_start,
        jaevn_fra_alder=jaevn_fra,
        jaevn_til_alder=min(jaevn_til, aar[-1].alder) if aar else None,
        forbrug_baand=forbrug_baand,
        prisudvikling=prisudvikling if profil.boliger else {},
        boligvaluta={b.id: b.valuta for b in profil.boliger if b.valuta != "DKK"},
        saldo_primo=saldo_primo,
    )


def _leje_pr_alder(profil: Pensionsprofil, alder_nu: int, tabel_slut: int,
                   inflation: float) -> dict[int, tuple[float, float | None, float]]:
    """Husstandens husleje for helårsboligen pr. alder (014f): hele årets leje i årets kroner, areal og profilens
    andel. En lejebolig fra i dag; leje efter salget af helårsboligen fra året efter (014c)."""
    foedselsaar = profil.foedselsdato.year
    ud: dict[int, tuple[float, float | None, float]] = {}
    for bolig in profil.boliger:
        if not bolig.husleje_maaned or bolig.anvendelse != "helaar":
            continue
        fra = alder_nu if bolig.type == "leje" else bolig.salgsaar - foedselsaar + 1
        for alder in range(max(fra, alder_nu), tabel_slut + 1):
            ud[alder] = (bolig.husleje_maaned * 12 * (1 + inflation) ** (alder - alder_nu), bolig.areal_m2,
                         bolig.andel_i(foedselsaar + alder))
    return ud


def _boligperiode(bolig, foedselsaar: int, alder_nu: int, tabel_slut: int) -> tuple[int, int]:
    """Første og sidste alder, boligen ejes (014c): fra købsåret (ellers i dag) til og med salgsåret."""
    start = max(alder_nu, bolig.koebsaar - foedselsaar) if bolig.koebsaar else alder_nu
    slut = min(tabel_slut, bolig.salgsaar - foedselsaar) if bolig.salgsaar else tabel_slut
    return start, slut


def _prisforloeb(bolig, profil: Pensionsprofil, antagelser: Antagelser, samlet: Regelopslag):
    """Områdets prisudvikling (014e; Danmark og Sverige, 014g) og hele boligens værdi t år fra i dag pr. niveau.
    Andre lande og andelsboliger følger inflationen. Udgangspunktet er borgerens skøn, ellers købsprisen for en
    købt bolig (014c), ellers ejendomsværdien. For Sverige måles den reale vækst mod svensk KPI, mens værdien
    regnes om med fast kurs og den valgte inflation (forenkling `udland_svensk_real_vaekst`)."""
    p = None
    if antagelser.boligpris == "historisk" and bolig.type != "andel":
        if bolig.land == DANMARK:
            p = boligpris.prisudvikling(bolig.kommune or profil.kommune, bolig.type, antagelser.boligpris_vindue, samlet)
        elif bolig.land == SVERIGE:
            p = boligpris.prisudvikling_se(bolig.laen, bolig.type, antagelser.boligpris_vindue, samlet)
    real = (lambda t, niveau: boligpris.vaekstfaktor(p, t, niveau)) if p else (lambda t, niveau: 1.0)
    kurs = samlet.valutakurs(bolig.valuta)
    grund = (bolig.vaerdi * kurs if bolig.vaerdi is not None
             else bolig.koebspris * kurs if bolig.koebspris is not None else bolig.ejendomsvaerdi)
    return p, real, lambda t, niveau: grund * (1 + antagelser.inflation) ** t * real(t, niveau)


@dataclass
class _Salg:
    """Salg og køb (014c): hele boligens provenu i salgsåret og det, købet koster af opsparingen i købsåret,
    og pr. alder ind- og udbetalinger med ejerandelen i opsparingen i planen og den urørte."""
    provenu: dict[str, float] = field(default_factory=dict)
    koeb: dict[str, float] = field(default_factory=dict)
    plan: dict[int, float] = field(default_factory=dict)
    uroert: dict[int, float] = field(default_factory=dict)
    forud: bool = False      # den indefrosne gæld ved salget er fra forudberegningen (forenkling)


def _boligsalg(profil: Pensionsprofil, alder_nu: int, tabel_slut: int, laaneplaner: dict[str, dict[int, LaanAar]],
               antagelser: Antagelser, aarets_opslag: dict[int, Regelopslag], opslag: Callable[[int], Regelopslag],
               samlet: Regelopslag, pensionist: Callable[[int], bool] = lambda alder: False) -> _Salg:
    """Provenu og køb (014c, research-014c R402–R403). Salget sker ved salgsårets udgang, og provenuet indgår
    året efter. Købet betales i købsåret af opsparingen i planen; nye lån optages ved købet. Beløb for
    fremtiden er i dagens kroner og fremskrives med inflationen."""
    foedselsaar = profil.foedselsdato.year
    inflation = antagelser.inflation
    salg = _Salg()

    def aarets(alder: int) -> Regelopslag:
        return aarets_opslag.get(alder) or aarets_opslag.setdefault(alder, opslag(alder))

    for bolig in profil.boliger:
        start, slut = _boligperiode(bolig, foedselsaar, alder_nu, tabel_slut)
        kurs = samlet.valutakurs(bolig.valuta)
        if bolig.koebsaar and start == bolig.koebsaar - foedselsaar <= tabel_slut:
            o, f = aarets(start), (1 + inflation) ** (start - alder_nu)
            pris = bolig.koebspris * kurs * f
            laan = [l.restgaeld * kurs * f for l in bolig.laan if l.optaget_aar is None]
            afgift = (sum(pantafgift(x, o) for x in laan) if bolig.type == "andel"   # 014h: intet skøde (R703)
                      else koebsomkostninger(pris, laan, o) if bolig.land == DANMARK else 0.0)
            salg.koeb[bolig.id] = pris + afgift - sum(laan)
            salg.plan[start] = salg.plan.get(start, 0.0) - salg.koeb[bolig.id] * bolig.andel_i(foedselsaar + start)
        if bolig.salgsaar and bolig.salgsaar - foedselsaar <= tabel_slut:
            o, t = aarets(slut), slut - alder_nu
            _, real, vaerdi = _prisforloeb(bolig, profil, antagelser, samlet)
            f = (1 + inflation) ** t
            pris = bolig.salgspris * kurs * f if bolig.salgspris is not None else vaerdi(t, "forventet")
            omk = salgsomkostninger(pris, bolig.salgsomkostninger * kurs * f if bolig.salgsomkostninger is not None
                                    else 0.0 if bolig.type == "andel" else None, o)  # 014h: 0 som standard (R704)
            rest = laaneplaner.get(bolig.id, {}).get(slut, LaanAar(0.0, 0.0, 0.0, 0.0)).restgaeld
            plan = laaneplaner.get(bolig.id, {})
            frosset = _indefrosset_ved_salg(bolig, bolig.kommune or profil.kommune, start, slut, alder_nu, inflation,
                                            real, aarets, foedselsaar, pensionist,
                                            lambda a, plan=plan: plan[a].restgaeld if a in plan else 0.0)
            salg.forud = salg.forud or bolig.indefrysning_aar is not None or bolig.pensionistlaan
            salg.provenu[bolig.id] = provenu(pris, omk, rest, frosset)
            maal = salg.plan if bolig.provenu_i_plan else salg.uroert
            maal[slut + 1] = maal.get(slut + 1, 0.0) + salg.provenu[bolig.id] * bolig.andel_i(foedselsaar + slut)
        _laan_i_frivaerdi(bolig, profil, start, slut, alder_nu, laaneplaner, antagelser, aarets, samlet, salg)
    return salg


def _laanepenge(bolig, laaneplaner: dict[str, dict[int, LaanAar]] | None, alder: int) -> float:
    """Årets penge fra lån i friværdien for hele boligen (014d): et tillægslåns hovedstol i optagelsesåret og et
    nedsparingslåns udbetaling. Før pantafgift."""
    i_alt = 0.0
    for laan in bolig.laan:
        if laan.optaget_aar is None:
            continue
        plan = (laaneplaner or {}).get(f"{bolig.id}#{laan.id}", {})
        la, forrige = plan.get(alder), plan.get(alder - 1)
        if la is None:
            continue
        if laan.type == "nedsparing":
            i_alt += la.udbetalt
        elif la.restgaeld + la.afdrag > 0 and (forrige is None or forrige.restgaeld + forrige.afdrag == 0):
            i_alt += la.restgaeld + la.afdrag
    return i_alt


def _laan_i_frivaerdi(bolig, profil: Pensionsprofil, start: int, slut: int, alder_nu: int,
                      laaneplaner: dict[str, dict[int, LaanAar]], antagelser: Antagelser,
                      aarets: Callable[[int], Regelopslag], samlet: Regelopslag, salg: "_Salg") -> None:
    """Lån i friværdien (014d, research-014d R601–R603): pengene minus pantafgiften × ejerandel til opsparingen
    i årene (i planen eller urørt), og belåningsgrænserne mod boligens forventede værdi. Et tillægslån må ikke
    bringe al gæld i boligen over realkreditgrænsen i optagelsesåret; et nedsparingslån må ikke bringe gælden
    over grænsen for nedsparing i noget år."""
    foedselsaar = profil.foedselsdato.year
    _, _, vaerdi = _prisforloeb(bolig, profil, antagelser, samlet)
    alle = laaneplaner.get(bolig.id, {})
    for laan in bolig.laan:
        if laan.omlaegning_aar is not None:
            _omlaegning(bolig, laan, laan.omlaegning_aar - foedselsaar, start, slut, alder_nu, alle, aarets, vaerdi)
        if laan.optaget_aar is None:
            continue
        ls = max(start, laan.optaget_aar - foedselsaar)
        plan = laaneplaner[f"{bolig.id}#{laan.id}"]
        o = aarets(ls)
        lf = f"boliger[{bolig.id}].laan[{laan.id}]"
        maal = salg.plan if laan.provenu_i_plan else salg.uroert
        if laan.type == "nedsparing":
            graense = o.v("bolig.belaaning.nedsparing")
            for alder in range(ls, slut + 1):
                if alle[alder].restgaeld > graense * vaerdi(alder - alder_nu, "forventet") + 1:
                    raise UgyldigtInput(f"{lf}.udbetaling_aar", f"Gælden i boligen bliver over {round(graense * 100)} % "
                                        f"af værdien, når renterne lægges til. Vælg et mindre beløb eller færre år")
            udbetalinger = [(a, plan[a].udbetalt) for a in range(ls, slut + 1) if plan[a].udbetalt]
            afgift = pantafgift(sum(b for _, b in udbetalinger), o)
            for i, (alder, beloeb) in enumerate(udbetalinger):
                maal[alder] = maal.get(alder, 0.0) + (beloeb - (afgift if i == 0 else 0.0)) * bolig.andel_i(
                    profil.foedselsdato.year + alder)
        else:
            hovedstol = laan.restgaeld * samlet.valutakurs(bolig.valuta) * (1 + antagelser.inflation) ** (ls - alder_nu)
            graense = o.v("bolig.belaaning.helaar" if bolig.anvendelse == "helaar" else "bolig.belaaning.fritid")
            # Den øvrige gæld ved optagelsen: ved forrige års udgang, eller i år for et lån, der optages nu
            foer = ls - 1 if ls - 1 in alle else ls
            oevrige = alle[foer].restgaeld - plan[foer].restgaeld
            if bolig.type != "andel" and oevrige + hovedstol > graense * vaerdi(ls - alder_nu, "forventet") + 1:
                raise UgyldigtInput(f"{lf}.restgaeld", f"Al gæld i boligen bliver over {round(graense * 100)} % af "
                                    "værdien. Det er grænsen for realkreditlån. Vælg et mindre beløb")
            maal[ls] = maal.get(ls, 0.0) + (hovedstol - pantafgift(hovedstol, o)) * bolig.andel_i(profil.foedselsdato.year + ls)


def _omlaegning(bolig, laan, ol: int, start: int, slut: int, alder_nu: int, alle: dict[int, LaanAar],
                aarets: Callable[[int], Regelopslag], vaerdi) -> None:
    """En omlægning (014i, research-014i R801) sker, mens boligen ejes, og al gæld i boligen må ikke være over
    realkreditgrænsen af den forventede værdi i omlægningsåret."""
    lf = f"boliger[{bolig.id}].laan[{laan.id}]"
    if not start <= ol <= slut:
        raise UgyldigtInput(f"{lf}.omlaegning_aar", "Lånet skal lægges om, mens du ejer boligen")
    gaeld = alle[ol - 1].restgaeld if ol - 1 in alle and ol > start else alle[ol].restgaeld + alle[ol].afdrag
    graense = aarets(ol).v("bolig.belaaning.helaar" if bolig.anvendelse == "helaar" else "bolig.belaaning.fritid")
    if gaeld > graense * vaerdi(ol - alder_nu, "forventet") + 1:
        raise UgyldigtInput(f"{lf}.omlaegning_aar", f"Al gæld i boligen er over {round(graense * 100)} % af værdien. "
                            "Så kan lånet ikke lægges om til et nyt realkreditlån")


def _boligskattegaeld(bolig) -> Boligskattegaeld:
    """Boligskattegælden i dag (014k). Ældre input har kun `indefrosset_gaeld`; den er indefrysningslån fra 2024."""
    return Boligskattegaeld(gammel=bolig.indefrosset_gaeld_gammel or 0.0, indefrysning=bolig.indefrosset_gaeld or 0.0,
                            pensionistlaan=bolig.pensionistlaan_gaeld or 0.0, hovedstol=bolig.pensionistlaan_gaeld or 0.0)


def _indefryses(bolig, kalenderaar: int) -> bool:
    """Indefrysning er valgt (oplyst) og ikke fravalgt fra et år (014k, FR-019)."""
    return bolig.indefrysning_aar is not None and (bolig.indefrysning_stop_aar is None
                                                   or kalenderaar < bolig.indefrysning_stop_aar)


def _indefrosset_ved_salg(bolig, kommune: str | None, start: int, slut: int, alder_nu: int, inflation: float, real,
                          aarets: Callable[[int], Regelopslag], foedselsaar: int,
                          pensionist: Callable[[int], bool], restgaeld: Callable[[int], float]) -> float:
    """Al boligskattegæld ved salgsårets udgang (ESL § 59; 014k: alle tre dele indfries). Forudberegning uden
    pensionistnedslagets loft på årets indefrysning, fordi nedslaget afhænger af indkomsten og dermed af
    provenuet (forenkling `salg_indefrosset_forud`)."""
    gaeld = _boligskattegaeld(bolig)
    grundlag_nu: float | None = None
    for alder in range(start, slut + 1):
        o = aarets(alder)
        t = alder - alder_nu
        frosset = laant = 0.0
        if bolig.indefrysning_aar is not None or bolig.pensionistlaan:
            vaekst = (1 + inflation) ** t * real(t, "forventet")
            s = boligskat(bolig.ejendomsvaerdi * vaekst, bolig.grundvaerdi * vaekst, kommune, bolig.type,
                          bolig.anvendelse, bolig.erhvervet_senest_1998, False, 0.0, False, bolig.skatterabat, o,
                          grundlag_direkte=bolig.land != DANMARK)
            grundlag_nu = s.foer_pensionistnedslag if grundlag_nu is None else grundlag_nu
            if _indefryses(bolig, foedselsaar + alder):
                frosset = indefrysning(max(0.0, bolig.indefrysning_aar + s.foer_pensionistnedslag - grundlag_nu), o)
            if bolig.pensionistlaan and pensionist(alder):
                laant = pensionistlaan(gaeld, s.grundskyld, frosset, s.skat - frosset,
                                       bolig.ejendomsvaerdi * vaekst, restgaeld(alder))
        gaeld.aar(o, frosset, laant)
    return gaeld.i_alt


def _laaneplaner(profil: Pensionsprofil, alder_nu: int, tabel_slut: int, o: Regelopslag,
                 rentestigning: float = 0.0, inflation: float = 0.0) -> dict[str, dict[int, LaanAar]]:
    """Lånene år for år fra i dag (014b), for hele boligen: pr. lån (`<bolig>#<lån>`) og samlet pr. bolig.
    Med `rentestigning` stiger renten på variabelt forrentede lån fra næste år (T112). Lån i fremmed
    valuta omregnes til kroner med registrets kurs, som står fast (014g). Lånene løber i boligens periode
    (014c): et lån i en købt bolig optages i købsåret (beløbet i dagens kroner), og lånene indfries ved salget."""
    foedselsaar = profil.foedselsdato.year
    aar = range(alder_nu, tabel_slut + 1)
    planer: dict[str, dict[int, LaanAar]] = {}
    for bolig in profil.boliger:
        samlet = {alder: LaanAar(0.0, 0.0, 0.0, 0.0) for alder in aar}
        start, slut = _boligperiode(bolig, foedselsaar, alder_nu, tabel_slut)
        periode = range(start, slut + 1)
        skala = o.valutakurs(bolig.valuta) * (1 + inflation) ** (start - alder_nu)
        for laan in bolig.laan:
            # 014d: et lån i friværdien starter i optagelsesåret; beløbet er i dagens kroner
            ls = max(start, laan.optaget_aar - foedselsaar) if laan.optaget_aar else start
            p_l = range(ls, slut + 1)
            skala_l = skala * (1 + inflation) ** (ls - start)
            plan = {alder: LaanAar(0.0, 0.0, 0.0, 0.0) for alder in aar}
            if laan.type == "nedsparing":
                plan |= dict(zip(p_l, nedsparingsplan(laan.udbetaling_aar * skala_l, laan.rente, laan.bidragssats,
                                                      laan.udbetaling_antal_aar, len(p_l))))
            else:
                fri = laan.afdragsfri_til_aar - (foedselsaar + ls) + 1 if laan.afdragsfri_til_aar else 0
                tillaeg = rentestigning if laan.type == "variabel" else 0.0
                omlaeg = laan.omlaegning_aar - (foedselsaar + ls) + 1 if laan.omlaegning_aar else None  # 014i
                plan |= dict(zip(p_l, laaneplan(laan.restgaeld * skala_l, laan.rente, laan.bidragssats,
                                                laan.restloebetid_aar, fri, laan.type, len(p_l), rentetillaeg=tillaeg,
                                                tillaeg_fra_aar=RENTESTIGNING_FRA_AAR, omlaeg_nr=omlaeg,
                                                omlaeg_loebetid=laan.omlaegning_loebetid_aar or 0,
                                                omlaeg_fri=laan.omlaegning_afdragsfri_aar)))
            planer[f"{bolig.id}#{laan.id}"] = plan
            samlet = {alder: LaanAar(*(getattr(samlet[alder], f) + getattr(plan[alder], f)
                                       for f in ("rente", "bidrag", "afdrag", "restgaeld", "tilskrevet", "udbetalt")))
                      for alder in aar}
        if bolig.laan:
            planer[bolig.id] = samlet
    return planer


def _med_boliger(profil: Pensionsprofil, aar: list[Aarsresultat], alder_nu: int, tabel_slut: int, fp_alder: int,
                 partner_fp_alder: int | None, antagelser: Antagelser, aarets_opslag: dict[int, Regelopslag],
                 opslag: Callable[[int], Regelopslag], samlet: Regelopslag,
                 laaneplaner: dict[str, dict[int, LaanAar]] | None = None, salg: "_Salg | None" = None
                 ) -> tuple[list[Aarsresultat], dict[str, Prisudvikling]]:
    """Årene med boligskatterne pr. bolig (014a). Pensionistnedslaget (ESL §§ 25–26) gives, når personen eller
    ægtefællen har nået folkepensionsalderen i året, og aftrappes med årets indkomst (for ægtefæller samlet).
    Vurderingerne og værdien følger inflationen (modelvalg) eller med `boligpris = "historisk"` også områdets
    forventede reale prisudvikling (014e); værdien vises desuden ved lav og høj. Det indefrosne beløb er årets oplyste beløb plus skattens
    stigning før pensionistnedslag siden i år (modelvalg, research R005)."""
    pr_alder = {a.alder: a for a in aar}
    foedselsaar = profil.foedselsdato.year
    partner = profil.partner if partner_fp_alder is not None else None

    def partner_tal(kalenderaar: int, o: Regelopslag) -> tuple[bool, float]:
        if partner is None:
            return False, 0.0
        pensionist = kalenderaar - partner.foedselsdato.year >= partner_fp_alder
        pr = partner.nedslagsindkomst_pr_aar
        if pr:
            return pensionist, pr.get(kalenderaar, pr[max(pr)] if kalenderaar > max(pr) else pr[min(pr)])
        ind = _partner_indkomst(partner, kalenderaar, o)
        return pensionist, ind.am_pligtig_arbejdsindkomst * (1 - o.v("skat.am_bidrag")) + ind.oevrig_indkomst

    inflation = antagelser.inflation
    historisk = antagelser.boligpris == "historisk"
    prisudvikling: dict[str, Prisudvikling] = {}
    pr_bolig: dict[int, list[BoligAar]] = {}
    for bolig in profil.boliger:
        if bolig.type == "leje":  # 014f: kun husleje (en boligudgift), ingen skat, værdi eller lån
            for alder in range(alder_nu, tabel_slut + 1):
                pr_bolig.setdefault(alder, []).append(BoligAar(
                    bolig_id=bolig.id, ejendomsvaerdi=0.0, ejendomsvaerdiskat=0.0, nedslag_1998=0.0,
                    pensionistnedslag=0.0, grundskyld=0.0, skatterabat=0.0, indefrosset=0.0, indefrosset_gaeld=0.0,
                    betalt=0.0, ejerandel=bolig.andel_i(foedselsaar + alder),
                    husleje=bolig.husleje_maaned * 12 * (1 + inflation) ** (alder - alder_nu)
                    * bolig.andel_i(foedselsaar + alder)))
            continue
        kommune = bolig.kommune or profil.kommune
        udland = bolig.land != DANMARK   # 014g: grundlaget direkte, kurs og inflation
        p, real, vaerdi_t = _prisforloeb(bolig, profil, antagelser, samlet)
        if p:
            prisudvikling[bolig.id] = p
        gaeld = _boligskattegaeld(bolig)   # 014k: tre dele
        if bolig.indefrosset_gaeld or bolig.pensionistlaan_gaeld:
            samlet.marker("forenkling:indefrysning_gaeld_som_hovedstol")
        grundlag_nu: float | None = None
        start, slut = _boligperiode(bolig, foedselsaar, alder_nu, tabel_slut)  # 014c
        salgsalder = bolig.salgsaar - foedselsaar if bolig.salgsaar else None
        for alder in range(start, slut + 1):
            kalenderaar = foedselsaar + alder
            andel = bolig.andel_i(kalenderaar)  # 022: kan skifte fra et år
            o = aarets_opslag.get(alder) or aarets_opslag.setdefault(alder, opslag(alder))
            t = alder - alder_nu
            vaekst = (1 + inflation) ** t * real(t, "forventet")
            a = pr_alder.get(alder)
            partner_pensionist, partner_indkomst = partner_tal(kalenderaar, o)
            # ESL § 26: personlig indkomst + positiv nettokapitalindkomst (014b) + aktieindkomst.
            ki = (a.nettokapitalindkomst if a else 0.0) + profil.anden_kapitalindkomst
            egen = (a.personlig_indkomst + a.aktieindkomst) if a else 0.0
            indkomst = egen + max(0.0, ki) + partner_indkomst
            beskattet = 0.0 if bolig.type == "andel" else 1.0  # 014h: foreningen betaler grundskylden (R701)
            s = boligskat(bolig.ejendomsvaerdi * vaekst * beskattet, bolig.grundvaerdi * vaekst * beskattet, kommune,
                          bolig.type, bolig.anvendelse, bolig.erhvervet_senest_1998, alder >= fp_alder or partner_pensionist,
                          indkomst, partner is not None, bolig.skatterabat, o, grundlag_direkte=udland,
                          udenlandsk_skat=lokal_skat(bolig, vaekst, o), dbo_fritaget=bolig.dbo_fritaget)
            if grundlag_nu is None:
                grundlag_nu = s.foer_pensionistnedslag
            frosset = 0.0
            if _indefryses(bolig, kalenderaar):
                forskel = max(0.0, bolig.indefrysning_aar + s.foer_pensionistnedslag - grundlag_nu)
                frosset = min(s.skat, indefrysning(forskel, o))
            la = (laaneplaner or {}).get(bolig.id, {}).get(alder, LaanAar(0.0, 0.0, 0.0, 0.0))
            # 014k: pensionistlån til grundskylden fra folkepensionsalderen (personen eller ægtefællen)
            laant = (pensionistlaan(gaeld, s.grundskyld, frosset, s.skat - frosset, bolig.ejendomsvaerdi * vaekst,
                                    la.restgaeld)
                     if bolig.pensionistlaan and (alder >= fp_alder or partner_pensionist) else 0.0)
            gaeld.aar(o, frosset, laant)
            vaerdi, vaerdi_lav, vaerdi_hoej = (vaerdi_t(t, n) for n in ("forventet", "lav", "hoej"))
            fri = lambda v: (v - gaeld.i_alt - la.restgaeld) * andel  # noqa: E731
            pr_bolig.setdefault(alder, []).append(BoligAar(
                bolig_id=bolig.id, ejendomsvaerdi=bolig.ejendomsvaerdi * vaekst,
                ejendomsvaerdiskat=s.ejendomsvaerdiskat * andel, nedslag_1998=s.nedslag_1998 * andel,
                pensionistnedslag=s.pensionistnedslag * andel, grundskyld=s.grundskyld * andel,
                skatterabat=s.skatterabat * andel, indefrosset=frosset * andel, indefrosset_gaeld=gaeld.i_alt * andel,
                betalt=(s.skat - frosset - laant) * andel, ejerandel=andel,
                gaeld_gammel=gaeld.gammel * andel, gaeld_indefrysning=gaeld.indefrysning * andel,
                gaeld_pensionistlaan=gaeld.pensionistlaan * andel, pensionistlaan=laant * andel,
                pensionistlaan_stoppet=gaeld.stoppet,
                vaerdi=vaerdi, frivaerdi=fri(vaerdi), vaerdi_lav=vaerdi_lav, vaerdi_hoej=vaerdi_hoej,
                frivaerdi_lav=fri(vaerdi_lav), frivaerdi_hoej=fri(vaerdi_hoej),
                rente=la.rente * andel, bidrag=la.bidrag * andel, afdrag=la.afdrag * andel,
                restgaeld=la.restgaeld * andel,
                udenlandsk_skat=s.udenlandsk_skat * andel, modregnet=s.modregnet * andel,
                provenu=(salg.provenu.get(bolig.id, 0.0) if salg and alder == salgsalder else 0.0) * andel,
                tilskrevet=la.tilskrevet * andel, laanepenge=_laanepenge(bolig, laaneplaner, alder) * andel,  # 014d
                boligafgift=(bolig.boligafgift_maaned or 0.0) * 12 * (1 + inflation) ** t * andel,          # 014h
                koebt=(salg.koeb.get(bolig.id, 0.0) if salg and alder == start and bolig.koebsaar else 0.0) * andel,
            ))
        # 014c: husleje efter salget er en boligudgift (FR-007); den følger inflationen.
        if salgsalder is not None and bolig.husleje_maaned:
            for alder in range(slut + 1, tabel_slut + 1):
                pr_bolig.setdefault(alder, []).append(BoligAar(
                    bolig_id=bolig.id, ejendomsvaerdi=0.0, ejendomsvaerdiskat=0.0, nedslag_1998=0.0,
                    pensionistnedslag=0.0, grundskyld=0.0, skatterabat=0.0, indefrosset=0.0, indefrosset_gaeld=0.0,
                    betalt=0.0, ejerandel=bolig.andel_i(foedselsaar + alder),
                    husleje=bolig.husleje_maaned * 12 * (1 + inflation) ** (alder - alder_nu)
                    * bolig.andel_i(foedselsaar + alder)))
    ud = []
    for i, a in enumerate(aar):
        o = aarets_opslag[a.alder]
        if i == 0 and historisk:
            o.marker("forenkling:boligpris_historisk")
            o.marker("forenkling:boligpris_uafhaengige_aar")
        elif i == 0:
            o.marker("forenkling:bolig_vurdering_foelger_inflation")
        if i == 0 and any(b.type == "andel" for b in profil.boliger):
            o.marker("forenkling:andel_foelger_inflation")
        if i == 0 and any(l.optaget_aar is not None for b in profil.boliger for l in b.laan):
            o.marker("forenkling:frivaerdilaan_uden_gebyrer")
        if i == 0 and any(l.omlaegning_aar is not None for b in profil.boliger for l in b.laan):
            o.marker("forenkling:omlaegning_uden_omkostninger")
        if i == 0 and salg and salg.forud:
            o.marker("forenkling:salg_indefrosset_forud")
        if i == 0 and any(b.pensionistlaan for b in profil.boliger):
            o.marker("forenkling:pensionistlaan_frivaerdi")  # 014k
        if i == 0 and any(b.land != DANMARK for b in profil.boliger):
            o.marker("forenkling:udland_kurs_fast")
        if i == 0 and any(b.land != DANMARK and not (historisk and b.land == SVERIGE) for b in profil.boliger):
            o.marker("forenkling:udland_foelger_inflation")
        if i == 0 and historisk and any(b.land == SVERIGE for b in profil.boliger):
            o.marker("forenkling:udland_svensk_real_vaekst")
        ud.append(replace(a, boliger=tuple(pr_bolig.get(a.alder, ())), sporing=tuple(o.brugt), flag=tuple(o.flag)))
    for o in aarets_opslag.values():
        samlet.overtag(o)
    return ud, prisudvikling


def _formue(alder_nu, tabel_start, aar, jaevn, plan_foer_ultimo, uroert_ultimo, vaekst) -> tuple[FormueAar, ...]:
    """Opsparingen ved årets udgang fra i dag (013): før første udbetalingsår vokser den med renten;
    derefter er opsparingen i planen bufferen, og den urørte vokser videre."""
    buffer = {j.alder: max(0.0, j.buffer_rest) for j in jaevn.aar} if jaevn else {}
    slut = aar[-1].alder if aar else tabel_start - 1
    return tuple(
        FormueAar(
            alder,
            plan_foer_ultimo.get(alder, 0.0) if alder < tabel_start else buffer.get(alder, 0.0),
            uroert_ultimo.get(alder, 0.0),
            1 / vaekst ** (alder - alder_nu),
        )
        for alder in range(alder_nu, slut + 1)
    )



def _lag_forloeb(jaevn: JaevnUdbetaling | None, engangs_bank: dict[int, float], indskud: dict[int, "_Lag"],
                 rente_i: Callable[[int], float], med_formue: bool, raekkefoelge: tuple[str, ...]) -> _Opsparingsskat:
    """Bufferen fordelt på lag (013b) ud fra udjævningens indsættelser og træk. Hvert år:
    engangsbeløb og overskud går i banken og opsparing i sit eget lag; trækket tages i
    rækkefølgen (depotet realiserer gevinsten forholdsmæssigt); derefter afkastet. Bankens afkast er
    kapitalindkomst (som 009-bufferens), aktiesparekontoens lagerbeskattes. Formuen er bufferen
    ved udgangen af året før. Udjævningen låner aldrig (010), så lagene er ikke negative."""
    if jaevn is None:
        return _Opsparingsskat()
    raekkefoelge = tuple(raekkefoelge) + tuple(t for t in AKTIVLAG if t not in raekkefoelge)
    lag = _Lag()
    ki: dict[int, float] = {}
    aktieindkomst: dict[int, float] = {}
    ask_afkast: dict[int, float] = {}
    formue: dict[int, float] = {}
    for j in jaevn.aar:
        lag.indsaet("bank", engangs_bank.get(j.alder, 0.0) + j.til_buffer)
        if j.alder in indskud:
            lag.tilfoej(indskud[j.alder])
        gevinst = lag.traek(j.fra_buffer, raekkefoelge)
        if gevinst > 0:
            aktieindkomst[j.alder] = gevinst
        rente = rente_i(j.alder)
        if lag.bank * rente > 0:
            ki[j.alder] = lag.bank * rente
        if lag.ask * rente > 0:
            ask_afkast[j.alder] = lag.ask * rente
        lag.vaekst(1 + rente, 1 + rente, 1 + rente)
        if lag.total > 0 and med_formue:  # som 009: uden afkast tæller bufferen ikke i formuen
            formue[j.alder + 1] = lag.total
    slut = jaevn.aar[-1].alder + 1
    formue.pop(slut, None)
    return _Opsparingsskat(ki, formue, aktieindkomst, ask_afkast)
