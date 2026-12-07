"""014i T801: omlægning af et lån (research-014i R801).

I omlægningsåret starter et nyt lån med samme restgæld, rente og bidrag. Det har en ny løbetid (højst 30 år) og
op til 10 års afdragsfrihed (lov om realkreditlån §§ 3 og 5; Finans Danmark). Ingen omkostninger (forenkling).
Pensionist født 1958 i Aarhus, parcelhus med ejendomsværdi 3.000.000 kr. Inflation og afkast 0.
"""
from dataclasses import replace

import pytest

from pensionskerne import Bolig, Laan, UgyldigtInput, beregn
from pensionskerne.laan import laaneplan
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig import HUS, NUL, pensionist

LAAN = Laan(id="l1", type="fast", restgaeld=1_000_000, rente=0.03, bidragssats=0.005, restloebetid_aar=20)
OMLAGT = replace(LAAN, omlaegning_aar=2029, omlaegning_loebetid_aar=30, omlaegning_afdragsfri_aar=10)


def regn(laan):
    return beregn(pensionist(replace(HUS, laan=(laan,))), NUL, 2026, BEREGNINGSDATO)


def test_laaneplanen_med_omlaegning():
    foer = laaneplan(1_000_000, 0.03, 0.005, 20, 0, "fast", 3)
    plan = laaneplan(1_000_000, 0.03, 0.005, 20, 0, "fast", 16, omlaeg_nr=4, omlaeg_loebetid=30, omlaeg_fri=10)
    assert [p.restgaeld for p in plan[:3]] == pytest.approx([p.restgaeld for p in foer])
    gaeld = plan[2].restgaeld
    assert all(p.afdrag == 0 for p in plan[3:13])
    assert plan[12].restgaeld == pytest.approx(gaeld)
    assert plan[12].rente == pytest.approx(gaeld * 0.03)
    # Derefter en annuitet over de resterende 20 år (80 terminer)
    r = 0.03 / 4
    ydelse = gaeld * r / (1 - (1 + r) ** -80)
    assert plan[13].rente + plan[13].afdrag == pytest.approx(4 * ydelse, rel=1e-3)


def test_omlaegningen_i_fremskrivningen():
    r = regn(OMLAGT)
    plan = laaneplan(1_000_000, 0.03, 0.005, 20, 0, "fast", 16, omlaeg_nr=4, omlaeg_loebetid=30, omlaeg_fri=10)
    for a, p in zip(r.aar, plan):
        b = a.boliger[0]
        assert (b.rente, b.afdrag, b.restgaeld) == pytest.approx((p.rente, p.afdrag, p.restgaeld))
    assert "forenkling:omlaegning_uden_omkostninger" in r.aar[0].flag
    assert "forenkling:omlaegning_uden_omkostninger" not in regn(LAAN).aar[0].flag


def test_omlaegning_i_aar_kan_forlaenge_loebetiden():
    r = regn(replace(LAAN, omlaegning_aar=2026, omlaegning_loebetid_aar=30, omlaegning_afdragsfri_aar=0))
    assert r.aar[0].boliger[0].afdrag < regn(LAAN).aar[0].boliger[0].afdrag
    assert max(a.alder for a in r.aar if a.boliger and a.boliger[0].restgaeld > 0) > 68 + 20


@pytest.mark.parametrize("laan,felt", [
    (replace(OMLAGT, type="bank"), "type"),
    (replace(OMLAGT, omlaegning_loebetid_aar=31), "omlaegning_loebetid_aar"),
    (replace(OMLAGT, omlaegning_loebetid_aar=None), "omlaegning_loebetid_aar"),
    (replace(OMLAGT, omlaegning_afdragsfri_aar=11), "omlaegning_afdragsfri_aar"),
    (replace(OMLAGT, omlaegning_afdragsfri_aar=31), "omlaegning_afdragsfri_aar"),
    (replace(OMLAGT, omlaegning_aar=2025), "omlaegning_aar"),
    (replace(OMLAGT, omlaegning_aar=2046), "omlaegning_aar"),             # efter lånets sidste år
    (replace(OMLAGT, restgaeld=2_700_000, restloebetid_aar=30), "omlaegning_aar"),  # over 80 % i 2029
])
def test_ugyldig_omlaegning(laan, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        regn(laan)
    assert fejl.value.felt == f"boliger[hus].laan[l1].{felt}"


def test_omlaegning_efter_salg_afvises():
    with pytest.raises(UgyldigtInput) as fejl:
        beregn(pensionist(replace(HUS, salgsaar=2030, laan=(replace(OMLAGT, omlaegning_aar=2031),))), NUL, 2026,
               BEREGNINGSDATO)
    assert fejl.value.felt == "boliger[hus].laan[l1].omlaegning_aar"


def test_omlaegningen_har_et_forbehold():
    assert "OMLAEGNING_FORBEHOLD" in {a.kode for a in regn(OMLAGT).advarsler}
    assert "OMLAEGNING_FORBEHOLD" not in {a.kode for a in regn(LAAN).advarsler}
