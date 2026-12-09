# Feature Specification: Hvad hvis min partner dør?

**Feature Branch**: `022-efterladte`

**Created**: 2026-10-27

**Status**: Draft – besluttet 2026-10-27; lovgrundlaget verificeret 2026-12-09 ([research.md](research.md)); clarify afsluttet 2026-12-09, klar til plan

**Input**: Idéliste punkt 5: "Et efterladtescenarie bygget på 012: enlig-satser for
pensionstillæg, ophør af livrente uden ægtefælledækning og pensioner til begunstigede."

**Grundlag**:
- 012: husstanden med to fulde profiler, koblet efter loven.
- 018/019: scenarier i baggrunden og tabellen "Hvad hvis …".
- 013: opsparing uden for pension (afdødes del).

## Problem

De fleste beregnere overser, hvad der sker med økonomien, når den ene i et par dør. Pensionstillægget
skifter til enlig-satser, livrenten kan ophøre, og skattefordelene mellem ægtefæller bortfalder.

## Lovgrundlag (første research 2026-10-27)

| Kobling | Kilde | Status |
|---|---|---|
| Efterlevelsespension: lever begge af social pension og bor sammen, fortsætter begges pension til den efterlevende i 3 måneder fra dagen efter dødsfaldet; derefter enlig-sats | LSP § 48 og § 39, stk. 2, nr. 3 og stk. 5 (LBK nr. 970/2026, læst) | verificeret (research R1) |
| Efterlevelseshjælp, hvis der ikke er efterlevelsespension: højst 10.000 kr. (grundbeløb, satsreguleres), indkomstprøvet, kræver 3 års samliv og ansøgning | LAS § 85 a og § 109 (LBK nr. 793/2026, læst) | verificeret (R2) |
| Rater og livrente fra afdødes ordning til begunstiget ægtefælle, samlever eller barn under 24 år er personlig indkomst | PBL § 20, stk. 1, nr. 1–2 (LBK nr. 1243/2024, læst) | verificeret (R3) |
| Udbetales raterne som engangsbeløb efter død, er afgiften 40 % i stedet for indkomstskat | PBL § 29, stk. 1, 3. pkt. | verificeret (R3) |
| Kapitalpension efter død: afgift 40 %. Aldersopsparing efter død: skattefri | PBL § 25, stk. 1, nr. 6 og § 25 A | verificeret (R4) |
| Livrente ophører ved død, medmindre der er valgt ægtefælledækning eller garantiperiode | Pensionsselskabernes vilkår | vilkår, ikke lov (R9): input pr. ordning |
| Ægtefæller betaler ikke boafgift. Samlevere (fælles bopæl i 2 år) betaler 15 % af arv og kapitalpension, men ikke af rater og livrenter | BAL § 1, stk. 1–2 og § 3, stk. 1, litra a–b (LBK nr. 11/2023, læst) | verificeret (R5) |
| Formuegrænsen og pensionstillægget bliver enlig-satser | LSP § 29, § 72 d | verificeret (kernen) |
| Overførsel af personfradrag mellem ægtefæller kræver samliv ved årets udløb. I dødsåret kan den længstlevende, der overtager boet, overføre personfradrag og bundfradrag (DBSL § 63). Fra året efter er den efterlevende enlig | PSL § 10, stk. 3; DBSL §§ 58 og 63 (LBK nr. 426/2019, læst) | verificeret (R6) |
| En længstlevende ægtefælle kan overtage indefrysnings- og pensionistlån; i uskiftet bo betales grundskylden af den længstlevende | ESL § 4, stk. 3, § 59 og § 60, stk. 1 | verificeret (014 research-014v R1007) |

## Clarifications

- **Besluttet 2026-10-27 (som foreslået):** Hvem dør, og hvornår? → borgeren vælger "din partner" eller "dig"
  og en alder. Standard er partnerens forventede levealder (019).
- **Besluttet 2026-10-27 (som foreslået):** Ægtefælledækning på livrenten. PensionsInfo-rapporten kan indeholde den.
  → et felt pr. livrente ("fortsætter til efterlevende: nej / X år / livsvarigt, Y %"),
  standard nej. Det aflæses fra rapporten, hvis det står der.
- **Besluttet 2026-10-27 (som foreslået):** Afdødes ratepension og kapitalpension. → den efterlevende
  ægtefælle fortsætter raterne (personlig indkomst). Kapitalpension og aldersopsparing udbetales
  til den efterlevende; afgiften slås op før plan.
- **Besluttet 2026-10-27 (som foreslået):** ATP ved død. → uden for scope (ATP Livslang Pension ophører;
  eventuelle engangsbeløb er sjældne). Registreres som forenkling.
- **Besluttet 2026-10-27 (som foreslået):** Samlevende (ikke gift). → samme ydelsesregler, men ingen
  skattefordele og arv kun ved testamente. Vis en advarsel.

### Session 2026-12-09 (clarify mod primærkilder)

- Q: Hvordan regnes dødsåret, når kernen regner i hele år? → A: **Dødsfaldet sker 1. januar i det valgte år.** Var
  begge pensionister, får den efterlevende efterlevelsespension i 3 måneder (begges sociale pension, LSP § 48) og
  er derefter enlig resten af året (§ 39, stk. 5). Ellers er den efterlevende enlig fra 1. januar. Afdødes
  uudnyttede personfradrag overføres ikke i dødsåret, selvom DBSL § 63 tillader det. Det er en forsigtig forenkling
  og registreres.
- Q: Afdødes opsparing for samlevere? → A: **Kun begunstigede pensioner.** Rater og livrente er personlig indkomst
  (PBL § 20). Kapitalpension får 40 % afgift (PBL § 25, stk. 1, nr. 6) og derefter 15 % boafgift over bundfradraget
  (BAL § 1, § 3, stk. 1, litra b). Aldersopsparing er skattefri (PBL § 25 A). Den frie opsparing går ikke videre,
  fordi der ikke antages et testamente. En advarsel nævner testamente. Ægtefæller får både pensioner og fri
  opsparing uden boafgift (BAL § 3, stk. 1, litra a).
- Q: Efterlevelseshjælp (LAS § 85 a)? → A: **Kun i forklaringen.** Den regnes ikke med og registreres som en
  forenkling.

## User Scenarios (kort)

- **US1 (P1)**: I tabellen "Hvad hvis …" står "Hvis din partner dør som X-årig": dit faste beløb
  før og efter, i dagens kroner.
- **US2 (P1)**: Forklaringen (020) siger, hvad der ændrer sig: tre måneders efterlevelsespension,
  enlig-satser, livrenten ophører eller fortsætter, raterne fra afdødes ratepension.
- **US3 (P2)**: Afdødes opsparing uden for pension og udbetalte pensioner indgår i den
  efterlevendes opsparing (ingen boafgift for ægtefæller).

## Requirements (udvalg)

- **FR-001**: Scenariet er en ny beregning af den efterlevende som enlig fra dødsåret, med
  overgangsregler i dødsåret og de tre måneder efter.
- **FR-002**: Livrentens dækning er et input pr. ordning. Uden oplysning ophører den (forsigtigt).
- **FR-003**: Alle nye satser og frister i registret med kilde (Princip II).
- **014k (2026-12-08)**: Ved dødsfald kan en efterlevende ægtefælle overtage pensionistlånet, så det
  ikke forfalder (014 research-014k R902). Efterladte MUST vise, om ægtefællen kan bære boligudgiften
  med grundskylden betalt eller lånt videre.

## Afhængigheder og størrelse

- Bygger på 012, 018 og 019. Mellemstor. Den største usikkerhed er dækningen på livrenter og
  reglerne for afgift ved død, som skal verificeres før plan.
