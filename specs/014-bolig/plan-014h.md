# Plan: Bolig (014), del 014h – andelsbolig

Spec: [spec.md](spec.md), Session 2026-12-07 (014h). Research og beslutninger: [research-014h.md](research-014h.md).

## Kernen

- `model.Boligtype` får "andel". `Bolig.boligafgift_maaned` (pr. måned i dagens kroner). For en andel er
  `ejendomsvaerdi` andelsværdien, og `grundvaerdi` er 0.
- `BoligAar.boligafgift` (året, med ejerandelen) indgår i `boligudgift`.
- `fremskrivning`:
  - En andel har ingen boligskat (R701): skat, nedslag og grundskyld er 0.
  - Værdien følger inflationen, også med historisk prisudvikling (R702).
  - Boligafgiften følger inflationen i boligens periode.
  - Salgsomkostninger 0 som standard, ingen skødeafgift ved køb (R703–R704).
  - Tillægslån uden belåningsgrænse (R703).
  - Advarsel `ANDEL_FORBEHOLD`: foreningens økonomi og boligafgiften kan ændre sig, og boligydelse til andelshavere
    gives som lån (§ 31).
- Validering: en andel er dansk og helårs. Den har ingen grundværdi, 1998-nedslag, skatterabat eller indefrysning.
  Lånene er banklån, og der er ingen nedsparingslån.

## App og brugerflade

- `oversaet`: typen "andel" og `boligafgift_maaned`. `visning`: posten "Boligafgift".
- Guiden: "Andelsbolig" i "Tilføj bolig" med andelsværdi, boligafgift og lån (bank og tillægslån). Ingen
  ejendomsværdiskat-felter. Salg og køb som for ejerboliger.
- Forklaring (emne "andelsbolig"), forenkling og metodesiden.

## Test

- Golden: ingen boligskat; boligafgiften er en boligudgift, og hovedtallet er uændret; værdien følger inflationen
  også med historisk; banklån med fradrag; tillægslån uden grænse; salg uden omkostninger; ældrechecken
  uændret af andelsværdien; validering.
- App og browser: felterne, Pyodide = CPython, axe og 360 px.
