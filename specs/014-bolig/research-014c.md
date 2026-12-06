# Research: Bolig (014), del 014c – salg og flytning

Spec: [spec.md](spec.md) User Story 4, FR-004, FR-008, FR-015. Læst 2026-12-06.

## R401 Gevinst ved salg

- **Helårsbolig:** Gevinsten er skattefri efter parcelhusreglen (ejendomsavancebeskatningsloven § 8),
  når boligen har tjent som bolig for ejeren eller husstanden i ejertiden, og grunden er under
  1.400 m² (eller ikke kan udstykkes). Kernen regner gevinsten som skattefri og siger det.
- **Fritidsbolig:** Gevinsten er som udgangspunkt skattepligtig som kapitalindkomst (EBL §§ 1 og 4).
  For sommerhuse gælder § 8, stk. 2, kun, hvis ejeren har brugt det til fritidsformål, og
  grundarealet er under 1.400 m². Spec'en siger: forbehold, ikke beregnet i første version
  (Edge Cases). Det gælder også boliger i udlandet (014g).

## R402 Provenu

Provenu = salgspris − salgsomkostninger − restgæld − indefrosset gæld.

- **Restgæld:** Lånene indfries ved salget. Restgælden er den ved salgsårets udgang (014b's plan).
- **Indefrosset gæld:** Forfalder med renter ved ejerskifte (ESL § 59, stk. 1; for udlandet stk. 5). Gælden afhænger af skatten, som
  afhænger af indkomsten, som afhænger af provenuet. Kernen tager gælden ved salgsåret fra et
  forløb uden pensionistnedslagets loft. Det er en forenkling og markeres; forskellen er lille, fordi
  indefrysningen følger skatten før pensionistnedslaget (014a, R005).
- **Salgsomkostninger** (mægler, annoncering, salgsopstilling, ejerskifteforsikring): Bolius anslår
  "typisk over 100.000 kr." for et hus solgt til 2,5 mio. kr., altså ca. 4 %. Det er standarden i
  registret (status "sekundaer"), og borgeren kan skrive sit eget beløb.
- **Salgsprisen** er som standard den fremskrevne værdi i salgsåret (inflation eller historisk, 014e),
  og borgeren kan skrive sin egen (i dagens kroner).
- **Tidspunkt:** Salget sker ved salgsårets udgang. Skat og ydelse betales hele salgsåret, og provenuet
  indgår fra året efter (spec US4).

## R403 Køb af ny bolig

- **Tinglysningsafgift af skødet** (tinglysningsafgiftsloven § 4): 1.850 kr. plus 0,6 % af købesummen
  (2026; Skatteministeriet og Den juridiske vejledning E.B.3.1.2.1).
- **Pant** (§ 5 for nye lån): 1.825 kr. plus 1,25 % af pantets beløb fra 1.1.2026 (skat.dk,
  nyhedsbrev). Det gælder kun nye realkredit- eller banklån i den nye bolig.
- **1998-nedslaget** bortfalder ved ejerskifte (ESL § 23, stk. 2). En købt bolig har det ikke.
- **Vurdering:** Den nye bolig skal have en ejendomsværdi for skatten. Borgeren taster den (fra
  boligsiden eller vurderingsportalen) som for andre boliger.

## R404 Ældrecheck og formue

Provenuet er likvid formue (LSP § 72 d, stk. 2), uanset om det bruges i planen eller står urørt.
Ældrecheckens formuegrænse står i registret. Bliver formuen for stor efter salget, bortfalder
ældrechecken. Det vises som konsekvens ved salgsåret (US4 scenarie 3, FR-008).

## R405 Leje

En lejebolig har husleje og ingen skatter. Huslejen er en boligudgift, som er vist under hovedtallet
(FR-007), og som følger inflationen. Boligstøtte er ikke med (014f).

## Beslutninger (produktejer 2026-12-06, alle som anbefalet)

1. **Provenuet:** Borgeren vælger, som for opsparing (013): "Brug i udbetalingen" (standard) eller
   urørt. Begge tæller som formue.
2. **Efter salget:** køb af en ny bolig, leje eller intet. En købt bolig er en ny bolig i listen med
   købsår, købspris og egne lån.
3. **Tidslinjen:** én bjælke pr. bolig. Enden kan trækkes for at vælge salgsår (FR-015), og der er også
   et felt "Salgsår" i kortet. Bjælken står i boligens kort i "Dine boliger", fordi pensionens tidslinje
   ikke har boligrækker (gennemsynet 2026-12-02).
