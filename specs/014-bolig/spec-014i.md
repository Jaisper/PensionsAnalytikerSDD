# Feature Specification: Boliglånsoptimering – boligstrategier i "Find bedste plan"

**Feature Branch**: `014i-boliglaansoptimering`

**Created**: 2026-12-05

**Status**: Draft

**Input**: "Forlænge eller omlægge evt. afdragsfrie lån, nedsparing osv. – altså en mere dedikeret
boliglån-optimeringsdel."

**Grundlag**:
- 014b (lån som cashflow år for år, negativ kapitalindkomst), 014d (belåning af friværdien),
  014e (boligprisforløb lav/forventet/høj), 014g (flere boliger)
- 007/032 "Find bedste plan" (søger over start og varighed pr. ordning), 042 (opdelt ratepension)
- 013 (trækstrategi som udskiftelig strategi), 010 (buffer uden lån), 015 (arvemål), 021 (næste
  krone: afdrag som alternativ)

**Forudsætninger**: 014b og 014d er bygget. 014e's lave forløb findes (robusthed, FR-006).

## Idé

Boliglånet bliver **endnu et sæt greb** i den eksisterende optimering, ikke en selvstændig
lånekalkulator. Værdien ligger i samspillet: et lån er ikke indkomst og modregnes derfor ikke i
pensionstillægget, et ekstraordinært afdrag sænker den likvide formue (ældrechecken), og rente og
bidrag giver fradrag.

Optimeringen afprøver et lille sæt **navngivne boligstrategier**. For hver strategi kører den
eksisterende pensionsoptimering. Resultatet er en sammenligning, som borgeren kan forstå og vælge
fra.

## Grebene

| Greb | Hvad | Hvorfor det kan betale sig |
|---|---|---|
| **Afdragsfrihed** | Forlæng, genoptag eller skift til 30 års afdragsfrihed fra et valgt år | Lavere ydelse i pensionsårene; højere fast beløb |
| **Under 60 %** | Ekstraordinært afdrag (fra kapitalpension, aldersopsparing eller frie midler) til belåningsgrad under 60 % før pensionsstart | Lavere bidrag; adgang til 30 års afdragsfrihed og nedsparingslån |
| **Nedsparingslån / tillægslån** | Lån i friværdien som engangsbeløb eller årlige udbetalinger fra en valgt alder | Ikke indkomst: ingen modregning i pensionstillæg; fradrag for renter. Koster friværdi og arv |
| **Indfri med opsparing** | Brug likvid opsparing til at nedbringe gæld | Lavere likvid formue kan give ældrecheck; lavere ydelse |
| **Låntype** | Fast rente, F-kort, F3, F5 ved næste omlægning | Pris mod rente- og refinansieringsrisiko |
| **Indefrysning** | Til eller fra pr. år (014a) | Likviditet nu mod rentebærende gæld og lavere provenu |

## Boligstrategier (første version)

| Id | Navn | Indhold |
|---|---|---|
| `behold` | Behold lånene | Ingen ændring (referencen) |
| `afdragsfri_pension` | Afdragsfri fra pension | 10 års afdragsfrihed fra pensionsstart, eller 30 år hvis belåningsgraden tillader det |
| `under_60` | Under 60 % før pension | Ekstraordinært afdrag fra den bedste kilde, derefter 30 års afdragsfrihed |
| `nedsparing` | Nedsparing i friværdien | Nedsparingslån med årlige udbetalinger fra en alder; beløb og alder søges i trin |
| `indfri` | Indfri med opsparing | Restgæld (helt eller delvis) betales med kapitalpension eller frie midler |
| `kombi` | Under 60 % + nedsparing | `under_60` efterfulgt af `nedsparing` |

Strategierne er data i registret (navn, greb, parametre og søgetrin), ikke kode, så nye kan
tilføjes uden at ændre kernen (FR-002).

## Lovgrundlag og kilder (Princip III)

| Regel | Kilde | Status |
|---|---|---|
| Realkreditlån til ejerbolig: højst 80 % af værdien. Fritidshus: lavere grænse | Lov om realkredit; bekendtgørelse om lånegrænser | sekundær (fritidshus: afklares) |
| 30 års afdragsfrihed kræver typisk belåningsgrad på højst 60 % ved optagelse | Institutternes produktvilkår (Nordea, Totalkredit m.fl.) | sekundær |
| Nedsparing: belåningsgrænse 60 %; salgsprovenu ved udløb skal kunne indfri lånet. Instituttet fastsætter egne kreditregler | Finanstilsynet; Ældre Sagen | sekundær |
| Bidragssats afhænger af belåningsinterval (0–40, 40–60, 60–80 %), låntype og afdragsfrihed | Institutternes prisblade (fx Totalkredit pr. 1.7.2026) | sekundær (pr. institut og dato) |
| Renter og bidrag fradrages i kapitalindkomsten | PSL § 4 | sekundær (bidrag: uverificeret) |
| Lån er ikke indkomst i pensionstillæggets indtægtsgrundlag | LSP § 29 | uverificeret |
| Lånte og brugte midler er ikke likvid formue; ubrugte lånte midler på konto er | LSP § 72 d | uverificeret |
| Kursgevinst ved indfrielse af kontantlån er som udgangspunkt skattepligtig, undtagen ved køb/salg af ejendom | Kursgevinstloven; ligningsloven § 6 | sekundær – kun forbehold i denne feature |
| Tinglysningsafgift ved nyt pant; afgiftsfri overførsel af pantsum ved omlægning | Tinglysningsafgiftsloven | uverificeret |

Bidragssatser og tillæg for afdragsfrihed ligger i registret **pr. institut og dato**. Standard er
et gennemsnit af de største institutter (antagelse, vist). Borgeren kan vælge sit institut.

## Clarifications

### Session 2026-12-05

Spec'en havde fem NEEDS CLARIFICATION. De er afgjort 2026-12-07 nedenfor.

### Session 2026-12-07 (014i)

- Q: Hvilke strategier i første version? → A: **Behold, afdragsfri fra pension, nedsparing og indfri med frie
  midler.** `under_60`, `kombi` og låntype kræver bidragssatser pr. institut og kommer senere.
- Q: Søgning? → A: **To trin.** Strategierne sammenlignes med den nuværende pensionsplan. "Anvend" lægger
  strategien ind, og "Find bedste plan" finder pensionsplanen igen.
- Q: Rente på nye lån? → A: **Det nuværende låns rente og bidrag** (det største lån i helårsboligen).
- Q: Kilde til ekstraordinært afdrag? → A: **Kun frie midler** (bankopsparing, ingen skat).
- Omlægningsomkostninger: ingen (forenkling `omlaegning_uden_omkostninger`, forbehold). Søgetrin: i
  `register/boligstrategier.toml`, højst 40 kandidater. Kun helårsboligen (spec'ens forslag).
  (produktejer 2026-12-07, alle som foreslået; research-014i)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sammenlign boligstrategier (Priority: P1)

"Find bedste plan" får valget **"Tag boliglånet med"** (slået til, når der er en ejerbolig med
lån). Resultatet viser en tabel med én linje pr. strategi:

| Strategi | Fast beløb efter skat og bolig | Største ydelse efter pension | Friværdi ved 85 år | Robust |
|---|---|---|---|---|

Den bedste robuste strategi er markeret. "Anvend" lægger strategiens lånebegivenheder ind i planen.

**Acceptance Scenarios**:

1. **Given** en ejerbolig med lån, **When** "Find bedste plan" køres, **Then** vises alle
   strategier, også dem der giver mindre end `behold`, med forskellen i kr. pr. måned.
2. **Given** en strategi, der ikke kan gennemføres (fx belåningsgrad over 60 % for 30 års
   afdragsfrihed), **Then** vises den som "ikke mulig" med årsag og indgår ikke i valget.
3. **Given** "Anvend", **Then** vises lånebegivenhederne på tidslinjen og i boligens kort, og
   alle tal regnes forfra.
4. **Given** en arvemål eller friværdigrænse (015), **Then** bortfalder strategier, der bryder den,
   med forklaring.

---

### User Story 2 - Lån i friværdien frem for at hæve mere pension (Priority: P1)

For en husstand tæt på modregningsgrænserne viser optimeringen, om nedsparing giver mere end højere
pensionsudbetalinger, fordi lånet ikke modregnes i pensionstillægget.

**Acceptance Scenarios**:

1. **Given** en golden case, hvor nedsparing øger pensionstillægget, **Then** forklarer niveau 2
   forskellen år for år: tillæg, skat, rente efter fradrag.
2. **Then** vises prisen tydeligt: lavere friværdi og arv ved planens slutning, og restgæld ved 85
   og 95 år.

---

### User Story 3 - Lånebegivenheder på tidslinjen (Priority: P2)

Boligens række på tidslinjen (014, FR-015) viser lånebegivenheder som markører: omlægning,
afdragsfrihed start og slut, ekstraordinært afdrag, nedsparing. Borgeren kan flytte dem med mus,
finger eller tastatur, og der regnes forfra.

---

### User Story 4 - Robusthed og risiko (Priority: P1)

Hver strategi kontrolleres mod 014e's **lave** boligprisforløb og en rentestigning. En strategi er
**robust**, hvis belåningsgraden holder sig under grænsen, og ydelsen kan betales af det faste
beløb i begge stresstests.

**Acceptance Scenarios**:

1. **Given** en nedsparingsstrategi, hvor belåningsgraden i det lave forløb overstiger 60 %,
   **Then** markeres den "ikke robust" med året, hvor grænsen brydes.
2. **Given** variabel rente, **Then** vises ydelsen før og efter +2 procentpoint.

### Edge Cases

- **Ingen ejerbolig eller intet lån**: valget vises ikke; resultatet er uændret.
- **Lån i fritidsbolig eller udenlandsk bolig**: uændret i første version (se Clarifications).
- **Kapitalpension bruges til afdrag**: afgiften (40 %) og portionsreglerne (009) gælder; det
  afvejes i optimeringen.
- **Restgæld ved død** (022, 015): vises; arven reduceres.
- **Kreditgodkendelse**: alle låneforslag markeres "kræver godkendelse hos dit realkreditinstitut".
- **Konvertering op og ned**: vises ikke som strategi. En note forklarer, at kursgevinster kræver
  aktuelle kurser og kan være skattepligtige.
- **Instituttet tilbyder ikke låntypen**: borgeren kan fravælge strategier.

## Requirements *(mandatory)*

- **FR-001**: Kernen MUST kunne udtrykke **lånebegivenheder** med år: omlægning (ny type, rente,
  bidrag, løbetid), afdragsfrihed (start, varighed), ekstraordinært afdrag (beløb, kilde),
  tillægslån og nedsparingslån (beløb, udbetalingsplan) og indefrysning til/fra. De ændrer kun
  lånenes cashflow (014b); skat, ydelser og udjævning er uændrede (Princip VI).
- **FR-002**: Boligstrategier MUST være data i registret: id, navn, greb, parametre og søgetrin.
- **FR-003**: Optimeringen MUST køre den eksisterende pensionsoptimering (007/032/042) for hver
  strategi og hver parameterkombination og vælge den bedste robuste. Søgerummet MUST være
  begrænset og omfanget oplyst (Princip V).
- **FR-004**: Målet MUST være det faste beløb efter skat og efter boligudgifter (014 FR-007).
  Arvemål og friværdigrænser (015) MUST være begrænsninger.
- **FR-005**: Grænser (belåningsgrænser, 60 %-krav, løbetider) MUST komme fra registret og
  valideres pr. lånebegivenhed. Ugyldige strategier vises som "ikke mulig" med årsag.
- **FR-006**: Robusthed MUST testes mod 014e's lave forløb og rentestresstesten (FR-007).
- **FR-007**: Variabelt forrentede lån MUST stresstestes med et rentetillæg fra registret ved
  hver rentetilpasning.
- **FR-008**: Bidragssatser og tillæg MUST ligge i registret pr. institut og dato. Standard er et
  gennemsnit (antagelse, vist).
- **FR-009**: Alle forslag MUST have forbeholdet "information, ikke rådgivning – kræver
  godkendelse hos dit realkreditinstitut eller din bank" (Princip V).
- **FR-010**: Forklaringskataloget MUST have tekst på tre niveauer for hver strategi, hvert greb og
  hver robusthedsadvarsel (020). Chatten kan forklare grebene generelt.
- **FR-011**: Princip X: sammenligningen vises som tabel med tekstalternativ; robust/ikke robust
  med ikon og tekst, ikke kun farve; axe 0 fejl; ingen vandret scroll ved 360 px (tabellen kan
  foldes til kort).

### Key Entities

- **Lånebegivenhed**: år, type, parametre, kilde.
- **Boligstrategi**: id, navn, greb, parametre, søgetrin.
- **Strategiresultat**: fast beløb, største ydelse, friværdi ved 85 år, restgæld, robust, årsag.

## Success Criteria *(mandatory)*

- **SC-001**: Uden ejerbolig eller med "Tag boliglånet med" slået fra er alle resultater
  identiske med i dag.
- **SC-002**: `behold` giver præcis samme resultat som 014b uden optimering.
- **SC-003**: Golden cases med kildehenvisning for hver strategi: én husstand, hvor `nedsparing`
  vinder (tæt på modregningsgrænsen), én hvor `under_60` vinder, og én hvor `behold` vinder.
- **SC-004**: Egenskabstest: ingen strategi markeret robust bryder belåningsgrænsen i det lave
  forløb, og ingen anvendt strategi giver negativ buffer (010).
- **SC-005**: Optimering med alle strategier under 10 s i browseren for to personer.
- **SC-006**: Samme resultat i Pyodide og CPython.

## Uden for scope

- Konvertering op og ned og kursgevinster eller -tab
- Banklån og prioritetslån ud over tillægslån i friværdien
- Live-priser og -kurser fra institutterne
- Lån i fritidsboliger og udenlandske boliger
- Kreditvurdering (gældsfaktor, rådighedsbeløb) som instituttet laver den

## Gennemgang 2026-12-06 (mod det byggede i 014a/014b)

**Rækkefølge**: 014i står ikke i 014-specens rækkefølge (014a → 014b → 014e → 014g → 014c → 014f →
014d → 014h). Den kræver 014d (P3) og 014e, så den kommer efter 014d. Kun 014a og 014b er bygget.

**Status i lovgrundlaget kan opdateres fra 014b** ([research-014b.md](research-014b.md), R101):
- Renter og bidrag er kapitalindkomst: bidrag efter LL § 5, stk. 1, og DJV C.H.3.2.3.3. Status:
  verificeret.
- Pensionstillægget medregner kun positiv kapitalindkomst (LSP § 29, stk. 1). Verificeret og bygget.
  At selve låneprovenuet ikke er indkomst, er stadig uverificeret.
- Kapitalpensionens afgift på 40 % ligger i registret (`ordning.kapitalpension.afgift`, PBL § 25).

**Konflikt med en beslutning**: User Story 3 og acceptkriterie 1.3 bruger "boligens række på
tidslinjen". Den blev fjernet efter produktejerens gennemsyn 2026-12-02. Boligerne har nu deres eget
foldede panel "Dine boliger" med egne diagrammer. Markørerne for lånebegivenheder skal derfor i
panelets diagram, ellers skal beslutningen tages op igen.

**Overlap**: FR-007 (rentestresstest) svarer til 014b T112 (+2 procentpoint på variabel rente), som
ikke er bygget. T112 kan bygges først som byggesten.

**Risiko for SC-005**: seks strategier og op til 200 kombinationer for nedsparing, hver med en hel
pensionsoptimering, er formentlig langt over 10 s i browseren. Planen bør måle én optimering med
bolig og sætte søgerummet efter det, fx grov søgning og derefter forfining omkring det bedste.
