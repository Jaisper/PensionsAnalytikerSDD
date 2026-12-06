# Plan: Bolig (014), del 014f – lejebolig og boligydelse

Spec: [spec.md](spec.md) User Story 5. Research og beslutninger: [research-014f.md](research-014f.md).

## Overblik

En lejer (ny boligtype "leje" eller leje efter et salg, 014c) kan få boligydelse fra folkepensionens
start. Ydelsen regnes år for år af husleje, areal, husstandens indkomst og formue (LBK 995 §§ 8, 8 a,
12, 14, 21, 23, 24, 33). Den er skattefri og en indtægt i det faste beløb, med eget kort
"Boligydelse". Optimeringen ser den derfor, som pensionstillægget.

## Data (register 2026, kilde bm.dk og LBK 995)

`boligydelse.*`: `andel_boligudgift` 0,75; `tillaeg` 8.500; `aftrapning` 0,225; `indkomstgraense` 201.400;
`egenbetaling_andel` 0,11; `egenbetaling_min` 21.300; `maks_boligudgift` 113.000; `maks` 59.628;
`minimum` 4.380; `areal_en` 65; `areal_pr_person` 20; `formue.graense_1` 1.060.300; `formue.graense_2`
2.120.800; `formue.sats_1` 0,10; `formue.sats_2` 0,20. Kronebeløbene reguleres med satsreguleringen.

## Kernen

- `model.Boligtype` får "leje". `Bolig.areal_m2: float | None`. En lejebolig har `husleje_maaned`,
  `areal_m2` og `ejerandel` (andelen af huslejen); ingen ejendomsværdi, skat, lån eller salg.
- `Kildetype` får "boligydelse".
- `regler/boligydelse.py` (ny):
  - `formuetillaeg(formue, o)`;
  - `boligudgift(husleje_aar, areal, personer, o)`;
  - `boligydelse(boligudgift, husstandsindkomst, o)` (§ 21, § 23, § 24, § 33).
- `fremskrivning`:
  - Før årsløkken: årets leje pr. alder for hele husstanden (helårs-lejebolig fra i dag, eller leje efter
    salg fra året efter), areal og andel.
  - I årsløkken fra folkepensionens start: husstandsindkomst = personlig indkomst uden ældrecheck og
    mediecheck + positiv kapitalindkomst + aktieindkomst + partnerens indkomst; formuetillæg af
    husstandens formue. Ydelsen × andel er en skattefri kilde (`Indkomstkilde`, skat 0), lagt til netto.
  - Husleje for en lejebolig er en boligudgift fra i dag (som leje efter salg).
  - Forenkling `boligydelse_husleje_uden_forbrug` og `boligydelse_formue_likvid`.
  - Forudsætning (advarsel) `BOLIGYDELSE_FORBEHOLD`: ikke boligsikring før folkepensionen, ikke lån til
    ejere; vises, når der er en lejebolig.
- Validering: lejebolig kræver husleje > 0 og areal > 0; højst én helårsbolig ad gangen (lejeboligen er
  helårs).

## App og brugerflade

- `oversaet`: type "leje", `husleje_maaned`, `areal_m2`. `visning`: kortet "Boligydelse" (farve
  `--kilde-bolig`) i grafen og sammensætningen; boligkortet viser husleje og boligydelse pr. måned.
- Guiden: "Lejebolig" i "Tilføj bolig" med husleje pr. måned (uden varme, vand og el), areal og andel;
  leje efter salg får areal.
- Forklaring (emne "boligydelse"), forenklinger, metodesiden.

## Test

- Regel: formuetillæg, areal, beregningen med tal (loft, egenbetaling, minimum, deleligt med 12).
- Golden: lejer med lav pension får boligydelse, som falder, når pensionen stiger; høj indkomst giver 0;
  før folkepensionen 0; formue over grænsen mindsker; par 50/50; leje efter salg. Uden leje er alt uændret.
- Optimering: forslaget kan ændre sig med boligydelse (US5 scenarie 2).
- App og browser: lejebolig i guiden, kortet "Boligydelse", Pyodide = CPython, axe og 360 px.
