# Research 044 – satsår 2027

Hentet 2026-12-08.

## R4401 Kilder til 2027-satserne

| Område | Kilde | Status |
|---|---|---|
| Bundskat, mellem-, top- og toptopskat, personfradrag, kapital- og aktieindkomst, skatteloft, reguleringstal 141,3 | [Skatteministeriet, satser i personskatteloven](https://svmn.dk/tal-og-metode/satser/satser-og-beloebsgraenser-i-lovgivningen/personskatteloven) (23.10.2026) | verificeret |
| ASK-loft, rate- og aldersopsparingsloft, pensionistnedslag, indefrysningens bagatelgrænse | Skatteministeriet, beløbsgrænser der reguleres efter PSL § 20, 2026–2027 (18.11.2026, regulering 2,9 %) | verificeret |
| Beskæftigelses-, job- og seniorfradrag | Skatteministeriet, satser i ligningsloven (18.11.2026); [skat.dk, beskæftigelses- og jobfradrag](https://skat.dk/borger/fradrag/arbejdsrelaterede-fradrag/beskaeftigelses-og-jobfradrag) | verificeret |
| Aktiesparekonto (17 %, 179.300 kr.) | Skatteministeriet, satser i aktiesparekontoloven | verificeret |
| Kapitalpensionsafgift 40 % | Skatteministeriet, satser i pensionsbeskatningsloven | verificeret |
| Ejendomsværdiskattens progressionsgrænse 9.007.000 kr. (2026 og 2027) | Skatteministeriets satser (014-spec) | verificeret |
| Indefrysningsrente 2,27 % | Skatteministeriet, lånerente for ejendomsskat (014-spec) | verificeret |
| Kommune-, kirkeskat og grundskyld, 98 kommuner | [kommuneskattesatser_2027.xlsx](https://svmn.dk/media/edpptjbc/kommuneskattesatser_2027.xlsx). 16 kommuner har ændret kommune- eller kirkeskat; grundskyldspromillerne er uændrede. Regnearket for 2026 stemmer fuldt med `kommuner_2026.toml` | verificeret |

## R4402 Seniorfradraget er ændret med virkning fra 2026

L 36 (2026/1), vedtaget 12.11.2026 med tilbagevirkende kraft fra 1.1.2026: det ekstra
beskæftigelsesfradrag til seniorer er 8,5 % af arbejdsindkomsten, højst 37.000 kr. (2026) og 38.100 kr.
(2027), grundbeløb 26.900 kr. (2010-niveau). Det gives til personer med 1–5 år til folkepensionsalderen
(før: 1,4 %, 6.100 kr., to år). Satsen stiger til 10 % fra 2030 (ikke modelleret; kræver en sats pr. år).
Kilder: Skatteministeriets ligningslovstabel (18.11.2026), skat.dk. Lovforslaget på ft.dk kunne ikke
hentes automatisk.

`2026.toml` er rettet. Golden case `test_seniorfradraget_gives_de_fem_sidste_aar` (tidligere `..._to_sidste_aar`)
og `test_skat_loen.py` er ændret efter loven.

## R4403 Arbejdsindkomst for folkepensionister reguleres ikke

bm.dk, satser for 2026 (folkepension), note: "op til 122.004 kr. i indtægt ved personligt arbejde.
Beløbet reguleres ikke." `tp.arbejdsindkomst.bundfradrag` havde `reguleres = true`. Rettet til
ureguleret. Det ændrer kun år efter 2026 for folkepensionister med løn.

## R4404 Ikke offentliggjort endnu (arves fra 2026)

- Folkepension (grundbeløb, pensionstillæg, fradragsbeløb, § 49 c-forhøjelse), personlig
  tillægsprocent, ældrecheck, mediecheck, ATP og boligydelse: bm.dk's sider for 2027 findes ikke endnu
  (404 den 2026-12-08). Sekundære sider nævner en satsreguleringsprocent på 2,45 % for folkepensionen
  og 2,6 % generelt; de er modstridende og bruges ikke.
- Svensk takbelopp for fastighetsavgift 2027 og tinglysningsafgift: ikke slået op; arves.
- AM-bidrag, PAL og andre satser, der ikke ændres årligt, arves uændret.

Når de sociale satser offentliggøres, tilføjes de i `2027.toml` med kilde.
