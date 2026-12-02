# Tasks: Bolig (014), del 014b – lån

Test først (Princip IV).

## Trin 0: kilder og register

- [x] T101 Tjek PSL §§ 4, 6, stk. 3, og 11 (LBK nr. 1284/2021 og satserne for 2026) og hjemlen for
  fradrag for bidrag (LL § 5, stk. 1, og DJV C.H.3.2.3.3). Skriv `skat.kapitalindkomst.nedslag.sats` og `.graense` i registret med kilde. Test i
  `tests/register/`.

## Trin 1: kernen

- [ ] T102 `laan.py`: låneplan med fire terminer, afdragsfrihed og annuitet. Golden cases mod
  en offentlig låneberegner for tre lån inden for 1 kr. pr. måned (SC-003).
- [ ] T103 `regler/skat.py`: negativ nettokapitalindkomst. Golden cases for enlig: under og over
  50.000 kr., og med positiv buffer, der modregnes (SC-004). Uden lån er alt uændret (SC-001).
- [ ] T104 Gifte: § 6, stk. 3, og § 11, stk. 3, i husstanden. Golden case for et par, hvor kun den ene
  har lånet (SC-004).
- [ ] T105 `model.Laan`, `Bolig.laan` og validering med fejl ved feltet.
- [ ] T106 Fremskrivningen: renter og bidrag i skatten, `BoligAar` med ydelse og restgæld, friværdi.
  Pensionstillægget og ESL § 26 bruger kun positiv kapitalindkomst. Golden case: et lån ændrer ikke
  pensionstillægget.
- [ ] T107 Advarslen `AFDRAGSFRIHED_UDLOEBER`.
- [ ] T108 Optimeringen trækker ydelsen fra målet. Uden boliger er alt uændret.

## Trin 2: app, forklaring og brugerflade

- [ ] T109 `oversaet.py` og `visning.py`: lån ind og ud, "Heraf til bolig" med ydelse, panel og CSV.
- [ ] T110 Forklaringer: emnerne `laan` og `negativ_kapitalindkomst` på tre niveauer og advarslen.
  Metodesiden og forenklingen for § 11, stk. 4.
- [ ] T111 Brugerflade: "Tilføj lån" i boligkortet med underkort, fokus og fejl ved feltet. Gem og
  åbn. Browsertest, axe, 360 px, Pyodide = CPython.
- [ ] T112 Usikkerheden: scenariet med +2 procentpoint på variabel rente fra næste rentetilpasning.
