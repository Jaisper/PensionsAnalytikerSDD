"""Input- og output-typer for beregningskernen (se specs/001-beregningskerne/data-model.md).

Alle typer er uforanderlige. Beløb er kr. pr. år, satser er brøker, aldre er hele år.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Literal, Mapping

# Feature 012: gift og samlevende behandles ens af ydelserne; kun ægtefæller har skatteoverførsler.
# "gift_samlevende" (før 012) læses som samlevende.
Civilstand = Literal["enlig", "gift", "samlevende", "gift_samlevende"]
Ordningstype = Literal["ratepension", "livsvarig", "aldersopsparing", "kapitalpension"]
# Feature 013: opsparing uden for pension. Bank (kapitalindkomst; også obligationsbaserede
# investeringsbeviser), frit depot (aktieindkomst ved salg) og aktiesparekonto (lagerskat) (013b).
Aktivtype = Literal["bank", "depot", "ask"]
AKTIVLAG = ("bank", "depot", "ask")
# Feature 014a: boliger. `anvendelse` styrer pensionistnedslaget (ESL § 25): "fritid" giver det lille nedslag.
Boligtype = Literal["parcelhus", "raekkehus", "ejerlejlighed", "sommerhus", "leje", "andel"]  # leje 014f, andel 014h
Boliganvendelse = Literal["helaar", "fritid"]
Kildetype = Literal[
    "ratepension", "livsvarig", "grundbeloeb", "pensionstillaeg", "atp", "aeldrecheck", "mediecheck", "loen",
    "boligydelse",  # 014f: skattefri
    # 022: efter partnerens død. Efterlevelsespension (LSP § 48) og afdødes rater og livrente til den
    # efterlevende (PBL § 20, stk. 1, nr. 1–2); alle er personlig indkomst.
    "efterlevelsespension", "efterladt_rate", "efterladt_livrente",
]


# ── Fejl ─────────────────────────────────────────────────────────────────────

class UgyldigtInput(ValueError):
    """Input kan ikke beregnes. `felt` peger på det ugyldige felt (FR-003)."""

    def __init__(self, felt: str, besked: str):
        super().__init__(f"{felt}: {besked}")
        self.felt = felt
        self.besked = besked


class UverificeretRegel(RuntimeError):
    """Streng tilstand: beregningen ville bruge en registerpost uden status `verificeret` (FR-012)."""

    def __init__(self, id: str, kilde: str, status: str):
        super().__init__(f"Registerpost '{id}' har status '{status}' (kilde: {kilde})")
        self.id = id
        self.kilde = kilde
        self.status = status


# ── Input ────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Delordning:
    """Et forløb i en opdelt ratepension (042): andel af saldoen (0–1), egen start og varighed. Delingen er en
    overførsel efter PBL § 41, stk. 1, nr. 3 før første udbetaling; forløbet følger § 11 A for sig."""
    andel: float
    udbetaling_start_alder: int
    udbetaling_aar: int


@dataclass(frozen=True)
class Efterlevendedaekning:
    """022: livrentens dækning til den efterlevende (aftalens vilkår, ikke lov; research-022 R9): `procent` af
    ydelsen i `aar` år fra dødsfaldet; `aar` None = livsvarigt."""
    procent: float
    aar: int | None = None


@dataclass(frozen=True)
class Ordning:
    id: str
    type: Ordningstype
    saldo: float
    udbetaling_start_alder: int
    oprettet: date | None = None
    aarlig_indbetaling: float = 0.0
    udbetaling_aar: int | None = None   # ratepension (None = registrets minimum); kapitalpension i portioner/omlagt
    i_buffer: bool = True               # kun engangsbeløb (US7)
    tidligste_udbetalingsalder: float | None = None  # oplyst af pensionsselskabet (PensionsInfo); overstyrer reglen
    afgift_betalt: bool = False         # kapitalpension, hvor afgiften er betalt (fx omlagt 2013–2014): skattefri (009)
    udbetalingsform: str = "engangs"    # kapitalpension: engangs | portioner | ratepension | livsvarig (009)
    fra_loen: bool = False              # får pensionen fra lønsedlen (017c); indbetalingen er så en fordelingsnøgle
    # Branchestandarden (035): afkast efter PAL-skat og investeringsomkostninger pr. kalenderår for netop
    # denne ordning (overstyrer `Antagelser`), og et fast gebyr pr. år i dagens kroner i opsparingen.
    afkast_forloeb: Mapping[int, float] = field(default_factory=dict)
    gebyr_pr_aar: float = 0.0
    aktieandel: float | None = None     # porteføljens aktieandel (035); None = registrets standardprofil
    # Opdelt ratepension (042): 2–3 forløb; tom = uopdelt. `beregn` udfolder dem til ordninger `<id>#n`, som
    # bærer kildens id i `del_af`.
    opdeling: tuple[Delordning, ...] = ()
    del_af: str | None = None
    efterlevende: Efterlevendedaekning | None = None  # 022: kun livrente; None = ophører ved død (FR-002)


@dataclass(frozen=True)
class Aktiv:
    """Opsparing uden for pension (feature 013), ejet af den profil, den ligger i. Saldoen er likvid
    formue (LSP § 72 d, stk. 2). Bankens afkast er kapitalindkomst; depotets er kursgevinst, der
    beskattes ved salg; aktiesparekontoens lagerbeskattes (013b)."""
    id: str
    saldo: float                        # i dag
    type: Aktivtype = "bank"
    i_plan: bool = True                 # True: bruges i den faste udbetaling; False: står urørt og forrentes
    urealiseret_gevinst: float | None = None  # depot: heraf gevinst i dag; None = antagelsens andel (013b)
    aarligt_indskud: float = 0.0        # indskud om året i dagens kroner, mens der er løn (013b, 021)


@dataclass(frozen=True)
class Laan:
    """Et lån i en bolig (feature 014b): realkreditlån med fast eller variabel rente eller banklån. Beløbet er
    for hele boligen. Renten er fast frem i tiden (også variabel: den nuværende, produktejer 2026-12-01).
    Afdragsfri til og med kalenderåret `afdragsfri_til_aar`."""
    id: str
    restgaeld: float
    rente: float                        # pålydende rente pr. år (brøk)
    restloebetid_aar: int
    type: str = "fast"                  # "fast" | "variabel" | "bank" | "nedsparing" (014d)
    bidragssats: float = 0.0            # bidrag pr. år af restgælden (brøk)
    afdragsfri_til_aar: int | None = None
    # 014d: lån i friværdien. Et lån med `optaget_aar` optages det år (beløbet i dagens kroner), og pengene går til
    # opsparingen: i planen eller urørt. Et nedsparingslån udbetaler `udbetaling_aar` om året (dagens kroner ved
    # start, derefter fast) i `udbetaling_antal_aar` år; renter og bidrag lægges til gælden.
    optaget_aar: int | None = None
    provenu_i_plan: bool = True
    udbetaling_aar: float | None = None
    udbetaling_antal_aar: int | None = None
    # 014i: omlægning. Fra 1. januar i `omlaegning_aar` er lånet et nyt lån med samme restgæld, rente og bidrag, en ny
    # løbetid og `omlaegning_afdragsfri_aar` års afdragsfrihed (research-014i R801).
    omlaegning_aar: int | None = None
    omlaegning_loebetid_aar: int | None = None
    omlaegning_afdragsfri_aar: int = 0


@dataclass(frozen=True)
class Prioritetstilbud:
    """Borgerens eget tilbud på et prioritetslån (014i FR-013): bankens lån med pant i boligen, individuelle
    vilkår, intet bidrag og ingen kurs. Regnes som et banklån med tolv terminer. Gebyrerne lægges til lånet."""
    rente: float                    # pålydende rente pr. år (brøk)
    loebetid_aar: int
    afdragsfri_aar: int = 0
    gebyr: float = 0.0              # etablering, tinglysning m.m. i kr.
    variabel: bool = True           # renten kan ændres (typisk for prioritetslån)


@dataclass(frozen=True)
class Bolig:
    """En ejerbolig eller fritidsbolig (feature 014a). Beløbene er for hele boligen i dag; profilen ejer
    `ejerandel` af den. Vurderingerne følger inflationen frem i tiden (modelvalg, 014e erstatter det).
    Skatterabat og indefrysning kan ikke beregnes af kernen og oplyses af borgeren (research R003, R005)."""
    id: str
    type: Boligtype
    ejendomsvaerdi: float               # den offentlige ejendomsværdi, årets ejendomsværdiskat regnes af
    grundvaerdi: float = 0.0            # grundværdien, årets grundskyld regnes af
    anvendelse: Boliganvendelse = "helaar"
    kommune: str | None = None          # None = profilens kommune
    erhvervet_senest_1998: bool = False # ESL §§ 23–24
    ejerandel: float = 1.0              # profilens andel (0–1)
    skatterabat: float | None = None    # kr. pr. år, fast i kroner (ESL § 40, stk. 5); None = ikke oplyst
    indefrysning_aar: float | None = None   # årets indefrosne beløb; None = ikke oplyst
    indefrosset_gaeld: float | None = None  # indefrysningslån fra 2024 i dag (primo); ældre input: al gæld
    # 014k: boligskattegælden i tre dele (boligskattelaan.skat.dk). Hver del har sin rente i registret.
    indefrosset_gaeld_gammel: float | None = None  # gamle lån for grundskyld 2018–2023 hos kommunen
    pensionistlaan_gaeld: float | None = None      # pensionistlån i dag (hovedstol og tilskrevne renter)
    pensionistlaan: bool = False                   # lån til grundskylden fra folkepensionsalderen (ESL §§ 53–65)
    indefrysning_stop_aar: int | None = None       # første kalenderår uden indefrysning; None = altid (FR-019)
    vaerdi: float | None = None         # borgerens skøn over handelsværdien (visningen); None = ejendomsværdien
    navn: str = ""
    land: str = "DK"                    # "DK", "SE" eller "andet" (014g)
    laen: str | None = None             # Sverige: SCB's länkode til prisudviklingen; None = Riket (014g)
    laan: tuple[Laan, ...] = ()         # 014b; beløbene i boligens valuta (014g)
    # 014g: boliger uden for Danmark. `ejendomsvaerdi` er da beskatningsgrundlaget i kr. fra
    # forskudsopgørelsen (ESL § 14), og `vaerdi` og lånene er i boligens valuta.
    valuta: str = "DKK"
    taxeringsvaerdi: float | None = None    # Sverige: taxeringsvärdet i SEK
    lokal_skat_aar: float | None = None     # andet land: årets ejendomsskat i lokal valuta
    dbo_fritaget: bool = False              # fritaget for dansk ejendomsværdiskat efter en DBO
    # 014c: salg ved udgangen af `salgsaar` og køb i `koebsaar` (kalenderår). Beløb for fremtiden i dagens kroner.
    salgsaar: int | None = None
    salgspris: float | None = None          # None = boligens fremskrevne værdi i salgsåret
    salgsomkostninger: float | None = None  # None = registrets andel af prisen
    provenu_i_plan: bool = True             # True: i udbetalingen; False: urørt opsparing (som 013)
    husleje_maaned: float | None = None     # leje efter salget, pr. måned
    koebsaar: int | None = None             # en bolig, der købes i fremtiden; lånene optages ved købet
    koebspris: float | None = None
    # 014f: lejeboligens (type "leje") eller lejen efter salget areal i m²; `ejerandel` er da andelen af huslejen.
    areal_m2: float | None = None
    # 014h: andelsbolig (type "andel"): `ejendomsvaerdi` er andelsværdien; boligafgiften pr. måned i dagens kroner.
    boligafgift_maaned: float | None = None
    # 014i: et tilbud på et prioritetslån; bruges kun af boligstrategien "prioritet" (FR-013)
    prioritetstilbud: Prioritetstilbud | None = None
    # 022: andelen skifter fra et kalenderår (fx afdødes andel til en ægtefælle, ESL § 60); tom = `ejerandel`.
    ejerandel_fra: Mapping[int, float] = field(default_factory=dict)

    def andel_i(self, kalenderaar: int) -> float:
        fra = [k for k in self.ejerandel_fra if k <= kalenderaar]
        return self.ejerandel_fra[max(fra)] if fra else self.ejerandel


@dataclass(frozen=True)
class Loen:
    """Løn (feature 017) i dagens kroner; reguleres med satsreguleringen (konstant købekraft)."""
    aarlig: float                           # årsløn før skat, inkl. egen pensionsindbetaling
    # Lønsedlen (017c): andele af bruttolønnen. Er en af dem over 0, er `aarlig` bruttolønnen før
    # pension, og indbetalingen går til ordningerne med `fra_loen`.
    pension_eget: float = 0.0
    pension_firma: float = 0.0
    stop_alder: int | None = None           # første år uden løn; None = folkepensionsalderen
    deltid_aarlig: float = 0.0              # løn efter stop (fx ved siden af pensionen)
    deltid_til_alder: int | None = None     # første år uden deltidsløn


@dataclass(frozen=True)
class PartnerIndkomst:
    am_pligtig_arbejdsindkomst: float = 0.0
    oevrig_indkomst: float = 0.0        # private pensioner, kapitalindkomst, offentlige ydelser


@dataclass(frozen=True)
class Partner:
    foedselsdato: date
    indkomst_pr_aar: Mapping[int, PartnerIndkomst] = field(default_factory=dict)
    # Feature 012 — kendes partneren som fuld profil (husstanden), pr. kalenderår:
    formue_pr_aar: Mapping[int, float] = field(default_factory=dict)          # partnerens opsparing pr. 1. januar
    kapitalindkomst_pr_aar: Mapping[int, float] = field(default_factory=dict) # partnerens positive KI
    uudnyttet_personfradrag_pr_aar: Mapping[int, float] = field(default_factory=dict)  # skatteværdi
    aktieindkomst_pr_aar: Mapping[int, float] = field(default_factory=dict)   # partnerens aktieindkomst (013b)
    pensionist_fra_aar: int | None = None  # partnerens faktiske folkepensionsstart (None = ud fra alderen)
    # 014a: partnerens indkomst efter ESL § 26 (personlig indkomst + positiv kapital- og aktieindkomst).
    nedslagsindkomst_pr_aar: Mapping[int, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Efterladtinput:
    """022: den efterlevendes beregning, når partneren dør 1. januar i `doedsaar` (bygges af `efterladte.py`).
    `indkomst_pr_aar`: kalenderår → kildetype → brutto (efterlevelsespension, efterladt_rate, efterladt_livrente).
    `arv`: nominelt i bufferen i dødsåret. `fast_foer`: hovedtallets faste beløb pr. kalenderår (nominelt) fra
    udjævningens start til året før dødsfaldet; planen lægges om fra dødsåret (plan.md, T001)."""
    doedsaar: int
    indkomst_pr_aar: Mapping[int, Mapping[str, float]] = field(default_factory=dict)
    arv: float = 0.0
    fast_foer: Mapping[int, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Pensionsprofil:
    foedselsdato: date
    civilstand: Civilstand
    kommune: str
    folkekirkemedlem: bool = False      # kirkeskat efter kommunens sats (registret)
    likvid_formue: float = 0.0          # fast likvid formue pr. 1. januar (§ 72 d, stk. 2); kun ældrechecken
    anden_kapitalindkomst: float = 0.0
    opsparing: tuple[Aktiv, ...] | list[Aktiv] = ()  # feature 013
    loen: Loen | None = None                          # feature 017
    ordninger: tuple[Ordning, ...] | list[Ordning] = ()
    atp_aarlig: float | None = None     # None = registrets fallback (markeres)
    partner: Partner | None = None
    boliger: tuple[Bolig, ...] | list[Bolig] = ()     # feature 014a
    # 022: civilstanden skifter fra et kalenderår (fx {dødsår: "enlig"}); tom = `civilstand` i alle år.
    civilstand_fra: Mapping[int, Civilstand] = field(default_factory=dict)
    efterladt: Efterladtinput | None = None  # 022: scenariet "hvis din partner dør"


ENGANGSTYPER = ("aldersopsparing", "kapitalpension")


def bruges_i_fast_beloeb(o: Ordning) -> bool:
    """Ordningen indgår i det faste beløb: løbende udbetaling (også omlagt kapitalpension) eller
    engangsbeløb i bufferen. Et engangsbeløb, der udbetales direkte, gør ikke."""
    return o.type not in ENGANGSTYPER or o.i_buffer or o.udbetalingsform in ("ratepension", "livsvarig")


def stopalder(profil: Pensionsprofil, fp_alder: int) -> int:
    """Første år uden løn (017, 030): den valgte stopalder, ellers det år, den første udbetaling, der
    bruges i det faste beløb, begynder — højst folkepensionsalderen. En modelantagelse, ikke en
    lovregel; den vises ved feltet i guiden."""
    if profil.loen is not None and profil.loen.stop_alder is not None:
        return profil.loen.stop_alder
    return min([fp_alder] + [min([o.udbetaling_start_alder] if not o.opdeling else  # 042: første forløb
                                 [d.udbetaling_start_alder for d in o.opdeling])
                             for o in profil.ordninger if bruges_i_fast_beloeb(o)])


@dataclass(frozen=True)
class Forbrugsprofil:
    """Faldende udbetalinger (033): forbruget pr. bånd på fem år fra stopalderen, i forhold til det
    første bånd (1.0). Borgerens eget valg, ikke en lovregel. Tom = fladt forløb som før 033.
    En husstand (012) deler profilen: båndene regnes fra `start_kalenderaar`, hvor den første stopper,
    som da er `start_alder` år; uden dem fra personens egen stopalder."""
    procenter: tuple[float, ...] = ()
    start_kalenderaar: int | None = None
    start_alder: int | None = None


@dataclass(frozen=True)
class Antagelser:
    afkast_efter_pal: float = 0.04
    inflation: float = 0.02
    satsregulering: float | None = None  # None = samme som inflation (FR-060)
    loenvaekst: float = 0.0              # realvækst i pensionsindbetalingen oven i satsreguleringen (017b)
    livsvarig_horisont_alder: int = 90   # livrentens beregningshorisont (selskabets ydelse)
    plan_slut_alder: int | None = None   # planens sidste år (019); None = livsvarig_horisont_alder
    rest_ved_plan_slut: float = 0.0      # opsparing i planen ved planens slutning, dagens kroner (040)
    livsvarig_min_aar: int = 18
    folkepension_opsaettelse_aar: int = 0
    depot_urealiseret_andel: float = 0.5  # depotets gevinstandel, når den ikke er oplyst (013b)
    traekraekkefoelge: tuple[str, ...] = AKTIVLAG  # rækkefølgen, opsparingen bruges i (013b)
    # Afkast efter PAL-skat pr. kalenderår (023a); mangler et år, bruges `afkast_efter_pal`.
    afkast_forloeb: Mapping[int, float] = field(default_factory=dict)
    forbrugsprofil: Forbrugsprofil = field(default_factory=Forbrugsprofil)  # 033
    # Beregningsgrundlag (035): "egne" = ét afkast og én inflation som ovenfor; "branchestandard" = F&P's
    # henstilling om pensionsprognoser med Rådet for Afkastforventningers forudsætninger og tre forløb.
    beregningsgrundlag: Literal["egne", "branchestandard"] = "egne"
    # 014b T112: variabelt forrentede lån får dette tillæg til renten fra næste år (scenarie, ikke hovedtallet).
    rentestigning_variabel: float = 0.0
    # 014e: boligens værdi og vurderinger følger inflationen (standard) eller områdets historiske udvikling
    # (krympet) i et vindue: None = hele serien fra 1992, ellers de seneste 10 eller 20 år.
    boligpris: Literal["inflation", "historisk"] = "inflation"
    boligpris_vindue: int | None = None
    # 035c: borgeren har selv angivet afkastet; så følger bufferen det også med branchestandarden.
    afkast_angivet: bool = False
    # Bufferens og opsparingens afkast efter PAL-skat, når det ikke er `afkast_efter_pal` (035c:
    # branchestandarden uden eget afkast bruger Rådets obligationsafkast). None = som pensionen.
    buffer_afkast_efter_pal: float | None = None

    def afkast_i_aar(self, kalenderaar: int) -> float:
        return self.afkast_forloeb.get(kalenderaar, self.afkast_efter_pal)

    @property
    def effektiv_satsregulering(self) -> float:
        return self.inflation if self.satsregulering is None else self.satsregulering


# ── Output ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Indkomstkilde:
    kilde_id: str
    type: Kildetype
    brutto: float
    skat: float
    netto: float


@dataclass(frozen=True)
class SkatDetaljer:
    """Årets skat pr. type efter personfradrag (feature 020). Summen − skatteloftets nedslag −
    ægtefællens nedsættelse er indkomstskatten (inkl. skat af kapitalindkomst)."""
    bundskat: float = 0.0
    kommuneskat: float = 0.0
    kirkeskat: float = 0.0
    mellemskat: float = 0.0
    topskat: float = 0.0
    toptopskat: float = 0.0
    skatteloft_nedslag: float = 0.0
    aegtefaelle_nedsaettelse: float = 0.0
    kapitalindkomst_nedslag: float = 0.0   # 014b: PSL § 11


@dataclass(frozen=True)
class Aarsdetaljer:
    """Mellemresultater bag et år, så forklaringen ikke skal regne selv (feature 020, FR-003)."""
    skat: SkatDetaljer
    am_bidrag: float = 0.0
    ligningsmaessige_fradrag: float = 0.0
    pensionsindbetaling: float = 0.0            # fradraget i den personlige indkomst (017)
    pensionstillaeg_foer_modregning: float = 0.0
    formue_primo: float | None = None           # husstandens likvide formue pr. 1. januar (ældrecheck)
    formuegraense: float | None = None


@dataclass(frozen=True)
class BoligAar:
    """Én boligs skatter i året (feature 014a), profilens andel og nominelt. `betalt` er det, der betales i
    året: skatterne minus rabat og indefrosset beløb. Ejendomsværdien er hele boligens."""
    bolig_id: str
    ejendomsvaerdi: float
    ejendomsvaerdiskat: float       # efter 1998- og pensionistnedslag
    nedslag_1998: float
    pensionistnedslag: float
    grundskyld: float
    skatterabat: float
    indefrosset: float              # årets lån (ESL §§ 46–51)
    indefrosset_gaeld: float        # al boligskattegæld ved årets udgang (014k: summen af de tre dele)
    betalt: float
    ejerandel: float = 1.0
    vaerdi: float = 0.0             # hele boligens værdi (borgerens skøn, ellers ejendomsværdien), fremskrevet
    frivaerdi: float = 0.0          # din andel af værdien minus restgæld og indefrosset gæld
    rente: float = 0.0              # 014b: lånenes renter, bidrag og afdrag i året og restgælden ved årets udgang
    bidrag: float = 0.0
    afdrag: float = 0.0
    restgaeld: float = 0.0
    # 014e: værdi og friværdi ved lav og høj prisudvikling (lig `vaerdi`/`frivaerdi`, når værdien følger inflationen)
    vaerdi_lav: float = 0.0
    vaerdi_hoej: float = 0.0
    frivaerdi_lav: float = 0.0
    frivaerdi_hoej: float = 0.0
    # 014g: den udenlandske ejendomsskat (betalt i udlandet) og den del, der er trukket fra den danske (ESL § 27)
    udenlandsk_skat: float = 0.0
    modregnet: float = 0.0
    # 014k: boligskattegælden i tre dele ved årets udgang, årets pensionistlån, og om nye pensionistlån er stoppet
    gaeld_gammel: float = 0.0
    gaeld_indefrysning: float = 0.0
    gaeld_pensionistlaan: float = 0.0
    pensionistlaan: float = 0.0
    pensionistlaan_stoppet: bool = False
    # 014c: provenuet ved salget (i salgsåret; indgår i opsparingen året efter), det, købet koster af opsparingen
    # (i købsåret), og huslejen efter et salg. Alle med ejerandelen.
    provenu: float = 0.0
    koebt: float = 0.0
    husleje: float = 0.0
    boligafgift: float = 0.0        # 014h: andelsboligens boligafgift i året
    # 014d: renter og bidrag lagt til gælden (nedsparingslån; ikke betalt) og årets penge fra lån i friværdien.
    tilskrevet: float = 0.0
    laanepenge: float = 0.0

    @property
    def ydelse(self) -> float:
        return self.rente + self.bidrag + self.afdrag - self.tilskrevet


@dataclass(frozen=True)
class Prisudvikling:
    """Områdets historiske reale prisudvikling for en bolig (014e, `boligpris.py`)."""
    omraade: str                 # EJ56-områdekode
    omraade_navn: str
    kategori: str
    aarsag: str | None           # None, "ingen_data", "faa_aar" eller "ikke_pr_laen" (SE), hvis der er faldet tilbage
    fra: int
    til: int
    forventet: float             # real vækst pr. år (krympet)
    sigma: float                 # standardafvigelse af årlige reale ændringer
    serie: dict[int, float]      # realt årsindeks (EJ56 / PRIS8; Sverige: SCB-indeks / KPI), hele serien
    land: str = "DK"             # 014g: "DK" (Danmarks Statistik) eller "SE" (SCB)


@dataclass(frozen=True)
class Aarsresultat:
    alder: int
    kalenderaar: int
    kilder: tuple[Indkomstkilde, ...]
    personlig_indkomst: float
    skat_i_alt: float
    indtaegtsgrundlag: float
    tillaegsprocent: int
    netto_i_alt: float
    netto_real: float
    realfaktor: float           # gang et nominelt beløb i året med denne for at få dagens kroner
    engangsbeloeb_netto: float
    sporing: tuple[str, ...]
    flag: tuple[str, ...]
    kapitalindkomst: float = 0.0        # bufferens afkast (nominelt), positiv nettokapitalindkomst (009)
    skat_kapitalindkomst: float = 0.0   # merskatten af kapitalindkomsten; betales af bufferen (009)
    uudnyttet_personfradrag: float = 0.0  # skatteværdi, en ægtefælle kan bruge (PSL § 10, stk. 3) (012)
    detaljer: Aarsdetaljer | None = None  # feature 020
    # Feature 013b: realiseret gevinst fra frit depot og skatten af den (PSL § 8 a), lagerskat af
    # aktiesparekontoen og løbende indskud på den. Skatterne betales af årets udbetaling.
    aktieindkomst: float = 0.0
    skat_aktieindkomst: float = 0.0
    skat_aktiesparekonto: float = 0.0
    indskud_opsparing: float = 0.0
    boliger: tuple[BoligAar, ...] = ()  # 014a: kun oplysning; indgår ikke i `disponibel` (FR-007)
    renteudgifter: float = 0.0          # 014b: renter og bidrag på lån, din andel (negativ kapitalindkomst)

    @property
    def boligskat(self) -> float:
        """Årets betalte boligskatter (014a)."""
        return sum(b.betalt for b in self.boliger)

    @property
    def boligudgift(self) -> float:
        """Årets boligudgifter: boligskat, ydelse på lån (014b) og husleje efter et salg (014c). Trækkes ikke fra det
        faste beløb."""
        return sum(b.betalt + b.ydelse + b.husleje + b.boligafgift for b in self.boliger)

    @property
    def nettokapitalindkomst(self) -> float:
        """Bufferens kapitalindkomst minus renter og bidrag (014b); kan være negativ."""
        return self.kapitalindkomst - self.renteudgifter

    @property
    def skat_opsparing(self) -> float:
        """Skatten af opsparingen uden for pension (kapitalindkomst, aktieindkomst og ASK)."""
        return self.skat_kapitalindkomst + self.skat_aktieindkomst + self.skat_aktiesparekonto

    @property
    def disponibel(self) -> float:
        """Årets nettoindkomst efter skat af opsparing og indskud på den: det, udjævningen fordeler."""
        return self.netto_i_alt - self.skat_opsparing - self.indskud_opsparing


@dataclass(frozen=True)
class Advarsel:
    kode: str
    besked: str
    aldre: tuple[int, int] | None = None
    registerposter: tuple[str, ...] = ()


@dataclass(frozen=True)
class JaevnAar:
    alder: int
    jaevn: float
    normal: float
    fra_buffer: float
    til_buffer: float
    buffer_rest: float
    ind_buffer: float = 0.0     # engangsbeløb og opsparing, der kommer ind i bufferen i året (029)
    vaegt: float = 1.0          # forbrugsprofilens vægt i året (033); 1.0 = fladt


@dataclass(frozen=True)
class JaevnUdbetaling:
    niveau_foerste_aar: float
    niveau_real: float
    aar: tuple[JaevnAar, ...]


@dataclass(frozen=True)
class Engangsbeloeb:
    """Et engangsbeløb fra en ordning (feature 008) — oplysning, ingen ny beregning."""
    ordning_id: str
    type: str
    alder: int
    netto: float                # nominelt, i udbetalingsåret (efter evt. afgift)
    i_buffer: bool              # True = indgår i den jævne udbetaling; False = udbetales direkte


@dataclass(frozen=True)
class FormueAar:
    """Opsparing uden for pension ved årets udgang (feature 013), nominelt."""
    alder: int
    i_plan: float               # bruges i den faste udbetaling (bank i planen og bufferen fra engangsbeløb)
    uden_for_plan: float        # står urørt og forrentes
    realfaktor: float = 1.0     # som Aarsresultat.realfaktor: gang med den for dagens kroner


@dataclass(frozen=True)
class Fremskrivning:
    satsaar: int
    beregningsdato: date
    folkepensionsalder: int
    aar: tuple[Aarsresultat, ...]
    advarsler: tuple[Advarsel, ...]
    antagelser: Antagelser
    sporing_samlet: tuple[str, ...]
    jaevn: JaevnUdbetaling | None = None
    engangsbeloeb: tuple[Engangsbeloeb, ...] = ()
    buffer_iterationer: int = 1         # fastpunkt-iterationer for bufferens kapitalindkomst og formue (009)
    formue: tuple[FormueAar, ...] = ()  # fra i dag til sidste år (013)
    formue_start: float = 0.0           # opsparingen i dag (013)
    jaevn_fra_alder: int | None = None  # første år i udjævningen (017: stopalderen); None = første række
    jaevn_til_alder: int | None = None  # udjævningens sidste år (040b: planens slutning); None = sidste række
    forbrug_baand: tuple[tuple[int, int], ...] = ()  # forbrugsprofilens bånd i egne aldre (033)
    # Branchestandarden (035): forløbene ved højt og lavt afkast ("hoej", "lav"). Resultatet selv er
    # forløbet ved forventet afkast. None med egne antagelser, eller når spændet ikke er beregnet.
    prognose: Mapping[str, "Fremskrivning"] | None = None
    # 014e: prisudviklingen pr. bolig-id, når boligpris = "historisk"
    prisudvikling: Mapping[str, Prisudvikling] = field(default_factory=dict)
    boligvaluta: Mapping[str, str] = field(default_factory=dict)  # 014g: bolig-id → valuta for boliger uden for DKK
    # 022: ordnings-id → kalenderår → saldo 1. januar (nominelt), fra i dag til og med udbetalingsstarten.
    saldo_primo: Mapping[str, Mapping[int, float]] = field(default_factory=dict)

    def formue_primo(self) -> dict[int, float]:
        """Opsparingen pr. 1. januar pr. alder: ultimo året før, og i dag startsaldoen (013)."""
        if not self.formue:
            return {}
        primo = {self.formue[0].alder: self.formue_start}
        primo.update({nu.alder: foer.i_plan + foer.uden_for_plan for foer, nu in zip(self.formue, self.formue[1:])})
        return primo

    def aar_ved(self, alder: int) -> Aarsresultat:
        return next(a for a in self.aar if a.alder == alder)
