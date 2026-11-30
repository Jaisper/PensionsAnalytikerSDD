"""Feature 042a — "Find bedste plan" med en opdelt ratepension. Værnet "ingen nye huller i indkomsten" (007) måles
for en opdelt ordning mod det mildeste af borgerens plan og samme ordning uopdelt (produktejeren 2026-11-30), så en
opdeling aldrig gør søgningen strengere end uden."""
from dataclasses import replace
from datetime import date

from pensionskerne import Antagelser, Delordning, Ordning, Pensionsprofil, beregn
from pensionskerne.opdeling import udfold
from pensionskerne.optimering import _reference, _reference_for, optimer

DATO = date(2026, 11, 26)
ANT = Antagelser(afkast_efter_pal=0.03, inflation=0.02)
RATE = Ordning("o1", "ratepension", 10_000_000, 65, oprettet=date(2010, 1, 1), udbetaling_aar=10,
               opdeling=(Delordning(0.5, 65, 10), Delordning(0.5, 75, 10)))
PROFIL = Pensionsprofil(foedselsdato=date(1963, 5, 1), civilstand="enlig", kommune="aarhus", likvid_formue=50_000,
                        ordninger=(RATE,))


def test_vaernet_er_mildest_af_delt_og_uopdelt():
    delt = udfold(PROFIL)
    egen = _reference(beregn(delt, ANT, 2026, DATO, med_spaend=False), delt)
    mild = _reference_for(PROFIL, ANT, 2026, DATO)
    assert mild.maaned == egen.maaned and mild.vindue == egen.vindue    # målet er stadig din egen plan
    assert mild.hardship_aar > egen.hardship_aar                        # uopdelt slutter tidligere
    assert mild.laveste_raa <= egen.laveste_raa


def test_uden_opdeling_er_vaernet_uaendret():
    uopdelt = replace(PROFIL, ordninger=(replace(RATE, opdeling=()),))
    assert _reference_for(uopdelt, ANT, 2026, DATO) == _reference(
        beregn(uopdelt, ANT, 2026, DATO, med_spaend=False), uopdelt)


def test_find_bedste_plan_flytter_forloebene():
    r = optimer(PROFIL, ANT, 2026, DATO)
    assert r.bedste is not None and r.bedste_maaned > r.udgangspunkt_maaned + 1000
    assert set(r.bedste.starter) == {"o1#1", "o1#2"}
    assert all(a >= 10 for a in r.bedste.varighed.values())
