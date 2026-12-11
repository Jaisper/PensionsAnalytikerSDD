"""Guidedata (JSON fra brugerfladen) → kernens Pensionsprofil og Antagelser.

Ingen regler her: kun typeomsætning. Kernen validerer indholdet (FR-003).
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from typing import Any

from pensionskerne import (
    Aktiv, Antagelser, Bolig, Delordning, Laan, Forbrugsprofil, Loen, Ordning, Partner, PartnerIndkomst, Pensionsprofil, UgyldigtInput,
)
from pensionskerne.model import Efterlevendedaekning, Prioritetstilbud

# Partnerens indkomst indtastes som ét årsbeløb og bruges for alle kalenderår.
PARTNER_AAR = range(2000, 2101)


BEREGNINGSGRUNDLAG = ("egne", "branchestandard")  # 035

def _kraev(data: dict, noegle: str, felt: str) -> Any:
    if not isinstance(data, dict) or data.get(noegle) in (None, ""):
        raise UgyldigtInput(felt, "Feltet skal udfyldes")
    return data[noegle]


def _dato(vaerdi: Any, felt: str, valgfri: bool = False) -> date | None:
    if valgfri and vaerdi in (None, ""):
        return None
    try:
        return date.fromisoformat(str(vaerdi))
    except ValueError:
        raise UgyldigtInput(felt, "Ugyldig dato") from None


def _tal(vaerdi: Any, felt: str, standard: float | None = 0.0) -> float | None:
    if vaerdi in (None, ""):
        return standard
    try:
        return float(vaerdi)
    except (TypeError, ValueError):
        raise UgyldigtInput(felt, "Skal være et tal") from None


def _heltal(vaerdi: Any, felt: str, standard: int | None = None) -> int | None:
    tal = _tal(vaerdi, felt, None)
    if tal is None:
        return standard
    if tal != int(tal):
        raise UgyldigtInput(felt, "Skal være et helt tal")
    return int(tal)


def til_kerne(data: dict) -> tuple[Pensionsprofil, Antagelser]:
    person = _kraev(data, "person", "person")
    partner = None
    if person.get("partner"):
        p = person["partner"]
        foedt = _dato(_kraev(p, "foedselsdato", "person.partner.foedselsdato"), "person.partner.foedselsdato")
        if p.get("profil"):
            partner = Partner(foedselsdato=foedt)  # fuld profil: husstanden udfylder resten (012)
        else:
            indkomst = PartnerIndkomst(oevrig_indkomst=_tal(p.get("oevrig_indkomst_aar"), "person.partner.oevrig_indkomst_aar"))
            partner = Partner(foedselsdato=foedt, indkomst_pr_aar={aar: indkomst for aar in PARTNER_AAR})

    profil = Pensionsprofil(
        foedselsdato=_dato(_kraev(person, "foedselsdato", "person.foedselsdato"), "person.foedselsdato"),
        civilstand=_kraev(person, "civilstand", "person.civilstand"),
        kommune=_kraev(person, "kommune", "person.kommune"),
        folkekirkemedlem=bool(person.get("folkekirkemedlem", False)),
        likvid_formue=_tal(person.get("likvid_formue"), "person.likvid_formue"),
        atp_aarlig=_tal(person.get("atp_aarlig"), "person.atp_aarlig", None),
        ordninger=_ordninger(data.get("ordninger") or []),
        opsparing=_opsparing(person.get("opsparing") or []),
        loen=_loen(person.get("loen")),
        partner=partner,
        boliger=_boliger(data.get("boliger") or [], "dig"),
    )

    a = data.get("antagelser") or {}
    standard = Antagelser()
    # 035: et input uden feltet (gemt før featuren) regnes med egne antagelser (US1-3).
    grundlag = a.get("beregningsgrundlag") or standard.beregningsgrundlag
    if grundlag not in BEREGNINGSGRUNDLAG:
        raise UgyldigtInput("antagelser.beregningsgrundlag", "Vælg branchestandard eller egne antagelser")
    antagelser = Antagelser(
        afkast_efter_pal=_tal(a.get("afkast_efter_pal"), "antagelser.afkast_efter_pal", standard.afkast_efter_pal),
        inflation=_tal(a.get("inflation"), "antagelser.inflation", standard.inflation),
        folkepension_opsaettelse_aar=_heltal(a.get("folkepension_opsaettelse_aar"),
                                             "antagelser.folkepension_opsaettelse_aar", 0),
        plan_slut_alder=_heltal(a.get("plan_slut_alder"), "antagelser.plan_slut_alder"),
        rest_ved_plan_slut=_tal(a.get("rest_ved_plan_slut"), "antagelser.rest_ved_plan_slut", 0.0),  # 040
        # 013b: rækkefølgen, opsparingen bruges i (grænseflade til en senere optimering).
        traekraekkefoelge=tuple(a.get("traekraekkefoelge") or standard.traekraekkefoelge),
        # 023a: afkast efter PAL-skat pr. kalenderår (JSON-nøgler er tekst).
        afkast_forloeb={_heltal(aar, "antagelser.afkast_forloeb"): _tal(v, "antagelser.afkast_forloeb")
                        for aar, v in (a.get("afkast_forloeb") or {}).items()},
        # 033: procent pr. bånd i forhold til de første år; tom = fladt.
        forbrugsprofil=Forbrugsprofil(tuple(_tal(x, "antagelser.forbrugsprofil")
                                            for x in (a.get("forbrugsprofil") or []))),
        beregningsgrundlag=grundlag,
        # 014b T112: kun scenariet med højere variabel rente sætter den (app.rentestress).
        rentestigning_variabel=_tal(a.get("rentestigning_variabel"), "antagelser.rentestigning_variabel", 0.0),
        # 014e: prisudvikling for boligen og vinduet (None = hele serien)
        boligpris=a.get("boligpris") or standard.boligpris,
        boligpris_vindue=_heltal(a.get("boligpris_vindue"), "antagelser.boligpris_vindue"),
        afkast_angivet=bool(a.get("afkast_angivet", False)),  # 035c
    )
    return profil, antagelser


def til_husstand(data: dict) -> tuple[Pensionsprofil, Antagelser, Pensionsprofil, Antagelser] | None:
    """Er partneren angivet som fuld profil (feature 012): begge personers profil og antagelser.
    Kommune, husstandens likvide formue og afkast/inflation er fælles; resten er partnerens eget."""
    p = (data.get("person") or {}).get("partner") or {}
    if not p.get("profil"):
        return None
    profil_a, antagelser_a = til_kerne(data)
    pp = p["profil"]
    profil_b = replace(
        profil_a,
        foedselsdato=profil_a.partner.foedselsdato,
        folkekirkemedlem=bool(pp.get("folkekirkemedlem", False)),
        atp_aarlig=_tal(pp.get("atp_aarlig"), "person.partner.profil.atp_aarlig", None),
        anden_kapitalindkomst=0.0,
        ordninger=_ordninger(pp.get("ordninger") or []),
        opsparing=_opsparing(pp.get("opsparing") or []),
        loen=_loen(pp.get("loen")),
        partner=Partner(foedselsdato=profil_a.foedselsdato),
        boliger=_boliger(data.get("boliger") or [], "partner"),  # 014a: samme boliger, partnerens andel
    )
    # 037: partnerens egen fordeling, eget afkast og eget grundlag. Mangler et felt (gemt før 037), bruges
    # dit. Inflationen er husstandens fælles, så "dagens kroner" er det samme for begge.
    egne = p.get("antagelser") or {}
    felt = "person.partner.antagelser"
    afkast = _tal(egne.get("afkast_efter_pal"), f"{felt}.afkast_efter_pal", antagelser_a.afkast_efter_pal)
    grundlag = egne.get("beregningsgrundlag") or antagelser_a.beregningsgrundlag
    if grundlag not in BEREGNINGSGRUNDLAG:
        raise UgyldigtInput(f"{felt}.beregningsgrundlag", "Vælg branchestandard eller egne antagelser")
    forbrug = (Forbrugsprofil(tuple(_tal(x, f"{felt}.forbrugsprofil") for x in egne["forbrugsprofil"] or []))
               if "forbrugsprofil" in egne else antagelser_a.forbrugsprofil)
    # Stresstestens år (023a) følger partnerens eget afkast: samme afvigelse som dit.
    forskel = afkast - antagelser_a.afkast_efter_pal
    antagelser_b = replace(
        antagelser_a,
        folkepension_opsaettelse_aar=_heltal(
            pp.get("folkepension_opsaettelse_aar"), "person.partner.profil.folkepension_opsaettelse_aar", 0),
        afkast_efter_pal=afkast,
        afkast_forloeb={aar: v + forskel for aar, v in antagelser_a.afkast_forloeb.items()},
        beregningsgrundlag=grundlag,
        forbrugsprofil=forbrug,
        # 040: partnerens egen slutalder og rest. Mangler de (gemt før 040), regnes som standard: alderen er
        # personens egen, så dine værdier kan ikke bruges.
        plan_slut_alder=_heltal(egne.get("plan_slut_alder"), f"{felt}.plan_slut_alder"),
        rest_ved_plan_slut=_tal(egne.get("rest_ved_plan_slut"), f"{felt}.rest_ved_plan_slut", 0.0),
    )
    return profil_a, antagelser_a, profil_b, antagelser_b


def _loen(l: dict | None) -> Loen | None:
    """Løn (feature 017 og 017c). Uden årsløn og deltidsløn: ingen løn."""
    if not l:
        return None
    aarlig = _tal(l.get("aarlig"), "loen.aarlig")
    deltid = _tal(l.get("deltid_aarlig"), "loen.deltid_aarlig")
    if not aarlig and not deltid:
        return None
    return Loen(aarlig=aarlig, stop_alder=_heltal(l.get("stop_alder"), "loen.stop_alder"),
                deltid_aarlig=deltid, deltid_til_alder=_heltal(l.get("deltid_til_alder"), "loen.deltid_til_alder"),
                # Lønsedlen (017c): andele af bruttolønnen.
                pension_eget=_tal(l.get("pension_eget"), "loen.pension_eget"),
                pension_firma=_tal(l.get("pension_firma"), "loen.pension_firma"))


def _boliger(liste: list, hvem: str) -> tuple[Bolig, ...]:
    """Husstandens boliger (feature 014a) med `hvem`s ejerandel ("dig" eller "partner"). Ejerandelene står i %
    for hele husstanden; resten ejes af andre. En bolig, personen ikke ejer noget af, er ikke med i profilen.
    Beløbene er for hele boligen; kernen ganger med andelen."""
    boliger = []
    for i, b in enumerate(liste):
        id = str(b.get("id") or f"bolig{i + 1}")
        felt = f"boliger[{id}]"
        dig = _tal(b.get("ejerandel_pct"), f"{felt}.ejerandel_pct", 100.0)
        partner = _tal(b.get("ejerandel_partner_pct"), f"{felt}.ejerandel_partner_pct", 0.0)
        if dig < 0 or partner < 0 or dig + partner > 100:
            raise UgyldigtInput(f"{felt}.ejerandel_pct",
                                "Ejerandelene skal være mellem 0 og 100 % og tilsammen højst 100 %")
        andel = (dig if hvem == "dig" else partner) / 100
        if andel <= 0:
            continue

        def valgfri(navn: str, b=b, felt=felt) -> float | None:
            return _tal(b.get(navn), f"{felt}.{navn}", None)

        boliger.append(Bolig(
            id=id, type=_kraev(b, "type", f"{felt}.type"), anvendelse=str(b.get("anvendelse") or "helaar"),
            navn=str(b.get("navn") or ""), land=str(b.get("land") or "DK"),
            # 014f: en lejebolig har ingen ejendomsværdi
            ejendomsvaerdi=0.0 if b.get("type") == "leje" else
            _tal(_kraev(b, "ejendomsvaerdi", f"{felt}.ejendomsvaerdi"), f"{felt}.ejendomsvaerdi"),
            grundvaerdi=_tal(b.get("grundvaerdi"), f"{felt}.grundvaerdi"),
            kommune=str(b.get("kommune") or "").strip() or None,
            erhvervet_senest_1998=bool(b.get("erhvervet_senest_1998", False)), ejerandel=andel,
            skatterabat=valgfri("skatterabat"), indefrysning_aar=valgfri("indefrysning_aar"),
            indefrosset_gaeld=valgfri("indefrosset_gaeld"), vaerdi=valgfri("vaerdi"),
            # 014k: boligskattegælden i tre dele, pensionistlån og fravalg af indefrysning
            indefrosset_gaeld_gammel=valgfri("indefrosset_gaeld_gammel"),
            pensionistlaan_gaeld=valgfri("pensionistlaan_gaeld"), pensionistlaan=bool(b.get("pensionistlaan", False)),
            indefrysning_stop_aar=_heltal(b.get("indefrysning_stop_aar"), f"{felt}.indefrysning_stop_aar"),
            laan=_laan(b.get("laan") or [], felt),
            prioritetstilbud=_prioritetstilbud(b.get("prioritetstilbud"), felt),  # 014i FR-013
            # 014g: land og valuta; Sverige er altid i SEK, Danmark i kroner, andet land i den valgte valuta
            valuta=_valuta(b), taxeringsvaerdi=valgfri("taxeringsvaerdi"), lokal_skat_aar=valgfri("lokal_skat_aar"),
            dbo_fritaget=bool(b.get("dbo_fritaget", False)),
            laen=str(b.get("laen") or "").strip() or None,   # 014g: Sverige, länet til prisudviklingen
            # 014c: salg og køb
            salgsaar=_heltal(b.get("salgsaar"), f"{felt}.salgsaar"), salgspris=valgfri("salgspris"),
            salgsomkostninger=valgfri("salgsomkostninger"), provenu_i_plan=bool(b.get("provenu_i_plan", True)),
            husleje_maaned=valgfri("husleje_maaned"), koebsaar=_heltal(b.get("koebsaar"), f"{felt}.koebsaar"),
            koebspris=valgfri("koebspris"), areal_m2=valgfri("areal_m2"),  # 014f
            boligafgift_maaned=valgfri("boligafgift_maaned"),  # 014h
        ))
    return tuple(boliger)


def _valuta(b: dict) -> str:
    land = str(b.get("land") or "DK")
    if land == "DK":
        return "DKK"
    if land == "SE":
        return "SEK"
    return str(b.get("valuta") or "DKK")


def _prioritetstilbud(t: dict | None, bolig_felt: str) -> Prioritetstilbud | None:
    """Et tilbud på et prioritetslån (014i FR-013). Uden rente er der intet tilbud. Renten står i % i guiden."""
    felt = f"{bolig_felt}.prioritetstilbud"
    if not t or _tal(t.get("rente_pct"), f"{felt}.rente", None) is None:
        return None
    return Prioritetstilbud(
        rente=_tal(t["rente_pct"], f"{felt}.rente") / 100,
        loebetid_aar=_heltal(_kraev(t, "loebetid_aar", f"{felt}.loebetid_aar"), f"{felt}.loebetid_aar"),
        afdragsfri_aar=_heltal(t.get("afdragsfri_aar"), f"{felt}.afdragsfri_aar") or 0,
        gebyr=_tal(t.get("gebyr"), f"{felt}.gebyr"), variabel=bool(t.get("variabel", True)))


def _laan(liste: list, bolig_felt: str) -> tuple[Laan, ...]:
    """Lånene i en bolig (feature 014b). Rente og bidrag står i % i guiden."""
    laan = []
    for i, l in enumerate(liste):
        id = str(l.get("id") or f"laan{i + 1}")
        felt = f"{bolig_felt}.laan[{id}]"
        type_ = str(l.get("type") or "fast")
        ned = type_ == "nedsparing"  # 014d: uden gæld og løbetid; beløb pr. år og antal år
        laan.append(Laan(
            id=id, type=type_,
            restgaeld=0.0 if ned else _tal(_kraev(l, "restgaeld", f"{felt}.restgaeld"), f"{felt}.restgaeld"),
            rente=_tal(_kraev(l, "rente_pct", f"{felt}.rente"), f"{felt}.rente") / 100,
            bidragssats=_tal(l.get("bidrag_pct"), f"{felt}.bidragssats") / 100,
            restloebetid_aar=1 if ned else
            _heltal(_kraev(l, "restloebetid_aar", f"{felt}.restloebetid_aar"), f"{felt}.restloebetid_aar"),
            afdragsfri_til_aar=_heltal(l.get("afdragsfri_til_aar"), f"{felt}.afdragsfri_til_aar"),
            # 014d: lån i friværdien
            optaget_aar=_heltal(l.get("optaget_aar"), f"{felt}.optaget_aar"),
            provenu_i_plan=bool(l.get("provenu_i_plan", True)),
            udbetaling_aar=_tal(l.get("udbetaling_aar"), f"{felt}.udbetaling_aar", None),
            udbetaling_antal_aar=_heltal(l.get("udbetaling_antal_aar"), f"{felt}.udbetaling_antal_aar"),
            # 014i: omlægning
            omlaegning_aar=_heltal(l.get("omlaegning_aar"), f"{felt}.omlaegning_aar"),
            omlaegning_loebetid_aar=_heltal(l.get("omlaegning_loebetid_aar"), f"{felt}.omlaegning_loebetid_aar"),
            omlaegning_afdragsfri_aar=_heltal(l.get("omlaegning_afdragsfri_aar"), f"{felt}.omlaegning_afdragsfri_aar") or 0,
        ))
    return tuple(laan)


def _opsparing(liste: list) -> tuple[Aktiv, ...]:
    """Opsparing uden for pension (feature 013 og 013b). Type og brug i planen har standardværdier;
    en tom gevinst på et depot giver antagelsens andel."""
    aktiver = []
    for i, a in enumerate(liste):
        id = str(a.get("id") or f"opsparing{i + 1}")
        gevinst = a.get("urealiseret_gevinst")
        aktiver.append(Aktiv(id=id, saldo=_tal(a.get("saldo"), f"opsparing[{id}].saldo"),
                             type=str(a.get("type") or "bank"), i_plan=bool(a.get("i_plan", True)),
                             urealiseret_gevinst=None if gevinst in (None, "") else _tal(
                                 gevinst, f"opsparing[{id}].urealiseret_gevinst"),
                             aarligt_indskud=_tal(a.get("aarligt_indskud"), f"opsparing[{id}].aarligt_indskud")))
    return tuple(aktiver)


def _ordninger(liste: list) -> tuple[Ordning, ...]:
    ordninger = []
    for i, o in enumerate(liste):
        id = str(o.get("id") or f"ordning{i + 1}")
        felt = f"ordninger[{id}]"
        ordninger.append(Ordning(
            id=id,
            type=_kraev(o, "type", f"{felt}.type"),
            saldo=_tal(o.get("saldo"), f"{felt}.saldo"),
            udbetaling_start_alder=_heltal(_kraev(o, "udbetaling_start_alder", f"{felt}.udbetaling_start_alder"),
                                           f"{felt}.udbetaling_start_alder"),
            oprettet=_dato(o.get("oprettet"), f"{felt}.oprettet", valgfri=True),
            aarlig_indbetaling=_tal(o.get("aarlig_indbetaling"), f"{felt}.aarlig_indbetaling"),
            udbetaling_aar=_heltal(o.get("udbetaling_aar"), f"{felt}.udbetaling_aar"),
            i_buffer=bool(o.get("i_buffer", True)),
            afgift_betalt=bool(o.get("afgift_betalt", False)),
            udbetalingsform=str(o.get("udbetalingsform") or "engangs"),
            tidligste_udbetalingsalder=_tal(o.get("tidligste_udbetalingsalder"), f"{felt}.tidligste_udbetalingsalder", None),
            fra_loen=bool(o.get("fra_loen", False)),
            opdeling=_opdeling(o.get("opdeling"), id),
            efterlevende=_efterlevende(o.get("efterlevende"), felt),  # 022
        ))
    return tuple(ordninger)


def _efterlevende(d: Any, felt: str) -> Efterlevendedaekning | None:
    """022: livrentens dækning til efterlevende: procent af ydelsen i et antal år (tomt = livsvarigt)."""
    if not d:
        return None
    procent = _tal(d.get("procent"), f"{felt}.efterlevende.procent", None)
    if procent is None or not 0 < procent <= 100:
        raise UgyldigtInput(f"{felt}.efterlevende.procent", "Dækningen skal være over 0 og højst 100 %")
    aar = _heltal(d.get("aar"), f"{felt}.efterlevende.aar")
    if aar is not None and aar <= 0:
        raise UgyldigtInput(f"{felt}.efterlevende.aar", "Skriv antal år, eller lad feltet stå tomt for livsvarigt")
    return Efterlevendedaekning(procent=procent / 100, aar=aar)


def _opdeling(liste: Any, id: str) -> tuple[Delordning, ...]:
    """Opdelt ratepension (042): andele i % fra guiden. Fejl i andelen peger på opdelingen; start og varighed
    på forløbets felt, som kernens validering (`ordninger[<id>#n]`)."""
    dele = []
    for i, d in enumerate(liste or [], start=1):
        felt = f"ordninger[{id}#{i}]"
        dele.append(Delordning(
            andel=_tal(d.get("andel_pct"), f"ordninger[{id}].opdeling", None) or 0.0,
            udbetaling_start_alder=_heltal(_kraev(d, "udbetaling_start_alder", f"{felt}.udbetaling_start_alder"),
                                           f"{felt}.udbetaling_start_alder"),
            udbetaling_aar=_heltal(_kraev(d, "udbetaling_aar", f"{felt}.udbetaling_aar"), f"{felt}.udbetaling_aar"),
        ))
    return tuple(replace(d, andel=d.andel / 100) for d in dele)
