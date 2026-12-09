# Feature Specification: Ung U01 – Din fremtid på 2 minutter

**Feature Branch**: `U01-din-fremtid`

**Created**: 2026-12-08

**Status**: Implementeret 2026-12-09 (plan.md, tasks.md). Afventer review.

**Input**: Produktspecen [U00-ung](../U00-ung/spec.md), delfeature U01 (P1), User Story 1, FR-002 til
FR-004, FR-007 og FR-010, SC-002 og SC-004. Research: [research.md](research.md).

**Grundlag (genbrug)**:
- U08: `pensionskerne/opsparing.py` (forventet folkepensionsalder pr. halvårgang, pensionens tre reale
  stier fra 035, månedlig opsparing), siden `/ung/` med fødselsår og -måned.
- Kernen `beregn`: skat, folkepension, modregning i pensionstillægget, ATP, livsvarig pension og
  ratepension, i dagens kroner.
- 020 Forklaring på tre niveauer.

## Idé

Fire spørgsmål, ét svar. Borgeren angiver fødselsår og -måned, sit fag (søg i en liste), forventet
løn (forudfyldt fra statistik) og om der er pension fra arbejdsgiveren (procent forudfyldt). Svaret
er **pensionen om måneden efter skat i dagens kroner, med folkepension**, lavt/forventet/højt, og
**én ting, der flytter mest**.

U08 viste depotet før skat. U01 tager det sidste skridt: lønkurve → indbetaling → depot →
udbetaling efter skat og modregning.

## Afgrænsning

Med i U01:
- Fagkatalog med 30–50 fag plus "andet (efter uddannelsesniveau)".
- Lønkurve pr. fag over alder i dagens kroner, med real lønvækst. Startløn og løn ved 40 år kan
  overskrives.
- Pensionsprocent pr. fag. Kan overskrives, og "ingen arbejdsgiverpension" kan vælges.
- Depot ved pension i tre forløb (035) og udbetaling efter skat med folkepension, ATP og modregning.
- Folkepensionsalder for årgangen (forventet; scenarie: anbefaling), tidligste udbetaling.
- "Én ting, der flytter mest": +1.000 kr./md. ekstra fra nu, i kr./md. som pensionist efter skat.

Ikke med (kommer senere):
- Uddannelsestid, SU og SU-lån (U03), livsbegivenheder som barsel og ledighed (U04).
- Partner og husstand. U01 regner som enlig og siger det (forenkling).
- Frie midler og aktiesparekonto (U02).

## Data

| Element | Kilde | Status |
|---|---|---|
| Månedsløn pr. arbejdsfunktion (DISCO, 4 cifre) | Danmarks Statistik, Statistikbanken LONS20, "Standardberegnet månedsfortjeneste", alle sektorer, køn i alt | data, hentes ved build (R1) |
| Månedsløn pr. uddannelse (til "andet") | Statistikbanken LONS11 | data (R1) |
| Aldersprofil | Statistikbanken LONS50, 5-årsgrupper 20–60+ | data (R2) |
| Pensionsandel pr. fag | LONS20: "Pension inkl. ATP pr. standard time" ÷ (standardberegnet timefortjeneste − pension) | data (R3); overenskomst kun som kontrol (Q1) |
| Real lønvækst frem i tiden | Finansministeriet, langsigtet fremskrivning | antagelse, vist (R4) |
| Afkast, inflation, omkostninger, PAL-skat | Rådet for Afkastforventninger og registret (035, U08) | findes |
| Folkepensionsalder pr. halvårgang | `fp.folkepensionsalder.forventet` og `.anbefaling` (U08) | findes |
| Skat, folkepension, modregning, ATP | registret (satsår) | findes |

Licens: Statistikbankens data må bruges frit med kildeangivelse (svarer til CC BY 4.0). Ingen
persondata; alt er aggregeret og offentligt (Princip XI).

## Modellen

1. **Løn i dagens kroner pr. alder** = fagets niveau × aldersprofilen (LONS50, normeret, så
   gennemsnittet over fagets aldersfordeling svarer til fagets niveau; i første version normeret til
   "alder i alt") × (1 + real lønvækst)^år. Borgerens overskrivning af startløn og løn ved 40 år
   erstatter kurven ved de to punkter og interpoleres imellem (R2).
2. **Pensionsindbetaling** = løn × pensionsprocent fra første job. ATP trækkes ud og regnes af
   kernen som ATP (R3).
3. **Depot** år for år med pensionens tre reale stier (U08 `pensionens_afkast`), til tidligste
   udbetaling eller folkepensionsalder.
4. **Udbetaling**: kernen `beregn` med en pensionistprofil ved folkepensionsalderen: depotet som
   arbejdsmarkedspension (livsvarig, Q3), folkepension, ATP, enlig. Resultatet er kr./md. efter skat
   i dagens kroner. Satsåret er det seneste i registret; satserne antages at følge lønudviklingen
   (forenkling).

## Clarifications

### Session 2026-12-09 (produktejer, UX)

- Q: Skal "Hvad bliver det til?" (U08) og "Din fremtid på 2 minutter" være to sider? → A: **Én side på `/ung/`.** U01's
  fire spørgsmål og hovedtal først. Derefter "Spar ekstra op": U08's beløb pr. måned er den ekstra opsparing i "én
  ting, der flytter mest" (`din_fremtid(ekstra_maaned=...)`, standard registrets beløb), og samme beløb viser
  rente-på-rente-grafen. Afkast og folkepensionsalder styrer begge. `/ung/fremtid/` viderestiller til `/ung/`.
- Q: Felterne står ikke på linje, når etiketterne knækker. → A: Hvert felt er et CSS-subgrid (etiket, felt,
  hjælpetekst, fejl), så felterne i en række står i samme højde.
- Q: Indgangen fra forsiden? → A: En grå boks "Er du under 35?" lige over "Har du din rapport fra PensionsInfo?",
  med en kort forklaring på, hvornår Ung passer, og hvornår hele beregningen passer.

### Session 2026-12-08

- Q: Pensionsprocent: statistik eller overenskomst? → A: **Danmarks Statistiks lønstatistik (LONS20)**
  som standard, med arbejdsgivers og eget bidrag, hentet ved build med kilde og år. Overenskomsten
  bruges kun som kontrol for de 10 største fag i research. Det er et gennemsnit for faget, ikke den
  enkelte overenskomst, og det skal stå i forklaringen.
- Q: Lønkurve? → A: **Fagets niveau (LONS20) × én fælles aldersprofil (LONS50)**, vist som forenkling.
  Borgeren kan rette startløn og løn ved 40.
- Q: Hvordan udbetales arbejdsmarkedspensionen? → A: **Livsvarig pension for hele depotet**, som
  forenkling.
- Q: Hvornår starter indbetalingen? → A: **Fra første job efter uddannelsen**, med fagets
  uddannelseslængde fra kataloget. Borgeren kan sætte "jeg arbejder allerede".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Din pension på 2 minutter (Priority: P1)

**Acceptance Scenarios**:

1. **Given** født 2001:1, sygeplejerske, løn og pension forudfyldt, **Then** vises pensionen om
   måneden efter skat i dagens kroner, lavt/forventet/højt, med folkepension ved 74½ år
   (forventet) og tidligste udbetaling ved 71½ år.
2. **Then** står lønnens og pensionsprocentens kilde og år ved tallene (Danmarks Statistik, LONS20,
   2025), og folkepensionsalderens kilde.
3. **Given** en lav løn, **Then** forklarer teksten, at en del af pensionen modregnes i
   pensionstillægget, med beløbet i kroner.
4. **Then** er der højst 4 spørgsmål før første svar (U00 FR-010).

### User Story 2 - Ret tallene (Priority: P1)

**Acceptance Scenarios**:

1. **Given** borgeren retter startløn, løn ved 40 eller pensionsprocent, **Then** regnes der forfra,
   og den ændrede værdi er mærket "din egen".
2. **Given** "ingen arbejdsgiverpension", **Then** er pensionen kun folkepension og ATP, og "én ting,
   der flytter mest" viser effekten af en egen ordning.

### User Story 3 - Én ting, der flytter mest (Priority: P1)

**Acceptance Scenarios**:

1. **Then** vises: "Hvis du sparer 1.000 kr. ekstra op om måneden fra nu, får du ca. X kr. mere om
   måneden som pensionist", efter skat og modregning.
2. **Given** lav livsindkomst, **Then** er X mærkbart mindre end ved høj livsindkomst pga.
   modregningen, og forklaringen siger hvorfor.

### Edge Cases

- Fag uden tal i LONS20 (diskretionering, ".."): faget falder tilbage til uddannelsesniveauet
  (LONS11) og siger det.
- Født før 1991 (over 35): henvisning til hovedappen (U08).
- Pensionsprocent over 25 % eller løn uden for 10.000–200.000 kr./md.: fejl ved feltet.

## Requirements *(mandatory)*

- **FR-101**: Fagkataloget MUST ligge i registret (`register/ung_fag.toml`) med navn, DISCO-kode,
  uddannelsesniveau (LONS11-kode), uddannelseslængde og kilde. 30–50 fag plus "andet".
- **FR-102**: Løn og pensionsandel pr. fag MUST hentes fra Statistikbanken af et build-script, der
  skriver et fastfrosset udtræk med tabel, år og hentedato. Siden henter intet fra nettet (Princip VII).
- **FR-103**: Lønkurven MUST være i dagens kroner. Den reale lønvækst MUST komme fra registret som
  antagelse med kilde.
- **FR-104**: Udbetalingen MUST beregnes af kernen `beregn` (skat, folkepension, modregning, ATP),
  ikke i Ung-koden (U00 FR-001).
- **FR-105**: Alle tal MUST vises i dagens kroner, efter skat, med lavt/forventet/højt (U00 FR-004).
- **FR-106**: Forenklinger (fælles aldersprofil, enlig, satser følger lønnen, udbetalingsform) MUST
  stå i `forenklinger.toml` og vises.
- **FR-107**: Ingen kønsopdelte kurver (U00, uden for scope).

## Success Criteria *(mandatory)*

- **SC-101**: Snapshot-test: lønkurver og pensionsandele genberegnes fra det fastfrosne udtræk
  (U00 SC-004).
- **SC-102**: Golden cases for tre profiler, lav, mellem og høj livsindkomst (fx social- og
  sundhedsassistent, sygeplejerske, læge), med folkepension, modregning og pension i dagens kroner
  (U00 SC-002).
- **SC-103**: Egenskab: "én ting, der flytter mest" giver færre kroner pr. indbetalt krone ved lav
  livsindkomst end ved høj.
- **SC-104**: Første svar under 1 s i browseren på mobil; Pyodide = CPython.
- **SC-105**: Hovedappens tests er uændret grønne.
