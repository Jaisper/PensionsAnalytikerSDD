# Tasks: Bolig (014), del 014k – indefrysning og pensionistlån

Test først (Princip IV). Research: [research-014k.md](research-014k.md).

## Trin 1: afklaring

- [x] T901 Gamle lån, dødsfald og ægtefælle, pensionistlån efter 2024 (R901–R903). Q/A i spec'en.

## Trin 2: kernen

- [x] T902 `tests/golden/test_bolig_014k.py`: tre gældsdele, pensionistlån over 10 år, stop uden friværdi, kun
  én ejendom, kun danske ejerboliger, fravalg af indefrysning, ingen fradrag, indfrielse ved salg (SC-010).
- [x] T903 Model (`Bolig`, `BoligAar`), registerposter (`ejendom.indefrysning.rente_gammel`,
  `ejendom.pensionistlaan.rente` for 2026 og 2027), `regler/ejendomsskat.Boligskattegaeld` og `pensionistlaan`.
- [x] T904 Fremskrivning: tre dele, pensionistlån fra folkepensionsalderen (person eller ægtefælle), friværdi,
  fravalg, salg (forudberegning med alle tre dele). Validering. Advarsler og forenkling.

## Trin 3: app og brugerflade

- [x] T905 `oversaet`, `visning` (dele og opdeling pr. måned), boligkortets felter, forklaringskatalog og
  advarselskatalog.
- [x] T906 Browsertest: felterne i boligkortet, pensionistlånet i opdelingen, axe og 360 px.

## Trin 4: andre specs

- [x] T907 015 og 022: boligskattegælden forfalder ved ejerskifte; ægtefællen kan overtage pensionistlånet.
