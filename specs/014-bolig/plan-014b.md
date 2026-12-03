# Plan: Bolig (014), del 014b – lån

014b giver lån inde i boligkortet: realkreditlån (fast og variabel rente) og banklån. Kernen regner
ydelse, rente, bidrag, afdrag og restgæld år for år. Renter og bidrag er negativ kapitalindkomst i
skatten. Det er den første negative kapitalindkomst i kernen. Grundlaget står i research-014b.md.

## Teknisk tilgang

**Kernen** (`src/pensionskerne/`):
- `model.py`:
  - `Laan(id, type, restgaeld, rente, bidragssats=0, restloebetid_aar, afdragsfri_til_aar=None)`.
    `type` er "fast", "variabel" eller "bank".
  - `Bolig.laan: tuple[Laan, ...] = ()`. Beløbene er for hele boligen, som i 014a.
  - `BoligAar`: nye felter `rente`, `bidrag`, `afdrag` og `restgaeld`, alle med din andel.
    `frivaerdi` trækker også restgælden fra.
- `laan.py` (ny, ved siden af `jaevn.py`): `laaneplan(laan, aar) -> list[LaanAar]` med fire terminer om
  året (tolv for banklån), afdragsfrihed og annuitet på den resterende løbetid. Antallet af terminer er
  markedspraksis og ikke lov, så det er en modelkonstant her (som `jaevn.py`) og ikke en registerpost.
- `regler/skat.py`: `beregn_skat` tager nettokapitalindkomst, der kan være negativ.
  - Kommune- og kirkeskat: skattepligtig indkomst med den negative kapitalindkomst trukket fra.
  - Bundskat: kun positiv. For gifte modregnes den enes negative i den andens positive (§ 6, stk. 3).
  - Skattenedslag efter § 11 med ægtefællens ubrugte grænse (stk. 3). Det, der ikke kan udnyttes
    (stk. 4), er en forenkling i første omgang.
  - `skat_kapitalindkomst` bliver negativ, når fradraget sænker skatten.
- `fremskrivning.py`:
  - Renter og bidrag pr. år lægges som negativ kapitalindkomst oven i bufferens. Det sker før
    skatten og påvirker derfor nettoindkomsten og udjævningen. Ydelsen trækkes ikke fra (FR-007).
  - Indtægtsgrundlaget for pensionstillægget og grundlaget efter ESL § 26 bruger kun positiv
    nettokapitalindkomst.
  - `Partner.kapitalindkomst_pr_aar` bliver nettokapitalindkomst og kan være negativ. Husstanden
    sender den, så § 6, stk. 3, § 7, stk. 5, og § 11, stk. 3, virker begge veje.
- `optimering.py`: `maal_niveau` trækker boligudgifterne fra: boligskat, rente, bidrag og afdrag.
- `validering.py`: restgæld ≥ 0, rente og bidragssats mellem 0 og 20 %, løbetid 1–40 år og
  afdragsfrihed inden for løbetiden. Fejl peger på `boliger[<id>].laan[<id>].<felt>`.
- Advarsel `AFDRAGSFRIHED_UDLOEBER`, når afdragsfriheden slutter efter pensionsstart. Den viser
  ydelsen pr. måned før og efter.

**Registret**: `skat.kapitalindkomst.nedslag.sats` (8 %) og `.graense` (50.000 kr., ureguleret) med
kilde PSL § 11 og Skatteministeriets satser.

**App og brugerflade**:
- `oversaet.py`: `boliger[].laan[]` med rente og bidrag i %.
- `visning.py`: "Heraf til bolig" bliver boligskat og ydelse. Panelet får restgæld og ydelse pr.
  bolig. CSV-eksporten får renteudgifter.
- Boligkortet får "Tilføj lån" med type og "+ Tilføj". Hvert lån er et underkort med restgæld, rente,
  bidrag, restløbetid og afdragsfri til (år). Det følger samme mønster som forløbene i 042.
- Hjælpetekster: tallene står på årsopgørelsen fra realkreditinstituttet og i netbanken.

## Konstitutionstjek

- I og III (lov): §§ 4, 6 og 11 er læst i lovteksten. LL § 5 C og den gældende PSL tjekkes i T101.
- IV (test først): golden cases for skat med negativ kapitalindkomst for enlig og gift (SC-004),
  ydelser mod en låneberegner (SC-003) og en egenskabstest: et lån sænker aldrig nettoskatten
  mere end renten.
- VI (én kerne): skattereglen ændres for alle. Uden lån er nettokapitalindkomsten aldrig negativ,
  og alle eksisterende golden cases skal være uændrede (SC-001).

## Risici

- **Skatteberegningen er kernens hjerte.** Ændringen skal bevise, at intet ændres uden lån: hele
  suiten og differentialtesten mod legacy skal være grønne uden ændrede golden cases.
- **Husstanden** konvergerer i dag på positive tal. Negativ kapitalindkomst hos den ene påvirker den
  andens skat via § 6, stk. 3, og § 11, stk. 3. Fastpunktet skal tjekkes med en golden case for et
  par.
