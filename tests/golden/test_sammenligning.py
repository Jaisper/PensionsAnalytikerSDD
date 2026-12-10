"""Feature 043 T4301/T4302 — nøgletal, sammenligning og dækning af et behov (FR-002, FR-006, SC-002, SC-003)."""
from dataclasses import replace
from datetime import date

import pytest
from hypothesis import given, strategies as st

from pensionskerne import Antagelser, Loen, Ordning, Pensionsprofil, beregn
from pensionskerne.sammenligning import Noegletal, daekning, noegletal, samlet, sammenlign
from pensionsoverblik.visning import byg_visning
from tests.conftest import BEREGNINGSDATO

RATE = Ordning("rate", "ratepension", 1_500_000, 65, oprettet=date(2010, 1, 1), udbetaling_aar=15)


def person(stop=None, **kw):
    std = dict(foedselsdato=date(1966, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=15_000,
               likvid_formue=200_000, ordninger=(RATE,), loen=Loen(480_000, stop_alder=stop) if stop else None)
    std.update(kw)
    return Pensionsprofil(**std)


EGNE = Antagelser(afkast_efter_pal=0.03, inflation=0.02)


def regn(profil, ant=EGNE):
    return beregn(profil, ant, 2026, BEREGNINGSDATO)


def test_fast_beloeb_er_hovedtallet():
    res = regn(person(stop=66))
    n = noegletal(res)
    h = byg_visning(res)["hovedtal"]
    assert round(n.fast_maaned, -2) == h["maaned"]
    assert n.fra_alder == h["fra_alder"] == 66 and n.til_alder == h["til_alder"]
    assert n.foerste_aar == 1966 + 66 and n.sidste_aar == 1966 + n.til_alder
    assert n.foedselsaar == 1966


def test_pr_aar_er_grafens_linje_pr_kalenderaar():
    res = regn(person(stop=66))
    n = noegletal(res)
    linje = {a.kalenderaar: j.jaevn * a.realfaktor / 12 for j, a in zip(res.jaevn.aar, res.aar)
             if n.fra_alder <= a.alder <= n.til_alder}
    assert n.pr_aar == pytest.approx(linje)
    assert min(n.pr_aar.values()) == pytest.approx(n.fast_maaned)


def test_skat_folkepension_og_formue():
    res = regn(person(stop=66))
    n = noegletal(res)
    til = [a for a in res.aar if a.alder <= n.til_alder]
    assert n.skat_i_alt == pytest.approx(sum((a.skat_i_alt + a.skat_opsparing) * a.realfaktor for a in til))
    assert n.folkepension_i_alt == pytest.approx(sum(k.brutto * a.realfaktor for a in til for k in a.kilder
                                                     if k.type in ("grundbeloeb", "pensionstillaeg")))
    assert n.folkepension_i_alt > 0
    f = next(f for f in res.formue if f.alder == n.til_alder)
    assert n.formue_slut == pytest.approx((f.i_plan + f.uden_for_plan) * f.realfaktor)


def test_lavt_afkast_fra_egne_antagelser():
    lav = regn(person(stop=66), replace(EGNE, afkast_efter_pal=0.02))
    n = noegletal(regn(person(stop=66)), lav=lav)
    assert n.lav_maaned == pytest.approx(noegletal(lav).fast_maaned)
    assert n.lav_maaned < n.fast_maaned
    assert n.lav_pr_aar == pytest.approx(noegletal(lav).pr_aar)
    assert noegletal(regn(person(stop=66))).lav_maaned is None


def test_lavt_afkast_fra_branchestandarden():
    res = regn(person(stop=66), Antagelser(beregningsgrundlag="branchestandard"))
    n = noegletal(res)
    assert n.lav_maaned == pytest.approx(noegletal(res.prognose["lav"]).fast_maaned)
    assert n.lav_maaned < n.fast_maaned


def test_sc003_stop_et_aar_senere():
    a, b = noegletal(regn(person(stop=66))), noegletal(regn(person(stop=67)))
    f = sammenlign(a, b)
    assert f.fast_maaned == pytest.approx(b.fast_maaned - a.fast_maaned)
    assert f.fast_maaned > 0  # et år mere med løn og et år kortere udbetaling
    assert f.foerste_aar == 1
    assert f.skat_i_alt == pytest.approx(b.skat_i_alt - a.skat_i_alt)
    assert f.formue_slut == pytest.approx(b.formue_slut - a.formue_slut)
    assert f.pr_aar[1966 + 66] == pytest.approx(-a.pr_aar[1966 + 66])  # B udbetaler ikke endnu


def test_samlet_er_summen():
    a = noegletal(regn(person(stop=66)))
    b = noegletal(regn(person(stop=67, foedselsdato=date(1968, 6, 1))))
    s = samlet(a, b)
    assert s.fast_maaned == pytest.approx(a.fast_maaned + b.fast_maaned)
    assert s.skat_i_alt == pytest.approx(a.skat_i_alt + b.skat_i_alt)
    assert s.foerste_aar == min(a.foerste_aar, b.foerste_aar) and s.sidste_aar == max(a.sidste_aar, b.sidste_aar)
    k = 1966 + 66
    assert s.pr_aar[k] == pytest.approx(a.pr_aar.get(k, 0.0) + b.pr_aar.get(k, 0.0))
    assert s.foedselsaar is None and s.lav_maaned is None


def _n(pr_aar, lav=None, foedt=1960):
    return Noegletal(fast_maaned=min(pr_aar.values()), fra_alder=min(pr_aar) - foedt, til_alder=max(pr_aar) - foedt,
                     foerste_aar=min(pr_aar), sidste_aar=max(pr_aar), pr_aar=pr_aar, skat_i_alt=0.0,
                     folkepension_i_alt=0.0, formue_slut=0.0, foedselsaar=foedt,
                     lav_maaned=min(lav.values()) if lav else None, lav_pr_aar=lav)


def test_us4_mangler_ved_lavt_afkast():
    n = _n({2027: 23_000, 2028: 23_000, 2029: 23_000}, lav={2027: 22_500, 2028: 20_500, 2029: 21_000})
    d = daekning(n, 22_000)
    assert not d.daekket and d.lavt
    assert d.fra_aar == 2028 and d.fra_alder == 68
    assert d.mangler_maaned == pytest.approx(1_500)


def test_us4_daekket_i_alle_aar():
    d = daekning(_n({2027: 23_000}, lav={2027: 22_000}), 22_000)
    assert d.daekket and d.mangler_maaned == 0 and d.fra_aar is None


def test_us4_uden_lavt_forloeb_bruges_det_forventede():
    d = daekning(_n({2027: 21_000}), 22_000)
    assert not d.daekket and not d.lavt and d.mangler_maaned == pytest.approx(1_000)


beloeb = st.floats(0, 100_000, allow_nan=False)
noegle = st.builds(
    lambda pr, lav, skat, fp, formue: Noegletal(
        fast_maaned=min(pr.values()), fra_alder=60, til_alder=60 + len(pr), foerste_aar=min(pr), sidste_aar=max(pr),
        pr_aar=pr, skat_i_alt=skat, folkepension_i_alt=fp, formue_slut=formue, foedselsaar=None,
        lav_maaned=lav, lav_pr_aar=None),
    st.dictionaries(st.integers(2026, 2080), beloeb, min_size=1, max_size=20),
    st.one_of(st.none(), beloeb), beloeb, beloeb, beloeb)


@given(noegle)
def test_sc002_sammenlign_med_sig_selv_er_nul(a):
    f = sammenlign(a, a)
    assert f.fast_maaned == f.skat_i_alt == f.folkepension_i_alt == f.formue_slut == 0
    assert f.foerste_aar == f.sidste_aar == 0
    assert all(x == 0 for x in f.pr_aar.values())
    assert f.lav_maaned in (None, 0)


@given(noegle, noegle)
def test_sc002_sammenlign_er_antisymmetrisk(a, b):
    f, g = sammenlign(a, b), sammenlign(b, a)
    assert f.fast_maaned == -g.fast_maaned and f.formue_slut == -g.formue_slut
    assert f.foerste_aar == -g.foerste_aar and f.skat_i_alt == -g.skat_i_alt
    assert f.pr_aar == {k: -v for k, v in g.pr_aar.items()}
    assert (f.lav_maaned is None) == (g.lav_maaned is None)
