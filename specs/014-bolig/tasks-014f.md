# Tasks: Bolig (014), del 014f – lejebolig og boligydelse

Test først (Princip IV). Plan: [plan-014f.md](plan-014f.md).

## Trin 0: data

- [x] T501 Registret: boligydelsens satser 2026 (LBK 995, bm.dk) med kilde.

## Trin 1: kernen

- [x] T502 `regler/boligydelse.py`: formuetillæg, boligudgift med areal og ydelsen. Regeltest med tal.
- [x] T503 Model og validering: boligtypen "leje", areal og kilden "boligydelse".
- [x] T504 Fremskrivningen: leje år for år, boligydelse fra folkepensionen som skattefri kilde; golden
  cases; uden leje er alt uændret.
- [x] T505 Forenklinger og forudsætningen; optimeringen ser boligydelsen.

## Trin 2: app, forklaring og brugerflade

- [x] T506 `oversaet.py` og `visning.py`: lejeboligen ind; kortet "Boligydelse" og boligkortets poster ud.
- [x] T507 Forklaring, forenklinger og metodesiden.
- [x] T508 Guiden: "Lejebolig" i "Tilføj bolig"; areal ved leje efter salg. Browsertest, axe, 360 px,
  Pyodide = CPython.
