# Implementation Plan: 022 Hvad hvis min partner dør?

**Branch**: `022-efterladte` | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md) | **Dato**: 2026-12-09

## Sammenfatning

Scenariet regner den efterlevende som enlig fra 1. januar i dødsåret X. Afdødes pensioner og opsparing går videre
efter loven (research R3–R5), og der er efterlevelsespension i 3 måneder (R1). Svaret er det faste beløb pr. måned
før og efter, i dagens kroner. Den efterlevende lægger en ny plan fra X. Hovedtallet før X ændres ikke, fordi ingen
planlægger efter et bestemt dødsår.

## Tekniske beslutninger

### Kerne (`pensionskerne`)

- **Ny funktion `efterladt(husstand, hvem, doedsaar, ...) -> Efterladt`** i et nyt modul `efterladte.py`. Funktionen
  tager den beregnede husstand (012) og bygger den efterlevendes profil fra X. `beregn` og `beregn_husstand` ændres kun
  i de felter, der er nævnt nedenfor.
- **Civilstand pr. år.** `Pensionsprofil.civilstand_fra: Mapping[int, Civilstand]` (kalenderår → civilstand, tom =
  uændret). `fremskrivning.py` slår civilstanden op pr. år. I dag beregnes `gift` og `aegtefaelle` én gang
  (linje 359–360). Fra X er den efterlevende enlig for både ydelser og skat (LSP § 29, § 49; PSL § 10, stk. 3).
- **Partneren slutter.** `Partner` udfyldes kun til og med X − 1 (indkomst, formue, kapitalindkomst og
  personfradrag). Afdødes personfradrag overføres ikke i dødsåret (clarify, forenkling
  `efterladt_intet_personfradrag_doedsaar`).
- **Saldo pr. ordning.** `Fremskrivning.saldo_primo: Mapping[str, Mapping[int, float]]` (ordnings-id → kalenderår →
  saldo 1. januar, nominelt). Kernen har saldierne i `saldo[ordning.id]` (fremskrivning.py:272), men giver dem ikke
  videre.
- **Afdødes ordninger fra X** (research R3, R4, R9):
  - Ratepension: den efterlevende får afdødes rater fra X efter afdødes plan, som personlig indkomst. En ny
    indkomstkilde af typen `efterladt_rate`. Forenkling `efterladt_rater_som_planlagt`.
  - Livrente: ophører, medmindre ordningen har dækning. Nyt felt `Ordning.efterlevende: Efterlevendedaekning | None`
    (`aar: int | None` med None = livsvarigt, og `procent`). Med dækning får den efterlevende `procent` × afdødes
    ydelse i `aar` år fra X, som personlig indkomst (kilde `efterladt_livrente`).
  - Kapitalpension: saldoen 1. januar X × (1 − `ordning.kapitalpension.afgift`). For samlevere trækkes desuden
    boafgift fra (se nedenfor). Beløbet går i bufferen ved X.
  - Aldersopsparing: saldoen 1. januar X, skattefri (PBL § 25 A), i bufferen ved X.
  - ATP: ophører (forenkling, besluttet 2026-10-27).
- **Afdødes frie opsparing** (formuen 1. januar X fra afdødes beregning): kun ægtefæller (clarify). Beløbet går i
  bufferen ved X.
- **Boafgift for samlevere** (BAL § 1, § 3, stk. 1, litra b): 15 % af kapitalpensionen efter pensionsafgiften, over
  bundfradraget. Satsen og bundfradraget skal i registret med kilde: `boafgift.sats` og `boafgift.bundfradrag`.
  Bundfradraget for 2026 slås op i skat.dk eller Skatteministeriets satser før T010.
- **Efterlevelsespension** (LSP § 48), når begge modtager social pension 1. januar X: et tillæg i år X på 3/12 ×
  (afdødes sociale pension i år X fra parberegningen + den efterlevendes egen sociale pension som par − den egen som
  enlig), dog mindst 0. Det er personlig indkomst. Kilde `efterlevelsespension`. Forenkling
  `efterlevelsespension_aarsbasis`.
- **Ny plan fra X.** Den efterlevendes beregning køres for hele perioden med ændringerne. Det faste beløb efter
  dødsfaldet er udjævningen af rækkerne fra X (`beregn_jaevn` på rækkerne fra X). Bufferen 1. januar X er bufferen fra
  parberegningen plus arven, lagt i `engangs_i_buffer[X]`. Så forudser planen ikke dødsfaldet.
  - **T001-spike (2026-12-09), afgjort: ingen ny beregningsdato.** `udjaevn` i `fremskrivning.py` udjævner i dag
    ikke årene før `jaevn_fra` (017). Bufferen samler dem op og sættes ind i `engangs_i_buffer[jaevn_fra]`. Den efterladte
    får et trin mere:
    - år før `jaevn_fra`: som i dag.
    - år fra `jaevn_fra` til X − 1: hovedtallets faste beløb pr. år (`Efterladtinput.fast_foer`, nominelt, fra
      parberegningens `jaevn`). Bufferen fører forskellen mellem årets disponible beløb og det faste beløb.
    - år fra X: `beregn_jaevn` på rækkerne fra X, med bufferen og arven i `engangs[X]`.
    - Er X ≤ `jaevn_fra` (dødsfald før pensionen), udjævnes der som i dag fra `jaevn_fra` med arven i bufferen.
    Kun `udjaevn` ændres. Bufferens fastpunkt (009) løber som før, fordi `fast_foer` er et fast input. Går bufferen
    under 0 før X (det sker kun, hvis den efterlevendes år før X afviger fra parberegningen), markeres det med en
    advarsel, og bufferen sættes til 0.
- **Input til kernen**: `Pensionsprofil.efterladt: Efterladtinput | None` med `doedsaar`, `arv: float` (nominelt i
  bufferen ved X), `indkomst_pr_aar: Mapping[int, Mapping[str, float]]` (kalenderår → kildetype → brutto personlig
  indkomst: `efterlevelsespension`, `efterladt_rate`, `efterladt_livrente`) og `fast_foer: Mapping[int, float]`.
  `efterladte.py` bygger det ud fra husstanden. `beregn` lægger kilderne på årene som personlig indkomst.
- **Boligen** (ESL § 60; 014k-kravet i spec FR):
  - Ægtefæller: afdødes ejerandel går til den efterlevende fra X. Boligskattegælden fortsætter (ESL § 60, stk. 1).
  - Samlevere: ejerandelen går ikke videre. Advarslen `EFTERLADT_SAMLEVER_BOLIG` siger, at det kræver testamente.
  - Svaret viser boligudgiften i år X og andelen af det faste beløb efter dødsfaldet.
- **Advarsler**: `EFTERLADT_SAMLEVER_TESTAMENTE` (samlevere arver ikke uden testamente) og
  `EFTERLADT_LIVRENTE_OPHOERER` (en livrente uden oplyst dækning).
- **Forenklinger** i `forenklinger.toml`: `efterladt_intet_personfradrag_doedsaar`, `efterlevelsespension_aarsbasis`,
  `efterladt_rater_som_planlagt`, `efterlevelseshjaelp_ikke_med` og `efterladt_atp_ophoerer`.

### Indgangslag (`pensionsoverblik/app.py`)

- `efterladt(guide_json, idag, hvem, alder) -> {foer, efter, boligudgift, aendringer[]}`:
  - `foer` og `efter` er det faste beløb pr. måned i dagens kroner (afrundet som hovedtallet).
  - `aendringer` er en liste af kode og beløb til forklaringen (US2).
- Standardalder: den forventede levealder for partneren. Registret har kun middellevetider til venteprocenten
  (`opsat.middellevetid_livsvarig`, tabel 16). Den bruges som "forventet levealder", i hele år afrundet op, med kilde.
  Det giver ingen ny sats.
- Guiden: `ordninger[].efterlevende` ("nej / X år / livsvarigt, Y %"). PDF-importen (003) aflæser det, hvis
  rapporten har det (T020 undersøger det, og ellers er det en manuel oplysning).

### Brugerflade

- Tabellen "Hvad hvis …" får rækken "Hvis din partner dør som X-årig" og "Hvis du dør som X-årig" med dit (eller
  partnerens) faste beløb før og efter, i dagens kroner, og et felt til alderen.
- Forklaringen (020) i tre niveauer: `efterladt` (niveau 1–2 uden tal; niveau 3 med paragrafferne).
- UX følger Princip X og `docs/ux/designretning.md`: rolig tone, ingen dramatik, og "efter" vises ikke i rødt.

## Konstitution

| Princip | Overholdt |
|---|---|
| II Satser i registret | Nye: `boafgift.sats` og `boafgift.bundfradrag` med kilde. Ingen tal i `regler/` |
| III Loven er facit | research R1–R9 med læste paragraffer |
| IV Test først | golden cases pr. lovregel før kode (tasks) |
| IX Afgrænsning | dødsfald i udlandet, særeje og testamenter er uden for scope (advarsel) |
| XI Ingen persondata til AI | ingen AI |

## Afhængigheder

- 012 (husstand), 018/019 (tabellen "Hvad hvis") og 013 (opsparing) er bygget.
- 015 Arv modtaget kan genbruge `engangs_i_buffer` som indgang for arv. Der laves ingen ny abstraktion nu.

## Risici

1. Ny plan fra X: afgjort i T001 (kun `udjaevn` ændres). Risikoen er nu, at bufferen før X afviger fra parberegningen.
2. `civilstand_fra` rører de centrale ydelses- og skatteberegninger. Hele suiten og differentialtesten mod legacy
   skal være grøn uden scenariet (en tom mapping ændrer intet).
3. Livrentens dækning i PensionsInfo-rapporten: ukendt format (T020).
