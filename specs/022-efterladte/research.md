# Research: Hvad hvis min partner dør? (022)

Udført 2026-12-09 som clarify før plan (Princip III: loven er facit). Lovteksterne er hentet som XML fra Retsinformation
(`https://www.retsinformation.dk/eli/lta/<år>/<nr>/xml`). Den gældende udgave er fundet med Retsinformations søgning
samme dag.

| Lov | Udgave, der er læst |
|---|---|
| Lov om social pension (LSP) | LBK nr. 970 af 6.11.2026 |
| Lov om aktiv socialpolitik (LAS) | LBK nr. 793 af 11.9.2026 |
| Pensionsbeskatningsloven (PBL) | LBK nr. 1243 af 26.11.2024 |
| Boafgiftsloven (BAL) | LBK nr. 11 af 6.1.2023 (ændringen ved lov nr. 682/2024 er gennemgået og rører ikke § 3) |
| Personskatteloven (PSL) | LBK nr. 1284 af 14.6.2021 |
| Dødsboskatteloven (DBSL) | LBK nr. 426 af 28.3.2019 |
| Ejendomsskatteloven (ESL) | Lov nr. 678 af 3.6.2023 (se 014 research-014v R1007) |

## R1 Efterlevelsespension: tre måneder med begges pension – verificeret

LSP § 48: "Dør den ene af to samlevende ægtefæller eller samlevere, der begge modtager social pension, fortsætter
udbetalingen af pensionisternes sammenlagte pensioner (efterlevelsespension) i en periode svarende til 3 måneder fra
dagen efter dødsfaldet." Udbetalingen sker til den længstlevende.

- Det gælder kun, når **begge** modtager social pension (folkepension, førtidspension eller seniorpension).
- Det gælder både ægtefæller og samlevere.
- LSP § 39, stk. 2, nr. 3 og stk. 5: den længstlevendes pension omregnes til enlig fra dagen efter, at
  efterlevelsespensionen ophører. Uden efterlevelsespension sker det fra dagen efter dødsfaldet.
- LSP § 39, stk. 8: efter omregningen opgøres indtægtsgrundlaget for perioden fra omregningen til årets udgang.

## R2 Efterlevelseshjælp, når der ikke er efterlevelsespension – verificeret

LAS § 85 a (kapitel 10 a): Udbetaling Danmark yder efter ansøgning efterlevelseshjælp.
- Stk. 2: den efterlevende skal have boet sammen med afdøde de seneste 3 år. Hjælpen kan ikke gives sammen med
  efterlevelsespension.
- Stk. 3: højst 10.000 kr., fuld hjælp op til en beregnet årsindtægt på 160.000 kr., og intet over 250.000 kr.
- Stk. 4: årsindtægten omfatter 30 % af formue over 100.000 kr., også formue, der udløses ved dødsfaldet.
- § 109, stk. 1: beløbene reguleres årligt med satsreguleringsprocenten. Lovens tal er grundbeløb, og årets sats
  skal i registret med kilde, hvis den bruges.

Hjælpen er en engangsydelse og kræver ansøgning.

## R3 Rater fra afdødes ratepension til efterlevende – verificeret

PBL § 20, stk. 1, nr. 2: rater efter kontohaverens død er skattepligtig indkomst, når de i kraft af en
begunstigelse udbetales til ægtefælle, fraskilt ægtefælle, samlever eller livsarvinger under 24 år. Det samme
gælder løbende ydelser fra en livrente efter nr. 1. De er personlig indkomst hos modtageren.

PBL § 29, stk. 1, 3. pkt.: udbetales en rateopsparing eller livrente som engangsbeløb "efter den tidligere ejers
død", er afgiften 40 % i stedet for 60 %.

## R4 Kapitalpension og aldersopsparing ved død – verificeret

- PBL § 25, stk. 1, nr. 6: kapitalpension udbetalt "efter ejerens død" beskattes med en afgift på 40 % (registret:
  `ordning.kapitalpension.afgift`).
- PBL § 25 A: udbetalinger fra aldersopsparing i situationerne i § 25, stk. 1, nr. 1–8, også ved død, er
  afgiftsfri og indgår ikke i den skattepligtige indkomst.

## R5 Boafgift: ægtefæller fri, samlevere betaler – verificeret

- BAL § 3, stk. 1, litra a: arv og forsikringer, der tilfalder afdødes ikke separerede ægtefælle, er fri for boafgift.
- BAL § 3, stk. 1, litra b: indkomstskattepligtige pensionsudbetalinger (rater og livrenter) er fri for boafgift,
  **medmindre de svarer til en kapitalpension**.
- BAL § 1, stk. 1–2: boafgiften er 15 %. En samlever med fælles bopæl i de sidste 2 år (§ 1, stk. 2, litra d) betaler
  ikke tillægsboafgift. En samlever betaler altså 15 % af arv og kapitalpension over bundfradraget, men intet af
  rater og livrenter.

## R6 Skat i dødsåret: ægtefæller regnes sammen – verificeret

- PSL § 10, stk. 3: overførslen af uudnyttet personfradrag kræver, at ægtefællerne er samlevende "ved indkomstårets
  udløb". Efter dødsåret er den efterlevende enlig.
- DBSL § 63 gælder dødsåret, når den længstlevende overtager boet (uskiftet bo, udlevering efter dødsboskiftelovens
  §§ 22 og 34, eller eneste arving; DBSL § 58):
  - stk. 1 og 2: afdødes og den længstlevendes indkomst ansættes hver for sig, og den længstlevende betaler summen.
    Negativ kapitalindkomst modregnes i den andens positive.
  - stk. 3: uudnyttet personfradrag kan overføres.
  - stk. 4: bundfradraget efter PSL § 7, stk. 5 og fradraget i topskatten efter § 7 a kan overføres.
  - stk. 5: nedslaget efter PSL § 11, stk. 3 og 4, gælder.
- Skiftes boet på anden måde, gælder DBSL § 63 ikke, og så er der ingen overførsler i dødsåret.
- Samlevere har aldrig skatteoverførsler (PSL § 10, stk. 3 gælder kun gifte).

## R7 Boligskattegæld – verificeret i 014

ESL § 60, stk. 1: en længstlevende ægtefælle kan overtage indefrysnings- og pensionistlån på samme vilkår. Lån, der
ikke overtages, forfalder ved ejerskiftet (§ 59). ESL § 4, stk. 3: i uskiftet bo betaler den længstlevende
grundskylden. Se 014 research-014v R1007.

## R8 ATP ved død – uden for scope (uændret)

ATP Livslang Pension ophører ved død. Engangsbeløbet ved død før folkepensionsalderen er i ATP-loven og er ikke slået
op, fordi featuren ikke regner det (beslutning 2026-10-27, forenkling).

## R9 Livrentens dækning ved død – vilkår, ikke lov

Om en livrente fortsætter til den efterlevende, følger af aftalen med pensionsselskabet (ægtefælledækning,
garantiperiode). Loven fastsætter kun beskatningen (R3). Det forbliver et input pr. ordning, og uden oplysning
ophører livrenten (FR-002).

## Konsekvenser for kernen

- Civilstanden er i dag fast pr. profil (`Pensionsprofil.civilstand`). 022 kræver, at den efterlevende er gift
  eller samlevende til og med dødsåret og enlig fra året efter, både for ydelserne og for skatten.
- Kernen regner i hele år. Det kræver en beslutning om, hvordan dødsåret afrundes (se clarify).
