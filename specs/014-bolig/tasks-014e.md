# Tasks: Bolig (014), del 014e – boligværdi og prisudvikling

Test først (Princip IV). Plan: [plan-014e.md](plan-014e.md).

## Trin 0: data

- [x] T201 `scripts/hent_boligpriser.py`: hent EJ56 (indeks, alle områder og kategorier), PRIS8 og
  nomenklaturen fra Danmarks Statistik; skriv `register/boligpriser.toml` og tabellerne `[landsdel]`
  og `[region]` i samme fil (ikke i `kommuner_2026.toml`: samme kilde, og så skal den ikke kopieres pr. satsår), med kilde, tabel-id og hentedato.
- [x] T202 Registret: `boligpriser()` og `landsdel()` med sporing. Test i `tests/register/` (SC-005).

## Trin 1: kernen

- [x] T203 `boligpris.py`: kategori, område med fald tilbage, real serie, niveauer og tragt. Test mod
  en uafhængig beregning.
- [ ] T204 `Antagelser.boligpris` og `boligpris_vindue`; `BoligAar.vaerdi_lav/hoej`; prisudviklingen
  pr. bolig i resultatet.
- [ ] T205 `_med_boliger`: værdi og vurderinger med historik; markeringer. Golden cases: inflation
  uændret, historik for Aarhus, hovedtal uændret.
- [ ] T206 Advarslerne `BOLIGPRIS_HISTORIK` og `BOLIGPRIS_FAA_HANDLER`.

## Trin 2: app, forklaring og brugerflade

- [ ] T207 `oversaet.py` og `visning.py`: valget ind, bånd og områdets serie ud.
- [ ] T208 Forklaringer og forenklinger; metodesiden.
- [ ] T209 Brugerflade: valget i "Dine boliger", båndet i friværdidiagrammet, den lille prisgraf med
  tekstalternativ og kilden. Browsertest, axe, 360 px, Pyodide = CPython.
