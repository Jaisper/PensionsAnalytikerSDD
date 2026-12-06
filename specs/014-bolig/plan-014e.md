# Plan: Bolig (014), del 014e – boligværdi og prisudvikling

Metoden: [spec.md](spec.md) "Boligværdi og prisudvikling (014e)" med beslutningerne 2026-12-06.
Data og prøveberegning: [research-014e.md](research-014e.md).

## Overblik

Borgeren vælger i "Dine boliger" **Prisudvikling**: "Følger inflationen" (standard, som i dag) eller
"Som historisk for dit område" (vindue: hele serien fra 1992, 20 eller 10 år). Med historik vokser
boligens værdi og vurderinger realt med det forventede niveau, og panelet viser værdi og friværdi
som lav, forventet og høj plus en lille graf over områdets reale priser siden 1992.

Hovedtallet påvirkes ikke af værdien (friværdi er ikke likvid, FR-004). Vurderingerne påvirker
boligskatten og dermed boligudgiften og "tilbage efter boligudgifter".

## Data (register)

- `register/boligpriser.toml` (nyt, ét udtræk, ikke pr. satsår): EJ56 som årsgennemsnit af hele
  år 1992–2025 pr. område (hele landet, regioner, landsdele) og kategori, og PRIS8 1992–2025. Hver
  tabel med kilde, tabel-id, hentedato og bemærkningen om foreløbige kvartaler. Kun hele år.
- `register/kommuner_2026.toml`: tabellen `[landsdel]` (kommune → landsdelskode) og
  `[landsdel_region]` (landsdel → region) fra DST's nomenklatur, med kilde.
- `scripts/hent_boligpriser.py`: henter EJ56, PRIS8 og nomenklaturen fra Danmarks Statistik og
  skriver TOML-filerne. Køres manuelt, når data opdateres; udtrækket committes (SC-005, som
  kommuneregistret). Kun standardbiblioteket.
- `register/__init__.py` og `opslag.py`: `boligpriser()` og `landsdel(kommune)` med sporing.

## Kernen

- `pensionskerne/boligpris.py` (nyt, rene funktioner, modelkonstanter i modulet som `jaevn.py`):
  - `KRYMPNING = 0.5`, `Z_10_90 = 1.28`, `MIN_HELE_AAR = 20`.
  - `kategori(boligtype)`: parcelhus og rækkehus → 0111, ejerlejlighed → 2103, sommerhus → 0801.
  - `omraade(kommune, kategori, o)`: landsdel; mangler data eller under 20 hele år → region → hele
    landet. Returnerer koden og en årsag, hvis der er faldet tilbage.
  - `real_serie(omraade, kategori, o)`: årsindeks / PRIS8.
  - `niveauer(serie, vindue)`: forventet = KRYMPNING · geometrisk realvækst i vinduet; σ =
    standardafvigelsen af de årlige reale ændringer i vinduet.
  - `vaekstfaktor(forventet, sigma, t, niveau)`: (1 + forventet ∓ Z · σ / √t)^t for t ≥ 1 år frem.
    Båndet for år t bruger n = t (gennemsnittet over t år), så det vider sig ud som en tragt.
- `model.Antagelser`: `boligpris: Literal["inflation", "historisk"] = "inflation"` og
  `boligpris_vindue: int | None = None` (None = hele serien).
- `model.BoligAar`: `vaerdi_lav`, `vaerdi_hoej` (lig `vaerdi` ved inflation), og
  `prisudvikling` på `Fremskrivning` pr. bolig: område, årsag, vindue, forventet, σ.
- `fremskrivning._med_boliger`: med historik ganges vurderinger og værdi med
  `vaekstfaktor(…, "forventet")` oven i inflationen; `vaerdi_lav/hoej` med lav og høj. Skatten følger
  det forventede forløb (forenkling). Markeringer: `bolig_vurdering_foelger_inflation` kun ved
  inflation; ved historik `boligpris_historisk` og `boligpris_uafhaengige_aar`.
- Advarsler: `BOLIGPRIS_HISTORIK` (altid ved historik: rentefaldet efter 1993 kan ikke gentages) og
  `BOLIGPRIS_FAA_HANDLER` (område faldet tilbage eller under 20 hele år, US3 scenarie 3).

## App og brugerflade

- `oversaet.py`: `antagelser.boligpris` og `antagelser.boligpris_vindue`.
- `visning.py`: `boliger.liste[*]` får `vaerdi_lav`, `vaerdi_hoej`, `frivaerdi_lav`, `frivaerdi_hoej`
  og `prisudvikling` (områdets navn, vindue, forventet, lav og høj pr. år for planens længde, og den
  reale serie siden 1992 til den lille graf).
- `static`: i "Dine boliger" et valg "Prisudvikling" med vindue; regner forfra som de øvrige
  antagelser. Friværdidiagrammet får et bånd (lav–høj) og en linje for forventet; en lille graf over
  områdets reale prisindeks med tekstalternativ. Kilden (EJ56, PRIS8, hentedato) vises.
- Forklaringer på tre niveauer: `boligpris_historisk`, `krympning`, `boligpris_spaend`, de to
  advarsler og de nye forenklinger. Metodesiden afsnit 6.9.

## Test først

- `tests/register/test_boligpriser.py`: udtrækket er komplet (11 landsdele, 3 kategorier, kendte
  huller), PRIS8 dækker 1992–2025, alle 98 kommuner har en landsdel (SC-005).
- `tests/regler/test_boligpris.py`: formlerne mod en uafhængig beregning (geometrisk vækst, σ,
  krympning, tragt), kategori og fald tilbage: ejerlejligheder på Bornholm og sommerhuse i Byen
  København → Region Hovedstaden; enfamiliehuse på Bornholm (data først fra 2006, under 20 hele år)
  → Region Hovedstaden.
- `tests/golden/test_boligpris.py`: "inflation" giver præcis samme resultat som i dag (SC-001);
  "historisk" for et parcelhus i Aarhus (Østjylland): værdien vokser med forventet; boligskatten
  stiger; hovedtallet er uændret; advarslerne.
- App, visning og browser (axe, 360 px, Pyodide = CPython).
