# Tasks: Bolig (014), del 014h – andelsbolig

Test først (Princip IV). Plan: [plan-014h.md](plan-014h.md).

## Trin 1: kernen

- [x] T701 Model og validering: typen "andel", boligafgiften og felterne, en andel ikke har.
- [x] T702 Fremskrivningen: ingen boligskat, værdien følger inflationen, boligafgiften, lån, salg og køb.
  Golden cases; uden andel er alt uændret.
- [x] T703 Forbehold, forenkling og forklaring.

## Trin 2: app og brugerflade

- [x] T704 `oversaet.py` og `visning.py`.
- [x] T705 Metodesiden.
- [x] T706 Guiden: "Andelsbolig" i "Tilføj bolig". Browsertest, axe, 360 px, Pyodide = CPython.
