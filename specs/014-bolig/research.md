# Research: Bolig (014), del 014a – boligskatter

Læst 2026-12-01. Primærkilden er ejendomsskatteloven (ESL), lov nr. 678 af 3. juni 2023, læst som PDF
fra retsinformation.dk (den oprindelige lov). Senere ændringer, fx L 24 (2024/1), er ikke indarbejdet.
De skal tjekkes mod den gældende lovbekendtgørelse, før satserne får status "verificeret" i registret (T001).
Den juridiske vejledning 2026-2 (C.H.4) og Skatteministeriets satsoversigter er brugt som støtte.

## R001 Ejendomsværdiskat (ESL §§ 13, 22) – afklaret

- Beskatningsgrundlag: 80 % af den ejendomsværdi, der er ansat for det **forudgående** indkomstår
  (§ 13, stk. 2). Der er ikke længere noget skattestop eller "laveste af" (DJV C.H.4.2.5.1).
- Sats: 5,1 promille op til et grundbeløb på 9.200.000 kr. (2024-niveau) og 14,0 promille over (§ 22, stk. 2).
- Grundbeløbet reguleres hvert andet år med et ejerboligværdiindeks (2024 = 100,0), første gang for
  2026, og rundes op til hele 1.000 kr. (§ 22, stk. 3–4). Grundbeløbet for 2026 skal hentes fra
  Skatteministeriets satser. DJV nævner 9.706.000 kr. i et eksempel (indeks 105,5), men det er
  **ikke verificeret**.
- Modelvalg: Frem i tiden følger grundbeløbet inflationen, ligesom vurderingen. I dagens kroner er
  det konstant.

## R002 Nedslag i ejendomsværdiskatten (ESL §§ 23–26) – afklaret

| Nedslag | Regel | Bortfald |
|---|---|---|
| § 23 | 1,0 promille af grundlaget, når ejendommen er erhvervet senest 1. juli 1998 | Ved ejerskifte, dog ikke mellem ægtefæller eller medejere fra før 1998; en længstlevende ægtefælle bevarer det |
| § 24 | Yderligere 2,1 promille, højst 1.200 kr. pr. boligenhed, for samme ejere. Ikke for ejerlejligheder og fredede ejendomme (LL § 15 K) | Som § 23 |
| § 25 | **Pensionistnedslag**: 6.000 kr. pr. boligenhed, når ejeren eller den samlevende ægtefælle har nået folkepensionsalderen inden årets udgang. For fritidsboliger 2.000 kr. Skatten kan ikke blive negativ | En længstlevende ægtefælle bevarer det, indtil et nyt ægteskab indgås (stk. 3) |
| § 26 | Nedslaget i § 25 aftrappes med **5 % af** personlig indkomst + positiv kapitalindkomst + positiv aktieindkomst (udbytte op til 5.000 kr. undtaget) over 174.600 kr. (2010-niveau). For gifte gælder samlet indkomst over 268.600 kr. (2010-niveau), og udbytte op til 10.000 kr. er undtaget. Grundbeløbene reguleres efter PSL § 20 | – |

- Beløbene på 6.000 og 2.000 kr. i § 25 står i loven uden regulering. De er altså nominelle og falder
  i dagens kroner.
- Grundbeløbene i § 26 for 2026 mangler. DJV's resumé nævner 239.800 kr. for enlige og 368.800 kr.
  for gifte, men tallene er **ikke verificeret**. De hentes fra Skatteministeriets satser
  (ejendomsskatteloven) til registret.
- **Betydning for planen**: Aftrapningen giver en ekstra marginalskat på 5 %, indtil nedslaget er
  væk (6.000 / 5 % = 120.000 kr. indkomst over grundbeløbet). Den virker på pensionsudbetalingerne og
  skal derfor indgå i "Find bedste plan" på samme måde som pensionstillægget. Det er grunden til, at
  014a påvirker optimeringen, selv om hovedtallet ikke ændres.

## R003 Skatterabat for ejere fra før 2024 (ESL §§ 36–43) – afklaret

- Rabatten gives til fysiske personer, der har overtaget ejendommen senest 31. december 2023
  (§ 36 og § 38).
- Den beregnes én gang som forskellen mellem skatten for 2024 efter de nye og de gamle regler (§§ 37,
  39, 40), og den **fastholdes nominelt** (§ 40, stk. 5).
- Den bortfalder altid ved ejerskifte (§ 43) og nedsættes forholdsmæssigt, hvis en del af ejendommen
  skifter ejer (§ 41).
- **Modelvalg**: Kernen kan ikke beregne skatten efter de gamle regler. Borgeren taster derfor
  rabatten i kroner, som den står på forskudsopgørelsen eller Vurderingsportalen. Er feltet tomt,
  regnes uden rabat, og det oplyses. Frem i tiden er beløbet fast i kroner og falder dermed med
  inflationen.

## R004 Grundskyld (ESL §§ 17–18, 45, bilag 1) – delvis afklaret

- Grundlag: 80 % af grundværdien for det forudgående år. Produktionsjord beskattes af hele grundværdien.
- Promillen fastsættes af kommunen. I 2024–2028 må den højst være den, der står i lovens bilag 1 for
  kommunen. Bilaget er ikke læst.
- Stigningsbegrænsningen på 4,75 % (§ 45) gælder ikke ejerboliger (DJV C.H.4.6.2) og bruges derfor
  ikke i 014a. Ejerboliger har i stedet rabatten i R003.
- 2026-promillen for alle 98 kommuner mangler i registret. Skatteministeriets oversigt over
  kommuneskatter har den, men henter tabellen dynamisk. T002 henter den ved build eller én gang i
  hånden og krydstjekker mod top-20-listen (Frederiksberg 3,10, København 5,10, Odense 5,70, Aarhus
  6,00, Varde 17,70).

## R005 Indefrysning (ESL §§ 46–51, 59–60) – afklaret

- Lån gives for **forskelsbeløbet** mellem årets skat og skatten i et fast **sammenligningsår**. Det
  er ikke stigningen fra året før.
  - For ejendomsværdiskat er sammenligningsåret 2024, beregnet efter de gamle regler (§ 47, stk. 2).
  - For grundskyld er det 2017 (DJV C.H.4.8.3, § 50).
  - Har man erhvervet ejendommen senere, er sammenligningsåret købsåret (§§ 48 og 50).
- Bagatelgrænse: Et forskelsbeløb på højst 234 kr. (2010-niveau, reguleret efter PSL § 20) indgår
  ikke (§ 51, stk. 3). I 2026 er grænsen 322 kr. og i 2027 331 kr. (Vurderingsportalen).
- Lånet er standard og kan fravælges senest 31. december i indkomståret (§ 64).
- Lånet forfalder ved ejerskifte af hele ejendommen. En ægtefælle kan overtage det (§§ 59–60).
- Renten er 2,16 % i 2026 og tilskrives ved årets udgang. Den kan ikke trækkes fra (se spec).
- **Modelvalg**: Sammenligningsårets skat kan ikke beregnes. Borgeren taster det beløb, der
  indefryses i år, og den samlede indefrosne gæld i dag (begge fra forskudsopgørelsen eller
  `boligskattelaan.skat.dk`). Frem i tiden er forskelsbeløbet årets beløb plus skattens nominelle
  stigning siden i år. Når både vurdering og satser følger inflationen, er det et forsigtigt skøn.
  Er felterne tomme, regnes uden indefrysning.

## R006 Fritidsboliger og udland i 014a

- 014a beregner kun danske boliger. Datamodellen har land og anvendelse fra start (FR-001).
- Et dansk sommerhus får ejendomsværdiskat og grundskyld som en helårsbolig. Pensionistnedslaget er
  dog 2.000 kr. (§ 25), og nedslaget i § 24 gælder sommerhuse (§ 3, stk. 1, nr. 1–5).

## Kilder

- [Ejendomsskatteloven, lov nr. 678 af 3/6/2023 (PDF)](https://www.retsinformation.dk/eli/lta/2023/678/pdf)
- [DJV C.H.4.2.5.1](https://info.skat.dk/data.aspx?oid=1948982), [C.H.4.1.2.2](https://info.skat.dk/data.aspx?oid=2458900),
  [C.H.4.6.2](https://info.skat.dk/data.aspx?oid=2395822), [C.H.4.8.2](https://info.skat.dk/data.aspx?oid=2437373),
  [C.H.4.8.3](https://info.skat.dk/data.aspx?oid=2437374), [C.H.4.8.9](https://info.skat.dk/data.aspx?oid=2437381)
- [Vurderingsportalen, indefrysningslån](https://www.vurderingsportalen.dk/ejerbolig/boligskat/indefrysningslaan/)
- [Skatteministeriet, oversigt over kommuneskatter](https://svmn.dk/tal-og-metode/satser/oversigt-over-kommuneskatter)
