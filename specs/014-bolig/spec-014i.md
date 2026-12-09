# Feature Specification: Boliglånsoptimering – boligstrategier i "Find bedste plan"

**Feature Branch**: `014i-boliglaansoptimering`

**Created**: 2026-12-05

**Status**: Første version bygget (#70). Revideret 2026-12-08 (lånbarhed, prioritetslån, pensionistlån, indefrysning, optag før du stopper) og bygget samme dag (research-014i R805–R808)

**Input**: "Forlænge eller omlægge evt. afdragsfrie lån, nedsparing osv. – altså en mere dedikeret
boliglån-optimeringsdel." Revideret 2026-12-08: "Realkreditlån eller prioritetslån" (debatindlæg om
kreditværdighedsvurdering i stedet for murstensprincippet) og "Indefrysning bruges også af mange".

**Grundlag**:
- 014b (lån som cashflow år for år, negativ kapitalindkomst), 014d (belåning af friværdien),
  014e (boligprisforløb lav/forventet/høj), 014g (flere boliger)
- 007/032 "Find bedste plan" (søger over start og varighed pr. ordning), 042 (opdelt ratepension)
- 014k (indefrysningsgæld i tre dele, pensionistlån), 014c (salg)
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
| **Låntype** | Realkredit (fast rente, F-kort, F3, F5) eller **prioritetslån** (bankens individuelle rente, typisk variabel, ingen bidrag eller kurs) | Pris mod rente- og refinansieringsrisiko og fleksibilitet |
| **Pensionistlån** | Lån til hele grundskylden fra folkepensionsalderen (014k) | Kræver friværdi, ingen kreditvurdering; lav rente uden fradrag |
| **Indefrysning til/fra eller indfri** | Fravælg indefrysning et år, eller indfri boligskattegælden med opsparing | 2,16 % uden fradrag mod afkastet af pengene |
| **Optag før du stopper** | Etablér nedsparingslån, tillægslån eller afdragsfrihed, mens der er lønindkomst | Gældsfaktor og rådighedsbeløb ser bedre ud med løn; samme lån kan blive afvist efter pension |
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
| `pensionistlaan` | Pensionistlån til grundskylden | Pensionistlån fra folkepensionsalderen; resten som `behold` |
| `betal_boligskat` | Betal i stedet for at indefryse | Fravælg indefrysning fra et år og/eller indfri boligskattegælden med opsparing |
| `foer_stop` | Afdragsfri før du stopper | Afdragsfri omlægning i året før stopalderen i stedet for efter (nedsparingslån vurderes på sikkerheden, R807) |
| `prioritet` | Prioritetslån i stedet for realkredit | Omlægning til prioritetslån med borgerens tilbud (rente, gebyrer); vises kun, når et tilbud er tastet |

Strategierne er data i registret (navn, greb, parametre og søgetrin), ikke kode, så nye kan
tilføjes uden at ændre kernen (FR-002).

## Lånbarhed: kan du få lånet?

Strategierne må ikke kun respektere belåningsgrænser. Siden kravet om kreditværdighedsvurdering
(god skik for boligkredit §§ 19–22) afgør låntagerens indkomst, om et lån kan bevilges, uanset
friværdien. Det rammer især ældre: gældsfaktoren stiger, når lønnen falder bort.

**Lånbarhedsindikator** pr. år og pr. strategi (vejledende, ikke en afgørelse):
- **Gældsfaktor** = husstandens samlede gæld (boliglån, prioritetslån, ikke boligskattegæld) /
  husstandens bruttoindkomst. Sammenlignes med typiske grænser fra registret: 3,5 generelt og
  2 for pensionister (Finanstilsynets klassifikation 2a; praksis, ikke lov). En anseelig formue kan
  opveje grænsen, så over grænsen er status "usikker" (R805).
- **Rådighedsbeløb med rentestress**: indkomst efter skat minus boligudgifter, hvor variabelt
  forrentede og afdragsfrie lån regnes med en fast rente 1 procentpoint over den aktuelle, dog
  mindst 4 % (registret).
- **Status**: "sandsynligvis lånbar", "usikker" eller "kan være svær at få" (negativt rådighedsbeløb med
  rentestress), med årsag og år. Nedsparingslån vurderes på sikkerheden; pensionistlån uden kreditvurdering.

Lån uden kreditvurdering (pensionistlån, indefrysning, boligydelse som lån) vises som alternativer,
når en strategi ikke er lånbar.

## Lovgrundlag og kilder (Princip III)

| Regel | Kilde | Status |
|---|---|---|
| Realkreditlån til ejerbolig: højst 80 % af værdien. Fritidshus: lavere grænse | Lov om realkredit; bekendtgørelse om lånegrænser | sekundær (fritidshus: afklares) |
| 30 års afdragsfrihed kræver typisk belåningsgrad på højst 60 % ved optagelse | Institutternes produktvilkår (Nordea, Totalkredit m.fl.) | sekundær |
| Nedsparing: belåningsgrænse 60 %; salgsprovenu ved udløb skal kunne indfri lånet. Instituttet fastsætter egne kreditregler | Finanstilsynet; Ældre Sagen | sekundær |
| Bidragssats afhænger af belåningsinterval (0–40, 40–60, 60–80 %), låntype og afdragsfrihed | Institutternes prisblade (fx Totalkredit pr. 1.7.2026) | sekundær (pr. institut og dato) |
| Renter og bidrag fradrages i kapitalindkomsten | PSL § 4, stk. 1, nr. 1; LL § 5, stk. 1 og § 15 J, stk. 1 | verificeret: fradragsretten, LL § 5, stk. 1 og § 15 J (research-014v R1010). At bidrag er kapitalindkomst, er praksis |
| Lån er ikke indkomst i pensionstillæggets indtægtsgrundlag | LSP § 29, stk. 1, nr. 1 (LBK nr. 970/2026, læst) | verificeret (research-014v R1001) |
| Lånte og brugte midler er ikke likvid formue; ubrugte lånte midler på konto er | LSP § 72 d, stk. 2, jf. § 14 b, stk. 2–3 (LBK nr. 970/2026, læst) | verificeret (research-014v R1002) |
| Kreditværdighedsvurdering: boligkredit må kun ydes, hvis vurderingen sandsynliggør, at låntager kan overholde aftalen; rådighedsbeløb og gældsfaktor indgår | BEK nr. 1443 af 27/11/2025 om god skik for boligkredit §§ 17–18 (læst); kreditaftaleloven § 7 c; Finanstilsynets vejledninger | verificeret (research-014v R1011). Rådighedsbeløb og gældsfaktor er praksis |
| Gældsfaktor ca. 2 som praksis for pensionister uden betydelig formue (tabsrisiko og indberetning), ikke en lovgrænse | Finanstilsynet, notat om boliglån til ældre; Bolius | sekundær – praksis, vises som "typisk" |
| Rentestress: fast rente 1 procentpoint over aktuel, mindst 4 % | Vækstvejledningen; Nationalbanken (2024) | sekundær |
| Prioritetslån: bankens lån med pant i ejerbolig, individuelt forhandlede vilkår; godt 6 % af nyudlånet i 2020–2021, 18 % i efteråret 2025 (knap 8 % af det samlede udlån) | Finanstilsynet, "Markant vækst i prioritetslån" (feb. 2026); KFST, Realkredit- og prioritetslån (aug. 2026) | sekundær |
| Pensionistlån og indefrysning | Se 014 (014k) | se 014 |
| Kursgevinst ved indfrielse af kontantlån er som udgangspunkt skattepligtig, undtagen ved køb/salg af ejendom | Kursgevinstloven; ligningsloven § 6 | sekundær – kun forbehold i denne feature |
| Tinglysningsafgift ved nyt pant; afgiftsfri overførsel af pantsum ved omlægning | Tinglysningsafgiftsloven § 5 a, stk. 1–3 (LBK nr. 307/2025, læst) | verificeret (research-014v R1009) |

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

### User Story 5 - Kan du få lånet? (Priority: P1, revision 2026-12-08)

Hver strategi viser lånbarhedsindikatoren (se Lånbarhed) i sammenligningstabellen og i strategiens
forklaring. Strategien `foer_stop` foreslås automatisk, når samme lån er "kan være svær at få" efter
stopalderen, men "sandsynligvis lånbar" før.

**Acceptance Scenarios**:

1. **Given** afdragsfrihed for en enlig pensionist, hvor rådighedsbeløbet med rentestress er negativt,
   **Then** markeres strategien "kan være svær at få" med år og årsag, og pensionistlån og indefrysning vises
   som alternativer. (Rettet 2026-12-08: nedsparingslån er undtaget fra gældsfaktoren og vurderes på
   sikkerheden, Finanstilsynets notat 2022, R807.)
2. **Given** samme omlægning året før stop, **Then** viser `foer_stop` en lavere gældsfaktor og
   status "sandsynligvis lånbar".
3. **Then** står det, at indikatoren er vejledende, og at instituttet vurderer individuelt.

---

### User Story 6 - Pensionistlån og indefrysning som greb (Priority: P1, revision 2026-12-08)

`pensionistlaan` og `betal_boligskat` sammenlignes med de øvrige strategier på fast beløb, friværdi
ved 85 år og arv.

**Acceptance Scenarios**:

1. **Given** en folkepensionist med friværdi, **Then** viser `pensionistlaan` lavere boligudgift og
   højere fast beløb, og hvor meget friværdien og arven falder.
2. **Given** opsparing med lavt forventet afkast, **Then** kan `betal_boligskat` vinde, fordi renten
   på 2,16 % ikke kan fradrages.

---

### User Story 3 - Lånebegivenheder på tidslinjen (Priority: P2)

Boligens række på tidslinjen (014, FR-015) viser lånebegivenheder som markører: omlægning,
afdragsfrihed start og slut, ekstraordinært afdrag, nedsparing. Borgeren kan flytte dem med mus,
finger eller tastatur, og der regnes forfra.

---

### User Story 4 - Robusthed og risiko (Priority: P1)

Hver strategi kontrolleres mod 014e's **lave** boligprisforløb, en rentestigning og lånbarhed. En
strategi er **robust**, hvis belåningsgraden holder sig under grænsen, ydelsen kan betales af det
faste beløb i begge stresstests, og lånbarhedsindikatoren ikke er "kan være svær at få" i det år,
lånet etableres eller fornyes.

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
- **Kreditgodkendelse**: alle låneforslag markeres "kræver godkendelse hos dit realkreditinstitut
  eller din bank"; lånbarhedsindikatoren (US5) er vejledende.
- **Prioritetslån uden tilbud**: strategien `prioritet` vises ikke; en note forklarer, at vilkårene
  forhandles individuelt, og at der ikke findes en fælles prisliste.
- **Pensionistlån på flere boliger**: kun én ejendom (014k).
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
- **FR-006**: Robusthed MUST testes mod 014e's lave forløb, rentestresstesten (FR-007) og
  lånbarhed (FR-012).
- **FR-012**: Kernen MUST beregne gældsfaktor og rådighedsbeløb med rentestress pr. år og
  strategi. Grænser og rentestress MUST ligge i registret med kilde og status "praksis" eller
  "lov". Indikatoren MUST vises som vejledende.
- **FR-013**: Prioritetslån MUST være en låntype med borgerens egne vilkår (rente, fast/variabel,
  løbetid, afdragsfrihed, gebyrer), uden bidrag og kurs. Ingen institutnavne (Princip V).
- **FR-014**: Strategierne `pensionistlaan` og `betal_boligskat` MUST bruge 014k's regler og
  rente; renten på boligskattegæld indgår ikke i negativ kapitalindkomst.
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
- **Strategiresultat**: fast beløb, største ydelse, friværdi ved 85 år, restgæld, robust, årsag,
  lånbarhed (gældsfaktor, rådighedsbeløb, status) pr. år.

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
- **SC-007**: Golden cases for lånbarhed: en pensionist med gældsfaktor over og under 2, og samme lån
  før og efter stop (`foer_stop`).
- **SC-008**: Golden case, hvor `pensionistlaan` vinder, og én hvor `betal_boligskat` vinder.

## Uden for scope

- Konvertering op og ned og kursgevinster eller -tab
- Banklån ud over prioritetslån og tillægslån i friværdien
- Live-priser og -kurser fra institutterne
- Lån i fritidsboliger og udenlandske boliger
- Kreditvurdering, som instituttet laver den (indikatoren er vejledende, ikke en afgørelse)

## Gennemgang 2026-12-06 (mod det byggede i 014a/014b)

**Rækkefølge**: 014i står ikke i 014-specens rækkefølge (014a → 014b → 014e → 014g → 014c → 014f →
014d → 014h). Den kræver 014d (P3) og 014e, så den kommer efter 014d. Kun 014a og 014b er bygget.

**Status i lovgrundlaget kan opdateres fra 014b** ([research-014b.md](research-014b.md), R101):
- Renter og bidrag er kapitalindkomst: bidrag efter LL § 5, stk. 1 (løbende provisioner) og § 15 J, stk. 1 (research-014v R1010), og DJV C.H.3.2.3.3. Status:
  verificeret.
- Pensionstillægget medregner kun positiv kapitalindkomst (LSP § 29, stk. 1). Verificeret og bygget.
  At selve låneprovenuet ikke er indkomst, er verificeret i research-014v R1001.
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
