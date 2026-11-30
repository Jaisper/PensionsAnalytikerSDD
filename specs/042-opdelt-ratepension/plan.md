# Plan: Opdelt ratepension (042)

## Teknisk tilgang

**Kernen** (`src/pensionskerne/`):
- `model.py`: `Delordning(andel, udbetaling_start_alder, udbetaling_aar)`. `Ordning.opdeling: tuple[Delordning, ...]`
  (tom = uopdelt) og `Ordning.del_af: str | None` (kilde-id på en udfoldet delordning).
- `opdeling.py` (ny): `MAKS_DELORDNINGER = 3` og `ANDEL_TOLERANCE` (modelparametre, ikke lov). `valider_opdeling`
  (antal, andele, kun ratepension, ikke under udbetaling) og `udfold` (delordning `<id>#n` med saldo, indbetaling og
  gebyr × andel, egen start og varighed; afkastforløb, aktieandel, oprettet og tidligste alder arves).
- `fremskrivning.beregn`: `valider_opdeling` og `udfold` først, før branchestandarden og `valider`. Så gælder
  § 11 A-valideringen pr. delordning, og fejl peger på `ordninger[<id>#n].<felt>`. Er der delordninger: advarslen
  `OPDELING_TJEK_SELSKAB` og forenklingen `opdeling_indbetaling_efter_andel` (når der indbetales).
- `model.stopalder`: en opdelt ordnings første start er den tidligste delordnings.
- `optimering.py`: en opdelt ordning er uden for søgerummet (US3 kommer senere).

**App-laget** (`src/pensionsoverblik/`):
- `oversaet.py`: `opdeling: [{andel_pct, udbetaling_start_alder, udbetaling_aar}]` pr. ordning.
- `visning.py`: delordninger vises med kildens navn og "forløb n"; fejl i `ordninger[<id>#n]` vises ved forløbets
  felt.
- `katalog.py` og `forklaringer.toml`: advarslen og emnet `opdelt_ratepension` (tre niveauer).

**Brugerfladen** (`static/`):
- Ved en ratepension (guiden, ordningens kort): "Del op i flere forløb". Hvert forløb har andel i %, start og
  varighed; "Tilføj forløb" (højst 3) og "Saml igen". Andelene vises med summen. Gemmes i guidens JSON (024).

## Konstitutionstjek

- I (lov): delingen hviler på PBL § 41, stk. 1, nr. 3 og § 11 A (research.md). Ingen nye satser.
- II (register): ingen tal i `regler/`. Modelparametrene ligger i `opdeling.py` som `jaevn.py`'s.
- III: selskabets praksis vises som forbehold, ikke regel. Fordelingen af indbetalinger er en registreret forenkling.
- IV: test først: ækvivalens, håndregnede golden cases, egenskabstest, validering, browsertest med axe.
- VI: én kerne; udfoldningen sker i kernen, så CPython og Pyodide regner ens.
- X: ét valg, tekst og mønster, tastatur, 360/320 px.
- XI: intet nyt forlader browseren.
