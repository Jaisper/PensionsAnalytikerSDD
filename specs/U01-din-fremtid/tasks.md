# Tasks: Ung U01 – Din fremtid på 2 minutter

Test først (Princip IV). Plan: [plan.md](plan.md).

## Trin 1: data

- [x] T101 `register/ung_fag.toml`: 30–50 fag med DISCO, LONS11, uddannelseslængde og søgeord, plus "andet".
  Registertest (FR-101).
- [x] T102 `scripts/hent_loen.py` og udtrækket `register/ung_loen.toml` (FR-102). Indlæsning i registret.
- [x] T103 Nye poster i `ung.toml`: real lønvækst, ATP-bidrag, ekstra opsparing og grænser.

## Trin 2: kernen

- [ ] T104 `fremtid.py`: fag, aldersprofil, lønkurve og indbetaling. Snapshot SC-101.
- [ ] T105 Depot i tre forløb og udbetaling via `beregn`. Golden SC-102.
- [ ] T106 `din_fremtid(...)`: validering, start i job, henvisning, "én ting". Egenskab SC-103. Forenklinger.

## Trin 3: app og side

- [ ] T107 `app.din_fremtid`, `app.fagkatalog` og worker.
- [ ] T108 `/ung/fremtid/`: fire spørgsmål, hovedtal, opdeling, "én ting", graf og tabel, forklaringer. Links
  mellem siderne.
- [ ] T109 Browsertest: under 1 s, Pyodide = CPython, axe, 360 px (SC-104). Hele suiten (SC-105).
