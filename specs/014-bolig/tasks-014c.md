# Tasks: Bolig (014), del 014c – salg og flytning

Test først (Princip IV). Plan: [plan-014c.md](plan-014c.md).

## Trin 0: data

- [x] T401 Registret: salgsomkostninger (andel) og tinglysningsafgift af skøde og pant (2026) med kilde.

## Trin 1: kernen

- [x] T402 `Bolig`: salgsår, salgspris, salgsomkostninger, provenu i planen, husleje, købsår og købspris.
  Validering (år, 1998-nedslag ved køb, højst én helårsbolig ad gangen).
- [x] T403 `regler/boligsalg.py`: provenu og købsomkostninger. Regeltest med tal.
- [x] T404 Fremskrivningen: boligens periode, lån fra købsåret, provenu som indskud (i planen eller
  urørt), køb som negativt indskud, husleje. Golden cases; uden salg er alt uændret.
- [x] T405 Advarsler (fritidsbolig, negativt provenu, ældrecheck, 1998-nedslag) og forenklingen.

## Trin 2: app, forklaring og brugerflade

- [x] T406 `oversaet.py` og `visning.py`: felterne ind; provenu, køb og husleje ud.
- [x] T407 Forklaringer, forenklinger og metodesiden.
- [x] T408 Guiden: afsnittet "Salg (valgfrit)" i boligkortet; "Bagefter: køb" opretter den nye bolig.
- [x] T409 Salgsåret som bjælke i boligens kort i "Dine boliger"; enden kan trækkes (mus, finger, tastatur).
  Browsertest, axe, 360 px, Pyodide = CPython.
