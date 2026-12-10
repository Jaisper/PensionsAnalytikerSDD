"""U01 T101–T103: fagkataloget, lønudtrækket og de nye poster i Ungs register (FR-101, FR-102)."""
from pensionskerne import register

NIVEAUER = {"ingen", "eud", "videregaaende"}


def test_kataloget_har_30_til_50_fag_plus_andet():
    k = register.ung_fag()
    assert 30 <= len(k["fag"]) <= 50
    assert len(k["andet"]) >= 5
    assert k["kilde_disco"] and k["kilde_uddannelse"] and k["kilde_laengde"]
    assert k["status_laengde"] in register.STATUSSER


def test_hvert_fag_er_komplet_og_unikt():
    k = register.ung_fag()
    ids = [f["id"] for f in (*k["fag"], *k["andet"])]
    assert len(ids) == len(set(ids))
    for f in k["fag"]:
        assert f["navn"] and f["soeg"] and len(f["disco"]) == 4 and f["disco"].isdigit()
        assert f["niveau"] in NIVEAUER and 0 <= f["uddannelse_aar"] <= 7
    for f in k["andet"]:
        assert f["niveau"] in NIVEAUER and "disco" not in f


def test_udtraekket_daekker_kataloget():
    k, l = register.ung_fag(), register.ung_loen()
    assert l["aar"] >= 2025 and l["status"] == "verificeret"
    for kilde in ("kilde_lons20", "kilde_lons11", "kilde_lons50"):
        assert "Danmarks Statistik" in l[kilde] and str(l["aar"]) in l[kilde]
    for f in k["fag"]:
        assert f["disco"] in l["lons20"] or f["lons11"] in l["lons11"], f["id"]
    for f in (*k["fag"], *k["andet"]):
        assert f["lons11"] in l["lons11"], f["id"]
    assert {"20-24", "40-44", "60-", "TOT"} <= set(l["lons50"])
    for tabel in ("lons20", "lons11", "lons50"):
        for kode, v in l[tabel].items():
            assert 0 < v["pensst"] < v["stand"] and v["mdrsnit"] > 10_000, (tabel, kode)


def test_nye_poster():
    p = register.ung_poster()
    assert p["ung.real_loenvaekst"].vaerdi == 0.012 and p["ung.real_loenvaekst"].status == "verificeret"
    assert p["ung.atp_bidrag"].vaerdi == 297 * 12
    assert p["ung.ekstra_opsparing"].vaerdi == 12_000
    g = p["ung.graenser"].vaerdi
    assert g["loen_min_maaned"] < g["loen_max_maaned"] and 0 < g["pension_max"] < 1
    fj = p["ung.foerste_job"].vaerdi
    assert set(fj["start_alder"]) == NIVEAUER and fj["min_alder"] == 18


def test_hver_laengde_har_en_kilde_fra_uddannelsesguiden():
    # Verificeret 2026-12-09 (produktejer): hvert fag har ug.dk-sidens "Varighed" og URL. Er varigheden et spænd,
    # bruges midten afrundet til kvarte år. Et fag uden fundet side har sin egen status "uverificeret".
    k = register.ung_fag()
    assert k["status_laengde"] == "verificeret"
    for f in k["fag"]:
        assert (f["uddannelse_aar"] * 4) == int(f["uddannelse_aar"] * 4), f["id"]
        if f["niveau"] == "ingen":
            continue
        if f.get("status_laengde") == "uverificeret":
            continue
        assert f["laengde_kilde"].startswith("https://www.ug.dk/"), f["id"]
        assert f["laengde_ug"], f["id"]
