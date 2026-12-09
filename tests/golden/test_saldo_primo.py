"""022 T004: `Fremskrivning.saldo_primo` – hver ordnings saldo 1. januar pr. kalenderår, fra i dag til og med året,
udbetalingen begynder. Efterladte (022) bruger den til afdødes kapitalpension og aldersopsparing i dødsåret
(PBL § 25, stk. 1, nr. 6 og § 25 A). Afkast og inflation 0, så saldoen vokser kun med indbetalingerne."""
from datetime import date

import pytest

from pensionskerne import Ordning, beregn
from tests.conftest import BEREGNINGSDATO, enlig_profil

FOEDT = date(1963, 5, 1)   # 63 år i 2026; udbetaling fra 66 år (2029)


def _res(nul_antagelser):
    rate = Ordning("rate", "ratepension", 100_000, 66, oprettet=date(2010, 1, 1), udbetaling_aar=10,
                   aarlig_indbetaling=10_000)
    kap = Ordning("kap", "kapitalpension", 50_000, 66, oprettet=date(2010, 1, 1))
    return beregn(enlig_profil(foedselsdato=FOEDT, ordninger=(rate, kap)), nul_antagelser, 2026, BEREGNINGSDATO)


def test_saldo_primo_til_udbetalingsstart(nul_antagelser):
    res = _res(nul_antagelser)
    assert res.saldo_primo["rate"] == pytest.approx({2026: 100_000, 2027: 110_000, 2028: 120_000, 2029: 130_000})
    assert res.saldo_primo["kap"] == pytest.approx({2026: 50_000, 2027: 50_000, 2028: 50_000, 2029: 50_000})


def test_saldoen_i_startaaret_er_den_rateplanen_bruger(nul_antagelser):
    res = _res(nul_antagelser)
    rate = sum(k.brutto for k in res.aar_ved(66).kilder if k.kilde_id == "rate")
    assert rate == pytest.approx(res.saldo_primo["rate"][2029] / 10)   # PBL § 11 A: saldo / resterende år
