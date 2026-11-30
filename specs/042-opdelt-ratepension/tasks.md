# Tasks: 042 Opdelt ratepension

## Trin 1: kernen (US1, US2)

- [x] T001 Test: ækvivalens (SC-002), stafet, pause og overlap på 10 mio. kr. (SC-003) — `tests/golden/test_opdelt_ratepension.py`
- [x] T002 Test: validering (andele, antal, type, under udbetaling, § 11 A pr. delordning) — samme fil
- [x] T003 Egenskabstest (SC-004) — `tests/egenskaber/test_opdeling_egenskaber.py`
- [x] T004 `model.Delordning`, `Ordning.opdeling` og `del_af`; `opdeling.py`; `beregn` udfolder; `stopalder`; optimeringen springer over
- [x] T005 Advarsel `OPDELING_TJEK_SELSKAB` og forenkling `opdeling_indbetaling_efter_andel`

## Trin 2: app-lag og brugerflade (US1, US2, US4)

- [x] T006 Test: oversættelse, visning pr. forløb, fejlfelt — `tests/app/test_opdelt_ratepension_app.py`
- [x] T007 `oversaet.py`, `visning.py`, `katalog.py`, `forklaringer.toml`
- [x] T008 Browsertest: del op, tilføj, saml igen, fejl ved feltet, CPython-paritet, axe, 360/320 px — `tests/browser/test_opdelt_ratepension.py`
- [x] T009 `index.html`/`app.js`: "Del op i flere forløb" ved ratepensionen
- [x] T010 `docs/metode.md`: afsnit om opdeling

## Trin 2a: rationale, fristen pr. ordning og optimering af forløbene (2026-11-30)

- [x] T012 "Hvorfor dele op?" ved feltet, i forklaringen og i metodebeskrivelsen
- [x] T013 Fristen for sidste rate pr. ordning på tidslinjen (research.md R003)
- [x] T014 "Find bedste plan" flytter start og varighed for hvert forløb; andelene ligger fast
- [x] T015 Værnet "ingen nye huller" måles for en opdelt ordning mod det mildeste af planen og samme ordning
  uopdelt (produktejeren) — `tests/optimering/test_opdelt_vaern.py`

## Trin 3: optimering (US3)

- [x] T011 "Find bedste plan" foreslår en deling i to forløb fra 3 mio. kr. (produktejeren), målt på det faste
  beløb; ni startmønstre og videre søgning; kun når det hæver hovedtallet — `tests/app/test_opdelt_ratepension_app.py`,
  `tests/browser/test_opdelt_ratepension.py`
- [ ] T016 Kalibrering af grænsen på 3 forløb (tidl. SC-007): forslag med 3 forløb afprøves ikke endnu
