"""Inputvalidering (FR-003): ugyldigt input giver UgyldigtInput med felt og dansk besked."""
from __future__ import annotations

import math
from datetime import date

from . import register
from .boligpris import VINDUER as BOLIGPRIS_VINDUER  # 014e
from .jaevn import FORBRUG_MAKS, FORBRUG_MIN
from .laan import LAANETYPER
from .model import Antagelser, Pensionsprofil, UgyldigtInput, stopalder
from .regler.folkepension import folkepensionsalder
from .regler.udbetalingsalder import tidligste_udbetalingsalder
from .regler.udland import ANDET, DANMARK, LANDE, SVERIGE  # 014g
from .register.opslag import Regelopslag

ORDNINGSTYPER = ("ratepension", "livsvarig", "aldersopsparing", "kapitalpension")
UDBETALINGSFORMER = ("engangs", "portioner", "ratepension", "livsvarig")
AKTIVTYPER = ("bank", "depot", "ask")  # feature 013 og 013b
BOLIGTYPER = ("parcelhus", "raekkehus", "ejerlejlighed", "sommerhus", "leje", "andel")  # 014a; leje 014f; andel 014h
# 014b: rimelige spænd for lån (ikke lov): satser højst 20 % og løbetid 1–40 år.
LAAN_SATS_MAKS, LAAN_AAR_MAKS = 0.20, 40
# Planens slutning (040): borgerens eget valg inden for et rimeligt spænd (ikke en lovregel).
PLAN_SLUT_MIN, PLAN_SLUT_MAKS = 70, 110


def _ikke_negativ(felt: str, vaerdi: float | None) -> None:
    if vaerdi is not None and vaerdi < 0:
        raise UgyldigtInput(felt, "Beløbet må ikke være negativt")


def valider(profil: Pensionsprofil, antagelser: Antagelser, satsaar: int, beregningsdato: date) -> None:
    if satsaar not in register.satsaar():
        raise UgyldigtInput("satsaar", f"Satsår {satsaar} findes ikke i regelregistret")
    o = Regelopslag(satsaar, beregningsdato.year, 0.0)

    procenter = antagelser.forbrugsprofil.procenter
    if procenter and (any(not FORBRUG_MIN <= x <= FORBRUG_MAKS for x in procenter) or not any(procenter)):
        raise UgyldigtInput("antagelser.forbrugsprofil",
                            "Hver periode skal være mellem 0 og 150 %, og mindst én skal være over 0 %")

    if profil.foedselsdato >= beregningsdato:
        raise UgyldigtInput("foedselsdato", "Fødselsdatoen skal ligge før beregningsdatoen")
    foerste = min(r["foedt_fra"] for r in o.v("fp.folkepensionsalder"))
    if profil.foedselsdato < foerste:
        raise UgyldigtInput("foedselsdato", f"Kernen understøtter kun personer født {foerste:%d.%m.%Y} eller senere")
    fp_alder = folkepensionsalder(profil.foedselsdato, o)

    if profil.civilstand not in ("enlig", "gift", "samlevende", "gift_samlevende"):
        raise UgyldigtInput("civilstand", "Civilstand skal være 'enlig', 'gift' eller 'samlevende'")
    for aar, c in profil.civilstand_fra.items():  # 022
        if c not in ("enlig", "gift", "samlevende", "gift_samlevende"):
            raise UgyldigtInput("civilstand_fra", "Civilstand skal være 'enlig', 'gift' eller 'samlevende'")
        if aar < beregningsdato.year:
            raise UgyldigtInput("civilstand_fra", "Skiftet i civilstand skal ligge fra i år og frem")
    if profil.civilstand != "enlig" and profil.partner is None:
        raise UgyldigtInput("partner", "Gift/samlevende kræver oplysninger om partneren")
    if register.kommune_noegle(satsaar, profil.kommune) is None:
        raise UgyldigtInput("kommune", f"Ukendt kommune: {profil.kommune}")
    _ikke_negativ("likvid_formue", profil.likvid_formue)
    _ikke_negativ("anden_kapitalindkomst", profil.anden_kapitalindkomst)
    _ikke_negativ("atp_aarlig", profil.atp_aarlig)

    if profil.partner is not None:
        if profil.partner.foedselsdato < foerste:
            raise UgyldigtInput("partner.foedselsdato", f"Partneren skal være født {foerste:%d.%m.%Y} eller senere")
        for aar, ind in profil.partner.indkomst_pr_aar.items():
            _ikke_negativ(f"partner.indkomst_pr_aar[{aar}].am_pligtig_arbejdsindkomst", ind.am_pligtig_arbejdsindkomst)
            _ikke_negativ(f"partner.indkomst_pr_aar[{aar}].oevrig_indkomst", ind.oevrig_indkomst)

    set_ids: set[str] = set()
    for ordning in profil.ordninger:
        felt = f"ordninger[{ordning.id}]"
        if ordning.id in set_ids:
            raise UgyldigtInput(felt, "Ordnings-id skal være unikt")
        set_ids.add(ordning.id)
        if ordning.type not in ORDNINGSTYPER:
            raise UgyldigtInput(f"{felt}.type", f"Ukendt ordningstype: {ordning.type}")
        _ikke_negativ(f"{felt}.saldo", ordning.saldo)
        _ikke_negativ(f"{felt}.aarlig_indbetaling", ordning.aarlig_indbetaling)

        if ordning.tidligste_udbetalingsalder is not None:
            tidligste, usikker = float(ordning.tidligste_udbetalingsalder), False  # oplyst af selskabet
        else:
            tidligste, usikker = tidligste_udbetalingsalder(profil.foedselsdato, ordning.oprettet, fp_alder, o)
        if not usikker and ordning.udbetaling_start_alder < tidligste:
            raise UgyldigtInput(
                f"{felt}.udbetaling_start_alder",
                f"Ordningen kan tidligst udbetales fra {tidligste:g} år"
                + ("" if ordning.tidligste_udbetalingsalder is not None else " (afhænger af oprettelsesdatoen)"),
            )
        form = ordning.udbetalingsform
        if form not in UDBETALINGSFORMER:
            raise UgyldigtInput(f"{felt}.udbetalingsform", f"Ukendt udbetalingsform: {form}")
        if form != "engangs" and ordning.type != "kapitalpension":
            raise UgyldigtInput(f"{felt}.udbetalingsform",
                                "Kun en kapitalpension kan udbetales i portioner eller omlægges")
        if ordning.type == "kapitalpension":
            if form in ("ratepension", "livsvarig") and ordning.afgift_betalt:
                raise UgyldigtInput(f"{felt}.udbetalingsform",
                                    "En kapitalpension, hvor afgiften er betalt, kan ikke omlægges til rate eller livrente")
            seneste = math.ceil(tidligste) + o.v("ordning.kapitalpension.seneste_aar_efter_udbetalingsalder")
            if form == "engangs" and ordning.udbetaling_start_alder > seneste:
                raise UgyldigtInput(f"{felt}.udbetaling_start_alder",
                                    f"Kapitalpensionen skal udbetales senest som {seneste}-årig "
                                    "(20 år efter pensionsudbetalingsalderen)")
            if form == "portioner":
                if ordning.udbetaling_aar is None or ordning.udbetaling_aar < 2:
                    raise UgyldigtInput(f"{felt}.udbetaling_aar", "Vælg mindst 2 portioner")
                if ordning.udbetaling_start_alder + ordning.udbetaling_aar - 1 > seneste:
                    raise UgyldigtInput(f"{felt}.udbetaling_aar",
                                        f"Sidste portion skal udbetales senest som {seneste}-årig "
                                        "(20 år efter pensionsudbetalingsalderen)")
        er_rate = ordning.type == "ratepension" or (ordning.type == "kapitalpension" and form == "ratepension")
        if er_rate and ordning.udbetaling_aar is not None:
            min_aar = o.v("ordning.ratepension.min_aar")
            if ordning.udbetaling_aar < min_aar:
                raise UgyldigtInput(f"{felt}.udbetaling_aar", f"En ratepension udbetales over mindst {min_aar} år")
            sidste_tilladte = math.ceil(tidligste) + o.v("ordning.ratepension.maks_aar_efter_udbetalingsalder")
            if ordning.udbetaling_start_alder + ordning.udbetaling_aar - 1 > sidste_tilladte:
                raise UgyldigtInput(
                    f"{felt}.udbetaling_aar",
                    f"Sidste rate må senest udbetales som {sidste_tilladte}-årig",
                )

    if profil.loen is not None:
        _ikke_negativ("loen.aarlig", profil.loen.aarlig)
        _ikke_negativ("loen.deltid_aarlig", profil.loen.deltid_aarlig)
        if profil.loen.deltid_aarlig > 0 and profil.loen.deltid_til_alder is not None and \
                profil.loen.deltid_til_alder <= stopalder(profil, fp_alder):
            raise UgyldigtInput("loen.deltid_til_alder", "Deltidslønnen skal stoppe efter, at du stopper med fuld løn")
        for navn in ("pension_eget", "pension_firma"):
            if not 0 <= getattr(profil.loen, navn) < 1:
                raise UgyldigtInput(f"loen.{navn}", "Procenten skal være mellem 0 og 100")
        if profil.loen.pension_eget + profil.loen.pension_firma > 0 and not any(x.fra_loen for x in profil.ordninger):
            raise UgyldigtInput("loen.pension_firma", "Vælg den ordning, din løn indbetaler pension til")

    aktiv_ids: set[str] = set()
    for aktiv in profil.opsparing:
        felt = f"opsparing[{aktiv.id}]"
        if aktiv.id in aktiv_ids:
            raise UgyldigtInput(felt, "Opsparingens id skal være unikt")
        aktiv_ids.add(aktiv.id)
        if aktiv.type not in AKTIVTYPER:
            raise UgyldigtInput(f"{felt}.type", f"Ukendt opsparingstype: {aktiv.type}")
        _ikke_negativ(f"{felt}.saldo", aktiv.saldo)
        if aktiv.urealiseret_gevinst is not None:
            if aktiv.type != "depot":
                raise UgyldigtInput(f"{felt}.urealiseret_gevinst", "Kun et frit depot har en urealiseret gevinst")
            if not 0 <= aktiv.urealiseret_gevinst <= aktiv.saldo:
                raise UgyldigtInput(f"{felt}.urealiseret_gevinst", "Gevinsten skal være mellem 0 og depotets værdi")
        if aktiv.aarligt_indskud:
            _ikke_negativ(f"{felt}.aarligt_indskud", aktiv.aarligt_indskud)
            if profil.loen is None or (profil.loen.aarlig <= 0 and profil.loen.deltid_aarlig <= 0):
                raise UgyldigtInput(f"{felt}.aarligt_indskud", "Løbende indskud kræver, at du har en løn")

    bolig_ids: set[str] = set()
    helaar_perioder: list[tuple[float, float]] = []
    med_pensionistlaan = 0
    for bolig in profil.boliger:  # 014a
        felt = f"boliger[{bolig.id}]"
        if bolig.id in bolig_ids:
            raise UgyldigtInput(felt, "Boligens id skal være unikt")
        bolig_ids.add(bolig.id)
        if bolig.type not in BOLIGTYPER:
            raise UgyldigtInput(f"{felt}.type", f"Ukendt boligtype: {bolig.type}")
        if bolig.land != DANMARK and bolig.indefrosset_gaeld_gammel:  # research-014v R1004: kun dansk grundskyld
            raise UgyldigtInput(f"{felt}.indefrosset_gaeld_gammel",
                                "De gamle lån fra 2018–2023 gælder kun grundskyld af en dansk bolig")
        if bolig.pensionistlaan:  # 014k: ESL §§ 53–65, kun én dansk ejerbolig (research-014k R903)
            if bolig.land != DANMARK or bolig.type in ("leje", "andel"):
                raise UgyldigtInput(f"{felt}.pensionistlaan", "Pensionistlån gives kun til en dansk ejerbolig")
            med_pensionistlaan += 1
            if med_pensionistlaan > 1:
                raise UgyldigtInput(f"{felt}.pensionistlaan", "Du kan kun få pensionistlån til én ejendom")
        _bolig_andel(bolig, felt)
        _bolig_land(bolig, felt)
        _bolig_leje(bolig, felt)
        _bolig_salg(bolig, felt, beregningsdato.year)
        if bolig.anvendelse not in ("helaar", "fritid"):
            raise UgyldigtInput(f"{felt}.anvendelse", f"Ukendt anvendelse: {bolig.anvendelse}")
        if bolig.anvendelse == "helaar":
            # 014c: højst én helårsbolig ad gangen; en bolig ejes fra købsåret til og med salgsåret
            periode = (bolig.koebsaar or -math.inf, bolig.salgsaar or math.inf)
            if any(periode[0] <= slut and start <= periode[1] for start, slut in helaar_perioder):
                raise UgyldigtInput(f"{felt}.anvendelse", "Du kan kun have én helårsbolig ad gangen. Vælg fritidsbolig, "
                                    "eller lad købet ligge året efter salget")
            helaar_perioder.append(periode)
        if not 0 < bolig.ejerandel <= 1:
            raise UgyldigtInput(f"{felt}.ejerandel", "Ejerandelen skal være over 0 og højst 100 %")
        if any(not 0 <= v <= 1 for v in bolig.ejerandel_fra.values()):  # 022
            raise UgyldigtInput(f"{felt}.ejerandel", "Ejerandelen skal være mellem 0 og 100 %")
        for navn in ("ejendomsvaerdi", "grundvaerdi", "skatterabat", "indefrysning_aar", "indefrosset_gaeld", "vaerdi",
                     "indefrosset_gaeld_gammel", "pensionistlaan_gaeld"):  # 014k
            _ikke_negativ(f"{felt}.{navn}", getattr(bolig, navn))
        if bolig.kommune is not None and register.kommune_noegle(satsaar, bolig.kommune) is None:
            raise UgyldigtInput(f"{felt}.kommune", f"Ukendt kommune: {bolig.kommune}")
        laan_ids: set[str] = set()
        for laan in bolig.laan:  # 014b
            lf = f"{felt}.laan[{laan.id}]"
            if laan.id in laan_ids:
                raise UgyldigtInput(lf, "Lånets id skal være unikt")
            laan_ids.add(laan.id)
            if laan.type not in LAANETYPER:
                raise UgyldigtInput(f"{lf}.type", f"Ukendt lånetype: {laan.type}")
            _ikke_negativ(f"{lf}.restgaeld", laan.restgaeld)
            for navn in ("rente", "bidragssats"):
                if not 0 <= getattr(laan, navn) <= LAAN_SATS_MAKS:
                    raise UgyldigtInput(f"{lf}.{navn}", "Skriv en sats mellem 0 og 20 %")
            _frivaerdilaan(bolig, laan, lf, beregningsdato.year)  # 014d
            if laan.type != "nedsparing" and not 1 <= laan.restloebetid_aar <= LAAN_AAR_MAKS:
                raise UgyldigtInput(f"{lf}.restloebetid_aar", f"Skriv en restløbetid mellem 1 og {LAAN_AAR_MAKS} år")
            sidste = beregningsdato.year + laan.restloebetid_aar - 1
            if laan.afdragsfri_til_aar is not None and not beregningsdato.year <= laan.afdragsfri_til_aar <= sidste:
                raise UgyldigtInput(f"{lf}.afdragsfri_til_aar",
                                    f"Afdragsfriheden skal slutte mellem {beregningsdato.year} og {sidste}")
            if laan.omlaegning_aar is not None:  # 014i
                _omlaegning(laan, lf, beregningsdato.year, sidste, o)
        if bolig.prioritetstilbud is not None:  # 014i FR-013
            _prioritetstilbud(bolig.prioritetstilbud, f"{felt}.prioritetstilbud")

    if not 0 <= antagelser.folkepension_opsaettelse_aar <= o.v("opsat.maks_aar"):
        raise UgyldigtInput(
            "antagelser.folkepension_opsaettelse_aar",
            f"Folkepensionen kan opsættes 0–{o.v('opsat.maks_aar')} år",
        )
    for navn in ("afkast_efter_pal", "inflation", "loenvaekst"):
        if getattr(antagelser, navn) <= -1:
            raise UgyldigtInput(f"antagelser.{navn}", "Satsen skal være større end -100 %")
    if antagelser.boligpris not in ("inflation", "historisk"):  # 014e
        raise UgyldigtInput("antagelser.boligpris", "Vælg inflation eller historisk prisudvikling")
    if antagelser.boligpris_vindue not in BOLIGPRIS_VINDUER:
        raise UgyldigtInput("antagelser.boligpris_vindue", "Vælg hele perioden, de seneste 20 eller 10 år")
    if not 0 <= antagelser.depot_urealiseret_andel <= 1:
        raise UgyldigtInput("antagelser.depot_urealiseret_andel", "Andelen skal være mellem 0 og 100 %")
    if not set(antagelser.traekraekkefoelge) <= set(AKTIVTYPER) or \
            len(set(antagelser.traekraekkefoelge)) != len(antagelser.traekraekkefoelge):
        raise UgyldigtInput("antagelser.traekraekkefoelge", "Rækkefølgen skal bestå af bank, depot og ask")
    if antagelser.satsregulering is not None and antagelser.satsregulering <= -1:
        raise UgyldigtInput("antagelser.satsregulering", "Satsen skal være større end -100 %")
    if antagelser.plan_slut_alder is not None and antagelser.plan_slut_alder <= beregningsdato.year - profil.foedselsdato.year:
        raise UgyldigtInput("antagelser.plan_slut_alder", "Planen skal slutte efter din nuværende alder")
    if antagelser.plan_slut_alder is not None and not PLAN_SLUT_MIN <= antagelser.plan_slut_alder <= PLAN_SLUT_MAKS:
        raise UgyldigtInput("antagelser.plan_slut_alder",
                            f"Skriv en alder mellem {PLAN_SLUT_MIN} og {PLAN_SLUT_MAKS} år")
    if antagelser.rest_ved_plan_slut < 0:
        raise UgyldigtInput("antagelser.rest_ved_plan_slut", "Beløbet kan ikke være negativt")
    if antagelser.livsvarig_min_aar < 1:
        raise UgyldigtInput("antagelser.livsvarig_min_aar", "Skal være mindst 1 år")


def _bolig_land(bolig, felt: str) -> None:
    """Land og valuta (feature 014g): Danmark i kroner, Sverige i SEK med taxeringsvärde, andet land i en valuta
    fra registret. Ejerlejligheder i Sverige er bostadsrätter og venter til andelsboligen (014h)."""
    if bolig.land not in LANDE:
        raise UgyldigtInput(f"{felt}.land", "Vælg Danmark, Sverige eller andet land")
    if bolig.land == DANMARK and bolig.valuta != "DKK":
        raise UgyldigtInput(f"{felt}.valuta", "En bolig i Danmark er i kroner")
    if bolig.land == SVERIGE:
        if bolig.valuta != "SEK":
            raise UgyldigtInput(f"{felt}.valuta", "En bolig i Sverige er i svenske kroner")
        if bolig.type == "ejerlejlighed":
            raise UgyldigtInput(f"{felt}.type", "En bostadsrätt kan vi endnu ikke regne på. Vælg hus eller fritidshus")
        if bolig.taxeringsvaerdi is None:
            raise UgyldigtInput(f"{felt}.taxeringsvaerdi", "Skriv taxeringsvärdet fra den svenske fastighetstaxering")
    if bolig.laen is not None and bolig.land != SVERIGE:
        raise UgyldigtInput(f"{felt}.laen", "Län gælder kun boliger i Sverige")
    if bolig.laen is not None and bolig.laen not in register.boligpriser_se().laen:
        raise UgyldigtInput(f"{felt}.laen", "Vælg et län fra listen")
    if bolig.land == ANDET and bolig.valuta != "DKK" and bolig.valuta not in register.valutakurser().kurser:
        raise UgyldigtInput(f"{felt}.valuta", f"Ukendt valuta: {bolig.valuta}")
    for navn in ("taxeringsvaerdi", "lokal_skat_aar"):
        _ikke_negativ(f"{felt}.{navn}", getattr(bolig, navn))


def _frivaerdilaan(bolig, laan, lf: str, i_aar: int) -> None:
    """Lån i friværdien (feature 014d): optagelsesåret i boligens periode; et nedsparingslån er nyt og har beløb
    pr. år og antal år. Belåningsgrænserne tjekkes i fremskrivningen mod boligens værdi."""
    if laan.type == "nedsparing":
        if laan.optaget_aar is None:
            raise UgyldigtInput(f"{lf}.optaget_aar", "Skriv det år, udbetalingerne starter")
        if laan.restgaeld:
            raise UgyldigtInput(f"{lf}.restgaeld", "Et nedsparingslån starter uden gæld")
        if not laan.udbetaling_aar or laan.udbetaling_aar <= 0:
            raise UgyldigtInput(f"{lf}.udbetaling_aar", "Skriv beløbet, du vil have udbetalt om året")
        if not laan.udbetaling_antal_aar or laan.udbetaling_antal_aar < 1:
            raise UgyldigtInput(f"{lf}.udbetaling_antal_aar", "Skriv, hvor mange år du vil have udbetalinger")
    if laan.optaget_aar is not None:
        if not max(i_aar, bolig.koebsaar or i_aar) <= laan.optaget_aar <= (bolig.salgsaar or laan.optaget_aar):
            raise UgyldigtInput(f"{lf}.optaget_aar", "Lånet skal optages i år eller senere, mens du ejer boligen")


def _prioritetstilbud(t, felt: str) -> None:
    """Et tilbud på et prioritetslån (014i FR-013): rente, løbetid, afdragsfrihed inden for løbetiden og gebyrer."""
    if not 0 <= t.rente <= LAAN_SATS_MAKS:
        raise UgyldigtInput(f"{felt}.rente", "Skriv en sats mellem 0 og 20 %")
    if not 1 <= t.loebetid_aar <= LAAN_AAR_MAKS:
        raise UgyldigtInput(f"{felt}.loebetid_aar", f"Skriv en løbetid mellem 1 og {LAAN_AAR_MAKS} år")
    if not 0 <= t.afdragsfri_aar <= t.loebetid_aar:
        raise UgyldigtInput(f"{felt}.afdragsfri_aar", "Afdragsfriheden kan højst være lånets løbetid")
    _ikke_negativ(f"{felt}.gebyr", t.gebyr)


def _omlaegning(laan, lf: str, i_aar: int, sidste: int, o: Regelopslag) -> None:
    """Omlægning (014i, research-014i R801): et realkreditlån, i år eller senere og før lånets sidste år, med højst
    registrets løbetid og afdragsfrihed for en ejerbolig."""
    if laan.type not in ("fast", "variabel"):
        raise UgyldigtInput(f"{lf}.type", "Kun et realkreditlån kan lægges om")
    if not i_aar <= laan.omlaegning_aar <= sidste:
        raise UgyldigtInput(f"{lf}.omlaegning_aar", f"Lånet skal lægges om mellem {i_aar} og {sidste}")
    loebetid = o.v("bolig.realkredit.loebetid_maks_aar")
    if laan.omlaegning_loebetid_aar is None or not 1 <= laan.omlaegning_loebetid_aar <= loebetid:
        raise UgyldigtInput(f"{lf}.omlaegning_loebetid_aar", f"Skriv en løbetid mellem 1 og {loebetid} år")
    fri = min(o.v("bolig.realkredit.afdragsfri_maks_aar"), laan.omlaegning_loebetid_aar)
    if not 0 <= laan.omlaegning_afdragsfri_aar <= fri:
        raise UgyldigtInput(f"{lf}.omlaegning_afdragsfri_aar", f"Afdragsfriheden kan højst være {fri} år")


def _bolig_andel(bolig, felt: str) -> None:
    """Andelsbolig (feature 014h, research-014h): en dansk helårsbolig uden boligskat (foreningen betaler
    grundskylden) og kun med banklån (ingen realkredit og ingen nedsparingslån). Boligafgift kun for en andel."""
    _ikke_negativ(f"{felt}.boligafgift_maaned", bolig.boligafgift_maaned)
    if bolig.type != "andel":
        if bolig.boligafgift_maaned:
            raise UgyldigtInput(f"{felt}.boligafgift_maaned", "Boligafgift hører til en andelsbolig")
        return
    if bolig.land != DANMARK:
        raise UgyldigtInput(f"{felt}.land", "En andelsbolig ligger i Danmark")
    if bolig.anvendelse != "helaar":
        raise UgyldigtInput(f"{felt}.anvendelse", "En andelsbolig er din helårsbolig")
    for navn, tekst in (("grundvaerdi", "En andelsbolig har ingen grundværdi. Foreningen betaler grundskylden"),
                        ("erhvervet_senest_1998", "1998-nedslaget gælder ikke en andelsbolig"),
                        ("skatterabat", "En andelsbolig har ingen ejendomsværdiskat og dermed ingen skatterabat"),
                        ("indefrysning_aar", "En andelsbolig har ingen boligskat at indefryse"),
                        ("indefrosset_gaeld", "En andelsbolig har ingen boligskat at indefryse"),
                        ("indefrosset_gaeld_gammel", "En andelsbolig har ingen boligskat at indefryse"),
                        ("pensionistlaan_gaeld", "Foreningen betaler grundskylden for en andelsbolig")):
        if getattr(bolig, navn):
            raise UgyldigtInput(f"{felt}.{navn}", tekst)
    for laan in bolig.laan:
        if laan.type != "bank":
            raise UgyldigtInput(f"{felt}.laan[{laan.id}].type", "Lån i en andelsbolig er banklån")


def _bolig_leje(bolig, felt: str) -> None:
    """Lejebolig (feature 014f): husleje og areal; en helårsbolig uden ejendomsværdi, lån og salg."""
    _ikke_negativ(f"{felt}.areal_m2", bolig.areal_m2)
    if bolig.type != "leje":
        return
    if not bolig.husleje_maaned:
        raise UgyldigtInput(f"{felt}.husleje_maaned", "Skriv huslejen pr. måned")
    if not bolig.areal_m2:
        raise UgyldigtInput(f"{felt}.areal_m2", "Skriv boligens areal i m²")
    if bolig.ejendomsvaerdi or bolig.laan or bolig.land != "DK":
        raise UgyldigtInput(f"{felt}.ejendomsvaerdi", "En lejebolig har ingen ejendomsværdi, lån eller land")
    if bolig.anvendelse != "helaar":
        raise UgyldigtInput(f"{felt}.anvendelse", "En lejebolig er din helårsbolig")
    if bolig.salgsaar is not None or bolig.koebsaar is not None:
        raise UgyldigtInput(f"{felt}.salgsaar", "En lejebolig kan ikke sælges eller købes")


def _bolig_salg(bolig, felt: str, i_aar: int) -> None:
    """Salg og køb (feature 014c): år fra i år, salget efter købet, husleje kun efter et salg, og en købt bolig
    har ikke 1998-nedslaget (ESL § 23, stk. 2: det bortfalder ved ejerskifte)."""
    for navn in ("salgspris", "salgsomkostninger", "husleje_maaned", "koebspris"):
        _ikke_negativ(f"{felt}.{navn}", getattr(bolig, navn))
    if bolig.koebsaar is not None:
        if bolig.koebsaar < i_aar:
            raise UgyldigtInput(f"{felt}.koebsaar", "Købsåret skal være i år eller senere. Har du allerede købt "
                                "boligen, så lad feltet stå tomt")
        if bolig.koebspris is None:
            raise UgyldigtInput(f"{felt}.koebspris", "Skriv, hvad boligen koster")
        if bolig.erhvervet_senest_1998:
            raise UgyldigtInput(f"{felt}.erhvervet_senest_1998", "En bolig, du køber, giver ikke 1998-nedslaget")
    if bolig.salgsaar is not None:
        if bolig.salgsaar < max(i_aar, bolig.koebsaar or i_aar):
            raise UgyldigtInput(f"{felt}.salgsaar", "Salgsåret skal være i år eller senere og ikke før købsåret")
    elif bolig.husleje_maaned and bolig.type != "leje":
        raise UgyldigtInput(f"{felt}.husleje_maaned", "Husleje efter salget kræver et salgsår")
