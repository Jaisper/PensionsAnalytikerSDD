# Plan: Scenarier og visualisering (043a)

Første del af 043 (se spec, Clarifications 2026-12-10): US1, US3, US4 og de "Hvad hvis"-knapper, der er én
ændring i svarene. 043b (søgnings-knapperne og US5 pengestrømmen) planlægges, når 043a er merget.

## Teknisk tilgang

**Kernen** (`src/pensionskerne/sammenligning.py`, ny):
- `Noegletal` (frossen): `fast_maaned` (det laveste faste beløb pr. måned efter skat i dagens kroner, uafrundet,
  som hovedtallet), `fra_alder`/`til_alder` og `foerste_aar`/`sidste_aar` (udjævningens første og sidste år),
  `pr_aar` (alder → årets faste beløb pr. måned, dagens kroner: spøgelseslinjen), `skat_i_alt` (indkomstskat og
  skat af opsparing fra i dag til planens slutning, dagens kroner), `folkepension_i_alt` (grundbeløb og
  pensionstillæg før skat, samme periode), `formue_slut` (opsparing uden for pension ved planens slutning, dagens
  kroner), `lav_maaned` og `lav_pr_aar` (samme ved lavt afkast, ellers `None`).
- `noegletal(res, lav=None)`: lavt afkast fra `res.prognose["lav"]` (branchestandarden, 035), ellers fra `lav`
  (egne antagelser: en beregning med afkastet 1 procentpoint lavere, som 018).
- `samlet(a, b)`: husstandens nøgletal (summer; år fra den tidligste til den seneste).
- `sammenlign(a, b) -> Forskel`: `b − a` for hvert nøgletal og pr. alder (FR-002). Rent og uden kernekald, så
  gemte scenarier ikke regnes om (FR-003). `sammenlign(a, a)` = 0 og `sammenlign(a, b)` = −`sammenlign(b, a)`.
- `daekning(n, behov_maaned) -> Daekning(daekket, mangler_maaned, fra_alder)`: det lave forløb (ellers det
  forventede) mod borgerens behov (US4, FR-006). `mangler_maaned` er den største mangel fra `fra_alder`.

**App-laget** (`src/pensionsoverblik/app.py`):
- `beregn` giver også `noegletal` ({dig, partner, samlet}) til forskellen i hero'en, uden ekstra beregning.
- `scenarie_tal(guide_json, idag, udfald)`: nøgletallene for et scenarie, med lavt afkast (`udfald="lav"` med
  branchestandarden: det lave forløb er scenariet). Kaldes én gang pr. gemt scenarie og caches i browseren.
- `sammenlign(a_json, b_json)`: kernens `sammenlign` på to cachede nøgletal.
- `daekning(tal_json, behov)`: kernens `daekning`.
- `HVAD_HVIS` (data, FR-005): id, tekst, ændring af svarene og betingelse for visning. `hvad_hvis(guide_json,
  idag)` giver de knapper, der gælder borgeren, hver med `mulig` og `hvorfor` (kernens validering) og de ændrede
  svar. Stop 1 år senere/tidligere (kun med løn), udskyd folkepension 1 år, lavt afkast.
- `aendringer(a_json, b_json)`: hvad der er ændret mellem to scenariers svar (stopalder, afkast, inflation,
  grundlag, opsat folkepension, planens slutning, ordninger, boliger, opsparing, partner) som tekster.
- `forklaringer.toml`: emnerne `scenarier`, `hvad_hvis` og `raadighedsbehov` på tre niveauer (FR-009).

**Brugerfladen** (`static/`):
- Hero: "Gem som scenarie" (n af 3), forskellen til A i kr./md. og i formue ved planens slutning, "Hvad er
  ændret siden A?" (fold-ud), feltet "Hvad har du brug for om måneden efter skat?" og sætningen om det lave udfald.
- Grafen: gemte scenarier som linjer med stregtype og bogstav (A stiplet, B prikket, C streg-prik) og
  slutetiket, der ikke overlapper (FR-004).
- "Hvad hvis …?": knapperne under grafen. En knap, der ikke kan bruges, er deaktiveret med forklaring.
  Ændringen bliver den nuværende plan; planen før gemmes som A, hvis den ikke er gemt. "Lavt afkast" bliver et
  gemt scenarie (det er en risiko, ikke et valg).
- "Dine scenarier": kort A–C med beløb, forskel, grundlag og "Vis"/"Fjern", og en ledig plads.
- "Side om side": tabel med nøgletallene i rækker; bedste værdi med ✓ og tekst. På telefon kort, der swipes.
- Gem lokalt (024): scenarierne (svar, udfald, navn) og behovet med i den krypterede fil. Ved åbning regnes de
  om med de nye regler; kortet siger det.
- Partner (012): nøgletal pr. fane (Dig, Partner, Samlet).

## Konstitutionstjek

- I/III: ingen nye regler eller satser. Lavt afkast er 035's lave forløb eller 018's −1 procentpoint.
- II: ingen tal i `regler/`. `sammenligning.py` regner kun på kernens resultater.
- IV: test først: egenskabstest (SC-002), golden case "stop 1 år senere" (SC-003), app- og browsertest.
- V: "information, ikke rådgivning" ved sammenligningen (FR-011); ✓ er "bedst i rækken", ikke en anbefaling.
- VI: alle tal fra kernen; brugerfladen omformaterer.
- VII/XI: scenarierne ligger kun i hukommelsen og i den krypterede fil.
- X: knapper synlige uden fold-ud, 44 px, tastatur, axe 0 fejl, 360 px, tabel som tekstalternativ.

## Valg

- **Skat over planen** tæller fra i dag til planens slutning, så et ekstra arbejdsår tæller med (lønskat). Teksten
  siger det.
- **Folkepension og tillæg i alt** er før skat, så tallet kan genkendes fra udbetalingen.
- **Behovet** måles mod årets faste beløb ved lavt afkast, år for år, fra udbetalingens start.
