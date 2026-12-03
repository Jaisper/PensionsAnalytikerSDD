# Research: Bolig (014), del 014b – lån og negativ kapitalindkomst

Læst 2026-12-02. Primærkilden er personskatteloven (PSL), LBK nr. 1284 af 14. juni 2021, læst som PDF fra
retsinformation.dk. Satserne for 2026 og 2027 er tjekket mod Skatteministeriets oversigt "Satser og
beløbsgrænser i lovgivningen: Personskatteloven". Senere ændringer af PSL (fx mellemskatten, L 138
2023-24) rører ikke §§ 4, 6, stk. 3, og 11 ifølge satsoversigten, men det tjekkes i lovteksten (T101).

## R101 Renter og bidrag er kapitalindkomst – afklaret

- Kapitalindkomst er nettobeløbet af bl.a. renteindtægter og **renteudgifter** (PSL § 4, stk. 1, nr. 1).
- **Bidrag**: "Løbende bidrag til reservefonds og administration til realkreditinstitutioner er
  fradragsberettiget ved indkomstopgørelsen" (DJV C.H.3.2.3.3). Fradraget gives som for renter, når
  ydelsen forfalder (ligningslovens § 5, stk. 1, LBK nr. 1500 af 24/11/2025, læst). Det er derfor
  kapitalindkomst som renteudgiften (PSL § 4, stk. 1, nr. 1). Ligningslovens § 5 C handler om
  vedhængende renter og er ikke hjemlen. Et indskud til reservefonden ved stiftelse er ikke
  fradragsberettiget og modelleres ikke.
- Renten på indefrysningslån kan **ikke** trækkes fra (014a, R005). Den indgår derfor ikke.
- Afdrag er ikke en udgift i skattemæssig forstand og påvirker ikke skatten.

## R102 Negativ nettokapitalindkomst i skatten – afklaret

| Skat | Grundlag | Kilde |
|---|---|---|
| Kommune- og kirkeskat | Skattepligtig indkomst = personlig indkomst + nettokapitalindkomst (også negativ) − ligningsmæssige fradrag | PSL §§ 1–4; KSL |
| Bundskat | Personlig indkomst + **positiv** nettokapitalindkomst. For gifte modregnes den enes negative i den andens positive | PSL § 6, stk. 1 og 3 |
| Mellem-, top- og toptopskat | Kun positiv nettokapitalindkomst over bundfradraget (for gifte samlet) | PSL § 7, stk. 1 og 5 (uændret i kernen) |
| Skattenedslag | 8 % af den negative nettokapitalindkomst op til 50.000 kr. Nedslaget trækkes fra statsskatterne, derefter kommune- og kirkeskat | PSL § 11, stk. 1–2; satser 2026: 8 % og 50.000 kr., ureguleret |
| Gifte | Den ene ægtefælles ubrugte grænse lægges til den andens (positiv nettokapitalindkomst modregnes først). Et nedslag, der ikke kan udnyttes, modregnes i ægtefællens skatter | PSL § 11, stk. 3–4 |

- **Værdien af et rentefradrag** er derfor kommune- og kirkeskatten plus 8 % op til 50.000 kr.,
  i alt ca. 33 % i de fleste kommuner, og kun kommune- og kirkeskatten over 50.000 kr.
- **Personfradraget**: Er den skattepligtige indkomst lavere end personfradraget, kan en del af
  fradragets skatteværdi ikke udnyttes og overføres efter § 10, stk. 3 (gifte). Det håndterer kernen
  i dag.
- **Pensionstillægget**: Kun positiv kapitalindkomst lægges til indtægtsgrundlaget (LSP § 29, stk. 1,
  nr. 1; spec, afklaring 2026-12-01). Det samme gælder grundlaget for pensionistnedslaget (ESL § 26).
  Kernen skal derfor bruge `max(0, nettokapitalindkomst)` begge steder.

## R103 Ydelse på realkreditlån – afklaret (modelvalg)

- Et realkreditlån betales i **fire terminer** om året. Ydelsen er en annuitet på restgælden med
  kvartalsrente = pålydende rente / 4 over restløbetiden i kvartaler. Bidraget er bidragssatsen / 4
  af restgælden ved hver termin og lægges oven i. Et banklån regnes ens med tolv terminer.
- **Afdragsfrihed** til et år: kun rente og bidrag til og med det år. Bagefter er ydelsen en annuitet
  over den resterende løbetid. Advarsel, når afdragsfriheden slutter efter pensionsstart, med ydelsen
  før og efter (spec US2, scenarie 4).
- **Variabel rente** (F-lån): den nuværende rente holdes fast (produktejer 2026-12-01). Et scenarie med
  +2 procentpoint fra næste rentetilpasning kommer i usikkerheden, ikke i hovedtallet (T112).
- SC-003: Ydelsen skal stemme med et realkreditinstituts låneberegner inden for 1 kr. pr. måned for
  tre lån. Testtallene tastes fra en offentlig låneberegner og står i testen med dato og kilde.
- Lånene er nominelle. Ydelsen falder derfor i dagens kroner med inflationen.

## R104 Hovedtal og "Heraf til bolig" – afklaret (FR-007)

- Hovedtallet er stadig det faste beløb efter skat. Rentefradraget sænker skatten og hæver derfor
  hovedtallet. Ydelsen trækkes ikke fra hovedtallet.
- "Heraf til bolig" bliver boligskat + rente + bidrag + afdrag pr. måned i det første år med det faste
  beløb. "Tilbage efter boligudgifter" er hovedtallet minus det.
- "Find bedste plan" trækker boligudgifterne fra målet, som boligskatten i 014a.
- Friværdien er værdien minus restgælden og den indefrosne gæld, gange ejerandelen.

## Kilder

- [Personskatteloven, LBK nr. 1284 af 14/6/2021 (PDF)](https://www.retsinformation.dk/eli/lta/2021/1284/pdf): §§ 3, 4, 6, 11
- [Skatteministeriet, satser og beløbsgrænser: Personskatteloven](https://svmn.dk/tal-og-metode/satser/satser-og-beloebsgraenser-i-lovgivningen/personskatteloven)
- [Ligningsloven, LBK nr. 1500 af 24/11/2025 (PDF)](https://www.retsinformation.dk/eli/lta/2025/1500/pdf): § 5, stk. 1
- [DJV C.H.3.2.3.3, renter på lån i fast ejendom](https://tax.dk/jv/ch/C_H_3_2_3_3.htm) (gengivelse af Den juridiske vejledning)
