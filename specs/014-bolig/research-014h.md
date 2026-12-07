# Research: Bolig (014), del 014h – andelsbolig

Spec: [spec.md](spec.md). Læst 2026-12-07.

## R701 Skat af andelsboligen

- Andelshaveren betaler ikke ejendomsværdiskat. Foreningen ejer ejendommen og betaler grundskylden, som
  ligger i boligafgiften (Skatteministeriets svar til Folketinget om L 107 2020/21,
  [eu.dk](https://www.eu.dk/samling/20201/lovforslag/L107/spm/9/svar/1727452/2304207.pdf), officiel).
  Kernen regner derfor hverken ejendomsværdiskat, grundskyld, nedslag, skatterabat eller indefrysning for en
  andelsbolig.
- Gevinst ved salg af en andel med brugsret til egen bolig er skattefri (ejendomsavancebeskatningsloven § 8,
  stk. 1 og 3; [SKM2006.771.SR](https://info.skat.dk/data.aspx?oid=1567021), bindende svar). Kernen regner
  ingen skat af salget, som for en helårsbolig (014c).
- Renter på andelsboliglån (banklån med pant i andelen) er renteudgifter med fradrag i kapitalindkomsten
  (ligningsloven § 5; samme svar fra Skatteministeriet). Lånene regnes som banklån (014b).

## R702 Værdi og boligafgift

- Andelens pris har et loft (andelsboligloven § 5, maksimalpris). Generalforsamlingen fastsætter
  andelsværdien, og den følger ikke markedet. **Beslutning 1**: værdien følger inflationen (uændret i dagens
  kroner), uden områdeindeks og uden lavt og højt bud. Borgeren kan skrive en anden salgspris.
- Boligafgiften betales til foreningen og dækker bl.a. foreningens lån, grundskyld og vedligeholdelse. Den
  giver ikke fradrag. **Beslutning 2**: borgeren skriver boligafgiften pr. måned. Den er en boligudgift og
  følger inflationen, som huslejen (014f).

## R703 Lån i andelen

- Realkreditlån kan ikke gives i en andel. Andelsboliglån er banklån med pant i andelen, som tinglyses i
  andelsboligbogen. Afgiften er den samme som for pant i fast ejendom (fast beløb plus procent;
  tinglysningsafgiftsloven, Juridisk Vejledning E.B.4.1.1.4, [tax.dk](https://tax.dk/jv/eb/E_B_4_1_1_4.htm),
  sekundær). Kernen bruger `pantafgift` fra 014c.
- Der er ingen lovbestemt belåningsgrænse for banklån i en andel. **Beslutning 3**: banklån og tillægslån
  (014d), ingen nedsparingslån og ingen belåningsgrænse. `FRIVAERDI_FORBEHOLD` siger, at banken afgør, om
  lånet kan gives.
- Overdragelse af en andel tinglyses ikke som et skøde, så der er ingen skødeafgift ved køb af en andel.

## R704 Salg

- Ofte bruges ingen ejendomsmægler. Sælgeren betaler foreningens og administratorens gebyrer. **Beslutning
  4**: salgsomkostningerne er 0 kr. som standard, og borgeren kan skrive sine egne. Der er ingen kilde til et
  typisk beløb.

## R704a Ældrecheck og boligydelse

- Ældrecheck: Formuegrænsen gælder den likvide formue (lov om social pension § 72 d, stk. 2). Listen i § 14 b,
  stk. 2 er udtømmende og nævner hverken andelsbevis eller bolig
  ([danskelove.dk](https://danskelove.dk/pensionsloven/14b); Ældre Sagen,
  [likvid formue](https://www.aeldresagen.dk/viden-og-raadgivning/vaerd-at-vide/f/folkepension-og-foertidspension/folkepension/likvid-formue)).
  Andelsværdien tæller derfor ikke som likvid formue. Det afgør spec'ens NEEDS CLARIFICATION. Pengene fra et salg
  eller et lån tæller, når de står på opsparingen, som i 014c og 014d.
- Boligydelse til pensionister, der er andelshavere i en privat andelsboligforening, gives som lån (lov om
  individuel boligstøtte § 31, stk. 1, nr. 3; [danskelove.dk](https://danskelove.dk/boligst%C3%B8tteloven/31)).
  Som for ejere (014f) regnes den ikke med og vises som forudsætning.

## Afgrænsning

- Andelsboligen er en dansk helårsbolig. En svensk bostadsrätt er ikke med (014g).
- Foreningens økonomi (gæld pr. andel, risiko for stigende boligafgift) er ikke med. Den vises som forbehold.
