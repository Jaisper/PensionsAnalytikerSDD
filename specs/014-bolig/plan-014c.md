# Plan: Bolig (014), del 014c – salg og flytning

Spec: [spec.md](spec.md) User Story 4. Research og beslutninger: [research-014c.md](research-014c.md).

## Overblik

En bolig kan sælges i et valgt år. Ved salgsårets udgang indfries lån og indefrosset gæld, og
provenuet går til opsparingen fra året efter: i udbetalingen (standard) eller urørt. Bagefter kan
borgeren købe en ny bolig (en ny bolig i listen med købsår), leje (husleje pr. måned) eller intet.

Hovedtallet ændrer sig nu, når provenuet bruges i udbetalingen. Det er stadig det faste beløb efter
skat (FR-007).

## Data (register)

- `bolig.salg.omkostninger_andel` = 0,04 (Bolius, status "sekundaer").
- `tinglysning.skoede.fast` = 1.850, `.sats` = 0,006; `tinglysning.pant.fast` = 1.825, `.sats` = 0,0125
  (2026, status "verificeret").

## Kernen

- `model.Bolig`: `salgsaar: int | None`, `salgspris: float | None` (dagens kroner; None = værdien),
  `salgsomkostninger: float | None` (kr.; None = andel af prisen), `provenu_i_plan: bool = True`,
  `husleje_maaned: float | None` (efter salget, dagens kroner), `koebsaar: int | None`,
  `koebspris: float | None`. For en købt bolig er lånenes restgæld beløbet ved købet.
- `regler/boligsalg.py` (ny): `provenu(pris, omkostninger, restgaeld, indefrosset)` og
  `koebsomkostninger(pris, nye_laan, o)` (skøde og pant).
- `fremskrivning`:
  - Boligens år går fra købsåret (eller i dag) til og med salgsåret. Uden for perioden er der ingen skat,
    ydelse eller værdi.
  - Lån i en købt bolig starter i købsåret.
  - En forudberegning giver restgæld og indefrosset gæld i salgsåret (forenkling
    `salg_indefrosset_forud`).
  - Provenuet × ejerandel lægges som indskud i bankens lag året efter salget, i `indskud_plan` eller
    `indskud_uroert`.
  - Et køb trækker købspris + afgifter − nye lån × ejerandel som et negativt indskud i købsåret.
  - Er bufferen ikke stor nok, gives en advarsel, og beløbet tages fra den urørte opsparing (modelvalg).
  - Husleje: posten "husleje" på boligen fra året efter salget.
  - `BoligAar` får `provenu`, `koebt` og `husleje`.
- Validering:
  - salgsår ≥ i år; købsår ≥ i år.
  - En købt bolig har ikke 1998-nedslaget.
  - Højst én helårsbolig ad gangen (perioderne må ikke overlappe).
- Advarsler: `SALG_FRITIDSBOLIG_SKAT` (forbehold om gevinst), `SALG_GAELD_STOERRE` (negativt provenu),
  `SALG_AELDRECHECK` (ældrechecken bortfalder efter salget), `SALG_1998_MISTES` (en købt bolig får ikke
  1998-nedslaget, som den solgte havde). Forenkling: `salg_indefrosset_forud`. Den skattefrie
  gevinst forklares i forklaringen.

## App og brugerflade

- `oversaet.py` og `visning.py`: felterne. Provenuet og købet vises i boligkortet og i tabellen år
  for år, og huslejen vises som en post.
- Boligkortet i guiden har et afsnit "Salg (valgfrit)" med salgsår, salgspris, salgsomkostninger,
  "Brug provenuet i udbetalingen", "Bagefter" (intet, leje eller køb) og husleje. Vælger borgeren
  køb, tilføjes en ny bolig med købsåret = salgsåret + 1, og fokus flyttes til den.
- Salgsåret på en bjælke i boligens kort i "Dine boliger" (pensionens tidslinje har ingen boligrækker,
  2026-12-02). Bjælken går fra i dag (eller købsåret) til salgsåret eller planens slutning. Enden kan
  trækkes med mus, finger og tastatur (006-mønstret: `forbindKontrol`), og der regnes forfra med det samme.
  Helt til højre beholdes boligen. En bolig, der købes bagefter, flytter med.
- Forklaringer, forenklinger og metodesiden.

## Test

- Regel: provenu og afgifter med tal.
- Golden:
  - salg uden køb: provenuet i planen hæver det faste beløb; urørt ændrer det ikke, men formuen stiger;
  - ældrecheck før og efter salget;
  - køb af en mindre bolig (afgifter, ingen 1998-nedslag);
  - leje (huslejen i boligudgiften, hovedtallet uændret);
  - negativt provenu;
  - par med 50/50.
  - Uden salg er alt uændret (SC-001).
- App og browser: felterne, "Bagefter: køb" opretter boligen, tidslinjerækken kan trækkes og bruges
  med tastatur, axe, 360 px, Pyodide = CPython.
