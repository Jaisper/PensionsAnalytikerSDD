# Research: Bolig (014), del 014d – brug friværdien

Spec: [spec.md](spec.md) User Story 7. Læst 2026-12-06.

## R601 Låneformer

- **Tillægslån**: et nyt realkreditlån (eller banklån) i boligen i et valgt år. Beløbet udbetales én gang, og
  lånet afvikles som andre lån (annuitet, evt. med afdragsfrihed). Det svarer til lånene i 014b med et
  optagelsesår.
- **Nedsparingslån**: et lån, hvor borgeren får et fast beløb udbetalt i en periode (typisk hver måned eller
  hvert kvartal). Der betales ikke ydelse; renter og bidrag lægges til gælden, og gælden indfries ved salg
  eller død. Udbydes af banker og realkreditinstitutter (fx [Nordea](https://www.nordea.dk/privat/dit-liv/bolig/nedsparingslaan.html),
  [Coop Bank](https://coopbank.dk/bolig/laan-i-frivaerdi/nedsparingslaan/)); vilkårene varierer. Kilde:
  [Bolius](https://www.bolius.dk/saadan-bruger-du-din-frivaerdi-som-pensionist-43477) (sekundær).
- Modelvalg: Nedsparingslånets beløb pr. år er fast i kroner fra startåret (som en aftale), udbetales primo
  året, og renter og bidrag regnes af gælden efter udbetalingen. Gælden vokser, til boligen sælges eller
  planen slutter.

## R602 Belåningsgrænser

- Realkreditlån: højst 80 % af værdien for ejerboliger til helårsbrug og 75 % for fritidshuse uden
  erhvervsmæssig udlejning (lov om realkreditlån og realkreditobligationer m.v. § 5 og bekendtgørelsen om
  lånegrænser; [Finans Danmark](https://finansdanmark.dk/gode-raad/forstaa-dit-realkreditlaan/laanegraenser-loebetider-og-afdragsfrihed),
  sekundær). Institutterne afgør i den enkelte sag, om rammen kan bruges.
- Nedsparingslån: institutternes praksis er typisk højst 60 % af værdien, også når renterne er lagt til
  (Finanstilsynet 2022, Bolius; spec'ens kildetabel, sekundær).
- Kernen afviser et tillægslån, der bringer al gæld i boligen over realkreditgrænsen i optagelsesåret, og
  et nedsparingslån, hvis gæld (inkl. renter) overstiger 60 % af værdien i noget år til planens slutning
  eller salget (beslutning 2).

## R603 Skat

- Renter og bidrag på realkreditlån er renteudgifter med fradrag i kapitalindkomsten (PSL § 4, LL § 5;
  014b).
- Tilskrevne renter: Skatterådet har bekræftet, at renter, der tilskrives en nedsparingskredit, giver fradrag
  i det indkomstår, de tilskrives, når de kan rummes inden for kreditmaksimum (ligningslovens § 5, stk. 1;
  [skat.dk, bindende svar](https://info.skat.dk/data.aspx?oid=2160932), sekundær). Kernen giver fradrag for
  nedsparingslånets renter og bidrag i det år, de lægges til gælden.
- Lånebeløbet er ikke indkomst. Det er likvid formue, når det står på opsparingen (ældrecheck, boligydelse).
- Tinglysningsafgift af pant (tinglysningsafgiftsloven § 5): fast beløb + procent af pantets beløb (014c's
  register). For et nedsparingslån regnes afgiften af summen af udbetalingerne i startåret.
- Kurtage, kursskæring og etableringsgebyrer er ikke med (forenkling `frivaerdilaan_uden_gebyrer`).

## R604 Visning og forbehold

- Lånet giver et beløb ind i planen (eller urørt) og en ydelse ud (tillægslån) eller voksende gæld
  (nedsparingslån). Restgæld og friværdi år for år og ved planens slutning står i boligkortet.
- Friværdien ved planens slutning er det, der er tilbage til arven (015).
- Forbehold: "Det er information, ikke rådgivning. Tjek vilkårene hos dit realkreditinstitut eller din bank."

## Beslutninger (produktejer 2026-12-06, alle som anbefalet)

1. Begge låneformer.
2. 60 % for nedsparingslån (inkl. renter), 80 % (helårs) og 75 % (fritid) for tillægslån.
3. Pengene i planen (standard) eller urørt, som provenuet ved salg.
4. Borgeren skriver renten og bidraget; ingen standardrente.
