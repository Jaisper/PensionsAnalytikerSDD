# Tasks: 022 Hvad hvis min partner dør?

Test først (Princip IV). Hver golden case nævner sin paragraf i research.md. `[P]` kan laves parallelt.

## Fase 0: spike

- [x] T001 Spike på ny plan fra dødsåret X. Kan `beregn_jaevn` køre på rækkerne fra X med bufferen og arven i
  `engangs_i_buffer[X]`, uden at bufferens fastpunkt (009) går i stykker? Afgjort: et trin mere i `udjaevn` med
  `fast_foer` (plan.md).

## Fase 1: kernen

- [x] T002 [P] `tests/golden/test_civilstand_skift.py`: `civilstand_fra={X: "enlig"}`.
  - Pensionstillæg og formuegrænse er par-satser til X − 1 og enlig-satser fra X (LSP § 49).
  - Overførslen af personfradrag stopper fra X (PSL § 10, stk. 3).
  - En tom mapping giver et uændret resultat, også i differentialtesten mod legacy.
- [x] T003 `model.py`, `fremskrivning.py`, `validering.py`: `Pensionsprofil.civilstand_fra`. Civilstanden slås op pr.
  år, og et årstal før i dag afvises.
- [x] T004 [P] `tests/golden/test_saldo_primo.py`: `Fremskrivning.saldo_primo[ordning][år]` stemmer med rateplanen og
  livrentens ydelse.
- [x] T005 `fremskrivning.py`: `saldo_primo`.
- [x] T006 [P] `tests/golden/test_efterladte.py`, ægtefæller:
  - Begge er folkepensionister: efterlevelsespension på 3/12 i år X (LSP § 48), og enlig derefter (§ 39, stk. 5).
  - Afdødes ratepension fortsætter som personlig indkomst (PBL § 20, stk. 1, nr. 2).
  - Livrente uden dækning ophører, og livrente med 60 % i 10 år fortsætter.
  - Kapitalpension: saldo × 60 % i bufferen (PBL § 25, stk. 1, nr. 6). Aldersopsparing skattefri (§ 25 A).
  - Afdødes frie opsparing går i bufferen, uden boafgift (BAL § 3, stk. 1, litra a).
  - Afdødes personfradrag overføres ikke i dødsåret (forenkling).
  - Hovedtallet før X er uændret.
- [x] T007 [P] `tests/golden/test_efterladte.py`, samlevere:
  - Kun begunstigede pensioner går videre.
  - Kapitalpensionen: 40 % afgift og derefter 15 % boafgift over bundfradraget (BAL § 1, § 3, stk. 1, litra b).
  - Den frie opsparing går ikke videre.
  - Advarslen `EFTERLADT_SAMLEVER_TESTAMENTE` vises.
- [x] T008 [P] `tests/golden/test_efterladte.py`, kanter:
  - Dødsfald før pensionsalderen: ingen efterlevelsespension, og raterne starter som afdøde havde planlagt.
  - Kun den ene er pensionist: ingen efterlevelsespension.
  - Dødsår efter planens slutning eller før i dag afvises.
  - "Hvis du dør": partneren er den efterlevende.
- [x] T009 `register/2026.toml` og `2027.toml`: `boafgift.sats` og `boafgift.bundfradrag` med kilde. Bundfradraget
  slås op først. `forenklinger.toml`: de fem forenklinger fra planen. Også `efterlevelsespension.maaneder` (LSP § 48),
  så de 3 måneder ikke står i koden.
- [x] T010 `model.py`: `Ordning.efterlevende` (dækning: år og procent).
- [x] T011 `efterladte.py`: `efterladt(...)` efter planen, med efterlevelsespension, arv, afdødes ordninger, bolig og
  advarsler. T006–T008 bliver grønne.
  - Afklaret under implementeringen: `foer` og `efter` er den efterlevendes eget faste beløb (plan). Efter kan være
    større end før, fordi afdødes rater kommer oveni. Testen sammenligner med husstandens to faste beløb.
  - LSP § 48 gælder også samlevere ("ægtefæller eller samlevere"), research R1.
  - Afdødes opsparing uden for pension (013, `formue_primo`) er den frie opsparing, der arves. Den faste formue
    (`likvid_formue`) er husstandens fælles (`til_husstand`) og står hos den efterlevende i forvejen.
- [x] T012 Boligen: afdødes ejerandel går til en ægtefælle, og boligskattegælden fortsætter (ESL § 60). Boligudgiften
  i år X indgår i svaret. `Bolig.ejerandel_fra` (kalenderår → andel) slås op pr. år i boligskat, lån, leje, salg og
  lån i friværdien. En samlevers andel går ikke videre (`EFTERLADT_SAMLEVER_BOLIG`).

## Fase 2: indgangslag og brugerflade

- [x] T013 [P] `tests/app/test_efterladte_app.py`: `app.efterladt(...)` giver `foer`, `efter`, `boligudgift` og
  `aendringer`, med fejl på det rigtige felt. Standardalderen er middellevetiden fra registret.
- [x] T014 `app.py`, `worker.js` og `oversaet.py`: `efterladt` og `ordninger[].efterlevende`.
- [x] T015 `index.html` og `app.js`:
  - Rækkerne "Hvis din partner dør som X-årig" og "Hvis du dør som X-årig" i "Hvad hvis …" med et felt til alderen.
  - Feltet for livrentens dækning i guiden.
  - Afklaret: rækkerne står i deres egen tabel "Hvis en af jer dør" lige under "Hvad hvis …", fordi kolonnerne
    (før og efter) ikke passer med afkast og inflation.
- [x] T016 `forklaringer.toml`: emnet `efterladt` på tre niveauer. Niveau 1–2 er uden tal, LIX er under 35, og
  efterlevelseshjælpen nævnes.
- [x] T017 Browsertest: samme tal som CPython, axe og 360 px.

## Fase 3: afslutning

- [x] T018 PDF-importen: aflæser rapporten livrentens dækning? Ellers er dækningen en manuel oplysning (plan, risiko
  3).
  - Afgjort: rapportens "Udbetaling ved død" er særskilte udbetalinger med modtager og form (031/034, forsikringskortene).
    Den giver ikke en procent af livrenten. Dækningen er derfor en manuel oplysning, og den aflæses ikke, så
    forsikringskortene ikke tælles to gange.
- [x] T019 Hele suiten og browsertestene grønne. `docs/metode.md` får et afsnit om efterladte, og roadmap og
  `ux-evaluering.md` opdateres. (`docs/ux/ux-evaluering.md` findes ikke i dette checkout. `metode.md` § 10.6 og roadmap er
  opdateret.)
