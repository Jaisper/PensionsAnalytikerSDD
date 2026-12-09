# Research: Bolig (014), del 014i – boliglånsoptimering

Spec: [spec-014i.md](spec-014i.md). Læst 2026-12-07.

## R801 Afdragsfrihed og omlægning

- Et realkreditlån til en ejerbolig til helårsbrug må højst være afdragsfrit i 10 år. Undtagelsen er lån
  finansieret med SDO/SDRO inden for 75 % af værdien. Løbetiden er højst 30 år, og lånegrænsen er 80 % af
  værdien (lov om realkreditlån og realkreditobligationer m.v. §§ 3 og 5; Finans Danmark, "Lånegrænser,
  løbetider og afdragsfrihed",
  [finansdanmark.dk](https://finansdanmark.dk/gode-raad/forstaa-dit-realkreditlaan/laanegraenser-loebetider-og-afdragsfrihed),
  sekundær).
- Spec'ens "30 års afdragsfrihed under 60 %" er institutternes produkter under 75 %-undtagelsen og kræver
  bidragssatser pr. institut. Den er ikke med i denne version (beslutning 1).
- Ny afdragsfrihed kræver i praksis et nyt lån, altså en omlægning. **Modelvalg**: i omlægningsåret starter et
  nyt lån med samme restgæld og samme rente og bidrag. Det får en ny løbetid (højst 30 år) og op til 10 års
  afdragsfrihed. Bagefter er ydelsen en annuitet over den resterende løbetid (som 014b). Kernen afviser en
  omlægning, når al gæld i boligen er over 80 % af den forventede værdi i omlægningsåret (registrets
  `bolig.belaaning.helaar`, 014d).
- Kurtage, gebyrer, kursskæring og tinglysningsafgift er ikke med i omlægningen (forenkling
  `omlaegning_uden_omkostninger`, som `frivaerdilaan_uden_gebyrer` i 014d). Tinglysningsafgiften kan ofte
  undgås ved at overføre pantet (tinglysningsafgiftsloven; uverificeret, derfor kun i forbeholdet).

## R802 Nedsparingslån

- Som 014d (research-014d R601–R603): pengene er ikke indkomst. Renterne lægges til gælden og giver fradrag.
  Gælden må højst være 60 % af værdien inkl. renter (`bolig.belaaning.nedsparing`). Kernen afviser et lån, der
  bryder grænsen.
- **Beslutning 3**: renten og bidraget er det eksisterende realkreditlåns, altså det største lån i
  helårsboligen. Uden lån foreslås ingen nedsparing.

## R803 Ekstraordinært afdrag med frie midler

- **Beslutning 4**: pengene kommer kun fra frie midler. Det er bankopsparing (013), som kan hæves uden skat.
  Depot og aktiesparekonto er ikke med, fordi et salg udløser skat af gevinsten (013b). Pensioner er ikke med.
- Afdraget sker i dag. Det mindsker restgælden og bankopsparingen med samme beløb. Ydelsen regnes om over den
  samme restløbetid (som et ekstraordinært afdrag i praksis).
- Indfrielse til kurs 100. Et fastforrentet lån kan i praksis indfris billigere ved at købe obligationerne
  under kurs 100, og en kursgevinst kan være skattepligtig (kursgevinstloven). Det er ikke med og står i
  forbeholdet (spec: konvertering er uden for scope).
- Den likvide formue falder med afdraget. Det kan give ældrecheck (LSP § 72 d) og boligydelse. Det følger af
  kernens formue (013).

## R804 Søgning og mål

- **Beslutning 2** (to trin): strategierne regnes med borgerens nuværende pensionsplan. Én beregning pr.
  kandidat, cirka 20 ms i CPython. Den bedste strategi kan lægges ind med "Anvend". Bagefter finder "Find bedste
  plan" pensionsplanen igen (007).
- Målet er spec'ens FR-004: det faste beløb efter skat og efter boligudgifter (`maal_niveau`). 007's to værn for
  bufferen gælder (SC-004): ingen dybere negativ buffer og ikke flere år med negativ buffer. Værnene for rå
  udbetaling (dybde og hårde år) gælder ikke. Penge fra et nedsparingslån kommer gennem opsparingen og er ikke en
  udbetaling, så de værn afviste alle nedsparingslån for en ratepensionist (fundet i T805).
- Søgetrinene er modelparametre i `register/boligstrategier.toml` (FR-002):
  - nedsparing: årligt beløb og startalder i trin, 10 års udbetalinger;
  - indfri: 25, 50, 75 og 100 % af det mulige beløb;
  - afdragsfri: omlægning i pensionsåret.
  Det giver højst 40 kandidater.
- **Robusthed** (FR-006): en strategi er robust, når gælden holder sig under grænsen (80 % eller 60 % ved
  nedsparing) også i 014e's lave prisforløb, i alle år til planens slutning eller salget. Rentestress for
  variabel rente vises allerede af 014b T112. Den er ikke en del af robustheden i denne version.

## Afgrænsning (beslutning 1)

- Strategierne er `behold`, `afdragsfri_pension`, `nedsparing` og `indfri`. `under_60`, `kombi` og låntype
  kommer senere, fordi de kræver bidragssatser pr. institut og belåningsinterval.
- Kun helårsboligen, som spec'en foreslår. Fritidsboliger, udenlandske boliger og andele beholder deres lån.
- Markører på tidslinjen (US3) er ikke med. Lånebegivenhederne står i boligens kort og i guiden.

## Beslutninger (produktejer 2026-12-07, alle som anbefalet)

1. Tre strategier ud over "behold": afdragsfri fra pension, nedsparing og indfri med frie midler.
2. To trin: sammenlign med den nuværende plan, og find derefter pensionsplanen igen.
3. Renten på et nyt nedsparingslån er det nuværende låns.
4. Ekstraordinært afdrag kun med frie midler (bankopsparing).

## Revision 2026-12-08: lånbarhed, pensionistlån, boligskat, før du stopper og prioritetslån

Slået op 2026-12-08. Begge Finanstilsynet-kilder er hentet som PDF og læst lokalt (tekstudtræk). Ingen persondata.

### R805 Gældsfaktor (FR-012)

Finanstilsynet, notat "Boliglån til ældre kunder" (16.8.2022):
- "Den beregnes som kundens samlede gæld divideret med husstandens bruttoindkomst."
- "Gældsfaktoren må maksimalt udgøre 3,5 for kunder med ejerbolig, for at disse kunder kan få klassifikationen
  2a." "Er kunden gået på pension, må gældsfaktoren maksimalt være 2, for at kunden kan få klassifikationen 2a."
- "gældsfaktoren kan være højere for kunder med klassifikationen 2a, hvis disse kunder har en anseelig reel formue.
  Det kan f.eks. være i form af friværdi i ejendommen, pensionsordninger o.l."
- Vejledningen "skal ikke forstås som en vejledning til udarbejdelse af pengeinstitutters kreditpolitik".

**Beslutning**: Grænserne 2 (pensionist: ingen løn i året) og 3,5 står i registret som praksis, ikke lov
(`bolig.laanbarhed.gaeldsfaktor_*`). Spec'ens "4 generelt" er vækstvejledningens "høj gældsfaktor" (VEJ 9299 pkt. 4),
som kun skærper kravet til formuen. Da en formue kan opveje grænsen, giver gældsfaktoren over grænsen status
**"usikker"**, ikke "kan være svær at få". Gælden er restgælden på boliglånene (din andel); boligskattegæld er ikke
med. Indkomsten er årets bruttoindkomst fra kernens kilder for personen (forenkling: ikke husstanden).

### R806 Rådighedsbeløb med rentestress (FR-012)

VEJ nr. 9299 af 20.4.2023 (vækstvejledningen) pkt. 1: rådighedsbeløbet "som hovedregel ... ud fra en fast rente,
der er 1 procentpoint højere end den aktuelle faste rente, dog minimum 4 pct., og med afvikling af
realkreditgæld over højst 30 år". Gælder vækstområder (København med omegn og Aarhus). Ledelsesbekendtgørelsens
bilag 1 (citeret i vejledningen): rådighedsbeløb "under forudsætning af traditionel fast forrentet finansiering med
afvikling" for alle. Og: "Lån med afdragsfrihed, som ikke er nedsparingslån, ... skal låntageren som udgangspunkt
kunne godkendes til at optage et 30-årigt lån med fast rente uden afdragsfrihed."

**Beslutning**: For alle (forsigtigt skøn): årets indkomst efter skat minus boligskat, husleje og boligafgift og
minus ydelsen på al boliggælden som et 30-årigt annuitetslån til max(aktuel rente + 1 pp, 4 %). Den aktuelle rente
er det største realkreditlåns (prioritet: tilbuddets). Før leveomkostninger, som instituttet selv sætter. Negativt
giver **"kan være svær at få"**, og strategien er ikke robust (FR-006). Pensionistlån og indefrysning nævnes da som
lån uden kreditvurdering (US5).

### R807 Nedsparingslån, "før du stopper" og prioritetslån

- Notatet: udgangspunktet om fast rente og afdrag "kan dog fraviges ved lån til nedsparingsformål ... hvis det
  samtidig sikres, at de kan indfri lånet med salgsprovenuet". Instituttet vurderer værdien ved udløb og "at kunden
  indtil da har økonomi til løbende at servicere lånet", og "kan tage højde for provenuet fra lånet".
  **Beslutning**: Nedsparingslån får status "vurderes på sikkerheden" (60 %-grænsen inkl. renter og det lave
  prisforløb, som allerede er robustheden). Spec'ens US5, scenarie 1 (nedsparing med gældsfaktor 3,1 = "svær") er
  derfor rettet.
- `foer_stop` er derfor **afdragsfri omlægning i året før stop** (mens lønnen tæller), ikke nedsparing. Ikke mulig
  uden løn eller efter stop.
- Prioritetslån: borgerens tilbud (rente, løbetid, afdragsfrihed, gebyrer). Regnes som kernens banklån: tolv
  terminer, intet bidrag, ingen kurs. Gebyrerne lægges til lånet. Lånene omlægges i år. Ingen institutnavne. Rentestress
  bruges i lånbarheden; renten er ellers fast som for andre lån (014b). Strategien vises kun med et tilbud.

### R808 Pensionistlån og "betal boligskatten" (FR-014)

014k's regler og renter (research-014k). `pensionistlaan`: pensionistlån fra folkepensionsalderen; ingen
kreditvurdering, men friværdi. `betal_boligskat`: stop indefrysningen fra i år og/eller indfri boligskattegælden
med bankopsparingen (0, 50 og 100 % af det mulige), dyreste gæld først (indefrysningslån med rentes
rente, pensionistlån, gamle rentefri lån). Målet (det faste beløb efter boligudgifter) ser ikke gælden før et salg,
så strategien vinder kun, når et salg eller en lav rente på opsparingen gør det billigere at betale nu (SC-008).

Søgerummet er nu højst 50 kandidater (før 40): 2 for `foer_stop`, 1 for pensionistlån, højst 5 for boligskatten
og 1 for prioritetslånet.

### Uverificeret

- Om institutterne i praksis bruger 2 og 3,5 som grænser (notatet: indberetning, ikke kreditpolitik).
- Rentestressen uden for vækstområderne (brugt for alle som et forsigtigt skøn).
- Et minimum for rådighedsbeløbet (instituttets eget; ikke med).
