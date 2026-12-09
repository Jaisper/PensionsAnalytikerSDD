"""Boligskatter for danske ejerboliger og fritidsboliger (feature 014a) — ejendomsskatteloven (ESL).

Alle beløb er for hele boligen (boligenheden) og nominelle i året. Fremskrivningen ganger med
ejerandelen. Satserne læses fra registret (`ejendom.*` og kommunens grundskyldspromille).

- Ejendomsværdiskat: grundlaget er en andel af ejendomsværdien for det forudgående år (§ 13, stk. 2),
  med en lav sats op til progressionsgrænsen og en høj over (§ 22, stk. 1–3).
- 1998-nedslag: ejere fra senest 1. juli 1998 (§ 23); yderligere nedslag med loft, ikke for
  ejerlejligheder (§ 24).
- Pensionistnedslag: et fast beløb pr. boligenhed, mindre for fritidsboliger (§ 25), aftrappet med en
  procentdel af indkomsten over en grænse; for ægtefæller samlet indkomst og en højere grænse (§ 26).
  Ejendomsværdiskatten bliver aldrig negativ.
- Grundskyld: en andel af grundværdien gange kommunens promille (§ 17, stk. 2, og § 28).
- Skatterabat (§§ 36–43): fast i kroner og oplyst af borgeren; trækkes fra den samlede skat, højst til nul.
- Udlandet (§§ 3, stk. 2, 14 og 27; feature 014g): grundlaget er beløbet fra forskudsopgørelsen (handelsværdien,
  hvor 80 %-reglen allerede er anvendt), ingen grundskyld, og den udenlandske ejendomsskat trækkes fra efter
  nedslagene, højst ejendomsværdiskatten. Fritaget efter en dobbeltbeskatningsoverenskomst: ingen dansk skat.
- Indefrysning (§§ 46–51): forskelsbeløbet lånes, medmindre det er højst bagatelgrænsen (§ 51, stk. 3).
  Renten tilskrives ved årets udgang (§ 61, stk. 3).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..register.opslag import Regelopslag


@dataclass(frozen=True)
class Boligskat:
    """Årets skatter for én bolig før indefrysning (hele boligen, nominelt)."""
    ejendomsvaerdiskat: float      # efter 1998- og pensionistnedslag og § 27, ikke negativ
    nedslag_1998: float
    pensionistnedslag: float       # det brugte nedslag (højst skatten)
    grundskyld: float
    skatterabat: float             # den brugte rabat (højst skatten)
    foer_pensionistnedslag: float  # ejendomsværdiskat efter 1998-nedslag + grundskyld (indefrysningens grundlag)
    udenlandsk_skat: float = 0.0   # 014g: den lokale ejendomsskat i udlandet, betalt dér
    modregnet: float = 0.0         # 014g: den del, der er trukket fra den danske ejendomsværdiskat (§ 27)

    @property
    def skat(self) -> float:
        return self.ejendomsvaerdiskat + self.grundskyld + self.udenlandsk_skat - self.skatterabat


def _grundlag(vaerdi: float, o: Regelopslag, direkte: bool = False) -> float:
    return max(0.0, vaerdi) * (1.0 if direkte else o.v("ejendom.beskatningsgrundlag"))


def ejendomsvaerdiskat(ejendomsvaerdi: float, o: Regelopslag, direkte: bool = False) -> float:
    grundlag = _grundlag(ejendomsvaerdi, o, direkte)
    graense = o.v("ejendom.evs.progressionsgraense")
    return (min(grundlag, graense) * o.v("ejendom.evs.sats")
            + max(0.0, grundlag - graense) * o.v("ejendom.evs.sats_over_graensen"))


def nedslag_1998(ejendomsvaerdi: float, type_: str, o: Regelopslag, direkte: bool = False) -> float:
    grundlag = _grundlag(ejendomsvaerdi, o, direkte)
    nedslag = grundlag * o.v("ejendom.nedslag_1998.sats")
    if type_ != "ejerlejlighed":
        nedslag += min(grundlag * o.v("ejendom.nedslag_1998_ekstra.sats"), o.v("ejendom.nedslag_1998_ekstra.loft"))
    return nedslag


def pensionistnedslag(anvendelse: str, indkomst: float, gift: bool, o: Regelopslag) -> float:
    """Nedslaget efter § 25 aftrappet efter § 26. `indkomst` er personlig indkomst plus positiv
    kapitalindkomst og positiv aktieindkomst, for ægtefæller samlet."""
    fuldt = o.v("ejendom.pensionistnedslag.fritid" if anvendelse == "fritid" else "ejendom.pensionistnedslag.helaar")
    graense = o.v("ejendom.pensionistnedslag.graense_par" if gift else "ejendom.pensionistnedslag.graense_enlig")
    return max(0.0, fuldt - o.v("ejendom.pensionistnedslag.aftrapning") * max(0.0, indkomst - graense))


def grundskyld(grundvaerdi: float, promille: float, o: Regelopslag) -> float:
    return _grundlag(grundvaerdi, o) * promille


def boligskat(ejendomsvaerdi: float, grundvaerdi: float, kommune: str | None, type_: str, anvendelse: str,
              erhvervet_senest_1998: bool, pensionist: bool, nedslagsindkomst: float, gift: bool,
              skatterabat: float | None, o: Regelopslag, *, grundlag_direkte: bool = False,
              udenlandsk_skat: float = 0.0, dbo_fritaget: bool = False) -> Boligskat:
    """Årets skatter for hele boligen. For en bolig i udlandet (014g) er `grundlag_direkte` sand: grundlaget er
    `ejendomsvaerdi` selv, der er ingen grundskyld, og `udenlandsk_skat` trækkes fra efter nedslagene (§ 27)."""
    udenlandsk_skat = max(0.0, udenlandsk_skat)
    if dbo_fritaget:
        return Boligskat(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, udenlandsk_skat, 0.0)
    evs = ejendomsvaerdiskat(ejendomsvaerdi, o, grundlag_direkte)
    n1998 = min(evs, nedslag_1998(ejendomsvaerdi, type_, o, grundlag_direkte)) if erhvervet_senest_1998 else 0.0
    evs -= n1998
    pn = min(evs, pensionistnedslag(anvendelse, nedslagsindkomst, gift, o)) if pensionist else 0.0
    modregnet = min(evs - pn, udenlandsk_skat)
    gs = (grundskyld(grundvaerdi, o.grundskyld(kommune), o)
          if grundvaerdi > 0 and kommune and not grundlag_direkte else 0.0)
    rabat = min(max(0.0, skatterabat or 0.0), evs - pn - modregnet + gs)
    return Boligskat(evs - pn - modregnet, n1998, pn, gs, rabat, evs + gs, udenlandsk_skat, modregnet)


def indefrysning(forskelsbeloeb: float, o: Regelopslag) -> float:
    """Årets lån: forskelsbeløbet, medmindre det er højst bagatelgrænsen (§ 51, stk. 3)."""
    return forskelsbeloeb if forskelsbeloeb > o.v("ejendom.indefrysning.bagatelgraense") else 0.0




@dataclass
class Boligskattegaeld:
    """Boligskattegælden i tre dele for hele boligen (014k, research-014k R901–R903).

    - `gammel`: lån for grundskyldsstigninger 2018–2023 hos kommunen, med registrets rente (i dag 0).
    - `indefrysning`: indefrysningslån fra 2024 (ESL § 46).
    - `pensionistlaan`: lån til grundskylden (ESL §§ 53–65). Nye lån kræver friværdi i den offentlige ejendomsværdi;
      når den ikke rækker, stopper de.
    Begge forrentes af hovedstolen: "Der beregnes ikke renters rente" (ESL § 61, stk. 1; research-014v R1006). Gælden
    i dag regnes som hovedstol, fordi borgeren kun kender den samlede gæld (forenkling
    `indefrysning_gaeld_som_hovedstol`)."""
    gammel: float = 0.0
    indefrysning: float = 0.0
    pensionistlaan: float = 0.0
    hovedstol: float = 0.0                       # pensionistlånets hovedstol
    hovedstol_indefrysning: float | None = None  # indefrysningslånets hovedstol; None = gælden i dag
    stoppet: bool = False

    def __post_init__(self) -> None:
        if self.hovedstol_indefrysning is None:
            self.hovedstol_indefrysning = self.indefrysning

    @property
    def i_alt(self) -> float:
        return self.gammel + self.indefrysning + self.pensionistlaan

    def aar(self, o: Regelopslag, frosset: float, nyt_pensionistlaan: float) -> None:
        """Årets renter og lån. Renten regnes af gælden primo; årets lån lægges til ved årets udgang."""
        self.gammel *= 1 + o.v("ejendom.indefrysning.rente_gammel")
        if self.hovedstol_indefrysning or frosset:
            self.indefrysning += self.hovedstol_indefrysning * o.v("ejendom.indefrysning.rente") + frosset
            self.hovedstol_indefrysning += frosset
        if self.hovedstol or nyt_pensionistlaan:
            self.pensionistlaan += self.hovedstol * o.v("ejendom.pensionistlaan.rente") + nyt_pensionistlaan
            self.hovedstol += nyt_pensionistlaan


def pensionistlaan(gaeld: Boligskattegaeld, grundskyld: float, frosset: float, rest: float, ejendomsvaerdi: float,
                   restgaeld: float) -> float:
    """Årets pensionistlån: hele grundskylden minus det, der indefryses (det trækkes fra grundskylden først),
    højst det, der ellers skulle betales. Lånet kræver friværdi i den offentlige ejendomsværdi efter al gæld
    (realkredit og boligskattegæld primo); rækker den ikke, stopper nye lån for altid."""
    beloeb = max(0.0, min(grundskyld - frosset, rest))
    if gaeld.stoppet or not beloeb:
        return 0.0
    if ejendomsvaerdi - restgaeld - gaeld.i_alt < beloeb:
        gaeld.stoppet = True
        return 0.0
    return beloeb
