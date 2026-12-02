# Plan: Bolig (014), del 014a – boligskatter

014a giver danske ejerboliger og sommerhuse i guiden og beregner ejendomsværdiskat, grundskyld,
nedslag, skatterabat og indefrysning år for år. Lån (014b), prisudvikling (014e), flere lande (014g)
og salg (014c) kommer bagefter, men datamodellen er bygget til dem fra start (FR-001).

## Teknisk tilgang

**Kernen** (`src/pensionskerne/`):
- `model.py`:
  - `Bolig(id, navn, land="DK", type, anvendelse, vaerdi, ejendomsvaerdi, grundvaerdi, kommune,
    erhvervet_foer_1998, ejerandel_dig, ejerandel_partner, skatterabat, indefrysning_aar,
    indefrosset_gaeld)`. `type` er "parcelhus", "raekkehus", "ejerlejlighed" eller "sommerhus".
    `anvendelse` er "helaar" eller "fritid".
  - `Pensionsprofil.boliger: tuple[Bolig, ...] = ()`. Boligerne er husstandens og ligger på
    hovedpersonens profil.
- `regler/ejendomsskat.py` (ny): rene funktioner.
  - `ejendomsvaerdiskat(grundlag, o)` (§ 22)
  - `nedslag_1998(...)` (§§ 23–24)
  - `pensionistnedslag(...)` (§§ 25–26), med indkomsten som parameter
  - `grundskyld(grundvaerdi, promille, o)`
  - `indefrysning(...)` (§ 51, bagatelgrænse)
  - Alle satser læses fra `Regelopslag`. Der står ingen tal i filen.
- `register/2026.toml`: `ejendom.*`, dvs. satser, grundbeløb, nedslag, § 26-grundbeløb,
  bagatelgrænse og rente på indefrysningslån, alle med kilde og status.
  `register/kommuner_2026.toml`: ny tabel `[grundskyld]` med 98 kommuner.
- `fremskrivning.py`: Efter årets indkomst beregnes boligskatterne pr. år i nominelle kroner.
  Pensionistnedslaget bruger årets indkomst efter § 26, også partnerens via `Partner.indkomst_pr_aar`.
  Resultatet lægges i nye felter på `Aarsresultat`: `boligskat`, `indefrosset` og `indefrosset_gaeld`.
  - **Hovedtallet og `disponibel` ændres ikke** (FR-007, SC-001).
  - Pensionistnedslagets aftrapning skal dog med i "Find bedste plan". Målet bliver det faste
    beløb fratrukket betalte boligskatter, men kun når der er boliger. Uden boliger er målet uændret.
  - Ægtefæller: ejendomsværdiskatten fordeles efter ejerandelen. Nedslaget i § 25 gives én gang pr.
    boligenhed med husstandens samlede indkomst (§ 26, 2. pkt.).
- Ny forenkling i `forenklinger.toml`: `bolig_vurdering_foelger_inflation` (014e kommer senere).
- `validering.py`: højst én helårsbolig, ejerandele mellem 0 og 100 % med en sum på højst 100 %, og
  danske beløb ≥ 0. Fejl peger på `boliger[<id>].<felt>`.

**App-laget** (`src/pensionsoverblik/`):
- `oversaet.py`: `boliger: [...]`, hvor ejerandele angives i %.
- `visning.py`: `boliger` pr. bolig og år:
  - værdi, skat, indefrosset og friværdi (her = værdi − indefrosset gæld, indtil 014b giver lån)
  - hovedtallets tillæg "Heraf til bolig" og "Tilbage efter boligudgifter" pr. måned
  - grænser til tidslinjen
- `katalog.py` og `forklaringer.toml`: emnerne `ejendomsvaerdiskat`, `grundskyld`,
  `pensionistnedslag`, `skatterabat_bolig` og `indefrysning`, på tre niveauer og uden tal i teksten.
  Advarsler: `BOLIG_RABAT_UKENDT` og `BOLIG_INDEFRYSNING_UKENDT`, når felterne er tomme (oplysning,
  ikke fejl).

**Brugerfladen** (`static/`):
- Egen side i guiden, ligesom "Opsparing": trinnet **"Bolig"** i fremdriften mellem "Opsparing" og
  "Forventninger", med overskriften "Dine boliger". Fremdriften bliver Om dig · Dine ordninger ·
  Opsparing · Bolig · Forventninger. Siden kan springes over og genbruger ordningernes kort og
  "Tilføj" med fokushåndtering (FR-014).
  - Trinnet får et nyt `data-trin`. Navigationen må ikke antage, at trinnene er nummereret i
    rækkefølge, og kode, der i dag tester `n === 5` for Forventninger, skal slå trinnet op ved navn.
  - Kortet pr. bolig er bygget, så 014b kan tilføje "Tilføj lån" med lån som underkort, uden at
    siden skal laves om.
  - Felter: type, anvendelse, navn, dit skøn over værdien, offentlig ejendomsværdi, grundværdi,
    kommune (forudfyldt), "Ejet siden før 1. juli 1998", ejerandel (dig/partner),
    skatterabat i kr. (valgfri) og indefrysning i år og samlet (valgfri).
  - Hjælpeteksterne fortæller, hvor tallene står: Vurderingsportalen og forskudsopgørelsen.
- Resultatet:
  - linjerne under hovedtallet
  - panelet "Dine boliger" under grafen
  - en række pr. bolig på tidslinjen efter ordningerne (kun visning, først trækbar i 014c)
- Gemt input (024): `boliger` i guidens JSON. Ældre filer uden boliger åbnes uændret.

## Konstitutionstjek

- I og III (lov): alle regler har kilder i research.md R001–R005. Satser uden primærkilde får status
  "sekundær" og blokerer merge, indtil T001 er færdig (FR-006).
- II (register): ingen tal i `regler/ejendomsskat.py` (`tests/register/test_ingen_litteraler.py`).
  Modelvalg ligger i koden: inflation, indtastet rabat, fremskrivning af indefrysningen.
- IV (test først): golden cases (SC-002), egenskabstest (skatten er aldrig negativ og stiger
  monotont med grundlaget), SC-001 og browsertest med axe.
- VI (én kerne): Pyodide og CPython regner ens.
- X (UX): trinnet kan springes over, ét spørgsmål ad gangen, 360/320 px.
- XI (persondata): intet forlader browseren. Vurderinger tastes ind og hentes ikke fra BBR.

## Risici

- **Grundskyld for alle kommuner**: Skatteministeriets tabel hentes dynamisk. Fallback er at taste
  2026-listen ind fra Vurderingsportalen eller skatteministeriets regneark og krydstjekke den.
- **Ændringer siden 2023**: ESL er læst i den oprindelige udgave. L 24 (2024/1) og senere ændringer
  skal tjekkes (T001).
- **Optimering**: At målet ændres med boliger, kan flytte forslag. Det dækkes af en golden case med
  en pensionist lige over § 26-grundbeløbet.
