# Research: Bolig (014), del 014e – boligværdi og prisudvikling

Metoden står i [spec.md](spec.md), afsnittet "Boligværdi og prisudvikling (014e)", User Story 3,
FR-005 og SC-005.

## R201 Prisindekset EJ56 – afklaret

Danmarks Statistik, Statistikbanken EJ56 "Prisindeks for ejendomssalg efter område,
ejendomskategori, enhed og tid" (hentet via api.statbank.dk 2026-12-06, tabellen opdateret
2026-11-30).

- Område: hele landet (000), 5 regioner (081–085) og 11 landsdele (01–11).
- Ejendomskategori: enfamiliehuse (0111), sommerhuse (0801), ejerlejligheder i alt (2103).
- Enhed: indeks (100), kvartalsændring (210), årsændring (310).
- Tid: kvartaler 1992K1–2026K2. "De seneste fire kvartaler er foreløbige tal."

**Huller** (data undertrykt ved for få handler):
- Bornholm, enfamiliehuse og sommerhuse: først fra 2006.
- Bornholm, ejerlejligheder: ingen data.
- Byen København og Københavns omegn, sommerhuse: ingen data.

Typerne i 014a passer: parcelhus og rækkehus → enfamiliehuse; ejerlejlighed → ejerlejligheder;
sommerhus → sommerhuse.

## R202 Forbrugerprisindekset – afklaret

PRIS111 og PRIS113 er ikke længere aktive (sidste periode 2025M12). Aktive tabeller: PRIS01 (måned,
fra 2000M12) og **PRIS8** (årsgennemsnit, 1900–2025). PRIS8 dækker hele EJ56-serien og bruges.
Årsindekset for EJ56 er gennemsnittet af årets fire kvartaler; kun hele år indgår (2026 udelades,
indtil året er komplet). Realt indeks = EJ56-årsgennemsnit / PRIS8.

## R203 Kommune → landsdel – afklaret

Danmarks Statistik, nomenklaturen "Regioner, landsdele og kommuner, v1:2007-"
(dst.dk/da/Statistik/dokumentation/nomenklaturer/nuts, CSV
dst.dk/klassifikationsbilag/5d18d1e0-400b-4505-92ad-6782915980a3csv_da). Niveau 1 = region, 2 =
landsdel, 3 = kommune. 99 enheder på niveau 3; registrets 98 kommuner passer efter normalisering af
navnet, med to undtagelser: DST skriver "Vesthimmerlands", og Christiansø er ikke en kommune.
Koblingen lægges i `kommuner_2026.toml` som tabellen `[landsdel]` med kilde.

## R204 Licens – afklaret

Danmarks Statistiks data må bruges frit med kildeangivelse. Udtrækket hentes ved build eller
fryses i registret med tabel-id og hentedato (FR-005, Princip VII). Finans Danmarks
kvadratmeterpriser bruges ikke (beslutning 2026-12-01: kun hvis licensen tillader det; landsdel er
standard).

## R205 Prøveberegning og et problem med percentilerne – besluttet 2026-12-06: forslag 1, vindue 1992–

Realt årligt geometrisk gennemsnit, enfamiliehuse (EJ56 / PRIS8, hele år):

| Område | 1992–2025 | Seneste 10 år | Seneste 20 år | Rullende 20 år p10 / p50 / p90 |
|---|---|---|---|---|
| Hele landet | 2,64 % | 2,01 % | 0,79 % | 1,33 / 2,17 / 2,90 % |
| Byen København | 4,89 % | 3,91 % | 2,31 % | 3,13 / 4,52 / 5,39 % |
| Østjylland | 2,64 % | 1,62 % | 0,93 % | 1,56 / 2,25 / 3,16 % |
| Vestjylland | 1,01 % | 0,15 % | −0,12 % | 0,16 / 0,68 / 1,53 % |
| Nordjylland | 1,48 % | 0,24 % | 0,21 % | 0,65 / 1,31 / 2,04 % |

**Problemet**: Serien har kun 34 hele år. Med 20-årsvinduer er der 14 vinduer, de overlapper næsten
helt, og alle starter i 1992–2005, så alle indeholder opsvinget 1993–2006, hvor renten faldt
kraftigt. Specens "lav = 10. percentil" bliver derfor 1,33 % realt for hele landet, mens de seneste
20 år kun gav 0,79 %. Det lave forløb er altså højere end det, der faktisk skete i den seneste
periode af samme længde. Specen siger selv, at faldet i renten ikke kan gentages, og at metoden
ikke må love, at historien gentager sig.

**Mulige løsninger**:
1. **Krympning mod 0 % realt i stedet for mod landsgennemsnittet**, og lav/høj = forventet ∓ en
   spredning fra de årlige reale ændringer (som et konfidensinterval, ikke percentiler af
   overlappende vinduer). Ærligere, men et nyt modelvalg.
2. **Kun nyere vinduer** (fx 2000–2025 eller seneste 20 år) som grundlag. Enkelt, men ét vindue
   giver ingen spredning.
3. **Specens metode uændret** med en tydelig advarsel. Lettest, men det lave forløb er for
   optimistisk.

Forslag: 1. Forventet = ½ · (områdets reale vækst i det valgte vindue) + ½ · 0 % (krympning mod
inflationen, som er standardvalget). Lav og høj = forventet ∓ 1,28 · σ / √n, hvor σ er
standardafvigelsen af områdets årlige reale ændringer og n er antal år til salg eller planens
slutning (mindst 10). Det svarer til 10. og 90. percentil for et gennemsnit over n år, hvis årene
var uafhængige. Uafhængighed er en forenkling, fordi boligpriser har lange op- og nedture. Den
markeres.

Prøveberegning af forslag 1 (enfamiliehuse, realt pr. år, lav / forventet / høj):

| Område | Vindue | σ årlig | 10 år frem | 20 år frem |
|---|---|---|---|---|
| Hele landet | 1992–2025 | 6,7 % | −1,39 / 1,32 / 4,03 % | −0,59 / 1,32 / 3,24 % |
| Hele landet | seneste 20 år | 6,7 % | −2,31 / 0,39 / 3,10 % | −1,52 / 0,39 / 2,31 % |
| Byen København | 1992–2025 | 8,9 % | −1,14 / 2,44 / 6,03 % | −0,09 / 2,44 / 4,98 % |
| Vestjylland | seneste 20 år | 4,6 % | −1,93 / −0,06 / 1,81 % | −1,39 / −0,06 / 1,26 % |

Spændet bliver bredere, og det lave forløb kan være et realt fald, hvilket svarer til det, der
faktisk er sket i perioder (fx 2007–2012).

## R206 Små områder

Hvis landsdelen ikke har data for typen i hele det valgte vindue, bruges regionen; mangler den
også, hele landet. (Ændret under T203 fra "under 20 hele år": Bornholm har netop 20 hele år, 2006–2025,
men dækker ikke standardvinduet fra 1992.) Det vises ("Vi bruger tallene for Region Hovedstaden, fordi der er for få
handler med sommerhuse i Byen København"), og advarslen om stor usikkerhed (User Story 3, scenarie
3) gives.
