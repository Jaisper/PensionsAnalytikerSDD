"""014b T102: låneplanen år for år (research-014b R103).

Et realkreditlån betales i fire terminer om året: annuitet med kvartalsrente = rente / 4 over restløbetiden
i kvartaler. Bidraget er bidragssats / 4 af restgælden ved hver termin. Et banklån har tolv terminer.

Regnet i hånden: 1.000.000 kr., 4 %, 30 år, fire terminer:
  r = 0,01, n = 120, A = 1.000.000 · 0,01 / (1 − 1,01^−120) = 14.347,09 kr. pr. termin = 4.782,36 kr. pr. måned
  (det, en låneberegner viser før bidrag og kurs). Restgælden efter k terminer: P·1,01^k − A·(1,01^k − 1)/0,01.
"""
import pytest

from pensionskerne.laan import laaneplan

P, RENTE, AAR = 1_000_000, 0.04, 30


def annuitet(p, r, n):
    return p * r / (1 - (1 + r) ** -n)


def rest(p, r, a, k):
    return p * (1 + r) ** k - a * ((1 + r) ** k - 1) / r


def test_ydelsen_pr_termin_som_en_laaneberegner():
    plan = laaneplan(P, RENTE, 0.0, AAR, 0, "fast", AAR)
    a = annuitet(P, 0.01, 120)
    assert a == pytest.approx(14_347.09, abs=0.01)
    assert plan[0].rente + plan[0].afdrag == pytest.approx(4 * a)
    assert (plan[0].rente + plan[0].afdrag) / 12 == pytest.approx(4_782.36, abs=0.01)


def test_restgaelden_foelger_annuiteten_og_er_nul_til_sidst():
    plan = laaneplan(P, RENTE, 0.0, AAR, 0, "fast", AAR + 5)
    a = annuitet(P, 0.01, 120)
    assert plan[0].restgaeld == pytest.approx(rest(P, 0.01, a, 4))
    assert plan[9].restgaeld == pytest.approx(rest(P, 0.01, a, 40))
    assert plan[AAR - 1].restgaeld == pytest.approx(0, abs=1e-6)
    assert sum(x.afdrag for x in plan) == pytest.approx(P)
    assert all(x.rente == x.afdrag == x.bidrag == 0 for x in plan[AAR:])


def test_bidrag_af_restgaelden_hver_termin():
    plan = laaneplan(P, RENTE, 0.006, AAR, 0, "fast", 1)
    a = annuitet(P, 0.01, 120)
    restgaeld = [rest(P, 0.01, a, k) for k in range(4)]  # primo hver termin
    assert plan[0].bidrag == pytest.approx(sum(r * 0.006 / 4 for r in restgaeld))
    assert plan[0].rente == pytest.approx(sum(r * 0.01 for r in restgaeld))


def test_afdragsfrihed_og_derefter_annuitet_over_resten():
    plan = laaneplan(P, RENTE, 0.0, AAR, 10, "fast", AAR)
    assert all(x.afdrag == 0 and x.rente == pytest.approx(40_000) and x.restgaeld == P for x in plan[:10])
    a = annuitet(P, 0.01, 80)
    assert plan[10].rente + plan[10].afdrag == pytest.approx(4 * a)
    assert plan[AAR - 1].restgaeld == pytest.approx(0, abs=1e-6)


def test_banklaan_har_tolv_terminer():
    plan = laaneplan(100_000, 0.06, 0.0, 10, 0, "bank", 1)
    assert plan[0].rente + plan[0].afdrag == pytest.approx(12 * annuitet(100_000, 0.005, 120))


def test_nul_rente_er_lige_store_afdrag():
    plan = laaneplan(120_000, 0.0, 0.0, 10, 0, "fast", 10)
    assert [x.afdrag for x in plan] == pytest.approx([12_000] * 10)


def test_et_indfriet_laan_giver_ingenting():
    assert all(x.rente == x.afdrag == x.restgaeld == 0 for x in laaneplan(0, RENTE, 0.0, AAR, 0, "fast", 3))


# ── 014b T112: rentestigning fra et år (rentetilpasning) ──────────────────────

def test_rentetillaeg_fra_andet_aar_genberegner_annuiteten():
    """Fra år 2 er renten 4 % + 2 procentpoint. Ydelsen regnes om som en ny annuitet over de resterende
    terminer (som ved en rentetilpasning); år 1 er uændret."""
    uden = laaneplan(P, RENTE, 0.0, AAR, 0, "variabel", AAR)
    med = laaneplan(P, RENTE, 0.0, AAR, 0, "variabel", AAR + 2, rentetillaeg=0.02, tillaeg_fra_aar=2)
    assert med[0] == uden[0]
    a = annuitet(uden[0].restgaeld, 0.06 / 4, 116)
    assert med[1].rente + med[1].afdrag == pytest.approx(4 * a)
    assert med[1].ydelse > uden[1].ydelse
    assert med[AAR - 1].restgaeld == pytest.approx(0, abs=1e-6)
    assert sum(x.afdrag for x in med) == pytest.approx(P)


def test_rentetillaeg_under_afdragsfrihed_giver_kun_hoejere_rente():
    med = laaneplan(P, RENTE, 0.0, AAR, 5, "variabel", 3, rentetillaeg=0.02, tillaeg_fra_aar=2)
    assert med[1].afdrag == 0 and med[1].rente == pytest.approx(P * 0.06)


def test_uden_tillaeg_er_planen_uaendret():
    assert laaneplan(P, RENTE, 0.005, AAR, 3, "variabel", AAR, rentetillaeg=0.0, tillaeg_fra_aar=2) == \
        laaneplan(P, RENTE, 0.005, AAR, 3, "variabel", AAR)
