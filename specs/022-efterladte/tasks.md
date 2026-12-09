# Tasks: 022 Hvad hvis min partner dør?

Test først (Princip IV). Hver golden case nævner sin paragraf i research.md. `[P]` kan laves parallelt.

## Fase 0: spike

- [ ] T001 Spike på ny plan fra dødsåret X. Kan `beregn_jaevn` køre på rækkerne fra X med bufferen og arven i
  `engangs_i_buffer[X]`, uden at bufferens fastpunkt (009) går i stykker? Resultatet skrives i plan.md. Ellers bliver
  det en ny beregning med `beregningsdato` 1. januar X og startsaldier.

## Fase 1: kernen

- [ ] T002 [P] `tests/golden/test_civilstand_skift.py`: `civilstand_fra={X: "enlig"}`.
  - Pensionstillæg og formuegrænse er par-satser til X − 1 og enlig-satser fra X (LSP § 49).
  - Overførslen af personfradrag stopper fra X (PSL § 10, stk. 3).
  - En tom mapping giver et uændret resultat, også i differentialtesten mod legacy.
- [ ] T003 `model.py`, `fremskrivning.py`, `validering.py`: `Pensionsprofil.civilstand_fra`. Civilstanden slås op pr.
  år, og et årstal før i dag afvises.
- [ ] T004 [P] `tests/golden/test_saldo_primo.py`: `Fremskrivning.saldo_primo[ordning][år]` stemmer med rateplanen og
  livrentens ydelse.
- [ ] T005 `fremskrivning.py`: `saldo_primo`.
- [ ] T006 [P] `tests/golden/test_efterladte.py`, ægtefæller:
  - Begge er folkepensionister: efterlevelsespension på 3/12 i år X (LSP § 48), og enlig derefter (§ 39, stk. 5).
  - Afdødes ratepension fortsætter som personlig indkomst (PBL § 20, stk. 1, nr. 2).
  - Livrente uden dækning ophører, og livrente med 60 % i 10 år fortsætter.
  - Kapitalpension: saldo × 60 % i bufferen (PBL § 25, stk. 1, nr. 6). Aldersopsparing skattefri (§ 25 A).
  - Afdødes frie opsparing går i bufferen, uden boafgift (BAL § 3, stk. 1, litra a).
  - Afdødes personfradrag overføres ikke i dødsåret (forenkling).
  - Hovedtallet før X er uændret.
- [ ] T007 [P] `tests/golden/test_efterladte.py`, samlevere:
  - Kun begunstigede pensioner går videre.
  - Kapitalpensionen: 40 % afgift og derefter 15 % boafgift over bundfradraget (BAL § 1, § 3, stk. 1, litra b).
  - Den frie opsparing går ikke videre.
  - Advarslen `EFTERLADT_SAMLEVER_TESTAMENTE` vises.
- [ ] T008 [P] `tests/golden/test_efterladte.py`, kanter:
  - Dødsfald før pensionsalderen: ingen efterlevelsespension, og raterne starter som afdøde havde planlagt.
  - Kun den ene er pensionist: ingen efterlevelsespension.
  - Dødsår efter planens slutning eller før i dag afvises.
  - "Hvis du dør": partneren er den efterlevende.
- [ ] T009 `register/2026.toml` og `2027.toml`: `boafgift.sats` og `boafgift.bundfradrag` med kilde. Bundfradraget
  slås op først. `forenklinger.toml`: de fem forenklinger fra planen.
- [ ] T010 `model.py`: `Ordning.efterlevende` (dækning: år og procent).
- [ ] T011 `efterladte.py`: `efterladt(...)` efter planen, med efterlevelsespension, arv, afdødes ordninger, bolig og
  advarsler. T006–T008 bliver grønne.
- [ ] T012 Boligen: afdødes ejerandel går til en ægtefælle, og boligskattegælden fortsætter (ESL § 60). Boligudgiften
  i år X indgår i svaret.

## Fase 2: indgangslag og brugerflade

- [ ] T013 [P] `tests/app/test_efterladte_app.py`: `app.efterladt(...)` giver `foer`, `efter`, `boligudgift` og
  `aendringer`, med fejl på det rigtige felt. Standardalderen er middellevetiden fra registret.
- [ ] T014 `app.py`, `worker.js` og `oversaet.py`: `efterladt` og `ordninger[].efterlevende`.
- [ ] T015 `index.html` og `app.js`:
  - Rækkerne "Hvis din partner dør som X-årig" og "Hvis du dør som X-årig" i "Hvad hvis …" med et felt til alderen.
  - Feltet for livrentens dækning i guiden.
- [ ] T016 `forklaringer.toml`: emnet `efterladt` på tre niveauer. Niveau 1–2 er uden tal, LIX er under 35, og
  efterlevelseshjælpen nævnes.
- [ ] T017 Browsertest: samme tal som CPython, axe og 360 px.

## Fase 3: afslutning

- [ ] T018 PDF-importen: aflæser rapporten livrentens dækning? Ellers er dækningen en manuel oplysning (plan, risiko
  3).
- [ ] T019 Hele suiten og browsertestene grønne. `docs/metode.md` får et afsnit om efterladte, og roadmap og
  `ux-evaluering.md` opdateres.
