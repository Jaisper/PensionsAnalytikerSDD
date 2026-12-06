# Research: Bolig (014), del 014f – lejebolig og boligydelse

Spec: [spec.md](spec.md) User Story 5. Læst 2026-12-06.

Primærkilde: lov om individuel boligstøtte, LBK nr. 995 af 1. juli 2025 (retsinformation.dk, PDF læst).
Satser: Beskæftigelsesministeriet, [satser for 2026, boligstøtte](https://bm.dk/satser/satser-for-2026/boligstoette)
("gældende fra den 1. januar 2026").

## R501 Hvem får boligydelse

- Lejere har ret til boligstøtte (§ 1). Boligstøtte til pensionister kaldes boligydelse (§ 4). Pensionist
  er den, der modtager folkepension (§ 2, stk. 1 og 3). Andre får boligsikring (§ 3), som er mindre.
- Boligydelse til lejere udbetales som tilskud (§ 30). Til ejere og andelshavere udbetales den som lån
  (§ 31). 014f regner kun tilskuddet til lejere.
- Ydelsen er skattefri (ligningsloven § 7 F; Den juridiske vejledning C.A.2.5.2.7, sekundær).

## R502 Beregningen (§ 21, § 23, § 24, § 33)

```
boligudgift  = min(husleje × arealandel, maks_boligudgift)                      (§§ 10, 12, 14)
ydelse       = 75 % × boligudgift + tillæg − 22,5 % × max(0, indkomst − indkomstgrænse)   (§ 21, stk. 1)
ydelse       = min(ydelse, boligudgift − max(11 % × indkomst, mindste_egenbetaling))      (§ 21, stk. 2)
ydelse       = min(ydelse, maks_ydelse)                                          (§ 23, stk. 1)
ydelse       = rundet ned til et beløb deleligt med 12                           (§ 24)
ydelse       = 0, hvis ydelse < minimumsbeløb                                    (§ 33)
```

Satser 2026 (bm.dk; lovens 2003-beløb × ca. 1,805, § 72, stk. 2–4):

| Sats | § | 2003 (loven) | 2026 |
|------|---|--------------|------|
| Maksimal boligudgift | 14, stk. 1 | 62.600 | 113.000 |
| Tillæg til boligudgiften | 21, stk. 1 | 4.700 | 8.500 |
| Indkomstgrænse | 21, stk. 1 | 111.600 | 201.400 |
| Mindste egenbetaling | 21, stk. 2 | 11.800 | 21.300 |
| Maksimal boligydelse | 23, stk. 1 | 33.036 | 59.628 |
| Minimumsbeløb for udbetaling | 33 | 2.424 | 4.380 |
| Formuegrænse 10 % | 8 a | 587.500 | 1.060.300 |
| Formuegrænse 20 % | 8 a | 1.175.100 | 2.120.800 |

Procenterne (75; 22,5; 11; 10; 20) og arealerne (65 m², 20 m²) står i loven og reguleres ikke.
Beløbene reguleres med satsreguleringen (§ 72, stk. 2), som kernen bruger for andre ydelser.

## R503 Husstandsindkomsten (§ 8, § 8 a)

- Summen af ansøgerens og husstandsmedlemmernes indkomster (børn ikke med).
- Personlig indkomst + positiv kapitalindkomst (før bundfradrag) + aktieindkomst (udbytte op til
  5.000 kr. undtaget).
- Ikke med: supplerende pensionsydelse (ældrecheck, LSP § 72 d) og mediecheck (§ 8, stk. 1, nr. 1 og 3).
  Folkepensionens grundbeløb og pensionstillæg er personlig indkomst og tæller med.
- Formuetillæg (§ 8 a): 0 % af formuen op til den laveste grænse, 10 % mellem grænserne, 20 % over.
  Kernen bruger husstandens likvide formue, som til ældrechecken (friværdi tæller ikke; en lejer har
  ingen). Formuebegrebet i bekendtgørelsen er lidt bredere; det er en forenkling.

## R504 Areal (§ 12)

Boligudgiften medregnes for 65 m² for én person og 20 m² for hver ekstra person (stk. 2). Er boligen
større, nedsættes boligudgiften forholdsmæssigt: `husleje × min(1, (65 + 20 × (personer − 1)) / areal)`.
Undtagelserne (bevægelseshæmmede, enkens bolig i § 13) regnes ikke; § 13 nævnes i forklaringen.

## R505 Husleje og forbrug (§ 10)

Boligudgiften er lejen uden varme, varmt vand og el (§ 10, stk. 2 trækker standardbeløb pr. m² fra, hvis
de er med). Borgeren skriver huslejen uden forbrug (beslutning). Tillæg for vand og vedligeholdelse
(§ 10, stk. 3–4) regnes ikke. Forenkling `boligydelse_husleje_uden_forbrug`.

## R506 I kernen

- Boligydelsen regnes år for år fra folkepensionens start (som ældrechecken), af årets indkomst og
  formue, efter skat og tillæg. Den er en skattefri indtægt i det faste beløb (beslutning) og påvirker
  derfor optimeringen ("Find bedste plan"), ligesom pensionstillægget.
- Par: indkomsten er begges. Ydelsen fordeles efter andelen af huslejen (standard 50/50). Kendes
  partneren kun som skøn, bruges partnerens skønnede indkomst som i pensionstillægget.
- Pensionstillæg og ældrecheck påvirkes ikke af boligydelsen.

## Beslutninger (produktejer 2026-12-06, alle som anbefalet)

1. I det faste beløb som egen kilde; boligkortet viser huslejen og boligydelsen.
2. Ny type "Lejebolig" med husleje pr. måned og areal; leje efter salg får også areal.
3. Husleje uden varme, vand og el.
4. Kun boligydelse til lejere fra folkepensionen. Boligsikring og lån til ejere er forudsætninger.
