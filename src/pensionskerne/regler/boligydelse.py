"""Boligydelse til folkepensionister, der lejer (feature 014f; research-014f R501–R505).

Lov om individuel boligstøtte (LBK nr. 995 af 01/07/2025):
- § 8 a: formuetillæg til husstandsindkomsten (0 %, 10 % og 20 % over to grænser).
- § 12, stk. 2: boligudgiften medregnes for 65 m² for én person og 20 m² for hver ekstra person.
- § 14, stk. 1: højst en årlig boligudgift.
- § 21: 75 % af boligudgiften med et tillæg minus 22,5 % af husstandsindkomsten over en grænse;
  egenbetalingen er mindst 11 % af indkomsten og mindst et fast beløb (stk. 2).
- § 23, stk. 1: højst en årlig ydelse. § 24: et beløb, der er deleligt med 12. § 33: under minimum udbetales intet.
Huslejen er uden varme, vand og el (§ 10, stk. 2; forenkling `boligydelse_husleje_uden_forbrug`).
"""
from __future__ import annotations

from ..register.opslag import Regelopslag


def formuetillaeg(formue: float, o: Regelopslag) -> float:
    g1, g2 = o.v("boligydelse.formue.graense_1"), o.v("boligydelse.formue.graense_2")
    return (o.v("boligydelse.formue.sats_1") * max(0.0, min(formue, g2) - g1)
            + o.v("boligydelse.formue.sats_2") * max(0.0, formue - g2))


def boligudgift(husleje_aar: float, areal: float | None, personer: int, o: Regelopslag) -> float:
    """Årets boligudgift efter arealgrænsen og loftet. Ukendt areal: ingen nedsættelse."""
    udgift = husleje_aar
    if areal:
        tilladt = o.v("boligydelse.areal_en") + o.v("boligydelse.areal_pr_person") * max(0, personer - 1)
        udgift *= min(1.0, tilladt / areal)
    return min(udgift, o.v("boligydelse.maks_boligudgift"))


def boligydelse(boligudgift_aar: float, husstandsindkomst: float, o: Regelopslag) -> float:
    """Årets boligydelse (§§ 21, 23, 24 og 33) af boligudgiften efter § 12 og § 14 og husstandsindkomsten
    inkl. formuetillæg."""
    if boligudgift_aar <= 0:
        return 0.0
    ydelse = (o.v("boligydelse.andel_boligudgift") * boligudgift_aar + o.v("boligydelse.tillaeg")
              - o.v("boligydelse.aftrapning") * max(0.0, husstandsindkomst - o.v("boligydelse.indkomstgraense")))
    egen = max(o.v("boligydelse.egenbetaling_andel") * husstandsindkomst, o.v("boligydelse.egenbetaling_min"))
    ydelse = min(ydelse, boligudgift_aar - egen, o.v("boligydelse.maks"))
    ydelse = (ydelse // 12) * 12 if ydelse > 0 else 0.0
    return ydelse if ydelse >= o.v("boligydelse.minimum") else 0.0
