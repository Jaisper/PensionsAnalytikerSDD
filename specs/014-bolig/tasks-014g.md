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
- [x] T308 Forklaringer og forenklinger; metodesiden.
- [x] T309 Brugerflade: land i "Tilføj bolig", felterne pr. land, titel "Land · Type", lån i
  valuta. Browsertest, axe, 360 px, Pyodide = CPython.

## Trin 3: rettelser i visningen (2026-12-07)

Baggrund: en svensk fritidsbolig viste samme friværdi som 64- og 90-årig. Det er korrekt (forenkling
`udland_foelger_inflation`, dagens kroner), men stod ingen steder.

- [x] T310 `visning._prisforloeb`: pr. bolig type (historisk/inflation), område og årsag (`valgt`,
  `land_uden_data`, `andelsbolig`). Ingen stille fallback, når historisk er valgt. Ingen kerneændring.
- [x] T311 Boligkortet: "i dagens kroner" ved friværdi og boligudgift, "Prisforløb: …" med info-knap
  (emnet `boligpris`, nu med `kort`), fremtidige friværdier afrundet til hele tusinder (Princip V).
  App-test og browsertest; axe og 360 px.

## Trin 4: historisk prisudvikling for Sverige (P2)

- [ ] T312 Research: SCB-tabeller (fastighetsprisindex pr. län, småhus og fritidshus; KPI), licens.
- [ ] T313 Hent ved build, register med kilde, hentedato og tabel-id; län på svenske boliger.
- [ ] T314 `boligpris.py` pr. land; `_prisforloeb` for SE; forenklinger. Snapshot-, fallback- og
  egenskabstest; danske golden cases uændrede.
