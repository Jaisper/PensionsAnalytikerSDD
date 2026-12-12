# Sådan fungerer PensionsAnalytikeren – metodebeskrivelse

**Formål**: En samlet redegørelse for, hvordan løsningen fungerer: fra en PensionsInfo-rapport lægges
ind, over beregningsmotoren, til tallene på skærmen. Dokumentet er skrevet til revision og anden
uafhængig gennemgang.

<!-- teknisk -->

**Gælder for**: `main` pr. 2026-11-24 (commit `9e54f6e`), satsår 2026. Afsnit 8 (bufferens afkast, 035c),
10.7 (scenarier, 043a) og 12.2 er ajourført 2026-12-12. Dokumentet beskriver koden, som den er. Ændres koden,
skal dokumentet følge med.

<!-- /teknisk -->

**Gælder for** satsår 2026 og 2027. Hvert år regnes med sine egne satser (afsnit 5.2).

**Satser og kilder** står ikke her. De ligger ét sted, i regelregistret, med kilde og status pr. sats
(afsnit 5). Borgeren og revisor kan se dem i løsningen under "Sådan regner PensionsAnalytikeren"
(nederst på siden)<!-- teknisk --> og i filerne [`src/pensionskerne/register/2026.toml`](../src/pensionskerne/register/2026.toml),
[`kommuner_2026.toml`](../src/pensionskerne/register/kommuner_2026.toml) og
[`forenklinger.toml`](../src/pensionskerne/register/forenklinger.toml)<!-- /teknisk -->.

<!-- teknisk -->

**Andre dokumenter**, som dette bygger på og henviser til:

| Dokument | Indhold |
|---|---|
| [`.specify/memory/constitution.md`](../.specify/memory/constitution.md) | Forfatningen: de principper, al kode skal følge (fx Princip I, III og XI nedenfor) |
| [`docs/domaene/beregningskerne.md`](domaene/beregningskerne.md) | Lovgrundlaget pr. regel, afvigelser fra den tidligere løsning (A1–A14) og noter pr. feature |
| [`docs/branchestandard-metode.md`](branchestandard-metode.md) | Prognosemetoden "som pensionsselskaberne" (F&P's henstilling) i detaljer |
| [`specs/NNN-*/spec.md`](../specs/) | Krav, afklaringer og beslutninger pr. feature (001–044 og Ung U00–U08) |

Henvisninger som `fremskrivning.py:223` peger på en fil og en linje i koden.

<!-- /teknisk -->

---

<!-- teknisk -->

## Indhold

1. [Overblik](#1-overblik)
2. [Data, privatliv og sikkerhed](#2-data-privatliv-og-sikkerhed)
3. [Indlæsning af PensionsInfo-rapporten](#3-indlæsning-af-pensionsinfo-rapporten)
4. [Borgerens input og oversættelsen til kernen](#4-borgerens-input-og-oversættelsen-til-kernen)
5. [Regelregistret og sporbarhed](#5-regelregistret-og-sporbarhed)
6. [Beregningsmotoren år for år](#6-beregningsmotoren-år-for-år)
7. [Par og husstand](#7-par-og-husstand)
8. [Prognose som pensionsselskaberne (branchestandard)](#8-prognose-som-pensionsselskaberne-branchestandard)
9. ["Find bedste plan" (optimering)](#9-find-bedste-plan-optimering)
10. [Øvrige beregninger](#10-øvrige-beregninger)
11. [Fra resultat til skærm](#11-fra-resultat-til-skærm)
12. [Kvalitetssikring](#12-kvalitetssikring)
13. [Forenklinger, begrænsninger og kendte afvigelser](#13-forenklinger-begrænsninger-og-kendte-afvigelser)

---

<!-- /teknisk -->

## 1. Overblik

PensionsAnalytikeren svarer på ét spørgsmål: *Hvad kan jeg regne med at få udbetalt om måneden efter
skat?* Den regner borgerens private pensioner, ATP, folkepension og tillæg, løn, opsparing uden for
pension og skat ud år for år efter gældende regler og viser et fast månedligt beløb i dagens kroner.

Løsningen er **information, ikke rådgivning**. Den bygger på borgerens oplysninger, gældende regler for
satsåret og antagelser om fremtiden (afkast, inflation, levetid), som ingen kender.

### Arkitektur

Der er ingen server, der regner eller gemmer noget. Hele løsningen kører i borgerens browser: siden viser
guiden og resultatet, og beregningsmotoren kører ved siden af, også i browseren (afsnit 2.2).

<!-- teknisk -->

Der er ingen server, der regner eller gemmer noget. Hele løsningen kører i borgerens browser:

```
 Browser (borgerens computer)
 ┌──────────────────────────────────────────────────────────────────────────────────┐
 │  Siden (index.html, app.js)            Worker (Pyodide = Python i WebAssembly)   │
 │  ─────────────────────────             ──────────────────────────────────────    │
 │  guide, resultat, grafer   ── kald ──▶  pensionsoverblik/app.py   (indgangspunkt) │
 │  (omformaterer kun tal)    ◀── svar ──    ├─ pdfimport/   PDF → guidedata        │
 │                                           ├─ oversaet.py  guidedata → kernens     │
 │                                           │               datamodel + validering  │
 │                                           ├─ pensionskerne/  BEREGNINGEN          │
 │                                           │    fremskrivning, regler, register,   │
 │                                           │    jaevn, husstand, prognose,         │
 │                                           │    optimering, forsikring             │
 │                                           └─ visning.py   resultat → visning      │
 └──────────────────────────────────────────────────────────────────────────────────┘
        ▲ henter kun sidens egne, statiske filer (GitHub Pages). Sender intet.
```

<!-- /teknisk -->

- **Beregningskernen**<!-- teknisk --> (`src/pensionskerne/`)<!-- /teknisk --> er ren Python uden netværk, filer eller tilfældighed. Den
  giver en fuld fremskrivning år for år<!-- teknisk --> (`beregn(profil, antagelser, satsaar, beregningsdato)`)<!-- /teknisk -->.
- **Regelmodulerne**<!-- teknisk --> (`src/pensionskerne/regler/`)<!-- /teknisk --> har ét modul pr. lovområde (skat, folkepension,
  ydelser, ordninger, løn, aktier, opsat pension, udbetalingsalder). De indeholder ingen tal. Alle
  satser hentes fra registret (afsnit 5).
- **Brugerfladen**<!-- teknisk --> (`src/pensionsoverblik/`)<!-- /teknisk --> indlæser rapporten, samler borgerens svar, kalder kernen og
  omformaterer resultatet. Den beregner ikke selv skat, ydelser eller satser (Princip X<!-- teknisk -->, FR-001 i 002<!-- /teknisk -->).

### Principper, der styrer metoden

Forfatningen<!-- teknisk --> ([`constitution.md`](../.specify/memory/constitution.md))<!-- /teknisk --> har forrang for al kode. De
vigtigste for denne redegørelse:

| Princip | Betydning i praksis |
|---|---|
| I. Deterministisk beregning | Samme input giver altid samme tal. Ingen AI beregner eller præsenterer tal |
| II. Regelregister | Alle satser står ét sted med kilde og status. Ingen tal i regelmodulerne (testet) |
| III. Lovgivningen er facit | En regel eller sats kræver en kilde. Afvigelser fra loven er eksplicitte forenklinger |
| IV. Test først | Hver regel har test med facit-tal (golden cases) |
| V. Sporbarhed | Hvert tal kan føres tilbage til de satser og antagelser, der blev brugt |
| XI. Ingen persondata til AI (NON-NEGOTIABLE) | Ingen AI-klienter, -afhængigheder eller -endpoints i koden (testet) |

---

## 2. Data, privatliv og sikkerhed

Kort fortalt: **Al behandling sker i borgerens egen browser. Der er ingen server, der modtager, regner på
eller gemmer borgerens data, og løsningen sender intet ud.** Afsnittet redegør for, hvorfor det holder,
hvordan det er kontrolleret, og hvor grænserne går.

### 2.1 Hvilke persondata indgår

| Data | Kilde | Bruges til | Hvor længe |
|---|---|---|---|
| PensionsInfo-rapporten (PDF) med navn, CPR, aftalenumre, saldi, forsikringer | Borgeren vælger filen | Kun aflæsning (afsnit 3) | I hukommelsen, mens aflæsningen kører. Rapporten gemmes ikke |
| Fødselsdato | Udledt af CPR på forsiden eller indtastet | Alder og folkepensionsalder | Mens siden er åben |
| Ordninger (selskab, aftalenummer, type, saldo, indbetaling, alder) | Rapporten eller indtastet | Beregningen | Mens siden er åben |
| Løn, opsparing, kommune, civilstand, folkekirke, partner | Indtastet | Beregningen | Mens siden er åben |
| Forsikringer (selskab, aftale, modtager, beløb) | Rapporten | Visning efter skat | Mens siden er åben |
| Resultater (beløb år for år) | Beregnet | Visning | Mens siden er åben |

**Navnet læses ikke. CPR-nummeret bruges kun til at udlede fødselsdatoen og gemmes ikke**
(<!-- teknisk -->`foedselsdato_fra_rapport`, <!-- /teknisk -->afsnit 3.1). Der er ingen brugerkonti, ingen login og ingen identifikation
af borgeren.

### 2.2 Hvor data behandles: kun i browseren

```
  Borgerens computer                                        Internettet
  ┌───────────────────────────────────────────────┐
  │  Browserfanen                                 │        GitHub Pages
  │  ┌──────────────┐   beskeder    ┌──────────┐  │  GET   (statiske filer:
  │  │ Siden        │◀────────────▶│ Worker   │  │◀────── HTML, JS, Pyodide,
  │  │ (guiden)     │  kun i samme │ (Pyodide)│  │        Python-pakker)
  │  └──────────────┘  fane        └──────────┘  │
  │        │                                      │  ✗ Ingen POST, ingen data ud
  │        ▼ kun hvis borgeren selv vælger det    │  ✗ Ingen tredjeparter
  │   gemt fil (krypteret) / udskrift / eksport   │  ✗ Ingen AI-tjenester
  └───────────────────────────────────────────────┘
```

- **Beregningen** kører i en Web Worker med Pyodide (Python kompileret til WebAssembly). Pyodide og alle
  Python-pakker hentes fra sidens egen adresse<!-- teknisk --> (`./pyodide/`, `./py/`)<!-- /teknisk -->. Der er ingen CDN eller anden
  server ved kørsel.
- **Kommunikationen** mellem siden og workeren sker med beskeder i samme browserfane<!-- teknisk --> (`postMessage`)<!-- /teknisk -->. Den forlader
  ikke computeren.
- **PDF-filen** læses af browseren som bytes<!-- teknisk --> (`ArrayBuffer`)<!-- /teknisk --> og gives direkte til workeren. Den uploades
  ingen steder, selv om guiden kalder det "upload".
- **Intet skrives til disk**: PDF-aflæsningen arbejder i hukommelsen<!-- teknisk --> (`io.BytesIO`)<!-- /teknisk -->. Python-koden har
  ingen filskrivning, ingen logning af data og ingen udskrift af data<!-- teknisk --> (`print`)<!-- /teknisk --> (kontrolleret ved gennemgangen).
- **Når fanen lukkes**, er alt væk. Afbrydes en beregning ("Afbryd"), genstartes workeren, og dens
  hukommelse frigives.

### 2.3 Hvad der sendes over netværket

Kun det, enhver hjemmeside henter: **`GET`-forespørgsler efter sidens egne, statiske filer**, uden
indhold fra borgeren.

| Gennemgået | Resultat |
|---|---|
| JavaScript<!-- teknisk --> (`app.js`, `worker.js`)<!-- /teknisk --> | Eneste netværkskald henter sidens egen liste over Python-pakker<!-- teknisk --> (`fetch` af `py/manifest.json`)<!-- /teknisk -->. Ingen andre måder at sende data på<!-- teknisk --> (ingen `XMLHttpRequest`, `sendBeacon`, WebSocket, `EventSource` eller dynamisk import fra andre adresser)<!-- /teknisk --> |
| Python | Ingen netværksmoduler<!-- teknisk --> (`urllib`, `http`, `socket`, `ssl`, `requests`, `pyodide.http` eller `js`)<!-- /teknisk -->. Kun standardbiblioteket, egne pakker og PDF-læseren er tilladt, og det er testet<!-- teknisk --> (`tests/kontrakt/test_browserpakker.py`)<!-- /teknisk --> |
| HTML | Kun sidens egne scripts og et indlejret ikon. Ingen skrifttyper, billeder, analyse- eller sporingsværktøjer fra andre domæner. Ingen cookies |
| AI | Ingen AI-klienter, -afhængigheder eller -værter, og det er testet<!-- teknisk --> (`tests/kontrakt/test_ingen_ai.py`)<!-- /teknisk --> |
| Content-Security-Policy | Siden har en sikkerhedspolitik (CSP), der kun tillader indhold og forbindelser fra sidens egen adresse<!-- teknisk -->: `default-src 'self'`, `connect-src 'self'`, `img-src 'self' data: blob:`, `font-src 'self'`, `object-src 'none'`, `form-action 'none'`, `base-uri 'none'` i et `<meta>` i `index.html`<!-- /teknisk -->. Browseren blokerer selv enhver forbindelse fra siden til andre domæner. Inline style er tilladt (style-attributter), men CSS kan ikke hente noget udefra |

**Kontrolleret i browseren**: En browsertest<!-- teknisk --> (`test_pyodide.py`)<!-- /teknisk --> kører et helt forløb i Chromium: rapporten
lægges ind, guiden udfyldes, resultatet vises, og en ordning flyttes. Testen registrerer alle
forespørgsler, også fra workeren, og kræver,

- at alle er GET-forespørgsler til sidens egen adresse uden indhold,
- at der ikke sker en eneste forespørgsel, efter rapporten er læst.

Testen kører før hver udgivelse (afsnit 12.3).

**CSP i browseren**: En anden browsertest<!-- teknisk --> (`tests/browser/test_csp.py`)<!-- /teknisk --> kræver, at politikken findes, at
et forsøg på at sende data til et andet domæne (en forespørgsel og et billede) blokeres af browseren, og at et helt
forløb (rapport, guide, resultat, bedste plan og metodesiden) ikke giver en eneste overtrædelse.

### 2.4 Hvad andre kan se

- **GitHub** (hosting) ser det samme som ved ethvert besøg på en hjemmeside: IP-adresse, browser og
  hvilke statiske filer der hentes, hvornår. GitHub ser ingen rapport, ingen indtastninger og ingen
  resultater, fordi de aldrig sendes.
- **Pensionsselskaber, PensionsInfo, myndigheder og AI-tjenester** modtager intet fra løsningen.
- **Udvikleren** modtager intet. Der er ingen fejlrapportering, telemetri eller logning til en server.
  Fejl vises kun på borgerens skærm.

### 2.5 Det, borgeren selv kan vælge at gemme

| Funktion | Hvad sker der | Beskyttelse |
|---|---|---|
| **Gem til senere** | En fil hentes ned på borgerens computer | Krypteret i browseren: nøgle med PBKDF2-SHA-256 af borgerens adgangskode (mindst 8 tegn), 600.000 iterationer og tilfældigt salt på 16 byte. AES-GCM med tilfældig IV på 12 byte. Indhold: guidens felter, ordninger, forsikringer, fordelingen over tid og partnerens antagelser<!-- teknisk --> (`gemData()`)<!-- /teknisk -->. Uden adgangskoden kan filen ikke læses |
| **Åbn gemt fil** | Filen læses og dekrypteres i browseren | Sendes ingen steder |
| **Udskriv** og **eksport** (JSON/CSV) | Browserens udskrift eller en fil hentet ned lokalt | Ukrypteret. Borgeren vælger selv |
| **Præferencer** | Browserens lager<!-- teknisk --> (`localStorage`)<!-- /teknisk -->: forklaringsniveau og dagens/årets kroner | Ingen persondata |

### 2.6 Leverancekæden

- **Låste versioner**: Pyodide og alle Python-pakker er låst til version og SHA-256 i
  en låsefil<!-- teknisk --> ([`scripts/pyodide_laas.toml`](../scripts/pyodide_laas.toml))<!-- /teknisk -->. Byggeskriptet<!-- teknisk --> (`scripts/byg_side.py`)<!-- /teknisk --> henter dem ved
  build og fejler ved enhver afvigelse. Der hentes kun ved build, aldrig når borgeren bruger siden.
- **Afhængigheder**: Koden<!-- teknisk --> i `src/`<!-- /teknisk --> må kun bruge standardbiblioteket, egne pakker og PDF-læseren
  (pdfplumber, pdfminer og dens krav, cryptography). En ny afhængighed kræver en ændring i låsefilen
  med SHA-256.
- **Udgivelse**: GitHub Actions bygger og udgiver først, når alle tests, også browsertestene, er
  grønne.

### 2.7 Persondata i kildekoden

- Rigtige rapporter må aldrig committes. Testene bruger syntetiske rapporter.
- En lokal test mod en rigtig rapport<!-- teknisk --> (`PENSIONSINFO_RAPPORT=<sti> uv run pytest -k rigtig`)<!-- /teknisk --> læser
  filen fra disk uden at gemme noget.
- Et skript<!-- teknisk --> (`scripts/scan_historik.py`)<!-- /teknisk --> gennemsøger hele git-historikken for CPR-numre og hemmeligheder og
  for netop de værdier, en given rapport indeholder (navn, CPR, aftale- og depotnumre). Den
  viser kun, hvor fund er, aldrig værdierne, og køres før push til det offentlige repository.
- Den tidligere løsning<!-- teknisk --> (`legacy/`)<!-- /teknisk --> sendte rapporttekst med navn og CPR til en AI-tjeneste og gemte
  udtræk på disk. Begge dele er fjernet (domænegrundlaget afsnit 7, A13).

### 2.8 Grænser og anbefalinger

- **Borgerens egen computer** er uden for løsningens kontrol: browserudvidelser, delt computer,
  skærmdeling og browserens egen hukommelse. En gemt, ukrypteret eksport ligger, hvor borgeren lægger
  den.
- **CSP dækker siden, ikke workeren**: GitHub Pages kan ikke sætte HTTP-headere, så politikken står i et
  meta-tag. Det gælder siden. En worker, der hentes fra en fil, får sin politik fra filens egne headere
  og er derfor ikke omfattet. Workerens kode (Python og JavaScript) er dækket af kodegennemgangen i 2.3 og
  af netværkstesten. Fuld dækning kræver en hosting, der kan sætte headere.
- **Hosting**: GitHub Pages' egne adgangslogs er GitHubs (afsnit 2.4).

---

## 3. Indlæsning af PensionsInfo-rapporten

Borgeren henter sin rapport som PDF fra pensionsinfo.dk og lægger den ind i guiden. **Det skal være den danske
udgave.** Parseren finder afsnittene ud fra deres danske titler. Ser rapporten ud til at være den engelske udgave
(ingen "Indhold", men fx "Contents" eller "Your agreements" på de første sider), siger vi det og beder om den
danske. Indlæsningen er en
**lokal, deterministisk parser** uden AI. Den læser tekst og placering på siderne med pdfplumber<!-- teknisk -->
(`src/pensionsoverblik/pdfimport/`)<!-- /teknisk -->.

**Alt, der læses, vises i guiden, før der regnes.** Borgeren kan se, rette og slette hver ordning. Hvert
felt, parseren har skønnet eller ikke fundet, har en synlig bemærkning ("usikkerhed") ved ordningen.

### 3.1 Modtagelse og forside<!-- teknisk --> (`app.pdf`, `tekst.py`)<!-- /teknisk -->

1. **Størrelse**: højst 25 MB<!-- teknisk --> (`MAKS_PDF_BYTES`)<!-- /teknisk -->.
2. **Format**: filen skal begynde med `%PDF-`. Ellers afvises den.
3. **Tekstlag**: forsiden skal have tekst. En scannet PDF uden tekst afvises med en forklaring.
4. **Fødselsdato**<!-- teknisk --> (`foedselsdato_fra_rapport`)<!-- /teknisk -->: kun fra forsiden.
   - Er der et fuldt CPR-nummer med bindestreg (DDMMÅÅ-NNNN), bruges det. Århundredet afgøres af 7.
     ciffer efter CPR-kontorets regel<!-- teknisk --> (`cpr_foedselsdato`)<!-- /teknisk -->.
   - Ellers bruges PensionsInfos maskerede form (DDMMÅÅ-xxxx) og udskriftsåret ("Udskrevet: …"). Der
     vælges det århundrede, der giver en alder mellem 0 og 110 år i udskriftsåret.
   - Kun formen med bindestreg og kun forsiden bruges, fordi rapporten indeholder 10-cifrede aftale- og
     depotnumre, der ellers kunne forveksles med et CPR-nummer.
   - **Kun fødselsdatoen bruges videre.** CPR-nummeret og navnet gemmes ikke og sendes ingen steder.
     Navnet læses ikke.

### 3.2 Find sektionerne<!-- teknisk --> (`pensionsinfo.py`, `_relevante_sider`)<!-- /teknisk -->

Parseren bruger tre sektioner til pensionerne og fire til forsikringerne. Siderne findes i
indholdsfortegnelsen (side 2–3). Er den der ikke, eller passer sidetallene ikke, gennemløbes siderne,
til sektionerne er fundet.

| Sektion i rapporten | Bruges til |
|---|---|
| "Dine aftaler" | Saldo og årlig indbetaling pr. aftale, og om aftalen kun er forsikring |
| "Hvis du går på pension som X-årig får du" (tabellen) | Ordningerne: produkt, skat, udbetalingsform og -periode |
| "Pension - flere oplysninger" | Tidligste og aftalte udbetalingsalder, saldo og indbetaling pr. produkt |
| Død, tab af arbejdsevne, kritisk sygdom, sundhed | Forsikringerne (afsnit 3.7) |

### 3.3 "Dine aftaler"<!-- teknisk --> (`_dine_aftaler`)<!-- /teknisk -->

Pr. aftale (en række pr. aftalenummer):

| Felt | Hvordan |
|---|---|
| Aftalenummer | Tekst i kolonnen "Aftalenr." (cifre, evt. med mellemrum). ATP har ikke et nummer og springes over |
| Årlig indbetaling | Beløbet nærmest kolonnen "Årlig indbetaling" (højrestillet) |
| Opsparing (saldo) | Beløbet nærmest kolonnen "Opsparing" |
| Kun forsikring | "Kun forsikring" et sted i rækken (under "Opsparing" eller i "Bemærkninger") |

Rapportens indbetaling er **før** arbejdsmarkedsbidrag (AM-bidrag).

### 3.4 Udbetalingstabellen<!-- teknisk --> (`_udbetalingstabel`)<!-- /teknisk -->

Rapporten viser et eller flere scenarier ("Hvis du går på pension som 60-årig …"). **Kun det første
(laveste) scenarie bruges.** Rækkerne står i grupper: Folkepension, "På én gang", "Om året i en årrække"
og "Om året, så længe du lever". Pr. produkt læses:

| Felt | Hvordan |
|---|---|
| Skattekode | S (skattepligtig), A (afgiftspligtig) eller F (skatte- og afgiftsfri) foran selskabet |
| Selskab | Teksten efter skattekoden |
| Beløb pr. aldersperiode | Fx "60 år", "61-69 år", "Fra 70 år" (selskabets egen prognose, før skat) |
| Aftalenummer | Linjen under selskabet |
| Produkttype | Fx "Ratepension", "Livsvarig pension", "Kapitalpension", "Aldersopsparing" |
| Udbetalingsperiode | "Udbetales i N år" |

Produktets **kategori** (ratepension, livsvarig, aldersopsparing, kapitalpension) afgøres af
produkttypen og ellers af gruppen<!-- teknisk --> (`_kategori`)<!-- /teknisk -->.

**ATP** er det første beløb over 0 i ATP's række. **Folkepensionen** læses ikke. Den beregnes af
kernen efter loven (afsnit 6).

### 3.5 "Pension - flere oplysninger"<!-- teknisk --> (`_flere_oplysninger`)<!-- /teknisk -->

Pr. produkt (selskab, aftalenummer og type i venstre kolonne):

| Felt | Tekst i rapporten |
|---|---|
| Tidligste udbetalingsalder | "Pensionen kan tidligst udbetales fra/ved N år" |
| Aftalt udbetalingsalder | "Det er aftalt, at pensionen kommer til udbetaling fra/ved N år" |
| Saldo pr. produkt | "… udgør opsparingen X kr." (ikke alle selskaber oplyser den) |
| Indbetaling pr. produkt | "… årlig indbetaling til pensionen på X kr." eller "Der indbetales ikke" (= 0) |

Sektionen beriger kun. Kan den ikke læses, fortsætter importen med en bemærkning.

### 3.6 Sammenstilling<!-- teknisk --> (`PensionsInfoAflaeser.aflaes`, `_fordel`)<!-- /teknisk -->

1. Produkterne fra tabellen kobles til "flere oplysninger" på aftalenummer og type.
2. **Saldo og indbetaling pr. produkt** under samme aftale:
   - Oplyser rapporten både saldo og indbetaling for alle produkter, bruges de.
   - Oplyser den kun saldoen for alle, bruges den. Indbetalingen fordeles efter reglen i punkt 4.
   - Ellers fordeles aftalens saldo **skønsmæssigt** efter nutidsværdien af hvert produkts
     udbetalingsprognose: engangsbeløb med beløbet, rater som annuitet over perioden og livsvarige over
     25 år, alle med en fast rente på 4 %<!-- teknisk --> (`FORDELING_RENTE`, `FORDELING_LIVSVARIG_AAR`)<!-- /teknisk -->. Det er et
     fordelingsskøn fra den tidligere løsning, uafhængigt af borgerens egne antagelser. Produktet får
     bemærkningen "Aftalens saldo er fordelt skønsmæssigt … tjek beløbet hos selskabet".
   - Med kun ét produkt får det aftalens saldo og indbetaling direkte.
3. **Indbetalingen omregnes til beløbet efter AM-bidrag** (× (1 − AM-bidragssatsen<!-- teknisk -->, `skat.am_bidrag`<!-- /teknisk -->)), fordi kernen
   regner med indbetalingen efter AM-bidrag. Produktet får en bemærkning om omregningen.
4. **Skønnet fordeling af indbetalingen** (når den ikke er oplyst pr. produkt): først ratepension op til
   ratepensionens indbetalingsloft<!-- teknisk --> (`ordning.ratepension.indbetalingsloft`)<!-- /teknisk -->, resten til livsvarig.
   Aldersopsparing og kapitalpension får 0.
5. **En aftale med saldo, men uden prognose** i tabellen, bliver en ordning af ukendt type med
   bemærkningen "Aftalen har en opsparing, men ingen udbetalingsprognose i rapporten". En aftale, der kun
   er forsikring, springes over.
6. Kapitalpension med skattekoden F (afgiften er betalt, fx ved omlægning 2013–2014) markeres som
   afgiftsberigtiget.

**Fejltolerance** (rettet i PR #39, 2026-11-23): Kun udbetalingstabellen er uundværlig. Kan "Dine
aftaler", "flere oplysninger" eller forsikringerne ikke læses, fortsætter importen med en bemærkning, og
borgeren udfylder det manglende. En uventet fejl giver beskeden "Rapporten kunne ikke læses", og
borgeren kan indtaste selv. Afvigende layout giver aldrig forkerte tal uden bemærkning: parseren læser
kun tekst, den genkender.

### 3.7 Forsikringer<!-- teknisk --> (`daekninger.py`)<!-- /teknisk -->

Fra sektionerne om død, tab af arbejdsevne, visse kritiske sygdomme og sundhed (også børnedækninger)
læses pr. dækning: type, selskab, aftalenummer, skattekode (A/F/S), modtager (ved død), form (på én
gang, om året i en årrække, livsvarigt), beløb, ophørsalder og præmiefritagelse. Et afsnit, der ikke kan
læses, giver en bemærkning og ingen dækninger.

**Forsikringerne indgår ikke i beregningen af det faste beløb.** De vises for sig med beløb efter skat
(afsnit 10.4).

### 3.8 Fra aflæsning til guiden<!-- teknisk --> (`omsaet.py`, `til_guide`)<!-- /teknisk -->

Pr. ordning udfyldes guidens felter, med en usikkerhed, hver gang noget er skønnet:

| Guidens felt | Fra rapporten |
|---|---|
| Type | Kategorien. Ukendt type bliver livsvarig med bemærkningen "Vi har gættet på livsvarig pension – tjek det" |
| Saldo | Afsnit 3.6. Mangler den: bemærkning |
| Årlig indbetaling | Afsnit 3.6, efter AM-bidrag |
| Startalder | Den aftalte udbetalingsalder, ellers den tidligste (med bemærkning) |
| Udbetalingsperiode (ratepension) | Summen af årene i prognosens perioder. Kan den ikke aflæses, eller er den uden for lovens grænser, bruges registrets minimum (med bemærkning) |
| Oprettelsesperiode | Udledt af den tidligste udbetalingsalder efter registrets regler (før 2007, 2007–2017, fra 2018) |
| Tidligste udbetalingsalder | Selskabets oplysning. Den har forrang for lovens regel (afsnit 4.3) |
| Afgift betalt | Kapitalpension med skattekode F |
| Fra lønnen | Ordninger med indbetaling (ikke kapitalpension) får pension fra lønsedlen (017c) |

Desuden: fødselsdatoen, ATP pr. år og rapportens samlede indbetaling pr. måned **før** AM-bidrag (et tjek
af lønsedlens procenter i guiden).

### 3.9 Det, der ikke læses

Navn, CPR-nummer (kun fødselsdatoen udledes), folkepensionens rækker, investeringsform,
garantier, omkostninger og selskabets prognoser ud over brugen i afsnit 3.6. Selskabets egne
udbetalingsbeløb bruges kun til at fordele saldoen og som udbetalingsperiode. Selve udbetalingerne
beregner kernen.

---

## 4. Borgerens input og oversættelsen til kernen

### 4.1 Guidens felter

Guiden har fem trin. Alt kan også rettes i datapanelet ved resultatet.

| Trin | Felter |
|---|---|
| 1. Om dig | Fødselsdato, civilstand (enlig, gift, samlevende), kommune, medlem af folkekirken, løn (bruttoløn pr. måned, egen og firmaets pension i procent), stopalder, evt. deltidsløn |
| 2. Dine ordninger | Pr. ordning: type, saldo, årlig indbetaling, startalder, periode (ratepension), oprettelsesperiode, udbetalingsform (kapitalpension), afgift betalt, i buffer eller direkte (engangsbeløb). ATP pr. år |
| 3. Din partner | Fuld profil (samme felter) eller et overslag (fødselsdato og anden indkomst) |
| 4. Opsparing | Bank, frit depot (med gevinst), aktiesparekonto, løbende indskud, om opsparingen bruges i planen |
| 5. Forventninger | Valgfrit: egne forventninger til afkast efter PAL-skat og inflation (ellers branchestandarden, afsnit 8). Opsættelse af folkepension. Hvor længe pengene skal række (70–110 år, standard 90) og hvor mange penge der skal være tilbage, når planen slutter (standard 0 kr.), pr. person (040) |

### 4.2 Oversættelse<!-- teknisk --> (`oversaet.py`)<!-- /teknisk -->

Guidens svar laves om til beregningskernens datamodel<!-- teknisk --> (`til_kerne`: `Pensionsprofil`, `Ordning`, `Aktiv`, `Loen`,
`Partner`, `Antagelser` i `model.py`)<!-- /teknisk -->. Det samme sker for en partner med fuld profil<!-- teknisk --> (`til_husstand`)<!-- /teknisk -->:
partneren får sin egen profil og sine egne antagelser for afkast, grundlag og fordeling over tid (037).
Kommune og inflation er husstandens.

### 4.3 Validering<!-- teknisk --> (`validering.py`)<!-- /teknisk -->

Kernen afviser ugyldigt input med feltets navn og en dansk besked, som vises ved feltet. Blandt andet:

- satsåret skal findes i registret,
- fødselsdatoen skal ligge før beregningsdatoen og ikke før den første årgang, registret har en
  folkepensionsalder for (personer født før 1.7.1955 afvises, domænegrundlaget A10),
- civilstand og partner skal passe sammen, og kommunen skal findes i registret,
- beløb må ikke være negative, og hver ordning skal have sin egen identifikation,
- **startalderen må ikke være før den tidligste lovlige udbetalingsalder**. Den afhænger af
  oprettelsesdatoen (PBL § 1 A; aftaler fra 2018: folkepensionsalderen − 3; 2007–2017: − 5; før 2007:
  60 år). Er datoen ukendt, bruges den mest restriktive regel, og der gives en advarsel i stedet for en
  afvisning. Oplyser selskabet alderen (PensionsInfo), har den forrang,
- ratepension: mindst registrets minimum af år, og sidste rate senest det tilladte år efter
  udbetalingsalderen,
- opdelt ratepension (042): 2 eller 3 forløb, andele over 0 % og i alt 100 %, ingen deling af en ordning, der
  allerede udbetaler, og reglerne for ratepension gælder hvert forløb for sig,
- kapitalpension: udbetalingsform, portioner (mindst 2, senest registrets frist) og ingen omlægning, når
  afgiften er betalt,
- fordelingen over tid: hvert bånd 0–150 %, mindst ét over 0.

---

## 5. Regelregistret og sporbarhed

### 5.1 Indhold

Registret<!-- teknisk --> (`src/pensionskerne/register/`)<!-- /teknisk --> er **det eneste sted, satser findes**:

| Del | Indhold |
|---|---|
| Satser<!-- teknisk --> (`2026.toml`)<!-- /teknisk --> | 85 poster: skat (25), folkepension (14), personlig tillægsprocent (5), ældre- og mediecheck (4), ordninger (11), opsat pension (3), ATP, PAL, aktiesparekonto, forsikringsafgift, Rådet for Afkastforventninger (15) og branchestandarden (3) |
| Kommuner<!-- teknisk --> (`kommuner_2026.toml`)<!-- /teknisk --> | Kommune- og kirkeskat for 98 kommuner (Skatteministeriets regneark med kommuneskattesatser 2026) |
| Forenklinger<!-- teknisk --> (`forenklinger.toml`)<!-- /teknisk --> | 19 forenklinger med titel, beskrivelse, begrundelse, betydning og kilde (afsnit 13) |

Hver post har en værdi, en enhed, en kilde (lov og paragraf eller officiel kilde), en status og en
oplysning om, hvorvidt den reguleres<!-- teknisk --> (`id`, `vaerdi`, `enhed`, `kilde`, `status`, `reguleres`)<!-- /teknisk -->:

- **Status verificeret** (80 poster): værdien er holdt op mod primærkilden. **Sekundær** (5 poster):
  kilden er sekundær eller en antagelse. Det gælder afgiften på forsikringer, udbetalingsalderen for
  aftaler oprettet før 2007, tilknytningen af Rådets aktivklasser og branchestandardens standardprofil og
  blanding<!-- teknisk --> (`forsikring.afgift`, `ordning.udbetalingsalder.foer_2007`, `raadet.lang.tilknytning`,
  `branchestandard.standardprofil`, `branchestandard.blanding`)<!-- /teknisk -->. Ingen poster er uverificerede.
- **Reguleres**: beløbet satsreguleres i fremtidige år (afsnit 6.1).

Domænegrundlaget<!-- teknisk --> ([`beregningskerne.md`](domaene/beregningskerne.md))<!-- /teknisk --> gennemgår i afsnit 2 reglerne og
2026-værdierne mod lovgivningen.

### 5.2 Opslag og sporing

Beregningen henter alle satser gennem én indgang til registret:

- Værdien hentes for det kalenderår, der regnes (044). Året bruger sit eget satsår, hvis det findes i
  registret: 2026 regnes med 2026-satserne og 2027 med 2027-satserne. Senere år bruger det nyeste satsår.
- Har satsåret ikke en værdi for en post endnu (fx sociale satser, der først offentliggøres i december),
  bruges værdien fra det nyeste tidligere satsår. Metodesidens tabel viser året ved den slags satser.
- Er posten et beløb, der reguleres, ganges med reguleringsfaktoren
  (1 + satsregulering)^(kalenderår − postens satsår).
- Hvert opslag og hver antagelse noteres i årets **sporing**, og resultatet har den samlede sporing. Det er
  den, borgeren ser under "Sådan har vi regnet".
- Poster, der ikke er verificerede, sætter automatisk et **flag** på året. I streng tilstand afvises de.
- Hver forenkling, beregningen gør brug af i et år, markeres og vises ved resultatet.

<!-- teknisk -->

Teknisk: `Regelopslag` i `register/opslag.py`. `o.v(id)` giver værdien, `o.antagelse` noterer en antagelse,
`o.marker("forenkling:<id>")` markerer en forenkling. Sporingen står i `Aarsresultat.sporing` og
`Fremskrivning.sporing_samlet`, og streng tilstand er `streng=True`.

<!-- /teknisk -->

### 5.3 Test af registret

Tests sikrer, at regelmodulerne ikke indeholder tal, at hver markeret forenkling står i
forenklingsregistret og bruges, og at registrets format, regulering, kommunenavne og Rådets
forudsætninger er rigtige.

<!-- teknisk -->

- `tests/register/test_ingen_litteraler.py`: ingen tal i `regler/`.
- `tests/register/test_forenklinger.py`: hver markering i kernen står i forenklingsregistret, og hver
  markeret forenkling bruges.
- `tests/register/test_opslag.py`, `test_indlaesning.py`, `test_kommunenavne.py`, `test_raadet.py`:
  registrets format, regulering, kommunenavne og Rådets forudsætninger.

<!-- /teknisk -->
---

## 6. Beregningsmotoren år for år

Beregningsmotoren<!-- teknisk --> (`beregn` i [`fremskrivning.py`](../src/pensionskerne/fremskrivning.py))<!-- /teknisk --> regner
én person. Et par regnes som to personer, der påvirker hinanden (afsnit 7).

### 6.1 Grundlag

- **Tid**: Beregningen går **kalenderår for kalenderår** fra første relevante år til planens slutning.
  Alderen i et år er kalenderåret minus fødselsåret.
- **Beløb** regnes **nominelt** i årets kroner og omregnes til **dagens kroner** med årets realfaktor
  1 / (1 + inflation)^(kalenderår − beregningsår).
- **Satsregulering**: Beløbsgrænser og satser, der reguleres (fx personfradrag, skattegrænser,
  folkepension), fremskrives med satsreguleringen. Den er som standard lig inflationen<!-- teknisk -->
  (`Antagelser.satsregulering = None`)<!-- /teknisk -->.
- **Afkast** er borgerens antagelse **efter PAL-skat** (eller branchestandardens, afsnit 8). PAL indgår
  derfor ikke selv i pensionernes afkast.
- **Folkepensionsalder** efter fødselsdato fra registret (lov om social pension § 1 a<!-- teknisk -->, `fp.folkepensionsalder`<!-- /teknisk -->).
- **Stopalder** (feature 017 og 030): med løn den valgte stopalder (ellers folkepensionsalderen). Uden
  valgt stopalder følger den første udbetaling.
- **Tabellen** begynder i dag med løn, ellers ved første udbetaling eller folkepensionsalderen, og slutter
  ved det seneste af planens slutning (borgerens valg, standard 90 år<!-- teknisk -->, `plan_slut_alder` ellers
  `livsvarig_horisont_alder`<!-- /teknisk -->), folkepensionens start og sidste rate. Livrentens ydelse regnes
  altid over 90 år og ændres ikke af planens slutning.
- **Opdelt ratepension** (042): en ratepension kan deles i 2–3 forløb med hver sin andel af saldoen, start og
  varighed: efter hinanden, med pause eller overlappende. Delingen er en overførsel fra en ratepension til en anden
  før første udbetaling, som ikke beskattes (PBL § 41, stk. 1, nr. 3). Hvert forløb regnes som en selvstændig
  ratepension (§ 11 A)<!-- teknisk --> (`opdeling.py` udfolder det til ordningen `<id>#n`)<!-- /teknisk -->, så
  skatten regnes af summen i året. Indbetalinger fordeles efter andel (forenkling). Højst tre forløb er et modelvalg.
  Om selskabet tilbyder deling, og hvad det koster, oplyses som forbehold. "Find bedste plan" flytter start og
  varighed for hvert forløb, men ikke andelene. Er ratepensionen på mindst 3 mio. kr. og ikke delt, afprøver den
  også ni startmønstre for en deling i to forløb (stafet, overlap og pause; 30, 50 og 70 %) og søger videre fra det
  bedste. En deling foreslås kun, når den hæver det faste beløb efter afrunding i forhold til den bedste uopdelte
  plan. Typisk vinder et kort og et langt forløb fra samme start: mange penge tidligt og en lang hale. Værnet mod nye huller i indkomsten måles da mod det mildeste af
  planen og samme ordning uopdelt, så en opdeling aldrig gør søgningen strengere end uden.
  **Rationalet**: udjævningen (afsnit 6.6) flytter forbruget mellem år, men skatten og modregningen i
  pensionstillæg og ældrecheck følger udbetalingsåret. Én ratepension er næsten flad (restværdi / resterende år).
  Flere forløb kan give høje år før folkepensionen, hvor der intet tillæg er at miste, en pause med lav personlig
  indkomst og højt tillæg (finansieret af aldersopsparing, kapitalpension eller opsparing), eller udbetaling uden om
  år med løn under mellemskattegrænsen. Gevinsten afhænger af borgeren og vises som ændringen i det faste beløb.
- **Efter planens slutning** (040b): går tabellen længere end planen, fordi en ratepension udbetales længere,
  udjævnes kun årene til og med planens slutning. Opsparingen (og et valgt beløb tilbage) er brugt op der. I
  årene efter er beløbet årets egen indkomst, og opsparingen røres ikke. Hovedtallet og "Find bedste plan" ser
  kun på årene i planen, og en besked siger det.

### 6.2 Opsparingsfasen (frem til hver ordnings start)

Pr. år og ordning<!-- teknisk --> (`fremskrivning.py`, afsnit 1)<!-- /teknisk -->:

1. **Indbetaling** = den oplyste årlige indbetaling (efter AM-bidrag) × reguleringsfaktor ×
   (1 + realvækst)^år. Den er i dagens kroner og følger lønnen (017b). Med løn stopper indbetalingerne ved
   stopalderen.
2. **Lønsedlen** (017c): oplyser borgeren bruttoløn og pensionsprocenter, bliver indbetalingen
   brutto × (eget + firma) × (1 − AM-sats). Den fordeles på ordningerne med pension fra lønnen efter deres
   egne beløb (ligeligt, hvis de er 0).
3. **Lofter** (PBL § 16): aldersopsparing højst registrets loft (det forhøjede loft de sidste år før
   folkepensionsalderen). Ratepension højst registrets loft. Det overskydende regnes som indbetaling til en
   livsvarig pension med en advarsel<!-- teknisk --> (`ordning.aldersopsparing.indbetalingsloft`, `ordning.ratepension.indbetalingsloft`, `RATEPENSION_LOFT`)<!-- /teknisk -->.
4. **Saldo** ved årets slutning = saldo × (1 + afkast) + indbetaling − gebyr. Saldoen bliver ikke
   negativ. Kernen kan trække et fast gebyr pr. år, men det sættes aldrig og er 0 (se M4 i afsnit 13.3).

### 6.3 Udbetalingsplaner (pr. ordning)

| Ordning | Udbetaling | Hjemmel / note |
|---|---|---|
| Ratepension | Årsrate = værdien primo / resterende år. Raten betales primo, restværdien forrentes resten af året<!-- teknisk --> (`rateplan`)<!-- /teknisk -->. Periode: den valgte, ellers registrets minimum | PBL § 11 A, stk. 2, nr. 1 (domænegrundlaget A9) |
| Livsvarig pension | Konstant årlig ydelse, der netop opbruger saldoen over horisonten max(18, 90 − startalder) år med afkastet (forudbetalt annuitet<!-- teknisk -->, `livsvarig_min_aar`, `livsvarig_ydelse`<!-- /teknisk -->) | Antagelse, ikke lov. Selskabet fastsætter den faktiske ydelse |
| Aldersopsparing | Engangsbeløb, skattefrit | PBL |
| Kapitalpension, engangsbeløb | Saldo × (1 − afgift), skattefri, hvis afgiften er betalt | PBL § 25, stk. 1, nr. 1<!-- teknisk --> (`ordning.kapitalpension.afgift`)<!-- /teknisk --> |
| Kapitalpension i portioner | Som ratepensionens rater af restværdien, hver portion efter afgift. Med en advarsel<!-- teknisk --> (`PORTIONER_KRAEVER_AFTALE`)<!-- /teknisk --> | PBL § 26 |
| Kapitalpension omlagt | Regnes som ratepension eller livsvarig. Med en advarsel<!-- teknisk --> (`OMLAEGNING_KRAEVER_OVERFOERSEL`)<!-- /teknisk --> | PBL § 41 |

Engangsbeløb kan sættes "i buffer" (standard) eller "direkte". I bufferen bruges de til den faste
udbetaling (afsnit 6.6).

### 6.4 Rækkefølgen i et år

Pr. kalenderår<!-- teknisk --> (`aar_for_aar`, `fremskrivning.py:478`)<!-- /teknisk -->:

**1. Private udbetalinger**: årets rater, livsvarige ydelser og engangsbeløb (netto).

**2. ATP** fra folkepensionsalderen: oplyst beløb × reguleringsfaktor, ellers registrets gennemsnit med en
advarsel<!-- teknisk --> (`atp.fallback`, `ATP_SKOENNET`)<!-- /teknisk -->. ATP påvirkes ikke af opsat folkepension. I det år,
folkepensionsalderen nås, udbetales den fra måneden efter fødselsdagen (andel (12 − fødselsmåned) / 12).

**3. Løn** (017): AM-bidrag af hele lønnen (AMBL § 1<!-- teknisk -->, `skat.am_bidrag`<!-- /teknisk -->). Indbetaling til rate- og livsvarig
pension fradrages i den personlige indkomst (regnet som arbejdsgiverordning, forenkling).
Beskæftigelses-, job- og seniorfradrag (LL §§ 9 J og 9 K) er ligningsmæssige fradrag og nedsætter kun
grundlaget for kommune- og kirkeskat. Seniorfradraget gives i de fem år før folkepensionsalderen (L 36,
vedtaget 12.11.2026 med virkning fra 2026).

**4. Indtægtsgrundlaget** (lov om social pension § 29<!-- teknisk -->, `indtaegtsgrundlag`<!-- /teknisk -->):
skattepligtige private pensionsudbetalinger + ATP + kapitalindkomst (bufferens og opsparingens afkast og
anden kapitalindkomst) + aktieindkomst + partnerens øvrige indkomst. Partnerens indkomst tæller fuldt, hvis
partneren er pensionist, ellers med registrets andel (§ 29, stk. 5<!-- teknisk -->, `fp.partner_ikke_pensionist.medregnet_andel`<!-- /teknisk -->). Egen løn og aldersopsparing indgår ikke. Grundlaget afrundes nedad til hele hundreder (§ 29,
stk. 6).

**5. Folkepension** fra folkepensionsalderen plus en evt. opsættelse:
- **Grundbeløb**<!-- teknisk --> (`fp.grundbeloeb`)<!-- /teknisk -->, uafhængigt af indkomst.
- **Pensionstillæg** = ydelse − aftrapningssats × max(0, grundlag − fradrag), dog mindst 0. Der er tre
  regler: enlig, gift/samlevende med pensionist-partner og gift/samlevende med partner, der ikke er
  pensionist. Den vælges år for år efter partnerens status.
- **Midlertidig forhøjelse af fradraget** (§ 49 c): aftrappes lineært til 0 i registrets nul-år
  (domænegrundlaget A12).
- **Ventetillæg** ved opsættelse: begge ganges med 1 + venteprocent, hvor venteprocent = opsatte måneder
  / middellevetid i måneder ved ophøret (registrets officielle tabel), afrundet (§ 15 a ff.; BEK 930/2018
  § 8). Der gives advarsler om kravet om 750 arbejdstimer og om de andre udbetalingsformer<!-- teknisk --> (`750_TIMER`, `OPSAT_ANDRE_FORMER`)<!-- /teknisk -->.
- Første år udbetales fra måneden efter fødselsdagen, som ATP.

**6. Personlig tillægsprocent** (§ 14 a): 100 op til bundgrænsen (+ forhøjelsen), derefter 1 point mindre
pr. fuldt trin<!-- teknisk --> (`tillaegsprocent`)<!-- /teknisk -->. Grundlaget er indtægtsgrundlaget plus egen løn over bundfradraget<!-- teknisk -->
(`tp.arbejdsindkomst.bundfradrag`)<!-- /teknisk -->. Den er en selvstændig regel og afledes ikke af pensionstillægget
(golden case G-42).

**7. Ældrecheck og mediecheck** fra året efter folkepensionens start (kræver folkepension pr. 1. januar):
- ældrecheck = sats × tillægsprocent / 100. Den bortfalder helt, hvis husstandens likvide formue pr.
  1. januar er over formuegrænsen (§ 72 d), og udbetales ikke under registrets minimum,
- mediecheck kræver tillægsprocent 100 og er uafhængig af formue,
- begge er skattepligtige (domænegrundlaget A3).

**8. Skat** (personskatteloven<!-- teknisk -->, `regler/skat.py`<!-- /teknisk -->):
- Personlig indkomst (PI) = summen af alle skattepligtige kilder. **Pensionsudbetalinger og offentlige
  ydelser har intet AM-bidrag** (domænegrundlaget A1).
- Bundskat af PI + kapitalindkomst. Kommune- og kirkeskat (kommunens satser) af samme grundlag minus de
  ligningsmæssige fradrag. Personfradraget regnes for hvert grundlag for sig.
- Mellem-, top- og top-topskat: hvert trin rammer alt grundlag over sin grænse. Kapitalindkomst indgår her
  kun over bundfradraget (§ 7, stk. 1) og lægges øverst.
- **Skrå skatteloft** (§ 19): overstiger bundskat + kommuneskat + samlet trinsats loftet, nedsættes
  trinsatsen med det overskydende, for kapitalindkomst med dens eget loft (§ 19, stk. 2). Kirkeskat indgår
  ikke i loftet.
- **Ægtefæller** (kun gifte): den andens uudnyttede personfradrag nedsætter skatten (§ 10, stk. 3), og et
  uudnyttet bundfradrag for kapitalindkomst lægges til (§ 7, stk. 5).
- **Aktieindkomst** (gevinst ved salg fra frit depot): 27 %/42 % efter progressionsgrænsen (§ 8 a), for
  gifte med ægtefællens uudnyttede grænse (stk. 4). Personfradraget bruges ikke.
- **Aktiesparekonto**: lagerbeskatning af afkastet med registrets sats.
- Skatten af kapitalindkomsten er **merskatten** ved at lægge den oven på PI. Den betales af bufferen.
- Den samlede skat af PI **fordeles forholdsmæssigt** på kilderne, så hver kilde kan vises med netto. Det
  er en præsentationskonvention. Loven beskatter den samlede indkomst (en forenkling<!-- teknisk -->, `skat_fordelt_paa_kilder`<!-- /teknisk -->).

**9. Årets resultat**<!-- teknisk --> (`Aarsresultat`)<!-- /teknisk -->: kilder brutto, skat og netto, PI, indtægtsgrundlag,
tillægsprocent, netto i alt (nominelt og i dagens kroner), skat pr. type, AM-bidrag, fradrag, formue pr.
1. januar, sporing og flag. **Disponibel** = netto i alt − skat af opsparing (kapital-, aktie- og
ASK-skat) − indskud på opsparing. Det er det, udjævningen fordeler.

### 6.5 Opsparing uden for pension (013 og 013b)

Borgerens bank, frie depot og aktiesparekonto forrentes med pensionens afkast **før** PAL-skat:
rente = afkast efter PAL / (1 − PAL-sats). Opsparingen er delt i tre skattekasser:

| Lag | Skat | Før første udbetaling |
|---|---|---|
| Bank | Afkastet er kapitalindkomst | Vokser brutto. Skatten betales af lønnen (en forenkling<!-- teknisk -->, `opsparing_skat_foer_udbetaling`<!-- /teknisk -->) |
| Frit depot | Gevinsten ved salg er aktieindkomst, forholdsmæssigt af anskaffelsessummen | Vokser uden skat (der sælges ikke). Gevinst i dag: oplyst, ellers halvdelen af værdien<!-- teknisk --> (`depot_urealiseret_andel`)<!-- /teknisk --> |
| Aktiesparekonto | Lagerbeskatning | Vokser efter lagerskat |

Opsparing **i planen** indsættes i bufferen ved første udbetalingsår (med løn: ved stopalderen) og bruges
af udjævningen. **Urørt** opsparing vokser videre, og skatten af dens afkast betales af den løbende
udbetaling. Løbende indskud gælder kun med løn, frem til stopalderen. Indskud på aktiesparekontoen over
loftet står i frit depot med en advarsel<!-- teknisk --> (`ASK_OVER_LOFT`)<!-- /teknisk -->. Al opsparing tæller i husstandens likvide formue
(§ 72 d, stk. 2).

### 6.6 Den faste udbetaling og bufferen (udjævning<!-- teknisk -->, `jaevn.py`<!-- /teknisk -->)

Rå nettoudbetalinger svinger fra år til år (engangsbeløb, rater, der stopper, folkepension, der begynder).
Løsningen viser i stedet det **højeste forløb, der er konstant i dagens købekraft, aldrig låner af senere
år og kun stiger, når der kommer flere penge** (feature 010). Det er en præsentationsmodel, ikke en
lovregel.

**Bufferen** er opsparing uden for pension: engangsbeløb, opsparing i planen og det, der spares op i år med
høje udbetalinger. Den forrentes med renten før skat, og skatten af afkastet regnes i årets skat (6.4).

**Algoritmen** (forbrugsudjævning med likviditetsbegrænsning, segment for segment). Fra år *i* med buffer
*B* er niveauet

```
c = min over k ≥ i af  ( B + Σ_{t=i..k} I_t / (1+r)^(t−i) )  /  ( Σ_{t=i..k} w_t · g^(t−i) / (1+r)^(t−i) )
```

hvor *I_t* er årets indbetaling til bufferen (disponibel + engangsbeløb i bufferen), *g* = 1 + inflation,
*r* årets rente og *w_t* fordelingens vægt (1 uden fordeling). Niveauet i år *t* er *c · w_t · g^(t−i)*.
Segmentet varer til og med det sidste *k*, der giver minimum. Her er bufferen netop brugt op, og næste
segment begynder. Det sikrer, at

- **bufferen aldrig er negativ** (der lånes aldrig af senere år),
- niveauet ikke falder i dagens kroner (i forhold til fordelingen),
- bufferen ender i 0, eller i det beløb, borgeren vil have tilbage.

**Penge tilbage, når planen slutter** (040): borgeren kan vælge et beløb *X* i dagens kroner. Det er en
randbetingelse på det sidste *k*: nutidsværdien af *X* ved udgangen af sidste år trækkes fra tælleren, før
der fordeles. Bufferen ender derfor på *X* (efter skat, fordi den er opsparing uden for pension), og de
øvrige krav gælder uændret. Afkastet af *X* beskattes hvert år, og *X* tæller med i formuen ved ældrechecken
(fastpunktet nedenfor). Kan *X* ikke nås, bruges intet af bufferen i det sidste segment, og en advarsel
siger, hvor meget der står tilbage<!-- teknisk --> (`REST_IKKE_MULIG`)<!-- /teknisk -->. Opsparing, borgeren har
valgt ikke at bruge, kommer oveni. Ved hovedtallet vises **prisen**: hvor meget det faste beløb falder i
forhold til samme beregning med *X* = 0, og fra hvilken alder. Det er ofte de senere år, der falder, ikke
hovedtallet, fordi udjævningen ikke låner.

Betalinger sker primo året. Med løn udjævnes kun årene fra stopalderen. Arbejdsårene vises med årets
nettoindkomst, og engangsbeløb før stopalderen samles i bufferen og forrentes til stopalderen.

**Fordelingen over tid** (equalizer, 033/033b/037): borgeren kan sætte hvert bånd på fem år fra sin
stopalder (et sidste bånd fra 85 år, korte bånd lægges sammen) fra 0 % til 150 % af det faste beløb.
Vægten *w_t* er båndets procent. Hver partner har sin egen fordeling fra sin egen stopalder (037).

**Fastpunkt** (009): bufferens afkast er kapitalindkomst. Den påvirker skat, pensionstillæg og ældrecheck
(formue), som igen påvirker den disponible indkomst og dermed bufferen. Det løses ved iteration:
beregn årene, udjævn, beregn bufferens kapitalindkomst, aktieindkomst, ASK-afkast og formue pr. år, og
gentag. Der stoppes, når ingen års udbetaling ændrer sig mere end **1 kr. om måneden**<!-- teknisk -->
(`BUFFER_TOLERANCE_KR`)<!-- /teknisk -->, eller når intet år skifter side af ældrechecks formuegrænse. Efter højst 12
iterationer stoppes med en advarsel<!-- teknisk --> (`BUFFER_MAKS_ITERATIONER`, `BUFFER_IKKE_KONVERGERET`)<!-- /teknisk -->. Beregningen er
deterministisk. Golden cases kræver højst 6 iterationer.

Træk fra bufferen tages i rækkefølgen bank → depot → aktiesparekonto<!-- teknisk --> (`traekraekkefoelge`)<!-- /teknisk -->. Et træk fra
depotet realiserer gevinsten forholdsmæssigt.

### 6.7 Hovedtallet<!-- teknisk --> (`visning.py`, `_hovedtal`)<!-- /teknisk -->

**Hovedtallet** er det faste beløb om måneden efter skat i dagens kroner, som borgeren kan regne med
**hvert år** fra stopalderen (uden løn fra første udbetaling). Det er derfor niveauet i det år, hvor det
udjævnede beløb er lavest: udjævningen låner aldrig af senere år, så niveauet kan stige senere, men aldrig
falde. Det måles i forhold til fordelingen (beløbet ved 100 %), og år på 0 % tæller ikke. Det rundes til nærmeste 100 kr. Stiger niveauet senere (fordi der først
kommer flere penge da), oplyses det som "Fra X år stiger det til ca. Y kr.". Uden udjævning (ingen
udbetalinger) er hovedtallet nettoindkomsten i første hele folkepensionsår.

Med løn vises også lønnen efter skat og pensionsindbetaling pr. måned (gennemsnit før stopalderen) og hvor
mange procent det faste beløb er af den.

### 6.8 Advarsler

Kernen giver advarsler som en del af resultatet, med de aldre og registerposter, de gælder. De vises ved
hovedtallet ("forudsætninger bag tallet") eller i graf og tidslinje. Fx når indkomsten er over
mellemskattegrænsen, ATP er skønnet, en ordning starter før den lovlige alder, en indbetaling er over
loftet, bufferen beskattes som opsparing, aktiesalg er over progressionsgrænsen, der er år uden indkomst,
eller beregningen ikke kunne regnes helt præcist.<!-- teknisk -->

Koderne: `MELLEMSKAT_INTERVAL`, `ATP_SKOENNET`, `UDBETALING_FOER_LOVLIG_ALDER`, `RATEPENSION_LOFT`,
`ALDERSOPSPARING_OVER_LOFT`, `BUFFER_SOM_OPSPARING`, `AKTIEINDKOMST_OVER_GRAENSE`, `INDKOMSTHUL`,
`OPSPARING_FOER_UDBETALING`, `FORBRUGSPROFIL`, `750_TIMER`, `BUFFER_IKKE_KONVERGERET`,
`HUSSTAND_IKKE_KONVERGERET`. Den fulde liste med titler står i `src/pensionsoverblik/katalog.py`.<!-- /teknisk -->

### 6.9 Boligskatter (014a<!-- teknisk -->, `regler/ejendomsskat.py`<!-- /teknisk -->)

Borgeren kan oplyse sine boliger: højst én helårsbolig og et antal fritidsboliger i Danmark, hver med
ejendomsværdi, grundværdi, kommune, ejerandel og om boligen er ejet siden senest 1. juli 1998. Beløbene er
for hele boligen, og hver person i husstanden betaler sin andel. Kernen regner for hvert år fra i dag:

| Skat | Regel | Kilde |
|---|---|---|
| Ejendomsværdiskat | En andel af ejendomsværdien for året før, lav sats op til progressionsgrænsen og høj sats over | Ejendomsskatteloven §§ 13 og 22 |
| 1998-nedslag | Promillenedslag for ejere fra senest 1. juli 1998; det ekstra nedslag har et loft og gælder ikke ejerlejligheder | §§ 23–24 |
| Pensionistnedslag | Fast beløb pr. bolig (mindre for fritidsboliger), når personen eller ægtefællen har nået folkepensionsalderen. Det aftrappes med en procentdel af indkomsten over en grænse; for ægtefæller med samlet indkomst | §§ 25–26 |
| Grundskyld | En andel af grundværdien for året før gange kommunens promille | §§ 17 og 28 |
| Skatterabat | Borgerens eget beløb fra forskudsopgørelsen, fast i kroner og trukket fra skatten, højst til nul | §§ 36–43 |
| Indefrysning | Årets oplyste indefrosne beløb plus skattens stigning siden i år. Et lille beløb under bagatelgrænsen lånes ikke. Gælden forrentes ved årets udgang | §§ 46–51 og § 61 |

Alle satser og kommunernes promiller står i registret. **Modelvalg**: Som standard følger boligens værdi og
vurderingerne inflationen (forenklingen<!-- teknisk --> `bolig_vurdering_foelger_inflation`<!-- /teknisk -->). Vælges
historisk prisudvikling, følger de den forventede udvikling nedenfor. Rabat og indefrysning kan ikke regnes ud af de
tal, borgeren har, så borgeren taster dem. Er felterne tomme, regnes uden, og det oplyses. Indefrysningen
følger skatten før pensionistnedslaget, så aftrapningen betales og ikke indefryses.

**Lån (014b)**: Realkreditlån betales i fire terminer om året og banklån i tolv (markedspraksis). Ydelsen er en
annuitet på restgælden over restløbetiden, og bidraget er en procent af restgælden. Under afdragsfrihed betales
kun rente og bidrag. Renten står fast, også på lån med variabel rente (forenklingen<!-- teknisk -->
`laan_fast_rente`<!-- /teknisk -->). Renter og bidrag er negativ kapitalindkomst (personskatteloven § 4;
løbende bidrag er fradragsberettigede som renter). Den trækkes fra i kommune- og kirkeskatten, men ikke i
bundskattens grundlag (§ 6), og giver et nedslag på en procentdel op til en grænse (§ 11). For gifte modregnes
den enes negative kapitalindkomst i den andens positive før bundskatten, og den ubrugte del af grænsen går til
ægtefællen. Et nedslag, der ikke kan udnyttes, overføres ikke (forenklingen<!-- teknisk -->
`skattenedslag_ikke_overfoert`<!-- /teknisk -->). Pensionstillægget og pensionistnedslaget bruger kun positiv
kapitalindkomst, så et lån ændrer dem ikke. Rentefradraget sænker skatten og hæver derfor det faste beløb.
Ydelsen trækkes ikke fra; den står i boligudgiften. Har du et lån med variabel rente, viser "Dine boliger" også, hvad
boligudgiften og det, der er tilbage efter den, bliver, hvis renten stiger 2 procentpoint fra næste år. Ydelsen
regnes da om på den resterende løbetid, som ved en rentetilpasning (forenklingen<!-- teknisk -->
`laan_rentestigning_fra_naeste_aar`<!-- /teknisk -->).

**Boligens værdi og prisudvikling (014e<!-- teknisk -->, `boligpris.py`<!-- /teknisk -->)**: I "Dine boliger" kan
borgeren vælge, om boligens værdi skal følge inflationen (standard) eller den historiske prisudvikling i området.
Data er Danmarks Statistiks prisindeks for ejendomssalg (EJ56, kvartaler fra 1992) og forbrugerprisindekset
(PRIS8). Begge hentes, når siden bygges, og står i registret med hentedato. Området er kommunens landsdel og
boligtypens kategori (parcel- og rækkehuse er én kategori, ejerlejligheder og sommerhuse hver sin). Dækker
landsdelen ikke hele perioden for boligtypen, fordi der er for få handler, bruges regionen og ellers hele
landet, og det oplyses. Den reale serie er årets gennemsnit af de fire kvartaler divideret med
forbrugerprisindekset; kun hele år tæller.

- **Forventet**: halvdelen af den gennemsnitlige reale stigning pr. år i perioden. Priserne steg kraftigt efter
  1993, blandt andet fordi renten faldt, og det kan ikke gentages på samme måde (forenklingen<!-- teknisk -->
  `boligpris_historisk`<!-- /teknisk -->).
- **Lav og høj**: t år frem er værdien (1 + forventet ∓ 1,28 · σ / √t)^t gange den forventede inflation, hvor σ
  er standardafvigelsen af de årlige reale ændringer. Det er 10.- og 90.-percentilen, hvis årene er uafhængige
  (forenklingen<!-- teknisk --> `boligpris_uafhaengige_aar`<!-- /teknisk -->). Boligpriser har lange op- og
  nedture, så det virkelige spænd kan være bredere.
- **Periode**: hele serien som standard; de seneste 20 eller 10 år kan vælges.

Vurderingerne til boligskatten følger den forventede udvikling. Lav og høj vises kun som et bånd for værdi og
friværdi og ændrer hverken skatten eller hovedtallet. En lille graf viser områdets reale prisindeks (første år =
100) med kilden.

**Boliger i udlandet (014g<!-- teknisk -->, `regler/udland.py`<!-- /teknisk -->)**: En bolig kan ligge i
Danmark, Sverige eller et andet land. Med fuld skattepligt betaler borgeren dansk ejendomsværdiskat af
boligen (ESL § 3, stk. 2) med de samme satser og nedslag. Grundlaget er handelsværdien på et fast tidspunkt
(§ 14). Borgeren taster det fra forskudsopgørelsen i kroner, og det følger inflationen. Der er ingen
grundskyld. Skatten i landet trækkes fra den danske ejendomsværdiskat efter 1998- og pensionistnedslaget,
højst så den danske bliver nul (§ 27). I Sverige regner kernen selv den kommunale fastighetsavgift: en
fast procent af taxeringsvärdet med et loft pr. hus (sats og loft i registret). I andre lande taster
borgeren den årlige skat i lokal valuta. Er boligen fritaget efter en dobbeltbeskatningsoverenskomst
(fx Frankrig, købt før 29.11.2007), betales kun skatten i landet. Værdi, lån og lokal skat omregnes med
Danmarks Nationalbanks officielle kurs, som hentes, når siden bygges, og står fast (forenklingerne
<!-- teknisk -->`udland_kurs_fast` og `udland_foelger_inflation`<!-- /teknisk -->). Boliger i andre lande end
Danmark og Sverige følger inflationen, også når historisk prisudvikling er valgt, og det står ved boligen.
En svensk bostadsrätt venter til andelsboligen.

**Historisk prisudvikling i Sverige (014g<!-- teknisk -->, `boligpris.prisudvikling_se`<!-- /teknisk -->)**:
Samme metode som for danske boliger (krympning, σ, lav og høj og perioder). Data er SCB's fastighetsprisindex
for permanente småhuse pr. län (fra 1990) og for fritidshuse pr. region (fra 1975), divideret med SCB's
KPI som årsgennemsnit (fra 1980). Alle hentes, når siden bygges (licens CC0). Borgeren vælger länet; uden län
bruges hele Sverige (Riket). Fritidshuse er ikke opgjort pr. län: kun i Stockholms län, Skåne og Blekinge
(Sydsverige) og Västerbotten og Norrbotten (Övre Norrland) svarer en region til hele länet. I andre län
bruges Riket, og det oplyses. Den reale stigning måles mod svensk KPI, mens værdien regnes om til kroner med
fast kurs og den valgte inflation (forenklingen<!-- teknisk --> `udland_svensk_real_vaekst`<!-- /teknisk -->).

Hvert boligkort viser, hvilket prisforløb boligen bruger ("Følger inflationen" eller "Historisk for
området") med en forklaring. Fremtidige friværdier vises afrundet til hele tusinder.

**Salg og flytning (014c<!-- teknisk -->, `regler/boligsalg.py`<!-- /teknisk -->)**: En bolig kan sælges i et
valgt år. Salget sker ved salgsårets udgang. Lånene indfries, og den indefrosne gæld forfalder (ESL § 59).
Provenuet er salgsprisen minus salgsomkostningerne, restgælden og den indefrosne gæld:
- Salgsprisen er som standard boligens værdi det år.
- Salgsomkostningerne er som standard en andel af prisen fra registret (Bolius' typiske niveau).
- Borgeren kan skrive sine egne beløb.

Provenuet sættes ind på opsparingen året efter, i udbetalingen (standard) eller urørt, som for opsparing
(013). Det er likvid formue og tæller med i ældrecheckens formuegrænse. Gevinsten ved salg af en
helårsbolig er skattefri (ejendomsavancebeskatningsloven § 8). Gevinst på en fritidsbolig er ikke
regnet med og vises som forbehold.

Bagefter kan borgeren:
- **købe en ny bolig**: den står i listen med købsår, og købsprisen plus tinglysningsafgift af skøde og
  pant minus nye lån trækkes fra opsparingen i købsåret. Den nye bolig har ikke 1998-nedslaget.
- **leje**: huslejen er en boligudgift, og der kan være boligydelse (014f, herunder).
- **ingen af delene.**

Den indefrosne gæld ved salget regnes på forhånd uden pensionistnedslagets loft på årets indefrysning
(forenklingen<!-- teknisk --> `salg_indefrosset_forud`<!-- /teknisk -->).

**Lejebolig og boligydelse (014f<!-- teknisk -->, `regler/boligydelse.py`<!-- /teknisk -->)**: En lejer angiver
huslejen pr. måned uden varme, vand og el og boligens areal, eller lejer efter et salg. Fra det år, husstanden
får folkepension, regnes boligydelse efter lov om individuel boligstøtte (LBK nr. 995 af 1. juli 2025):
- Boligudgiften er huslejen, for højst 65 m² for én og 20 m² mere for hver ekstra person (§ 12, stk. 2), og
  højst registrets loft (§ 14).
- Ydelsen er 75 % af boligudgiften plus et tillæg minus 22,5 % af husstandsindkomsten over en grænse
  (§ 21, stk. 1). Borgeren betaler selv mindst 11 % af indkomsten og mindst et fast beløb (stk. 2). Der er et
  loft (§ 23), beløbet er deleligt med 12 (§ 24), og under et minimum udbetales intet (§ 33).
- Husstandsindkomsten er personlig indkomst, positiv kapitalindkomst og aktieindkomst for husstanden uden
  ældrecheck og mediecheck (§ 8, stk. 1) plus et formuetillæg på 10 % og 20 % af den likvide formue over
  to grænser (§ 8 a).
- Ydelsen er skattefri (ligningsloven § 7 F) og en indtægt i det faste beløb (kortet "Boligydelse"). Derfor
  ser "Find bedste plan" også på den. Et par deler den efter andelen af huslejen.

Satserne står i registret (`boligydelse.*`). Boligsikring før folkepensionen og boligydelse som lån til
ejere (§ 31) er ikke regnet med og vises som forudsætning. Forenklinger<!-- teknisk -->
`boligydelse_husleje_uden_forbrug` og `boligydelse_formue_likvid`<!-- /teknisk -->: huslejen uden tillæg
for vand og vedligeholdelse, og formuen er den likvide formue.

**Lån i friværdien (014d<!-- teknisk -->, `laan.py`, `nedsparingsplan`<!-- /teknisk -->)**: En ejer kan låne
i friværdien på to måder:
- **Tillægslån**: et nyt lån (fast, variabelt eller afdragsfrit) med et beløb i dagens kroner og et
  optagelsesår. Lånet starter i det år, og ydelsen er en boligudgift som for andre lån. Al gæld i boligen
  må ikke komme over 80 % af værdien for en helårsbolig og 75 % for en fritidsbolig (realkreditloven § 5).
- **Nedsparingslån**: banken udbetaler et beløb om året i et antal år. Der betales intet undervejs.
  Renter og bidrag lægges til gælden én gang om året, og gælden indfries ved salg. Gælden med renterne må
  ikke komme over 60 % af værdien i noget år (typisk grænse i bankerne).

Pengene minus tinglysningsafgiften af pantet sættes ind på opsparingen i det år, de udbetales. Borgeren
vælger, om de bruges i det faste beløb (standard) eller står urørt, som for opsparing (013). Renter og
bidrag er renteudgifter med fradrag i det år, de betales eller lægges til gælden (ligningsloven § 5,
stk. 1). Grænserne regnes mod boligens forventede værdi. Et lån over grænsen afvises ved lånets felt.
Boligkortet viser "Penge fra lån" og "Renter lagt til gælden". Gebyrer, kurtage og kursskæring er ikke
regnet med (forenklingen<!-- teknisk --> `frivaerdilaan_uden_gebyrer`<!-- /teknisk -->). Bankens
kreditvurdering vises som forudsætning.

**Andelsbolig (014h)**: En andelshaver angiver andelens værdi og boligafgiften pr. måned.
- Andelshaveren betaler ikke ejendomsværdiskat. Foreningen betaler grundskylden, og den ligger i boligafgiften
  (Skatteministeriet). Der er derfor ingen boligskat, nedslag, skatterabat eller indefrysning.
- Boligafgiften er en boligudgift uden fradrag. Den følger inflationen.
- Andelens pris har et loft (andelsboligloven § 5), og foreningen fastsætter værdien. Værdien følger derfor
  inflationen, også når historisk prisudvikling er valgt (forenklingen<!-- teknisk --> `andel_foelger_inflation`<!-- /teknisk -->).
- Lån i andelen er banklån med fradrag for renterne. Et tillægslån (014d) kan optages uden belåningsgrænse, for
  loven har ingen. Pantafgiften er som for andre lån. Nedsparingslån kan ikke vælges.
- Ved salg er gevinsten skattefri (ejendomsavancebeskatningsloven § 8, stk. 3). Salgsomkostningerne er 0 kr.,
  medmindre borgeren skriver andet. Ved køb af en andel er der ingen skødeafgift.
- Andelen tæller ikke som likvid formue i ældrechecken (lov om social pension § 14 b, stk. 2).
- Boligydelse til andelshavere gives som lån (lov om individuel boligstøtte § 31). Den er ikke regnet med og
  vises som forbehold sammen med foreningens økonomi.

**Lånestrategier (014i)**: Under "Dine boliger" kan borgeren sammenligne måder at bruge lånet i helårsboligen på.
Strategierne regnes med borgerens nuværende plan. "Anvend" lægger strategien ind, og så finder "Find bedste plan"
pensionsplanen igen.
- **Behold lånene** er sammenligningsgrundlaget.
- **Afdragsfri fra pension**: lånet lægges om det år, borgeren går på pension. Det nye lån har samme restgæld,
  rente og bidrag, en løbetid på højst 30 år og højst 10 års afdragsfrihed (lov om realkreditlån §§ 3 og 5).
  Al gæld skal være inden for 80 % af værdien. Gebyrer og kurtage er ikke med (forenklingen<!-- teknisk -->
  `omlaegning_uden_omkostninger`<!-- /teknisk -->).
- **Nedsparing i friværdien**: et nedsparingslån (014d) med det nuværende låns rente og bidrag, i trin for beløb
  og startår.
- **Indfri med frie midler**: bankopsparing betaler af på lånet nu, de dyreste lån først. Det kan give
  ældrecheck, fordi den likvide formue falder.

Målet er det faste beløb efter skat og boligudgifter. En strategi må ikke give en dybere negativ buffer. Den er
robust, når gælden holder sig under grænsen (80 %, eller 60 % med nedsparing) i det lave prisforløb. Den bedste
robuste strategi er markeret. Strategierne og søgetrinene står i<!-- teknisk --> `boligstrategier.toml`<!-- /teknisk --> registret.
Det er information, ikke rådgivning: et nyt lån eller en omlægning kræver godkendelse hos realkreditinstituttet
eller banken.

Boligskatterne, ydelsen på lånene, huslejen og boligafgiften ændrer **ikke** hovedtallet. Det er stadig det faste beløb efter skat. Et salg eller et lån i friværdien kan ændre det, når pengene bruges i udbetalingen, og boligydelsen hæver det. Under hovedtallet står
"heraf til bolig" og "tilbage efter boligudgifter" for det første år med det faste beløb. Boligerne har deres
egen sektion med to diagrammer (boligudgift pr. måned og friværdi og gæld) og et kort pr. bolig med hele
opdelingen pr. måned og år for år. Friværdien tæller ikke som likvid
formue.

---

## 7. Par og husstand

Med en partner som fuld profil regnes begge personer<!-- teknisk --> (`beregn_husstand` i [`husstand.py`](../src/pensionskerne/husstand.py))<!-- /teknisk -->. De påvirker hinanden efter loven:

| Kobling | Hjemmel |
|---|---|
| Pensionstillæg og tillægsprocent af parrets samlede indtægtsgrundlag. Partnerens AM-pligtige arbejdsindkomst indgår ikke | Lov om social pension § 29 |
| Ældrechecken ser på husstandens samlede likvide formue, også begges buffer og opsparing | § 72 d, stk. 2 |
| Gifte: uudnyttet personfradrag og bundfradrag for kapitalindkomst overføres | PSL § 10, stk. 3, og § 7, stk. 5 |
| Gifte: uudnyttet progressionsgrænse for aktieindkomst | PSL § 8 a, stk. 4 |

Gifte og samlevende behandles ens af ydelserne. Kun gifte får skatteoverførslerne.

**Fastpunkt**: Partneren regnes først uden kendskab til borgeren. Derefter regnes skiftevis borgeren med
partnerens tal og partneren med borgerens, til begges resultater er uændrede, højst 6 runder, ellers med en
advarsel<!-- teknisk --> (`HUSSTAND_MAKS_ITERATIONER`, `HUSSTAND_IKKE_KONVERGERET`)<!-- /teknisk -->.

**Hver for sig** (037): hver person har sin egen fordeling over tid, sit eget afkast og sit eget grundlag
(branchestandard eller egne forventninger). Inflationen er husstandens, så dagens kroner betyder det samme
for begge, og beløbene kan lægges sammen. Har de forskellige grundlag, er inflationen ikke helt den samme,
fordi branchestandarden har sin egen (afsnit 8). Det står ved hovedtallet.

**Fanen Samlet** viser summen af begges faste beløb pr. kalenderår. Der lægges kun sammen, intet regnes
om.

**Partneren som overslag** (uden fuld profil): partnerens fødselsdato og øvrige indkomst bruges kun i
indtægtsgrundlaget og til tillægsreglen, og partnerens opsparing kun i husstandens formue
(ældrechecken).

---

## 8. Prognose som pensionsselskaberne (branchestandard)

Som udgangspunkt regner løsningen **som pensionsselskaberne**: efter Forsikring & Pensions *Henstilling om
pensionsprognoser* (LP-information 20/20) med Rådet for Afkastforventningers forudsætninger. Borgeren kan
i stedet vælge egne forventninger i guiden eller skifte ved hovedtallet. Henstillingen er en
branchestandard, ikke lov.

Metoden er beskrevet i detaljer i projektets dokumentation<!-- teknisk --> ([`docs/branchestandard-metode.md`](branchestandard-metode.md))<!-- /teknisk -->. Kort:

1. **Portefølje pr. ordning**: en blanding af globale aktier og obligationer. Aktieandelen følger
   registrets standardprofil efter år til pension (nedtrapning mod pensionsalderen). Der skønnes ikke ud fra
   selskabets prognose (en forenkling, M1<!-- teknisk -->, `branchestandard.standardprofil`, `branchestandard_standardprofil`<!-- /teknisk -->).
2. **μ og σ** for porteføljen af Rådets forventede afkast, investeringsomkostninger, standardafvigelser og
   korrelationer for år 1–5, 6–10 og 11+. Investeringsomkostningerne trækkes fra afkastet. En fast
   administrationsomkostning i kroner trækkes ikke (en forenkling, M4<!-- teknisk -->, `branchestandard_uden_administrationsomkostning`<!-- /teknisk -->).
3. **Trin 1–2**<!-- teknisk --> (`prognose.py`)<!-- /teknisk -->: middelværdi og varians af depotet fremregnes rekursivt (henstillingens
   appendix 1), og 5 %- og 95 %-fraktilerne findes med en log-normal approksimation. Det giver tre
   afkaststier pr. ordning: højt, forventet og lavt. Implementeringen genskaber henstillingens
   taleksempel (bilag 2) med en nøjagtighed på 10⁻⁹<!-- teknisk --> (`tests/golden/test_branchestandard_bilag2.py`)<!-- /teknisk -->.
4. **Trin 3**: stierne omregnes til afkast efter PAL-skat, og den almindelige fremskrivning (afsnit 6) køres
   tre gange med ordningens forløb. Skat, ydelser og udjævning er de samme.
5. **Inflation og regulering**: Rådets langsigtede inflation for hele forløbet (en forenkling<!-- teknisk -->, `branchestandard_en_inflation`<!-- /teknisk -->).
6. **Bufferen og opsparing uden for pension** er ikke omfattet af henstillingen (035c). Uden et eget afkast
   vokser de med Rådets langsigtede afkast for obligationer efter investeringsomkostninger og PAL-skat<!-- teknisk -->
   (registerposten `branchestandard.buffer_aktivklasse`, status sekundær)<!-- /teknisk -->, det samme i alle tre forløb.
   Borgeren får det at vide ved beløbet, når der er noget i bufferen. Har borgeren selv angivet et afkast,
   vokser de med det (en forenkling<!-- teknisk -->, `branchestandard_opsparing_fast_afkast`<!-- /teknisk -->).

Hovedtallet er udbetalingen ved forventet afkast. Højt og lavt afkast vises som et spænd ved hovedtallet.
Udbetalingen ved lavt afkast er beløbet efter skat, når 5 %-**forløbet** regnes igennem. Det er ikke
5 %-fraktilen af beløbet efter skat, fordi skat og modregning ikke er lineære.

---

## 9. "Find bedste plan" (optimering)

Optimeringen<!-- teknisk --> ([`optimering.py`](../src/pensionskerne/optimering.py))<!-- /teknisk --> søger den plan, der giver det **højeste faste
beløb hele perioden**. Det er en søgning over kernens egne, fulde beregninger med skat og modregning
(Princip I). Der er ingen tilfældighed. Samme input giver altid samme forslag.

- **Mål**: Planen med det **højeste** faste beløb, som borgeren kan regne med hvert år fra
  pensionsalderen (stopalderen med løn, ellers folkepensionsalderen), i dagens kroner. For hver plan, der
  afprøves, er det faste beløb niveauet i det år, hvor det udjævnede beløb er lavest (det samme som
  hovedtallet, afsnit 6.7). Søgningen gør dette laveste år så højt som muligt (maksimin). Den maksimerer
  altså ikke gennemsnittet eller summen. Det ville belønne planer med få gode og mange dårlige år.
  Giver to planer samme beløb, vinder den med det fladeste forløb.
  Med boliger er målet beløbet **tilbage efter boligskat** i hvert år, fordi pensionistnedslaget i
  ejendomsværdiskatten aftrappes med indkomsten (afsnit 6.9). Værnene nedenfor bruger stadig det faste
  beløb.
- **Søgerum**: startalder pr. ordning (fra pensionsalderen, dog tidligst den lovlige alder, til
  folkepensionsalderen plus den maksimale opsættelse), ratepensionens varighed, folkepensionens opsættelse
  og kapitalpensionens form (engangsbeløb, portioner over 2–20 år, omlægning til ratepension over 10–30 år
  eller livrente, ikke når afgiften er betalt). Alle grænser fra registret. En ordning, der allerede
  udbetaler, flyttes ikke. Engangsbeløb udbetalt direkte flyttes ikke.
- **Værn** mod forslag, der ser bedre ud, men er værre at leve af (fra den tidligere løsning): det faste
  beløb mindst 70 % af udgangspunktets, laveste rå udbetaling mindst 97 % af udgangspunktets, ikke flere
  år med lav rå udbetaling (under 85 % af det faste beløb) og regler for bufferen.
- **Søgning**: udtømmende, hvis søgerummet er lille nok, ellers koordinatsøgning fra flere startpunkter,
  højst 1.500 beregninger.
- **I brugerfladen** (036) søges der automatisk efter første beregning, og den bedste plan vises som
  hovedtallet. Borgeren kan skifte til sin egen plan. En statuslinje siger altid, om det viste er den
  bedste plan. Ændres planen, regnes tallene med det samme, men der søges først igen, når borgeren beder om
  det.

---

## 10. Øvrige beregninger

Alle er almindelige kald af kernen med ændret input. Ingen har egne regler.

### 10.1 Usikkerhed (018 og 019)

Tabellen "Hvis afkast, inflation eller levetid bliver anderledes" står altid fremme under skyderne for
afkast og inflation. Den regner hovedtallet med afkast ±1
procentpoint, inflation ±0,5 procentpoint (hver for sig og sammen, ingen sats under 0) og planens slutning
5 år før og efter borgerens valg (standard 85 og 95 år, 040). Livrentens ydelse ændres ikke af
levetidsscenarierne, fordi selskabet fastsætter den. Med branchestandarden vises kun levetiden, fordi
branchestandarden har sit eget spænd (afsnit 8). For et par flyttes partnerens afkast med samme forskel
(037), og partnerens planslutning flyttes lige så mange år fra partnerens egen (040). Under tabellen står
indkomsten fra folkepension, ATP og livrente i året efter planens slutning.

(Rækkerne "Dårlige år først" og "Gode år først" er fjernet 2026-11-23. De viste kun niveauet de første år,
som gode år ikke kan hæve, fordi udjævningen ikke låner. Afkast pr. år (feature 023a) er bevaret i kernen.)

### 10.2 "Hvornår kan jeg stoppe?" (017)

*Skjult i brugerfladen fra 2026-11-24 for at forenkle. Beregningen er bevaret og kan vises igen.*

Kræver løn. Afprøver hver stopalder fra i dag til folkepensionsalderen med den nuværende plan og viser
den tidligste, hvor hovedtallet når det ønskede beløb, ellers den bedste. Alle aldre afprøves.

### 10.3 "Hvor skal næste krone hen?" (021)

*Skjult i brugerfladen fra 2026-11-24 for at forenkle. Beregningen er bevaret og kan vises igen.*

Kræver løn. Sammenligner et ekstra årligt beløb fra lønnen til ratepension, aldersopsparing,
aktiesparekonto og opsparing i banken, hver med en fuld beregning. Ratepensionen får beløbet før skat,
de andre det, ratepensionen koster efter skat, så lønnen efter skat falder lige meget. Målet er det faste
beløb **i gennemsnit** fra stopalderen (for et par summen af begges), fordi hovedtallet (minimum) ville
favorisere likvid opsparing.

### 10.4 Forsikringer efter skat (034<!-- teknisk -->, `forsikring.py`<!-- /teknisk -->)

Beløbene er rapportens udbetaling i dag. Skatten afhænger af skattekoden:

| Kode | Behandling |
|---|---|
| F | Skatte- og afgiftsfri. Beløbet vises uændret |
| A | Afgift efter registret (status sekundær<!-- teknisk -->, `forsikring.afgift`<!-- /teknisk -->) |
| S, til borgeren (tab af arbejdsevne) | Regnes som årets eneste personlige indkomst, uden AM-bidrag, med borgerens kommune |
| S, til efterladte | Regnes ikke. Skatten afhænger af modtagerens indkomst, som er ukendt |

Forsikringerne indgår ikke i det faste beløb.

### 10.5 Ung: rente-på-rente (U08<!-- teknisk -->, `opsparing.py`<!-- /teknisk -->)

Siden `/ung/` er for borgere på højst 35 år, født fra 1971. Fra 2026-12-09 er rente-på-rente afsnittet "Spar
ekstra op" på siden "Din fremtid på 2 minutter" (U01). Beløbet er den ekstra opsparing, og samme beløb giver, hvor
meget mere borgeren får om måneden som pensionist. Borgeren skriver et beløb om måneden og sit
fødselsår og -måned. Beløbet lægges ind sidst i hver måned, og opsparingen vokser hver måned med
(1 + r)^(1/12) − 1, hvor r er årets reale afkast. Afkastet er pensionsopsparingens afkast efter
omkostninger og PAL-skat som i branchestandarden (afsnit 8), med livscyklus frem mod horisonten, og
trukket fra Rådets inflation. Alle beløb er i dagens kroner og før skat ved udbetaling.

Borgeren kan skrive det beløb, der allerede er sparet op, uden at angive hvor (produktejer 2026-12-09).
Beløbet står i opsparingen fra i dag, tæller med i det, borgeren selv har sparet op, og vokser med samme
afkast som den ekstra opsparing. Det indgår også i sammenligningerne og i tabellen over bank, obligationer og
aktier. Hvordan pengene faktisk beskattes, afhænger af, hvor de står (forenkling<!-- teknisk --> `ung_startsaldo_som_ekstra`<!-- /teknisk -->).
Hvor meget mere borgeren får om måneden som pensionist, regnes af både det
månedlige beløb og det, der allerede er sparet op (produktejer 2026-12-12). Begge lægges i
pensionsdepotet og udbetales med resten af pensionen; teksten på siden siger, hvad der tæller med.

Horisonten er som standard folkepensionsalderen for borgerens halvårgang. Den vedtagne alder har
forrang. Ellers bruges den forventede alder med gældende indeksering (DREAM) eller Pensionskommissionens
forslag (BM's faktaark), begge med status sekundær<!-- teknisk --> i `ung.toml`<!-- /teknisk -->.
Tidligste udbetaling, en alder eller 5 eller 10 år kan vælges.

De faste sammenligninger regnes med kernen: afkastet i kroner, prisen for at vente ti år med at starte,
de første ti år alene, værdien af én krone i dag og et halvt procentpoint højere omkostninger.
Sammenligningen af bank, obligationer, halvt af hver og aktier bruger Rådets afkast før skat og
omkostninger. Bankrenten er en
antagelse, som borgeren kan ændre. Afkastet er fordelt jævnt på årets måneder (forenkling).

### 10.6 Hvis en af jer dør (022<!-- teknisk -->, `efterladte.py`<!-- /teknisk -->)

Kun for par, hvor begge har en fuld profil. Den ene dør 1. januar i det år, borgeren vælger. Standardalderen
er alderen i dag plus middellevetiden fra registrets tabel til ventetillægget, rundet op til hele år. Den
efterlevende regnes som før til og med året før og som enlig fra dødsåret:

- Folkepension med enlig-satser (LSP § 39, stk. 5 og § 49). Ingen overførsel af personfradrag fra dødsåret
  (PSL § 10, stk. 3). Dødsboskatteloven § 63 tillader det i dødsåret, men kernen er forsigtig.
- Efterlevelsespension, når begge får social pension (LSP § 48, også samlevere): 3 måneder med begges
  pension. Kernen regner i hele år: 3/12 × (afdødes sociale pension + egen som par − egen som enlig).
- Afdødes rater fortsætter som planlagt, og livrenten kun med en oplyst dækning (procent i et antal år
  eller livet ud). Begge er personlig indkomst (PBL § 20, stk. 1, nr. 1–2).
- Kapitalpension, der ikke er udbetalt, kommer i bufferen med 40 % afgift (PBL § 25, stk. 1, nr. 6), og
  aldersopsparing skattefrit (§ 25 A). En ægtefælle arver også afdødes opsparing uden for pension og
  boligandel med boligskattegælden (BAL § 3, stk. 1, litra a; ESL § 60, stk. 1). En samlever arver kun de
  pensioner, samleveren er indsat til, og betaler boafgift af kapitalpensionen over bundfradraget
  (BAL § 1). Bundfradraget har status sekundær.
- Hovedtallets faste beløb står uændret til og med året før. Fra dødsåret lægges en ny plan med det, der er
  tilbage i bufferen, og arven.

Svaret er det faste beløb før og efter for den efterlevende og de vigtigste ændringer. Efter kan være
højere end før, fordi afdødes pensioner kommer oveni. ATP Livslang Pension ophører, og kommunens
efterlevelseshjælp er ikke med (forenklinger).

### 10.7 Scenarier og "Hvad hvis …?" (043a<!-- teknisk -->, `sammenligning.py`<!-- /teknisk -->)

Borgeren kan gemme op til tre planer som scenarier (A, B og C). Et scenarie er alle borgerens svar og valg, som de
var, da det blev gemt. Det regnes én gang af kernen og ændrer sig ikke, når planen ændres bagefter. Scenarierne kan
gemmes i den krypterede fil (afsnit 2.5) og regnes da om med reglerne for i år, når filen åbnes.

For hver plan regner kernen nøgletal i dagens kroner:

- det faste beløb pr. måned efter skat (som hovedtallet, afsnit 6.7) og beløbet år for år;
- første og sidste år i udjævningen;
- skat (indkomstskat og skat af opsparing) fra beregningens første år til planens slutning;
- folkepension og pensionstillæg før skat i samme periode;
- opsparing uden for pension ved planens slutning;
- det faste beløb ved lavt afkast: branchestandardens lave forløb (afsnit 8) eller, med egne forventninger,
  afkastet 1 procentpoint lavere (som 10.1).

Forskellen mellem to planer er B minus A for hvert nøgletal og regnes i kernen, ikke på skærmen. Den er 0 for en
plan sammenlignet med sig selv og skifter fortegn, når A og B byttes om<!-- teknisk --> (egenskabstest i
`tests/golden/test_sammenligning.py`)<!-- /teknisk -->. Tabellen side om side markerer den bedste værdi i hver række.
Det er information, ikke en anbefaling.

"Hvad hvis …?"-knapperne ændrer én ting i planen: stopalderen ét år senere eller tidligere (kun med løn),
folkepensionen udskudt ét år mere, eller lavt afkast. Planen før gemmes som scenarie, hvis den ikke er gemt.
Lavt afkast gemmes som et scenarie ved siden af, fordi det er en risiko og ikke et valg. En ændring, som kernens
validering afviser, kan ikke vælges, og borgeren får grunden at vide. Stopalderen kan ikke ligge før i år.

Skriver borgeren sit behov om måneden efter skat, sammenlignes behovet år for år med det faste beløb
ved lavt afkast. Mangler der penge, vises det første år og den største mangel. Et år regnes som dækket ved højst
en halv krones afvigelse.

---

## 11. Fra resultat til skærm

Visningen<!-- teknisk --> ([`visning.py`](../src/pensionsoverblik/visning.py))<!-- /teknisk --> laver kernens resultat om til visningen. Det er **ren
omformatering**: kilder grupperes i kort, årsbeløb divideres med 12, og der ganges med kernens
realfaktor. Der beregnes ingen skat, ydelser eller satser.

- **Afrunding**: hovedtal og månedsbeløb til nærmeste 100 kr. Tabeller viser hele kroner.
- **Dagens eller årets kroner**: grafen kan vise begge. Hovedtallet er altid i dagens kroner.
- **Forklaringer på tre niveauer** (020): hvert tal har en forklaring fra et katalog af tekster<!-- teknisk -->
  ([`forklaringer.toml`](../src/pensionsoverblik/forklaringer.toml))<!-- /teknisk -->, fra kort (niveau 1) til fuld
  metode med paragraffer (niveau 3). Kataloget indeholder kun ord og pladsholdere, aldrig borgerens tal.
  Tallene sættes ind fra beregningen.
- **"Sådan har vi regnet"**: år for år og de satser, der er brugt, med kilde og status.
- **Metodesiden** ("Sådan regner PensionsAnalytikeren"): hele kataloget, alle forenklinger og hele
  registret for satsåret.
- **Eksport** (020d): hele beregningen som JSON og år for år som CSV.

---

## 12. Kvalitetssikring

### 12.1 Udviklingsproces

Hver ændring følger Spec Kit: spec med afklaringer, test først, implementering. Krav, beslutninger og
fund står pr. feature i projektets specifikationer<!-- teknisk --> (`specs/NNN-*/`)<!-- /teknisk -->. Afvigelser fra loven og fra den tidligere løsning står i
domænegrundlaget. En ændring af en golden case kræver en begrundelse (Princip IV).

Processen, testene og udgivelsen er beskrevet i detaljer i udviklingsmetoden ("Sådan udvikles
løsningen")<!-- teknisk --> ([udviklingsmetode.md](udviklingsmetode.md))<!-- /teknisk -->.

### 12.2 Test

Ca. 1.700 almindelige tests og 270 browsertests<!-- teknisk --> (`uv run pytest` og `uv run pytest -m browser`)<!-- /teknisk -->:

| Type | Indhold |
|---|---|
| Golden cases<!-- teknisk --> (`tests/golden/`)<!-- /teknisk --> | Facit-tal pr. regel og forløb (skat, folkepension, ydelser, opsat pension, ordninger, udjævning, buffer, husstand, løn, opsparing, branchestandard, forsikring m.fl.). Fx G-02/G-03 (mellem- og topskat), G-40–G-43 (tillægsprocent og ældrecheck), FP-1 (folkepensionsalder), VT-1 (ventetillæg) |
| Regler<!-- teknisk --> (`tests/regler/`)<!-- /teknisk --> | Hver regelfunktion for sig |
| Egenskaber<!-- teknisk --> (`tests/egenskaber/`)<!-- /teknisk --> | Invarianter for vilkårligt input: skat mellem 0 og indkomsten, monoton skat og marginalskat under loftet, pensionstillæg aftagende, tillægsprocent heltal 0–100 |
| Differentialtest<!-- teknisk --> (`tests/differential/`)<!-- /teknisk --> | Mod den tidligere løsning <!-- teknisk -->(`legacy/engine.py`)<!-- /teknisk -->: samme tal, hvor reglen er uændret, og kun de kendte afvigelser (A1) ellers |
| Register<!-- teknisk --> (`tests/register/`)<!-- /teknisk --> | Ingen tal i reglerne, forenklingerne, format og regulering |
| Kontrakt<!-- teknisk --> (`tests/kontrakt/`)<!-- /teknisk --> | Ingen AI, kun tilladte pakker, inputvalidering |
| App og PDF<!-- teknisk --> (`tests/app/`)<!-- /teknisk --> | Oversættelse, visning, PDF-parser på syntetiske rapporter (også med layoutvarianter og fejl) |
| Browser<!-- teknisk --> (`tests/browser/`)<!-- /teknisk --> | Den byggede side i Chromium: hele forløb, Pyodide giver samme tal som CPython, intet netværk, tilgængelighed (axe-core, WCAG 2.2 AA) og 360 px bredde |

### 12.3 Udgivelse

GitHub Actions<!-- teknisk --> (`.github/workflows/pages.yml`)<!-- /teknisk --> kører ved hver ændring på `main`: alle almindelige tests,
build af siden, alle browsertests og først derefter udgivelse. Fejler en test, udgives intet.

---

## 13. Forenklinger, begrænsninger og kendte afvigelser

### 13.1 Forenklinger

Forenklingsregistret<!-- teknisk --> ([`forenklinger.toml`](../src/pensionskerne/register/forenklinger.toml))<!-- /teknisk --> har 51
forenklinger med begrundelse og betydning for resultatet. Seks gælder altid, de øvrige kun i de år,
kernen markerer dem, og de vises ved resultatet. Blandt de vigtigste:

- skatten fordeles forholdsmæssigt på kilderne (kun visning, summen er rigtig),
- bufferen beskattes som kapitalindkomst (bank og obligationer),
- negativ kapitalindkomst giver intet fradrag,
- ét afkast for alle år (med egne forventninger),
- løn: pensionsindbetalingen regnes som arbejdsgiverordning, og procenterne regnes af hele bruttolønnen,
- husstand: partnerens løn kendes ikke, og manglende år for partnerens indkomst tager det nærmeste år,
- lavere afgift for kapitalpension oprettet før 1980 er ikke modelleret,
- opsparing: hele aktieafkastet regnes som kursgevinst, og de hidtidige indskud på aktiesparekontoen regnes
  lig saldoen,
- prognose: livrenten følger det forventede afkast, branchestandarden har én inflation, opsparing uden for
  pension følger det faste afkast, aktieandelen er en standardprofil, og der trækkes ingen fast
  administrationsomkostning (de to sidste fra M1 og M4).

<!-- teknisk -->

Id'erne i registret: `skat_fordelt_paa_kilder`, `afkast_som_kapitalindkomst`, `ingen_renteudgifter`,
`samme_afkast_hvert_aar`, `pensionsindbetaling_som_arbejdsgiverordning`, `pensionsprocent_af_bruttoloen`,
`partnerens_loen_ukendt`, `partnerindkomst_naermeste_aar`, `kapitalpension_foer_1980`,
`aktieafkast_som_kursgevinst`, `ask_indskud_lig_saldo`, `livsvarig_uden_aarets_afkast`,
`branchestandard_en_inflation`, `branchestandard_opsparing_fast_afkast`, `branchestandard_standardprofil`,
`branchestandard_uden_administrationsomkostning`.

<!-- /teknisk -->

### 13.2 Ikke modelleret

- Personer født før 1.7.1955 (afvises).
- Livsvarig pension påbegyndt før folkepensionsalderen (reduceret ydelse). Rapportens tal antages at
  afspejle det.
- Opsat folkepension som forhøjet tillæg i 10 år eller engangsbeløb (kun livsvarigt tillæg).
  750-timers-kravet kontrolleres ikke (der gives en advarsel).
- Aktieudbytte, tab og negativt afkast fremføres ikke.
- Arbejdsindkomst efter folkepensionsalderen ud over en evt. deltidsløn.
- Engangsydelser som engangschecken i 2026.
- Den præcise kontoteknik hos selskaberne (gennemsnitsrente, garantier, bonus). Livrentens ydelse er
  kernens annuitet over horisonten, ikke selskabets.

### 13.3 Kendte afvigelser og fund ved denne gennemgang

| # | Fund | Betydning | Status |
|---|---|---|---|
| M1 | **Aktieandelen kalibreres ikke.** Spec 035 og forklaringen på niveau 3 sagde, at aktieandelen er "et skøn kalibreret mod selskabets prognose". Kernen kan modtage en aktieandel pr. ordning<!-- teknisk --> (`Ordning.aktieandel`)<!-- /teknisk -->, men brugerfladen sætter den aldrig. Alle ordninger regnes med registrets standardprofil | Branchestandardens tal kan afvige fra selskabets prognose, hvis ordningen har en anden aktieandel | **Teksten rettet** (PR #47): forklaringen siger nu standardprofil, og en forenkling om det<!-- teknisk --> (`branchestandard_standardprofil`)<!-- /teknisk --> vises ved resultatet. Kalibreringen er en senere feature |
| M4 | **Ingen fast administrationsomkostning.** Spec 035 og metodebeskrivelsen for branchestandarden<!-- teknisk --> ([`branchestandard-metode.md`](branchestandard-metode.md))<!-- /teknisk --> beskrev, at et fast gebyr i kroner pr. år trækkes fra opsparingen. Kernen kan det<!-- teknisk --> (`Ordning.gebyr_pr_aar`)<!-- /teknisk -->, men feltet sættes aldrig og er 0. Rådets investeringsomkostninger er med | Branchestandardens tal er en anelse for høje i forhold til selskabernes, mest for små opsparinger | **Teksten rettet** (PR #47): en forenkling om det<!-- teknisk --> (`branchestandard_uden_administrationsomkostning`)<!-- /teknisk --> vises ved resultatet. Et gebyr kræver en sats med kilde i registret (Princip III) og er en senere feature |
| M5 | **Ingen Content-Security-Policy.** Siden satte ingen CSP | Et ekstra forsvarslag manglede | **Lukket** (PR #46): CSP i siden og en browsertest af den<!-- teknisk --> (`tests/browser/test_csp.py`)<!-- /teknisk -->. Den dækker siden, ikke workeren (afsnit 2.8) |
| M2 | To hjælpefunktioner fra den tidligere løsning ligger stadig i koden<!-- teknisk --> (`relevante_sider` og `fjern_cpr` i `tekst.py`; kommentaren nævner "tokens")<!-- /teknisk -->. De bruges kun af tests, ikke af importen | Ingen. Koden sender intet nogen steder (afsnit 2) | Kan fjernes |
| M3 | PDF-parseren er udledt af rigtige rapporter og PensionsInfos demorapport (2026). Et nyt layout hos PensionsInfo kan give manglende felter | Manglende felter giver bemærkninger og tomme felter i guiden, ikke forkerte tal uden bemærkning (afsnit 3.6) | Overvåges. Fejlrettet senest i PR #39 |

---

*Spørgsmål til metoden: se koden og testene, som dokumentet henviser til, eller specifikationen for den
feature, der indførte reglen<!-- teknisk --> (`specs/`)<!-- /teknisk -->.*
