# Feature Specification: Satsår 2027 – satserne for året

**Feature Branch**: `044-satsaar-2027`

**Created**: 2026-12-08

**Status**: Implementeret

**Input**: "Kan vi ikke også opdatere med 2027 satser, hvor de er kendt nu – f.eks. skat mv." Valgt
2026-12-08: fuldt satsår 2027 med kilde pr. sats, og "satserne for året": 2026 regnes med 2026-satser,
2027 med 2027-satser, senere år med 2027-satserne reguleret.

## Clarifications

### Session 2026-12-08

- Q: Hvor meget af 2027? → A: Fuldt satsår: alle satser, som er offentliggjort, med kilde, og alle 98
  kommuner. (produktejer, som anbefalet)
- Q: Hvilket år bruges hvornår? → A: Satserne for året. Hvert kalenderår bruger det nyeste satsår, der
  ikke ligger efter året. (produktejer, som anbefalet)
- Folkepension, ældrecheck, mediecheck, ATP og boligydelse for 2027 er ikke offentliggjort endnu (bm.dk:
  "Satserne opdateres løbende på hjemmesiden i december 2026"). De arves fra 2026 og reguleres med
  modellens satsregulering, til de kendes. Ingen tal fra sekundære sider (Princip III og V).

## User Scenarios & Testing

### User Story 1 – Regn med de rigtige satser for 2027 (P1)

1. **Given** en beregning, **Then** bruger 2026 satserne for 2026 og 2027 satserne for 2027.
2. **Given** et senere år, **Then** reguleres beløbene fra 2027 (eller fra 2026 for satser, der arves).
3. **Given** en sats uden 2027-værdi, **Then** bruges 2026-værdien reguleret, og metodesiden viser året ved
   satsen.

## Requirements

- **FR-001**: Registret MUST have `2027.toml` med de offentliggjorte 2027-satser med kilde og
  `kommuner_2027.toml` for alle 98 kommuner.
- **FR-002**: Et kalenderår MUST bruge det nyeste satsår ≤ både kalenderåret og det ønskede satsår.
  Et ældre satsår bruger aldrig et nyere.
- **FR-003**: En post, der mangler i et satsår, MUST arves fra det nyeste tidligere satsår og reguleres
  fra dét år. Den midlertidige forhøjelse af fradraget (§ 49 c) aftrappes fra beløbets eget år.
- **FR-004**: Metodesiden MUST vise satsåret ved arvede satser.
- **FR-005**: Mindst 90 % af de gældende poster for 2027 MUST være verificerede.

## Success Criteria

- **SC-001**: `tests/register/test_satsaar_2027.py`: årsvalg, arv, regulering, kommuner og stikprøver mod
  Skatteministeriets 2027-tabeller.
- **SC-002**: Alle tests, der regner med satsår 2026, er uændrede, bortset fra seniorfradraget (se
  research R4402), som er rettet efter loven.
