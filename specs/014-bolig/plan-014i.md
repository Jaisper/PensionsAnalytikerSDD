# Plan: Bolig (014), del 014i – boliglånsoptimering

Spec: [spec-014i.md](spec-014i.md), Session 2026-12-07 (014i). Research og beslutninger: [research-014i.md](research-014i.md).

## Kernen

- `model.Laan` får en omlægning: `omlaegning_aar`, `omlaegning_loebetid_aar` og `omlaegning_afdragsfri_aar`.
  I omlægningsåret starter et nyt lån med samme restgæld, rente og bidrag, ny løbetid og afdragsfrihed (R801).
  `laan.laaneplan` får parametrene. Validering:
  - kun fast og variabel rente;
  - løbetid højst 30 år og afdragsfrihed højst 10 år (nye registerposter);
  - al gæld højst 80 % af den forventede værdi i omlægningsåret.
- `register/boligstrategier.toml`: strategierne som data (id, navn, greb og søgetrin; FR-002).
- Nyt modul `boligstrategi.py`, med `sammenlign(profil, antagelser, satsaar, beregningsdato)` som eneste
  offentlige funktion:
  - Kandidaterne er ændringer af helårsboligens lån og bankopsparingen. Strategierne er afdragsfri (omlægning i
    det første udbetalingsår), nedsparing (beløb × startalder) og indfri (andel af min(bankopsparing, gæld),
    højst forrentede lån først).
  - Hver kandidat regnes med `beregn`. Målet er `maal_niveau`, og 007's to værn for bufferen gælder (R804).
    Kandidater, kernen afviser, er "ikke mulig" med kernens besked.
  - Pr. strategi vises den bedste kandidat:
    - mål (kr./md.) og forskellen til `behold`;
    - største årlige ydelse i vinduet;
    - friværdi og restgæld ved 85 år (dagens kroner);
    - robust (gælden under grænsen i det lave forløb), lånene og opsparingen efter strategien.
  - Ingen ejerbolig til helårsbrug med lån: tomt resultat.
- Forbehold `OMLAEGNING_FORBEHOLD` i kernen og FR-009-forbeholdet ved tabellen og forenkling `omlaegning_uden_omkostninger`.

## App og brugerflade

- `app.boligstrategier(guide_json, idag)` med worker-op og svar i guidens form (lånene og opsparingen efter
  strategien), så "Anvend" kan lægge dem ind.
- `oversaet`: omlægningsfelterne på lånet. Guiden viser omlægningen i lånets felter.
- I panelet "Dine boliger" kommer knappen "Sammenlign lånestrategier". Resultatet er en tabel med én række pr.
  strategi og kort ved 360 px (FR-011). Den bedste robuste strategi er markeret med ikon og tekst.
  - "Anvend" lægger strategien ind og starter "Find bedste plan" (trin 2).
  - Ikke mulige strategier vises med årsag.
- Forklaring (emne "boligstrategier", niveau 1–3) og metodesiden.

## Test

- Kerne:
  - omlægningens låneplan;
  - validering;
  - `behold` = 014b (SC-002);
  - uden helårsbolig med lån er resultatet tomt (SC-001).
- Golden cases (SC-003):
  - nedsparing vinder for en folkepensionist tæt på modregningen;
  - indfri vinder, når frie midler bringer formuen under ældrecheckens grænse;
  - behold vinder, når lånet er billigt og opsparingen ikke giver ældrecheck.
- Egenskab (SC-004): en robust strategi bryder ikke grænsen i det lave forløb, og ingen strategi giver negativ
  buffer ud over værnet.
- Browser: tabellen, "Anvend", axe, 360 px og tid (SC-005: under 10 s), og Pyodide = CPython (SC-006).
