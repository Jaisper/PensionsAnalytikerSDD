# Plan: Bolig (014), del 014d – brug friværdien

Spec: [spec.md](spec.md) User Story 7. Research og beslutninger: [research-014d.md](research-014d.md).

## Data (register)

`bolig.belaaning.helaar` 0,80 og `bolig.belaaning.fritid` 0,75 (realkreditloven § 5, Finans Danmark,
sekundær); `bolig.belaaning.nedsparing` 0,60 (Finanstilsynet/Bolius, sekundær).

## Kernen

- `model.Laan` får `optaget_aar: int | None` (tillægslån: lånet optages i året; beløbet i dagens kroner),
  `provenu_i_plan: bool = True`, og typen "nedsparing" med `udbetaling_aar` (beløb pr. år i dagens kroner
  ved start) og `udbetaling_antal_aar`.
- `laan.py`: `nedsparingsplan(udbetaling, rente, bidragssats, antal_udbetalinger, antal_aar)`;
  `LaanAar.tilskrevet` (renter og bidrag lagt til gælden; ikke en del af ydelsen).
- `fremskrivning`:
  - Lånene starter i optagelsesåret (`_laaneplaner`).
  - Udbetalingerne minus pantafgift × ejerandel som indskud i opsparingen (i planen eller urørt), i året.
  - Renter og bidrag (også de tilskrevne) som renteudgifter (fradrag).
  - Belåningsgrænserne tjekkes mod boligens værdi; afvises ved lånets felt.
  - Ved salg indfries gælden (014c bruger restgælden).
  - Advarsel `FRIVAERDI_FORBEHOLD` og forenkling `frivaerdilaan_uden_gebyrer`.
- Validering: optagelsesår ≥ i år og i boligens periode; nedsparing kræver beløb, antal år og rente.

## App og brugerflade

- `oversaet`: de nye felter. `visning`: posten "Renter lagt til gælden" og "Penge fra lån" i boligkortet.
- Guiden: lånetyperne "Tillægslån (nyt lån i friværdien)" og "Nedsparingslån" i "Tilføj lån" med de
  felter, typen kræver, og "Brug pengene i mit faste beløb".
- Forklaring (emne "frivaerdi"), forenkling og metodesiden.

## Test

- Regel: nedsparingsplan med tal; tillægslån fra et år.
- Golden: tillægslån hæver det faste beløb og giver ydelse; urørt ændrer formuen; nedsparingslån hæver det
  faste beløb i udbetalingsårene, gælden vokser, fradrag; grænserne afviser; salg indfrier; uden lån uændret.
- App og browser: felterne, Pyodide = CPython, axe og 360 px.
