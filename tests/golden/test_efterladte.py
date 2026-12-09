"""022 T006–T008: hvad hvis partneren dør? Den efterlevende regnes som enlig fra 1. januar i dødsåret X og lægger en
ny plan fra X (clarify og T001, 2026-12-09). Kilder (research-022):

- LSP § 48: efterlevelsespension, 3 måneder med begges sociale pension, når begge modtager social pension.
  Kernen regner i hele år: 3/12 × (afdødes sociale pension + egen som par − egen som enlig) i år X (forenkling
  `efterlevelsespension_aarsbasis`).
- LSP § 39, stk. 5 og § 49: enlig-satser fra X. PSL § 10, stk. 3: ingen overførsel af personfradrag fra X.
- PBL § 20, stk. 1, nr. 1–2: rater og livrente til en begunstiget er personlig indkomst.
- PBL § 25, stk. 1, nr. 6: kapitalpension efter død, afgift 40 %. PBL § 25 A: aldersopsparing skattefri.
- BAL § 3, stk. 1, litra a: ægtefæller betaler ikke boafgift. BAL § 1 og § 3, stk. 1, litra b: samlevere betaler
  15 % af kapitalpensionen over bundfradraget og arver ikke den frie opsparing uden testamente (clarify).

Afkast og inflation 0, så beløbene kan regnes efter.
"""
from dataclasses import replace
from datetime import date

import pytest

from pensionskerne import Aktiv, Antagelser, Ordning, Pensionsprofil, UgyldigtInput
from pensionskerne.efterladte import efterladt
from pensionskerne.husstand import beregn_husstand
from pensionskerne.model import Bolig, Efterlevendedaekning
from pensionskerne.register.opslag import Regelopslag
from pensionsoverblik.visning import _hovedtal
from tests.conftest import BEREGNINGSDATO

NUL = Antagelser(afkast_efter_pal=0.0, inflation=0.0)
SOCIAL = ("grundbeloeb", "pensionstillaeg")


def person(foedt, *ordninger, civilstand="gift", opsparing=(), atp=15_000):
    return Pensionsprofil(foedselsdato=foedt, civilstand=civilstand, kommune="aarhus", opsparing=opsparing,
                          ordninger=ordninger, atp_aarlig=atp)


def raekke(res, kalenderaar):
    return next(a for a in res.aar if a.kalenderaar == kalenderaar)


def brutto(a, *typer):
    return sum(k.brutto for k in a.kilder if k.type in typer)


# Begge er folkepensionister. Afdøde har en ratepension i udbetaling (2024–2033) og en livrente.
DIG = person(date(1955, 8, 1), Ordning("dig_rate", "ratepension", 400_000, 70, oprettet=date(2010, 1, 1),
                                       udbetaling_aar=10))
RATE = Ordning("hans_rate", "ratepension", 800_000, 67, oprettet=date(2010, 1, 1), udbetaling_aar=10)
LIV = Ordning("hans_liv", "livsvarig", 1_000_000, 67, oprettet=date(2010, 1, 1))
AFDOEDE = person(date(1956, 3, 1), RATE, LIV)
X = 2029


def regn(dig=DIG, afdoede=AFDOEDE, doedsaar=X):
    return efterladt(dig, NUL, afdoede, NUL, doedsaar, 2026, BEREGNINGSDATO)


@pytest.fixture(scope="module")
def basis():
    return beregn_husstand(DIG, NUL, AFDOEDE, NUL, 2026, BEREGNINGSDATO)


@pytest.fixture(scope="module")
def e():
    return regn()


# ── T006: ægtefæller, begge pensionister ───────────────────────────────────────

def test_foer_doedsaaret_er_alt_som_i_husstanden(e, basis):
    for k in range(2026, X):
        assert raekke(e.efter, k).netto_i_alt == pytest.approx(raekke(basis.a, k).netto_i_alt), k
    assert e.foer_maaned == _hovedtal(basis.a)["maaned"]                  # hovedtallet før er uændret
    assert e.foer_maaned_husstand == _hovedtal(basis.a)["maaned"] + _hovedtal(basis.b)["maaned"]


def test_efterlevelsespension_tre_maaneder(e, basis):
    # LSP § 48: 3/12 af (afdødes sociale pension + din som par − din som enlig) i dødsåret.
    afdoedes = brutto(raekke(basis.b, X), *SOCIAL)
    din_par = brutto(raekke(basis.a, X), *SOCIAL)
    din_enlig = brutto(raekke(e.efter, X), *SOCIAL)
    assert din_enlig > din_par                                   # enlig-satser fra X (LSP § 49)
    forventet = 3 / 12 * (afdoedes + din_par - din_enlig)
    assert brutto(raekke(e.efter, X), "efterlevelsespension") == pytest.approx(forventet)
    assert e.efterlevelsespension == pytest.approx(forventet)
    assert brutto(raekke(e.efter, X + 1), "efterlevelsespension") == 0


def test_afdoedes_rater_fortsaetter_som_personlig_indkomst(e, basis):
    sidste = max(a.kalenderaar for a in basis.b.aar if brutto(a, "ratepension") > 0)   # som afdøde havde planlagt
    assert sidste > X
    for k in range(X, sidste + 1):
        assert brutto(raekke(e.efter, k), "efterladt_rate") == pytest.approx(brutto(raekke(basis.b, k), "ratepension"))
    assert brutto(raekke(e.efter, sidste + 1), "efterladt_rate") == 0


def test_livrente_uden_daekning_ophoerer(e):
    assert all(brutto(a, "efterladt_livrente") == 0 for a in e.efter.aar)
    assert "EFTERLADT_LIVRENTE_OPHOERER" in {a.kode for a in e.advarsler}


def test_livrente_med_daekning_fortsaetter(basis):
    liv = replace(LIV, efterlevende=Efterlevendedaekning(aar=10, procent=0.6))
    r = regn(afdoede=person(date(1956, 3, 1), RATE, liv))
    for k in range(X, X + 10):
        assert brutto(raekke(r.efter, k), "efterladt_livrente") == pytest.approx(
            0.6 * brutto(raekke(basis.b, k), "livsvarig")), k
    assert brutto(raekke(r.efter, X + 10), "efterladt_livrente") == 0


def test_det_faste_beloeb_efter_er_en_ny_plan(e):
    # Én folkepension med enlig-satser og afdødes rater i stedet for husstandens to indkomster.
    assert e.foer_maaned < e.efter_maaned < e.foer_maaned_husstand
    assert e.efter.jaevn_fra_alder <= X - DIG.foedselsdato.year


# ── T006: ægtefæller, dødsfald før pensionen: kapitalpension, aldersopsparing og fri opsparing ────────

UNG_DIG = person(date(1964, 6, 1), Ordning("dig_rate", "ratepension", 900_000, 67, oprettet=date(2010, 1, 1),
                                           udbetaling_aar=10))
KAP = Ordning("kap", "kapitalpension", 500_000, 67, oprettet=date(2010, 1, 1))
ALD = Ordning("ald", "aldersopsparing", 100_000, 67, oprettet=date(2010, 1, 1))
UNG_AFDOEDE = person(date(1965, 3, 1), KAP, ALD, opsparing=(Aktiv("bank", 200_000),))


def test_kapitalpension_aldersopsparing_og_fri_opsparing_til_aegtefaellen():
    r = regn(UNG_DIG, UNG_AFDOEDE, 2028)
    o = Regelopslag(2026, 2028, 0.0)
    kap = 500_000 * (1 - o.v("ordning.kapitalpension.afgift"))   # PBL § 25, stk. 1, nr. 6
    assert r.arv == pytest.approx(kap + 100_000 + 200_000)        # § 25 A skattefri; ingen boafgift (BAL § 3)
    assert r.boafgift == 0
    assert r.efterlevelsespension == 0                          # ingen af jer får social pension endnu


# ── T007: samlevere ──────────────────────────────────────────────────────────────

def test_samlever_faar_kun_pensionerne_og_betaler_boafgift():
    dig = replace(UNG_DIG, civilstand="samlevende")
    afdoede = replace(UNG_AFDOEDE, civilstand="samlevende")
    r = regn(dig, afdoede, 2028)
    o = Regelopslag(2026, 2028, 0.0)
    kap = 500_000 * (1 - o.v("ordning.kapitalpension.afgift"))
    boafgift = o.v("boafgift.sats") * max(0.0, kap - o.v("boafgift.bundfradrag"))
    assert r.boafgift == pytest.approx(boafgift)
    assert r.arv == pytest.approx(kap - boafgift + 100_000)       # ingen fri opsparing uden testamente
    assert "EFTERLADT_SAMLEVER_TESTAMENTE" in {a.kode for a in r.advarsler}


def test_samlevere_faar_ogsaa_efterlevelsespension(e):
    # LSP § 48 gælder "ægtefæller eller samlevere", der begge modtager social pension (R1).
    r = regn(replace(DIG, civilstand="samlevende"), replace(AFDOEDE, civilstand="samlevende"))
    assert r.efterlevelsespension > 0


# ── T012: boligen ────────────────────────────────────────────────────────────────

HUS = Bolig("hus", "parcelhus", ejendomsvaerdi=3_000_000, grundvaerdi=1_000_000, ejerandel=0.5,
            indefrosset_gaeld=40_000)


def hus(b, k):
    return next(x for x in raekke(b, k).boliger if x.bolig_id == "hus")


def test_afdoedes_ejerandel_og_gaeld_gaar_til_aegtefaellen(basis):
    dig, afdoede = replace(DIG, boliger=(HUS,)), replace(AFDOEDE, boliger=(HUS,))
    b = beregn_husstand(dig, NUL, afdoede, NUL, 2026, BEREGNINGSDATO)
    r = regn(dig, afdoede)
    assert hus(r.efter, X - 1).ejerandel == 0.5 and hus(r.efter, X - 1).grundskyld == pytest.approx(
        hus(b.a, X - 1).grundskyld)
    assert hus(r.efter, X).ejerandel == 1.0                                       # ESL § 60, stk. 1
    assert hus(r.efter, X).indefrosset_gaeld == pytest.approx(hus(b.a, X).indefrosset_gaeld + hus(b.b, X).indefrosset_gaeld,
                                                              rel=0.02)
    assert r.boligudgift == pytest.approx(raekke(r.efter, X).boligudgift) and r.boligudgift > 0


def test_afdoedes_egen_bolig_kommer_med_fra_doedsaaret():
    sommerhus = Bolig("sommer", "parcelhus", ejendomsvaerdi=1_000_000, grundvaerdi=300_000, anvendelse="fritid")
    r = regn(afdoede=replace(AFDOEDE, boliger=(sommerhus,)))
    assert all(x.grundskyld == 0 for k in range(2026, X) for x in raekke(r.efter, k).boliger)
    assert next(x for x in raekke(r.efter, X).boliger if x.bolig_id == "sommer").grundskyld > 0


def test_samlever_arver_ikke_boligen():
    dig = replace(UNG_DIG, civilstand="samlevende", boliger=(HUS,))
    afdoede = replace(UNG_AFDOEDE, civilstand="samlevende", boliger=(HUS,))
    r = regn(dig, afdoede, 2028)
    assert {x.ejerandel for a in r.efter.aar for x in a.boliger} == {0.5}
    assert "EFTERLADT_SAMLEVER_BOLIG" in {a.kode for a in r.advarsler}


# ── T008: kanter ─────────────────────────────────────────────────────────────────

def test_kun_den_ene_er_pensionist_giver_ingen_efterlevelsespension():
    afdoede = person(date(1966, 3, 1), RATE)
    assert regn(DIG, afdoede, X).efterlevelsespension == 0


def test_doedsaar_foer_i_dag_afvises():
    with pytest.raises(UgyldigtInput) as fejl:
        regn(doedsaar=2025)
    assert fejl.value.felt == "doedsaar"


def test_forenklingerne_er_markeret(e):
    flag = {f for a in e.efter.aar for f in a.flag} | set(e.efter.sporing_samlet)
    for f in ("efterladt_intet_personfradrag_doedsaar", "efterlevelsespension_aarsbasis", "efterladt_rater_som_planlagt",
              "efterlevelseshjaelp_ikke_med", "efterladt_atp_ophoerer"):
        assert f"forenkling:{f}" in flag, f
