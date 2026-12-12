# Roadmap

Rækkefølgen er besluttet 2026-10-26. Hver feature får sin egen spec under `specs/NNN-*/`.
Numrene følger, hvornår en spec blev oprettet, ikke rækkefølgen herunder.

## Rækkefølge

| # | Feature | Status | Forudsætter |
|---|---|---|---|
| 013 | Husstandsbalance: opsparing uden for pension (bank) | I luften (2026-10-26) | 009, 010, 012 |
| 018 | Usikkerhed om afkast (±1 procentpoint) og inflation (±0,5 procentpoint), som legacy | I luften (2026-10-26) | 007 |
| 019 | Levetid som scenarie (planen til 85 og 95 år) | I luften (2026-10-26) | 018 |
| 017 | Arbejdsår og løn før pension | I luften (2026-10-27) | 013 |
| [017b](../specs/017b-nettoloen/spec.md) | Nettoløn ved hovedtallet; indbetalinger følger satsreguleringen | I luften (2026-10-27) | 017 |
| [017c](../specs/017c-loenseddel/spec.md) | Løn som på lønsedlen: månedsløn og pensionsprocenter | I luften (2026-10-28) | 017b |
| 020 | Forklaring i tre niveauer (020a–d), forenklingsregistret | I luften (2026-10-27); SC-004 brugertest udestår | 017 |
| [024](../specs/024-gem-lokalt/spec.md) | Gem og genindlæs lokalt | I luften (2026-10-27) | – |
| [013b](../specs/013b-frit-depot-ask/spec.md) | Frit depot og aktiesparekonto | I luften (2026-10-28) | 013, 017 |
| [021](../specs/021-naeste-krone/spec.md) | "Hvor skal næste krone hen?" | I luften (2026-10-28) | 017, 013b (014 for afdrag) |
| [007b](../specs/007b-auto-optimering/spec.md) | Den bedste plan med det samme som hovedtal; tidligst fra pensionsalderen | I luften | 007, 017 |
| [023a](../specs/023-afkast-pr-aar/spec.md) | Afkast pr. år og "dårlige år først" | I luften | – |
| [023b](../specs/023-afkast-pr-aar/spec.md) | Afkast pr. aktivtype (bank, depot, ASK, pension) | Spec (modnes) | 023a, 013b |
| [022](../specs/022-efterladte/spec.md) | "Hvad hvis min partner dør?" | I luften (2026-12-09, #79) | 012, 018, 019 |
| – | Optimér trækrækkefølge (013 US3) | Idé | 017, 013b |
| [014](../specs/014-bolig/spec.md) | Bolig og friværdi (014a–k) | I luften (2026-12-02 – 12-09); SC-003 venter på tal fra en låneberegner | 013, 013b |
| [015](../specs/015-arv/spec.md) | Arv modtaget og givet | Spec (modnes) | 013, 022 |
| [016](../specs/016-monte-carlo/spec.md) | Monte Carlo med Rådets forudsætninger fra registret | Spec (modnes) | 023 |
| [035](../specs/035-branchestandard/spec.md) | Branchestandard (035, 035b, 035c bufferens afkast) | I luften (035c 2026-12-11, #38) | 018 |
| [040](../specs/040-planens-slutning/spec.md) | Planens slutning og penge tilbage | I luften (2026-11-26) | 019 |
| [042](../specs/042-opdelt-ratepension/spec.md) | Opdelt ratepension | I luften (2026-11-30) | 007 |
| [044](../specs/044-satsaar-2027/spec.md) | Satsår 2027 | I luften (2026-12-08) | – |
| [043a](../specs/043-scenarier-og-visualisering/spec.md) | Scenarier: gem og sammenlign, "Hvad hvis …?", dit behov | I luften (2026-12-11, #82) | 035, 018, 024 |
| [043b](../specs/043-scenarier-og-visualisering/tasks.md) | Hvad hvis med bedste plan, opdeling, partnerens død og boligstrategi; pengestrømmen for ét år | Næste | 043a, 007, 042, 022, 014i, 020 |
| 043 US6 | Din plan gennem historien (historiske perioder) | Venter: frit licenseret afkastserie og 016 først | 016 |
| [U01](../specs/U01-din-fremtid/spec.md), [U08](../specs/U08-rente-paa-rente/spec.md) | Ung: din fremtid og rente-på-rente på /ung/ | I luften (2026-12-08 – 12-11); overenskomstprocenter for top-10-fag udestår | 035 |

Rækkefølgen er et forslag fra modningen; se [modning.md](modning.md).

## Små gevinster, der kan lægges ind imellem

- ~~**Skift mellem nominelle beløb og dagens kroner.**~~ Lavet i 020b. Kernen leverer allerede `realfaktor`, så
  det er ren visning.
- ~~**Rapport til rådgiveren.**~~ Lavet i 020d (udskrift og eksport). Start med en udskriftsvenlig side med forudsætninger og satser
  (Princip V). Det kræver ingen ny afhængighed.
- ~~**Gem og genindlæs lokalt.**~~ Lavet i 024. En fil krypteret med browserens Web Crypto. Ingen server og ingen
  ny afhængighed (Princip VII).

## Tungere, senere

- **Efterløn, seniorpension og tidlig pension** som udbetalingskilder. Hver ordning er sit eget
  lovområde med egen modregning.
- **Omkostninger (ÅOK)** og **forsikringsoverblik** fra PensionsInfo-rapporten. Afhænger af, hvad
  parseren kan aflæse pålideligt.

## Fravalgt

- **Flytning til udlandet.** Dobbeltbeskatningsoverenskomster sprænger Princip IX.

## Kilde

Idélisten kommer fra en gennemgang 2026-10-26, rangeret efter værdi i forhold til indsats.
Ændringer i forhold til den:
- Punkt 2 ("Hvor skal næste krone hen?") er ikke næsten gratis med 013. Fradragsværdien
  afhænger af skatten i arbejdsårene. Derfor kommer 017 først.
- Punkt 1 og 3 er samlet i 017, fordi de bygger på samme model af løn og arbejdsår.
