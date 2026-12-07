# Research: U08 Rente-på-rente

## R1 Forventet folkepensionsalder pr. årgang – afklaret

**Standard (gældende indeksering)**: DREAM, "Reformer og folkepensionsalder",
dreamgruppen.dk/modeller-og-metoder/befolkning/reformer-og-folkepensionsalder, tabellen
"Efterløns- og folkepensionsalder efter fødselstidspunkt", senest opdateret 4. juni 2025. Beregnet
"ud fra udviklingen i restlevetid ifølge DREAM og Danmarks Statistiks befolkningsfremskrivning 2025".

| Født | Folkepensionsalder | Status |
|---|---|---|
| 1971 til 1974 | 70 | vedtaget (lov nr. 703 af 20.6.2025, L 149) – findes i `fp.folkepensionsalder` |
| 1975 til 1978 | 71 | forventet |
| 1979 til 1983, 1. halvår | 71½ | forventet |
| 1983, 2. halvår til 1987, 1. halvår | 72½ | forventet |
| 1987, 2. halvår til 1991 | 73 | forventet |
| 1992 til 1996, 1. halvår | 73½ | forventet |
| 1996, 2. halvår til 2000 | 74 | forventet |
| 2001 til 2005, 1. halvår | 74½ | forventet |
| 2005, 2. halvår til 2009 | 75 | forventet |
| 2010 til 2014, 1. halvår | 75½ | forventet |

DREAM: "Stigninger i pensionsalderen udover 70 år er aftalt i tilbagetrækningsreformerne, men
disse stigninger er ikke vedtaget i Folketinget." Og: "I 2030 skal der i Folketinget tages
stilling til, hvorvidt folkepensionsalderen fra og med 2045 øges til 71 år."

**Scenarie (Pensionskommissionens anbefaling)**: Beskæftigelsesministeriet, Faktaark 1a "En
lempeligere indeksering af folkepensionsalderen", maj 2022, tabel 1, kolonnen "Anbefaling". Kilde
"DREAM, Danmarks Statistik og egne beregninger". Fx født 1993:2–2002:2 → 72, 2003:1–2007:1 → 72½,
2007:2–2016:2 → 73. Kun denne kilde har anbefalingen pr. årgang; den er fra 2022 og
bygger på den daværende levetidsprognose. Anbefalingen er ikke vedtaget (DREAM-siden 2025 beskriver
den som forslag). Vises som scenarie med dato.

Kontrol: For de rækker, BM 2022 viser for 1971–2014 (kolonnen "Nuværende regler"), giver den
samme aldre som DREAM 2025, fx 1975:1 → 71, 1983:2 → 72½, 1987:2 → 73, 2001:1 → 74½, 2005:2 → 75.
De to kilder er altså forenelige. Registret tager DREAM 2025 som standard.

**Tidligste udbetaling**: 3 år før folkepensionsalderen for ordninger oprettet fra 2018 (findes i
registret, DJV C.A.10.2.8.2). BM Faktaark 1, note 1: "aldersgrænserne for udbetaling af
arbejdsmarkedspensioner og private pensioner (tre år inden folkepensionsalderen for pensioner
oprettet efter 2017)". En lempeligere indeksering flytter også tidligste udbetaling.

**Beslutning**: To registerposter som tabeller pr. halvårgang:
`fp.folkepensionsalder.forventet` (DREAM 2025, status "sekundaer") og
`fp.folkepensionsalder.anbefaling` (BM 2022, status "sekundaer"). Den vedtagne
`fp.folkepensionsalder` har forrang, hvor den dækker årgangen.

**Anbefalingen pr. halvårgang (læst 2026-12-07)**: Kommissionen om tilbagetrækning og nedslidning, Faktaark 1a
"En lempeligere indeksering af folkepensionsalderen", maj 2022, tabel 1
([bm.dk](https://bm.dk/media/20706/1a-faktaark-om-lempeligere-indeksering-tabel-med-nye-aldersgraenser-fordelt-paa-aargange.pdf)):

| Født | Anbefaling |
|---|---|
| 1971:1–1974:2 | 70 |
| 1975:1–1979:1 | 70½ |
| 1979:2–1988:2 | 71 |
| 1989:1–1993:1 | 71½ |
| 1993:2–2002:2 | 72 |
| 2003:1–2007:1 | 72½ |
| 2007:2–2016:2 | 73 |
| 2017:1–2021:2 | 73½ |

Kolonnen "Nuværende regler" i samme tabel er lig DREAM 2025 for alle rækker fra 1975 til 2014:1. Registret har
DREAM 2025 for 1971–2014:1. Ung dækker født 1991–2008.

**Beslutning (produktejer 2026-12-07)**: borgeren skriver fødselsår og -måned (ét felt). Det giver halvårgangen
og dermed den rigtige horisont. Et link "Er du under 35?" i hovedsidens fod fører til `/ung/`.

## R2 Afkastet – genbrug af 035

`prognose.ordningens_stier` giver allerede tre stier (høj, forventet, lav) pr. år efter PAL-skat for
en ordning med standardprofilen, Rådets forudsætninger pr. periode og fraktilerne. U08 bygger en
syntetisk ordning (saldo 0, indbetaling pr. år, engangsudbetaling ved horisonten) og genbruger
stierne. Nominelt afkast omregnes til realt med Rådets inflation for samme år:
(1 + r) / (1 + π) − 1. Indbetalingen holdes fast i dagens kroner, så kun det reale afkast bruges.

Forenkling (registreres i `forenklinger.toml`): stierne regnes på årsbasis og fordeles ligeligt på
årets måneder ((1 + r)^(1/12) − 1). Det er samme konvention som golden cases i U00 (SC-007).

Uden for pension (bank, aktiesparekonto, frie midler) bruges ikke PAL-skat. U08 viser kun
pensionsopsparing i grafen og aktivklasserne før skat (spec FR-007).

## R3 Arkitektur

- Ny kernemodul `pensionskerne/opsparing.py` med rene funktioner. Ingen satser i koden.
- Nyt indgangspunkt i `pensionsoverblik/app.py`: `ung(json, idag)`, som worker.js kalder med
  `kald('ung', …)`. Samme worker og samme Pyodide-pakke som hovedappen.
- Ny statisk side `static/ung/index.html` og `static/ung/ung.js`; `scripts/byg_side.py` kopierer
  den til `_site/ung/`. Den deler CSS (`app.css`), Chart.js og worker med hovedappen.

## R4 Svartid

Kravet er under 100 ms pr. ændring. Stierne afhænger kun af alder og horisont, ikke af beløbet.
Kernen regner forløbet måned for måned (højst 660 måneder × 3 stier), hvilket er få millisekunder i
CPython. Målingen i Pyodide er en del af T009; hvis kaldet er for langsomt, caches stierne pr.
(alder, horisont) i kernen.

## R5 Åbne punkter

- Bankrenten (standard 1 %) er en antagelse i registret, status "antagelse".
- U00-tabellens "ca. 3 %" erstattes af det afledte tal; afvigelsen nævnes i forklaringen.
