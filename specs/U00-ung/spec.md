# Product Specification: PensionsAnalytiker Ung – din pensionsfremtid foldet ud (20–30 år)

**Feature Branch**: `U00-ung` (delprodukt; features nummereres U01, U02 …)

**Created**: 2026-12-05

**Status**: Draft – produktspec, afklaret 2026-12-06. Hver U-feature får sin egen spec via `/speckit-specify`.

**Input**: "En pensionssimulator for de yngre, 20–30 år – hvor det ikke rigtig giver mening at arbejde
med PensionsInfo, men mere med muligheder, opsparingstyper, fag og lønforventninger. Folde
pensionsfremtiden begavet ud for det unge segment og hjælpe dem til at vælge og placere
opsparinger."

**Grundlag (genbrug)**:
- Beregningskernen og regelregistret: skat, folkepension og modregning, opsparingstyper, PAL-skat
- 035 Branchestandard: Rådets forudsætninger, tre niveauer (lavt/forventet/højt afkast)
- 021 Næste krone, 013/013b Frie midler og aktiesparekonto, 014 Bolig, 020 Forklaring på tre
  niveauer, Spørg om pension (generisk chat), 024 Gem lokalt
- Forfatningen gælder uændret, også Princip VII og XI: intet forlader browseren

## Hvorfor et nyt perspektiv

For en 25-årig er PensionsInfo næsten tom, og udbetalingsplanen ligger 45 år ude. Det, der kan
ændres, er **beslutningerne nu**: uddannelse og fag, første job og pensionsprocent, hvor den næste
krone skal hen, risikoprofil og omkostninger, bolig og fleksibilitet. Hovedappen svarer på "hvordan
udbetaler jeg bedst?". Ung svarer på **"hvad gør jeg nu, og hvad betyder det om 45 år?"**

## Principper for delproduktet

1. **Valg frem for prognose**: hovedtallet er en *forskel* mellem valg ("+2.300 kr./md. som
   pensionist"), ikke en præcis pension om 45 år.
2. **Dagens kroner og usikkerhed altid**: alle fremtidstal i dagens kroner og med lavt/forventet/højt.
3. **Rigtige regler**: modregning i folkepensionen, loft og skat bruges, som de er. Det er her,
   mange unge tager fejl ("privat pension betaler sig altid").
4. **Fleksibilitet har værdi**: bundne penge (pension) og frie penge (ASK, frie midler, bolig) vises
   side om side med, hvornår de kan bruges.
5. **Ingen produkt- eller selskabsanbefalinger**: information, ikke rådgivning (Princip V).
6. **Mobil først**, kort og konkret, ingen CPR, ingen konto (Princip X).

## Delfeatures

| Id | Navn | Kerne | Prioritet |
|---|---|---|---|
| **U01** | Din fremtid på 2 minutter | Alder, uddannelse/fag, forventet løn → lønkurve, pensionsbidrag, pension i dagens kroner med folkepension | P1 |
| **U02** | Hvor skal den næste krone hen? | Prioriteringstrappe og sammenligning af opsparingstyper for næste 1.000 kr./md. | P1 |
| **U03** | Sammenlign fag og veje | 2–3 uddannelser/fag/karriereveje side om side (løn over livet, pension, tid i uddannelse, SU-lån) | P2 |
| **U04** | Livsbegivenheder på tidslinjen | Uddannelse, første job, jobskifte, barsel, ledighed, deltid, selvstændig, boligkøb | P2 |
| **U05** | Risiko og omkostninger | Risikoprofil og livscyklus, ÅOK over 40 år, hvad 0,5 procentpoint betyder | P2 |
| **U06** | Hvornår kan jeg gå på pension? | Folkepensionsalder for din årgang i scenarier; tidligste udbetaling; hvad det kræver at stoppe tidligere | P3 |
| **U08** | Rente-på-rente | Synliggør og kvantificér værdien af at spare op tidligt: indbetalt mod afkast, tid som den største faktor | P1 |
| U07 | Bro til hovedappen | Eksport af profil til PensionsAnalytikeren, når PensionsInfo giver mening (ca. 40+) | P3 |

## Rente-på-rente (U08)

Det stærkeste budskab til en 25-årig er, at **tiden** gør det meste af arbejdet. Eksempel med
500 kr./md. fra 25 til 65 år (40 år), i dagens kroner, med et realt afkast efter PAL-skat og
omkostninger (antagelse, fx 3 %, afledt af Rådets forudsætninger):

| Realt afkast efter skat og omkostninger | Værdi ved 65 år | Heraf indbetalt | Heraf afkast | Afkastets andel |
|---|---|---|---|---|
| 2 % | ca. 366.000 kr. | 240.000 kr. | ca. 126.000 kr. | 34 % |
| **3 %** | **ca. 459.000 kr.** | 240.000 kr. | **ca. 219.000 kr.** | **48 %** |
| 4 % | ca. 581.000 kr. | 240.000 kr. | ca. 341.000 kr. | 59 % |
| 5 % | ca. 741.000 kr. | 240.000 kr. | ca. 501.000 kr. | 68 % |

Fire vinkler, der gør det konkret (3 %):

- **Start tidligt**: start ved 25 giver ca. 459.000 kr.; start ved 35 giver ca. 289.000 kr. Ti års
  udskydelse koster ca. 170.000 kr., selv om der kun er sparet 60.000 kr. mindre op.
- **De første ti år**: 500 kr./md. fra 25 til 35 år og derefter intet giver ca. 169.000 kr. ved 65,
  knap 60 % af, hvad 30 års opsparing fra 35 til 65 giver (289.000 kr.), for en tredjedel af
  indbetalingerne.
- **Den første krone**: 1 kr. sparet ved 25 er ca. 3,30 kr. værd ved 65; sparet ved 55 kun ca.
  1,30 kr. Pengene fordobles ca. hvert 23. år.
- **Omkostninger**: 0,5 procentpoint højere omkostninger (2,5 % i stedet for 3 %) koster ca.
  50.000 kr. over 40 år.

### "Hvad bliver X kr. om måneden til?" – med tidshorisont efter alder

Den primære interaktion er én sætning, borgeren udfylder: **"Hvis jeg sparer [500] kr. om måneden
i [til pension] …"**. Horisonten foreslås ud fra alderen og årgangens folkepensionsalder:

| Forslag | Horisont | Bruges til |
|---|---|---|
| Til pension | Til folkepensionsalderen for årgangen | Standard |
| Til tidligste udbetaling | 3 år før folkepensionsalderen (ordninger oprettet efter 2017) | Hvis man vil kunne stoppe tidligere |
| Til jeg er 40 / 50 | Valgfri alder | Mellemlange mål |
| Om 5 eller 10 år | Fast antal år | Bolig, buffer, større køb (ikke pension) |

Eksempel, 500 kr./md., 3 % realt afkast, gældende indeksering (folkepensionsalder pr. årgang fra
BM's tabel; afklares mod registret):

| Alder i dag | Forventet folkepensionsalder (årgang) | År | Indbetalt | Værdi ved folkepension | Værdi ved tidligste udbetaling |
|---|---|---|---|---|---|
| 20 | 75 | 55 | 330.000 kr. | ca. 828.000 kr. | ca. 740.000 kr. (72 år) |
| 25 | 74½ | 49½ | 297.000 kr. | ca. 673.000 kr. | ca. 599.000 kr. (71½ år) |
| 30 | 73½ | 43½ | 261.000 kr. | ca. 531.000 kr. | ca. 468.000 kr. (70½ år) |

Lynoversigt (3 % realt, dagens kroner), vist som tabel og som tekstalternativ:

| Pr. måned | 5 år | 10 år | 20 år | 30 år | 40 år | 50 år |
|---|---|---|---|---|---|---|
| 250 kr. | 16.000 | 35.000 | 82.000 | 145.000 | 229.000 | 343.000 |
| 500 kr. | 32.000 | 70.000 | 163.000 | 289.000 | 459.000 | 686.000 |
| 1.000 kr. | 65.000 | 139.000 | 327.000 | 579.000 | 917.000 | 1.372.000 |
| 2.000 kr. | 129.000 | 279.000 | 654.000 | 1.157.000 | 1.834.000 | 2.744.000 |

### Aktier, obligationer eller banken?

Samme 500 kr./md. placeret i tre aktivklasser og en 50/50-blanding. Forventet afkast fra Rådet for
Afkastforventninger (1. halvår 2027, år 1–5; registret opdateres halvårligt), minus 2 % inflation.
Banken med 1 % rente. Realt, i dagens kroner, før skat og omkostninger:

| Placering | Forventet nominelt | Realt | Udsving (std.afv.) | 5 år | 10 år | 20 år | 40 år |
|---|---|---|---|---|---|---|---|
| Bankkonto | 1,0 % (antagelse) | −1,0 % | 0 % | 29.000 | 57.000 | 109.000 | 198.000 |
| Stats- og realkreditobligationer | 3,4 % | 1,4 % | 4,3 % | 31.000 | 64.000 | 138.000 | 321.000 |
| 50/50 aktier og obligationer | 5,0 % | 3,0 % | – | 32.000 | 70.000 | 163.000 | 459.000 |
| Globale aktier | 6,6 % | 4,6 % | 16,5 % | 34.000 | 76.000 | 194.000 | 672.000 |

Indbetalt: 30.000 / 60.000 / 120.000 / 240.000 kr.

Budskaberne, vist i kroner:
- **Banken taber til inflationen**: med 1 % rente og 2 % inflation er 1 kr. i banken kun ca. 0,67 kr.
  værd om 40 år. Efter skat på renterne endnu mindre.
- **Horisonten afgør**: over 5 år er forskellen lille (ca. 5.000 kr.), men udsvingene i aktier store,
  så banken eller obligationer passer til buffer og boligudbetaling. Over 40 år er aktier ca.
  3,4 gange banken.
- **Risiko er prisen**: et typisk dårligt år for aktier (ca. −2 standardafvigelser) vises som
  kronebeløb på borgerens egen opsparing ved siden af det forventede afkast.
- **Livscyklus**: pensionsselskabernes profiler starter med mange aktier og flytter mod
  obligationer før pension; vises som valg i U05.

### Mere aggressive forventninger: historiske indeks som scenarie

Borgeren kan skifte fra Rådets forudsætninger til **historiske scenarier**. De er tydeligt mærket
"Sådan gik det – ikke en forventning" og er aldrig standard.

Indeksene er grupperet efter, hvor realistiske de er som forventning for en bred, langsigtet
opsparing. Historiske afkast regnes som realt årligt afkast (nominelt minus inflation), før skat
og omkostninger, over **lange perioder med kriser** som standard (fx fra 2000). Korte vinduer
(10 og 20 år) kan vælges og vises altid ved siden af det lange.

| Gruppe | Scenarie | Kilde og periode | Realt p.a. | 500 kr./md. i 40 år |
|---|---|---|---|---|
| **Standard** | Rådet, blandet pensionsportefølje | Rådet for Afkastforventninger | ca. 3 % (antagelse) | ca. 459.000 kr. |
| **Realistisk, 100 % aktier** | Globale aktier, udviklede markeder | MSCI World, 2000–2026 (ca. 7,5 % nominelt i USD) | ca. 5 % | ca. 741.000 kr. |
| **Realistisk, 100 % aktier** | Globale aktier inkl. vækstmarkeder | MSCI ACWI (hentes ved build) | – | – |
| **Optimistisk** | Globale aktier, seneste 10 år | MSCI World, 2016–2026 (ca. 13 % nominelt) | ca. 10,5 % | ca. 3.187.000 kr. |
| **Optimistisk, ét land** | Store amerikanske selskaber | S&P 500, 2008–2025 (ca. 11 % nominelt) | ca. 8,5 % | ca. 1.842.000 kr. |
| **Koncentreret** | Amerikansk teknologi inkl. it-boblen | Nasdaq-100, 1999–2026 | ca. 7,9 % | ca. 1.568.000 kr. |
| **Koncentreret** | Amerikansk teknologi, seneste 20 år | Nasdaq-100, 2006–2026 | ca. 13,54 % | ca. 7.505.000 kr. |
| **Dansk** | Danske aktier | OMX C25 (hentes ved build) | – | – |

#### Indeksmatrix: samme indeks, forskellige perioder

Nominelt årligt afkast inkl. udbytte, før skat og omkostninger. Viser hvor meget perioden betyder.
Kilder: NPinvestor (DKK, til 30.9.2026), Nasdaq/ChartRow (Nasdaq-100, USD), MSCI-baseret opgørelse
(MSCI World fra 2000, USD). Registret skal bygges fra primærdata (Nasdaq, MSCI) ved build.

| Indeks | 5 år | 10 år | 20 år | Lang periode |
|---|---|---|---|---|
| MSCI World (DKK, ETF) | 12,5 % | 12,9 % | – | 7,5 % fra 2000 (USD) |
| S&P 500 (DKK) | 14,4 % | 15,3 % | 11,9 % | 10,8 % over 30 år |
| Nasdaq-100 (USD) | – | – | 16,4 % | 10,7 % fra 1999 |
| C25 GI (DKK) | 1,6 % | 8,2 % | – | – (C20 kursindeks 6,8 % over 20 år, uden udbytte) |

500 kr./md. i 40 år, hvis fremtiden gentog perioden (realt, minus ca. 2 % inflation):

| Indeks og periode | Realt | Værdi efter 40 år |
|---|---|---|
| C25 GI, seneste 5 år | ca. −0,4 % | ca. 222.000 kr. (under indbetalt) |
| MSCI World, fra 2000 | ca. 5,0 % | ca. 741.000 kr. |
| C25 GI, seneste 10 år | ca. 6,2 % | ca. 1.004.000 kr. |
| Nasdaq-100, fra 1999 | ca. 7,9 % | ca. 1.568.000 kr. |
| S&P 500, seneste 30 år (DKK) | ca. 8,8 % | ca. 1.998.000 kr. |
| MSCI World, seneste 10 år (DKK) | ca. 10,9 % | ca. 3.563.000 kr. |
| Nasdaq-100, seneste 20 år | ca. 13,54 % | ca. 7.505.000 kr. |

Budskab: **C25** viser koncentrationsrisikoen tydeligst: få store selskaber (medicinal, grøn energi,
shipping) gav 8,2 % om året over 10 år, men kun 1,6 % over de seneste 5. Samme opsparing kan ende
under det indbetalte eller over en million alt efter perioden.

Inflation for USD-indeks: amerikansk forbrugerprisindeks (ca. 2,5 % p.a. siden 2000), indtil
registret har en dansk omregning. Valutakursen DKK/USD indgår ikke i første version (forenkling,
vist).

Altid vist sammen med scenariet:
- **Udvælgelse**: det højeste tal kommer af at vælge den bedst præsterende periode og det bedst
  præsterende indeks bagefter. Samme indeks fra 1999 giver godt halvdelen af det reale afkast.
- **Fald undervejs**: største årlige fald og største fald fra top til bund (fx 2008), som kronebeløb
  på borgerens egen opsparing: "Et fald på 42 % året før pension ville tage X kr."
- **Koncentration og valuta**: få selskaber, én sektor, ét land; kursen på USD.
- **Skat og omkostninger**: PAL-skat (pension), lagerbeskatning (aktiesparekonto) eller
  aktieindkomstskat (frie midler) og ÅOK trækkes fra i "efter skat"-visningen.

Omregnet til udbetaling (fx ca. 2.500 kr./md. før skat i 20 år) bruger kernen og vises efter skat
og modregning. Tabellens tal genberegnes af kernen fra registret; ovenstående er illustration.

## Lovgrundlag, data og antagelser (Princip III)

| Element | Kilde | Status |
|---|---|---|
| Folkepensionsalder: 70 år for personer født efter 31.12.1970; levetidsindeksering for senere årgange | Lov om social pension (L 149, 2024-25) | sekundær |
| Forventet folkepensionsalder for årgang 1987–2005: ca. 72½–75 år med nuværende indeksering (**standard i Ung**, mærket "forventet"); ca. 2 år lavere med Pensionskommissionens forslag (scenarie) | [BM faktaark 1a](https://bm.dk/media/20706/1a-faktaark-om-lempeligere-indeksering-tabel-med-nye-aldersgraenser-fordelt-paa-aargange.pdf) | sekundær – fremskrivning, ikke lov; status for forslaget afklares |
| Tidligste udbetaling fra arbejdsmarkeds- og private pensioner oprettet efter 2017: 3 år før folkepensionsalderen | [BM faktaark 1](https://bm.dk/media/20705/1-faktaark-om-lempeligere-indeksering.pdf); PBL | sekundær |
| Løn efter uddannelse (LONS11), arbejdsfunktion (LONS20) og alder (LONS50), sektor og køn | Danmarks Statistik, [lønstrukturstatistikken](https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/loenstruktur/tilgaengelighed) | data (årlig, hentes ved build) |
| Pensionsbidrag (arbejdsgiver + egen) pr. overenskomstområde | Overenskomster og pensionskasser (fx HK, 3F, akademikere, offentlige) | sekundær – registerposter pr. område med kilde |
| Ratepension: fradrag og loft; aldersopsparing: loft (forhøjet, når der er mindre end 7 år til folkepensionsalderen) | PBL; registret | verificeret (findes) |
| Aktiesparekonto: loft og lagerbeskatning | Lov om aktiesparekonti; registret (013b) | findes |
| SU, SU-lån og rente under og efter uddannelse | SU-loven; SU-bekendtgørelsen | uverificeret |
| Afkast, risiko og inflation | Rådet for Afkastforventninger (035) | findes |
| Real lønvækst frem i tiden | Finansministeriets langsigtede fremskrivning | antagelse, vist |

Ingen persondata indgår i data. Lønstatistik er aggregeret og offentlig.

## Clarifications

### Session 2026-12-05

Fem spørgsmål blev stillet med forslag; besvaret 2026-12-06 (alle efter forslaget):

- Q: Hvor kommer lønkurven fra? → A: Startløn og løn over alder fra Danmarks Statistik, LONS11 ×
  LONS50 (uddannelsesgruppe × aldersprofil), fremskrevet med real lønvækst. Borgeren kan overskrive
  startløn og forventet løn ved 40 år. Ingen kønsopdelte kurver som standard; forskellen kan vises
  som oplysning.
- Q: Hvor fin er listen over fag? → A: 30–50 fag og uddannelser, der dækker de største grupper, hver
  med DISCO-kode (løn fra LONS20) og overenskomstområde (pensionsprocent). "Andet" bruger
  uddannelsesniveau (LONS11) og en gennemsnitlig pensionsprocent.
- Q: Hvilken folkepensionsalder er standard for unge årgange? → A: Fremskrivningen med gældende
  levetidsindeksering, mærket "forventet" med kilde og dato. Den vedtagne alder (70 år, LSP § 1 a)
  og Pensionskommissionens forslag vises som scenarier. Tidligste udbetaling følger den valgte
  alder (3 år før).
- Q: Hvordan ligger Ung i forhold til hovedappen? → A: Egen indgangsside `/ung/` på samme statiske
  site, med samme kerne, register, forklaringskatalog og komponenter. Ingen ny kerne. Fra 35 år
  henvises til hovedappen (U07).
- Q: Skal U02 have opsparing til første bolig som mål? → A: Ja, som "kort mål" med beløb og år.
  Pengene foreslås i frie midler eller aktiesparekonto, aldrig bundet i pension, og står på
  trappen før den langsigtede opsparing (trin 4).

### Session 2026-12-06

- Q: Må de historiske scenarier bygge på MSCI- og Nasdaq-data, evt. som "lignende" indeks med et
  lidt lavere afkast? → A: Nej. Et justeret tal er stadig afledt af de beskyttede data, og et
  bevidst forkert tal bryder Princip III. De historiske scenarier bygges i stedet af **frie, åbne
  datasæt** og navngives efter **kategori**, ikke indeks eller produkt (Princip V):

  | Scenarie (kategori) | Kilde | Erstatter |
  |---|---|---|
  | Globale aktier, udviklede markeder | Kenneth French Data Library (Dartmouth), "Developed Markets", fra 1990 | MSCI World |
  | Store amerikanske selskaber | Robert Shillers data (Yale), afkast inkl. udbytte og amerikansk forbrugerprisindeks, fra 1871 | S&P 500 |
  | Amerikanske teknologiaktier | Kenneth French Data Library, branchesporteføljer ("Business Equipment"/"Hi-Tec"), fra 1926 | Nasdaq-100 |
  | Danske aktier | Jordà-Schularick-Taylor Macrohistory Database | OMX C25 |

  Datasættene hentes ved build og lægges i registret med kilde, version og dato (Princip VII).
  Licensvilkårene for hvert datasæt tjekkes i U08-planen, før noget kommer i registret.
  Offentliggjorte enkelttal for et navngivet indeks (fx "MSCI World gav ca. 7,5 % om året fra
  2000") må stå som citat med kilde i en forklaringstekst, men ikke som dataserie i registret.
  Tabellerne under "Mere aggressive forventninger" er illustration; de endelige tal regnes af
  kernen fra de frie datasæt og vil afvige. Realt afkast regnes som (1 + nominelt) / (1 + inflation)
  − 1 med inflationen i datasættets valuta (gennemgangens punkt 4).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Din fremtid på 2 minutter (Priority: P1, U01)

Fire spørgsmål: alder, hvad du læser eller arbejder med (søg i fag), forventet startløn (forudfyldt
fra statistik) og om du har en arbejdsgiverpension (procent forudfyldt fra overenskomst). Svaret:

- **Din pension i dagens kroner om måneden efter skat**, med folkepension, lavt/forventet/højt.
- **Folkepensionsalder for din årgang** og tidligste udbetaling.
- **Én ting, der flytter mest**: fx "Hvis du sparer 1.000 kr./md. ekstra op fra nu, får du ca.
  X kr./md. mere som pensionist".

**Acceptance Scenarios**:

1. **Given** en 25-årig sygeplejerske, **Then** bruges lønkurven for faget, pensionsprocenten fra
   overenskomsten og folkepensionsalderen for årgangen, og alle tre vises med kilde.
2. **Given** lav forventet indkomst, **Then** viser forklaringen, at noget af den private pension
   modregnes i pensionstillægget.
3. **Then** er alle tal i dagens kroner og efter skat, og usikkerheden vises.

---

### User Story 2 - Hvor skal den næste krone hen? (Priority: P1, U02)

Borgeren angiver et beløb pr. måned og eventuelle kortsigtede mål (buffer, udbetaling til bolig,
rejse). Svaret er en **prioriteringstrappe** og en sammenligning:

1. Buffer (fx 3 måneders udgifter, antagelse)
2. Dyr gæld afvikles først (forbrugslån; SU-lån vises med sin rente)
3. Fuldt udnyttet arbejdsgiverbidrag, hvis egen indbetaling udløser mere fra arbejdsgiveren
4. Kortsigtede mål: udbetaling til første bolig med beløb og år, i frie midler eller
   aktiesparekonto, aldrig i pension
5. Langsigtet: aktiesparekonto, aldersopsparing, ratepension, frie midler – sammenlignet efter skat,
   modregning, bindingstid og fleksibilitet

**Acceptance Scenarios**:

1. **Given** 1.000 kr./md., **Then** vises for hver opsparingstype: værdi ved pension efter skat og
   modregning, hvornår pengene kan bruges, og skattefordel nu.
2. **Given** lav forventet livsindkomst, **Then** rangeres ratepension lavere på grund af
   modregning, og forklaringen siger hvorfor.
3. **Given** et boligmål om 5 år, **Then** foreslås det ikke bundet i pension.
4. **Then** står "information, ikke rådgivning". Ingen selskaber eller produkter nævnes.

---

### User Story 3 - Sammenlign fag og veje (Priority: P2, U03)

Vælg 2–3 veje (fx "pædagog", "datalog", "elektriker → selvstændig"). Side om side: år i
uddannelse og SU-lån, løn over livet, pensionsbidrag, pension i dagens kroner, folkepensionsalder.

**Acceptance Scenarios**:

1. **Given** to fag, **Then** vises løn og pension på samme grafakse med tekstalternativ.
2. **Given** en selvstændig vej, **Then** er arbejdsgiverbidraget 0, og forklaringen nævner, at
   egen opsparing er nødvendig.

---

### User Story 4 - Livsbegivenheder (Priority: P2, U04)

Tidslinjen (samme komponent som hovedappen) har begivenheder, der kan trækkes: uddannelse,
første job, jobskifte (ny pensionsprocent), barsel, ledighed, deltid, selvstændig, boligkøb.

**Acceptance Scenarios**:

1. **Given** et års barsel, **Then** vises effekten på pensionen i kr./md. og hvordan den kan
   indhentes.
2. **Given** boligkøb, **Then** bruges frie midler/ASK til udbetalingen, og pensionsopsparingen
   røres ikke.

---

### User Story 5 - Risiko og omkostninger (Priority: P2, U05)

Vælg lav/mellem/høj risiko med livscyklus. Se effekten af ÅOK over 40 år: "0,5 procentpoint i
omkostninger svarer til X kr./md. som pensionist."

---

### User Story 6 - Hvornår kan jeg gå på pension? (Priority: P3, U06)

Folkepensionsalder for årgangen i begge scenarier, tidligste udbetaling fra egne ordninger, og
hvor meget der skal spares op for at stoppe 3 eller 5 år før.

---

### User Story 7 - Se rente-på-rente virke (Priority: P1, U08)

En graf over tid med to lag: **det du har sparet op** og **det afkastet har skabt**. Borgeren kan
trække i månedligt beløb (fx 100–5.000 kr.), startalder og afkastniveau (lavt/forventet/højt) og
se kronebeløbene ændre sig med det samme. Under grafen står tre korte sætninger i kroner:
afkastets andel, hvad ti års udskydelse koster, og hvad en krone sparet i dag er værd ved pension.

**Acceptance Scenarios**:

1. **Given** 500 kr./md. i 40 år med 3 % realt afkast, **Then** vises ca. 459.000 kr., heraf
   240.000 kr. indbetalt og ca. 219.000 kr. afkast, i dagens kroner.
2. **Given** startalder flyttet fra 25 til 35, **Then** vises forskellen i kroner og i kr./md. som
   pensionist.
3. **Given** "efter skat", **Then** omregnes slutværdien til udbetaling efter skat og modregning via
   kernen, og forskellen mellem før og efter skat forklares.
4. **Then** står afkastforudsætningen og kilden ved grafen, og det fremgår, at afkast ikke er
   garanteret; lavt og højt forløb kan vælges.
5. **Given** skærmlæser, **Then** findes en tabel som tekstalternativ (år, indbetalt, afkast,
   samlet).

### Edge Cases

- **Under uddannelse uden løn**: start på pension først ved første job; SU-lån vises som gæld.
- **Ukendt fag**: brug uddannelsesniveau (LONS11) og gennemsnitlig pensionsprocent.
- **Meget høj løn**: topskat ved indbetaling og udbetaling; ratepensionens fradragsloft.
- **Udlandsophold**: uden for scope; kort note om folkepension og optjening (bopælsår).
- **Brugerens alder over 35**: venlig henvisning til hovedappen (U07).

## Requirements *(mandatory)*

- **FR-001**: Ung MUST ligge som egen indgangsside `/ung/` på samme statiske site og bruge samme
  kerne, register og forklaringskatalog som hovedappen. Nye regler
  og satser lægges i registret, ikke i Ung-koden (Princip II og VI).
- **FR-002**: Kernen MUST kunne beregne opsparingsfasen år for år fra alder 18–30 til
  pensionsalder med lønkurve, pensionsbidrag, skat og afkast pr. opsparingstype, og derefter
  udbetaling med folkepension og modregning (eksisterende logik).
- **FR-003**: Lønkurver og pensionsprocenter MUST komme fra registret med kilde, år og status.
  Statistikdata hentes ved build (Princip VII og XI). Lønkurven er LONS11 × LONS50 med real
  lønvækst; borgeren kan overskrive startløn og løn ved 40 år. Fagkataloget har 30–50 fag med
  DISCO-kode og overenskomstområde plus "andet" (Clarifications).
- **FR-004**: Alle fremtidstal MUST være i dagens kroner, efter skat, og vises med lavt/forventet/
  højt efter branchestandarden (035).
- **FR-005**: Hovedtallet i U02, U03 og U05 MUST være en forskel mellem valg i kr./md. som
  pensionist og i formue ved et valgt år.
- **FR-006**: Opsparingstyper MUST sammenlignes på: værdi efter skat og modregning, bindingstid
  (tidligste udbetaling), skattefordel nu, fleksibilitet og loft.
- **FR-007**: Folkepensionsalder MUST vises som scenarier med kilde; tidligste udbetaling følger.
  Standard er fremskrivningen med gældende indeksering, mærket "forventet". Den vedtagne alder og
  kommissionens forslag er scenarier (Clarifications).
- **FR-008**: Ingen produkt- eller selskabsnavne; forbeholdet "information, ikke rådgivning" ved
  alle sammenligninger (Princip V).
- **FR-009**: Forklaringer på tre niveauer for alle nye begreber (020). Chatten "Spørg om pension"
  kan bruges med generisk indhold.
- **FR-010**: Princip X: mobil først, højst 4 spørgsmål før første svar, axe 0 fejl, ingen vandret
  scroll ved 360 px, klarsprog (LIX under 35 på niveau 1).
- **FR-012**: U08 MUST vise opsparing opdelt i indbetalt og afkast år for år, i dagens kroner, med
  afkast efter PAL-skat og omkostninger fra registret (035). Beløb, startalder og afkastniveau kan
  ændres direkte, og der regnes forfra på under 100 ms.
- **FR-013**: U08 MUST beregne de faste sammenligninger (start nu vs. om 10 år, kun de første 10 år,
  værdien af 1 kr. i dag ved pension, 0,5 procentpoint i omkostninger) med kernen og vise dem som
  kronebeløb, ikke procenter.
- **FR-014**: U08 MUST tilbyde horisonterne i tabellen "Hvad bliver X kr. om måneden til?".
  Standard er "til pension" for årgangen. Folkepensionsalder og tidligste udbetaling MUST komme fra
  registret pr. fødselsår og scenarie (FR-007).
- **FR-015**: Ved horisonter under 10 år MUST forklaringen nævne, at kort horisont normalt betyder
  lavere risiko og afkast, og at pension binder pengene til tidligste udbetaling.
- **FR-019**: U08 MUST kunne vise samme opsparing i bankkonto, obligationer, globale aktier og
  blandinger side om side, med forventet afkast og standardafvigelse fra Rådet i registret (dato
  vist), bankrente som antagelse borgeren kan ændre, og udsving som kronebeløb.
- **FR-016**: Historiske scenarier MUST bygge på frie, åbne datasæt og navngives efter kategori,
  ikke indeks eller produkt (Clarifications 2026-12-06). De MUST hentes fra registret med datasæt, gruppe (realistisk,
  optimistisk, koncentreret, dansk), periode, nominelt og realt årligt afkast, største årlige fald,
  største fald fra top til bund, kilde og dato. Standardperioden for et historisk scenarie MUST være
  den længste tilgængelige, der omfatter 2000–2002 og 2008. De MUST NOT være
  standardvalg og MUST mærkes "historisk – ikke en forventning".
- **FR-017**: Ved et historisk scenarie MUST vises: samme indeks over en længere periode (fx inkl.
  2000–2002), største fald som kronebeløb på borgerens opsparing, og en sekvensillustration
  ("samme gennemsnit, men krakket kommer lige før pension").
- **FR-018**: Ingen enkeltindeks MUST præsenteres som anbefaling. Teksten nævner spredning og
  risiko (Princip V).
- **FR-011**: Profilen kan gemmes lokalt (024) og eksporteres til hovedappen (U07). Ingen konto.

### Key Entities

- **Fag/vej**: navn, uddannelseslængde, DISCO/uddannelsesgruppe, overenskomstområde.
- **Lønkurve**: løn pr. alder i dagens kroner, kilde.
- **Opsparingstype**: type, skat ind/ud, loft, bindingstid, modregning.
- **Livsbegivenhed**: type, start, varighed, parametre.
- **Valg**: alternativ A/B med forskel i kr./md. og formue.

## Success Criteria *(mandatory)*

- **SC-001**: Hovedappens tests er uændret grønne (Ung ændrer ikke eksisterende adfærd).
- **SC-002**: Golden cases for 3 profiler (lav, mellem, høj livsindkomst) med kildehenvisning:
  opsparingsfase, folkepension, modregning og pension i dagens kroner.
- **SC-003**: U02-rangeringen ændrer sig korrekt ved modregning: ratepension rangeres lavere for
  lav livsindkomst end for høj (egenskabstest).
- **SC-004**: Lønkurver genberegnes fra et fastfrosset udtræk af LONS11/LONS50 (snapshot-test).
- **SC-005**: Første svar på under 2 minutter i brugertest (median) og under 1 s beregning i
  browseren på mobil.
- **SC-007**: Golden case for U08: 500 kr./md. i 40 år med 3 % realt afkast giver
  458.595 kr. (månedlig indbetaling sidst i måneden, månedlig rente (1,03)^(1/12) − 1), og 30 år giver
  289.357 kr.
- **SC-008**: Golden cases for horisont efter alder: 500 kr./md. fra 25 år til folkepensionsalder
  74½ (49½ år) giver 672.998 kr. ved 3 % realt; fra 30 år til 73½ giver 530.678 kr.
- **SC-009**: Golden case: 500 kr./md. i 40 år ved 13,54 % realt giver 7.504.870 kr.; ved 7,9 %
  giver 1.568.062 kr. Med et fald på 42 % af værdien efter sidste års afkast (0,58 × slutværdien) falder det første
  til 4.352.824 kr.
- **SC-010**: Brugertest: mindst 4 af 5 kan efter at have set Nasdaq-scenariet forklare, hvorfor
  det ikke er en forventning.
- **SC-006**: Brugertest med mindst 5 personer i alderen 20–30: mindst 4 kan forklare, hvorfor den
  næste krone blev placeret, som den blev.

## Uden for scope

- Produkt- og selskabssammenligning
- Gæld ud over SU-lån og forbrugslån (fx billån)
- Udlandsophold, udenlandsk pension
- Konkrete investeringsvalg (aktier, fonde)
- Kønsopdelte lønforventninger som standard

## Gennemgang 2026-12-06 (tal og kilder kontrolleret mod registret)

Regnet efter med månedlig indbetaling sidst i måneden og månedlig rente (1 + r)^(1/12) − 1.

**Stemmer**: SC-007 (458.595 og 289.357 kr.), SC-008 (672.998 og 530.678 kr.), SC-009 (7.504.870,
1.568.062 og 4.352.824 kr.), tabellen med 2–5 %, de fire vinkler, horisonttabellen, lynoversigten
og tabellen med bank, obligationer og aktier. Rådets 3,4 %/4,3 % og 6,6 %/16,5 % svarer til
`raadet.afkast.aar_1_5` og `raadet.standardafvigelse` i registret (1. halvår 2027).

**Rettet 2026-12-06** (punkt 1–3 og 5–7 er rettet i teksten ovenfor; punkt 4 er afgjort i
Clarifications 2026-12-06, og tabellerne regnes om fra de frie datasæt):
1. MSCI World fra 2000 med 5 % realt giver ca. **741.000** kr., ikke 747.000 (står to steder).
2. MSCI World 2016–2026 med 10,5 % giver ca. **3.187.000** kr., ikke 3.196.000.
3. Nasdaq-100, seneste 20 år: 7.505.000 kr. kræver **13,54 %** (som i SC-009). Med 13,5 % bliver
   det ca. 7.420.000 kr. Skriv 13,54 % i begge tabeller.
4. Realt afkast er regnet på to måder: nogle rækker trækker inflationen fra (12,9 − 2 = 10,9), mens
   Nasdaq-rækkerne svarer til (1 + nominelt) / (1 + inflation) − 1 med amerikansk inflation. Det
   giver to forskellige tal for samme scenarie: MSCI World, seneste 10 år, står som både 10,5 % og
   10,9 % realt. Forslag: én metode, (1 + n) / (1 + π) − 1, med dansk forbrugerprisindeks for
   DKK-indeks og amerikansk for USD-indeks, regnet ved build.
5. Aldersopsparing: det forhøjede loft gælder, når der er **mindre end 7 år** til
   folkepensionsalderen (registret `ordning.aldersopsparing.indbetalingsloft_forhoejet`, PBL § 16,
   stk. 1), ikke "de sidste 5 år".
6. SC-007 skal nævne, at indbetalingen sker sidst i måneden. Forudbetalt giver 459.726 kr.
7. SC-009: definér faldet som 42 % af værdien efter sidste års afkast (= 0,58 × slutværdien).

**Afklares**:
- Folkepensionsalder: registret (`fp.folkepensionsalder`) har kun den vedtagne alder, 70 år for født
  efter 31.12.1970. 72½–75 år er en fremskrivning af levetidsindekseringen, ikke lov. Den skal i
  registret som scenarie med status sekundær og vises som "forventet", også i horisonttabellen.
- ~~Licens for MSCI- og Nasdaq-data~~: besluttet 2026-12-06, se Clarifications.
