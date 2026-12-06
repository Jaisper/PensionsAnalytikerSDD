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


def indefrosset_gaeld(primo: float, aarets_laan: float, o: Regelopslag) -> float:
    """Gælden ved årets udgang: renten tilskrives ved årets udgang (§ 61, stk. 3), årets lån lægges til."""
    return primo * (1 + o.v("ejendom.indefrysning.rente")) + aarets_laan
