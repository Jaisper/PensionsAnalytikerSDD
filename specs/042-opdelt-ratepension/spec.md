# Feature Specification: Opdelt ratepension – flere udbetalingsforløb fra én ordning

**Feature Branch**: `042-opdelt-ratepension`

**Created**: 2026-11-30

**Status**: Afklaret 2026-11-30 (produktejer). US1, US2 og US4 bygges først; US3 (optimering) i et senere trin.

**Input**: "Ratepensioner kan – hvis meget store, fx 10 mio. – deles op i flere separate ratepensioner med
separate forløb, både forskudt med pauser imellem og delvist overlappende." Udkast fra produktejeren
(2026-11-30), gennemgået og rettet (se "Rettelser til udkastet").

**Grundlag**:
- Kernen (`model.Ordning`) har pr. ordning `saldo`, `udbetaling_start_alder` og `udbetaling_aar`, og
  `fremskrivning.py` regner hver ordning for sig. Flere ratepensioner med hver sit forløb virker allerede, når de
  findes som separate ordninger.
- Registerposter: `ordning.ratepension.min_aar` og `ordning.ratepension.maks_aar_efter_udbetalingsalder`
  (PBL § 11 A). `validering.py` kontrollerer dem pr. ordning.
- 007/032 (optimering), 010 (ingen lån), 033 (faldende udbetalinger), 031/034 (forsikringer følger aftalen),
  035 (afkast og gebyr pr. ordning), 024 (gemt input), 040b (planens slutning).

**Kerneidé**: En opdeling er en **beregningsmæssig opsplitning** af én ordning fra PensionsInfo i 2–3
**delordninger**. Hver delordning er en almindelig `Ordning` for kernen. Skat, ydelser og udjævning er uændrede.
Ny logik ligger i modellen (opdeling og validering), app-laget og brugerfladen, senere i optimeringen.

## Hvorfor det er interessant

Én stor ratepension på mindste periode giver en høj, kort indkomsttop. Opdelt kan udbetalingen formes efter
skattegrænser og ydelser:

| Mønster | Eksempel | Typisk effekt |
|---|---|---|
| **Forskudt (stafet)** | 60–69 og 70–79 | Længere samlet periode under mellem- og topskattegrænsen |
| **Forskudt med pause** | 60–66, pause, 70–79 | Pausen lægges, hvor anden indkomst er høj, eller hvor pensionstillæg skal beskyttes |
| **Overlappende** | 60–69 og 63–77 | Et ekstra "bump" i en periode (jf. 033) oven på et langt grundforløb |

Om det giver en gevinst, afhænger af husstanden. Beregningen viser det; den antager det ikke.

## Hvorfor højst 3

- **Tidsvinduet**: hver delordning varer mindst `min_aar` (10 år). Fra tidligste udbetalingsalder til planens
  slutning er der plads til højst 3 forløb efter hinanden.
- **Få knæk i indkomsten**: løn stopper, folkepension starter, livrente eller kapitalpension starter. Én
  delordning pr. skift dækker det.
- **Andre greb tager resten**: udjævning (010) og faldende udbetalinger (033).
- **Praksis**: hver delordning kan koste gebyr hos selskabet.

Grænsen er et modelvalg (antagelse), ikke lov. Den kan ændres ét sted (`MAKS_DELORDNINGER`).

## Lovgrundlag (Princip III)

Se [research.md](research.md) for citater og kilder.

| Regel | Kilde | Status |
|---|---|---|
| Ratepension udbetales over mindst 10 år | PBL § 11 A (registret: `ordning.ratepension.min_aar`) | verificeret |
| Sidste rate senest 30 år efter pensionsudbetalingsalderen | PBL § 11 A (registret: `maks_aar_efter_udbetalingsalder`) | verificeret |
| Udbetalingsforløbet vælges for hver enkelt ordning | PBL § 11 A, stk. 2; JV C.A.10.2.2.4.1 | verificeret |
| Hel eller delvis overførsel fra en ratepension til en anden (også nyoprettet) ratepension for samme person beskattes ikke, når den sker før første udbetaling | PBL § 41, stk. 1, nr. 3 | verificeret (lovtekst) |
| Under udbetaling kun, hvis sidste udbetaling fra den nye ordning ikke ligger før den oprindelige | PBL § 41, stk. 10 | verificeret (lovtekst) |
| Udbetalinger beskattes som personlig indkomst, på summen | PSL § 3 (i kernen) | verificeret |

Om selskabet tilbyder opdeling, minimumsbeløb, gebyr pr. ordning og frist før udbetalingsstart er **ikke lov**.
Det vises som "tjek med dit pensionsselskab".

## Clarifications

### Session 2026-11-30

- Q: Lovligt at dele op med egen start og varighed pr. delordning? → A: **Ja, før første udbetaling** (PBL § 41,
  stk. 1, nr. 3; research.md). En "pause" er blot, at en delordning starter senere; der er ingen pause inde i én
  ordning. En ordning under udbetaling kan ikke deles her (§ 41, stk. 10 kræver mere, end modellen kender).
- Q: Grænser? → A: Højst **3** delordninger (antagelse). Ingen minimumsrate i modellen: selskabernes minimum
  kendes ikke, og et opfundet tal ville ligne en regel. Forbeholdet siger, at selskabet kan have et minimum.
- Q: Løbende indbetalinger efter opdeling? → A: **Fordeles efter saldoandel (produktejer)**. Forenkling, vist
  som sådan.
- Q: Skal "Find bedste plan" selv foreslå en opdeling? → A: **Ja, men kun over en saldotærskel (produktejer).**
  Bygges i et senere trin (US3).
- Q: Tærskel og mål for forslag om opdeling (US3)? → A: **Fra 3 mio. kr., målt på det faste beløb
  (produktejer, 2026-11-30).** Kun to forløb foreslås; andelene 30, 50 og 70 %.
- Q: Må "Find bedste plan" flytte forløbene i en opdeling, borgeren selv har lavet? → A: **Ja (produktejer,
  2026-11-30)**: start og varighed pr. forløb; andelene ligger fast.
- Q: Værnet "ingen nye huller i indkomsten" (007) måles mod borgerens plan. En opdeling, der spreder udbetalingen
  ud, gjorde søgningen strengere end uden opdeling. → A: **For en opdelt ordning måles værnet mod det mildeste af
  planen og samme ordning uopdelt (produktejer).** Målet er stadig planens eget faste beløb.

## Rettelser til udkastet

1. Lovhenvisning: 10 år og 30 år står i PBL § 11 A, ikke § 15. 30 år er en frist fra pensionsudbetalingsalderen,
   ikke en højeste varighed.
2. Chatten "Spørg om pension" findes ikke og ville stride mod Princip XI. Kravet er fjernet.
3. SC-005: samme grænse som 007 (under 10 s), ikke 5 s.
4. SC-002: "inden for 1 kr. pr. år" i stedet for "præcis" (flydende tal).
5. SC-007 er flyttet til US3: kalibreringen kræver en model, der kan regne med 4.
6. `maks_delordninger` og minimum er modelantagelser, ikke registerposter (forfatningen, Princip III: antagelser
   holdes adskilt fra lovregler).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Del en ratepension op (Priority: P1)

Ved en ratepension kan borgeren vælge **"Del op i flere forløb"**. Ordningen bliver til 2 (op til 3) forløb, hver
med egen start, varighed og andel af saldoen i %. Andelene summerer til 100 %.

1. **Given** en ratepension på 10 mio. kr., **When** den deles 50/50 i 60–69 og 70–79, **Then** vises to forløb,
   og summen af saldi er 10 mio. kr.
2. **Given** en opdeling, **When** borgeren vælger "Saml igen", **Then** er resultatet identisk med før.
3. **Given** en delordning, der bryder § 11 A, **Then** fejl ved delordningens felt, og der beregnes ikke.
4. **Given** en opdelt ordning, **Then** er den stadig én aftale (samme navn og selskab); forløbene hedder
   "forløb 1", "forløb 2".

### User Story 2 - Pauser og overlap (Priority: P1)

1. **Given** 60–66 og 70–79, **Then** er der ingen udbetaling fra ratepensionen som 67–69-årig, og delordning 2
   forrentes i pausen.
2. **Given** overlap 63–69, **Then** er udbetalingen summen af begge, og skatten regnes af summen.
3. **Given** udjævning (010), **Then** gælder reglerne uændret.

### User Story 3 - Find bedste opdeling (Priority: P2, senere trin)

"Find bedste plan" kan foreslå en opdeling, når saldoen er over en tærskel, og den giver et højere fast beløb.
Søgningens omfang oplyses (Princip V), og forslaget har forbeholdet "tjek med dit pensionsselskab, om opdeling er
mulig". Kalibrering af grænsen på 3 (tidl. SC-007) hører hertil.

### User Story 4 - Forklaring (Priority: P2)

Forklaringen (020) har tekst på tre niveauer om opdeling, pause, overlap, fejl og forbeholdet.

### Edge Cases

- **Ordning under udbetaling** (start før i dag): kan ikke deles. Forklaring vises.
- **Kort tid til start**: forbeholdet siger, at selskabet kan kræve besked i god tid.
- **Gebyr (035)**: fordeles efter andel (et fast gebyr pr. ordning hos selskabet kendes ikke).
- **Forsikringer (031/034)**: følger aftalen, ikke delordningen.
- **Afkast (035)**: delordningerne arver ordningens afkastforløb og aktieandel.
- **Partner**: en fuld partnerprofil kan dele sine egne ordninger op på samme måde.
- **Gemt input (024)**: opdelingen gemmes med planen. Input uden opdeling indlæses uændret.
- **Ny PDF med ændret saldo**: opdelingen står som andele i %, så den følger med.

## Requirements *(mandatory)*

- **FR-001**: `Ordning` kan have en **opdeling**: 2–3 delordninger med andel, start og varighed. Før beregning
  udfoldes den til almindelige `Ordning`-objekter med id `<kilde>#1..n`. Skat, ydelser, udjævning og forklaring er
  uændrede.
- **FR-002**: Andelene summerer til 100 % (tolerance 0,01 %-point). Saldo, indbetaling og gebyr fordeles efter
  andel (forenkling `opdeling_indbetaling_efter_andel`).
- **FR-003**: Validering pr. delordning med de eksisterende regler (`min_aar`, `maks_aar_efter_udbetalingsalder`,
  tidligste udbetalingsalder). Højst `MAKS_DELORDNINGER` (3). Kun ratepension (også kapitalpension omlagt til
  ratepension er udenfor). Ikke under udbetaling. Fejl peger på delordningens felt.
- **FR-004**: Uden opdeling er alle resultater identiske med i dag.
- **FR-006**: Visningen viser udbetaling pr. delordning ("Navn, forløb 1") og samlet pr. aftale.
- **FR-007**: Forbeholdet "Om dit pensionsselskab kan dele ordningen op, og hvad det koster, skal du spørge
  selskabet om" vises ved en opdeling (advarsel `OPDELING_TJEK_SELSKAB`).
- **FR-008**: Forklaringskataloget har tekst på tre niveauer (020 FR-006).
- **FR-009**: Princip X: "Del op" er ét valg ved ordningen; forløbene skelnes med tekst, ikke kun farve;
  tastaturbetjening; axe 0 fejl; ingen vandret rulning ved 360 og 320 px.

## Success Criteria *(mandatory)*

- **SC-001**: Alle eksisterende tests og golden cases er grønne uden ændringer.
- **SC-002**: En opdeling i to delordninger med samme start og varighed giver samme resultat som den uopdelte
  ordning, inden for 1 kr. pr. år.
- **SC-003**: Golden cases for stafet, pause og overlap på en ratepension på 10 mio. kr.: udbetalingen pr. år er
  summen af delordningernes rateplaner (håndregnet), og skatten regnes af summen.
- **SC-004**: Egenskabstest: delordningernes saldi summerer til kildens, og ingen gyldig opdeling bryder § 11 A.
- **SC-006**: Samme resultat i Pyodide og CPython.

## Uden for scope

- Opdeling af livrente og kapitalpension (portioner findes i 009).
- Deling af en ordning under udbetaling (§ 41, stk. 10).
- Flytning mellem selskaber og bestilling hos selskabet.
