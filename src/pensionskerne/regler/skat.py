"""Indkomstskat af personlig indkomst og positiv nettokapitalindkomst — personskatteloven
§§ 6, 7, 7 a, 8, 10 og 19.

Kapitalindkomst (feature 009: afkast af bufferen) indgår i grundlaget for bund-, kommune- og
kirkeskat og i personfradraget, men i mellem- og topskattegrundlaget kun over bundfradraget
(PSL § 7, stk. 1). Den del af et skattebånd, der skyldes kapitalindkomst, har skatteloftet for
kapitalindkomst (PSL § 19, stk. 2). Kapitalindkomsten lægges oven på den personlige indkomst.

Ægtefæller (feature 012): den uudnyttede skatteværdi af den ene ægtefælles personfradrag
nedsætter den andens skatter (PSL § 10, stk. 3), og ligger den ene ægtefælles positive
nettokapitalindkomst under bundfradraget, forhøjes den andens bundfradrag med forskellen
(PSL § 7, stk. 5). Overførslerne beregnes af husstanden og gives ind her.

Løn (feature 017): ligningsmæssige fradrag (beskæftigelses-, job- og seniorfradrag) nedsætter
den skattepligtige indkomst, som er grundlaget for kommune- og kirkeskat, men ikke for bund-,
mellem- eller topskat (PSL §§ 6–7). Personfradraget regnes derfor for hvert grundlag for sig.

Negativ nettokapitalindkomst (feature 014b: renter og bidrag på lån) trækkes fra i den skattepligtige
indkomst (kommune- og kirkeskat), men ikke i bundskattens grundlag, som kun har positiv nettokapitalindkomst
(PSL § 6, stk. 1). For gifte modregnes den enes negative i den andens positive før bundskatten (§ 6, stk.
3). Der gives et nedslag på en procentdel af den negative nettokapitalindkomst op til en grænse; for gifte
forhøjes grænsen med ægtefællens ubrugte del, efter at ægtefællens positive er modregnet (§ 11, stk. 1–3).
Et nedslag, der ikke kan udnyttes, overføres ikke til ægtefællen (§ 11, stk. 4): en forenkling.

Pensionsudbetalinger og offentlige ydelser (folkepension, ATP, ældrecheck, mediecheck)
er personlig indkomst UDEN arbejdsmarkedsbidrag: AM-bidrag betales ved indbetaling til
en pensionsordning, aldrig ved udbetaling (domænegrundlag A1).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from ..register.opslag import Regelopslag

TRIN = ("mellemskat", "topskat", "toptopskat")


@dataclass(frozen=True)
class Skatteberegning:
    personlig_indkomst: float
    flad_skat: float            # bund + kommune + kirke af hele PI
    personfradrag_vaerdi: float
    progressiv: float           # mellem + top + top-top før skatteloft
    loftnedslag: float          # skrå skatteloft (PSL § 19)
    total: float
    kapitalindkomst: float = 0.0
    skat_kapitalindkomst: float = 0.0   # merskatten af kapitalindkomsten (marginalt, oven på PI)
    uudnyttet_personfradrag: float = 0.0  # skatteværdi, ægtefællen kan bruge (PSL § 10, stk. 3)
    # Skatten pr. type efter personfradrag (feature 020): bundskat, kommuneskat, kirkeskat,
    # mellemskat, topskat, toptopskat, skatteloft_nedslag og aegtefaelle_nedsaettelse.
    fordeling: dict[str, float] = field(default_factory=dict)


def _trin(o: Regelopslag) -> list[tuple[float, float, float]]:
    """Skattetrinnene (grænse, sats, skatteloft) i rækkefølge."""
    return o.husk("skat.trin", lambda: [
        (o.v(f"skat.{navn}.graense"), o.v(f"skat.{navn}.sats"), o.v(f"skat.skatteloft.{navn}"))
        for navn in TRIN
    ])


def progressiv_skat(pi: float, kommuneskat: float, o: Regelopslag, ki_over: float = 0.0) -> tuple[float, float]:
    """Mellem-, top- og top-topskat og nedslaget efter det skrå skatteloft.

    Grundlaget er personlig indkomst plus kapitalindkomst over bundfradraget (`ki_over`), som
    lægges øverst. Hvert trin rammer alt grundlag over trinnets grænse; i båndet mellem to
    grænser er marginalsatsen summen af de ramte trinsatser. Overstiger bundskat +
    kommuneskat + den samlede trinsats loftet, nedsættes trinsatsen med det overskydende
    (PSL § 19): trinnets loft for personlig indkomst, kapitalindkomstens loft for den del af
    båndet, der ligger over den personlige indkomst. Kirkeskat indgår ikke i loftet.
    """
    bundskat = o.v("skat.bundskat")
    trin = _trin(o)
    loft_ki = o.v("skat.skatteloft.kapitalindkomst") if ki_over > 0 else None
    grundlag = pi + ki_over
    brutto = nedslag = 0.0
    samlet_trinsats = 0.0
    for i, (graense, sats, loft) in enumerate(trin):
        samlet_trinsats += sats
        if grundlag <= graense:
            break
        naeste_graense = trin[i + 1][0] if i + 1 < len(trin) else math.inf
        fra, til = graense, min(grundlag, naeste_graense)
        brutto += (til - fra) * samlet_trinsats
        for del_fra, del_til, loft_her in ((fra, min(til, pi), loft), (max(fra, pi), til, loft_ki)):
            if del_til > del_fra:
                overskydende = bundskat + kommuneskat + samlet_trinsats - loft_her
                nedslag += (del_til - del_fra) * min(samlet_trinsats, max(0.0, overskydende))
    return brutto, nedslag


def _beregn(pi: float, ki: float, kommuneskat: float, kirkeskat: float, o: Regelopslag,
            overfoert: float = 0.0, ekstra_ki_bundfradrag: float = 0.0, lmf: float = 0.0,
            bund_ki: float | None = None, negativ_ki: float = 0.0, ekstra_graense: float = 0.0) -> Skatteberegning:
    """`ki` er nettokapitalindkomsten (kan være negativ, 014b). `bund_ki` er den positive kapitalindkomst i
    bundskattens grundlag efter § 6, stk. 3; `negativ_ki` og `ekstra_graense` er grundlaget for § 11."""
    bund_sats = o.v("skat.bundskat")
    kommune_sats = kommuneskat + kirkeskat
    grundlag = pi + (max(0.0, ki) if bund_ki is None else bund_ki)  # bundskat: kun positiv (§ 6)
    skattepligtig = max(0.0, pi + ki - lmf)             # kommune- og kirkeskat
    flad = grundlag * bund_sats + skattepligtig * kommune_sats
    pf = o.v("skat.personfradrag")
    personfradrag = min(pf, max(0.0, grundlag)) * bund_sats + min(pf, skattepligtig) * kommune_sats
    uudnyttet = max(0.0, pf - max(0.0, grundlag)) * bund_sats + max(0.0, pf - skattepligtig) * kommune_sats
    # Ægtefællens uudnyttede skatteværdi nedsætter skatterne efter § 9 — højst til 0.
    nedsaettelse = min(overfoert, max(0.0, flad - personfradrag))
    # Under 1 kr. er regnestøj (en tømt buffer); den giver ingen skat og skal ikke spores, så sporingen er
    # ens i CPython og Pyodide (SC-006).
    ki_over = max(0.0, ki - o.v("skat.kapitalindkomst.bundfradrag") - ekstra_ki_bundfradrag) if ki >= 1 else 0.0
    progressiv, nedslag = progressiv_skat(pi, kommuneskat, o, ki_over)
    # § 11: nedslag for negativ nettokapitalindkomst, modregnet i skatterne (højst til nul).
    kap_nedslag = 0.0
    if negativ_ki > 0:
        kap_nedslag = o.v("skat.kapitalindkomst.nedslag.sats") * min(
            negativ_ki, o.v("skat.kapitalindkomst.nedslag.graense") + ekstra_graense)
    total = max(0.0, flad - personfradrag - nedsaettelse + progressiv - nedslag - kap_nedslag)
    # Fordelingen pr. type (020): hvert trin rammer grundlaget over trinnets grænse; summen er
    # `progressiv`. Bund-, kommune- og kirkeskat efter personfradrag pr. grundlag.
    trin_grundlag = pi + ki_over
    fordeling = {
        "bundskat": max(0.0, grundlag - pf) * bund_sats,
        "kommuneskat": max(0.0, skattepligtig - pf) * kommuneskat,
        "kirkeskat": max(0.0, skattepligtig - pf) * kirkeskat,
        **{navn: sats * max(0.0, trin_grundlag - graense) for navn, (graense, sats, _) in zip(TRIN, _trin(o))},
        "skatteloft_nedslag": nedslag,
        "aegtefaelle_nedsaettelse": nedsaettelse,
    }
    if kap_nedslag:
        fordeling["kapitalindkomst_nedslag"] = kap_nedslag  # 014b
    return Skatteberegning(pi, flad, personfradrag, progressiv, nedslag, total, kapitalindkomst=ki,
                           uudnyttet_personfradrag=uudnyttet, fordeling=fordeling)


def beregn_skat(pi: float, kommuneskat: float, kirkeskat: float, o: Regelopslag,
                kapitalindkomst: float = 0.0, overfoert_personfradrag: float = 0.0,
                ekstra_ki_bundfradrag: float = 0.0, ligningsmaessige_fradrag: float = 0.0,
                partner_kapitalindkomst: float | None = None) -> Skatteberegning:
    """Samlet skat af årets personlige indkomst og nettokapitalindkomst. Kapitalindkomsten kan være negativ
    (renter og bidrag, 014b). `overfoert_personfradrag` og `ekstra_ki_bundfradrag` er ægtefællens uudnyttede
    (kun gifte, PSL § 10, stk. 3, og § 7, stk. 5). `partner_kapitalindkomst` er ægtefællens
    nettokapitalindkomst (kun gifte; None ellers) til § 6, stk. 3, og § 11, stk. 3.
    `skat_kapitalindkomst` er skattens ændring på grund af kapitalindkomsten (negativ ved et fradrag)."""
    lmf = ligningsmaessige_fradrag
    uden = _beregn(pi, 0.0, kommuneskat, kirkeskat, o, overfoert_personfradrag, lmf=lmf)
    ki = kapitalindkomst
    if ki == 0:
        return uden
    p = partner_kapitalindkomst or 0.0
    bund_ki = max(0.0, ki + min(0.0, p)) if ki > 0 else 0.0   # § 6, stk. 3
    negativ = max(0.0, -ki)
    ekstra_graense = 0.0
    if negativ > 0 and partner_kapitalindkomst is not None:     # § 11, stk. 3
        negativ = max(0.0, negativ - max(0.0, p))
        ekstra_graense = max(0.0, o.v("skat.kapitalindkomst.nedslag.graense") - max(0.0, -p))
    med = _beregn(pi, ki, kommuneskat, kirkeskat, o, overfoert_personfradrag, ekstra_ki_bundfradrag, lmf,
                  bund_ki=bund_ki, negativ_ki=negativ, ekstra_graense=ekstra_graense)
    return replace(med, kapitalindkomst=ki, skat_kapitalindkomst=med.total - uden.total)


def fordel(total: float, brutto_pr_kilde: dict[str, float]) -> dict[str, float]:
    """Fordeler den samlede skat forholdsmæssigt på indkomstkilderne (FR-024).

    Summen af andelene er lig totalen. Fordelingen er en præsentationskonvention:
    loven beskatter den samlede indkomst, ikke de enkelte kilder.
    """
    pi = sum(brutto_pr_kilde.values())
    if pi <= 0:
        return {k: 0.0 for k in brutto_pr_kilde}
    return {k: total * b / pi for k, b in brutto_pr_kilde.items()}
