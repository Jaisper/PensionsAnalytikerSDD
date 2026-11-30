# Research: Opdelt ratepension (042)

Læst 2026-11-30. Citater er korte og ordrette.

## R001 Kan en ratepension deles op? — PBL § 41

Kilde: Pensionsbeskatningsloven § 41 (https://danskelove.dk/pensionsbeskatningsloven/41).

- Stk. 1: overførsel "af en hel ordning eller en delvis overførsel" til "en anden bestående eller nyoprettet
  ordning for samme person" behandles ikke som ud- og indbetaling, når den sker efter et af numrene.
- Stk. 1, nr. 3: fra "en rateforsikring i pensionsøjemed, rateopsparing i pensionsøjemed eller en ophørende
  livrente" til en tilsvarende ordning, "medmindre ... der er tale om en overførsel efter første udbetaling fra en
  af ordningerne, jf. dog stk. 10".
- Stk. 10: under udbetaling kun, "såfremt sidste udbetaling fra den ordning, hvortil overførslen sker, aftales
  tidligst at skulle ske i det kalenderår, hvor sidste udbetaling fra den overførte ordning ville være sket".

**Beslutning**: Deling før første udbetaling er skattefri efter stk. 1, nr. 3. Under udbetaling begrænser stk. 10
den nye ordnings sidste år; det ligger uden for scope, og ordninger under udbetaling kan ikke deles.

Stk. 1 kræver ikke, at den nye ordning ligger i et andet institut. Om selskabet tilbyder det, er selskabets
praksis (forbehold, FR-007).

## R002 Udbetalingsforløb pr. ordning — PBL § 11 A og JV C.A.10.2.2.4.1

Kilde: Den juridiske vejledning 2026-2, C.A.10.2.2.4.1 (https://tax.dk/jv/ca/C_A_10_2_2_4_1.htm).

- Valget af udbetalingsforløb skal "ske for hver enkelt rateopsparingsordning".
- "Er opsparingen opdelt, beregnes den årlige rateudbetaling af hver enkelt andel af opsparingen af andelens
  værdi ved kalenderårets begyndelse. Se PBL § 11 A, stk. 4."
- Før første rate kan "udbetalingstidspunktet", udbetalingsperioden og udbetalingsforløbet ændres.

**Beslutning**: Hver delordning er en selvstændig ordning med egen start og varighed og sin egen rateplan, som
kernen allerede regner (`rateplan`). En pause er en senere start for en delordning.

Skattestyrelsen (SKM2023.265.SR, https://info.skat.dk/data.aspx?oid=2386797) nævner rater "med en løbetid på
mellem 10 og 30 år" og behandler en delvis overført ordning som en "selvstændig nyoprettet pensionsordning". Det
støtter modellen, men er ikke en generel regel om opdeling.

## R003 Fristen for sidste rate (afklaret 2026-11-30)

Lovteksten bekræfter registrets kilde for `maks_aar_efter_udbetalingsalder`. Fristen er en frist fra ordningens
pensionsudbetalingsalder, ikke en længste varighed fra den valgte start:

- PBL § 8, stk. 1, nr. 3 (rateforsikring): "Der kan ikke aftales senere forfaldstidspunkt for sidste rate, end
  første policedag 30 år efter, at den forsikrede når pensionsudbetalingsalderen."
- PBL § 11 A, stk. 1, nr. 4 (rateopsparing): "…end kalenderåret 30 år efter, at kontohaveren når
  pensionsudbetalingsalderen."
- JV C.A.10.2.2.1.1: grænsen var 25 år før 1. januar 2018 (lov nr. 1682 af 26. december 2017), og en
  rateforsikring kan derfor ikke oprettes senere end 20 år efter pensionsudbetalingsalderen.

Kilde: https://danskelove.dk/pensionsbeskatningsloven/8 og /11a (ikke sammenholdt med Retsinformation).

**Følge (042a)**: Valideringen var allerede rigtig. Tidslinjen viser nu fristen for den enkelte ordning:
varigheden højst `sidste_rate − start + 1` og start højst `sidste_rate − min_aar + 1`
(`visning.graenser`, `ordninger[id].sidste_rate`). Hjælpeteksten forklarer, at senere start giver færre år.

## R004 Modelvalg (ikke lov)

- `MAKS_DELORDNINGER = 3` og tolerancen for andele er modelparametre i `opdeling.py`, som
  `BUFFER_TOLERANCE_KR` i `jaevn.py`. De står ikke i lovregistret.
- Ingen minimumsrate: selskabernes minimum kendes ikke. Forbeholdet nævner det.
- Indbetaling og gebyr fordeles efter andel: forenkling `opdeling_indbetaling_efter_andel` i
  `forenklinger.toml`.
