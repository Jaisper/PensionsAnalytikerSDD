"""014e T203: boligprisernes udvikling (spec "Boligværdi og prisudvikling", beslutningerne 2026-12-06).

Forventet = ½ · områdets geometriske reale vækst i vinduet (krympning mod 0 % realt). Lav og høj =
forventet ∓ 1,28 · σ / √t, hvor σ er standardafvigelsen af de årlige reale ændringer. Real serie =
EJ56-årsgennemsnit (hele år) / PRIS8. Uafhængig beregning direkte på registrets rå tal.
"""
import statistics

import pytest

from pensionskerne import boligpris as bp
from pensionskerne.register import boligpriser
from pensionskerne.register.opslag import Regelopslag


def o():
    return Regelopslag(2026, 2026, 0.0)


def uafhaengig_serie(omr, kat):
    b = boligpriser()
    pr = {}
    for t, v in b.ej56[kat][omr]:
        pr.setdefault(int(t[:4]), []).append(v)
    return {a: sum(q) / 4 / b.pris8[a] for a, q in sorted(pr.items()) if len(q) == 4 and a in b.pris8}


@pytest.mark.parametrize("type_,kat", [("parcelhus", "0111"), ("raekkehus", "0111"),
                                       ("ejerlejlighed", "2103"), ("sommerhus", "0801")])
def test_boligtypen_giver_ej56_kategorien(type_, kat):
    assert bp.KATEGORI[type_] == kat


def test_aarhus_bruger_landsdelen_oestjylland():
    p = bp.prisudvikling("Aarhus", "parcelhus", None, o())
    assert (p.omraade, p.aarsag) == ("09", None)
    assert p.serie == pytest.approx(uafhaengig_serie("09", "0111"))
    assert (p.fra, p.til) == (1992, 2025)


@pytest.mark.parametrize("kommune,type_,aarsag", [
    ("Bornholm", "ejerlejlighed", "ingen_data"),   # ingen ejerlejligheder på Bornholm i EJ56
    ("Bornholm", "parcelhus", "faa_aar"),          # først fra 2006: under 20 hele år
    ("København", "sommerhus", "ingen_data"),
])
def test_faa_handler_falder_tilbage_til_regionen(kommune, type_, aarsag):
    p = bp.prisudvikling(kommune, type_, None, o())
    assert (p.omraade, p.aarsag) == ("084", aarsag)


def test_niveauerne_mod_en_uafhaengig_beregning():
    for vindue in (None, 20, 10):
        p = bp.prisudvikling("Aarhus", "parcelhus", vindue, o())
        s = uafhaengig_serie("09", "0111")
        til = max(s)
        fra = min(s) if vindue is None else til - vindue
        geo = (s[til] / s[fra]) ** (1 / (til - fra)) - 1
        aendringer = [s[a] / s[a - 1] - 1 for a in range(fra + 1, til + 1)]
        assert p.forventet == pytest.approx(0.5 * geo)
        assert p.sigma == pytest.approx(statistics.stdev(aendringer))
        assert (p.fra, p.til) == (fra, til)


def test_hele_landet_som_i_research():
    p = bp.prisudvikling_for("000", "0111", None, o())
    assert p.forventet == pytest.approx(0.0132, abs=0.0002)
    assert p.sigma == pytest.approx(0.067, abs=0.001)


def test_tragten():
    p = bp.prisudvikling("Aarhus", "parcelhus", None, o())
    assert bp.vaekstfaktor(p, 0, "forventet") == 1.0
    for t in (1, 10, 20):
        f = bp.vaekstfaktor(p, t, "forventet")
        assert f == pytest.approx((1 + p.forventet) ** t)
        d = 1.28 * p.sigma / t ** 0.5
        assert bp.vaekstfaktor(p, t, "lav") == pytest.approx((1 + p.forventet - d) ** t)
        assert bp.vaekstfaktor(p, t, "hoej") == pytest.approx((1 + p.forventet + d) ** t)


def test_opslaget_spores():
    r = o()
    bp.prisudvikling("Aarhus", "parcelhus", None, r)
    assert {"boligpriser.ej56", "boligpriser.pris8", "boligpriser.geografi"} <= set(r.brugt)


# ── 014g T314: Sverige (SCB, research-014g R307) ──────────────────────────────

from pensionskerne.register import boligpriser_se  # noqa: E402

SNAPSHOT_SKAANE = (0.0144, 0.0754)  # forventet og σ, Skåne län, småhuse, hele serien


def uafhaengig_serie_se(kategori, omr):
    b = boligpriser_se()
    return {a: v / b.kpi[a] for a, v in b.serier[kategori][omr] if a in b.kpi}


@pytest.mark.parametrize("type_,kat", [("parcelhus", "smaahus"), ("raekkehus", "smaahus"), ("sommerhus", "fritid")])
def test_svensk_boligtype_giver_scb_tabellen(type_, kat):
    assert bp.SE_KATEGORI[type_] == kat


def test_snapshot_skaane_smaahus_mod_et_fastfrosset_udtraek():
    """Forventet, σ, lav og høj for Skåne län genberegnes fra udtrækket (boligpriser_se.toml)."""
    for vindue in (None, 20, 10):
        p = bp.prisudvikling_se("12", "parcelhus", vindue, o())
        s = uafhaengig_serie_se("smaahus", "12")
        til = max(s)
        fra = min(s) if vindue is None else til - vindue
        geo = (s[til] / s[fra]) ** (1 / (til - fra)) - 1
        aendringer = [s[a] / s[a - 1] - 1 for a in range(fra + 1, til + 1)]
        assert (p.omraade, p.omraade_navn, p.aarsag, p.land) == ("12", "Skåne län", None, "SE")
        assert (p.fra, p.til) == (fra, til)
        assert p.forventet == pytest.approx(0.5 * geo)
        assert p.sigma == pytest.approx(statistics.stdev(aendringer))
        for t in (1, 10, 30):
            d = 1.28 * p.sigma / t ** 0.5
            assert bp.vaekstfaktor(p, t, "lav") == pytest.approx((1 + p.forventet - d) ** t)
            assert bp.vaekstfaktor(p, t, "hoej") == pytest.approx((1 + p.forventet + d) ** t)
    assert bp.prisudvikling_se("12", "parcelhus", None, o()).fra == 1990


def test_snapshot_tal_fra_udtraekket_2026_12_07():
    """Fastfrosne tal: ændres kun, når udtrækket hentes igen (med begrundelse)."""
    b = boligpriser_se()
    assert b.hentet == "2026-12-07"
    p = bp.prisudvikling_se("12", "parcelhus", None, o())
    assert (round(p.forventet, 4), round(p.sigma, 4)) == SNAPSHOT_SKAANE


def test_fritidshuse_i_et_laen_uden_region_bruger_riket_med_aarsag():
    p = bp.prisudvikling_se("03", "sommerhus", None, o())          # Uppsala: ikke opgjort pr. län
    assert (p.omraade, p.omraade_navn, p.aarsag) == ("00", "Riket", "ikke_pr_laen")
    assert p.fra == 1980                                            # KPI fra 1980


@pytest.mark.parametrize("laen,region", [("01", "01"), ("12", "RIKS4"), ("10", "RIKS4"), ("25", "RIKS8")])
def test_fritidshuse_i_laen_der_er_hele_regioner(laen, region):
    p = bp.prisudvikling_se(laen, "sommerhus", None, o())
    assert (p.omraade, p.aarsag) == (region, None)


def test_uden_laen_er_det_riket():
    p = bp.prisudvikling_se(None, "parcelhus", None, o())
    assert (p.omraade, p.omraade_navn, p.aarsag) == ("00", "Riket", None)


def test_laen_uden_data_falder_tilbage_til_riket(monkeypatch):
    b = boligpriser_se()
    tom = {**b.serier, "smaahus": {k: v for k, v in b.serier["smaahus"].items() if k != "20"}}
    from dataclasses import replace as erstat
    monkeypatch.setattr(o().__class__, "boligpriser_se", lambda self: erstat(b, serier=tom))
    p = bp.prisudvikling_se("20", "parcelhus", None, o())
    assert (p.omraade, p.aarsag) == ("00", "ingen_data")
