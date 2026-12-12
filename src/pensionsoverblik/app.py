"""Indgangspunkt for brugerfladen (feature 005, D1). Kaldes af browserens worker i Pyodide.

Rene funktioner uden I/O: input kommer kun som argumenter, og dagens dato gives af browseren
(Princip VI). Svar og fejl er data — {"ok": True, "data": ...} eller {"ok": False, "fejl":
{"kode", "felt", "besked"}} — med samme indhold som de tidligere HTTP-endpoints. Intet gemmes
eller logges, og intet forlader browseren (Princip VII og XI).
"""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date

from pensionskerne import UgyldigtInput, beregn as kerne_beregn, register

from .oversaet import til_husstand, til_kerne
from .pdfimport.aflaeser import AflaesningFejl, vaelg_aflaeser
from .pdfimport.omsaet import til_guide
from .visning import MAANEDER, byg_visning, graenser

MAKS_PDF_BYTES = 25 * 1024 * 1024
# Den lokale parser (Princip XI). Oprettes først ved første PDF, så beregningen kan starte uden
# pdfplumber, pdfminer og cryptography, som browseren henter senere (research R005).
AFLAESER = None


def _satsaar() -> int:
    return max(register.satsaar())


def _ok(data) -> dict:
    return {"ok": True, "data": data}


def _fejl(kode: str, besked: str, felt: str | None = None) -> dict:
    return {"ok": False, "fejl": {"kode": kode, "felt": felt, "besked": besked}}


def forklaringer() -> dict:
    """Forklaringskataloget (feature 020): ord og pladsholdere, aldrig borgerens tal."""
    from .forklaring import katalog

    return katalog()


def metode() -> dict:
    """Metodesiden (feature 020d, US4): kataloget, forenklingerne og hele regelregistret for det
    nyeste satsår. Kræver ingen data fra borgeren; teksterne følger registret automatisk."""
    from dataclasses import asdict

    from .forklaring import katalog

    aar = _satsaar()
    return {
        "satsaar": aar,
        "forklaringer": katalog(),
        "forenklinger": [asdict(f) for f in register.forenklinger()],
        # 044: poster uden en offentliggjort sats for året arves fra et tidligere satsår ("aar").
        "satser": [{"id": p.id, "vaerdi": p.vaerdi if p.enhed != "tabel" else None, "enhed": p.enhed,
                    "kilde": p.kilde, "status": p.status, "aar": a} for a, p in register.poster_med_aar(aar)],
    }


CSV_KOLONNER = (  # (overskrift, nøgle i visningens år) — år for år, beløb i årets kroner, hele kroner
    ("Alder", "alder"), ("Kalenderår", "kalenderaar"), ("Personlig indkomst", "personlig_indkomst"),
    ("Skat", "skat"), ("Efter skat", "netto"), ("Efter skat i dagens kroner", "netto_real"),
    ("Indtægtsgrundlag", "indtaegtsgrundlag"), ("Tillægsprocent", "tillaegsprocent"),
    ("Engangsbeløb", "engangsbeloeb"), ("Kapitalindkomst", "kapitalindkomst"),
    ("Skat af kapitalindkomst", "skat_kapitalindkomst"), ("Aktieindkomst", "aktieindkomst"),
    ("Skat af aktieindkomst", "skat_aktieindkomst"), ("Skat af aktiesparekonto", "skat_aktiesparekonto"),
    ("Indskud på aktiesparekonto", "indskud_opsparing"),
    ("Renter og bidrag", "renteudgifter"), ("Boligskat", "boligskat"), ("Boligudgifter", "boligudgift"),  # 014
)


def eksport(guide_json: str, idag: str) -> dict:
    """Eksport af regnestykket (feature 020d, US6): hele beregningen som JSON og år for år som CSV.
    Laves lokalt; borgerens svar indeholder hverken CPR, navne eller policenumre (Princip VII)."""
    r = beregn(guide_json, idag)
    if not r["ok"]:
        return r
    v = r["data"]

    def del_af(visning: dict) -> dict:
        return {k: visning[k] for k in ("hovedtal", "aar", "formue")}

    data = {"satsaar": _satsaar(), "beregnet": idag, "input": json.loads(guide_json),
            "antagelser": v["antagelser"], "satser": v["satser"], "forenklinger": v["forenklinger"],
            "advarsler": v["hovedtal_advarsler"] + v["generelle_advarsler"], **del_af(v)}
    if v.get("husstand"):
        data["partner"] = del_af(v["husstand"]["partner"])
    linjer = [";".join(navn for navn, _ in CSV_KOLONNER)]
    for a in v["aar"]:
        linjer.append(";".join(str(a[k]) if isinstance(a[k], int) else str(round(a[k])) for _, k in CSV_KOLONNER))
    return _ok({"filnavn": f"pensionsoverblik-{idag}", "json": json.dumps(data, ensure_ascii=False, indent=2),
                "csv": "\n".join(linjer) + "\n"})


def kommuner() -> list[dict]:
    navne = register.kommunenavne(_satsaar())
    return sorted(({"noegle": k, "navn": v} for k, v in navne.items()), key=lambda k: k["navn"].casefold())


def laen() -> list[dict]:
    """Län i Sverige til boligens prisudvikling (014g), Riket først, som SCB opgør dem."""
    return [{"kode": k, "navn": v} for k, v in register.boligpriser_se().laen.items()]


def _data(guide_json: str, idag: str) -> tuple[dict, date]:
    try:
        data = json.loads(guide_json)
    except ValueError:
        raise UgyldigtInput("body", "Forespørgslen kunne ikke læses") from None
    try:
        dato = date.fromisoformat(idag)
    except ValueError:
        raise UgyldigtInput("idag", "Ugyldig dato fra browseren") from None
    return data, dato


def _input(guide_json: str, idag: str):
    data, dato = _data(guide_json, idag)
    profil, antagelser = til_kerne(data)
    return profil, antagelser, dato


# Kernens feltnavne for partnerens profil → guidens felter (ordninger har unikke id'er i forvejen).
PARTNER_FELTER = {
    "foedselsdato": "person.partner.foedselsdato",
    "atp_aarlig": "person.partner.profil.atp_aarlig",
    "antagelser.folkepension_opsaettelse_aar": "person.partner.profil.folkepension_opsaettelse_aar",
    "loen.aarlig": "person.partner.profil.loen.aarlig",
    "loen.deltid_aarlig": "person.partner.profil.loen.deltid_aarlig",
    "loen.deltid_til_alder": "person.partner.profil.loen.deltid_til_alder",
    "antagelser.forbrugsprofil": "person.partner.antagelser.forbrugsprofil",  # 037
    "antagelser.plan_slut_alder": "person.partner.antagelser.plan_slut_alder",  # 040
    "antagelser.rest_ved_plan_slut": "person.partner.antagelser.rest_ved_plan_slut",  # 040
}


def _husstand(data: dict, dato: date):
    """(profil_a, antagelser_a, profil_b, antagelser_b, husstand) for en fuld partner, ellers None."""
    from pensionskerne.husstand import beregn_husstand
    from pensionskerne.validering import valider

    hus = til_husstand(data)
    if hus is None:
        return None
    profil_a, antagelser_a, profil_b, antagelser_b = hus
    try:
        valider(profil_b, antagelser_b, _satsaar(), dato)
    except UgyldigtInput as e:
        raise UgyldigtInput(PARTNER_FELTER.get(e.felt, e.felt), e.besked) from None
    return profil_a, antagelser_a, profil_b, antagelser_b, beregn_husstand(
        profil_a, antagelser_a, profil_b, antagelser_b, _satsaar(), dato)


def _samlet(h, profil_a, profil_b, v_a: dict, v_b: dict) -> dict:
    """Parrets samlede oversigt pr. kalenderår (feature 012): hvert faste beløb og summen,
    netto pr. person og den samlede jævne udbetaling (kr./md., dagens kroner)."""
    def pr_aar(res):
        aar = {a.kalenderaar: a.netto_real / 12 for a in res.aar}
        fra = res.jaevn_fra_alder or res.aar[0].alder  # arbejdsår (017) er ikke et fast beløb
        jaevn = {a.kalenderaar: j.jaevn * a.realfaktor / 12 for j, a in zip(res.jaevn.aar, res.aar)
                 if a.alder >= fra} if res.jaevn else {}
        return aar, jaevn

    def formue(res, profil):
        foedt = profil.foedselsdato.year
        return {foedt + f.alder: (f.i_plan + f.uden_for_plan) * f.realfaktor for f in res.formue}

    netto_a, jaevn_a = pr_aar(h.a)
    netto_b, jaevn_b = pr_aar(h.b)
    alle = netto_a.keys() | netto_b.keys()
    kalenderaar = list(range(min(alle), max(alle) + 1))
    return {
        "maaned": v_a["hovedtal"]["maaned"] + v_b["hovedtal"]["maaned"],
        "dig": {"maaned": v_a["hovedtal"]["maaned"]},
        "partner": {"maaned": v_b["hovedtal"]["maaned"]},
        "kalenderaar": kalenderaar,
        "netto_dig": [netto_a.get(k, 0.0) for k in kalenderaar],
        "netto_partner": [netto_b.get(k, 0.0) for k in kalenderaar],
        "jaevn": [jaevn_a.get(k, 0.0) + jaevn_b.get(k, 0.0) for k in kalenderaar],
        "alder_dig": [k - profil_a.foedselsdato.year for k in kalenderaar],
        "alder_partner": [k - profil_b.foedselsdato.year for k in kalenderaar],
        "formue": _samlet_formue(formue(h.a, profil_a), formue(h.b, profil_b), v_a["formue"], v_b["formue"]),
    }


def _samlet_formue(a: dict[int, float], b: dict[int, float], v_a: dict | None, v_b: dict | None) -> dict | None:
    """Husstandens opsparing pr. kalenderår (dagens kroner, feature 013). Efter en persons sidste
    beregningsår tælles vedkommendes restformue med uændret."""
    if v_a is None and v_b is None:
        return None
    kalenderaar = list(range(min(a.keys() | b.keys()), max(a.keys() | b.keys()) + 1))

    def vaerdi(d, k):
        return d[k] if k in d else (d[max(d)] if d and k > max(d) else 0.0)

    return {"kalenderaar": kalenderaar, "i_alt": [vaerdi(a, k) + vaerdi(b, k) for k in kalenderaar],
            "rest": (v_a["rest"] if v_a else 0.0) + (v_b["rest"] if v_b else 0.0)}


def _resultater(data: dict, dato: date):
    """(dit resultat, partnerens eller None, profil, partnerens profil eller None, husstand eller None)."""
    hus = _husstand(data, dato)
    if hus is None:
        profil, antagelser = til_kerne(data)
        return kerne_beregn(profil, antagelser, _satsaar(), dato), None, profil, None, None
    profil, _, profil_b, _, h = hus
    return h.a, h.b, profil, profil_b, h


def _visninger(data: dict, dato: date):
    """(visning, partnerens visning eller None, profil, partnerens profil eller None, husstand eller None,
    (dit resultat, partnerens eller None))."""
    res_a, res_b, profil, profil_b, h = _resultater(data, dato)
    return (byg_visning(res_a, profil), byg_visning(res_b, profil_b) if res_b is not None else None,
            profil, profil_b, h, (res_a, res_b))


def _noegletal(res_a, res_b, lav_a=None, lav_b=None) -> dict:
    """Nøgletallene (043) for dig, partneren og jer samlet, som JSON (kalenderår som tekst)."""
    from pensionskerne.sammenligning import noegletal, samlet

    a = noegletal(res_a, lav_a)
    b = noegletal(res_b, lav_b) if res_b is not None else None
    return {"dig": _tal_til_json(a), "partner": _tal_til_json(b) if b else None,
            "samlet": _tal_til_json(samlet(a, b)) if b else None}


def _tal_til_json(n) -> dict:
    from dataclasses import asdict

    d = asdict(n)
    for k in ("pr_aar", "lav_pr_aar"):
        if d.get(k) is not None:
            d[k] = {str(aar): v for aar, v in d[k].items()}
    return d


def _tal_fra_json(tekst: str, klasse):
    d = json.loads(tekst)
    for k in ("pr_aar", "lav_pr_aar"):
        if d.get(k) is not None:
            d[k] = {int(aar): float(v) for aar, v in d[k].items()}
    return klasse(**{f: d.get(f) for f in klasse.__dataclass_fields__})


# Prisen for resten (040): år, hvor det faste beløb falder mindre end et halvt hundrede kr. om måneden, er
# afrundingsstøj (hovedtallet vises afrundet til hele hundrede).
PRIS_TAERSKEL_MAANED = 50


def _partnerens_antagelser(data: dict) -> dict | None:
    return ((data.get("person") or {}).get("partner") or {}).get("antagelser")


def _med_pris(visning: dict, uden: dict) -> None:
    """Prisen for resten ved planens slutning (040): hvor meget det faste beløb falder (kr./md., dagens kroner)
    i forhold til samme beregning uden rest, og fra hvilken alder. Resten binder det sidste segment af
    udjævningen, så det er ofte de senere år, der falder, ikke hovedtallet (det laveste niveau)."""
    rest = visning["antagelser"]["rest_ved_plan_slut"]
    if rest <= 0:
        return
    med_j, uden_j = visning["graf"]["jaevn"] or [], uden["graf"]["jaevn"] or []
    aldre = visning["graf"]["aldre"]
    forskel = {alder: (u or 0.0) - (m or 0.0) for alder, m, u in zip(aldre, med_j, uden_j)}
    falder = [alder for alder, x in forskel.items() if x >= PRIS_TAERSKEL_MAANED]
    visning["hovedtal"]["rest"] = {"beloeb": rest, "alder": visning["hovedtal"]["til_alder"],
                                   "pris_maaned": round(max(forskel.values(), default=0.0), -2) if falder else 0.0,
                                   "fra_alder": falder[0] if falder else None}


def beregn(guide_json: str, idag: str, med_pris: bool = True) -> dict:
    """Hele visningen. Med en rest ved planens slutning (040) også prisen for den (én beregning mere);
    scenarierne behøver den ikke (`med_pris=False`)."""
    try:
        data, dato = _data(guide_json, idag)
        visning, partner, profil, profil_b, h, (res_a, res_b) = _visninger(data, dato)
        visning["noegletal"] = _noegletal(res_a, res_b)  # 043: forskellen til gemte scenarier
        if med_pris and (visning["antagelser"]["rest_ved_plan_slut"] > 0
                         or (partner is not None and partner["antagelser"]["rest_ved_plan_slut"] > 0)):
            uden = json.loads(json.dumps(data))
            for a in (uden.get("antagelser"), _partnerens_antagelser(uden)):
                if a:
                    a["rest_ved_plan_slut"] = 0
            uden_a, uden_b, *_ = _visninger(uden, dato)
            _med_pris(visning, uden_a)
            if partner is not None:
                _med_pris(partner, uden_b)
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)
    visning["graenser"] = graenser(profil, _satsaar())
    if partner is not None:
        partner["graenser"] = graenser(profil_b, _satsaar())
        visning["husstand"] = {"partner": partner, "samlet": _samlet(h, profil, profil_b, visning, partner)}
    return _ok(visning)


def stopalder(guide_json: str, idag: str, maaned: float) -> dict:
    """"Hvornår kan jeg stoppe?" (feature 017, US3): afprøver hver stopalder fra i dag til
    folkepensionsalderen med den nuværende plan og giver den tidligste, hvor det faste beløb
    (hovedtallet) når ønsket — ellers den bedste. Alle aldre afprøves (Princip V)."""
    from pensionskerne.register.opslag import Regelopslag
    from pensionskerne.regler.folkepension import folkepensionsalder

    try:
        data, dato = _data(guide_json, idag)
        profil, _ = til_kerne(data)
        if profil.loen is None or profil.loen.aarlig <= 0:
            raise UgyldigtInput("loen.aarlig", "Skriv din løn, så vi kan finde ud af, hvornår du kan stoppe")
        fra = dato.year - profil.foedselsdato.year
        til = folkepensionsalder(profil.foedselsdato, Regelopslag(_satsaar(), dato.year, 0.0))
        resultater = []
        for alder in range(fra, til + 1):
            data["person"]["loen"] = {**data["person"]["loen"], "stop_alder": alder}
            r = beregn(json.dumps(data), idag, med_pris=False)
            if not r["ok"]:
                return r
            resultater.append({"alder": alder, "maaned": r["data"]["hovedtal"]["maaned"]})
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)
    tidligste = next((x for x in resultater if x["maaned"] >= maaned), None)
    bedste = max(resultater, key=lambda x: (x["maaned"], -x["alder"]))
    return _ok({"kunne": tidligste is not None, **(tidligste or {"alder": None, "maaned": None}),
                "bedste": bedste, "fra": fra, "til": til, "afproevet": len(resultater), "alle": resultater})


# "Hvor skal næste krone hen?" (feature 021): én ekstra årlig indbetaling fra lønnen frem til
# stopalderen, afprøvet pr. alternativ med en fuld beregning. Ratepensionen får beløbet før skat; de
# andre får det, ratepensionen koster efter skat, så lønnen efter skat falder lige meget.
NAESTE_KRONE = (  # nøgle, titel
    ("ratepension", "Ratepension"),
    ("aldersopsparing", "Aldersopsparing"),
    ("ask", "Aktiesparekonto"),
    ("bank", "Opsparing i banken"),
)
NAESTE_KRONE_LOFT = {"ratepension": "RATEPENSION_LOFT", "aldersopsparing": "ALDERSOPSPARING_OVER_LOFT",
                     "ask": "ASK_OVER_LOFT"}
YDELSER = ("pensionstillaeg", "aeldrecheck", "mediecheck")


def _koder(v) -> set[str]:
    """Alle advarselskoder i en visning (hovedtal, generelle, kort og graf)."""
    if isinstance(v, dict):
        return ({v["kode"]} if isinstance(v.get("kode"), str) else set()).union(*(_koder(x) for x in v.values()))
    if isinstance(v, list):
        return set().union(*(_koder(x) for x in v))
    return set()


def _fast_beloeb(v: dict) -> float:
    """Det faste beløb pr. måned i dagens kroner i gennemsnit fra hovedtallets første år (021).
    Hovedtallet er det laveste niveau; udjævningen låner aldrig, så penge, der først kommer ved
    folkepensionsalderen, kan ikke løfte de tidlige år. Gennemsnittet tæller alle pengene med."""
    fra = v["hovedtal"]["fra_alder"]
    vaerdier = [a["jaevn"] * a["realfaktor"] / MAANEDER for a in v["aar"] if a["alder"] >= fra and a["jaevn"] is not None]
    return sum(vaerdier) / len(vaerdier) if vaerdier else v["hovedtal"]["maaned"]


def naeste_krone(guide_json: str, idag: str, beloeb: float) -> dict:
    from pensionskerne.model import stopalder
    from pensionskerne.register.opslag import Regelopslag
    from pensionskerne.regler.folkepension import folkepensionsalder

    try:
        data, dato = _data(guide_json, idag)
        profil, _ = til_kerne(data)
        if profil.loen is None or profil.loen.aarlig <= 0:
            raise UgyldigtInput("loen.aarlig", "Skriv din løn, så vi kan sammenligne, hvor næste krone gør mest gavn")
        if not beloeb or beloeb <= 0:
            raise UgyldigtInput("naeste_krone.beloeb", "Skriv et beløb om året")
        fp = folkepensionsalder(profil.foedselsdato, Regelopslag(_satsaar(), dato.year, 0.0))
        stop = stopalder(profil, fp)  # 030: uden valgt stopalder den første udbetaling

        def regn(d: dict) -> dict:
            r = beregn(json.dumps(d), idag)
            if not r["ok"]:
                raise UgyldigtInput(r["fejl"].get("felt"), r["fejl"]["besked"])
            return r["data"]

        def maal(v: dict) -> float:
            return _fast_beloeb(v) + (_fast_beloeb(v["husstand"]["partner"]) if v.get("husstand") else 0.0)

        def ordning(type_: str, indbetaling: float) -> dict:
            return {"id": f"naeste-krone-{type_}", "type": type_, "saldo": 0, "udbetaling_start_alder": fp,
                    "oprettet": dato.isoformat(), "aarlig_indbetaling": indbetaling,
                    "udbetaling_aar": 10 if type_ == "ratepension" else None}

        def med_ordning(type_: str, indbetaling: float) -> dict:
            return {**data, "ordninger": list(data.get("ordninger") or []) + [ordning(type_, indbetaling)]}

        def med_indskud(type_: str, indskud: float) -> dict:
            aktiv = {"id": f"naeste-krone-{type_}", "type": type_, "saldo": 0, "i_plan": True, "aarligt_indskud": indskud}
            person = data["person"]
            return {**data, "person": {**person, "opsparing": list(person.get("opsparing") or []) + [aktiv]}}

        base = regn(data)
        rate = regn(med_ordning("ratepension", beloeb))
        # Prisen: faldet i nettoindkomsten i arbejdsårene, i dagens kroner (gennemsnit).
        arbejde = [(b, r) for b, r in zip(base["aar"], rate["aar"]) if b["alder"] < stop]
        pris = sum((b["netto"] - r["netto"]) * b["realfaktor"] for b, r in arbejde) / len(arbejde) if arbejde else beloeb
        visninger = {"ratepension": rate, "aldersopsparing": regn(med_ordning("aldersopsparing", pris)),
                     "ask": regn(med_indskud("ask", pris)), "bank": regn(med_indskud("bank", pris))}
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)

    def senere(v: dict) -> tuple[float, float]:
        """Mer-skat og tabte ydelser fra stopalderen i forhold til i dag, pr. måned i dagens kroner."""
        par = [(b, a) for b, a in zip(base["aar"], v["aar"]) if b["alder"] >= stop]
        if not par:
            return 0.0, 0.0

        def skat(a):
            return a["skat"] + a["skat_kapitalindkomst"] + a["skat_aktieindkomst"] + a["skat_aktiesparekonto"]

        def ydelser(a):
            return sum(k["brutto"] for k in a["kilder"] if k["type"] in YDELSER)

        n = len(par) * MAANEDER
        return (sum((skat(a) - skat(b)) * b["realfaktor"] for b, a in par) / n,
                sum((ydelser(b) - ydelser(a)) * b["realfaktor"] for b, a in par) / n)

    i_dag = maal(base)
    koder_i_dag = _koder(base)
    alternativer = []
    for noegle, titel in NAESTE_KRONE:
        v = visninger[noegle]
        skat_senere, modregning = senere(v)
        loft = NAESTE_KRONE_LOFT.get(noegle)
        alternativer.append({
            "noegle": noegle, "titel": titel, "maaned": round(maal(v)), "forskel": round(maal(v) - i_dag),
            "fradrag_nu_aar": round(beloeb - pris) if noegle == "ratepension" else 0,
            "skat_senere_maaned": round(skat_senere), "modregning_senere_maaned": round(modregning),
            "loft_naaet": bool(loft and loft in _koder(v) and loft not in koder_i_dag),
        })
    alternativer.sort(key=lambda a: -a["maaned"])
    rate_alt = next(a for a in alternativer if a["noegle"] == "ratepension")
    alders_alt = next(a for a in alternativer if a["noegle"] == "aldersopsparing")
    faelde = ({"fradrag_aar": rate_alt["fradrag_nu_aar"], "modregning_maaned": rate_alt["modregning_senere_maaned"],
               "forskel_maaned": alders_alt["maaned"] - rate_alt["maaned"]}
              if alders_alt["maaned"] > rate_alt["maaned"] and rate_alt["modregning_senere_maaned"] > 0 else None)
    return _ok({"beloeb": beloeb, "pris": round(pris), "i_dag": round(i_dag), "alternativer": alternativer,
                "faelde": faelde, "stop_alder": stop, "start_alder": fp, "afproevet": len(alternativer),
                "par": bool(base.get("husstand")), "kommer": "Afdrag på lån kommer med bolig og lån."})


# Usikkerhed (feature 018): afkast og inflation afprøves hver for sig og sammen omkring borgerens
# eget valg, som i legacy (`generer_scenarier`). Spændene er antagelser, ikke lov. Ingen sats
# sættes under 0 (som legacy).
AFKAST_SPAEND = 0.01
INFLATION_SPAEND = 0.005
SCENARIER = (  # nøgle, titel, retning for afkast, retning for inflation
    ("lavere_afkast", "Lavere afkast", -1, 0),
    ("hoejere_afkast", "Højere afkast", 1, 0),
    ("hoejere_inflation", "Højere inflation", 0, 1),
    ("lavere_inflation", "Lavere inflation", 0, -1),
    ("ugunstigt", "Lavere afkast og højere inflation", -1, 1),
    ("gunstigt", "Højere afkast og lavere inflation", 1, -1),
)
# Levetid (feature 019): planen rækker kortere eller længere. Fra 040 relativt til hver persons egen slutalder.
LEVETID_FORSKEL = (-5, 5)
# "Dårlige år først" (feature 023a): de to første år fra første udbetaling (stopalderen med løn) får
# det forventede afkast minus to standardafvigelser; "gode år først" plus. Standardafvigelsen er for
# en blandet portefølje med halvt globale aktier og halvt danske stats- og realkreditobligationer:
# Rådet for Afkastforventninger, 2. halvår 2026, år 1–10 (σ 16,2 % og 3,9 %, korrelation 0,0).
# Det er en antagelse, ikke lov, og en illustration af rækkefølgen, ikke en prognose.
STRESS_AKTIEANDEL = 0.5
STRESS_SIGMA_AKTIER = 0.162
STRESS_SIGMA_OBLIGATIONER = 0.039
STRESS_KORRELATION = 0.0
STRESS_STANDARDAFVIGELSER = 2
STRESS_AAR = 2


def stress_afvigelse() -> float:
    """Afvigelsen i afkastet efter PAL-skat i et dårligt eller godt år (brøk)."""
    from pensionskerne.register.opslag import Regelopslag

    a, sa, so = STRESS_AKTIEANDEL, STRESS_SIGMA_AKTIER, STRESS_SIGMA_OBLIGATIONER
    sigma = (a * a * sa * sa + (1 - a) ** 2 * so * so + 2 * a * (1 - a) * STRESS_KORRELATION * sa * so) ** 0.5
    return STRESS_STANDARDAFVIGELSER * sigma * (1 - Regelopslag(_satsaar(), _satsaar(), 0.0).v("pal.sats"))


def _egen_slut(antagelser: dict | None) -> int:
    """Personens planslutning (040): eget valg, ellers livrentens horisont (90 år)."""
    from pensionskerne import Antagelser

    return int((antagelser or {}).get("plan_slut_alder") or Antagelser().livsvarig_horisont_alder)


def _flyt_slut(slut: int, forskel: int) -> int:
    from pensionskerne.validering import PLAN_SLUT_MAKS, PLAN_SLUT_MIN

    return min(PLAN_SLUT_MAKS, max(PLAN_SLUT_MIN, slut + forskel))


def scenarier(guide_json: str) -> list[dict]:
    """De seks scenarier omkring borgerens antagelser (afkast og inflation som brøker) og to om levetiden:
    planen rækker 5 år kortere eller længere end borgerens egen slutalder (`forskel`, 040)."""
    from pensionskerne import Antagelser

    a = json.loads(guide_json).get("antagelser") or {}
    standard = Antagelser()
    afkast = float(a.get("afkast_efter_pal", standard.afkast_efter_pal))
    inflation = float(a.get("inflation", standard.inflation))
    slut = _egen_slut(a)
    levetid = [{"noegle": f"levetid_{_flyt_slut(slut, d)}",
                "titel": f"Planen rækker {abs(d)} år {'kortere' if d < 0 else 'længere'}",
                "afkast": afkast, "inflation": inflation, "plan_slut_alder": _flyt_slut(slut, d), "forskel": d}
               for d in LEVETID_FORSKEL]
    if a.get("beregningsgrundlag") == "branchestandard":
        # 035: branchestandarden har sit eget spænd (højt og lavt afkast); kun levetiden er et andet spørgsmål.
        return levetid
    return [{"noegle": noegle, "titel": titel,
             "afkast": round(max(0.0, afkast + ra * AFKAST_SPAEND), 6),
             "inflation": round(max(0.0, inflation + ri * INFLATION_SPAEND), 6), "plan_slut_alder": None}
            for noegle, titel, ra, ri in SCENARIER] + levetid
    # "Dårlige/Gode år først" (023a) er udgået i tabellen 2026-11-23 (produktejer): gode år kan ikke hæve de
    # første år (ingen lån, 010), så rækkerne så skæve ud. `scenarie(stress=...)` er bevaret.


def scenarie(guide_json: str, idag: str, afkast: float, inflation: float, plan_slut_alder: int | None = None,
             stress: int = 0) -> dict:
    """Hovedtallet med ændret afkast og inflation — præcis som `beregn` (feature 018). For et par
    også partnerens og jeres samlede. Med en planhorisont længere end den normale (019) også
    indkomsten i året efter den normale plans slutning (`efter_plan`, kr./md., dagens kroner).
    Med `stress` (−1 eller 1, feature 023a) får de første år fra hovedtallets startalder et dårligt
    eller godt afkast (`forloeb`: kalenderår → afkast)."""
    from pensionskerne import Antagelser

    data = json.loads(guide_json)
    dit = float((data.get("antagelser") or {}).get("afkast_efter_pal", Antagelser().afkast_efter_pal))
    egen_slut = _egen_slut(data.get("antagelser"))
    data["antagelser"] = {**(data.get("antagelser") or {}), "afkast_efter_pal": afkast, "inflation": inflation}
    p = (data.get("person") or {}).get("partner") or {}
    if p.get("profil") and p.get("antagelser") is None:
        p["antagelser"] = {}
    pa = p.get("antagelser") or {}
    partner_slut = _egen_slut(pa)
    if plan_slut_alder is not None:
        # 040: begge planer flyttes lige så mange år fra hver sin slutalder.
        data["antagelser"]["plan_slut_alder"] = plan_slut_alder
        if p.get("profil"):
            pa["plan_slut_alder"] = _flyt_slut(partner_slut, plan_slut_alder - egen_slut)
    # 037: har partneren sit eget afkast, flyttes det med samme forskel som dit.
    if pa.get("afkast_efter_pal") is not None:
        pa["afkast_efter_pal"] = round(max(0.0, float(pa["afkast_efter_pal"]) + afkast - dit), 6)
    forloeb = None
    if stress:
        r = beregn(json.dumps(data), idag, med_pris=False)
        if not r["ok"]:
            return r
        start = int(data["person"]["foedselsdato"][:4]) + r["data"]["hovedtal"]["fra_alder"]
        aar_afkast = afkast + stress * stress_afvigelse()
        forloeb = {str(start + i): aar_afkast for i in range(STRESS_AAR)}
        data["antagelser"]["afkast_forloeb"] = forloeb
    r = beregn(json.dumps(data), idag, med_pris=False)
    if not r["ok"]:
        return r
    v = r["data"]
    h = v.get("husstand")
    svar = {"dig": v["hovedtal"]["maaned"],
            "partner": h["partner"]["hovedtal"]["maaned"] if h else None,
            "samlet": h["samlet"]["maaned"] if h else None}
    if plan_slut_alder is not None and plan_slut_alder > egen_slut:
        # Året efter hver persons egen planslutning (040; før: efter 90 år).
        def efter(visning, slut):
            raekke = next((a for a in visning["aar"] if a["alder"] == slut + 1), None)
            return round(raekke["netto_real"] / 12, -2) if raekke else None
        svar["efter_plan"] = {"dig": efter(v, egen_slut),
                              "partner": efter(h["partner"], partner_slut) if h else None}
    if forloeb:
        svar["forloeb"] = {aar: round(x, 6) for aar, x in forloeb.items()}
    return _ok(svar)


# ── Scenarier (feature 043) ──────────────────────────────────────────────────────────────────────

UDFALD = ("forventet", "lav")


def _lavere_afkast(data: dict) -> dict:
    """Svarene med afkastet 1 procentpoint lavere (018), også partnerens eget afkast (037). Aldrig under 0."""
    lav = json.loads(json.dumps(data))
    a = lav.setdefault("antagelser", {})
    a["afkast_efter_pal"] = round(max(0.0, float(a.get("afkast_efter_pal", _standard_afkast())) - AFKAST_SPAEND), 6)
    pa = ((lav.get("person") or {}).get("partner") or {}).get("antagelser") or {}
    if pa.get("afkast_efter_pal") is not None:
        pa["afkast_efter_pal"] = round(max(0.0, float(pa["afkast_efter_pal"]) - AFKAST_SPAEND), 6)
    return lav


def _standard_afkast() -> float:
    from pensionskerne import Antagelser

    return Antagelser().afkast_efter_pal


def scenarie_tal(guide_json: str, idag: str, udfald: str = "forventet") -> dict:
    """Nøgletallene for et scenarie (043), med lavt afkast: branchestandardens lave forløb (035) eller en
    beregning med afkastet 1 procentpoint lavere (egne antagelser, 018). `udfald="lav"` med branchestandarden
    gør det lave forløb til scenariet. Kaldes én gang pr. gemt scenarie; browseren cacher svaret (FR-003)."""
    if udfald not in UDFALD:
        return _fejl("ugyldigt_input", "Ukendt udfald", "udfald")
    try:
        data, dato = _data(guide_json, idag)
        res_a, res_b, _, _, _ = _resultater(data, dato)
        grundlag = res_a.antagelser.beregningsgrundlag
        if res_a.prognose:
            if udfald == "lav":
                res_a = res_a.prognose["lav"]
                res_b = res_b.prognose["lav"] if res_b is not None and res_b.prognose else res_b
            tal = _noegletal(res_a, res_b)
        else:
            lav_a, lav_b, *_ = _resultater(_lavere_afkast(data), dato)
            tal = _noegletal(res_a, res_b, lav_a, lav_b)
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)
    return _ok({**tal, "grundlag": grundlag, "udfald": udfald if grundlag == "branchestandard" else "forventet"})


def sammenlign(a_json: str, b_json: str) -> dict:
    """Kernens forskel b − a mellem to cachede nøgletal (043 FR-002). Ingen ny beregning."""
    from dataclasses import asdict

    from pensionskerne.sammenligning import Noegletal, sammenlign as kerne_sammenlign

    f = asdict(kerne_sammenlign(_tal_fra_json(a_json, Noegletal), _tal_fra_json(b_json, Noegletal)))
    f["pr_aar"] = {str(k): v for k, v in f["pr_aar"].items()}
    return _ok(f)


def daekning(tal_json: str, behov_maaned: float) -> dict:
    """Kan du leve af det lave beløb? (043 US4): kernens dækning af borgerens behov pr. måned."""
    from dataclasses import asdict

    from pensionskerne.sammenligning import Noegletal, daekning as kerne_daekning

    return _ok(asdict(kerne_daekning(_tal_fra_json(tal_json, Noegletal), float(behov_maaned))))


@dataclass(frozen=True)
class HvadHvis:
    """En "Hvad hvis …"-knap (043 FR-005): data i indgangslaget, så nye kan tilføjes uden at ændre kernen.
    `betingelse(data, profil)` afgør, om knappen vises. `aendring(data, profil, idag)` giver (svar, udfald, navn).
    `som` er "plan" (ændringen bliver den nuværende plan) eller "scenarie" (gemmes ved siden af)."""
    id: str
    tekst: str
    betingelse: Callable
    aendring: Callable
    som: str = "plan"


def _med(data: dict, sti: tuple[str, ...], vaerdi) -> dict:
    ny = json.loads(json.dumps(data))
    d = ny
    for k in sti[:-1]:
        d = d.setdefault(k, {})
    d[sti[-1]] = vaerdi
    return ny


def _har_loen(data: dict, profil) -> bool:
    return profil.loen is not None and profil.loen.aarlig > 0


def _stop(forskel: int):
    def aendring(data, profil, dato):
        from pensionskerne.model import stopalder
        from pensionskerne.register.opslag import Regelopslag
        from pensionskerne.regler.folkepension import folkepensionsalder

        fp = folkepensionsalder(profil.foedselsdato, Regelopslag(_satsaar(), dato.year, 0.0))
        ny = stopalder(profil, fp) + forskel
        if ny < dato.year - profil.foedselsdato.year:
            raise UgyldigtInput("loen.stop_alder", "Du kan ikke stoppe tidligere end i år")
        return _med(data, ("person", "loen", "stop_alder"), ny), "forventet", f"Stop ved {ny}"
    return aendring


def _udskyd(data, profil, dato):
    aar = int((data.get("antagelser") or {}).get("folkepension_opsaettelse_aar") or 0) + 1
    return (_med(data, ("antagelser", "folkepension_opsaettelse_aar"), aar), "forventet",
            f"Folkepension udskudt {aar} år")


def _lavt(data, profil, dato):
    if (data.get("antagelser") or {}).get("beregningsgrundlag") == "branchestandard":
        return data, "lav", "Lavt afkast"
    return _lavere_afkast(data), "forventet", "Lavt afkast"


HVAD_HVIS = (
    HvadHvis("stop_senere", "Stop 1 år senere", _har_loen, _stop(1)),
    HvadHvis("stop_tidligere", "Stop 1 år tidligere", _har_loen, _stop(-1)),
    HvadHvis("udskyd_folkepension", "Udskyd folkepension 1 år", lambda d, p: True, _udskyd),
    HvadHvis("lavt_afkast", "Lavt afkast", lambda d, p: True, _lavt, som="scenarie"),
)


def hvad_hvis(guide_json: str, idag: str) -> dict:
    """De "Hvad hvis …"-knapper, der gælder borgeren (043 US2), hver med de ændrede svar. En ændring, som kernens
    validering afviser, giver en deaktiveret knap med forklaringen. Én ændring ad gangen (Clarifications)."""
    from pensionskerne.validering import valider

    try:
        data, dato = _data(guide_json, idag)
        profil, _ = til_kerne(data)
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)
    knapper = []
    for k in HVAD_HVIS:
        if not k.betingelse(data, profil):
            continue
        udfald, navn = "forventet", k.tekst
        try:
            svar, udfald, navn = k.aendring(data, profil, dato)
            p, a = til_kerne(svar)
            valider(p, a, _satsaar(), dato)
            if svar == data and udfald == "forventet":
                raise UgyldigtInput("antagelser.afkast_efter_pal", "Afkastet er allerede 0 %")
        except UgyldigtInput as e:
            knapper.append({"id": k.id, "tekst": k.tekst, "som": k.som, "mulig": False, "hvorfor": e.besked,
                            "svar": None, "udfald": udfald, "navn": navn})
            continue
        knapper.append({"id": k.id, "tekst": k.tekst, "som": k.som, "mulig": True, "hvorfor": None,
                        "svar": svar, "udfald": udfald, "navn": navn})
    return _ok(knapper)


def _pct(x) -> str:
    return f"{float(x) * 100:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " %"


AENDRINGER = (  # sti i svarene, tekst, formatering
    (("person", "loen", "stop_alder"), "Stopalder", lambda x: f"{x} år"),
    (("antagelser", "beregningsgrundlag"), "Forventninger",
     lambda x: "som pensionsselskaberne" if x == "branchestandard" else "dine egne"),
    (("antagelser", "afkast_efter_pal"), "Afkast efter PAL-skat", _pct),
    (("antagelser", "inflation"), "Inflation", _pct),
    (("antagelser", "folkepension_opsaettelse_aar"), "Udskudt folkepension", lambda x: f"{x or 0} år"),
    (("antagelser", "plan_slut_alder"), "Planen rækker til", lambda x: f"{x} år"),
    (("antagelser", "rest_ved_plan_slut"), "Tilbage til sidst", lambda x: f"{round(float(x or 0)):,} kr.".replace(",", ".")),
)
AENDRINGER_OMRAADER = (  # felt i svarene, tekst, når det er ændret
    ("ordninger", "Dine ordninger (fx hvornår de udbetales)"),
    ("boliger", "Dine boliger"),
    ("opsparing", "Din opsparing uden for pension"),
)


def aendringer(a_json: str, b_json: str) -> dict:
    """Hvad der er ændret fra scenarie a til b (043, edge case "mange ændringer"): tekster til en fold-ud."""
    a, b = json.loads(a_json), json.loads(b_json)

    def hent(d, sti):
        for k in sti:
            d = (d or {}).get(k) if isinstance(d, dict) else None
        return d

    tekster = []
    for sti, titel, fmt in AENDRINGER:
        x, y = hent(a, sti), hent(b, sti)
        if x != y:
            tekster.append(f"{titel}: {fmt(x) if x is not None else 'ikke valgt'} → {fmt(y) if y is not None else 'ikke valgt'}")
    if (hent(a, ("antagelser", "forbrugsprofil")) or None) != (hent(b, ("antagelser", "forbrugsprofil")) or None):
        tekster.append("Fordelingen over tid")
    for felt, titel in AENDRINGER_OMRAADER:
        if (a.get(felt) or None) != (b.get(felt) or None):
            tekster.append(titel)
    if (hent(a, ("person", "partner")) or None) != (hent(b, ("person", "partner")) or None):
        tekster.append("Din partner")
    return _ok(tekster)


# 014b T112: scenariet for variabelt forrentede lån (produktejer 2026-12-01). Et scenarie, ikke en sats.
RENTESTIGNING = 0.02


def rentestress(guide_json: str, idag: str) -> dict:
    """Boligudgiften, hvis renten på variabelt forrentede lån stiger 2 procentpoint fra næste år (014b T112).
    Pr. person: "Heraf til bolig" og "Tilbage efter boligudgifter" i hovedtallets første år, før og efter
    (kr./md., dagens kroner). Hovedtallet er uændret i den almindelige beregning. Uden variabel rente: `None`."""
    data = json.loads(guide_json)
    if not any(l.get("type") == "variabel" for b in data.get("boliger") or [] for l in b.get("laan") or []):
        return _ok(None)

    def boligtal(v: dict) -> dict | None:
        return v["hovedtal"].get("bolig")

    def tal(d: dict) -> dict | None:
        r = beregn(json.dumps(d), idag, med_pris=False)
        if not r["ok"]:
            return r
        h = r["data"].get("husstand")
        return {"dig": boligtal(r["data"]), "partner": boligtal(h["partner"]) if h else None}

    foer = tal(data)
    data["antagelser"] = {**(data.get("antagelser") or {}), "rentestigning_variabel": RENTESTIGNING}
    p = (data.get("person") or {}).get("partner") or {}
    if p.get("profil"):
        p["antagelser"] = {**(p.get("antagelser") or {}), "rentestigning_variabel": RENTESTIGNING}
    efter = tal(data)
    for x in (foer, efter):
        if "ok" in x:
            return x
    svar = {"stigning": RENTESTIGNING}
    for hvem in ("dig", "partner"):
        svar[hvem] = None if foer[hvem] is None else {"foer": foer[hvem], "efter": efter[hvem]}
    return _ok(svar)


def ung(svar_json: str, idag: str) -> dict:
    """Ung, rente-på-rente (feature U08). Input: fødselsår og -måned ("ÅÅÅÅ-MM"), beløb pr. måned, horisont,
    scenarie for folkepensionsalderen og evt. bankrente i %. Alle beløb i dagens kroner, afrundet til hele kroner."""
    from pensionskerne.opsparing import Horisont, NIVEAUER, u as ung_post, ung as kerne_ung

    try:
        data = json.loads(svar_json)
        dato = date.fromisoformat(idag)
        try:
            aar, maaned = (int(x) for x in str(data.get("foedt") or "").split("-"))
            foedt = date(aar, maaned, 1)
        except ValueError:
            raise UgyldigtInput("foedt", "Skriv år og måned, du er født")
        try:
            beloeb = float(data.get("maaned_beloeb") or 0)
            bank = data.get("bankrente_pct")
            bankrente = None if bank in (None, "") else float(bank) / 100
        except (TypeError, ValueError):
            raise UgyldigtInput("maaned_beloeb", "Skriv et beløb i kroner")
        try:
            startsaldo = float(str(data.get("startsaldo") or 0).replace(".", "").replace(" ", ""))
        except ValueError:
            raise UgyldigtInput("startsaldo", "Skriv et beløb i kroner")
        h = data.get("horisont") or {}
        horisont = Horisont(str(h.get("type") or "pension"), None if h.get("vaerdi") in (None, "") else float(h["vaerdi"]))
        scenarie = "anbefaling" if data.get("scenarie") == "anbefaling" else "gaeldende"
        r = kerne_ung(foedt, dato, beloeb, horisont, _satsaar(), scenarie, bankrente, startsaldo)
        if r.henvis:
            return _ok({"henvis": True, "forloeb": None})
        anden = None
        if horisont.type in ("pension", "tidligste"):
            a = kerne_ung(foedt, dato, beloeb, horisont, _satsaar(), "anbefaling" if scenarie == "gaeldende" else "gaeldende",
                          bankrente, startsaldo)
            anden = {"slutalder": a.slutalder, "forskel": round(r.forloeb["forventet"][-1].saldo - a.forloeb["forventet"][-1].saldo)}
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)
    alder0 = r.alder_maaneder / 12
    forloeb = {n: {"alder": [round(alder0 + p.maaned / 12, 2) for p in r.forloeb[n]],
                   "indbetalt": [round(p.indbetalt) for p in r.forloeb[n]],
                   "afkast": [round(p.saldo) - round(p.indbetalt) for p in r.forloeb[n]],
                   "samlet": [round(p.saldo) for p in r.forloeb[n]]} for n in NIVEAUER}
    saet = register.post(_satsaar(), "raadet.saet")
    fp_kilde = register.ung_poster()["fp.folkepensionsalder.forventet" if scenarie == "gaeldende"
                                     else "fp.folkepensionsalder.anbefaling"].kilde
    rund = lambda x: None if x is None else round(x)  # noqa: E731
    s = r.sammenligninger
    k = r.aktivklasser
    param = ung_post("ung.sammenligning")
    return _ok({
        "henvis": False,
        "horisont": {"folkepensionsalder": r.folkepensionsalder, "status": r.status, "scenarie": scenarie,
                     "anden_folkepensionsalder": r.anden_folkepensionsalder, "tidligste_udbetaling": r.tidligste_udbetaling,
                     "slutalder": round(r.slutalder, 2), "maaneder": r.maaneder, "alder": round(alder0, 2),
                     "kilde": fp_kilde if r.status == "forventet" else register.post(_satsaar(), "fp.folkepensionsalder").kilde},
        "afkast": {"pr_aar": {n: round(r.afkast_pr_aar[n], 4) for n in NIVEAUER}, "kilde": saet.kilde,
                   "dato": saet.vaerdi["udgivet"]},
        "forloeb": forloeb,
        "sammenligninger": {"afkast": rund(s["afkast"]), "udskydelse": rund(s["udskydelse"]),
                            "foerste_10": rund(s["foerste_10"]), "en_krone": round(s["en_krone"], 2),
                            "omkostning": rund(s["omkostning"]), "udskydelse_aar": param["udskydelse_aar"],
                            "omkostning_sats": param["omkostning"], "beloeb": beloeb},
        "kommission": anden,
        "aktivklasser": {"horisonter": k.horisonter, "bankrente": ung_post("ung.bankrente") if bankrente is None else bankrente,
                         "klasser": [{"id": n, "saldo": [round(x) for x in v["saldo"]],
                                      "daarligt_aar": [round(x) for x in v["daarligt_aar"]],
                                      "real_aar_1": round(v["real_aar_1"], 4), "sigma": round(v["sigma"], 4)}
                                     for n, v in k.klasser.items()]},
        "flag": list(r.flag),
        "forenklinger": [{"titel": x.titel, "beskrivelse": x.beskrivelse, "betydning": x.betydning}
                         for x in register.forenklinger() if f"forenkling:{x.id}" in r.flag],
    })


def fagkatalog() -> dict:
    """Ungs fagkatalog (feature U01): id, navn og søgeord, i katalogets rækkefølge."""
    from pensionskerne.fremtid import fagkatalog as katalog

    return _ok({"fag": katalog()})


def din_fremtid(svar_json: str, idag: str) -> dict:
    """Ung, din fremtid på 2 minutter (feature U01). Input: fødselsår og -måned ("ÅÅÅÅ-MM"), fag, evt. startløn og
    løn ved 40 år (kr. om måneden uden pension), om der er pension fra arbejdsgiveren og evt. procenten, om man
    arbejder allerede, scenarie for folkepensionsalderen og evt. den ekstra opsparing pr. måned (`ekstra_maaned`)
    og det, der allerede er sparet op (`startsaldo`). Alle beløb pr. måned i dagens kroner, afrundet."""
    from pensionskerne.fremtid import din_fremtid as kerne
    from pensionskerne.opsparing import NIVEAUER

    def beloeb(navn: str, felt: str | None = None) -> float | None:
        v = data.get(navn)
        if v in (None, ""):
            return None
        try:
            return float(str(v).replace(".", "").replace(" ", ""))
        except ValueError:
            raise UgyldigtInput(felt or navn, "Skriv et beløb i kroner")

    try:
        data = json.loads(svar_json)
        dato = date.fromisoformat(idag)
        try:
            aar, maaned = (int(x) for x in str(data.get("foedt") or "").split("-"))
            foedt = date(aar, maaned, 1)
        except ValueError:
            raise UgyldigtInput("foedt", "Vælg år og måned, du er født")
        if not data.get("fag"):
            raise UgyldigtInput("fag", "Vælg dit fag, eller det der ligner mest")
        if data.get("har_pension") is False:
            andel = 0.0
        elif data.get("pension_pct") in (None, ""):
            andel = None
        else:
            try:
                andel = float(str(data["pension_pct"]).replace(",", ".")) / 100
            except ValueError:
                raise UgyldigtInput("pensionsandel", "Skriv en procent")
        scenarie = "anbefaling" if data.get("scenarie") == "anbefaling" else "gaeldende"
        r = kerne(foedt, dato, str(data["fag"]), _satsaar(), startloen=beloeb("startloen"), loen_40=beloeb("loen_40"),
                  pensionsandel=andel, arbejder_allerede=bool(data.get("arbejder_allerede")), scenarie=scenarie,
                  ekstra_maaned=beloeb("ekstra_maaned", "maaned_beloeb"), startsaldo=beloeb("startsaldo") or 0.0)
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)
    if r.henvis:
        return _ok({"henvis": True})
    loen = register.ung_loen()
    f = r.fag
    fp_kilde = (register.ung_poster()["fp.folkepensionsalder.forventet" if scenarie == "gaeldende"
                                      else "fp.folkepensionsalder.anbefaling"].kilde
                if r.status == "forventet" else register.post(_satsaar(), "fp.folkepensionsalder").kilde)
    saet = register.post(_satsaar(), "raadet.saet")
    return _ok({
        "henvis": False,
        "fag": {"id": f.id, "navn": f.navn, "fra_uddannelse": f.fra_uddannelse, "aar": loen["aar"],
                "kilde": loen[f"kilde_{f.kilde}"]},
        "horisont": {"folkepensionsalder": r.folkepensionsalder, "status": r.status, "scenarie": scenarie,
                     "tidligste_udbetaling": r.tidligste_udbetaling, "udbetaling_alder": r.udbetaling_alder,
                     "alder": round(r.alder, 2), "kilde": fp_kilde},
        "loen": {"start_job": round(r.start_job, 2), "startloen": round(r.startloen), "loen_40": round(r.loen_40),
                 "pensionsandel": round(r.pensionsandel, 4), "egne": list(r.egne),
                 "vaekst": register.ung_poster()["ung.real_loenvaekst"].vaerdi,
                 "kurve": {"alder": [round(a) for a, _ in r.loen], "maaned": [round(l / 12) for _, l in r.loen]}},
        "pension": {n: {"netto": round(p.netto), "folkepension": round(p.folkepension), "atp": round(p.atp),
                        "arbejdsmarkedspension": round(p.arbejdsmarkedspension),
                        "modregning": round(r.modregning[n]), "depot": round(r.depot[n])}
                    for n, p in r.pension.items()},
        "uden_pension": round(r.uden_pension.netto),
        "depot": {n: {"alder": [round(a) for a, _ in r.forloeb[n]], "depot": [round(d) for _, d in r.forloeb[n]]}
                  for n in NIVEAUER},
        "en_ting": {"ekstra": round(r.en_ting["ekstra"]), "startsaldo": round(r.en_ting["startsaldo"]), "mere": round(r.en_ting["mere"]),
                    "mere_niveau": {n: round(v) for n, v in r.en_ting["mere_niveau"].items()}},
        "afkast": {"kilde": saet.kilde, "dato": saet.vaerdi["udgivet"]},
        "forenklinger": [{"titel": x.titel, "beskrivelse": x.beskrivelse, "betydning": x.betydning}
                         for x in register.forenklinger() if f"forenkling:{x.id}" in r.flag],
        "flag": list(r.flag),
    })


def efterladt(guide_json: str, idag: str, hvem: str = "partner", alder: int | None = None) -> dict:
    """"Hvis din partner dør" og "Hvis du dør" (feature 022). `hvem` er den, der dør; `alder` dennes alder ved
    dødsfaldet (None = forventet levealder fra registret). Tallene er kernens; her kun dagens kroner pr. måned."""
    from pensionskerne.efterladte import efterladt as kerne_efterladt, forventet_levealder
    from pensionskerne.husstand import Husstand

    from .visning import _advarsel

    try:
        data, dato = _data(guide_json, idag)
        hus = _husstand(data, dato)
        if hus is None:
            raise UgyldigtInput("person.partner", "Udfyld din partners pensioner, så vi kan regne på det")
        profil_a, antagelser_a, profil_b, antagelser_b, h = hus
        if hvem == "partner":
            efterlevende, ant_e, afdoede, ant_d, husstand = profil_a, antagelser_a, profil_b, antagelser_b, h
        elif hvem == "dig":
            efterlevende, ant_e, afdoede, ant_d = profil_b, antagelser_b, profil_a, antagelser_a
            husstand = Husstand(h.b, h.a, h.iterationer, h.konvergeret)
        else:
            raise UgyldigtInput("efterladt.hvem", "Vælg dig eller din partner")
        standard = forventet_levealder(afdoede.foedselsdato, dato, _satsaar())
        alder = standard if alder is None else int(alder)
        doedsaar = afdoede.foedselsdato.year + alder
        try:
            r = kerne_efterladt(efterlevende, ant_e, afdoede, ant_d, doedsaar, _satsaar(), dato, husstand=husstand)
        except UgyldigtInput as e:
            if e.felt == "doedsaar":
                raise UgyldigtInput("efterladt.alder", e.besked) from None
            raise
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)

    raekke = next(a for a in r.efter.aar if a.kalenderaar >= doedsaar)
    rf = raekke.realfaktor if raekke.kalenderaar == doedsaar else         raekke.realfaktor * (1 + ant_e.inflation) ** (raekke.kalenderaar - doedsaar)

    def i_alt(type_: str) -> float:
        return round(sum(k.brutto * a.realfaktor for a in r.efter.aar for k in a.kilder if k.type == type_), -2)

    koder = {a.kode for a in r.advarsler}
    aendringer = [{"kode": "enlig", "beloeb": None}]
    for kode, beloeb in (("efterlevelsespension", round(r.efterlevelsespension * rf, -2)),
                         ("rater", i_alt("efterladt_rate")), ("livrente", i_alt("efterladt_livrente")),
                         ("arv", round(r.arv * rf, -2)), ("boafgift", round(r.boafgift * rf, -2))):
        if beloeb:
            aendringer.append({"kode": kode, "beloeb": beloeb})
    if "EFTERLADT_LIVRENTE_OPHOERER" in koder:
        aendringer.append({"kode": "livrente_ophoerer", "beloeb": None})
    return _ok({
        "hvem": hvem, "alder": alder, "standard_alder": standard, "doedsaar": doedsaar,
        "foer": r.foer_maaned, "efter": r.efter_maaned, "foer_husstand": r.foer_maaned_husstand,
        "boligudgift": round(r.boligudgift * rf / MAANEDER, -2),
        "aendringer": aendringer, "advarsler": [_advarsel(a) for a in r.advarsler],
    })


def boligstrategier(guide_json: str, idag: str) -> dict:
    """Lånestrategier for helårsboligen (feature 014i) med din nuværende plan. Pr. strategi: målet (kr./md., dagens
    kroner, afrundet som hovedtallet), forskellen til "behold", største ydelse (kr./md.), friværdi og restgæld ved
    85 år, robusthed og ændringen i guidens form (`aendring`), som "Anvend" lægger ind. Uden helårsbolig med
    realkreditlån er listen tom."""
    from pensionskerne.boligstrategi import sammenlign
    from pensionskerne.husstand import partner_fra

    try:
        data, dato = _data(guide_json, idag)
        hus = _husstand(data, dato)
        if hus is None:
            profil, antagelser = til_kerne(data)
        else:
            profil_a, antagelser_a, profil_b, antagelser_b, h = hus
            profil, antagelser = replace(profil_a, partner=partner_fra(h.b, profil_b, antagelser_b)), antagelser_a
        r = sammenlign(profil, antagelser, _satsaar(), dato)
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)
    if r.bolig_id is None:
        return _ok({"bolig_id": None, "strategier": [], "bedste": None, "evalueret": 0})
    foer = next(b for b in profil.boliger if b.id == r.bolig_id)
    strategier = []
    for s in r.strategier:
        d = {"id": s.id, "navn": s.navn, "mulig": s.mulig, "aarsag": s.aarsag, "kandidater": s.kandidater}
        if s.mulig:
            d |= {
                "maaned": int(round(s.maaned, -2)), "forskel": s.forskel,
                "stoerste_ydelse_maaned": int(round(s.stoerste_ydelse / 12, -2)),
                "frivaerdi_85": None if s.frivaerdi_85 is None else int(round(s.frivaerdi_85, -3)),
                "restgaeld_85": None if s.restgaeld_85 is None else int(round(s.restgaeld_85, -3)),
                "robust": s.robust, "ikke_robust_aar": s.ikke_robust_aar,
                "aendring": _strategiaendring(foer, next(b for b in s.profil.boliger if b.id == r.bolig_id),
                                              profil.opsparing, s.profil.opsparing),
                "laanbarhed": _laanbarhed(s.laanbarhed),
            }
        strategier.append(d)
    return _ok({"bolig_id": r.bolig_id, "strategier": strategier, "bedste": r.bedste, "evalueret": r.evalueret})


def _laanbarhed(l) -> dict | None:
    """Lånbarhedsindikatoren i guidens form (014i FR-012): gældsfaktoren med én decimal, rådighedsbeløbet pr. måned i
    dagens kroner afrundet til 100 kr. Vejledende."""
    if l is None:
        return None
    d = {"aar": l.aar, "status": l.status}
    if l.gaeldsfaktor is not None:
        d |= {"gaeldsfaktor": None if l.gaeldsfaktor == float("inf") else round(l.gaeldsfaktor, 1),
              "graense": l.graense, "raadighed_maaned": int(round(l.raadighed_real / 12, -2)),
              "stressrente_pct": round(l.stressrente * 100, 2), "pensionist": l.pensionist}
    return d


BOLIGFELTER_STRATEGI = ("pensionistlaan", "indefrysning_stop_aar", "indefrosset_gaeld", "indefrosset_gaeld_gammel",
                        "pensionistlaan_gaeld")


def _strategiaendring(foer, efter, opsparing_foer, opsparing_efter) -> dict:
    """En strategis ændring i guidens form (014i): felter pr. eksisterende lån, nye og fjernede lån og nye saldi."""
    gamle = {l.id: l for l in foer.laan}
    felter = {"restgaeld": "restgaeld", "omlaegning_aar": "omlaegning_aar",
              "omlaegning_loebetid_aar": "omlaegning_loebetid_aar", "omlaegning_afdragsfri_aar": "omlaegning_afdragsfri_aar"}
    laan, nye = {}, []
    for l in efter.laan:
        if l.id in gamle:
            ae = {g: getattr(l, k) for k, g in felter.items() if getattr(l, k) != getattr(gamle[l.id], k)}
            if ae:
                laan[l.id] = ae
        else:
            nye.append({"id": l.id, "type": l.type, "rente_pct": round(l.rente * 100, 4),
                        "bidrag_pct": round(l.bidragssats * 100, 4), "optaget_aar": l.optaget_aar,
                        "restgaeld": l.restgaeld, "restloebetid_aar": l.restloebetid_aar,
                        "afdragsfri_til_aar": l.afdragsfri_til_aar,
                        "udbetaling_aar": l.udbetaling_aar, "udbetaling_antal_aar": l.udbetaling_antal_aar,
                        "provenu_i_plan": l.provenu_i_plan})
    fjern = [i for i in gamle if i not in {l.id for l in efter.laan}]
    saldo = {a.id: a.saldo for a in opsparing_efter}
    opsparing = {a.id: saldo[a.id] for a in opsparing_foer if saldo.get(a.id) != a.saldo}
    bolig = {f: getattr(efter, f) for f in BOLIGFELTER_STRATEGI if getattr(efter, f) != getattr(foer, f)}
    return {"laan": laan, "nye_laan": nye, "fjern_laan": fjern, "opsparing": opsparing, "bolig": bolig}


def optimer(guide_json: str, idag: str, fremdrift=None, hvem: str = "dig") -> dict:
    """Find bedste plan (feature 007). Beløb er det faste beløb hele perioden (kr./md., dagens
    kroner), afrundet som hovedtallet. `plan` er forslaget — eller den nuværende plan, hvis
    intet er bedre. For et par optimeres én person ad gangen (`hvem`), mens den andens plan
    holdes fast og indgår som partner (feature 012)."""
    from pensionskerne.husstand import partner_fra
    from pensionskerne.optimering import optimer as kerne_optimer

    try:
        data, dato = _data(guide_json, idag)
        hus = _husstand(data, dato)
        if hus is None:
            profil, antagelser = til_kerne(data)
        else:
            profil_a, antagelser_a, profil_b, antagelser_b, h = hus
            if hvem == "partner":
                profil, antagelser = replace(profil_b, partner=partner_fra(h.a, profil_a, antagelser_a)), antagelser_b
            else:
                profil, antagelser = replace(profil_a, partner=partner_fra(h.b, profil_b, antagelser_b)), antagelser_a
        r = kerne_optimer(profil, antagelser, _satsaar(), dato, fremdrift=fremdrift)
    except UgyldigtInput as e:
        return _fejl("ugyldigt_input", e.besked, e.felt)
    foer = int(round(r.udgangspunkt_maaned, -2))
    efter = int(round(r.bedste_maaned, -2)) if r.bedste else foer
    forbedret = efter > foer  # en forbedring, der forsvinder i afrundingen, er ingen forbedring for borgeren
    plan = r.bedste if forbedret else r.udgangspunkt
    aendringer = []
    if forbedret:
        for oid, til in plan.starter.items():
            if oid not in r.udgangspunkt.starter:
                continue  # et forløb i en foreslået opdeling (042 US3): står under "opdeling" nedenfor
            if til != r.udgangspunkt.starter[oid]:
                aendringer.append({"id": oid, "felt": "start", "fra": r.udgangspunkt.starter[oid], "til": til})
            if oid in plan.varighed and plan.varighed[oid] != r.udgangspunkt.varighed[oid]:
                aendringer.append({"id": oid, "felt": "varighed", "fra": r.udgangspunkt.varighed[oid], "til": plan.varighed[oid]})
        for oid, til in plan.form.items():
            fra = r.udgangspunkt.form.get(oid)
            if til != fra:
                aendringer.append({"id": oid, "felt": "form", "fra": {"form": fra[0], "aar": fra[1]},
                                   "til": {"form": til[0], "aar": til[1]}})
        for kid in plan.opdeling:
            aendringer.append({"id": kid, "felt": "opdeling", "fra": None, "til": _ny_opdeling(plan, kid)})
        if plan.opsaettelse != r.udgangspunkt.opsaettelse:
            aendringer.append({"id": "folkepension", "felt": "opsaettelse", "fra": r.udgangspunkt.opsaettelse, "til": plan.opsaettelse})
    ordninger = {oid: {"udbetaling_start_alder": start} for oid, start in plan.starter.items()}
    for oid, aar in plan.varighed.items():
        ordninger.setdefault(oid, {})["udbetaling_aar"] = aar
    for oid, (form, aar) in plan.form.items():
        ordninger.setdefault(oid, {}).update({"udbetalingsform": form, "udbetaling_aar": aar})
    for kid in plan.opdeling:  # 042 US3: en foreslået opdeling i guidens form
        for oid in [x for x in ordninger if x.startswith(f"{kid}#")]:
            del ordninger[oid]
        ordninger[kid] = {"opdeling": _ny_opdeling(plan, kid)}
    _forloeb_tilbage(ordninger, data, hvem)
    return _ok({
        "forbedret": forbedret, "foer": foer, "efter": efter if forbedret else foer,
        "aendringer": aendringer,
        "plan": {"ordninger": ordninger, "folkepension_opsaettelse_aar": plan.opsaettelse},
        "evalueret": r.evalueret, "mulige": r.mulige, "udtoemmende": r.udtoemmende,
    })


def _ny_opdeling(plan, kid: str) -> list[dict]:
    """En foreslået opdeling (042 US3) som guidens `opdeling`: andel i % og forløbenes start og varighed."""
    return [{"andel_pct": round(andel * 100, 4), "udbetaling_start_alder": plan.starter[f"{kid}#{i}"],
             "udbetaling_aar": plan.varighed[f"{kid}#{i}"]} for i, andel in enumerate(plan.opdeling[kid], start=1)]


def _forloeb_tilbage(ordninger: dict, data: dict, hvem: str) -> None:
    """Forslaget for forløbene i en opdelt ratepension (`<id>#n`, 042a) i guidens form: hele `opdeling` med
    andelene uændret og start og varighed fra forslaget."""
    kilde = data.get("ordninger") or []
    if hvem == "partner":
        kilde = ((data.get("person") or {}).get("partner") or {}).get("profil", {}).get("ordninger") or []
    guide = {o.get("id"): o for o in kilde}
    for oid in [x for x in ordninger if "#" in x]:
        felter = ordninger.pop(oid)
        kid, nr = oid.split("#")
        dele = ordninger.setdefault(kid, {}).setdefault(
            "opdeling", [dict(d) for d in guide.get(kid, {}).get("opdeling") or []])
        dele[int(nr) - 1].update(felter)


def forsikringer(guide_json: str, forsikringer_json: str, idag: str, hvem: str = "dig") -> dict:
    """Forsikringerne fra rapporten som kort med beløb efter skat (feature 034). Skatten regnes med
    personens kommune og kirkeskat; for partneren dennes (012)."""
    from .forsikringer import forsikringskort

    try:
        data, dato = _data(guide_json, idag)
        daekninger = json.loads(forsikringer_json)
        if hvem == "partner" and (hus := til_husstand(data)) is not None:
            profil = hus[2]
        else:
            profil, _ = til_kerne(data)
    except (UgyldigtInput, ValueError) as e:
        return _fejl("ugyldigt_input", getattr(e, "besked", "Forsikringerne kunne ikke læses"), getattr(e, "felt", None))
    return _ok({"kort": forsikringskort(daekninger, profil.kommune, profil.folkekirkemedlem, _satsaar(), dato)})


def pdf(data: bytes) -> dict:
    """Aflæser en PensionsInfo-rapport lokalt til guidedata."""
    global AFLAESER
    from .pdfimport.tekst import PdfFejl, foedselsdato_fra_rapport, udtraek_forside

    if len(data) > MAKS_PDF_BYTES:
        return _fejl("for_stor", f"Filen er for stor. Den må højst fylde {MAKS_PDF_BYTES // 1024 // 1024} MB.")
    try:
        forside = udtraek_forside(data)
    except PdfFejl as e:
        return _fejl(e.kode, e.besked)
    try:
        AFLAESER = AFLAESER or vaelg_aflaeser()
        aflaesning = AFLAESER.aflaes(data)
    except AflaesningFejl as e:
        return _fejl(e.kode, f"{e.besked} Du kan i stedet indtaste dine oplysninger selv.")
    return _ok(til_guide(aflaesning, foedselsdato_fra_rapport(forside), _satsaar()))
