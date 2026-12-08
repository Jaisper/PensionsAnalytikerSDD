# Plan: Ung U01 – Din fremtid på 2 minutter

Spec: [spec.md](spec.md), Session 2026-12-08. Research: [research.md](research.md).

## Data (build, ikke i browseren)

- `scripts/hent_loen.py` (kun stdlib) henter fra Statistikbankens API og skriver det fastfrosne udtræk
  `src/pensionskerne/register/ung_loen.toml` (FR-102, SC-101):
  - LONS20 for katalogets DISCO-koder: `MDRSNIT`, `STAND`, `PENSST`; LONS11 for katalogets uddannelser; LONS50
    for aldersgrupperne. Seneste år, alle sektorer, time- og fastlønnede i alt, lønmodtagergrupper i alt, køn i alt.
  - Rå tal pr. kode, tabel, år, hentedato og kildeangivelse med link (R5). Diskretionerede celler ("..") gemmes
    som manglende.
- `register/ung_fag.toml` (FR-101), håndskrevet: 30–50 fag med navn, søgeord, DISCO, LONS11-kode og
  uddannelseslængde i år, plus "andet" pr. uddannelsesniveau. Scriptet læser kataloget for at vide, hvad det skal
  hente.
- `register/ung.toml`, nye poster:
  - `ung.real_loenvaekst` 1,2 % (Finansministeriet, nøgletalskatalog juni 2026, R4), verificeret.
  - `ung.atp_bidrag` 297 kr./md. (A-sats, mindst 117 timer, 2026, R3), verificeret.
  - `ung.ekstra_opsparing` 1.000 kr./md. (US3).
  - `ung.graenser`: løn 10.000–200.000 kr./md., pensionsprocent 0–25 %.
  - `ung.udbetaling_aar_efter_fp`: hvor mange år efter folkepensionsalderen der ses på (første hele år).

## Kernen (`pensionskerne/fremtid.py`, ny)

- `fag(id)` og `fagkatalog()`: kataloget med løn, pensionsandel og kilde fra udtrækket. Mangler fagets tal, bruges
  uddannelsesniveauet (LONS11), og svaret siger det (edge case).
- `aldersprofil(alder)`: LONS50-indekset (alder i alt = 1), trinvis pr. 5-årsgruppe; under 20 som 20–24.
- `loenkurve(fag, alder_nu, start_alder, slut_alder, startloen=None, loen_40=None, vaekst)`: årsløn pr. alder i
  dagens kroner = niveau × profil × (1 + vækst)^år. Overskrivninger erstatter kurven ved start og 40 år, lineært
  imellem; efter 40 år følger kurven profilens form fra punktet ved 40 (R2). Forenkling
  `ung_faelles_aldersprofil`.
- `indbetaling(loen, andel, atp)`: løn × andel − ATP-bidraget (højst indbetalingen). ATP regnes af kernen.
- `depot(indbetalinger, stier)`: måned for måned som U08 `maanedlig_opsparing`, men med årets beløb; de tre
  reale stier fra U08 `pensionens_afkast` til folkepensionsalderen.
- `udbetaling(depot, foedselsdato, fp, stier_efter, o)`: kernen `beregn` (FR-104) med en pensionistprofil:
  - enlig, kommune med skatteprocent nærmest landsgennemsnittet (forenkling `ung_gennemsnitskommune`);
  - én livsvarig ordning med saldo = depotet ved start (ceil(fp)), afkastforløb 0 før start og stiens reale afkast
    efter (Q3, forenkling `ung_livsvarig_hele_depotet`);
  - `Antagelser(inflation=0, satsregulering=real lønvækst)`: alt i dagens kroner, og satserne følger lønnen
    (forenkling `ung_satser_foelger_loennen`);
  - resultatet er det første hele år med folkepension og livsvarig pension: netto pr. måned, folkepension,
    ATP og arbejdsmarkedspension hver for sig. Modregningen = pensionstillægget uden depot − med depot.
  Forsøg: ca. 3 ms pr. kald efter opvarmning.
- `din_fremtid(foedselsdato, beregningsdato, fag_id, ...)`: valider (grænser fra registret), horisont og
  folkepensionsalder (U08), lønkurve, indbetaling, depot og udbetaling for lav/forventet/høj, og "én ting, der
  flytter mest" (+1.000 kr./md. fra nu, forventet forløb, efter skat og modregning; US3). Over 35 eller født
  før 1971: henvisning. Start i job: nu ved "jeg arbejder allerede", ellers alder nu + fagets uddannelseslængde,
  dog ikke før 18 år (Q4).
- Forenklinger i `forenklinger.toml`: `ung_faelles_aldersprofil`, `ung_gennemsnitskommune`,
  `ung_livsvarig_hele_depotet`, `ung_satser_foelger_loennen`, `ung_enlig`, `ung_pensionsandel_fra_foerste_job`
  (FR-106).

## App og side

- `app.din_fremtid(json, idag)` og `app.fagkatalog()`; worker-ops "din_fremtid" og "fagkatalog". Svar i dagens
  kroner, afrundet, med kilde og år for løn, pensionsandel og folkepensionsalder.
- Ny side `static/ung/fremtid/index.html` og `fremtid.js` (samme CSP, CSS og worker `../../worker.js`):
  1. fødselsår og -måned (som `/ung/`),
  2. fag: søgefelt med `<datalist>` fra kataloget,
  3. løn: forudfyldt startløn og løn ved 40 år, mærket "statistik" eller "din egen",
  4. pension fra arbejdsgiveren: ja/nej og procent, forudfyldt.
  - Hovedtal: "Du får ca. X kr. om måneden efter skat, når du går på pension som Y-årig", med lavt og højt.
    Opdeling: folkepension, ATP, arbejdsmarkedspension og modregningen i kroner.
  - "Én ting, der flytter mest" og "jeg arbejder allerede".
  - Lønkurven og depotet som graf med tabel som tekstalternativ.
  - Forklaring på tre niveauer (emner i `forklaringer.toml`) og forenklingerne.
- `/ung/` får et link til "Din fremtid på 2 minutter" og omvendt. Om U01 skal være forsiden for `/ung/`, er en
  produktbeslutning til senere.

## Test

- Register: kataloget har 30–50 fag med kilde; alle DISCO- og LONS11-koder findes i udtrækket.
- Snapshot (SC-101): lønkurven og pensionsandelen for tre fag genberegnes fra udtrækket.
- Golden (SC-102): social- og sundhedsassistent/omsorgsarbejde, sygeplejerske og læge, født 2001:1, med fast
  realt afkast; folkepension, modregning og pension i dagens kroner. Håndregnet depot for én profil.
- Egenskab (SC-103): kroner pr. indbetalt krone i "én ting" stiger med livsindkomsten; lav ≤ forventet ≤ høj;
  højere løn giver ikke lavere pension.
- App: svar, fejl ved feltet, henvisning, "andet" og diskretioneret fag.
- Browser (SC-104): første svar under 1 s, Pyodide = CPython, axe, 360 px, intet netværk ud.
- SC-105: hele suiten grøn.
