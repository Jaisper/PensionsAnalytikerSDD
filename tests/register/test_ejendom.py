"""014a T001–T002: boligskatternes satser i registret med kilde og status."""
import pytest

from pensionskerne import register

# Skatteministeriet, satser og beløbsgrænser, ejendomsskatteloven (2026-kolonnen).
FORVENTET = {
    "ejendom.beskatningsgrundlag": 0.80,
    "ejendom.evs.sats": 0.0051,
    "ejendom.evs.sats_over_graensen": 0.014,
    "ejendom.evs.progressionsgraense": 9_007_000,
    "ejendom.nedslag_1998.sats": 0.001,
    "ejendom.nedslag_1998_ekstra.sats": 0.0021,
    "ejendom.nedslag_1998_ekstra.loft": 1_200,
    "ejendom.pensionistnedslag.helaar": 6_000,
    "ejendom.pensionistnedslag.fritid": 2_000,
    "ejendom.pensionistnedslag.aftrapning": 0.05,
    "ejendom.pensionistnedslag.graense_enlig": 239_800,
    "ejendom.pensionistnedslag.graense_par": 368_800,
    "ejendom.pensionistnedslag.udbytte_enlig": 5_000,
    "ejendom.pensionistnedslag.udbytte_par": 10_000,
    "ejendom.indefrysning.bagatelgraense": 322,
    "ejendom.indefrysning.rente": 0.0216,
}

# Satsreguleres frem i tiden (PSL § 20 eller ejerboligværdiindekset, som kernen fremskriver med
# satsreguleringen). Nedslagene i §§ 24–25 står i loven som faste kronebeløb.
REGULERES = {
    "ejendom.evs.progressionsgraense",
    "ejendom.pensionistnedslag.graense_enlig",
    "ejendom.pensionistnedslag.graense_par",
    "ejendom.indefrysning.bagatelgraense",
}


@pytest.mark.parametrize("id,vaerdi", FORVENTET.items())
def test_satsen_staar_i_registret_med_kilde(id, vaerdi):
    p = register.post(2026, id)
    assert p.vaerdi == pytest.approx(vaerdi)
    assert p.status == "verificeret"
    assert "§" in p.kilde
    assert p.reguleres == (id in REGULERES)


def test_grundskyld_for_alle_98_kommuner():
    reg = register.kommuneregister(2026)
    assert set(reg.grundskyld) == set(reg.satser)
    assert all(0 < p <= register.post(2026, "ejendom.grundskyld.maks").vaerdi for p in reg.grundskyld.values())


@pytest.mark.parametrize("kommune,promille", [
    ("frederiksberg", 3.10), ("kobenhavn", 5.10), ("odense", 5.70), ("aarhus", 6.00), ("varde", 17.70),
])
def test_grundskyld_stemmer_med_top_20_listen(kommune, promille):
    assert register.kommuneregister(2026).grundskyld[kommune] == pytest.approx(promille / 1000)


# 014b T101: skattenedslag for negativ nettokapitalindkomst (PSL § 11, stk. 1–2).
@pytest.mark.parametrize("id,vaerdi", [("skat.kapitalindkomst.nedslag.sats", 0.08),
                                       ("skat.kapitalindkomst.nedslag.graense", 50_000)])
def test_skattenedslag_for_negativ_kapitalindkomst(id, vaerdi):
    p = register.post(2026, id)
    assert p.vaerdi == pytest.approx(vaerdi) and p.status == "verificeret" and "§ 11" in p.kilde
    assert not p.reguleres
