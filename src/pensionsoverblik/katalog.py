"""Tekster og placeringer til brugerfladen: korttyper og advarselskatalog (data-model.md).

Kun ord og placeringer — ingen tal. Satser vises altid fra regelregistret (Princip II).
"""

KORT: dict[str, dict[str, str]] = {
    "folkepension": {
        "titel": "Folkepension",
        "forklaring": "Grundbeløb og pensionstillæg fra staten. Tillægget bliver mindre, jo mere "
                      "anden indkomst du har.",
        "farve": "--kilde-folkepension",
    },
    "atp": {
        "titel": "ATP",
        "forklaring": "Livslang pension fra ATP, som de fleste har betalt til gennem arbejdet.",
        "farve": "--kilde-atp",
    },
    "ratepension": {
        "titel": "Ratepension",
        "forklaring": "Udbetales over et fast antal år. Beløbet stiger lidt hvert år, fordi resten "
                      "af opsparingen fortsat forrentes.",
        "farve": "--kilde-rate",
    },
    "livsvarig": {
        "titel": "Livsvarig pension",
        "forklaring": "Udbetales hver måned resten af livet.",
        "farve": "--kilde-livsvarig",
    },
    "loen": {
        "titel": "Løn",
        "forklaring": "Din løn efter skat og pensionsindbetaling, så længe du arbejder.",
        "farve": "--kilde-loen",
    },
    "checks": {
        "titel": "Ældrecheck og mediecheck",
        "forklaring": "Ekstra ydelser til folkepensionister med lav indkomst og lille formue. "
                      "Udbetales én gang om året.",
        "farve": "--kilde-checks",
    },
    "boligydelse": {  # 014f
        "titel": "Boligydelse",
        "forklaring": "Tilskud til huslejen for folkepensionister, der lejer. Den er skattefri og bliver "
                      "mindre, jo større indkomst og formue I har.",
        "farve": "--kilde-bolig",
    },
}

ENGANGSKORT = {
    "titel": "Engangsbeløb",
    "forklaring": "Aldersopsparing og kapitalpension udbetales som ét beløb. I det jævne beløb øverst "
                  "er pengene fordelt ud over årene.",
    "farve": "--kilde-engangs",
}

KORT_FOR_KILDETYPE: dict[str, str] = {
    "grundbeloeb": "folkepension",
    "pensionstillaeg": "folkepension",
    "atp": "atp",
    "ratepension": "ratepension",
    "livsvarig": "livsvarig",
    "aeldrecheck": "checks",
    "mediecheck": "checks",
    "loen": "loen",
    "boligydelse": "boligydelse",
    # 022: efter partnerens død
    "efterlevelsespension": "folkepension",
    "efterladt_rate": "ratepension",
    "efterladt_livrente": "livsvarig",
}

# Navnet på den enkelte indkomst i forklaringen af et år (feature 020).
KILDE_TITLER: dict[str, str] = {
    "grundbeloeb": "Grundbeløb", "pensionstillaeg": "Pensionstillæg", "atp": "ATP",
    "ratepension": "Ratepension", "livsvarig": "Livsvarig pension", "aeldrecheck": "Ældrecheck",
    "mediecheck": "Mediecheck", "loen": "Løn", "boligydelse": "Boligydelse",
    "efterlevelsespension": "Efterlevelsespension", "efterladt_rate": "Ratepension efter din partner",
    "efterladt_livrente": "Livrente efter din partner",  # 022
}

# Korttyper, hvor det første år typisk kun er et delår (udbetaling fra måneden efter
# fødselsdagen / checks kræver folkepension pr. 1. januar).
DELAAR_FOERST = {"folkepension", "atp"}

ADVARSLER: dict[str, dict[str, str]] = {
    "ATP_SKOENNET": {"placering": "atp", "ikon": "≈", "titel": "ATP er et skøn"},
    "FORBRUGSPROFIL": {"placering": "hovedtal", "ikon": "≈", "titel": "Din fordeling over tid"},  # 033, 033b
    "REST_VED_PLAN_SLUT": {"placering": "hovedtal", "ikon": "≈", "titel": "Penge tilbage til sidst"},  # 040
    "REST_IKKE_MULIG": {"placering": "hovedtal", "ikon": "!", "titel": "Beløbet kan ikke nås"},  # 040
    "OPDELING_TJEK_SELSKAB": {"placering": "ratepension", "ikon": "!", "titel": "Tjek med dit pensionsselskab"},  # 042
    "UDBETALING_EFTER_PLAN": {"placering": "hovedtal", "ikon": "≈", "titel": "Udbetaling efter planens slutning"},  # 040b
    "RATEPENSION_LOFT": {"placering": "ratepension", "ikon": "!", "titel": "Over loftet for ratepension"},
    "750_TIMER": {"placering": "folkepension", "ikon": "!", "titel": "Krav om arbejde"},
    "OPSAT_ANDRE_FORMER": {"placering": "folkepension", "ikon": "≈", "titel": "Andre udbetalingsformer"},
    "MELLEMSKAT_INTERVAL": {"placering": "graf", "ikon": "!", "titel": "Høj skat i nogle år"},
    "BUFFER_SOM_OPSPARING": {"placering": "hovedtal", "ikon": "≈", "titel": "Bufferen er opsparing"},
    "BUFFER_AFKAST_BRANCHE": {"placering": "hovedtal", "ikon": "≈", "titel": "Bufferens afkast"},  # 035c
    "OPSPARING_FOER_UDBETALING": {"placering": "hovedtal", "ikon": "≈", "titel": "Opsparingen frem til udbetaling"},
    "INDKOMSTHUL": {"placering": "graf", "ikon": "!", "titel": "Ingen indkomst i nogle år"},
    "AKTIEINDKOMST_OVER_GRAENSE": {"placering": "generel", "ikon": "!", "titel": "Stort salg af aktier"},
    "ASK_OVER_LOFT": {"placering": "generel", "ikon": "≈", "titel": "Loftet på aktiesparekontoen"},
    "ALDERSOPSPARING_OVER_LOFT": {"placering": "generel", "ikon": "≈", "titel": "Loftet for aldersopsparing"},
    "BUFFER_IKKE_KONVERGERET": {"placering": "hovedtal", "ikon": "!", "titel": "Usikkert tal"},
    "UDBETALING_FOER_LOVLIG_ALDER": {"placering": "generel", "ikon": "!", "titel": "Tjek din startalder"},
    "PORTIONER_KRAEVER_AFTALE": {"placering": "generel", "ikon": "≈", "titel": "Kapitalpension i portioner"},
    "BOLIG_RABAT_UKENDT": {"placering": "bolig", "ikon": "≈", "titel": "Skatterabat ikke oplyst"},  # 014a
    "BOLIG_INDEFRYSNING_UKENDT": {"placering": "bolig", "ikon": "≈", "titel": "Indefrysning ikke oplyst"},  # 014a
    "BOLIG_GAMLE_LAAN_RENTE": {"placering": "bolig", "ikon": "≈", "titel": "Gamle lån kan få rente"},  # 014k
    "BOLIG_PENSIONISTLAAN_STOPPER": {"placering": "bolig", "ikon": "!", "titel": "Pensionistlånet stopper"},  # 014k
    "AFDRAGSFRIHED_UDLOEBER": {"placering": "bolig", "ikon": "!", "titel": "Afdragsfriheden slutter"},  # 014b
    "BOLIGPRIS_HISTORIK": {"placering": "bolig", "ikon": "≈", "titel": "Historisk prisudvikling"},  # 014e
    "BOLIGPRIS_FAA_HANDLER": {"placering": "bolig", "ikon": "≈", "titel": "Få handler i dit område"},  # 014e
    "UDLAND_GRUNDLAG": {"placering": "bolig", "ikon": "≈", "titel": "Grundlaget for en bolig i udlandet"},  # 014g
    "UDLAND_DBO": {"placering": "bolig", "ikon": "!", "titel": "Fritaget efter en dobbeltbeskatningsoverenskomst"},  # 014g
    "SALG_FRITIDSBOLIG_SKAT": {"placering": "bolig", "ikon": "≈", "titel": "Skat af gevinst ved salg"},  # 014c
    "SALG_GAELD_STOERRE": {"placering": "bolig", "ikon": "!", "titel": "Gælden er større end salgsprisen"},  # 014c
    "SALG_AELDRECHECK": {"placering": "bolig", "ikon": "!", "titel": "Ældrechecken efter salget"},  # 014c
    "SALG_1998_MISTES": {"placering": "bolig", "ikon": "≈", "titel": "1998-nedslaget følger ikke med"},  # 014c
    "BOLIGYDELSE_FORBEHOLD": {"placering": "bolig", "ikon": "≈", "titel": "Boligydelse"},  # 014f
    "FRIVAERDI_FORBEHOLD": {"placering": "bolig", "ikon": "≈", "titel": "Lån i friværdien"},  # 014d
    "ANDEL_FORBEHOLD": {"placering": "bolig", "ikon": "≈", "titel": "Andelsbolig"},  # 014h
    "OMLAEGNING_FORBEHOLD": {"placering": "bolig", "ikon": "≈", "titel": "Omlægning af lånet"},  # 014i
    "OMLAEGNING_KRAEVER_OVERFOERSEL": {"placering": "generel", "ikon": "≈", "titel": "Omlægning af kapitalpension"},
    # 022: hvis din partner dør
    "EFTERLADT_LIVRENTE_OPHOERER": {"placering": "generel", "ikon": "!", "titel": "Livrenten stopper"},
    "EFTERLADT_SAMLEVER_TESTAMENTE": {"placering": "generel", "ikon": "!", "titel": "Samlevere arver ikke uden testamente"},
    "EFTERLADT_SAMLEVER_BOLIG": {"placering": "bolig", "ikon": "!", "titel": "Boligen kræver et testamente"},
}

UKENDT_ADVARSEL = {"placering": "generel", "ikon": "!", "titel": "Bemærk"}
