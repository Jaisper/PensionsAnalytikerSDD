# Research: U01 Din fremtid på 2 minutter

Hentet 2026-12-08 fra Statistikbankens API (`api.statbank.dk/v1`), lønstatistikken for 2025
(opdateret 29.9.2026). Udvalg: alle sektorer, time- og fastlønnede i alt, lønmodtagergrupper i alt,
mænd og kvinder i alt. Kun aggregerede, offentlige tal.

## R1 Løn pr. fag og uddannelse – afklaret

- **LONS20** (arbejdsfunktion, DISCO-08, 601 grupper ned til 4 cifre) og **LONS11** (uddannelse,
  89 grupper) har "Standardberegnet månedsfortjeneste" (`MDRSNIT`), "Standardberegnet
  timefortjeneste" (`STAND`) og "Pension inkl. ATP pr. standard time" (`PENSST`).
- Enkelte celler er diskretionerede (".."), fx LONS11 H8020 Pædagogisk ph.d. Faget falder så tilbage
  til uddannelsesniveauet.

Eksempler, månedsløn 2025 (alle aldre):

| DISCO | Fag | Kr./md. | Pensionsandel |
|---|---|---|---|
| 2221 | Sygeplejerske | 51.754 | 14,1 % |
| 2341 | Lærer, grundskole | 51.799 | 17,1 % |
| 2512 | Softwareudvikler | 69.686 | 13,9 % |
| 2211 | Læge | 82.193 | 19,2 % |
| 5321 | Omsorgsarbejde på institutioner og hospitaler | 42.477 | 10,9 % |
| 4110 | Almindeligt kontorarbejde | 47.469 | 14,6 % |
| 7411 | Elektriker | 48.682 | 13,1 % |
| 7115 | Tømrer | 46.671 | 13,0 % |
| 5223 | Salg i butik | 32.260 | 9,7 % |
| 5131 | Tjener | 31.273 | 7,1 % |

Pensionsandel = `PENSST` ÷ (`STAND` − `PENSST`), dvs. pension i procent af lønnen uden pension.

Månedslønnen i tabellen er inkl. pension. Siden viser og regner med lønnen **uden pension**:
`MDRSNIT` × (`STAND` − `PENSST`) ÷ `STAND` (sygeplejerske 45.353 kr.), og indbetalingen er den løn × andelen.

## R2 Aldersprofil – afklaret, med forenkling

Statistikbanken har **ingen tabel med løn efter både fag/uddannelse og alder**. LONS11 (uddannelse)
og LONS50 (alder) er separate. LIGELI2 (arbejdsfunktion × alder) har kun løngabet mellem køn.
Derfor: fagets niveau × én fælles aldersprofil.

LONS50, 2025, standardberegnet månedsfortjeneste:

| Alder | Kr./md. | Indeks (alder i alt = 1) |
|---|---|---|
| 20–24 | 32.651 | 0,618 |
| 25–29 | 43.089 | 0,815 |
| 30–34 | 50.035 | 0,947 |
| 35–39 | 54.350 | 1,028 |
| 40–44 | 57.007 | 1,079 |
| 45–49 | 58.791 | 1,112 |
| 50–54 | 59.641 | 1,129 |
| 55–59 | 58.549 | 1,108 |
| 60+ | 55.917 | 1,058 |
| I alt | 52.846 | 1 |

Profilen er et tværsnit i ét år, ikke et livsforløb, og den er flad for ufaglærte og stejl for
akademikere i virkeligheden. Den fælles kurve undervurderer derfor stigningen for lange uddannelser og
overvurderer den for korte. Det er grunden til, at startløn og løn ved 40 kan overskrives.
Forenkling: `ung_faelles_aldersprofil`.

## R3 Pensionsandel – afklaret

Danmarks Statistik, dokumentation af lønstatistikken (Times, variablen PENSION-STAND):
pensionsposten er **både lønmodtagers og arbejdsgivers bidrag, inkl. ATP**, til ordninger, som
arbejdsgiveren administrerer. Private ordninger uden om arbejdsgiveren er ikke med.

- Kilde: https://www.dst.dk/da/Statistik/dokumentation/Times/loenstatistik/pension-stand
- Alle sektorer, alle aldre: 41,13 kr. pr. standardtime af 329,61 kr. → 14,3 %.
- Unge har lavere andel (20–24 år: 9,7 %; 25–29: 12,2 %), fordi pensionen ofte først starter efter
  en karens eller et vist antal år. Første version bruger fagets andel fra første job (forenkling);
  aldersprofilen for pensionsandelen kan komme senere.
- ATP er med i tallet. ATP regnes af kernen, så ATP-bidraget trækkes ud: A-sats for månedslønnede med
  mindst 117 timer pr. måned, 297 kr. pr. måned i 2026 (lønmodtager 99 kr., arbejdsgiver 198 kr.). **Afklaret.**
  Kilde: borger.dk, "ATP-satser for 2026 i privat virksomhed"
  (https://www.borger.dk/pension-og-efterloen/atp-livslang-pension-oversigt/atp-bidraget/atp-satser-for-privat-virksomhed),
  samme tal på virk.dk, "Gældende satser for ATP-bidrag" (https://virk.dk/vejledning/atp/atp-arbejdsgiver/atp-satser/).

Overenskomster som kontrol (Q1): **uverificeret**. Skal læses for de 10 største fag, før tallene
vises med kilde.

## R4 Real lønvækst – afklaret

Finansministeriet, "Nøgletalskatalog", notat juni 2026, s. 2: "Udvikling i reallønnen, langt sigt" **1,2 pct.**
Fodnote 1: "Med langt sigt henvises der til den gennemsnitlige vækstrate i perioden 2026-2130 i den seneste
mellemfristede fremskrivning, DK2035 – Et stærkt Danmark i en usikker verden, februar 2026 (loftsforløbet)."
Fodnote 2: "Reallønnen er opgjort som den gennemsnitlige timeløn i industrien deflateret med
forbrugerprisindekset." Timeproduktiviteten for hele økonomien er 1,0 pct. på langt sigt.

- Kilde: https://fm.dk/media/4tkj2o4w/noegletalskatalog_juni-2026.pdf
- Registret: `ung.real_loenvaekst` = 0,012, verificeret. Satserne antages at følge lønnen, så de vokser med samme
  rate i dagens kroner (forenkling `ung_satser_foelger_loennen`).

## R5 Licens – afklaret

Danmarks Statistik, "Kildeangivelse": "Alle statistikdata på Statistikbanken.dk og hjemmesiden
dst.dk kan benyttes frit både kommercielt og ikke-kommercielt, blot kilde angives. Det svarer til
den licens, der benævnes Creative Commons, CC 4.0 BY." Kilden skal så vidt muligt linke til tabellen.
PDF-publikationer er ikke omfattet.

- Kilde: https://www.dst.dk/da/Statistik/brug-statistikken/kildeangivelse

## R6 Uddannelsernes længde – verificeret 2026-12-09

Hvert fag i `ung_fag.toml` har UddannelsesGuidens "Varighed" ordret (`laengde_ug`) og sidens URL (`laengde_kilde`).

- Bachelor og kandidat lægges sammen (kandidatsiderne har "Type: 2-årig" i stedet for "Varighed").
- Erhvervsuddannelserne har et spænd uden forklaring af enderne (speciale, grundforløb 1, eux). Midten afrundet til
  kvarte år bruges (produktejer 2026-12-09).
- Rettet:
  - socialrådgiver 3½ → 3¼
  - politibetjent 2 → 3
  - vejgodstransport (lastbilchauffør) 1 → 4¼
  - lager 2 → 3½
  - pædagogisk assistent 2½ → 3½
  - social- og sundhedsassistent 3½ → 4¼
  - social- og sundhedshjælper 1½ → 2¼
  - kontor og bogholder 2½ → 4
  - butik 2½ → 4
  - elektriker 4 → 4¾
  - murer og vvs 4 → 4½
  - maler 3½ → 4¼
  - mekaniker og smed 4 → 3¾
  - kok 4 → 3½
  - bager 4 → 3¾
  - frisør 4 → 4½
- Ingeniørerne regnes som civilingeniør (3 + 2 år). Diplomingeniør er 3½ år.
- Uverificeret: tømrer (siden findes ikke på ug.dk, søgt 2026-12-09).

## R7 Alle arbejdsfunktioner – afklaret 2026-12-09

Produktejeren ønskede flere fag. LONS20 har løn og pension for 378 arbejdsfunktioner på 4 cifre (DISCO-08) i 2025,
med DST's egne navne. Det er samme kilde og antal som lonstatistikken.dk, der ikke er tilknyttet DST.

- `scripts/hent_loen.py` henter nu alle arbejdsfunktioner med navn. Tallene for de 47 kuraterede fag er uændrede.
- De kuraterede fag beholder deres navn og verificerede længde. De øvrige vises med DST's navn (id `disco_<kode>`).
- Uddannelsen for de øvrige følger ILO's skill level for DISCO-08-gruppen:
  - Hovedgruppe 2 er niveau 4, gruppe 3 er niveau 3, grupperne 4–8 er niveau 2, og gruppe 9 er niveau 1.
  - Lederne: grupperne 11–13 er niveau 4, og gruppe 14 er niveau 3.
  - Forsvaret: 01 er niveau 4, 02 er niveau 2, og 03 er niveau 1.
- Hvert niveau bruger længden fra et "Andet"-fag:
  - Niveau 4 regnes som en kandidat. Det er forsigtigt, fordi det giver færrest arbejdsår.
  - Niveau 3 regnes som en kort videregående uddannelse.
  - Niveau 2 regnes som en erhvervsuddannelse.
  - Niveau 1 regnes som grundskolen.
- Det er forenklingen `ung_uddannelse_fra_disco`. Kilde: ILO, ISCO-08 Volume I, Table 1. Status: sekundær, fordi
  tabellen er læst i ILO's opsummering og ikke i selve PDF'en.

## Uverificeret

- Overenskomsternes pensionsprocent for de største fag (Q1).
- Valget af DISCO-kode for fag, hvor flere koder er mulige (fx social- og sundhedsassistent som 5321, pædagog som
  2343).
- Satserne antages at følge lønudviklingen frem til pensionsalderen (forenkling `ung_satser_foelger_loennen`).
  Det er satsreguleringen i dag, men folkepensionen i dagens kroner bliver derved ca. 1,8 gange så stor for
  årgang 2001. Bør vurderes af produktejeren.
