# Tasks: Ung U08 – Rente-på-rente

Test først (Princip IV). Plan: [plan.md](plan.md).

## Trin 1: kernen

- [x] T801 Registret: forventet og anbefalet folkepensionsalder pr. halvårgang, `ung.*`. `forventet_folkepensionsalder` (SC-005).
- [x] T802 `maanedlig_opsparing` og sammenligningerne. Golden cases SC-002 og SC-003.
- [x] T803 Pensionens tre reale stier fra 035 og aktivklasserne. SC-004 og egenskabstest.
- [x] T804 `ung(...)`: horisonter, validering, forløb og sammenligninger. Forenkling og forklaringer.

## Trin 2: app og side

- [x] T805 `app.ung` og worker.
- [x] T806 `/ung/`: sætning, graf, tabel, horisont, niveau, scenarie, sammenligninger, aktivklasser, henvisning. Link
  fra hovedsiden. Metodesiden.
- [x] T807 Browsertest: under 100 ms, Pyodide = CPython, axe, 360 px.
