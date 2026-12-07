# Plan: Ung U08 – Rente-på-rente

Spec: [spec.md](spec.md), Session 2026-12-07. Research: [research.md](research.md).

## Kernen (`pensionskerne/opsparing.py`, ny)

- `forventet_folkepensionsalder(foedselsdato, o, scenarie)`: "gaeldende" (DREAM 2025) eller "anbefaling" (BM
  2022) pr. halvårgang fra registret. Status "vedtaget", når alderen er den vedtagne (`fp.folkepensionsalder`),
  ellers "forventet". Uden for tabellen gælder den vedtagne.
- `maanedlig_opsparing(beloeb, real_pr_aar, maaneder, fra=0, til=None)`: måned for måned, indbetaling sidst i
  måneden, månedlig rente (1 + r)^(1/12) − 1 med årets reale afkast (FR-002). Punkter pr. hele år og til sidst:
  måned, indbetalt og saldo.
- `pensionens_afkast(foedselsdato, beregningsdato, horisont_aar, o)`: de tre reale stier pr. år fra 035
  (`prognose.ordningens_stier` med en syntetisk kapitalpension, standardprofilen, PAL-skat), omregnet med
  Rådets inflation for året.
- `aktivklassernes_afkast(o, bankrente, aar)`: bank, obligationer, 50/50 og globale aktier pr. år, før skat og
  omkostninger, realt, og standardafvigelsen for år 1–10 (50/50 med korrelationen).
- `ung(...)`: horisont, forløb (lav, forventet, høj), sammenligningerne og aktivklasserne.
- Registret (egen fil `register/ung.toml`, så dækningen i 2026.toml ikke falder under 90 %):
  - `fp.folkepensionsalder.forventet` og `fp.folkepensionsalder.anbefaling` (sekundær);
  - `ung.bankrente` (antagelse 1 %);
  - `ung.sammenligning` med udskydelse 10 år, omkostning 0,5 pp og aktivklassernes horisonter 5, 10, 20 og 40 år;
  - `ung.maks_alder` 35.
- Forenkling `ung_aarlige_stier_fordelt_paa_maaneder`.

## App og side

- `app.ung(json, idag)` og worker-op "ung". Svar i dagens kroner, afrundet, med kilde og dato for afkast og
  folkepensionsalder.
- `static/ung/index.html` og `ung.js`: samme CSP, CSS, Chart.js og worker (`../worker.js`).
  - Sætningen "Hvis jeg sparer [500] kr. om måneden til pension …" og fødselsår og -måned. Grafen
    (indbetalt/afkast, stablet) kommer straks.
  - Horisont, afkastniveau og scenarie (gældende/anbefaling). Tabel som tekstalternativ.
  - De fem sætninger i kroner og aktivklasserne for 5, 10, 20 og 40 år med et dårligt år.
  - Forklaring på tre niveauer (emner i forklaringer.toml).
  - Over 35 eller født før 1971: henvisning til hovedappen.
- Link i hovedsidens fod.

## Test

- Golden: SC-002 og SC-003 med fast 3 % realt; SC-004 med testsatser; SC-005 horisonten for 2001:1.
- Egenskaber: aktivklassernes rækkefølge med registrets tal; lav ≤ forventet ≤ høj; beløbet skalerer lineært.
- App: svar, fejl ved feltet, henvisning.
- Browser: graf og tabel, ændring under 100 ms, Pyodide = CPython, axe, 360 px, linket fra hovedsiden.
