# Feature Specification: Scenarier og visualisering – simulér, sammenlign og forstå

**Feature Branch**: `043-scenarier-og-visualisering`

**Created**: 2026-12-07

**Status**: Draft

**Input**: "Til de unge kunne jeg godt tænke mig, at det var let at simulere, sammenligne scenarier og
med god visualisering." Prototypen for Ung (U08, "Hvad bliver det til?") og gennemgangen af
internationale løsninger. "Kan du lave en spec til hovedprojektet?"

**Grundlag**:
- Prototype U08: spøgelseslinjer for gemte scenarier, "Hvad hvis …"-knapper, forskel i kr./md. som
  pensionist, højst tre scenarier som kort
- 004/006 Tidslinje og trækbare bjælker, 007/032/036 Bedste plan, 018 Usikkerhed, 020 Forklaring på
  tre niveauer, 024 Gem lokalt, 035 Branchestandard (lav/forventet/høj), 042 Opdelt ratepension,
  014i Boligstrategier (draft)
- Inspiration: ProjectionLab og Boldin (gemte scenarier, op til tre side om side, pengestrømme som
  Sankey), Pensioen 1-2-3 og mijnpensioenoverzicht.nl (tre scenarier, "kan du klare dig med det
  laveste beløb?"), cFIREsim (alle historiske perioder i stedet for én valgt periode)

## Problem

Hovedappen beregner én plan ad gangen. Borgeren kan trække i bjælker og finde den bedste plan, men kan
ikke holde to planer op mod hinanden ("hvad hvis jeg stopper et år senere?") uden at huske tallene
selv. Det er også svært at se, hvorfor et år giver det beløb, det gør, og om man kan leve af det
lave udfald.

## Princip

**Forskellen er hovedtallet, når man sammenligner.** Hvert scenarie er en fuld plan, regnet af
kernen. Sammenligningen viser forskellen i det faste beløb efter skat pr. måned og i formue ved
planens slutning, ikke to tal man selv skal trække fra hinanden.

## Clarifications

### Session 2026-12-07

- Specen er skrevet af produktejeren. Prototypen "U08 ('Hvad bliver det til?')" findes ikke i repoet; U08 blev
  i stedet Ung-siden om rente på rente. 043 bygges uden prototype, efter denne spec,
  `docs/ux/designretning.md` og afklaringerne nedenfor. Der vises en skitse, før der bygges.

### Session 2026-12-08

- Q: Hvad er et scenarie? → A: Et fuldt øjebliksbillede af guidens svar og antagelser (profil, partner,
  ordninger, bjælker, bolig, antagelser og beregningsgrundlag) med et navn. Højst tre. De gemmes i den
  krypterede fil (024). Ændres PDF-data eller satsår senere, regnes gemte scenarier om med de nye data og deres
  egne valg.
- Q: Rådighedsbehov til US4? → A: Borgerens eget beløb pr. måned efter skat. Intet referencebudget og intet
  forslag ud fra nettoløn gange en dækningsgrad i første version.
- Q: Historiske perioder (US6)? → A: Venter. 016 Monte Carlo bygges først med Rådets forudsætninger fra
  registret. Historiske perioder kræver en frit licenseret afkastserie (MSCI er ikke fri) og tages op igen
  bagefter. US6 er derfor uden for scope i denne version.
- Q: Kan "Hvad hvis …"-knapperne kombineres? → A: Nej. Én ændring ad gangen, vist som spøgelseslinje. En
  kombination laves ved at gemme varianten som scenarie og trykke igen.

### Session 2026-12-10

- Skitsen (computer og telefon) er godkendt af produktejeren: "Gem som scenarie", forskellen til A og
  rådighedsbehovet står i hero'en; "Hvad hvis …" står under grafen; scenarierne vises både som kort og i en tabel
  side om side; pengestrømmen er et vandfald (vandret på computer, lodret på telefon), ikke en Sankey.
- Leveres i to dele. **043a**: US1, US3, US4 og de "Hvad hvis"-knapper, der er én ændring i svarene (stop 1 år
  senere/tidligere, udskyd folkepension 1 år, lavt afkast). **043b**: knapperne, der bygger på en søgning eller et
  andet scenarie (bedste plan, opdeling af ratepensionen, partnerens død, boligstrategi) og US5 pengestrømmen.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gem og sammenlign op til tre scenarier (Priority: P1)

Under hovedtallet: **"Gem som scenarie"**. Gemte scenarier (A, B, C) vises som stiplede
spøgelseslinjer i grafen (det faste beløb år for år) og som kort under grafen. Hovedtallet viser
forskellen til A: "**+1.400 kr./md.** efter skat mod A".

**Acceptance Scenarios**:

1. **Given** en plan, **When** borgeren trykker "Gem som scenarie", **Then** vises den som A, og
   grafen får en stiplet linje.
2. **Given** at borgeren derefter trækker en bjælke, **Then** opdateres den nuværende plan, A står
   uændret, og forskellen vises i kr./md. og i formue ved planens slutning.
3. **Given** tre gemte scenarier, **When** borgeren forsøger at gemme et fjerde, **Then** bedes hun
   fjerne ét først.
4. **Given** et kort, **When** "Vis" vælges, **Then** bliver scenariet den nuværende plan; **When**
   "Fjern" vælges, **Then** forsvinder det.
5. **Given** partner (012), **Then** gælder scenarierne husstanden, og fanerne Dig, Partner og Samlet
   viser hver deres del.
6. **Given** skærmlæser, **Then** findes en tabel med scenarierne side om side (nøgletal i rækker)
   som tekstalternativ til grafen.

---

### User Story 2 - "Hvad hvis …?" med ét tryk (Priority: P1)

En række knapper laver et scenarie med én ændring fra den nuværende plan. Den nuværende plan gemmes
automatisk som A (hvis den ikke allerede er gemt), og varianten vises.

| Knap | Ændring | Bygger på |
|---|---|---|
| Stop 1 år senere / tidligere | Stopalder ±1 | 017, 030 |
| Udskyd folkepension 1 år | Opsat folkepension | 001 |
| Lavt afkast | Branchestandardens lave forløb eller −1 procentpoint (egne) | 035, 018 |
| Find bedste plan | Resultatet af optimeringen som scenarie | 032, 036 |
| Del ratepensionen op | Bedste opdeling | 042 |
| Hvis min partner dør i år X | Efterladtescenariet | 022 |
| Sælg bolig / boligstrategi | Når 014c/014i er bygget | 014 |

Knapper for features, der ikke er bygget eller ikke gælder borgeren (fx ingen partner), vises ikke.

**Acceptance Scenarios**:

1. **Given** en plan, **When** "Stop 1 år senere" trykkes, **Then** gemmes planen som A, stopalderen
   øges med 1, og forskellen vises.
2. **Given** at varianten er umulig (fx stopalder over grænsen), **Then** er knappen deaktiveret med
   forklaring.
3. **Given** "Find bedste plan", **Then** bliver forslaget et scenarie, der kan sammenlignes, før det
   anvendes (supplerer 036's "Anvend").

---

### User Story 3 - Scenarier side om side (Priority: P2)

En sammenligningsvisning med op til tre scenarier i kolonner og nøgletal i rækker: fast beløb efter
skat pr. måned, første og sidste udbetalingsår, samlet skat over planen, samlet folkepension og
pensionstillæg, formue/buffer ved planens slutning, lavt udfald (035/018). Den bedste værdi i hver
række er markeret med tekst og ikon, ikke kun farve.

**Acceptance Scenarios**:

1. **Given** to scenarier, **Then** viser hver række begge værdier og forskellen.
2. **Given** en telefon, **Then** vises scenarierne som kort, der swipes, med samme rækker.

---

### User Story 4 - Kan du leve af det lave beløb? (Priority: P1)

Ved hovedtallet: et valgfrit felt "Hvad har du brug for om måneden efter skat?". Planen tjekkes mod
**det lave udfald** (035/018), ikke kun det forventede.

**Acceptance Scenarios**:

1. **Given** et rådighedsbehov på 22.000 kr./md. og et lavt udfald på 20.500 kr./md., **Then** står
   der: "Med lavt afkast mangler du ca. 1.500 kr./md. fra 71 år", med året det sker.
2. **Given** at det lave udfald dækker behovet i alle år, **Then** står der det i én sætning.
3. **Given** intet behov angivet, **Then** vises kun spændet som i dag.

---

### User Story 5 - Ét år forklaret som pengestrøm (Priority: P2)

Klik på et år i grafen åbner niveau 2-forklaringen (020) med en **pengestrøm**: kilderne (hver
ordning, folkepension, ATP, løn, buffer) løber sammen og fordeles på skat pr. type, modregning og det,
der er tilbage efter skat. På telefon vises den som vandfald (lodret).

**Acceptance Scenarios**:

1. **Given** et år, **Then** summerer strømmene præcist til det viste beløb (afstemning som 020
   FR-004).
2. **Given** et scenarie gemt, **Then** kan samme år vises for A og den nuværende plan side om side.

---

### User Story 6 - Din plan gennem historien (Priority: P3)

For opsparinger med markedsafkast vises planen regnet gennem **alle** historiske perioder af samme
længde (som cFIREsim): typisk, dårligste og bedste startår, og hvor mange perioder hvor bufferen
holdt. Erstatter eller supplerer 016 Monte Carlo (se Clarifications).

**Acceptance Scenarios**:

1. **Given** en plan på 25 år, **Then** regnes den for hvert 25-årige vindue i dataserien, og
   dårligste startår vises med navn ("hvis du var gået på pension i 1929/1966/2000").
2. **Then** står det, at historien ikke er en forventning, og hvilken dataserie der er brugt.

### Edge Cases

- **Scenarie bygget på data, der er ændret** (ny PDF, ny satsår): regnes om ved indlæsning; en
  note på kortet siger det.
- **Scenarie med ugyldige valg efter ny data** (fx en ordning er væk): kortet markeres "Kan ikke
  regnes" med årsag og kan fjernes.
- **Forskellige beregningsgrundlag** (branchestandard og egne) i A og B: tilladt; kortet viser
  grundlaget, og sammenligningen nævner det.
- **Mange ændringer siden A**: forskellen vises stadig; en fold-ud lister, hvad der er ændret
  (stopalder, bjælker, antagelser).
- **Beregning i gang**: spøgelseslinjer for gemte scenarier regnes ikke om, når den nuværende plan
  ændres (de er cachet).

## Requirements *(mandatory)*

- **FR-001**: Et scenarie MUST være et uforanderligt øjebliksbillede af inputtet (se
  Clarifications) med et id og bogstav (A–C). Højst 3 gemte scenarier.
- **FR-002**: Alle tal i et scenarie MUST beregnes af kernen. Forskelle MUST beregnes af en
  kernefunktion `sammenlign(a, b)`, ikke i brugerfladen (Princip VI).
- **FR-003**: Resultater for gemte scenarier MUST caches og kun regnes om, når de selv eller de
  underliggende data ændres. En ændring af den nuværende plan MUST NOT forsinke visningen af
  gemte scenarier.
- **FR-004**: Spøgelseslinjer MUST skelnes med stregtype og bogstav, ikke kun farve, og have
  slutetiket med værdi. Etiketter MUST NOT overlappe.
- **FR-005**: "Hvad hvis …"-knapper MUST være data (id, tekst, ændring, betingelse for visning) i
  indgangslaget, så nye kan tilføjes uden at ændre kernen.
- **FR-006**: US4 MUST bruge det lave udfald fra den valgte metode (035 eller 018) og vise det
  første år, behovet ikke dækkes.
- **FR-007**: Pengestrømmen (US5) MUST afstemme med årets beløb og bruge kernens strukturerede
  forklaring (020 FR-003).
- **FR-008**: Gemte scenarier MUST kunne gemmes i den krypterede fil (024) og ellers kun ligge i
  hukommelsen. Ingen server (Princip VII).
- **FR-009**: Forklaringskataloget MUST have tekst på tre niveauer for scenarier, forskelle, "Hvad
  hvis …"-knapperne, rådighedsbehovet og pengestrømmen (020 FR-006).
- **FR-010**: Princip X: "Gem som scenarie" og "Hvad hvis …" er synlige uden at folde noget ud;
  44 px trykflader; tastaturbetjening; axe 0 fejl; ingen vandret scroll ved 360 px; tabel som
  tekstalternativ til grafer.
- **FR-011**: Forbeholdet "information, ikke rådgivning" MUST vises ved sammenligninger, der kan
  læses som en anbefaling (Princip V).

### Key Entities

- **Scenarie**: id, bogstav, navn (autogenereret, kan rettes), inputøjebliksbillede,
  beregningsgrundlag, oprettet.
- **Sammenligning**: to scenarier, forskel pr. nøgletal og år, liste over ændrede input.
- **Hvad hvis-knap**: id, tekst, ændring, betingelse.
- **Rådighedsbehov**: beløb pr. måned efter skat, kilde (angivet/forslag).

## Success Criteria *(mandatory)*

- **SC-001**: Uden gemte scenarier er alle eksisterende tests grønne, og hovedvisningen er uændret
  bortset fra knapperne.
- **SC-002**: `sammenlign(a, a)` giver 0 i alle nøgletal (egenskabstest); `sammenlign(a, b)` =
  −`sammenlign(b, a)`.
- **SC-003**: Golden case: "Stop 1 år senere" for den syntetiske profil giver en forskel, der
  stemmer med to selvstændige beregninger af kernen.
- **SC-004**: Pengestrømmen afstemmer for alle golden cases.
- **SC-005**: Med tre gemte scenarier tager en ændring af den nuværende plan højst lige så lang tid
  som i dag (gemte scenarier regnes ikke om).
- **SC-006**: Brugertest med mindst 5 personer på 50+: mindst 4 kan sige, hvilket af to scenarier
  der giver mest pr. måned, og hvor meget, uden hjælp.

## Uden for scope

- US6 (historiske perioder), se Clarifications 2026-12-08
- Mere end tre gemte scenarier og navngivne scenariemapper
- Deling af scenarier med andre (kræver server)
- Ung-delproduktet (U08 dækker det; komponenterne deles)
