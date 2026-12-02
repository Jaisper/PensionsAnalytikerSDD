# Tasks: Bolig (014), del 014a – boligskatter

Test først (Princip IV). Hver opgave har sin test før koden.

## Trin 0: kilder og register

- [x] T001 Tjek ESL §§ 13, 22–26, 36–43, 46–51 mod den gældende lovbekendtgørelse (ændringer siden lov
  nr. 678/2023). Hent 2026-tal: grundbeløbet i § 22 (reguleret 2026), grundbeløbene i § 26 og
  bagatelgrænsen i § 51 fra Skatteministeriets satser. Skriv dem i `register/2026.toml` med kilde og
  status.
- [x] T002 Grundskyldspromiller 2026 for 98 kommuner i `kommuner_2026.toml` (`[grundskyld]`), med
  kilde, krydstjekket mod top-20-listen. Test: alle 98 kommuner i kommuneskattabellen har en promille.

## Trin 1: kernen

- [x] T003 `model.Bolig` og `Pensionsprofil.boliger`. Validering med fejl ved feltet. Test: tom liste
  giver uændret resultat (SC-001: hele suiten og alle golden cases er grønne uden ændringer).
- [x] T004 `regler/ejendomsskat.py`: ejendomsværdiskat over og under grundbeløbet og nedslag efter
  §§ 23–24 (ejerlejlighed uden § 24, loftet på 1.200 kr.). Golden cases regnet i hånden med
  kildehenvisning (SC-002).
- [x] T005 Pensionistnedslag efter §§ 25–26 for enlig og gift: under, i og over aftrapningen,
  sommerhus 2.000 kr., skatten aldrig negativ. Golden cases.
- [x] T006 Grundskyld i to kommuner. Skatterabat fast i kroner (§ 40, stk. 5), også når den er større
  end skatten. Golden cases.
- [x] T007 Indefrysning over tre år: bagatelgrænsen, rente med tilskrivning ved årets udgang og gæld
  ved planens slutning (SC-002). Golden case.
- [x] T008 Fremskrivningen: boligskatter pr. år i `Aarsresultat`, ejerandel og husstandens indkomst
  til § 26. Egenskabstest: skatterne er ≥ 0, og pensionistnedslaget falder ikke, når indkomsten
  falder.
- [x] T009 Optimeringen tager boligskatterne med, når der er boliger. Golden case med en pensionist
  lige over grundbeløbet i § 26, hvor planen ændres. Uden boliger er alt uændret.
  Målet er `maal_niveau` (beløbet efter boligskat). Værnene bruger stadig det faste beløb, fordi målet
  kan blive negativt, og så vender gulvet på 70 % forkert. `Optimering.udgangspunkt_maaned` og
  `bedste_maaned` er med boliger efter boligskat. Det skal brugerfladen sige (T014).

## Trin 2: app og forklaring

- [x] T010 `oversaet.py` og `visning.py`: boliger ind og ud, "Heraf til bolig", "Tilbage efter
  boligudgifter", panelet og tidslinjens række (kun visning). Test i `tests/app/`.
- [x] T011 `katalog.py` og `forklaringer.toml`: to advarsler på tre niveauer. Advarslerne har
  placeringen "bolig" og står i panelet "Dine boliger". Emnerne har ingen `kort`, fordi boligen ikke er
  et kort under "Hvad består beløbet af?".
  De fem emner er skrevet sammen med T001, fordi alle registerposter skal have et emne
  (`tests/app/test_forklaringer.py`). Tjek teksterne mod den færdige kerne.
- [x] T012 "Sådan regner…" (`docs/metode.md`) og "Sådan fungerer…" om boligskatter og modelvalgene
  (rabat, indefrysning, inflation).

## Trin 3: brugerflade

- [x] T013 Egen side "Dine boliger" (trinnet "Bolig" mellem "Opsparing" og "Forventninger", som
  opsparingens side): kort, "Tilføj bolig", "Fjern", fokus, felter med
  hjælpetekst og fejl ved feltet, kan springes over. Gem og åbn (024). Browsertest, axe 0 fejl, 360 px.
- [x] T014 Resultatet: linjerne under hovedtallet, panelet "Dine boliger" og tidslinjens række.
  Browsertest: samme tal i Pyodide og CPython (SC-007), en beregning med tre boliger under 2 s.

Brugerfladen: boligsiden har `data-trin="6"`, så "Forventninger" stadig er trin 5; rækkefølgen står i
`TRIN_ORDEN` i `app.js`. Browsertestene, der går gennem guiden, har fået ét klik mere.

## Senere dele

014b (lån), 014e (prisudvikling), 014g (flere lande), 014c (salg), 014f (leje), 014d (belåning), 014h
(andelsbolig): egne tasks, når 014a er merget.
