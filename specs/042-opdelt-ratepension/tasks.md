# Tasks: 042 Opdelt ratepension

## Trin 1: kernen (US1, US2)

- [x] T001 Test: ækvivalens (SC-002), stafet, pause og overlap på 10 mio. kr. (SC-003) — `tests/golden/test_opdelt_ratepension.py`
- [x] T002 Test: validering (andele, antal, type, under udbetaling, § 11 A pr. delordning) — samme fil
- [x] T003 Egenskabstest (SC-004) — `tests/egenskaber/test_opdeling_egenskaber.py`
- [x] T004 `model.Delordning`, `Ordning.opdeling` og `del_af`; `opdeling.py`; `beregn` udfolder; `stopalder`; optimeringen springer over
- [x] T005 Advarsel `OPDELING_TJEK_SELSKAB` og forenkling `opdeling_indbetaling_efter_andel`

## Trin 2: app-lag og brugerflade (US1, US2, US4)

- [ ] T006 Test: oversættelse, visning pr. forløb, fejlfelt — `tests/app/test_opdelt_ratepension_app.py`
- [ ] T007 `oversaet.py`, `visning.py`, `katalog.py`, `forklaringer.toml`
- [ ] T008 Browsertest: del op, tilføj, saml igen, fejl ved feltet, CPython-paritet, axe, 360/320 px — `tests/browser/test_opdelt_ratepension.py`
- [ ] T009 `index.html`/`app.js`: "Del op i flere forløb" ved ratepensionen
- [ ] T010 `docs/metode.md`: afsnit om opdeling

## Trin 3 (senere): optimering (US3)

- [ ] T011 Søgning over opdelinger over en saldotærskel, omfang oplyst, forbehold; kalibrering af grænsen på 3
