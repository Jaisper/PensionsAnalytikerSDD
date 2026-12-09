# Research 014k – indefrysning og pensionistlån

Slået op 2026-12-08. ft.dk, retsinformation.dk og info.skat.dk kunne ikke læses automatisk
(403 eller tomme sider), så lovteksterne er ikke citeret direkte. Kilderne er Vurderingsportalen
(Vurderingsstyrelsen, myndighedens egen vejledning) og sekundære kilder.

## R901 Gamle indefrysningslån (2018–2023)

- Vurderingsportalen, [indefrysningslån](https://www.vurderingsportalen.dk/ejerbolig/boligskat/indefrysningslaan/)
  (aktuel side med satser for 2027): "Frem til 2024 kunne du indefryse eventuelle stigninger i din
  grundskyld med et lån hos kommunen. Disse lån bliver indtil videre i kommunerne og er fortsat
  rentefri." og "Lån før 2024 administreres af kommunen".
- [Nordea](https://www.nordea.com/da/nyhed/her-er-alt-du-boer-vide-om-dine-boligskattelaan)
  (15.4.2025): lånene er "midlertidigt" rentefrie på grund af tekniske problemer og forventes forrentet
  "i løbet af 2026". Det er en forventning fra april 2025, ikke en afgørelse.

**Beslutning**: Myndighedens nyere side går forud. Rente 0 i registret
(`ejendom.indefrysning.rente_gammel`, verificeret), og advarslen `BOLIG_GAMLE_LAAN_RENTE` siger, at det
kan ændre sig. Spec'ens forslag (et scenarie med rente) er ikke bygget. Registerposten kan ændres, når
en rente er besluttet.

## R902 Dødsfald og ægtefælle

- Pensionistlån (Vurderingsportalen,
  [vilkår og betingelser](https://www.vurderingsportalen.dk/ejerbolig/boligskat/pensionistlaan/vilkaar-og-betingelser/)):
  "Hvis ejendommen skifter ejer, fx ved salg eller dødsfald, skal du eller boet efter dig betale
  pensionistlånet tilbage." Undtagelse: "hvis den nye ejer er din ægtefælle, og din ægtefælle samtidig
  overtager pensionistlånet". "Ægtefællen kan også overtage dit pensionistlån, hvis du dør."
- Indefrysningslån: Vurderingsportalen nævner kun salg ("Det skal først betales tilbage, når du sælger
  din ejendom"). ESL §§ 59–60 (forfald ved ejerskifte) er ikke læst i lovteksten. Uskiftet bo er ikke
  nævnt nogen steder.

**Beslutning**: Gælden forfalder ved ejerskifte. En efterlevende ægtefælle kan overtage den. Kernen
regner ikke dødsfald. Gælden indgår i friværdien, som 015 (arv) og 022 (efterladte) skal bruge. Kravet er
skrevet ind i begge specs.

## R903 Pensionistlån efter 2024

- Hjemmel: ESL §§ 53–55 og 57–65 (lov nr. 678 af 3.6.2023), justeret ved lov nr. 1214/2024
  (Vurderingsportalen henviser til begge). Ordningen overgik fra kommunerne til Skatteforvaltningen
  1.1.2024. Lån hos kommunerne blev "sat i bero, men der vil fortsat komme renter på".
- Dækning: **kun grundskyld** ("Du kan få lån til betaling af din grundskyld"; Nordea: "dækker hele
  grundskylden, men ikke ejendomsværdiskatten"). Et indefrysningslån for samme år trækkes fra
  grundskylden først.
- Hvem: folkepensionsalderen, efterløn eller pension, eller ejer med en ægtefælle, der opfylder det.
  Efterløn og førtidspension er ikke regnet med (forenkling `pensionistlaan_frivaerdi`).
- Sikkerhed: skadesløsbrev eller ejerpantebrev "hvor der stilles sikkerhed i friværdien af den seneste
  offentligt fastsatte ejendomsværdi". "Lånet stopper, hvis der ikke er friværdi til at tinglyse yderligere
  sikkerhed." Vi regner: offentlig ejendomsværdi − restgæld ved årets udgang − boligskattegæld primo ≥ årets
  lån. Ellers stopper nye lån for altid (advarsel `BOLIG_PENSIONISTLAAN_STOPPER`).
- Rente: samme som indefrysningslån, 2,16 % i 2026 og 2,27 % i 2027. "Der opkræves ikke renters rente af
  pensionistlån." Renten regnes derfor kun af hovedstolen. En eksisterende saldo regnes som hovedstol
  (forenkling i oplysningen).
- Kun én ejendom (014 FR-017). Vurderingsportalen siger det ikke direkte, men produktejerens spec gør.

## R904 Fravalg af indefrysning (FR-019)

Indefrysning kan fravælges pr. indkomstår på forskudsopgørelsen (Ældre Sagen, sekundær). Modellen har
"stop fra år" (`indefrysning_stop_aar`). Fra det år betales stigningen, og gælden vokser kun med renten.

## R905 Fradrag (FR-020)

Renten på indefrysningslån kan ikke trækkes fra (lov om lån til betaling af ejendomsskatter § 5, stk.
3, læst i 014a). Pensionistlånets rente behandles ens. Gælden indgår ikke i kapitalindkomsten. Det er
testet (`test_renten_paa_boligskattegaeld_er_ikke_kapitalindkomst`).

## Uverificeret

- Lovteksten i ESL §§ 53–65 og §§ 59–60 er ikke læst direkte (retsinformation kræver JavaScript).
- Uskiftet bo.
- Om "kun én ejendom" gælder efter 2024 (står i spec'en, ikke fundet hos myndigheden).
