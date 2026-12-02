"""014a T009: "Find bedste plan" tager boligskatterne med, når der er boliger.

Målet er beløbet tilbage efter årets betalte boligskatter (`maal_niveau`). Pensionistnedslaget aftrappes
med 5 % af indkomsten over grundbeløbet (ESL § 26), også kapitalindkomsten fra opsparingen, så den
bedste plan kan skifte. Profilen: folkepensionist født 1958, kapitalpension 600.000 kr. og livsvarig
pension 800.000 kr. fra 68 år, parcelhus i Aarhus (ejendomsværdi 4.000.000, grundværdi 1.200.000 kr.).
Uden bolig foreslås kapitalpensionen udbetalt i 10 portioner, med bolig i 12.
"""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Antagelser, Bolig, Ordning, Pensionsprofil, beregn
from pensionskerne.optimering import anvend, fast_niveau, maal_niveau, optimer, vindue
from tests.conftest import BEREGNINGSDATO

ANT = Antagelser(afkast_efter_pal=0.03, inflation=0.02)
HUS = Bolig(id="hus", type="parcelhus", ejendomsvaerdi=4_000_000, grundvaerdi=1_200_000)
PROFIL = Pensionsprofil(foedselsdato=date(1958, 3, 1), civilstand="enlig", kommune="aarhus", atp_aarlig=20_000,
                        ordninger=(Ordning("kap", "kapitalpension", 600_000, 68), Ordning("liv", "livsvarig", 800_000, 68)))


@pytest.fixture(scope="module")
def forslag():
    return optimer(PROFIL, ANT, 2026, BEREGNINGSDATO), optimer(replace(PROFIL, boliger=(HUS,)), ANT, 2026, BEREGNINGSDATO)


def test_uden_bolig_er_maalet_det_faste_beloeb():
    res = beregn(PROFIL, ANT, 2026, BEREGNINGSDATO)
    assert maal_niveau(res, vindue(res)) == fast_niveau(res, vindue(res))


def test_maalet_er_beloebet_efter_boligskat():
    res = beregn(replace(PROFIL, boliger=(HUS,)), ANT, 2026, BEREGNINGSDATO)
    v = vindue(res)
    pr_alder = {a.alder: (j.jaevn - a.boligskat) * a.realfaktor for j, a in zip(res.jaevn.aar, res.aar)}
    assert maal_niveau(res, v) == pytest.approx(min(pr_alder[x] for x in v) / 12)


def test_boligen_aendrer_den_bedste_plan(forslag):
    uden, med = forslag
    assert uden.bedste.form["kap"] == ("portioner", 10)
    assert med.bedste.form["kap"] == ("portioner", 12)


def test_planen_med_bolig_efterlader_mest_efter_boligskat(forslag):
    uden, med = forslag
    mb = replace(PROFIL, boliger=(HUS,))

    def maal(plan):
        p, a = anvend(mb, ANT, plan)
        res = beregn(p, a, 2026, BEREGNINGSDATO)
        return maal_niveau(res, vindue(res))

    assert round(maal(med.bedste)) > round(maal(uden.bedste))
