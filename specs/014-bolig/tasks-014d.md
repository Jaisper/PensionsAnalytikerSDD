# Tasks: Bolig (014), del 014d – brug friværdien

Test først (Princip IV). Plan: [plan-014d.md](plan-014d.md).

## Trin 0: data

- [x] T601 Registret: belåningsgrænser (80 %, 75 %, 60 %) med kilde.

## Trin 1: kernen

- [x] T602 `laan.py`: nedsparingsplanen og `tilskrevet`. Regeltest med tal.
- [x] T603 Model og validering: optagelsesår, nedsparingsfelterne og "i planen".
- [x] T604 Fremskrivningen: lån fra optagelsesåret, pengene i opsparingen, fradrag, grænserne og salg.
  Golden cases; uden lån er alt uændret.
- [x] T605 Forbehold og forenkling.

## Trin 2: app, forklaring og brugerflade

- [ ] T606 `oversaet.py` og `visning.py`.
- [ ] T607 Forklaring, forenkling og metodesiden.
- [ ] T608 Guiden: lånetyperne i "Tilføj lån". Browsertest, axe, 360 px, Pyodide = CPython.
