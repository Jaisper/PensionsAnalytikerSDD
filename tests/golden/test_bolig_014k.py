"""014k: boligskattegæld i tre dele og pensionistlån (014 US8, FR-016–FR-020, SC-010–SC-011).

Kilder (research-014k):
- Gamle indefrysningslån (før 2024) ligger i kommunerne og "er fortsat rentefri" (Vurderingsportalen,
  indefrysningslån). Rente 0 i registret (`ejendom.indefrysning.rente_gammel`).
- Indefrysningslån fra 2024: grundrenten med 25 % nedslag, 2,16 % i 2026 (ESL § 61, stk. 2–3). "Der beregnes
  ikke renters rente" (ESL § 61, stk. 1, 2. pkt., lov nr. 678 af 3.6.2023, læst; uændret af lov nr. 1214/2024 og
  1779/2025). Golden case ændret 2026-12-09 fra rentes rente til simpel rente af hovedstolen (research-014v
  R1006). Gælden i dag regnes som hovedstol (forenkling `indefrysning_gaeld_som_hovedstol`).
- Pensionistlån: ESL §§ 53–55 og 57–65 (lov nr. 678 af 3.6.2023). Lån til hele grundskylden, samme rente
  (2,16 % i 2026), "Der opkræves ikke renters rente af pensionistlån", sikkerhed i friværdien af den
  seneste offentlige ejendomsværdi; "Lånet stopper, hvis der ikke er friværdi" (Vurderingsportalen,
  pensionistlån, vilkår og betingelser).

Inflation og satsregulering 0, satsår 2026 i alle år. Parcelhus i Aarhus, ejendomsværdi 3.000.000 og
grundværdi 1.000.000 kr.: grundskyld 800.000 × 6,00 ‰ = 4.800 kr. Født 1958: folkepensionist fra i år.
"""
from dataclasses import replace

import pytest

from pensionskerne import UgyldigtInput, beregn
from tests.conftest import BEREGNINGSDATO
from tests.golden.test_bolig import HUS, NUL, pensionist, yngre

GRUNDSKYLD = 4_800
RENTE = 0.0216


def regn(*boliger, profil=pensionist):
    return beregn(profil(*boliger), NUL, 2026, BEREGNINGSDATO)


# ── SC-011: uden boligskattegæld og pensionistlån er alt som før ────────────────

def test_uden_ny_gaeld_er_boligen_uaendret():
    a = regn(HUS).aar[0].boliger[0]
    assert (a.gaeld_gammel, a.gaeld_indefrysning, a.gaeld_pensionistlaan, a.pensionistlaan) == (0, 0, 0, 0)
    assert a.indefrosset_gaeld == 0


# ── FR-016: tre dele med hver sin rente ──────────────────────────────────────

def test_tre_gaeldsdele_vokser_med_hver_sin_rente():
    hus = replace(HUS, indefrosset_gaeld_gammel=20_000, indefrosset_gaeld=30_000, pensionistlaan_gaeld=10_000)
    res = regn(hus)
    for n, a in enumerate(res.aar[:3], start=1):
        b = a.boliger[0]
        assert b.gaeld_gammel == pytest.approx(20_000)                      # rentefri
        assert b.gaeld_indefrysning == pytest.approx(30_000 * (1 + n * RENTE))  # ingen renters rente (§ 61)
        assert b.gaeld_pensionistlaan == pytest.approx(10_000 * (1 + n * RENTE))  # ingen rentes rente
        assert b.indefrosset_gaeld == pytest.approx(b.gaeld_gammel + b.gaeld_indefrysning + b.gaeld_pensionistlaan)
        assert b.frivaerdi == pytest.approx(b.vaerdi - b.indefrosset_gaeld)


def test_gamle_laan_giver_en_advarsel_om_rente():
    koder = {a.kode for a in regn(replace(HUS, indefrosset_gaeld_gammel=20_000)).advarsler}
    assert "BOLIG_GAMLE_LAAN_RENTE" in koder
    assert "BOLIG_GAMLE_LAAN_RENTE" not in {a.kode for a in regn(HUS).advarsler}


# ── FR-017: pensionistlån til grundskylden (SC-010: over 10 år) ─────────────────

def test_pensionistlaan_over_ti_aar():
    uden = regn(HUS)
    res = regn(replace(HUS, pensionistlaan=True))
    hovedstol = saldo = 0.0
    for a, u in zip(res.aar[:10], uden.aar[:10]):
        b = a.boliger[0]
        saldo += hovedstol * RENTE + GRUNDSKYLD   # renten af hovedstolen primo, årets lån lægges til
        hovedstol += GRUNDSKYLD
        assert b.pensionistlaan == pytest.approx(GRUNDSKYLD)
        assert b.gaeld_pensionistlaan == pytest.approx(saldo)
        assert b.betalt == pytest.approx(u.boliger[0].betalt - GRUNDSKYLD)
        assert b.frivaerdi == pytest.approx(u.boliger[0].frivaerdi - saldo)
    # 10 × 4.800 + 2,16 % × 4.800 × (0 + 1 + … + 9)
    assert res.aar[9].boliger[0].gaeld_pensionistlaan == pytest.approx(48_000 + 0.0216 * 4_800 * 45)


def test_intet_pensionistlaan_foer_folkepensionsalderen():
    res = regn(replace(HUS, pensionistlaan=True), profil=yngre)
    for a in res.aar:
        b = a.boliger[0]
        assert (b.pensionistlaan > 0) == (a.alder >= res.folkepensionsalder), a.alder


def test_indefrysning_traekkes_fra_grundskylden_foerst():
    hus = replace(HUS, pensionistlaan=True, indefrysning_aar=1_000)
    b = regn(hus).aar[0].boliger[0]
    assert b.indefrosset == 1_000
    assert b.pensionistlaan == pytest.approx(GRUNDSKYLD - 1_000)


def test_pensionistlaan_stopper_uden_frivaerdi():
    # Friværdi i den offentlige vurdering: 3.000.000 − 2.990.000 = 10.000 ≥ 4.800 i år. Næste år er gælden
    # vokset over vurderingen, og nye lån stopper (Vurderingsportalen: "Lånet stopper, hvis der ikke er friværdi").
    hus = replace(HUS, pensionistlaan=True, pensionistlaan_gaeld=2_990_000)
    res = regn(hus)
    assert res.aar[0].boliger[0].pensionistlaan == pytest.approx(GRUNDSKYLD)
    assert all(a.boliger[0].pensionistlaan == 0 for a in res.aar[1:])
    stop = [a for a in res.advarsler if a.kode == "BOLIG_PENSIONISTLAAN_STOPPER"]
    assert stop and stop[0].aldre[0] == res.aar[1].alder


def test_kun_en_ejendom_med_pensionistlaan():
    hus2 = replace(HUS, id="sommerhus", type="sommerhus", anvendelse="fritid", pensionistlaan=True)
    with pytest.raises(UgyldigtInput) as fejl:
        regn(replace(HUS, pensionistlaan=True), hus2)
    assert fejl.value.felt == "boliger[sommerhus].pensionistlaan"
    assert "én ejendom" in fejl.value.besked


@pytest.mark.parametrize("aendring", [{"land": "SE", "valuta": "SEK", "taxeringsvaerdi": 1_000_000}, {"type": "andel"}])
def test_pensionistlaan_kun_for_danske_ejerboliger(aendring):
    with pytest.raises(UgyldigtInput) as fejl:
        regn(replace(HUS, pensionistlaan=True, **aendring))
    assert fejl.value.felt == "boliger[hus].pensionistlaan"


@pytest.mark.parametrize("felt", ["indefrosset_gaeld_gammel", "pensionistlaan_gaeld"])
def test_negativ_gaeld_afvises(felt):
    with pytest.raises(UgyldigtInput) as fejl:
        regn(replace(HUS, **{felt: -1}))
    assert fejl.value.felt == f"boliger[hus].{felt}"


# ── FR-019: indefrysning fravalgt fra et år ──────────────────────────────────

def test_indefrysning_fravalgt_fra_naeste_aar():
    hus = replace(HUS, indefrysning_aar=1_000, indefrosset_gaeld=10_000, indefrysning_stop_aar=2027)
    res = regn(hus)
    b0, b1 = res.aar[0].boliger[0], res.aar[1].boliger[0]
    assert b0.indefrosset == 1_000 and b1.indefrosset == 0
    assert b1.gaeld_indefrysning == pytest.approx(b0.gaeld_indefrysning + (10_000 + 1_000) * RENTE)  # af hovedstolen
    assert b1.betalt == pytest.approx(b0.betalt + 1_000)


# ── FR-020: renten kan ikke trækkes fra ──────────────────────────────────────

def test_renten_paa_boligskattegaeld_er_ikke_kapitalindkomst():
    uden = regn(HUS)
    med = regn(replace(HUS, indefrosset_gaeld_gammel=50_000, indefrosset_gaeld=50_000, pensionistlaan_gaeld=50_000,
                       pensionistlaan=True))
    assert [a.nettokapitalindkomst for a in med.aar] == [a.nettokapitalindkomst for a in uden.aar]
    assert [a.skat_i_alt for a in med.aar] == [a.skat_i_alt for a in uden.aar]


# ── FR-018: al boligskattegæld indfries ved salg (SC-010) ────────────────────

def test_al_boligskattegaeld_indfries_ved_salg():
    hus = replace(HUS, indefrosset_gaeld_gammel=20_000, indefrosset_gaeld=30_000, pensionistlaan_gaeld=10_000,
                  pensionistlaan=True, salgsaar=2028, salgspris=3_500_000, salgsomkostninger=100_000)
    res = regn(hus)
    salgsaar = next(a for a in res.aar if a.kalenderaar == 2028)
    b = salgsaar.boliger[0]
    assert b.provenu == pytest.approx(3_500_000 - 100_000 - b.indefrosset_gaeld)
    assert all(not a.boliger or a.boliger[0].indefrosset_gaeld == 0 for a in res.aar if a.kalenderaar > 2028)


# ── research-014v R1006: ingen renters rente, heller ikke på nye indefrysningslån ─────────────────

def test_aarets_indefrysning_forrentes_af_hovedstolen():
    from pensionskerne.regler.ejendomsskat import Boligskattegaeld
    from pensionskerne.register.opslag import Regelopslag

    o = Regelopslag(2026, 2026, 0.0)
    g = Boligskattegaeld(indefrysning=10_000)
    g.aar(o, 1_000, 0.0)                       # år 1: rente af 10.000, årets lån lægges til ved udgangen
    assert g.indefrysning == pytest.approx(10_000 * (1 + RENTE) + 1_000)
    g.aar(o, 0.0, 0.0)                         # år 2: rente af hovedstolen 11.000, ikke af renterne
    assert g.indefrysning == pytest.approx(10_000 * (1 + RENTE) + 1_000 + 11_000 * RENTE)


# ── research-014v R1004: indefrysning af ejendomsværdiskat for en bolig i udlandet (ESL §§ 47, 56, stk. 2) ──

def test_udenlandsk_bolig_kan_indefryse_ejendomsvaerdiskat():
    from tests.golden.test_bolig_udland import SVENSK
    hus = replace(SVENSK, indefrysning_aar=2_000, indefrosset_gaeld=5_000)
    b = regn(hus).aar[0].boliger[0]
    assert b.indefrosset == pytest.approx(2_000) and b.grundskyld == 0
    assert b.gaeld_indefrysning == pytest.approx(5_000 * (1 + RENTE) + 2_000)


def test_udenlandsk_bolig_har_ingen_gamle_laan_eller_pensionistlaan():
    from tests.golden.test_bolig_udland import SVENSK
    with pytest.raises(UgyldigtInput) as e:
        regn(replace(SVENSK, indefrosset_gaeld_gammel=1_000))
    assert e.value.felt.endswith("indefrosset_gaeld_gammel")
