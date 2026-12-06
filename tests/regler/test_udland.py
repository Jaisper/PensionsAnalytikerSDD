"""014g T304–T305: boliger i udlandet (ESL §§ 3, 14 og 27; research-014g R301–R306).

Kurs SEK 0,6651 og EUR 7,4731 kr. (registret, Nationalbanken 4.12.2026). Satser 2026.
- Grundlaget for udlandet er beløbet selv (§ 14): 1.500.000 × 5,1 ‰ = 7.650 kr.
- Ingen grundskyld uden for Danmark.
- § 27: den udenlandske skat trækkes fra efter 1998- og pensionistnedslaget, højst den danske skat.
- Sverige: fastighetsavgift = min(0,75 % · taxeringsvärde, 10.425 SEK) · kurs.
"""
from datetime import date

import pytest

from pensionskerne.model import Bolig
from pensionskerne.register import valutakurser
from pensionskerne.register.opslag import Regelopslag
from pensionskerne.regler import udland
from pensionskerne.regler.ejendomsskat import boligskat

SEK = valutakurser().kurser["SEK"]
EUR = valutakurser().kurser["EUR"]


def o():
    return Regelopslag(2026, 2026, 0.0)


def skat(grundlag, udenlandsk, pensionist=False, dbo=False, rabat=None, anvendelse="fritid", n1998=False):
    return boligskat(grundlag, 500_000, "aarhus", "sommerhus", anvendelse, n1998, pensionist, 0.0, False, rabat, o(),
                     grundlag_direkte=True, udenlandsk_skat=udenlandsk, dbo_fritaget=dbo)


def test_kursen_er_som_i_registret():
    assert SEK == pytest.approx(0.6651) and EUR == pytest.approx(7.4731)


def test_grundlaget_direkte_og_ingen_grundskyld():
    s = skat(1_500_000, 0.0)
    assert s.ejendomsvaerdiskat == pytest.approx(7_650) and s.grundskyld == 0
    assert s.skat == pytest.approx(7_650)


def test_udenlandsk_skat_under_den_danske_modregnes_fuldt():
    s = skat(1_500_000, 4_000.0, pensionist=True)          # pensionistnedslag fritid 2.000
    assert s.pensionistnedslag == 2_000
    assert s.modregnet == pytest.approx(4_000)
    assert s.ejendomsvaerdiskat == pytest.approx(7_650 - 2_000 - 4_000)
    assert s.udenlandsk_skat == 4_000
    assert s.skat == pytest.approx(7_650 - 2_000)          # i alt det samme som den danske skat


def test_modregning_hoejst_den_danske_skat():
    s = skat(1_000_000, 7_000.0)
    assert s.modregnet == pytest.approx(5_100) and s.ejendomsvaerdiskat == 0
    assert s.skat == pytest.approx(7_000)                   # den udenlandske skat er højere


def test_1998_nedslag_ogsaa_i_udlandet():
    s = skat(1_000_000, 0.0, n1998=True)                    # § 23 1 ‰ + § 24 2,1 ‰ (under loftet 1.200)
    assert s.nedslag_1998 == pytest.approx(1_000 + 1_200)


def test_dbo_fritaget_betaler_kun_den_lokale_skat():
    s = skat(1_000_000, 3_000.0, pensionist=True, dbo=True, rabat=500)
    assert (s.ejendomsvaerdiskat, s.pensionistnedslag, s.modregnet, s.skatterabat) == (0, 0, 0, 0)
    assert s.skat == pytest.approx(3_000)


def test_danske_boliger_uaendrede():
    a = boligskat(3_000_000, 1_000_000, "aarhus", "parcelhus", "helaar", False, False, 0.0, False, None, o())
    assert a.ejendomsvaerdiskat == pytest.approx(12_240) and a.grundskyld == pytest.approx(4_800)
    assert a.udenlandsk_skat == 0 and a.modregnet == 0


# ── T305: lokal skat pr. land ────────────────────────────────────────────────

SVENSK = Bolig(id="se", type="sommerhus", anvendelse="fritid", land="SE", valuta="SEK",
               ejendomsvaerdi=1_500_000, taxeringsvaerdi=1_000_000)


@pytest.mark.parametrize("taxv,sek", [(1_000_000, 7_500), (2_000_000, 10_425), (0, 0)])
def test_fastighetsavgift_med_og_uden_loft(taxv, sek):
    b = Bolig(**{**SVENSK.__dict__, "taxeringsvaerdi": taxv})
    assert udland.lokal_skat(b, 1.0, o()) == pytest.approx(sek * SEK)


def test_fastighetsavgift_foelger_vaeksten():
    assert udland.lokal_skat(SVENSK, 1.1, o()) == pytest.approx(7_500 * 1.1 * SEK)


def test_andet_land_tastet_i_lokal_valuta():
    b = Bolig(id="es", type="sommerhus", anvendelse="fritid", land="andet", valuta="EUR",
              ejendomsvaerdi=1_000_000, lokal_skat_aar=1_000)
    assert udland.lokal_skat(b, 1.0, o()) == pytest.approx(1_000 * EUR)
    assert udland.lokal_skat(Bolig(**{**b.__dict__, "lokal_skat_aar": None}), 1.0, o()) == 0


def test_danmark_har_ingen_lokal_skat():
    assert udland.lokal_skat(Bolig(id="dk", type="parcelhus", ejendomsvaerdi=1), 1.0, o()) == 0


def test_kursen_spores():
    r = o()
    udland.lokal_skat(SVENSK, 1.0, r)
    assert {"valuta.kurser", "ejendom.se.fastighetsavgift.sats", "ejendom.se.fastighetsavgift.takbelopp"} <= set(r.brugt)
