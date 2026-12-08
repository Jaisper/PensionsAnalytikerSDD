# Feature Specification: Ung U08 – Rente-på-rente

**Feature Branch**: `U08-rente-paa-rente`

**Created**: 2026-12-06

**Status**: Draft

**Input**: Produktspecen [U00-ung](../U00-ung/spec.md), delfeature U08 (P1), User Story 7, FR-012 til
FR-015 og FR-019, SC-007 og SC-008.

**Grundlag**:
- 035 Branchestandard: Rådets forudsætninger, standardprofilen med livscyklus og 5 %- og
  95 %-fraktilerne (`pensionskerne/prognose.py`, registret `raadet.*` og `branchestandard.*`).
- Registret: `pal.sats`, `raadet.inflation`, `raadet.investeringsomkostninger.*`,
  `fp.folkepensionsalder`, tidligste udbetaling for ordninger oprettet fra 2018.
- 020 Forklaring på tre niveauer, 024 Gem lokalt.

## Idé

Den første side i Ung og det stærkeste budskab: **tiden gør det meste af arbejdet**. Borgeren
udfylder én sætning, "Hvis jeg sparer [500] kr. om måneden [til pension] …", og ser opsparingen
vokse år for år, delt i **det du har sparet op** og **det afkastet har skabt**, i dagens kroner.
Under grafen står fire korte sætninger i kroner. Ingen PensionsInfo, ingen CPR, kun alder, beløb og
horisont.

## Afgrænsning

Med i U08:
- Grafen indbetalt/afkast, beløb, startalder, horisont og afkastniveau (lavt/forventet/højt).
- Horisonter efter alder: til folkepensionsalderen, til tidligste udbetaling, til en valgt alder, om
  5 eller 10 år.
- De fire faste sammenligninger: start nu eller om 10 år, kun de første 10 år, værdien af 1 kr. i
  dag, 0,5 procentpoint i omkostninger.
- Aktivklasser side om side: bankkonto, obligationer, 50/50 og globale aktier (U00 FR-019).
- Indgangssiden `/ung/` (U00 FR-001), som U01–U06 senere udvider.

Ikke med (kommer senere):
- **Historiske scenarier** (U00 FR-016 til FR-018): bygges som U08b, når licensen for de frie
  datasæt er tjekket (U00 Clarifications 2026-12-06).
- **Udbetaling efter skat og modregning** (U00 User Story 7, scenarie 3): kræver indkomst og
  husstand og kommer med U01. U08 viser depotet i dagens kroner efter PAL-skat og omkostninger og
  siger tydeligt, at det er før skat ved udbetaling.

## Afkastet

Forventet afkast er **ikke et fast tal**. Det afledes som i 035:

1. Standardprofilen (`branchestandard.standardprofil`) giver aktieandelen pr. år til tidligste
   udbetaling, med livscyklus.
2. Rådets afkast for år 1–5, 6–10 og 11+ for globale aktier og stats- og realkreditobligationer
   (`branchestandard.blanding`), minus Rådets investeringsomkostninger.
3. PAL-skat (`pal.sats`) af afkastet for pensionsopsparing.
4. Realt med Rådets inflation: (1 + nominelt) / (1 + inflation) − 1.
5. Lavt og højt forløb er 5 %- og 95 %-fraktilen (`branchestandard.fraktiler`).

"Ca. 3 %" i produktspecen er en illustration. U08 viser det afledte tal med kilde og dato.

For **aktivklasserne side om side** bruges Rådets tal for den enkelte aktivklasse, før skat og
omkostninger, som i produktspecens tabel. Bankrenten er en antagelse, som borgeren kan ændre
(standard 1 %, i registret som antagelse).

## Folkepensionsalderen

| Element | Kilde | Status |
|---|---|---|
| Vedtaget alder: 70 år for født fra 1.1.1971 | LSP § 1 a; L 149 (2024-25); registret `fp.folkepensionsalder` | verificeret (findes) |
| Forventet alder pr. halvårgang med gældende indeksering (standard, U00 Clarifications) og med Pensionskommissionens anbefaling (scenarie) | Beskæftigelsesministeriet, Faktaark 1a "En lempeligere indeksering af folkepensionsalderen", maj 2022, tabel 1 (DREAM, Danmarks Statistik) | sekundær – forventning, ikke lov |
| Tidligste udbetaling: 3 år før folkepensionsalderen for ordninger oprettet fra 2018 | PBL; registret (DJV C.A.10.2.8.2); BM Faktaark 1, note 1 | verificeret (findes) |

Eksempler fra tabel 1, gældende indeksering: født 1996:2 → 74 år, 2001:1 → 74½ år, 2005:2 → 75 år.
Tabellen er fra 2022. Hvis der findes en nyere officiel fremskrivning, bruges den (afklares i
research).

## Clarifications

### Session 2026-12-06

- Q: Skal U08 vise udbetaling efter skat og modregning? → A: Ikke i U08. Det kræver indkomst og
  husstand og kommer med U01. U08 viser depotet før skat ved udbetaling og siger det ved grafen.
- Q: Skal de historiske scenarier med i U08? → A: Nej. De bliver U08b, når licensen for de frie
  datasæt er tjekket.
- Q: Hvilket afkast er "forventet"? → A: Det afledte afkast fra 035 (standardprofil, Rådet,
  omkostninger, PAL-skat, inflation), ikke et fast tal.

### Session 2026-12-07

- Q: Alder eller fødselstidspunkt? → A: **Fødselsår og -måned** i ét felt. Halvårgangen giver den forventede
  folkepensionsalder (fx 2000:2 → 74, 2001:1 → 74½). Stadig to felter før grafen.
- Q: Link fra hovedappen? → A: **Ja, i bunden nu**: "Er du under 35? Se hvad rente-på-rente gør".
- Anbefalingen pr. halvårgang er læst i Faktaark 1a, tabel 1 (research R1).
  (produktejer 2026-12-07, begge som anbefalet)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Se rente-på-rente virke (Priority: P1)

Borgeren skriver sin alder og et beløb og ser grafen med to lag over tid. Beløb, startalder og
afkastniveau kan ændres direkte.

**Acceptance Scenarios**:

1. **Given** alder 25, 500 kr./md. og "til pension", **Then** er horisonten årgangens forventede
   folkepensionsalder, og grafen viser indbetalt og afkast år for år i dagens kroner.
2. **Given** et ændret beløb eller afkastniveau, **Then** opdateres grafen og sætningerne på under
   100 ms.
3. **Then** står afkastforudsætningen, kilden og datoen ved grafen, og det fremgår, at afkast ikke
   er garanteret.
4. **Given** skærmlæser, **Then** findes en tabel som tekstalternativ (år, indbetalt, afkast,
   samlet).

---

### User Story 2 - Hvad bliver X kr. om måneden til? (Priority: P1)

Horisonten vælges blandt "til pension", "til tidligste udbetaling", "til jeg er [40]" og "om 5/10
år".

**Acceptance Scenarios**:

1. **Given** alder 25, **Then** er "til pension" 74½ år og "til tidligste udbetaling" 71½ år,
   mærket "forventet" med kilde.
2. **Given** "om 5 år", **Then** nævner forklaringen, at kort horisont normalt betyder lavere risiko
   og afkast, og at pension binder pengene til tidligste udbetaling (U00 FR-015).
3. **Given** scenariet "Pensionskommissionens forslag", **Then** flyttes horisonten (fx 72 år for
   født 2001), og forskellen vises i kroner.

---

### User Story 3 - Fire sammenligninger i kroner (Priority: P1)

Under grafen: afkastets andel, hvad ti års udskydelse koster, hvad 1 kr. sparet i dag er værd ved
pension, og hvad 0,5 procentpoint i omkostninger koster.

**Acceptance Scenarios**:

1. **Then** er alle fire kronebeløb beregnet af kernen med borgerens beløb, alder og horisont.
2. **Then** er sætningerne korte (LIX under 35 på niveau 1) og har en uddybning på niveau 2 og 3.

---

### User Story 4 - Banken, obligationer eller aktier? (Priority: P2)

Samme månedlige beløb i bankkonto, obligationer, 50/50 og globale aktier, side om side, for 5, 10,
20 og 40 år.

**Acceptance Scenarios**:

1. **Then** kommer forventet afkast og standardafvigelse fra Rådet i registret (dato vist).
2. **Then** vises et typisk dårligt år (ca. −2 standardafvigelser) som kronebeløb på opsparingen.
3. **Given** en ændret bankrente, **Then** regnes bankrækken forfra.

### Edge Cases

- **Alder over 35**: venlig henvisning til hovedappen (U07).
- **Horisont kortere end 1 år eller efter folkepensionsalderen**: afvises med fejl ved feltet.
- **Beløb 0**: grafen er tom, og sætningerne forklarer hvorfor.
- **Født før 1971**: uden for Ung; henvisning til hovedappen.

## Requirements *(mandatory)*

- **FR-001**: Beregningen MUST ligge i kernen (Python) og køre i browseren via Pyodide. Visningslaget
  må kun omformatere tal (som i hovedappen). Ingen nye satser i koden (Princip II).
- **FR-002**: Opsparingen MUST regnes måned for måned: indbetaling sidst i måneden og månedlig rente
  (1 + r)^(1/12) − 1 med årets reale afkast.
- **FR-003**: Det forventede, lave og høje afkast MUST afledes som i 035 (se "Afkastet") og vises
  med kilde og dato.
- **FR-004**: Registret MUST have en post med den forventede folkepensionsalder pr. halvårgang for
  gældende indeksering og for kommissionens anbefaling, med kilde, dato og status "sekundær". Den
  vedtagne alder bruges, hvor den findes.
- **FR-005**: Tidligste udbetaling MUST følge den valgte folkepensionsalder (3 år før, registret).
- **FR-006**: De fire sammenligninger MUST være kronebeløb beregnet af kernen (U00 FR-013).
- **FR-007**: Aktivklasserne MUST bruge Rådets afkast og standardafvigelse fra registret; bankrenten
  er en antagelse i registret, som borgeren kan ændre.
- **FR-008**: Alle tal MUST være i dagens kroner. Ved grafen står "før skat ved udbetaling".
- **FR-009**: Forklaringer på tre niveauer for rente-på-rente, realt afkast, horisont, tidligste
  udbetaling, forventet folkepensionsalder og omkostninger (020).
- **FR-010**: Princip X: mobil først, højst 2 felter før første graf (alder, beløb), axe 0 fejl,
  ingen vandret scroll ved 360 px, tabel som tekstalternativ.
- **FR-011**: Ingen produkt- eller selskabsnavne; "information, ikke rådgivning" (Princip V).
- **FR-012**: Siden ligger på `/ung/` i samme statiske site og bygges af `scripts/byg_side.py`.

### Key Entities

- **Opsparingsforløb**: år, alder, indbetalt, afkast, samlet (dagens kroner), for lav/forventet/høj.
- **Horisont**: type, slutalder, kilde for alderen.
- **Sammenligning**: navn, kronebeløb, forklaring.

## Success Criteria *(mandatory)*

- **SC-001**: Hovedappens tests er uændret grønne.
- **SC-002**: Golden case med fast realt afkast 3 %: 500 kr./md. i 40 år giver 458.595 kr., i 30 år
  289.357 kr.; 49½ år giver 672.998 kr., 43½ år 530.678 kr.
- **SC-003**: Golden cases for sammenligningerne ved 3 %: kun de første 10 år (25–35) giver
  169.238 kr. ved 65; 1 kr. i 40 år giver 3,26 kr.; 2,5 % i stedet for 3 % i 40 år koster 49.566 kr.
- **SC-004**: Golden case for aktivklasserne med faste testsatser (nominelt 1,0 %, 3,4 % og 6,6 %,
  inflation 2 %, realt = (1 + n) / (1 + π) − 1, før skat og omkostninger): 500 kr./md. i 40 år
  giver 198.436 kr. (bank), 318.962 kr. (obligationer) og 656.894 kr. (globale aktier). Med
  registrets tal (afkast for år 1–5, 6–10 og 11+, inflation 1,8 % i år 1–10 og 2,0 % derefter)
  bliver tallene anderledes; det testes som egenskab (rækkefølge og genberegning fra registret).
  Produktspecens tabel trak inflationen fra (6,6 − 2 = 4,6 %) og giver derfor lidt højere tal.
- **SC-005**: Horisonten for født 2001:1 er 74½ år (gældende) og 72 år (anbefaling), som i
  BM Faktaark 1a, tabel 1.
- **SC-006**: Samme tal i Pyodide og CPython; ny beregning under 100 ms i browseren.
- **SC-007**: axe 0 fejl og ingen vandret scroll ved 360 px på `/ung/`.
