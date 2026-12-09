# Feature Specification: Bolig – værdi, prisudvikling, gæld og friværdi

**Feature Branch**: `014-bolig`

**Created**: 2026-10-27 · **Revideret**: 2026-12-01

**Status**: Draft – revideret 2026-12-01 (udvidet med boligværdi og prisudvikling, lån og afdrag,
lejebolig, flere boliger og boliger i udlandet). Afklaret 2026-12-01; plan for 014a i plan.md.

**Input**: 013's afgrænsning: "014 Bolig og friværdi: bliv boende, nedskalering i et valgt år,
seniorlån/belåning (negativ kapitalindkomst), ejendomsværdiskat og grundskyld. Friværdi tæller ikke
som likvid formue." Udvidet 2026-12-01: "Boliger også et relevant område. Værdi. Forventet stigning
for områder (gerne baseret på historik). Gæld. Afdrag. Friværdi. Også hvis andet er relevant."
Og: "1 bolig og 2 sommerhuse, et af dem i Sverige – man skal kunne tilføje, vælge type af hus og
land."

**Grundlag**:
- 013/013b: husstandsbalancen har passiver i modellen, men de bruges ikke endnu. Trækrækkefølgen kan
  placere et salgsprovenu.
- Kernen modellerer ikke negativ kapitalindkomst i dag (`ingen_renteudgifter` i
  forenklingsregistret).
- Kommunen findes allerede i profilen (kommuneskat, `kommuner_2026.toml`).
- 015 (arv), 020 (forklaring), 021 (næste krone: afdrag), 022 (efterladte), 024 (gem lokalt),
  031/034 (ophørsadvarsler som mønster), 035 (branchestandard: tre niveauer)

## Problem

Boligen er for mange den største formue og den største udgift. Boligskatter, renter, afdrag og et
eventuelt salg påvirker både hvad der er tilbage at leve for, pensionstillægget, ældrechecken og
arven. I dag ser PensionsAnalytikeren kun indkomstsiden.

## Opdeling

| Del | Indhold | Prioritet |
|---|---|---|
| **014a** | Boligskatter: ejendomsværdiskat og grundskyld år for år, nedslag for ejere fra 1998, indefrysning | P1 |
| **014b** | Lån: restgæld, ydelse (rente, bidrag, afdrag), afdragsfrihed, fradrag og skattenedslag | P1 |
| **014e** | Boligværdi og prisudvikling: værdi i dag og fremskrivning pr. område ud fra historik, tre niveauer | P1 |
| 014c | Salg og nedskalering i et valgt år: provenu til opsparing (013), ny bolig eller leje | P2 |
| 014f | Lejebolig: husleje og boligstøtte for pensionister (modregnes i indkomst) | P2 |
| **014g** | Flere boliger: helårsbolig plus fritidsboliger, valgfri type og land (Danmark, Sverige, andet land), sameje | P2 |
| **014k** | Indefrysning og pensionistlån: gammel og ny indefrysningsgæld hver med sin rente, pensionistlån til hele grundskylden, forfald ved salg og død | P1 |
| 014d | Belåning af friværdien som indtægtskilde: nedsparingslån, tillægslån, afdragsfrihed | P3 |
| 014h | Andelsbolig | P3 |

Rækkefølge: 014a → 014b → 014e → 014g → 014c → 014f → 014d → 014h → 014k (014k bygger på 014a og 014c). Datamodellen (FR-001) er
flere boliger fra start, også selv om 014a–e kun beregner danske boliger, så 014g ikke kræver
ombygning. 014e kan bygges parallelt med 014b,
fordi den kun påvirker værdien, ikke cashflowet, før 014c.

## Lovgrundlag og kilder (Princip III)

| Regel | Kilde | Status |
|---|---|---|
| Ejendomsværdiskat 5,1 promille af grundlaget op til grundbeløbet, 14,0 promille over. Grundbeløbet er 9.200.000 kr. (2024-niveau) og reguleres hvert andet år fra 2026 med et ejerboligværdiindeks | ESL § 22, stk. 1–3 (efter lov nr. 562/2025); Skatteministeriets satser | verificeret; 9.007.000 kr. i 2026 og 2027 |
| Grundlag: 80 % af ejendomsværdien ansat for det forudgående indkomstår; intet skattestop længere | ESL § 13, stk. 2 (læst) | verificeret |
| Nedslag for ejere, der har erhvervet boligen senest 1. juli 1998: 1,0 promille af grundlaget (§ 23) plus 2,1 promille, højst 1.200 kr. pr. boligenhed, men ikke for ejerlejligheder (§ 24). Nedslaget bortfalder ved ejerskifte, dog ikke mellem ægtefæller | ESL §§ 23–24 (lov nr. 678/2023, læst) | verificeret (oprindelig lov; ændringer tjekkes i T001) |
| **Pensionistnedslag**: 6.000 kr. pr. boligenhed (2.000 kr. for fritidsboliger), når ejeren eller ægtefællen har nået folkepensionsalderen. Nedslaget aftrappes med 5 % af indkomsten over et grundbeløb (174.600 kr., 2010-niveau; for gifte 268.600 kr. samlet), så det virker som 5 % ekstra marginalskat på pensionsudbetalinger i aftrapningen | ESL §§ 25–26; Skatteministeriets satser | verificeret; 239.800 / 368.800 kr. i 2026 |
| **Skatterabat** for ejere, der overtog boligen senest 31. december 2023: forskellen mellem 2024-skatten efter nye og gamle regler. Den er fastholdt nominelt og bortfalder ved ejerskifte. Borgeren taster beløbet (kan ikke beregnes uden de gamle regler) | ESL §§ 36–43 (læst) | verificeret |
| Grundskyld: kommunal promille af grundværdien. 2026: fra 3,10 ‰ (Frederiksberg) til 17,70 ‰ (Varde); København 5,10, Odense 5,70, Aarhus 6,00. Separat promille for produktionsjord (landbrug og skov) | Ejendomsskatteloven; [Skatteministeriet, top 20 2026](https://svmn.dk/tal-og-metode/satser/statistik-i-kommunerne/kommuneskatteprocenter-og-grundskyldspromiller-top-20-2026); [Skatteministeriet, oversigt over kommuneskatter](https://svmn.dk/tal-og-metode/satser/oversigt-over-kommuneskatter) (alle 98 kommuner, 2007–2027); [Vurderingsportalen](https://www.vurderingsportalen.dk/landbrug-og-skov/beskatning/grundskyld/) (2027 inkl. produktionsjord) | verificeret: alle 98 kommuner fra kommuneskattesatser_2026.xlsx i `kommuner_2026.toml`; loft 30 promille (ESL § 28, stk. 1) |
| Indefrysning (permanent ordning fra 2024): stigninger i grundskyld og ejendomsværdiskat indefryses som et statsligt lån **med rente**, med panteret i ejendommen uden tinglysning. Betales ved salg eller kan indfries før. Kan fravælges pr. indkomstår på forskudsopgørelsen | Ejendomsskatteloven; [Vurderingsportalen](https://www.vurderingsportalen.dk/ejerbolig/boligskat/indefrysningslaan/); [Ældre Sagen](https://www.aeldresagen.dk/viden-og-raadgivning/vaerd-at-vide/b/bolig/ejendomsskat/indefrysning-af-stigninger-i-grundskyld-og-ejendomsvaerdiskat) | verificeret: ESL §§ 46–52, § 56 og §§ 59–61 (lov nr. 678/2023). Også stigninger i ejendomsværdiskat af boliger i udlandet (§ 47, § 56, stk. 2; research-014v R1004) |
| Lån for indefrosne grundskyldsstigninger 2018–2023 (midlertidig ordning, kun grundskyld) ligger i kommunerne og er "fortsat rentefri" | [Vurderingsportalen](https://www.vurderingsportalen.dk/ejerbolig/boligskat/indefrysningslaan/) | afklaret (research-014v R1005): LBK 256/2021 kap. 2 har ingen rentebestemmelse. Lånene får rente efter ESL § 61, når Skattestyrelsen overtager dem (ESL §§ 66–68). Skatteministeren fastsætter tidspunktet (§ 83, stk. 3), og der er ingen bekendtgørelse pr. 2026-12-09. Både Vurderingsportalen og Nordea har altså ret |
| Pensionistlån (014k): folkepensionister (eller ægtefælle) og efterlønsmodtagere kan låne til betaling af hele grundskylden. Ordningen er fra 2024 overgået fra kommunerne til Skatteforvaltningen; vilkårene er i hovedtræk de samme. Kræver friværdi i forhold til den seneste offentlige vurdering (tinglyst sikkerhed, ingen kreditværdighedsvurdering). Kun én ejendom. Samme rente som indefrysningslån (2,16 % i 2026) | Lov om lån til betaling af ejendomsskatter (LBK nr. 256 af 25/02/2021) § 1; Den juridiske vejledning C.H.4.8.6; [Ældre Sagen, pensionistlån](https://www.aeldresagen.dk/viden-og-raadgivning/vaerd-at-vide/b/bolig/ejendomsskat/pensionistlaan) | verificeret: ESL §§ 53–55 og 57–65 (lov nr. 678/2023). Kun én ejendom (§ 53, stk. 3). Sikkerhed inden for friværdien, lån til 95 % af rammen (§ 57, stk. 2–4; 95 %-grænsen er ikke modelleret, R1008) |
| Indefrysningslån og pensionistlån forfalder ved salg og som udgangspunkt ved dødsfald | Ejendomsskatteloven; lov om lån til betaling af ejendomsskatter; [Nordea](https://www.nordea.com/da/nyhed/her-er-alt-du-boer-vide-om-dine-boligskattelaan) | verificeret (R1007): lånene forfalder ved ejerskifte (ESL § 59). Ægtefællen og en længstlevende ægtefælle kan overtage dem på samme vilkår (§ 60, stk. 1). I uskiftet bo betaler ægtefællen grundskylden (§ 4, stk. 3) |
| Indefrysning vælges eller fravælges pr. indkomstår på forskudsopgørelsen; lånet kan indfries helt eller delvis via boligskattelaan.skat.dk | [Ældre Sagen](https://www.aeldresagen.dk/viden-og-raadgivning/vaerd-at-vide/b/bolig/ejendomsskat/indefrysning-af-stigninger-i-grundskyld-og-ejendomsvaerdiskat) | sekundær |
| Rente på indefrysningslån: grundrenten (gennemsnit af den effektive rente på alle udestående realkreditobligationer de 12 måneder før 1. oktober året før) med 25 % nedslag. Grundrente 2025: 3,54 %, 2026: 2,88 %, 2027: 3,02 %. Rente efter nedslag 2025: 2,66 %, 2026: 2,16 %, 2027: 2,27 %. Renten tilskrives lånet, men **der beregnes ikke renters rente** (ESL § 61, stk. 1; research-014v R1006). Kernen lægger årets rente af hovedstolen til ved årets udgang. Den løber fra 1. januar året efter indkomståret. **Renten kan ikke trækkes fra** | ESL § 61, stk. 1–3 (lov nr. 678/2023, læst); lov om lån til betaling af ejendomsskatter (LBK nr. 256 af 25/02/2021) § 3, stk. 1 og § 5, stk. 3 (læst); [Skatteministeriet, lånerente](https://svmn.dk/tal-og-metode/satser/statistik-i-kommunerne/laanerente-for-ejendomsskat); [Vurderingsportalen](https://www.vurderingsportalen.dk/ejerbolig/boligskat/indefrysningslaan/) | verificeret (sats, fradrag og simpel rente). Satsen for ordningen fra 2024 følger af ESL § 61, stk. 2–3 |
| Renteudgifter og bidrag fradrages i kapitalindkomsten | PSL § 4, stk. 1, nr. 1; LL § 5, stk. 1 og § 15 J, stk. 1; Den juridiske vejledning C.A.11.2 | verificeret: fradragsretten for renter og bidrag (LL § 15 J). At bidrag er kapitalindkomst, er praksis (R1010) |
| Skattenedslag for negativ nettokapitalindkomst: 8 % (fra 2019) af den negative nettokapitalindkomst op til 50.000 kr. Grænsen reguleres ikke. Nedslaget modregnes i skatterne efter §§ 6, 7, 7 a og 8, § 8 a, stk. 2, § 8 c, kommuneskat og kirkeskat i den rækkefølge. For gifte forhøjes den ene ægtefælles grænse med den andens uudnyttede del (stk. 3), altså højst 100.000 kr. i alt | PSL § 11, stk. 1–3 (LBK nr. 1284 af 14/06/2021, læst); [Skatteministeriet, satser 2026–2027](https://svmn.dk/tal-og-metode/satser/satser-og-beloebsgraenser-i-lovgivningen/personskatteloven) | verificeret (2021-LBK; nyere LBK skal tjekkes for ændringer) |
| Pensionstillæggets indtægtsgrundlag: personlig indkomst "med tillæg af **positiv** kapitalindkomst". Negativ kapitalindkomst (renteudgifter) trækkes **ikke** fra. Rentefradraget giver altså ikke højere pensionstillæg, og et lån ændrer kun tillægget gennem formue og likviditet | LSP § 29, stk. 1, nr. 1 (LBK nr. 1123 af 21/10/2024, læst) | verificeret (2024-LBK er historisk; nyere LBK skal tjekkes for ændringer) |
| Friværdi er ikke likvid formue (ældrecheck) | LSP § 72 d, stk. 2 | verificeret |
| Gevinst ved salg af egen helårsbolig er skattefri (parcelhusreglen) | Ejendomsavancebeskatningsloven § 8, stk. 1 (LBK nr. 132/2019, læst) | verificeret (R1003): grund under 1.400 m² eller ikke udstykningsegnet |
| Tinglysningsafgift ved skøde og pant: fast afgift plus en procent af købesum/pantsum | Tinglysningsafgiftsloven § 4 og § 5 a (LBK nr. 307/2025 og lov nr. 168/2020, læst) | verificeret (R1009): skøde 1.850 kr. + 0,6 %, pant i fast ejendom 1.825 kr. + 1,25 % fra 2026 |
| Nedsparingslån: belåning op til 60 % af værdien; gældsfaktorkravet gælder ikke ved tilstrækkelig sikkerhed | Finanstilsynet (2022); [Bolius](https://www.bolius.dk/pensionist-saadan-faar-du-et-laan-i-din-frivaerdi-99227) | sekundær |
| Boligydelse for folkepensionister (lejere): 75 % af boligudgiften + tillæg − 22,5 % af husstandsindkomsten over en grænse; egenbetaling mindst 11 % af indkomsten; loft over boligudgift og ydelse; areal 65 m² + 20 m² pr. ekstra person; formuetillæg 10/20 % | Lov om individuel boligstøtte §§ 2, 4, 8, 8 a, 12, 14, 21, 23, 24, 33 (LBK nr. 995 af 01/07/2025, læst); [bm.dk, satser 2026](https://bm.dk/satser/satser-for-2026/boligstoette) | verificeret |
| Boligydelse for pensionister i ejer- og andelsbolig ydes som lån | Lov om individuel boligstøtte § 31 (LBK nr. 995 af 01/07/2025, læst) | verificeret |
| Boligstøtte er skattefri | Ligningsloven § 7 F; Den juridiske vejledning C.A.2.5.2.7 | sekundær |
| Renter på lån efter lov om individuel boligstøtte kan ikke fradrages | Den juridiske vejledning C.A.11.2 | sekundær |
| **Udenlandsk ejendom (014g)**: Personer med fuld skattepligt til Danmark betaler dansk ejendomsværdiskat af udenlandske ejerboliger og fritidsboliger med samme satser | Ejendomsskatteloven; [BDO](https://www.bdo.dk/da-dk/faglig-info/depechen/depechen-artikler-2025/vigtig-info-til-ejere-af-ferieboliger-i-udlandet) | sekundær |
| Grundlaget for udenlandske ejendomme er fra 2024 en beregnet markedsværdi pr. 1.1.2022, som borgeren selv indberetter, reguleret med Skattestyrelsens indekstal | Ejendomsskatteloven; [skat.dk, indekstal](https://skat.dk/borger/bolig-og-ejendomme/ejendom-i-udlandet/indekstal) | sekundær |
| Skatterabat: for ejendomme erhvervet senest 2023 kan skatten for 2024 ikke overstige skatten for 2023. Rabatten er derefter fastlåst i kroner | Ejendomsskatteloven; BDO | sekundær |
| Udenlandsk ejendomsskat kan modregnes i den danske ejendomsværdiskat (højst den danske skat) | Ejendomsskatteloven; BDO | sekundær |
| Dansk grundskyld gælder ikke udenlandske ejendomme (ESL § 4, stk. 1). **Rettet 2026-12-09**: stigninger i ejendomsværdiskatten kan indefryses mod sikkerhed (ESL § 47, § 56, stk. 2). Pensionistlån og de gamle lån gælder kun grundskyld | ESL §§ 3, 4, 47, 53 og 56 (lov nr. 678/2023, læst) | verificeret (R1004) |
| Sverige: kommunal fastighetsavgift for småhus 0,75 % af taxeringsvärdet, højst 10.425 SEK (2026). Ubebygget grund: statlig fastighetsskatt 1 %. Skov-, ager- og græsningsarealer og driftsbygninger: ingen skat | [Skatteverket](https://skatteverket.se/privat/fastigheterochbostad/fastighetsavgiftochfastighetsskatt) | verificeret (primær) |
| Ejere uden bopæl i Sverige betaler også fastighetsavgift og skal indgive svensk selvangivelse | Skatteverket | verificeret (primær) |
| Gevinst ved salg af svensk fritidsbolig: beskatning i Sverige og i Danmark med lempelse efter den nordiske dobbeltbeskatningsoverenskomst | Nordisk DBO; ejendomsavancebeskatningsloven | uverificeret |
| Gevinst ved salg af dansk sommerhus er skattefri, hvis ejeren eller husstanden har brugt det privat i en del af eller hele ejertiden. Ellers er den skattepligtig | Ejendomsavancebeskatningsloven § 8, stk. 2 (LBK nr. 132/2019, læst) | verificeret (R1003) |

**Data (offentlige, ingen persondata)**:

| Data | Kilde | Brug |
|---|---|---|
| Prisindeks for ejendomssalg pr. kvartal fra 1992: enfamiliehuse, ejerlejligheder, sommerhuse; regioner/landsdele og hele landet. Bestandsvægtet siden marts 2024 | Danmarks Statistik, [Statistikbanken EJ56](https://www.dst.dk/da/Statistik/dokumentation/statistikdokumentation/ejendomssalg/indhold) (årlig: EJ67) | 014e: historisk prisudvikling pr. område |
| Kvadratmeterpriser pr. kommune fra 1992 | Finans Danmark, Boligmarkedsstatistikken (vises bl.a. af Bolius og Boliga) | 014e: finere geografi og forslag til værdi. Licens og adgang afklares |
| Forbrugerprisindeks | Danmarks Statistik | 014e: omregning til reale tal |
| Offentlig ejendoms- og grundvurdering | Vurderingsportalen (borgeren taster ind) | 014a: skattegrundlag |
| Indekstal for udenlandske ejendomme | [skat.dk](https://skat.dk/borger/bolig-og-ejendomme/ejendom-i-udlandet/indekstal) | 014g: dansk skattegrundlag |
| Svensk fastighetsprisindex pr. län | Statistiska centralbyrån (SCB) | 014g: prisudvikling i Sverige (tabel afklares) |
| Valutakurser (SEK, EUR m.fl.) | Danmarks Nationalbank | 014g: omregning til kroner |

Data hentes ved build med et script fra Statistikbankens åbne API og lægges i registret med
hentedato og tabel-id (Princip II). Ingen kald med borgerens data under kørsel (Princip VII og XI).

## Clarifications

### Tidligere besluttet (2026-10-27)

- Grundskyldspromiller for alle kommuner → kommuneregister som for kommuneskat, med kilde.
- Indefrysning og overgangsregler → slå op før plan. **Opdateret 2026-12-01**: med i 014a (se
  lovgrundlag), fordi den permanente ordning gælder alle ejere og påvirker provenuet ved salg.
- Boligens værdi frem i tiden → følger inflationen (antagelse), vurderingen kan angives.
  **Opdateret 2026-12-01**: inflationen er fortsat standard. Historisk udvikling for området er et
  valg (014e).
- Afdrag på lån → med i 014b som fast ydelse; bruges også af 021.

### Session 2026-12-01

- Q: Geografi for prisudvikling. → A: **landsdel fra EJ56 (kommunen i profilen
  mappes til landsdel i registret). Kommuneniveau fra Finans Danmark kun, hvis licensen tillader
  distribution i en statisk app.** (produktejer 2026-12-01, som foreslået)
- Q: Indgår negativ nettokapitalindkomst i pensionstillæggets indtægtsgrundlag? → A: Nej. Kun
  positiv kapitalindkomst lægges til (LSP § 29, stk. 1, nr. 1). Kernen lægger i dag
  kapitalindkomsten til, som den er (`regler/folkepension.py`). Det er rigtigt, så længe den aldrig er
  negativ. 014b skal derfor bruge `max(0, kapitalindkomst)` i indtægtsgrundlaget, med en golden case,
  og negativ kapitalindkomst må kun påvirke skatten.
- Q: Rente på indefrysningslån? → A: 2,16 % i 2026 (grundrente 2,88 % med 25 % nedslag). Den
  tilskrives ved årets udgang og kan ikke trækkes fra (lov om lån til betaling af ejendomsskatter § 3
  og § 5, Vurderingsportalen). Satsen kommer i registret pr. år.
- Q: Skattenedslag? → A: 8 % op til 50.000 kr. (ureguleret). For gifte overføres den uudnyttede del
  af grænsen til ægtefællen (PSL § 11, stk. 3).
- Q: Grundskyldspromiller? → A: Skatteministeriets oversigt over kommuneskatter har promillen for
  alle 98 kommuner. Hele 2026-listen hentes til registret i 014a (som `kommuner_2026.toml`).
  Produktionsjord har egen promille, som kun bruges for skov og landbrug (014g).
- Q: Vedligeholdelse. → A: **modelvalg i koden (fx 1 % af værdien om året
  for huse, 0,5 % for lejligheder), vist og kan ændres; standard slået til.** (produktejer 2026-12-01, som foreslået)
- Q: Rente på variabelt forrentede lån frem i tiden. → A: **borgerens nuværende
  rente fast (antagelse) plus et scenarie med +2 procentpoint fra næste rentetilpasning.** (produktejer 2026-12-01, som foreslået)
- Q: Andelsbolig: tæller andelsværdien som likvid formue i ældrechecken? → A: **Nej.** Listen over likvid
  formue i lov om social pension § 14 b, stk. 2 er udtømmende og nævner ikke andelsbeviset (research-014h R704a).
- Q: Flere boliger, type og land? → A: Ja. Borgeren kan tilføje en helårsbolig og flere
  fritidsboliger, vælge type og land og angive ejerandel, også sameje med andre end partneren
  (014g, FR-001).
- Q: Hvilke lande ud over Danmark og Sverige skal have egne regler? → A: **kun Danmark og Sverige i første version. "Andet land" bruger dansk ejendomsværdiskat og en lokal
  ejendomsskat, som borgeren taster i lokal valuta, og prisudvikling = inflation.** (produktejer 2026-12-01, som foreslået)
- Q: Valutakurs frem i tiden. → A: **dagens kurs fra registret, fast i reale
  termer (antagelse), med kursdato vist.** (produktejer 2026-12-01, som foreslået)
- Q: Skov- og landbrugsejendomme. → A: **typen findes, men kun boligdelen
  beregnes (dansk ejendomsværdiskat af boligdelen, svensk fastighetsavgift kun af boligdelen).
  Skovens værdi indgår i formuen (ikke likvid) og arven, uden drift og skovindtægter.** (produktejer 2026-12-01, som foreslået)

### Session 2026-12-08 (014k)

- Q: Er de gamle indefrysningslån (2018–2023) rentefri varigt? → A: **Rentefri i dag**: myndighedens
  aktuelle side siger "fortsat rentefri" (Vurderingsportalen). Nordeas forventning om forrentning i 2026
  er fra april 2025. Rente 0 i registret og en advarsel om, at det kan ændre sig (research-014k R901).
- Q: Overtager en efterlevende ægtefælle lånene? → A: Pensionistlånet forfalder ved ejerskifte, også ved
  dødsfald, men ægtefællen kan overtage det (Vurderingsportalen). Indefrysningslån forfalder ved salg;
  dødsfald og uskiftet bo er ikke afklaret i primærkilden (R902). *Afklaret 2026-12-09 (research-014v R1007): en længstlevende ægtefælle kan overtage lånene (ESL § 60, stk. 1).* Kernen regner ikke dødsfald; gælden er
  i friværdien til 015 og 022.
- Q: Pensionistlån efter 2024? → A: ESL §§ 53–55 og 57–65 (lov nr. 678/2023, lov nr. 1214/2024). **Kun
  grundskyld**, et indefrysningslån samme år trækkes fra først. Samme rente som indefrysningslån, men
  ingen renters rente. Sikkerhed i friværdien af den seneste offentlige ejendomsværdi; lånet stopper, når
  den er brugt (R903).
- Q: Hvor kommer borgerens eksisterende gæld fra? → A: Fra boligskattelaan.skat.dk (TastSelv). Den
  tastes ind fordelt på gammel (før 2024), ny indefrysning og pensionistlån.

### Session 2026-12-06 (014e)

- Q: Percentilerne af rullende vinduer giver et for snævert og optimistisk spænd, fordi EJ56 kun går
  tilbage til 1992, og alle 20-årsvinduer indeholder opsvinget med det store rentefald
  (research-014e R205). Hvilken metode? → A: **Krympning mod 0 % realt og spredning: forventet =
  ½ · områdets reale vækst i vinduet; lav og høj = forventet ∓ 1,28 · σ / √n, hvor σ er
  standardafvigelsen af områdets årlige reale ændringer og n er antal år frem (mindst 10).**
  (produktejer 2026-12-06, som foreslået)
- Q: Standardvindue, når borgeren vælger "Som historisk for dit område"? → A: **Hele serien fra
  1992.** 20 og 10 år kan vælges. (produktejer 2026-12-06, som foreslået)

### Session 2026-12-06 (014g)

- Q: Hvordan findes grundlaget for dansk ejendomsværdiskat af en udenlandsk bolig? → A: **Borgeren
  taster beregningsgrundlaget fra forskudsopgørelsen i kroner** (ESL § 14; research-014g R301).
- Q: Svensk fastighetsavgift? → A: **Kernen regner den: 0,75 % af taxeringsvärdet, højst
  takbeloppet, i SEK omregnet med registrets kurs.**
- Q: Prisudvikling uden for Danmark? → A: **Inflation for alle lande.** SCB for Sverige kan komme
  senere.
- Q: Fritagelse efter en dobbeltbeskatningsoverenskomst (fx Frankrig før 29.11.2007)? → A: **Et
  afkrydsningsfelt.**
- Afgrænsning: Bostadsrätt venter til 014h. Skov og landbrug og ubebygget grund er ikke med i 014g.
  (produktejer 2026-12-06, alle som foreslået)

### Session 2026-12-06 (014c)

- Q: Hvor går salgsprovenuet hen? → A: **Borgeren vælger, som for opsparing (013): "Brug i
  udbetalingen" (standard) eller urørt.** Begge tæller som formue.
- Q: Hvad kan borgeren vælge efter salget? → A: **Køb af en ny bolig, leje eller intet.** En købt bolig
  er en ny bolig i listen med købsår.
- Q: Skal tidslinjens trækbare salgsår (FR-015) med i 014c? → A: **Ja**, og der er også et felt i kortet.
  (produktejer 2026-12-06, alle som foreslået)
- Placering: Boligerne står siden gennemsynet 2026-12-02 i deres eget panel "Dine boliger" og ikke i
  pensionens tidslinje. Den trækbare bjælke for salgsåret står derfor i boligens kort i panelet (FR-015).

### Session 2026-12-06 (014f)

- Q: Hvor står boligydelsen? → A: **I det faste beløb**, som en skattefri indtægt og en egen kilde
  (som pensionstillægget). Optimeringen ser den. Boligkortet viser huslejen og boligydelsen.
- Q: Hvordan angiver en lejer sin bolig? → A: **Ny type "Lejebolig"** med husleje pr. måned og areal.
  Leje efter et salg (014c) får også areal.
- Q: Forbrug? → A: **Husleje uden varme, vand og el.** Forenkling.
- Q: Afgrænsning? → A: **Kun boligydelse til lejere fra folkepensionen.** Ikke boligsikring før
  folkepensionen og ikke boligydelse som lån til ejere og andelshavere (forudsætning). Par: husstandens
  indkomst og formue, fordelt efter andelen af huslejen (standard 50/50).
  (produktejer 2026-12-06, alle som foreslået)

### Session 2026-12-06 (014d)

- Q: Hvilke lån i friværdien? → A: **Tillægslån og nedsparingslån.**
- Q: Belåningsgrænse? → A: **60 % for nedsparingslån (inkl. tilskrevne renter); 80 % (helårs) og 75 %
  (fritid) for tillægslån** (realkreditgrænsen).
- Q: Hvor går pengene hen? → A: **Borgeren vælger, standard i planen** (som salgsprovenuet, 014c).
- Q: Renten? → A: **Borgeren skriver rente og bidrag** (ingen standardrente).
  (produktejer 2026-12-06, alle som foreslået)

### Session 2026-12-07 (014h)

- Q: Andelens værdi frem i tiden? → A: **Følger inflationen** (maksimalpris; intet områdeindeks).
- Q: Boligafgiften? → A: **Borgeren skriver den pr. måned.** Den er en boligudgift uden fradrag og følger inflationen.
- Q: Lån i andelen? → A: **Banklån og tillægslån**, ingen nedsparingslån og ingen belåningsgrænse (forbehold).
- Q: Salgsomkostninger? → A: **0 kr. som standard**; borgeren kan skrive sine egne.
  (produktejer 2026-12-07, alle som foreslået)

## Boligværdi og prisudvikling (014e)

Metoden skal være deterministisk, forklarlig og må ikke love, at historien gentager sig.

1. **Værdi i dag**: borgerens eget skøn (standard). Forslag kan vises ud fra areal ×
   kvadratmeterpris for kommunen (hvis tilgængelig) eller offentlig vurdering. Kilden vises ved
   tallet.
2. **Historisk real vækst for området**: geometrisk gennemsnit af den reale årlige prisudvikling
   for landsdel og boligtype (EJ56 deflateret med forbrugerprisindekset) over et valgt vindue
   (10, 20 år eller hele serien fra 1992).
3. **Krympning mod 0 % realt** (inflationen, som er standardvalget): forventet = ½ · områdets reale
   vækst i vinduet (modelvalg i koden). Historiske stigninger, særligt under rentefaldet efter 1993,
   er dårlige forudsigere for de næste årtier. (Ændret 2026-12-06 fra krympning mod
   landsgennemsnittet, research-014e R205.)
4. **Tre niveauer**: *lav, forventet, høj* = forventet ∓ 1,28 · σ / √n, hvor σ er standardafvigelsen
   af områdets årlige reale ændringer i vinduet og n er antal år frem til salg eller planens
   slutning (mindst 10). Det svarer til 10. og 90. percentil for et gennemsnit over n uafhængige år
   (forenkling, markeres). (Ændret 2026-12-06 fra percentiler af rullende vinduer.) Standardvinduet
   er hele serien fra 1992. Mangler landsdelen data for typen, bruges regionen og ellers hele landet
   (research-014e R206).
5. **Standardvalg er inflation** (real vækst 0 %). Historik er et aktivt valg med advarsel:
   "Priserne steg kraftigt efter 1993, blandt andet fordi renten faldt. Det kan ikke gentages på
   samme måde."

Boligen indgår ikke i branchestandarden (035). Den bruger altid sine egne antagelser, og det
fremgår.

## Boligtyper og lande (014g)

| Type | Danmark | Sverige | Andet land |
|---|---|---|---|
| Parcelhus / rækkehus | Ja | Ja (småhus) | Ja |
| Ejerlejlighed | Ja | Ja (bostadsrätt: afklares) | Ja |
| Sommerhus / fritidshus | Ja | Ja (fritidshus = småhus) | Ja |
| Andelsbolig | Ja (014h) | – | – |
| Skov- eller landbrugsejendom med bolig | Ja, kun boligdelen | Ja, kun boligdelen | – |
| Ubebygget grund | Ja (grundskyld) | Ja (fastighetsskatt 1 %) | – |

Anvendelse: **helårsbolig** (højst én pr. husstand; parcelhusreglen, boligstøtte) eller
**fritidsbolig** (alle andre). Ejerandel pr. person i husstanden; resten kan være ejet af andre
(sameje), og så tæller kun husstandens andel af værdi, gæld, skatter og udgifter.

## Præsentation: som pensionsordningerne

Boligerne følger samme mønster som "Dine ordninger" (002, 004, 006, 042), så borgeren kun skal lære
én måde at arbejde på.

| Pensionsordninger i dag | Boliger |
|---|---|
| Guidetrin "Dine ordninger" og "Opsparing" | Eget guidetrin **"Bolig"** (siden "Dine boliger") mellem "Opsparing" og "Forventninger". Siden er bygget til at kunne udbygges med lån og flere detaljer pr. bolig |
| Kort pr. ordning med farve, titel, info-knap (i) og "Fjern" | Kort pr. bolig med farve, titel, info-knap (i) og "Fjern" |
| Titel: "Selskab · Type" | Titel: borgerens navn, ellers "Land · Type", fx "Sverige · Fritidshus" |
| Felter i kortet (saldo, indbetaling, start, varighed) | Felter i kortet (værdi, valuta, ejerandel, vurdering, købsår) og lån |
| "Tilføj ordning": vælg type + "+ Tilføj" | **"Tilføj bolig"**: vælg type og land + "+ Tilføj" |
| "Aflæst fra rapporten" og "Tjek disse oplysninger" | Kilde til værdien ("dit skøn", "offentlig vurdering") og advarsler i samme liste |
| Opdeling i forløb inde i kortet (042) | **Lån inde i kortet**: "Tilføj lån" med type + "+ Tilføj", hvert lån som underkort |
| Bjælke pr. ordning på tidslinjen, kan trækkes | Bjælke pr. bolig i "Dine boliger" (ikke i pensionens tidslinje, 2026-12-02): fra i dag eller købsåret til salget eller planens slutning. Fra 014c: træk enden for at vælge salgsår |
| Partnerens ordninger i egen liste | Boligerne er fælles for husstanden. Ejerandel for dig og partner står i kortet |
| Faner Dig / Partner / Samlet | Boliger vises i Samlet og hos hver person med deres andel |

Felterne i kortet afhænger af land og type, som ordningsfelterne afhænger af ordningstype:
- **Danmark**: offentlig vurdering, grundværdi, købsår (1998-nedslag), kommune (forudfyldt fra
  profilen for helårsboligen).
- **Sverige**: taxeringsvärde, værdi pr. 1.1.2022 (dansk grundlag), købsår (skatterabat), län.
- **Andet land**: lokal ejendomsskat pr. år, værdi pr. 1.1.2022, valuta.

I resultatet får boligerne et panel **"Dine boliger"** under grafen med én linje pr. bolig: værdi,
gæld og friværdi i dag og ved planens slutning, boligudgift pr. måned og advarsler. Samme form som
oversigten over ordninger.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Dine boliger i guiden (Priority: P1, 014a/b/e)

Guiden får sin egen side **"Dine boliger"** (trinnet "Bolig" i fremdriften) mellem "Opsparing" og
"Forventninger", ligesom opsparingen har sin egen side. Den har samme opbygning som ordningerne (se
Præsentation), og lån og flere detaljer kan senere tilføjes på samme side. Første valg er "Jeg bor i: ejerbolig / andelsbolig / lejebolig". Derefter tilføjes
boliger som kort med "Tilføj bolig" og lån med "Tilføj lån" inde i kortet. Hvert kort viser straks
**friværdi** og **boligudgift pr. måned**. Trinnet kan springes over.

**Acceptance Scenarios**:

1. **Given** ingen bolig angivet, **Then** er alle resultater identiske med i dag (SC-001).
2. **Given** en ejerbolig med to lån, **Then** vises friværdi = værdi − restgæld − indefrosne skatter.
3. **Given** købsår før 1. juli 1998, **Then** bruges det ekstra nedslag i ejendomsværdiskatten,
   og forklaringen nævner, at det bortfalder ved salg.
4. **Given** partner (012), **Then** angives ejerandel (standard 50/50), og udgifter og fradrag
   fordeles efter den.
5. **Given** "Tilføj bolig", **Then** får det nye kort fokus i første felt, og "Fjern" flytter
   fokus tilbage til "Tilføj bolig" (som ordningerne).
6. **Given** en bolig, **Then** har dens kort i "Dine boliger" en bjælke fra i dag (eller købsåret) til
   salget eller planens slutning (rækken "Din plan", 040/043). Enden vælger et salgsår (014c), og der
   regnes forfra med det samme. Pensionens tidslinje har ingen boligrække (2026-12-02).

---

### User Story 2 - Boligudgifter år for år (Priority: P1, 014a/b)

Boligskatter, rente, bidrag, afdrag og vedligeholdelse beregnes år for år. Hovedtallet er
uændret (fast beløb efter skat), men under det står **"Heraf til bolig: X kr./md."** og
**"Tilbage efter boligudgifter: Y kr./md."**. Rentefradraget indgår i skatten.

**Acceptance Scenarios**:

1. **Given** et fastforrentet lån, **Then** stemmer ydelsen med en annuitetsberegning på restgæld,
   rente, bidrag og restløbetid inden for afrunding.
2. **Given** negativ nettokapitalindkomst, **Then** gives fradrag i kommuneskat og skattenedslag
   efter registret.
3. **Given** indefrysning slået til (standard), **Then** betales stigninger i boligskatterne ikke
   løbende, men vokser som gæld med rente og trækkes fra friværdien.
4. **Given** afdragsfrihed, der udløber efter pensionsstart, **Then** vises en advarsel med
   ydelsen før og efter (samme mønster som ophørsadvarsler i 031).

---

### User Story 3 - Hvad er boligen værd om 10 og 20 år? (Priority: P1, 014e)

Borgeren ser boligens værdi og friværdi frem i tiden i dagens kroner. Valget "Prisudvikling" er
"Følger inflationen" (standard) eller "Som historisk for dit område". Med historik vises lav,
forventet og høj, og en lille graf over områdets historiske priser.

**Acceptance Scenarios**:

1. **Given** "Følger inflationen", **Then** er værdien i dagens kroner konstant, og friværdien
   stiger kun med afdrag.
2. **Given** "Som historisk" for en landsdel, **Then** svarer forventet real vækst til formlen i
   014e med registrets data og krympning, og vinduet og datakilden vises.
3. **Given** et område med få handler eller et kort vindue, **Then** vises en advarsel om stor
   usikkerhed.

---

### User Story 4 - Sælg og flyt (Priority: P2, 014c)

Borgeren vælger et salgsår og hvad der sker bagefter: købe mindre, leje eller flytte i
ældrebolig. Provenuet beregnes som salgspris − salgsomkostninger − restgæld − indefrosne skatter.
Det placeres som opsparing (013) og indgår i planen og ældrechecken fra året efter.

**Acceptance Scenarios**:

1. **Given** salg af helårsbolig, **Then** er gevinsten skattefri (parcelhusreglen), og forklaringen
   siger det.
2. **Given** køb af ny bolig, **Then** indgår købsomkostninger og tinglysningsafgift.
3. **Given** salg, **Then** stiger den likvide formue, og ældrechecken kan bortfalde. Det vises som
   konsekvens ved salgsåret.
4. **Given** salg af en bolig med nedslag fra 1998, **Then** vises, at nedslaget mistes i en ny bolig.

---

### User Story 5 - Lejebolig og boligstøtte (Priority: P2, 014f)

For lejere: husleje og areal. Boligstøtte for pensionister beregnes år for år og modregnes efter
husstandens indkomst. Optimeringen tager hensyn til det, ligesom til pensionstillægget.

**Acceptance Scenarios**:

1. **Given** en lejer med lav pension, **Then** beregnes boligstøtte, og den falder, når
   pensionsudbetalingerne stiger.
2. **Given** "Find bedste plan", **Then** kan forslaget ændre sig, fordi boligstøtten modregnes.

---

### User Story 6 - Flere boliger, også i udlandet (Priority: P2, 014g)

Under "Dine boliger" kan borgeren tilføje flere boliger med "Tilføj bolig" (type og land vælges i
rækken). Hvert kort har navn (fx "Sommerhus Sverige"), anvendelse, værdi i lokal valuta, ejerandel
og lån. Panelet "Dine boliger" i resultatet viser hver bolig og den samlede friværdi i kroner.

**Acceptance Scenarios**:

1. **Given** en helårsbolig og to fritidsboliger (én i Danmark, én i Sverige), **Then** vises tre
   kort, og den samlede friværdi i kroner er summen af husstandens andele.
2. **Given** en svensk fritidsbolig, **Then** beregnes svensk fastighetsavgift (0,75 % af
   taxeringsvärdet, højst loftet) og dansk ejendomsværdiskat af grundlaget med indekstal, med
   modregning af den svenske skat, og skatterabatten, hvis den er erhvervet senest 2023.
3. **Given** en ejerandel på 50 % i sameje med andre, **Then** indgår kun halvdelen af værdi,
   gæld og skatter i husstanden.
4. **Given** forsøg på at angive to helårsboliger, **Then** afvises det med forklaring.
5. **Given** "Andet land", **Then** beregnes dansk ejendomsværdiskat, borgerens oplyste lokale skat
   modregnes, og prisudviklingen følger inflationen.
6. **Given** et lån i SEK, **Then** omregnes ydelse og restgæld til kroner med registrets kurs, og
   kursdatoen vises.

---

### User Story 7 - Brug friværdien (Priority: P3, 014d)

Borgeren kan låne i friværdien (tillægslån eller nedsparingslån, med eller uden afdragsfrihed) i et
valgt år. Lånet giver et beløb ind i planen og en ydelse ud. Belåningsgrænsen (60 %) og
konsekvensen for arven (015) vises.

**Acceptance Scenarios**:

1. **Given** et lån over 60 % af værdien, **Then** afvises det med forklaring.
2. **Given** et nedsparingslån, **Then** vises restgæld og friværdi år for år og ved planens slutning.
3. **Then** står forbeholdet "information, ikke rådgivning – tjek vilkår hos dit realkreditinstitut
   eller din bank".

---

### User Story 8 - Indefrysning og pensionistlån (Priority: P1, 014k)

I boligens kort kan borgeren angive sin **boligskattegæld** fordelt på tre: gamle lån (før 2024),
indefrysningslån (fra 2024) og pensionistlån. Hver del har sin rente fra registret. Fra
folkepensionsalderen kan borgeren slå **pensionistlån til grundskylden** til, så hele grundskylden
lånes i stedet for at blive betalt.

**Acceptance Scenarios**:

1. **Given** gæld i alle tre dele, **Then** vokser hver del med sin egen rente, og summen trækkes fra
   friværdien.
2. **Given** pensionistlån slået til fra 74 år, **Then** falder boligudgiften med grundskylden fra det
   år, gælden vokser med grundskyld og rente, og friværdien falder tilsvarende.
3. **Given** pensionistlån på to boliger, **Then** afvises det andet med forklaringen "kun én
   ejendom".
4. **Given** at friværdien i forhold til den offentlige vurdering ikke længere dækker lånet, **Then**
   stopper nye lån fra det år med en advarsel (ingen nye lån uden friværdi).
5. **Given** salg (014c), **Then** indfries al boligskattegæld af provenuet; **Given** død (015, 022),
   **Then** forfalder gælden efter afklaringen ovenfor og trækkes fra boet.
6. **Given** indefrysning fravalgt for et år, **Then** betales stigningen af det faste beløb, og
   gælden vokser ikke det år.

### Edge Cases

- **Negativ friværdi** (gæld større end værdi): vises tydeligt. Salg i planen kræver, at
  restgælden kan betales; ellers advarsel.
- **Variabel rente**: rentetilpasning og scenarie med højere rente (se Clarifications).
- **Lån til et andet formål med pant i boligen**: behandles som boliglån (forenkling).
- **Salg af fritidsbolig (014g + 014c)**: gevinst ved salg er som udgangspunkt skattepligtig, og
  for svenske boliger i begge lande med lempelse. Vist som forbehold, ikke beregnet i første version.
- **Svensk taxeringsvärde mangler**: borgeren kan angive det; ellers skønnes det som 75 % af værdien
  (Skatteverkets niveau, modelvalg i koden, markeret).
- **Skatteforhold i Sverige for udlandsboende**: svensk selvangivelse er nødvendig. Vises som
  oplysning, ikke beregnet.
- **Død (022, 015)**: friværdien indgår i boet. Efterladte ser, om boligudgifterne kan bæres af én
  indkomst.
- **Næste krone (021)**: afdrag sammenlignes med pension og opsparing med rente efter skat som
  risikofrit afkast.
- **Gemt input (024)**: bolig og lån gemmes lokalt. Ældre input uden bolig indlæses uændret. Ældre
  input med ét felt for indefrosset gæld indlæses som "indefrysningslån (fra 2024)" med en note.
- **Pensionistlån og kreditvurdering (014i)**: pensionistlånet kræver friværdi, ikke en
  kreditværdighedsvurdering, og er derfor et alternativ, når et realkredit- eller prioritetslån ikke
  kan opnås.

## Requirements *(mandatory)*

- **FR-001**: Husstandsbalancen MUST kunne have **en liste af boliger**: højst én helårsbolig (ejer,
  andel eller leje) og op til 5 fritidsboliger (registerpost). Hver bolig har navn, land, type,
  anvendelse, valuta, værdi, ejerandel pr. person i husstanden (sum ≤ 100 %; resten sameje med
  andre) og egne lån.
- **FR-002**: Passiver (013) MUST bruges til lån: type (fast rente, variabel, banklån,
  indefrysningslån), restgæld, rente, bidragssats, restløbetid, afdragsfri til (år) og
  rentetilpasning (år).
- **FR-003**: Kernen MUST beregne år for år: boligskatter, indefrysning, rente, bidrag, afdrag,
  vedligeholdelse, restgæld, værdi og friværdi. Rente og bidrag MUST indgå som negativ
  kapitalindkomst i skatten (Princip VI; ny skattelogik med egne golden cases).
- **FR-004**: Friværdi MUST NOT tælle som likvid formue (LSP § 72 d). Salgsprovenu MUST tælle fra
  det år, det er modtaget.
- **FR-005**: Prisudviklingen MUST følge 014e. Prisdata (EJ56, forbrugerprisindeks, valutakurser)
  MUST ligge i registret med kilde, tabel-id og hentedato (Princip II). Registret er kun til lov og
  offentlige data: vinduer, krympning, percentiler, vedligeholdelse, rentescenarie og skønnet
  taxeringsvärde er modelvalg i koden (som `jaevn.py` og 042), vist som antagelser i forklaringen.
- **FR-006**: Satser (ejendomsværdiskat, progressionsgrænse, 1998-nedslag, grundskyld pr. kommune,
  indefrysningsrente, tinglysningsafgift, skattenedslag, belåningsgrænse, boligstøtte) MUST ligge i
  registret og verificeres før merge af den del, der bruger dem.
- **FR-007**: Hovedtallet MUST fortsat være det faste beløb efter skat. "Heraf til bolig" og
  "Tilbage efter boligudgifter" vises som supplement.
- **FR-008**: Advarsler MUST følge advarselsmønstret: afdragsfrihed udløber, rentetilpasning,
  negativ friværdi, mistet 1998-nedslag, ældrecheck bortfalder efter salg, belåning over grænse.
- **FR-009**: Forklaringskataloget MUST have tekst på tre niveauer for alle nye størrelser,
  regler og advarsler (020 FR-006). Der er ingen chat i appen i dag. Bygges en, må den kun bruge
  generisk indhold om boligreglerne (Princip XI).
- **FR-010**: Princip X: "Dine boliger" kan springes over; ét spørgsmål ad gangen; friværdi og
  boligudgift vises straks; axe 0 fejl; ingen vandret scroll ved 360 px.
- **FR-011**: Skatter pr. bolig MUST vælges efter land og type i en regel pr. land (Danmark,
  Sverige, andet land), så nye lande kan tilføjes uden at ændre kernen. Udenlandsk ejendomsskat
  MUST modregnes i den danske ejendomsværdiskat, højst med den danske skat.
- **FR-012**: Beløb i fremmed valuta MUST omregnes til kroner med registrets kurs og dato. Alle
  resultater vises i kroner; den lokale valuta vises ved boligen.
- **FR-013**: Friværdi i alle boliger MUST NOT tælle som likvid formue. Den indgår i formue,
  arv (015) og efterladte (022).
- **FR-014**: "Dine boliger" MUST genbruge ordningernes komponenter og mønstre (kort, felt med
  hjælpetekst og fejl, info-knap, "Tilføj"-række, "Fjern" med fokushåndtering, tidslinjerække med
  trækbar bjælke) frem for nye. Feltfejl fra kernen MUST vises ved feltet som for ordninger
  (`data-felt="boliger[<id>].<felt>"`).
- **FR-015**: Hver bolig MUST have en bjælke i sit kort i "Dine boliger" (ikke i pensionens tidslinje,
  produktejer 2026-12-02). Bjælken går fra i dag (eller købsåret) til salgsåret eller planens slutning,
  og enden kan trækkes for at vælge salgsåret (014c). Lån vises som en tynd bjælke under boligen med markering af,
  hvornår afdragsfriheden udløber. Rækken kan betjenes med mus, finger og tastatur (006).

- **FR-016**: Boligskattegæld MUST modelleres som tre dele pr. bolig (gamle lån før 2024,
  indefrysningslån fra 2024, pensionistlån), hver med rente fra registret. Gamle lån følger
  afklaringen i Session 2026-12-08.
- **FR-017**: Pensionistlån MUST kunne slås til fra det år, borgeren eller en ægtefælle har nået
  folkepensionsalderen, for én dansk ejerbolig. Lånet dækker grundskylden (udvides efter
  afklaring). Nye lån MUST stoppe, når friværdien i forhold til den offentlige vurdering ikke
  dækker den samlede tinglyste gæld.
- **FR-018**: Al boligskattegæld MUST indfries ved salg (014c) og forfalde ved død efter
  afklaringen; 015 og 022 MUST trække den fra boet.
- **FR-019**: Indefrysning MUST kunne fravælges pr. år (standard: til, som i dag). Ved fravalg
  betales stigningen løbende.
- **FR-020**: Renten på boligskattegæld kan ikke fradrages (registret) og MUST NOT indgå i negativ
  kapitalindkomst.

### Key Entities

- **Bolig**: navn, form (ejer/andel/leje), type, anvendelse (helårs/fritid), land, valuta, værdi
  og kilde, købsår, vurdering og grundværdi (dansk) eller taxeringsvärde (svensk), område,
  ejerandele.
- **Landeregel**: skatter og satser for ét land.
- **Lån**: type, restgæld, rente, bidrag, løbetid, afdragsfrihed, rentetilpasning.
- **Prisforløb**: område, boligtype, vindue, lav/forventet/høj real vækst.
- **Boligbegivenhed**: salg, køb, flytning til leje, belåning – med år.

## Success Criteria *(mandatory)*

- **SC-001**: Uden bolig er alle eksisterende tests og golden cases grønne uden ændringer.
- **SC-002**: Golden cases med kildehenvisning for ejendomsværdiskat (med og uden 1998-nedslag,
  over og under progressionsgrænsen), grundskyld i to kommuner og indefrysning over tre år.
- **SC-003**: Ydelse på fastforrentet lån stemmer med et realkreditinstituts låneberegner for tre
  lån inden for 1 kr. pr. måned.
- **SC-004**: Golden cases for negativ kapitalindkomst: fradrag og skattenedslag for enlig og gift.
- **SC-005**: Prisforløbet genberegnes fra et fastfrosset udtræk af EJ56 og forbrugerprisindekset
  (snapshot-test), og percentilerne stemmer med en uafhængig beregning.
- **SC-006**: Salgsprovenu og ældrecheck i salgsåret og året efter i en golden case.
- **SC-007**: Samme resultat i Pyodide og CPython; ny beregning under 2 s i browseren med tre
  boliger.
- **SC-008**: Golden cases med kildehenvisning for en svensk fritidsbolig: fastighetsavgift under og
  over loftet, dansk ejendomsværdiskat med indekstal, skatterabat og modregning.
- **SC-009**: Golden case for sameje (50 %) og for en helårsbolig plus to fritidsboliger, hvor
  summen af friværdier og skatter stemmer med boligerne hver for sig.

- **SC-010**: Golden cases med kildehenvisning for 014k: pensionistlån over 10 år med grundskyld og
  rente, tre gældsdele med hver sin rente, indfrielse ved salg og stop af nye lån, når friværdien
  ikke rækker.
- **SC-011**: Uden boligskattegæld og uden pensionistlån er alle eksisterende tests uændrede.

## Uden for scope

- Automatisk opslag af vurdering, BBR eller tinglyst gæld (kræver opslag med adresse eller CPR)
- Aflæsning af realkreditinstituttets årsoversigt (mulig senere lokal PDF-import som 003)
- Udlejning af værelse eller bolig og beskatning af lejeindtægt
- Kursgevinst og -tab ved konvertering og indfrielse af lån
- Plejebolig og ældrebolig-regler ud over husleje og boligstøtte
- Skovdrift, skovindtægter og skovbeskatning
- Beregning af skat ved salg af fritidsboliger og udenlandske boliger (kun forbehold)
- Lande ud over Danmark og Sverige med egne regler
