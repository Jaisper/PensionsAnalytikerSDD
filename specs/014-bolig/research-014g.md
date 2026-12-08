# Research: Bolig (014), del 014g – boliger i udlandet

Spec: [spec.md](spec.md), User Story 6, FR-011, FR-012. Læst 2026-12-06.

Allerede på plads fra 014a: flere boliger, anvendelse (højst én helårsbolig, afvises med forklaring),
ejerandel for dig og partner med resten ejet af andre (sameje), feltet `land` (i dag kun "DK"). 014g
handler derfor om **boliger uden for Danmark** og **valuta**.

## R301 Dansk ejendomsværdiskat af udenlandske boliger

Fuldt skattepligtige betaler dansk ejendomsværdiskat af ejerboliger og fritidsboliger i udlandet med de
samme satser (5,1 promille op til grundbeløbet, 14 promille over) og de samme nedslag: pensionistnedslag
(ESL §§ 25–26, "uafhængigt af om de pågældende er hjemmehørende her i landet"), 1998-nedslag (§§ 23–24)
og skatterabat (§§ 36–43). Kilde: Den juridiske vejledning C.H.4.2.5.2; skat.dk "Ejendom i udlandet".

**Beregningsgrundlaget** er ikke en offentlig vurdering. Der er ingen godkendt udenlandsk vurdering for
2024 og frem. Grundlaget er handelsværdien pr. 1. januar i et basisår:

| Indkomstår | Handelsværdi pr. |
|---|---|
| 2024 | 1.1.2022 |
| 2025–2026 | 1.1.2024 |
| 2027 | 1.1.2026 |

Handelsværdien fastsættes i rækkefølge: (1) købsprisen indekseret med et godkendt indeks (svensk
fritidshusindeks, OECD-indeks for ti lande, britisk HPI), (2) dansk sommerhusindeks for andre lande,
begge uden fradrag, ellers (3) anden dokumentation eller (4) skøn, og så 80 % af værdien
(forsigtighedsprincippet). Skattestyrelsens indekstal står i SKM2025.229.VURDST (2024) og
SKM2026.242.VURDST (2025).

**Konsekvens:** Borgeren har allerede grundlaget. Det står på forskudsopgørelsen og årsopgørelsen som
den ejendomsværdi, skatten er regnet af. Indekstallene skal kun bruges til at finde det. Kernen behøver
ikke indekstabellerne.

**Grundskyld** er en kommuneskat af danske grunde. Den gælder ikke i udlandet. Udenlandske
"grundskatter" kan heller ikke modregnes (§ 27).

## R302 Modregning af udenlandsk ejendomsskat (ESL § 27)

Den udenlandske skat af boligen trækkes fra den danske ejendomsværdiskat. Det sker bolig for bolig og
højst med den danske skat. Eksempler fra skat.dk: Sveriges fastighetsavgift, Spaniens IBI og Frankrigs
taxe foncière/d'habitation. Grundskatter, tinglysningsafgifter og andre afgifter ved overdragelse og
belåning indgår ikke.

**Dobbeltbeskatningsoverenskomster:** I nogle lande bortfalder den danske skat helt. Den vigtigste
særregel er Frankrig (SKM2008.530.SKAT): Ejendomme købt før 29.11.2007 af personer, der har været
fuldt skattepligtige i Danmark siden 28.11.2007, er fritaget. Kilderne lister ikke lande og metoder.

## R303 Svensk fastighetsavgift

Kommunal fastighetsavgift for småhus (også fritidshus) er 0,75 % af taxeringsvärdet, højst takbeloppet
pr. bostadsbyggnad. Takbeloppet er 10.425 SEK for inkomståret 2026 og 10.074 SEK for 2025 (Skatteverket).
Det reguleres hvert år med inkomstbasbeloppet. Nye huse (värdeår 2012 og senere) er fritaget i 15 år.
Fastighetsavgiften betales af den, der ejer huset 1. januar, efter ejerandel.

**Bostadsrätt:** Ejeren af en bostadsrätt betaler ikke selv fastighetsavgift (föreningen gør), og
boligen er en andel i en forening, ikke fast ejendom. Den svarer til den danske andelsbolig (014h).

## R304 Valuta

FR-012: Beløb i fremmed valuta omregnes med registrets kurs og dato. Danmarks Nationalbanks
officielle kurser (API, statistikbanken DNVALD) hentes, når siden bygges, som EJ56 (Princip VII).
Fremadrettet regnes alt i dagens kroner. Kursen holdes fast (modelvalg og forenkling).

## R305 Prisudvikling uden for Danmark

014e bruger DST's EJ56, som kun dækker Danmark. Sverige har SCB's fastighetsprisindex pr. län.
Det er et ekstra datasæt med egen geografi. Spec'en siger "andet land: prisudvikling følger
inflationen" og "Sverige: tabel afklares".

## R306 Lovteksten (lov nr. 678 af 3/6/2023, læst 2026-12-06)

- § 3, stk. 2: ejendomsværdiskat af ejendomme som i stk. 1, nr. 1–5, 9 og 10 "beliggende i udlandet".
- § 14, stk. 1–2: 80 % af en udenlandsk offentlig vurdering, der kan sidestilles med en dansk. Findes
  den ikke, er grundlaget handelsværdien for det forudgående indkomstår: indekseret købspris (nr. 1–2,
  fuld værdi), ellers dokumentation eller skøn (nr. 3–4, 80 %).
- §§ 22–25: samme satser og nedslag. § 24 nævner udtrykkeligt "og stk. 2" (udlandet). Der er ingen
  særlig sats for udlandet.
- § 13, stk. 1: nedslagene trækkes i rækkefølgen §§ 15, 23–25 og 27, og rabatten efter § 40.
  Kernen trækker § 27 efter 1998- og pensionistnedslaget (fortolkning: lovens rækkefølge).
- § 27: "Skat, der er betalt til en fremmed stat ... beregnet med henvisning til værdien af en fast
  ejendom beliggende dér, kan fradrages i ejendomsværdiskatten for samme ejendom. Grundskatter ... er
  ikke omfattet". Stk. 2: højst den opgjorte ejendomsværdiskat.
- Grundskyld (§§ 4 og 28) er kommunens skat af danske grunde efter ejendomsvurderingsloven. Den gælder
  ikke udenlandske boliger.

## Beslutninger (produktejer 2026-12-06, alle som anbefalet)

1. **Grundlaget** tastes af borgeren fra forskudsopgørelsen eller årsopgørelsen i kroner. Kernen
   bruger det direkte som beskatningsgrundlag (80 %-reglen er allerede anvendt, hvor den gælder) og
   lader det følge inflationen. Ingen indekstabeller i registret.
2. **Sverige:** Kernen regner fastighetsavgiften: 0,75 % af taxeringsvärdet, højst takbeloppet (SEK,
   inkomståret 2026), omregnet til kroner. Taxeringsvärde og takbelopp følger inflationen
   (forenkling). Avgiften er en boligudgift og modregnes efter § 27.
3. **Prisudvikling** uden for Danmark følger inflationen. 014e's valg gælder kun danske boliger.
4. **DBO-fritagelse:** Et afkrydsningsfelt "Fritaget for dansk ejendomsværdiskat efter en
   dobbeltbeskatningsoverenskomst" med Frankrig (købt før 29.11.2007) som eksempel. Den lokale skat
   er stadig en boligudgift.
5. **Bostadsrätt** venter til andelsboligen (014h). Skov og landbrug og ubebygget grund flyttes ud
   af 014g.

## R307 Historisk prisudvikling for Sverige (SCB, læst 2026-12-07)

Produktejeren ønsker (2026-12-07), at "historisk" også virker for svenske boliger med 014e's metode.
Beslutning 3 gælder herefter kun andre lande end Danmark og Sverige.

Kilde: SCB's statistikdatabas, PxWeb API v1 (`https://api.scb.se/OV0104/v1/doris/sv/ssd/`). Licens
**CC0** ("Vi använder licensen CC0 för dessa data", scb.se/vara-tjanster/oppna-data). Hentes ved build
af `scripts/hent_boligpriser.py se`, ingen kald under kørsel.

| Brug | Tabel-id | Indhold | Enhed | Periode | Geografi |
|---|---|---|---|---|---|
| Permanente småhuse | `BO/BO0501/BO0501A/FastpiPSLanAr`, indhold `BO0501R5` | Fastighetsprisindex för permanenta småhus | indeks, 1990 = 100, årligt | 1990–2025 | 20 län + Riket ("08+09" = Kalmar og Gotlands län samlet) |
| Fritidshuse | `BO/BO0501/BO0501A/FastpiFritidRegAr`, indhold `BO0501O1` | Fastighetsprisindex för fritidshus | indeks, 1981 = 100, årligt | 1975–2025 | 8 regioner + Riket, **ikke pr. län** |
| KPI til og med 2025 | `PR/PR0101/PR0101A/KPItotM`, indhold `000004VU` | KPI, fastställda tal | indeks, 1980 = 100, månedligt | 1980M01–2025M12 (opdateres ikke længere) | Riket |
| KPI fra 2026 | `PR/PR0101/PR0101A/KPI2020M1980`, indhold `000007MM` | Fastställda KPI-tal enl. 2020=100 ombasat till 1980=100 | indeks, 1980 = 100, månedligt | 2026M01– | Riket |

Ingen huller i nogen serie (tjekket 2026-12-07). KPI skiftede basis i 2026; de to KPI-tabeller ligger på
samme basis (1980 = 100) og kædes måned for måned. Årstallet er gennemsnittet af årets tolv måneder
(som PRIS8's årsgennemsnit); kun hele år bruges.

Real serie = indeks / KPI-årsgennemsnit. Fritidshusindekset starter i 1975, men KPI i 1980, så den reale
serie for fritidshuse starter i 1980. Småhuse starter i 1990.

**Geografi for fritidshuse.** Regionerne er kyst- og indlandsområder (fx "Södra ostkusten, Öland och
Gotland"), som ikke følger länsgrænserne. Kun tre regioner svarer præcist til hele län: Stockholms län
(01), Sydsverige (RIKS4 = Skåne og Blekinge) og Övre Norrland (RIKS8 = Västerbotten og Norrbotten).
Fritidshuse i de län bruger regionen; i alle andre län bruges Riket med årsagen "ikke opgjort pr. län".

**Boligtyper.** Parcelhus og rækkehus → permanente småhuse; sommerhus → fritidshuse. Ejerlejlighed
(ägarlägenhet) har intet indeks og følger inflationen med årsag. Bostadsrätt er uden for 014g.

**Valuta og inflation.** Den reale vækst måles mod svensk KPI, mens beløbene regnes om med fast kurs og
fremskrives med den inflation, borgeren har valgt (forenkling `udland_svensk_real_vaekst`).
