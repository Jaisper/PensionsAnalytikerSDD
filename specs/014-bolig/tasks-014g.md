# Tasks: Bolig (014), del 014g – boliger i udlandet

Test først (Princip IV). Plan: [plan-014g.md](plan-014g.md).

## Trin 0: data

- [x] T301 `scripts/hent_valutakurser.py` og `register/valuta.toml` (Nationalbanken, kr. pr. 100,
  dato og hentedato). Opslag `valutakurs()` med sporing. Test i `tests/register/`.
- [x] T302 Fastighetsavgiftens sats og takbelopp i `register/2026.toml` med kilde.

## Trin 1: kernen

- [x] T303 `Bolig.valuta`, `taxeringsvaerdi`, `lokal_skat_aar`, `dbo_fritaget`; validering pr. land.
- [x] T304 `ejendomsskat.boligskat`: grundlag direkte for udlandet, ingen grundskyld, § 27 og
  DBO-fritagelse. Regeltest med tal.
- [x] T305 `regler/udland.py`: lokal skat pr. land (Sverige regnes, andet land tastet), i kroner.
- [x] T306 `_med_boliger`: kurs på værdi og lån, inflation for udlandet, posten "Skat i udlandet",
  markeringer og advarsler. Golden cases for spec'ens scenarier 1, 2, 5 og 6; danske boliger
  uændret.

## Trin 2: app, forklaring og brugerflade

- [x] T307 `oversaet.py` og `visning.py`: felterne ind; posterne, valuta og kurs ud.
- [ ] T308 Forklaringer og forenklinger; metodesiden.
- [ ] T309 Brugerflade: land i "Tilføj bolig", felterne pr. land, titel "Land · Type", lån i
  valuta. Browsertest, axe, 360 px, Pyodide = CPython.
