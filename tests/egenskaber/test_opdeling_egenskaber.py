"""Feature 042 T003 (SC-004) — udfoldningen af en opdelt ratepension: delordningernes saldi og indbetalinger
summerer til kildens, og enhver gyldig opdeling overholder § 11 A pr. delordning."""
from dataclasses import replace

from hypothesis import given, settings, strategies as st

from pensionskerne import beregn
from pensionskerne.model import Delordning
from pensionskerne.opdeling import udfold
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_opdelt_ratepension import ANT, PROFIL


SIDSTE_RATE = 93


@st.composite
def opdelinger(draw):
    n = draw(st.integers(min_value=2, max_value=3))
    vaegte = draw(st.lists(st.integers(min_value=1, max_value=9), min_size=n, max_size=n))
    starter = draw(st.lists(st.integers(min_value=63, max_value=75), min_size=n, max_size=n))
    # Kun lovlige forløb: sidste rate senest som SIDSTE_RATE-årig (PBL § 11 A, 30 år efter
    # pensionsudbetalingsalderen 63 for en aftale fra 2010, født 1964).
    varigheder = [draw(st.integers(min_value=10, max_value=min(20, SIDSTE_RATE - s + 1))) for s in starter]
    return tuple(Delordning(v / sum(vaegte), s, a) for v, s, a in zip(vaegte, starter, varigheder))


@given(opdelinger(), st.floats(min_value=0, max_value=50_000))
@settings(max_examples=40, deadline=None)
def test_saldi_summerer_og_paragraf_11_a_holder(dele, indbetaling):
    kilde = replace(PROFIL.ordninger[0], opdeling=dele, aarlig_indbetaling=indbetaling)
    profil = replace(PROFIL, ordninger=(kilde,))
    ud = udfold(profil).ordninger
    assert len(ud) == len(dele) and all(o.del_af == "rate" and not o.opdeling for o in ud)
    assert abs(sum(o.saldo for o in ud) - kilde.saldo) < 1e-6
    assert abs(sum(o.aarlig_indbetaling for o in ud) - indbetaling) < 1e-6
    res = beregn(profil, ANT, 2026, BEREGNINGSDATO)  # validerer § 11 A pr. delordning; kaster ellers
    udbetalt = sum(k.brutto for a in res.aar for k in a.kilder if k.kilde_id.startswith("rate#"))
    if indbetaling == 0:  # afkast 0: alle rater tilsammen er saldoen (§ 11 A, ingen rest)
        assert abs(udbetalt - kilde.saldo) < 1
