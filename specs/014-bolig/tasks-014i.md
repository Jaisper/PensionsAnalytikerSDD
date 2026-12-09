# Tasks: Bolig (014), del 014i – boliglånsoptimering

Test først (Princip IV). Plan: [plan-014i.md](plan-014i.md).

## Trin 1: kernen

- [x] T801 Omlægning af et lån: model, `laaneplan`, fremskrivning, validering og registerposter
  (løbetid 30 år, afdragsfrihed 10 år). Golden cases.
- [x] T802 `register/boligstrategier.toml` og `boligstrategi.sammenlign`: kandidater, mål, værn, "ikke mulig",
  robusthed. `behold` = 014b; uden helårsbolig med lån er resultatet tomt.
- [x] T803 Golden cases: nedsparing, indfri og behold vinder hver sin husstand (SC-003). Egenskabstest (SC-004).
- [x] T804 Forbehold, forenkling og forklaring.

## Trin 2: app og brugerflade

- [x] T805 `app.boligstrategier` og worker. `oversaet` af omlægningen.
- [x] T806 "Sammenlign lånestrategier" i "Dine boliger": tabel, kort ved 360 px, "Anvend" og "Find bedste
  plan". Omlægningen i lånets felter i guiden. Metodesiden.
- [x] T807 Browsertest: tabel, Anvend, axe, 360 px, tid under 10 s, Pyodide = CPython.

## Revision 2026-12-08: lånbarhed og nye strategier (research-014i R805–R808)

- [x] T808 Registerposter `bolig.laanbarhed.*` (Finanstilsynets notat 2022; VEJ nr. 9299/2023).
- [x] T809 `tests/golden/test_boligstrategi_laanbarhed.py`: indikatoren efter kilderne, pensionist under og over 2,
  negativt rådighedsbeløb, før og efter stop (SC-007), pensionistlån og betal boligskatten vinder (SC-008),
  prioritetslån med tilbud (FR-013).
- [x] T810 Kernen: `laanbarhed`, strategierne `foer_stop`, `pensionistlaan`, `betal_boligskat` og `prioritet`
  (data i `boligstrategier.toml`), robusthed med lånbarhed, `Prioritetstilbud` og validering.
- [x] T811 App og brugerflade: lånbarheden i guidens form, ændringer i boligens felter ved "Anvend", tilbuddet
  i boligkortet, forklaringen. Browsertesten med otte kort.
