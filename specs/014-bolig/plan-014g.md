# Plan: Bolig (014), del 014g – boliger i udlandet

Spec: [spec.md](spec.md) User Story 6, FR-011, FR-012 og beslutningerne 2026-12-06 (014g).
Lov og kilder: [research-014g.md](research-014g.md).

## Overblik

"Tilføj bolig" får et land: Danmark (som i dag), Sverige eller "Andet land". En bolig uden for Danmark
har en valuta, og beløb i lokal valuta omregnes til kroner med registrets kurs. Alle resultater står i
kroner.

| | Danmark | Sverige | Andet land |
|---|---|---|---|
| Dansk ejendomsværdiskat | af ejendomsværdien (80 %) | af det tastede grundlag i kr. | af det tastede grundlag i kr. |
| Grundskyld | ja | nej | nej |
| Lokal skat | – | fastighetsavgift (kernen regner) | tastet pr. år i lokal valuta |
| Modregning (§ 27) | – | ja, højst den danske skat | ja, højst den danske skat |
| Prisudvikling | inflation eller historisk (014e) | inflation | inflation |
| Nedslag og rabat | ja | ja | ja |

Fritaget efter en DBO: ingen dansk ejendomsværdiskat. Den lokale skat er stadig en udgift.

## Data (register)

- `register/valuta.toml` (nyt, ét udtræk): Danmarks Nationalbanks officielle kurser (kr. pr. 100) for
  EUR, SEK, NOK, GBP, USD og CHF med dato, kilde og hentedato. `scripts/hent_valutakurser.py`
  (stdlib) henter dem. Opslag `valutakurs(valuta)` med sporing.
- `register/2026.toml`: `ejendom.se.fastighetsavgift.sats` (0,0075) og `.takbelopp` (10.425 SEK,
  inkomståret 2026) med kilde i Skatteverket. Status: verificeret.

## Kernen

- `model.Bolig`: `valuta: str = "DKK"`, `taxeringsvaerdi: float | None` (SEK, Sverige),
  `lokal_skat_aar: float | None` (lokal valuta, andet land), `dbo_fritaget: bool = False`. For
  boliger uden for Danmark er `ejendomsvaerdi` beskatningsgrundlaget i kr. (fra forskudsopgørelsen),
  og `vaerdi` (skøn over handelsværdien) og lånenes beløb er i lokal valuta.
- `regler/ejendomsskat.py`: `boligskat(…, land, grundlag_direkte, udenlandsk_skat, dbo_fritaget)`:
  grundlaget er beløbet selv for udlandet (§ 14), ingen grundskyld, og § 27 trækkes efter 1998- og
  pensionistnedslaget, højst skatten. `Boligskat` får `udenlandsk_skat` (betalt) og
  `modregnet` (§ 27). `skat` = dansk ejendomsværdiskat + grundskyld + udenlandsk skat − rabat.
- `regler/udland.py` (nyt): én regel pr. land (FR-011). `lokal_skat(bolig, vaekst, o)` i kroner:
  Sverige = min(sats · taxeringsvärde, takbelopp) · kurs; andet land = det tastede beløb · kurs; begge
  gange inflationsvæksten. Nye lande tilføjes her.
- `fremskrivning._med_boliger`: omregner værdi og lån med kursen før alt andet (lånene til kroner),
  bruger inflation for udlandet, og lægger den lokale skat i boligudgiften som egen post.
  Markeringer: `udland_kurs_fast` og `udland_foelger_inflation`.
- `validering.py`: land ∈ {DK, SE, andet}, valuta kendt i registret, Sverige kræver taxeringsvärde,
  ejendomsværdi (grundlaget) ≥ 0. Fjern "kun Danmark".
- Advarsler: `UDLAND_GRUNDLAG` (grundlaget skal komme fra forskudsopgørelsen, og det skifter med
  basisåret) og `UDLAND_DBO` (når fritaget: tjek betingelserne).

## App og brugerflade

- `oversaet.py`: `land`, `valuta`, `taxeringsvaerdi`, `lokal_skat_aar`, `dbo_fritaget`.
- `visning.py`: posten "Skat i udlandet" og "Heraf modregnet i dansk skat"; boligens valuta og kursen
  med dato.
- `static`: "Tilføj bolig" får et land-valg ved siden af typen. Kortets titel er "Land · Type" eller
  borgerens navn (spec'ens præsentation). Felterne skifter efter land: Danmark som i dag; Sverige
  med grundlag (kr.), taxeringsvärde (SEK), værdi (SEK), DBO-felt; andet land med valuta, grundlag
  (kr.), lokal skat pr. år, værdi, DBO-felt. Lån i boligens valuta. Prisudviklingsvalget (014e)
  gælder kun danske boliger, og teksten siger det.
- Forklaringer og forenklinger; metodesiden § 6.9.

## Test

- Regel: § 27 med tal (modregning højst skatten, efter nedslagene), ingen grundskyld, DBO-fritagelse,
  fastighetsavgift med og uden loft.
- Golden: spec'ens scenarier 1, 2, 5 og 6 (tre boliger med en svensk; svensk fritidsbolig; andet
  land; lån i SEK). Danske boliger uændret.
- Register: kurserne og fastighetsavgiften med kilde og sporing.
- App og browser: land-valget, felterne, kortets titel, axe, 360 px, Pyodide = CPython.
