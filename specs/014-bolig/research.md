# Research: Bolig (014), del 014a – boligskatter

Læst 2026-12-01 og tjekket 2026-12-02. Primærkilden er ejendomsskatteloven (ESL), lov nr. 678 af
3. juni 2023, læst som PDF fra retsinformation.dk. Der findes ingen lovbekendtgørelse, så ændringslovene
er læst én for én (T001):

| Ændringslov | Betydning for 014a |
|---|---|
| Lov nr. 1564/2023 § 6 | Ingen (dækningsafgift, pensionistlån) |
| Lov nr. 594/2024 | Ingen (dækningsafgift) |
| Lov nr. 1214/2024 | § 47, stk. 2: sammenligningsårets skat for 2024 opgøres nu efter ESL selv, og lånet for ejendomsværdiskat opgøres første gang for 2026. § 48: "erhverves" bliver "overtages" |
| Lov nr. 1471/2024 | Ingen (stigningsbegrænsning for dækningsafgift, §§ 45 a–d) |
| Lov nr. 1692/2024 § 6 | Ingen (redaktionel) |
| Lov nr. 562/2025 | § 22, stk. 1, flyttes til § 13, stk. 1, så satserne nu står i § 22, stk. 1–3. § 23, stk. 2: "før" bliver "senest" 1. juli 1998. Ellers landbrug og erhverv |
| Lov nr. 1779/2025 | Foreløbige beskatningsgrundlag (§ 13, stk. 5–7) og sammenligningsår ved ophørt samvurdering (§ 50, stk. 6–8). Ingen satser |
| L 3 (2025-26, 2. saml., vedtaget 25. juni 2026) | Naturejendomme fra 2027, vurderinger 2026/27 og kolonihaver. Lovnummeret er ikke fundet; ingen satser for ejerboliger |

Alle satser for 2026 og 2027 står i Skatteministeriets oversigt "Satser og beløbsgrænser i lovgivningen:
Ejendomsskatteloven" og er skrevet i registret med status "verificeret". Den juridiske vejledning
2026-2 (C.H.4) er brugt som støtte.

## R001 Ejendomsværdiskat (ESL §§ 13, 22) – afklaret

- Beskatningsgrundlag: 80 % af den ejendomsværdi, der er ansat for det **forudgående** indkomstår
  (§ 13, stk. 2). Der er ikke længere noget skattestop eller "laveste af" (DJV C.H.4.2.5.1).
- Sats: 5,1 promille op til et grundbeløb på 9.200.000 kr. (2024-niveau) og 14,0 promille over (§ 22, stk. 2).
- Grundbeløbet reguleres hvert andet år med et ejerboligværdiindeks (2024 = 100,0), første gang for
  2026, og rundes op til hele 1.000 kr. (nu § 22, stk. 2–3). **Grænsen er 9.007.000 kr. i 2026 og
  2027** (Skatteministeriets satser). Tallet 9.706.000 kr. fra et eksempel i DJV var forkert.
- Modelvalg: Frem i tiden fremskrives grænsen med kernens satsregulering (`reguleres = true`), og
  vurderingen følger inflationen. Kernen har ikke et ejerboligværdiindeks.

## R002 Nedslag i ejendomsværdiskatten (ESL §§ 23–26) – afklaret

| Nedslag | Regel | Bortfald |
|---|---|---|
| § 23 | 1,0 promille af grundlaget, når ejendommen er erhvervet senest 1. juli 1998 | Ved ejerskifte, dog ikke mellem ægtefæller eller medejere fra før 1998; en længstlevende ægtefælle bevarer det |
| § 24 | Yderligere 2,1 promille, højst 1.200 kr. pr. boligenhed, for samme ejere. Ikke for ejerlejligheder og fredede ejendomme (LL § 15 K) | Som § 23 |
| § 25 | **Pensionistnedslag**: 6.000 kr. pr. boligenhed, når ejeren eller den samlevende ægtefælle har nået folkepensionsalderen inden årets udgang. For fritidsboliger 2.000 kr. Skatten kan ikke blive negativ | En længstlevende ægtefælle bevarer det, indtil et nyt ægteskab indgås (stk. 3) |
| § 26 | Nedslaget i § 25 aftrappes med **5 % af** personlig indkomst + positiv kapitalindkomst + positiv aktieindkomst (udbytte op til 5.000 kr. undtaget) over 174.600 kr. (2010-niveau). For gifte gælder samlet indkomst over 268.600 kr. (2010-niveau), og udbytte op til 10.000 kr. er undtaget. Grundbeløbene reguleres efter PSL § 20 | – |

- Beløbene på 6.000 og 2.000 kr. i § 25 står i loven uden regulering. De er altså nominelle og falder
  i dagens kroner.
- Grundbeløbene i § 26 er 239.800 kr. for enlige og 368.800 kr. for ægtepar i 2026 (246.800 og
  379.600 kr. i 2027), ifølge Skatteministeriets satser.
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
- 2026-promillen for alle 98 kommuner står i Skatteministeriets regneark kommuneskattesatser_2026.xlsx,
  kolonnen "Grundskyldspromille". Det er samme regneark, som kommuneskatten kommer fra. Den er lagt i
  `kommuner_2026.toml` og krydstjekket mod top-20-listen (Frederiksberg 3,10, København 5,10, Odense
  5,70, Aarhus 6,00, Varde 17,70).

## R005 Indefrysning (ESL §§ 46–51, 59–60) – afklaret

- Lån gives for **forskelsbeløbet** mellem årets skat og skatten i et fast **sammenligningsår**. Det
  er ikke stigningen fra året før.
  - For ejendomsværdiskat er sammenligningsåret 2024 (§ 47, stk. 2). Efter lov nr. 1214/2024 er det
    skatten for 2024 efter ESL, og lånet opgøres første gang for 2026.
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

### Modelvalg fra implementeringen (T003–T009)

- Beløbene i `Bolig` (vurderinger, rabat, indefrysning) gælder **hele boligen**. Kernen ganger med
  profilens ejerandel. Hjælpeteksterne skal sige det.
- Indefrysningen følger stigningen i skatten **før pensionistnedslaget**. Ellers ville aftrapningen
  i § 26 blive indefrosset i stedet for betalt, og den skal betales.
- Pensionistnedslaget gives, når personen eller ægtefællen har nået folkepensionsalderen i året
  (§ 25), også ved opsat folkepension. Indkomsten efter § 26 er personlig indkomst, kapitalindkomst
  fra opsparingen, anden kapitalindkomst og aktieindkomst (realiserede gevinster; udbytte modelleres
  ikke, så bundfradraget for udbytte bruges ikke). For gifte lægges partnerens tilsvarende indkomst
  til. Samlevende uden ægteskab regnes som enlige (§ 26 taler om ægtefæller).

## R006 Fritidsboliger og udland i 014a

- 014a beregner kun danske boliger. Datamodellen har land og anvendelse fra start (FR-001).
- Et dansk sommerhus får ejendomsværdiskat og grundskyld som en helårsbolig. Pensionistnedslaget er
  dog 2.000 kr. (§ 25), og nedslaget i § 24 gælder sommerhuse (§ 3, stk. 1, nr. 1–5).

## Kilder

- [Ejendomsskatteloven, lov nr. 678 af 3/6/2023 (PDF)](https://www.retsinformation.dk/eli/lta/2023/678/pdf)
- [DJV C.H.4.2.5.1](https://info.skat.dk/data.aspx?oid=1948982), [C.H.4.1.2.2](https://info.skat.dk/data.aspx?oid=2458900),
  [C.H.4.6.2](https://info.skat.dk/data.aspx?oid=2395822), [C.H.4.8.2](https://info.skat.dk/data.aspx?oid=2437373),
  [C.H.4.8.3](https://info.skat.dk/data.aspx?oid=2437374), [C.H.4.8.9](https://info.skat.dk/data.aspx?oid=2437381)
- Ændringslove: lov nr. [1564/2023](https://www.retsinformation.dk/eli/lta/2023/1564/pdf),
  [594/2024](https://www.retsinformation.dk/eli/lta/2024/594/pdf), [1214/2024](https://www.retsinformation.dk/eli/lta/2024/1214/pdf),
  [1471/2024](https://www.retsinformation.dk/eli/lta/2024/1471/pdf), [1692/2024](https://www.retsinformation.dk/eli/lta/2024/1692/pdf),
  [562/2025](https://www.retsinformation.dk/eli/lta/2025/562/pdf), [1779/2025](https://www.retsinformation.dk/eli/lta/2025/1779/pdf)
- [Skatteministeriet, satser og beløbsgrænser: Ejendomsskatteloven](https://svmn.dk/tal-og-metode/satser/satser-og-beloebsgraenser-i-lovgivningen/ejendomsskatteloven)
- [Skatteministeriet, kommuneskattesatser_2026.xlsx](https://svmn.dk/media/0oia30i5/kommuneskattesatser_2026.xlsx)
- [Vurderingsportalen, indefrysningslån](https://www.vurderingsportalen.dk/ejerbolig/boligskat/indefrysningslaan/)
- [Skatteministeriet, oversigt over kommuneskatter](https://svmn.dk/tal-og-metode/satser/oversigt-over-kommuneskatter)
