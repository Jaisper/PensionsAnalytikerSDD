# Tasks: Bolig (014), del 014c – salg og flytning

Test først (Princip IV). Plan: [plan-014c.md](plan-014c.md).

## Trin 0: data

- [ ] T401 Registret: salgsomkostninger (andel) og tinglysningsafgift af skøde og pant (2026) med kilde.

## Trin 1: kernen

- [ ] T402 `Bolig`: salgsår, salgspris, salgsomkostninger, provenu i planen, husleje, købsår og købspris.
  Validering (år, 1998-nedslag ved køb, højst én helårsbolig ad gangen).
- [ ] T403 `regler/boligsalg.py`: provenu og købsomkostninger. Regeltest med tal.
- [ ] T404 Fremskrivningen: boligens periode, lån fra købsåret, provenu som indskud (i planen eller
  urørt), køb som negativt indskud, husleje. Golden cases; uden salg er alt uændret.
- [ ] T405 Advarsler (fritidsbolig, negativt provenu, ældrecheck, 1998-nedslag) og forenklingen.

## Trin 2: app, forklaring og brugerflade

- [ ] T406 `oversaet.py` og `visning.py`: felterne ind; provenu, køb og husleje ud.
- [ ] T407 Forklaringer, forenklinger og metodesiden.
- [ ] T408 Guiden: afsnittet "Salg (valgfrit)" i boligkortet; "Bagefter: køb" opretter den nye bolig.
- [ ] T409 Tidslinjen: en række pr. bolig; enden kan trækkes (mus, finger, tastatur) til salgsåret.
  Browsertest, axe, 360 px, Pyodide = CPython.
