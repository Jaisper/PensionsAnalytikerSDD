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
