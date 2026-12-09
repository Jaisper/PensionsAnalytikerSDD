# Research: Bolig (014), del 014v – verifikation af boligreglerne i primærkilder

Udført 2026-12-09. Formål: de regler i 014-tabellerne, der stod som "uverificeret", "sekundær" eller "modstridende",
slås op i lovteksten (Princip III: loven er facit). Lovteksterne er hentet som XML fra Retsinformation
(`https://www.retsinformation.dk/eli/lta/<år>/<nr>/xml`). Gældende udgave er fundet med Retsinformations søgning.

| Lov | Udgave, der er læst |
|---|---|
| Ejendomsskatteloven (ESL) | LOV nr. 678 af 3.6.2023 (ingen lovbekendtgørelse endnu), ændret ved LOV nr. 1214/2024, 1471/2024, 562/2025 og 1779/2025; ændringerne er gennemgået for de §§, der bruges her |
| Lov om social pension (LSP) | LBK nr. 970 af 6.11.2026 |
| Lov om lån til betaling af grundskyld m.v. | LBK nr. 256 af 25.2.2021 |
| Ejendomsavancebeskatningsloven (EBL) | LBK nr. 132 af 25.1.2019 |
| Tinglysningsafgiftsloven (TAL) | LBK nr. 307 af 13.3.2025 og lov nr. 168 af 29.2.2020 |
| Personskatteloven (PSL) | LBK nr. 1284 af 14.6.2021 |
| Ligningsloven (LL) | LBK nr. 1500 af 24.11.2025 |
| God skik for boligkredit | BEK nr. 1443 af 27.11.2025 |

## R1001 Lån er ikke indkomst i pensionstillæggets indtægtsgrundlag – verificeret

LSP § 29, stk. 1, nr. 1: indtægtsgrundlaget er "Personlig indkomst ... med tillæg af positiv kapitalindkomst ... samt
aktieindkomst". Et låneprovenu er hverken personlig indkomst, kapitalindkomst eller aktieindkomst. Negativ
kapitalindkomst (renteudgifter) trækkes ikke fra. Uændret i LBK 970/2026.

## R1002 Likvid formue: lånte penge på kontoen tæller, friværdi gør ikke – verificeret

LSP § 72 d, stk. 2 henviser til § 14 b, stk. 2 og 3: likvid formue er indestående i pengeinstitutter, obligationer,
pantebreve i depot, børsnoterede aktier, investeringsbeviser, kontanter og andre værdipapirer. Opgørelsen er brutto,
og gæld trækkes ikke fra. Ubrugte lånte penge på en konto tæller altså med, brugte penge gør ikke, og friværdi står
ikke på listen.

## R1003 Parcelhusreglen og sommerhuse – verificeret

EBL § 8, stk. 1: gevinst ved salg af en- og tofamilieshuse og ejerlejligheder er skattefri, hvis boligen har tjent
som bolig for ejeren eller husstanden i en del af eller hele ejertiden. For huse kræves desuden en grund under
1.400 m², eller at der ikke kan udstykkes, eller at en udstykning forringer værdien med mere end 20 pct.
EBL § 8, stk. 2: det samme gælder sommerhuse, som ejeren eller husstanden har brugt privat i en del af eller hele
ejertiden. Spec'ens formulering "som udgangspunkt skattepligtig" er derfor upræcis: et sommerhus, der kun er brugt
privat, sælges skattefrit. Kernen beskatter ikke gevinsten og har forbeholdet for fritidsboliger (014c), så kun
teksten ændres.

## R1004 Boliger i udlandet: ejendomsværdiskat og indefrysning, ikke grundskyld – rettet

- ESL § 2, stk. 2 og § 3, stk. 2: fuldt skattepligtige betaler ejendomsværdiskat af boliger i udlandet. Er personen
  efter en dobbeltbeskatningsoverenskomst hjemmehørende i udlandet, gælder det kun danske ejendomme.
- ESL § 4, stk. 1: grundskyld betales kun af fast ejendom "beliggende i Danmark".
- ESL § 47, stk. 1: lånet til stigninger i ejendomsværdiskat ydes for "ejendomme nævnt i § 3", og det omfatter
  § 3, stk. 2 (udlandet). ESL § 56, stk. 2: for en bolig i udlandet skal ejeren stille sikkerhed, og § 59, stk. 5 og 6
  regulerer forfaldet. **Stigninger i den danske ejendomsværdiskat af en bolig i udlandet kan altså indefryses.**
- Pensionistlån (ESL § 53) og de gamle lån (LBK 256, kapitel 2) gælder kun grundskyld og dermed kun danske boliger.

Spec'ens linje "Dansk grundskyld og indefrysning gælder ikke udenlandske ejendomme" var forkert for indefrysning.
Ændring: brugerfladen viser indefrysning, indefrysningslån og fravalg for boliger i udlandet. Valideringen afviser
gamle lån for dem, og pensionistlån var allerede afvist. Kernen regnede i forvejen indefrysningen ud fra det oplyste
beløb, uanset land.

## R1005 De gamle lån (2018–2023) er rentefri, indtil staten overtager dem – afklaret

- LBK 256/2021, kapitel 2 (§§ 9–9 c): kommunerne yder lån til stigninger i grundskylden fra 2018. Kapitlet har
  **ingen rentebestemmelse**. Renten i § 3 gælder kapitel 1, de gamle pensionistlån.
- ESL §§ 66–68 (kapitel 9): Skattestyrelsen overtager lånene til kurs pari, og derefter gælder ESL §§ 56 og 59–65,
  også renten i § 61. ESL § 83, stk. 3: skatteministeren fastsætter, hvornår kapitel 9 træder i kraft.
- Retsinformation har ingen bekendtgørelse om ikrafttræden af kapitel 9 (søgt 2026-12-09). Det passer med
  Vurderingsportalen: lånene er "fortsat rentefri" og ligger i kommunerne.

Både Vurderingsportalen og Nordea havde ret: lånene er rentefri i dag og får rente, når de overtages. Registret
beholder renten 0. Advarslen siger nu, at der kommer rente på ved overtagelsen.

## R1006 Ingen renters rente på indefrysningslån – rettet (golden cases ændret)

ESL § 61, stk. 1: "Lån ydet efter § 46, stk. 1, og § 53, stk. 1, ... forrentes pr. påbegyndt måned, og renten
tilskrives én gang månedligt ... **Der beregnes ikke renters rente.**" Stk. 2–3: satsen er gennemsnittet af den
effektive rente på realkreditobligationer med 25 pct. nedslag. Ændringslovene 1214/2024 og 1779/2025 ændrer kun en
stykhenvisning i § 61, stk. 1.

Reglen gælder både indefrysningslån (§ 46) og pensionistlån (§ 53). Kernen regnede rentes rente på
indefrysningslånet og henviste fejlagtigt til § 61, stk. 3. Ændring: indefrysningslånet forrentes af hovedstolen som
pensionistlånet, og årets rente lægges til ved årets udgang. Borgeren kender kun den samlede gæld i dag, så den regnes
som hovedstol (forenkling `indefrysning_gaeld_som_hovedstol`; renten bliver en smule for høj).

Golden cases ændret med denne begrundelse:
- `tests/golden/test_bolig.py::test_indefrysning_over_tre_aar` (SC-002): 13.727,36 → 13.712,80 kr. efter tre år.
- `tests/golden/test_bolig_014k.py`: tre gældsdele og fravalg af indefrysning.
- `tests/regler/test_ejendomsskat.py`: renten af hovedstolen.

## R1007 Dødsfald og uskiftet bo – afklaret

- ESL § 60, stk. 1: lån efter § 46 og § 53 kan overtages af ægtefællen ved overdragelse, og "En længstlevende
  ægtefælle kan på samme vilkår overtage den afdødes lån". Lån, der ikke overtages, forfalder ved ejerskiftet (§ 59).
- ESL § 55, stk. 2: dør låntageren, anses årets lån for stiftet på dødsdatoen.
- ESL § 4, stk. 3: en længstlevende ægtefælle i uskiftet bo betaler grundskyld for afdødes ejerandel fra dødsdagen.

Kernen regner ikke dødsfald. Til 015 og 022: ved dødsfald med efterlevende ægtefælle kan gælden blive stående. Uden
ægtefælle forfalder den ved ejerskiftet.

## R1008 Pensionistlån: én ejendom og sikkerhed – verificeret, med en forenkling

- ESL § 53, stk. 3: ejer man to eller flere ejendomme, ydes lånet til én af dem, som ejeren vælger.
- ESL § 57, stk. 2–4: sikkerheden er et skadesløsbrev eller ejerpantebrev inden for friværdien af den seneste
  offentlige ejendomsværdi. Rammen skal mindst være årets grundskyld, og lånet ydes, til gælden med renter er 95 pct.
  af rammen.
- Kernen stopper nye lån, når friværdien ikke dækker årets lån. 95-procentsgrænsen er ikke med, så lånene kan stoppe
  lidt senere end i virkeligheden. Det står som uverificeret detalje nedenfor.

## R1009 Tinglysningsafgift – verificeret, kilde rettet

- TAL § 4, stk. 1: skøde 1.850 kr. + 0,6 pct. af ejerskiftesummen.
- TAL § 5 a, stk. 1: pant i fast ejendom 1.825 kr. + en procent. LBK 307/2025 har 1,45 pct. Lov nr. 168/2020 nedsætter
  satsen trinvis til 1,25 pct. fra 1.1.2026, og skat.dk bekræfter 1,25 pct. fra 2026. Registrets satser er rigtige,
  men kilden pegede på § 5 (pant i andet end fast ejendom: 1.850 kr. + 1,5 pct.). Rettet til § 5 a.
- TAL § 5 a, stk. 1, 2. pkt. og stk. 2: nyt pant, der erstatter et eksisterende, er fritaget for den procentvise
  afgift op til den gamle hovedstol, hvis det gamle pant aflyses inden et år. Det dækker omlægning (014i).

## R1010 Renter og bidrag – fradragsretten verificeret

- PSL § 4, stk. 1, nr. 1: kapitalindkomst omfatter "renteindtægter og renteudgifter samt fradrag efter
  ligningslovens § 6 og § 6 A". LL § 6 handler om kurstab på gamle kontantlån, ikke om bidrag.
- LL § 15 J, stk. 1 (LBK 1500/2025): ejere af ejendomme efter ESL § 3, stk. 1, nr. 1–5, 9 og 10, og stk. 2, der
  bruges til egen bolig, kan "alene foretage fradrag for renter af indestående prioriteter samt reservefonds- og
  administrationsbidrag til realkreditinstitutter". Bidrag er altså fradragsberettigede, også for boliger i
  udlandet (§ 3, stk. 2).
- LL § 5, stk. 1: renteudgifter fradrages i det år, de forfalder. Det samme gælder "udgifter til løbende
  provisioner ... for lån", og bidrag er en løbende provision. Henvisningen i research-014b holder altså. Tilskrevne
  renter på nedsparingslån giver fradrag i tilskrivningsåret.
- Loven siger ikke med rene ord, at bidraget hører til kapitalindkomsten (PSL § 4 nævner renteudgifter). Det er
  administrativ praksis (DJV), og kernen følger den.

## R1011 Kreditværdighed – BEK-nummer og paragraffer rettet

BEK nr. 1443 af 27.11.2025 om god skik for boligkredit, §§ 17–18: grundig vurdering af kreditværdigheden. Aftalen må
kun indgås, hvis vurderingen sandsynliggør, at låntager kan overholde den, og den må ikke alene baseres på, at
ejendommen er mere værd end kreditten. Spec-014i henviste til §§ 19–22.

## Uverificeret

- Nordisk dobbeltbeskatningsoverenskomst ved salg af svensk fritidsbolig (ikke slået op).
- At bidrag hører til kapitalindkomsten (praksis, R1010).
- 95-procentsgrænsen for pensionistlån (R1008) er ikke modelleret.
- Om en nyere udgave af BEK om god skik for boligkredit har ændret §§ 17–18. Retsinformation viser 1443/2025 som
  gældende.
