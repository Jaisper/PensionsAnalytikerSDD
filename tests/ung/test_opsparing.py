"""U08 T801–T803: rente-på-rente i kernen (spec SC-002 til SC-005, research R1–R2).

Opsparingen regnes måned for måned med indbetaling sidst i måneden og månedlig rente (1 + r)^(1/12) − 1 med
årets reale afkast (FR-002). Alle beløb er i dagens kroner.
"""
from datetime import date

import pytest

from pensionskerne.opsparing import (aktivklassernes_afkast, forventet_folkepensionsalder, maanedlig_opsparing,
                                     pensionens_afkast, real)
from pensionskerne.register.opslag import Regelopslag

O = Regelopslag(2026, 2026, 0.0)


def slut(beloeb, rente, maaneder, **kw):
    return maanedlig_opsparing(beloeb, [rente] * (maaneder // 12 + 1), maaneder, **kw)[-1]


# ── SC-005: forventet folkepensionsalder ─────────────────────────────────────

@pytest.mark.parametrize("foedt,gaeldende,anbefaling", [
    (date(2001, 1, 1), 74.5, 72),      # Faktaark 1a, tabel 1
    (date(2000, 12, 1), 74, 72),
    (date(1993, 7, 1), 73.5, 72),
    (date(1993, 6, 1), 73.5, 71.5),
    (date(2005, 7, 1), 75, 72.5),
])
def test_forventet_folkepensionsalder(foedt, gaeldende, anbefaling):
    assert forventet_folkepensionsalder(foedt, O, "gaeldende") == (gaeldende, "forventet")
    assert forventet_folkepensionsalder(foedt, O, "anbefaling") == (anbefaling, "forventet")


def test_vedtaget_alder_har_forrang():
    assert forventet_folkepensionsalder(date(1972, 3, 1), O, "gaeldende") == (70, "vedtaget")
    assert forventet_folkepensionsalder(date(1968, 3, 1), O, "anbefaling") == (69, "vedtaget")


# ── SC-002 og SC-003: fast realt afkast 3 % ──────────────────────────────────

@pytest.mark.parametrize("maaneder,saldo", [(480, 458_595), (360, 289_357), (594, 672_998), (522, 530_678)])
def test_opsparing_ved_3_procent(maaneder, saldo):
    p = slut(500, 0.03, maaneder)
    assert round(p.saldo) == saldo and p.indbetalt == 500 * maaneder and p.maaned == maaneder


def test_punkter_pr_helt_aar_og_til_sidst():
    punkter = maanedlig_opsparing(500, [0.03] * 3, 30)
    assert [p.maaned for p in punkter] == [0, 12, 24, 30]
    assert punkter[0].saldo == 0 and punkter[1].indbetalt == 6_000


def test_kun_de_foerste_10_aar():
    assert round(slut(500, 0.03, 480, til=120).saldo) == 169_238


def test_start_om_10_aar():
    nu, senere = slut(500, 0.03, 480), slut(500, 0.03, 480, fra=120)
    assert senere.indbetalt == 500 * 360 and round(senere.saldo) == 289_357
    assert nu.saldo - senere.saldo == pytest.approx(458_595 - 289_357, abs=1)


def test_1_kr_i_40_aar_og_omkostninger():
    assert round(1.03 ** 40, 2) == 3.26
    assert round(slut(500, 0.03, 480).saldo - slut(500, 0.025, 480).saldo) == 49_566


# ── SC-004: aktivklasser med faste testsatser ────────────────────────────────

@pytest.mark.parametrize("nominel,saldo", [(0.010, 198_436), (0.034, 318_962), (0.066, 656_894)])
def test_aktivklasser_med_testsatser(nominel, saldo):
    assert round(slut(500, real(nominel, 0.02), 480).saldo) == saldo


def test_aktivklasserne_med_registrets_tal():
    k = aktivklassernes_afkast(O, bankrente=0.01, aar=40)
    assert list(k) == ["bank", "obligationer", "blandet", "aktier"]
    saldi = {n: maanedlig_opsparing(500, x.real_pr_aar, 480)[-1].saldo for n, x in k.items()}
    assert saldi["bank"] < saldi["obligationer"] < saldi["blandet"] < saldi["aktier"]
    assert k["bank"].sigma == 0 < k["obligationer"].sigma < k["blandet"].sigma < k["aktier"].sigma
    assert k["aktier"].real_pr_aar[0] == pytest.approx(real(0.066, 0.018))      # Rådet år 1–5, før omkostninger
    assert k["aktier"].real_pr_aar[20] == pytest.approx(real(0.065, 0.02))       # år 11+: 'Aktier'
    hoejere = aktivklassernes_afkast(O, bankrente=0.03, aar=40)["bank"]
    assert hoejere.real_pr_aar[0] == pytest.approx(real(0.03, 0.018))


# ── Pensionens afkast fra 035 ────────────────────────────────────────────────

def test_pensionens_tre_stier_er_reale_og_ordnede():
    s = pensionens_afkast(date(2001, 3, 1), date(2026, 10, 25), 49, O)
    assert set(s) == {"lav", "forventet", "hoej"} and all(len(x) == 49 for x in s.values())
    for lav, fv, hoej in zip(s["lav"], s["forventet"], s["hoej"]):
        assert lav <= fv + 1e-12 and fv <= hoej + 1e-12     # år 1: depotet er tomt, så stierne er ens
    assert sum(s["lav"]) < sum(s["forventet"]) < sum(s["hoej"])
    assert 0.01 < sum(s["forventet"]) / 49 < 0.05          # realt efter PAL og omkostninger


# ── T804: hele siden i kernen ────────────────────────────────────────────────

from pensionskerne import UgyldigtInput  # noqa: E402
from pensionskerne.opsparing import Horisont, ung  # noqa: E402

IDAG = date(2026, 10, 25)
FOEDT = date(2001, 3, 1)       # 25 år og 7 måneder; 2001:1 → 74½ år (gældende) og 72 år (anbefaling)


def u(**kw):
    return ung(**{"foedselsdato": FOEDT, "beregningsdato": IDAG, "maaned_beloeb": 500.0,
                  "horisont": Horisont("pension"), "satsaar": 2026, **kw})


def test_til_pension_er_den_forventede_alder():
    r = u()
    assert (r.folkepensionsalder, r.status, r.tidligste_udbetaling, r.slutalder) == (74.5, "forventet", 71.5, 74.5)
    assert r.maaneder == round((74.5 - 25 - 7 / 12) * 12)
    assert r.anden_folkepensionsalder == 72
    f = r.forloeb["forventet"]
    assert f[-1].indbetalt == 500 * r.maaneder
    assert r.forloeb["lav"][-1].saldo < f[-1].saldo < r.forloeb["hoej"][-1].saldo
    assert "forenkling:ung_aarlige_stier_fordelt_paa_maaneder" in r.flag


@pytest.mark.parametrize("horisont,slutalder", [
    (Horisont("tidligste"), 71.5), (Horisont("alder", 40), 40), (Horisont("aar", 5), None), (Horisont("aar", 10), None)])
def test_horisonter(horisont, slutalder):
    r = u(horisont=horisont)
    if slutalder is not None:
        assert r.slutalder == slutalder
    else:
        assert r.maaneder == horisont.vaerdi * 12


def test_anbefalingen_flytter_horisonten_og_beloebet():
    g, a = u(), u(scenarie="anbefaling")
    assert a.slutalder == 72 and a.anden_folkepensionsalder == 74.5
    assert a.forloeb["forventet"][-1].saldo < g.forloeb["forventet"][-1].saldo


def test_sammenligningerne_er_kroner_fra_kernen():
    r = u()
    s = r.sammenligninger
    f = r.forloeb["forventet"][-1]
    assert s["afkast"] == pytest.approx(f.saldo - f.indbetalt)
    assert 0 < s["udskydelse"] < f.saldo and 0 < s["foerste_10"] < f.saldo
    assert s["en_krone"] > 1 and s["omkostning"] > 0


def test_beloebet_skalerer_lineaert():
    a, b = u(maaned_beloeb=500.0), u(maaned_beloeb=1000.0)
    assert b.forloeb["forventet"][-1].saldo == pytest.approx(2 * a.forloeb["forventet"][-1].saldo)
    assert b.sammenligninger["en_krone"] == a.sammenligninger["en_krone"]


def test_aktivklasser_for_fire_horisonter():
    r = u()
    assert r.aktivklasser.horisonter == [5, 10, 20, 40]
    for k in r.aktivklasser.klasser.values():
        assert len(k["saldo"]) == 4 and k["saldo"] == sorted(k["saldo"])
    assert r.aktivklasser.klasser["aktier"]["daarligt_aar"][-1] < 0 < r.aktivklasser.klasser["bank"]["daarligt_aar"][-1]


@pytest.mark.parametrize("kw,felt", [
    ({"horisont": Horisont("aar", 0)}, "horisont"),
    ({"horisont": Horisont("alder", 80)}, "horisont"),
    ({"horisont": Horisont("alder", 25)}, "horisont"),
    ({"maaned_beloeb": -1.0}, "maaned_beloeb"),
    ({"horisont": Horisont("uge")}, "horisont"),
])
def test_ugyldigt_input(kw, felt):
    with pytest.raises(UgyldigtInput) as fejl:
        u(**kw)
    assert fejl.value.felt == felt


@pytest.mark.parametrize("foedt", [date(1990, 1, 1), date(1965, 6, 1)])
def test_over_35_eller_foer_1971_henvises(foedt):
    r = u(foedselsdato=foedt)
    assert r.henvis and r.forloeb == {}


# ── Det, man allerede har sparet op (produktejer 2026-12-09) ─────────────────

def test_startsaldo_vokser_med_afkastet():
    p = maanedlig_opsparing(0, [0.03] * 11, 120, startsaldo=10_000)
    assert p[0].saldo == p[0].indbetalt == 10_000
    assert p[-1].indbetalt == 10_000 and round(p[-1].saldo) == round(10_000 * 1.03 ** 10)
    med, uden = slut(500, 0.03, 120, startsaldo=10_000), slut(500, 0.03, 120)
    assert med.saldo == pytest.approx(uden.saldo + 10_000 * 1.03 ** 10)


def test_startsaldo_i_ung():
    med, uden = u(startsaldo=20_000), u()
    fm, fu = med.forloeb["forventet"], uden.forloeb["forventet"]
    assert fm[0].saldo == 20_000 and fm[-1].indbetalt == fu[-1].indbetalt + 20_000
    assert fm[-1].saldo > fu[-1].saldo + 20_000
    assert "forenkling:ung_startsaldo_som_ekstra" in med.flag and "forenkling:ung_startsaldo_som_ekstra" not in uden.flag
    # Udskydelsen handler om de månedlige beløb; omkostningen rammer hele saldoen.
    assert med.sammenligninger["udskydelse"] == pytest.approx(uden.sammenligninger["udskydelse"])
    assert med.sammenligninger["omkostning"] > uden.sammenligninger["omkostning"]
    assert all(m > n for m, n in zip(med.aktivklasser.klasser["aktier"]["saldo"], uden.aktivklasser.klasser["aktier"]["saldo"]))


def test_startsaldo_kun_med_ekstra_opsparing_paa_nul():
    r = u(maaned_beloeb=0.0, startsaldo=5_000)
    assert r.forloeb["forventet"][-1].indbetalt == 5_000 and r.forloeb["forventet"][-1].saldo > 5_000


def test_negativ_startsaldo_er_en_fejl():
    with pytest.raises(UgyldigtInput) as e:
        u(startsaldo=-1)
    assert e.value.felt == "startsaldo"
