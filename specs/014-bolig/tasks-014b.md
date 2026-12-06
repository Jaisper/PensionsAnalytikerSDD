# Tasks: Bolig (014), del 014b – lån

Test først (Princip IV).

## Trin 0: kilder og register

- [x] T101 Tjek PSL §§ 4, 6, stk. 3, og 11 (LBK nr. 1284/2021 og satserne for 2026) og hjemlen for
  fradrag for bidrag (LL § 5, stk. 1, og DJV C.H.3.2.3.3). Skriv `skat.kapitalindkomst.nedslag.sats` og `.graense` i registret med kilde. Test i
  `tests/register/`.

## Trin 1: kernen

- [x] T102 `laan.py`: låneplan med fire terminer, afdragsfrihed og annuitet. Golden cases regnet i hånden
  med annuitetsformlen (4.782,36 kr./md. for 1 mio. kr., 4 %, 30 år før bidrag). **SC-003 mangler**: tal
  fra et realkreditinstituts låneberegner for tre lån skal tastes ind i testen med dato og kilde.
- [x] T103 `regler/skat.py`: negativ nettokapitalindkomst. Golden cases for enlig: under og over
  50.000 kr., og med positiv buffer, der modregnes (SC-004). Uden lån er alt uændret (SC-001).
- [x] T104 Gifte: § 6, stk. 3, og § 11, stk. 3, i husstanden. Golden case for et par, hvor kun den ene
  har lånet (SC-004).
- [x] T105 `model.Laan`, `Bolig.laan` og validering med fejl ved feltet.
- [x] T106 Fremskrivningen: renter og bidrag i skatten, `BoligAar` med ydelse og restgæld, friværdi.
  Pensionstillægget og ESL § 26 bruger kun positiv kapitalindkomst. Golden case: et lån ændrer ikke
  pensionstillægget.
- [x] T107 Advarslen `AFDRAGSFRIHED_UDLOEBER`.
- [x] T108 Optimeringen trækker ydelsen fra målet. Uden boliger er alt uændret.

## Trin 2: app, forklaring og brugerflade

- [x] T109 `oversaet.py` og `visning.py`: lån ind og ud, "Heraf til bolig" med ydelse, panel og CSV.
- [x] T110 Forklaringer: emnerne `laan` og `negativ_kapitalindkomst` på tre niveauer og advarslen.
  Metodesiden og forenklingen for § 11, stk. 4.
- [x] T111 Brugerflade: "Tilføj lån" i boligkortet med underkort, fokus og fejl ved feltet. Gem og
  åbn. Browsertest, axe, 360 px, Pyodide = CPython.
- [x] T112 Scenariet med +2 procentpoint på variabel rente. Vises i "Dine boliger" (ikke i usikkerhedstabellen,
  der handler om det faste beløb, som en højere rente næsten ikke ændrer). Fra næste år, fordi lånet ikke kender
  sin rentetilpasning (forenklingen `laan_rentestigning_fra_naeste_aar`). Ydelsen regnes om som ny annuitet.

## Ændringer efter produktejerens gennemsyn (2026-12-02)

- Boligtyperne hedder Villa/parcelhus, Rækkehus, Ejerlejlighed og Sommerhus/fritidshus. Andel og leje
  kommer med 014h og 014f.
- Boligkortet viser hele opdelingen pr. måned: ejendomsværdiskat, nedslag, grundskyld, rabat, indefrosset,
  rente og bidrag, afdrag og i alt, plus restgæld, friværdi og "Se år for år".
- Boligerne har deres egen sektion med egne diagrammer og står ikke længere i pensionens tidslinje.
