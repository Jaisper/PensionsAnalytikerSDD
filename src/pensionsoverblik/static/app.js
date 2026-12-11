/* Pensionsoverblik — frontend uden build-trin.
   Alle tal kommer fra Python-kernen i worker.js (Princip I). Her formateres og vises de kun. */
"use strict";

const $ = (sel, rod = document) => rod.querySelector(sel);
const $$ = (sel, rod = document) => [...rod.querySelectorAll(sel)];

const talformat = new Intl.NumberFormat("da-DK", { maximumFractionDigits: 0 });
const kr = (n) => talformat.format(Math.round(n));
const procent = (v) => `${String(+(v * 100).toFixed(2)).replace(".", ",")} %`;
const decimal = (v) => String(v).replace(".", ",");

const TYPER = {
  ratepension: { titel: "Ratepension", farve: "--kilde-rate",
    forklaring: "Udbetales over et fast antal år, typisk 10–25 år." },
  livsvarig: { titel: "Livsvarig pension", farve: "--kilde-livsvarig",
    forklaring: "Kaldes også livrente. Udbetales hver måned resten af livet." },
  aldersopsparing: { titel: "Aldersopsparing", farve: "--kilde-checks",
    forklaring: "Udbetales skattefrit som ét beløb." },
  kapitalpension: { titel: "Kapitalpension", farve: "--kilde-folkepension",
    forklaring: "Ældre ordning, der udbetales som ét beløb med afgift." },
};

/* Feature 014a: boliger. Typen styrer 1998-nedslaget (ESL § 24 gælder ikke ejerlejligheder). */
const BOLIGTYPER = { parcelhus: "Villa/parcelhus", raekkehus: "Rækkehus", ejerlejlighed: "Ejerlejlighed", sommerhus: "Sommerhus/fritidshus",
  andel: "Andelsbolig", leje: "Lejebolig" };  // leje: 014f; andel: 014h
const BOLIGLANDE = { DK: "Danmark", SE: "Sverige", andet: "Andet land" };  // 014g
const UDLANDSVALUTAER = { EUR: "Euro (EUR)", NOK: "Norske kroner (NOK)", GBP: "Britiske pund (GBP)", USD: "Amerikanske dollar (USD)",
  CHF: "Schweiziske franc (CHF)", SEK: "Svenske kroner (SEK)" };
/* Feature 014b: lån i boligen. Realkreditlån betales i fire terminer, banklån i tolv (kernens laan.py). */
const LAANETYPER = { fast: "Realkreditlån, fast rente", variabel: "Realkreditlån, variabel rente", bank: "Banklån eller prioritetslån",
  tillaeg: "Tillægslån (nyt lån i friværdien)", nedsparing: "Nedsparingslån" };  // 014d

const OPRETTET = {
  ved_ikke: { tekst: "Ved ikke", dato: "" },
  foer2007: { tekst: "Før maj 2007", dato: "2000-01-01" },
  "2007_2017": { tekst: "Maj 2007 – 2017", dato: "2010-01-01" },
  fra2018: { tekst: "2018 eller senere", dato: "2020-01-01" },
};

const SATS_NAVNE = {
  "skat.bundskat": "Bundskat", "skat.personfradrag": "Personfradrag",
  "skat.mellemskat.sats": "Mellemskat", "skat.mellemskat.graense": "Grænse for mellemskat",
  "skat.topskat.sats": "Topskat", "skat.topskat.graense": "Grænse for topskat",
  "skat.toptopskat.sats": "Top-topskat", "skat.toptopskat.graense": "Grænse for top-topskat",
  "skat.skatteloft.mellemskat": "Skatteloft (mellemskat)", "skat.skatteloft.topskat": "Skatteloft (topskat)",
  "skat.skatteloft.toptopskat": "Skatteloft (top-topskat)",
  "fp.folkepensionsalder": "Folkepensionsalder", "fp.grundbeloeb": "Folkepension, grundbeløb",
  "fp.tillaeg.enlig.ydelse": "Pensionstillæg, enlige", "fp.tillaeg.enlig.fradrag": "Fradrag før tillægget nedsættes, enlige",
  "fp.tillaeg.enlig.aftrapning": "Nedsættelse af tillægget, enlige",
  "fp.tillaeg.gift.ydelse": "Pensionstillæg, gifte/samlevende", "fp.tillaeg.gift.fradrag": "Fradrag før tillægget nedsættes, par",
  "fp.tillaeg.gift_pensionist.aftrapning": "Nedsættelse, begge pensionister",
  "fp.tillaeg.gift_ikke_pensionist.aftrapning": "Nedsættelse, partner ikke pensionist",
  "fp.partner_ikke_pensionist.medregnet_andel": "Andel af partnerens indkomst, der tæller med",
  "fp.fradrag_forhoejelse.enlig": "Midlertidigt højere fradrag, enlige", "fp.fradrag_forhoejelse.gift": "Midlertidigt højere fradrag, par",
  "fp.fradrag_forhoejelse.nul_aar": "Det højere fradrag udløber", "fp.indtaegtsgrundlag.afrunding": "Indkomst afrundes ned til",
  "tp.enlig.bund": "Tillægsprocent: grænse, enlige", "tp.enlig.trin": "Tillægsprocent: 1 point pr.",
  "tp.gift.bund": "Tillægsprocent: grænse, par", "tp.gift.trin": "Tillægsprocent: 1 point pr. (par)",
  "yd.aeldrecheck": "Ældrecheck", "yd.aeldrecheck.formuegraense": "Formuegrænse for ældrecheck",
  "yd.aeldrecheck.minimum": "Mindste ældrecheck, der udbetales", "yd.mediecheck": "Mediecheck",
  "atp.fallback": "ATP, gennemsnit", "opsat.maks_aar": "Folkepension kan højst udskydes",
  "opsat.middellevetid_livsvarig": "Middellevetider til ventetillæg", "opsat.venteprocent_decimaler": "Ventetillæg afrundes til",
  "ordning.ratepension.indbetalingsloft": "Loft for indbetaling til ratepension",
  "ordning.ratepension.min_aar": "Ratepension, mindst antal år", "ordning.ratepension.maks_aar_efter_udbetalingsalder": "Ratepension, senest antal år efter",
  "ordning.aldersopsparing.indbetalingsloft": "Loft for aldersopsparing", "ordning.aldersopsparing.indbetalingsloft_forhoejet": "Loft for aldersopsparing tæt på pension",
  "ordning.aldersopsparing.forhoejet_aar_foer_fp": "Højere loft, år før folkepension", "ordning.kapitalpension.afgift": "Afgift af kapitalpension",
  "ordning.udbetalingsalder.fra_2018": "Tidligste udbetaling, ordninger fra 2018", "ordning.udbetalingsalder.2007_2017": "Tidligste udbetaling, ordninger 2007–2017",
  "ordning.udbetalingsalder.foer_2007": "Tidligste udbetaling, ordninger før 2007",
};

const ANTAGELSE_NAVNE = {
  afkast_efter_pal: ["Afkast pr. år efter skat på pensionen", procent],
  inflation: ["Prisstigning pr. år", procent],
  satsregulering: ["Årlig regulering af satser", procent],
  loenvaekst: ["Stigning i indbetalinger pr. år", procent],
  livsvarig_horisont_alder: ["Livsvarig pension beregnes, som om du lever til", (v) => `${v} år`],
  plan_slut_alder: ["Din øvrige opsparing skal række til og med", (v) => `${v ?? STANDARD_SLUT} år`],  // 040
  rest_ved_plan_slut: ["Penge tilbage, når planen slutter", (v) => `${kr(v || 0)} kr.`],  // 040
  livsvarig_min_aar: ["Livsvarig pension mindst", (v) => `${v} år`],
  folkepension_opsaettelse_aar: ["Folkepension udskudt", (v) => (v ? `${v} år` : "nej")],
};

const tilstand = {
  trin: 1, ordninger: [], naesteId: 1,
  partnerOrdninger: [], naestePid: 1,
  boliger: [], naesteBid: 1,  // husstandens boliger (014a); id'er "b1", "b2", …
  forsikringer: [], partnerForsikringer: [],  // fra rapporten (031); indgår ikke i beregningen  // partnerens ordninger (012); id'er "p1", "p2", … er unikke på tværs
  hvem: "dig",         // resultatsidens fane: "dig" | "partner" | "samlet" (012)
  vDig: null, husstand: null, samletGraf: null,
  mineSvar: null,      // svarene fra guiden (til "Nulstil")
  aktuelleSvar: null,  // svarene inkl. ændringer fra skyderne
  sidsteGyldige: null,
  panel: false,        // guidens formular står i datapanelet på resultatsiden
  grundlag: "branchestandard",  // 035b/036: som pensionsselskaberne, medmindre egne forventninger er valgt i guiden
  v: null,             // seneste visningsmodel // seneste svar, der kunne beregnes (skydere vender tilbage hertil ved fejl)
  forrigeHovedtal: null, graf: null,
  tlRaekker: null, valgtRaekke: null, prAar: null,  // tidslinjen (006)
  forslagVist: null,   // seneste søgnings resultat til forklaringen (020c)
  soeger: false,       // den bedste plan søges, så hovedtallet er en tekst (032)
  soegNoegle: null,
  soegIgen: false,     // søg den bedste plan igen efter næste beregning (033: "Find bedste plan" efter en ny fordeling)
  forbrugStart: null,  // borgerens egen plan, før profilen blev ændret (033): { egen, noegle }
};

/* ── Hjælpere ──────────────────────────────────────────────────────────── */
function beloeb(tekst) {
  const renset = String(tekst ?? "").replace(/\s|\./g, "").replace(",", ".");
  return renset === "" ? null : Number(renset);
}
function css(navn) { return getComputedStyle(document.documentElement).getPropertyValue(navn).trim(); }
function el(tag, attrs = {}, ...boern) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "tekst") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v === true ? "" : v);
  }
  boern.flat().forEach((b) => b !== null && b !== undefined && e.append(b));
  return e;
}

/* ── Beregningsmotor (feature 005) ─────────────────────────────────────── */
/* Kernen kører i browseren (worker.js). Intet sendes til en server. */
const MAKS_PDF_BYTES = 25 * 1024 * 1024;
let motor = null;
let motorKlar = null;
const ventende = new Map();
let naesteKald = 1;

function startMotor() {
  ventende.forEach((v) => v.reject(new Error("genstart")));
  ventende.clear();
  motor?.terminate();
  if (typeof WebAssembly !== "object" || typeof Worker !== "function") {
    motorKlar = Promise.reject(new Error("ingen WebAssembly"));
    motorKlar.catch(() => {});
    visMotor({ fejl: true, tekst: "Din browser kan ikke køre beregningen. Brug en nyere version af Chrome, Edge, Firefox eller Safari." });
    return;
  }
  visMotor({ andel: 0 });
  motor = new Worker("worker.js", { type: "module" });
  motorKlar = new Promise((klar, fejl) => {
    motor.onmessage = ({ data }) => {
      if (data.status) {
        visMotor(data.status);
        if (data.status.klar) klar();
        if (data.status.fejl) fejl(new Error(data.status.fejl));
        return;
      }
      if (data.fremdrift !== undefined) { ventende.get(data.id)?.fremdrift?.(data.fremdrift); return; }
      const v = ventende.get(data.id);
      ventende.delete(data.id);
      if (data.fejl) v?.reject(new Error(data.fejl)); else v?.resolve(data.svar);
    };
    motor.onerror = (e) => { visMotor({ fejl: true }); fejl(new Error(e.message || "worker")); };
    // Pyodide melder ikke altid fejl, hvis en fil ikke kan hentes — den venter bare. Fristen giver
    // langsomme forbindelser tid til de cirka 15 MB og fanger resten (tests sætter en kortere frist).
    const fristMs = globalThis.motorFristMs ?? 120_000;
    const frist = setTimeout(() => { motor.terminate(); visMotor({ fejl: true }); fejl(new Error("frist")); }, fristMs);
    motor.addEventListener("message", ({ data }) => { if (data.status?.klar || data.status?.fejl) clearTimeout(frist); });
  });
  motorKlar.catch(() => {});
}

function visMotor({ andel, klar, fejl, tekst }) {
  const boks = $("#motor");
  if (klar) { boks.hidden = true; return; }
  boks.hidden = false;
  boks.classList.toggle("motor--fejl", !!fejl);
  if (andel !== undefined) $("#motor-fremdrift").value = andel;
  $("#motor-fremdrift").hidden = !!fejl;
  $("#motor-igen").hidden = !fejl || typeof WebAssembly !== "object";
  $("#motor-tekst").textContent = fejl
    ? (tekst || "Beregningen kunne ikke gøres klar. Tjek din forbindelse, og prøv igen.")
    : "Gør beregningen klar … Du kan godt begynde at udfylde imens.";
}

/** Kalder kernen i workeren. Venter selv, til motoren er klar (US3-2). */
function kald(op, ...args) {
  return kaldMedFremdrift(op, args, null);
}

/** Som kald, men vedFremdrift(andel 0–1) kaldes undervejs (optimeringen, feature 007). */
async function kaldMedFremdrift(op, args, vedFremdrift) {
  await motorKlar;
  return new Promise((resolve, reject) => {
    const id = naesteKald++;
    ventende.set(id, { resolve, reject, fremdrift: vedFremdrift });
    motor.postMessage({ id, op, args }, args.filter((a) => a instanceof ArrayBuffer));
  });
}

/** Dagens dato i borgerens tidszone, som kernen regner fra (Princip VI). */
function idag() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/* ── Guide ─────────────────────────────────────────────────────────────── */
async function hentKommuner() {
  try {
    const liste = await kald("kommuner");
    $("#kommuneliste").replaceChildren(...liste.map((k) => el("option", { value: k.navn })));
  } catch { /* feltet virker stadig som fri tekst */ }
  try { tilstand.laen = await kald("laen"); } catch { /* 014g: uden listen kan kun Riket vælges */ }
}

function visTrin(n, fokus = true) {
  tilstand.trin = n;
  $$(".trin").forEach((f) => (f.hidden = +f.dataset.trin !== n));
  $$(".fremdrift li").forEach((li) => {
    const t = +li.dataset.trin;
    li.toggleAttribute("aria-current", t === n);
    if (t === n) li.setAttribute("aria-current", "step");
    li.classList.toggle("faerdig", TRIN_ORDEN.indexOf(t) < TRIN_ORDEN.indexOf(n));
  });
  opdaterOpsparing();
  $("#tilbage").hidden = n === 1;
  $("#naeste").textContent = n === 5 ? "Se min pension" : "Næste →";
  // Stopalderen bruges kun med en løn (017), så den vises kun, når der er skrevet en.
  if (n === 5) { $("#stop-alder-felt").hidden = !loenSvar(); $("#p-stop-alder-felt").hidden = !loenSvar("p-"); }
  if (fokus) $(`.trin[data-trin="${n}"] h2`).focus();
}

function ryd(rod = document) {
  $$(".felt--fejl", rod).forEach((f) => f.classList.remove("felt--fejl"));
  $$(".felt__fejl.dynamisk", rod).forEach((p) => p.remove());
  $$("[aria-invalid]", rod).forEach((i) => i.removeAttribute("aria-invalid"));
  $("#fejlboks").hidden = true;
}

function visFejl(felt, besked) {
  if (felt === "person.partner.foedselsdato") felt = fuldPartner() ? "p.foedselsdato" : "partner.foedselsdato";
  const maal = $$("[data-felt]").find((f) => f.dataset.felt.split(" ").includes(felt));
  if (!maal) {
    const boks = $("#fejlboks");
    boks.textContent = besked;
    boks.hidden = false;
    boks.focus?.();
    return;
  }
  const trin = maal.closest(".trin");
  if (trin && !tilstand.panel) visTrin(+trin.dataset.trin, false);
  if (tilstand.panel) aabnPanel("data", true);
  maal.classList.add("felt--fejl");
  const input = $("input, select", maal);
  const id = `${input?.id || "felt"}-fejl`;
  maal.append(el("p", { class: "felt__fejl dynamisk", id, tekst: besked }));
  if (input) {
    input.setAttribute("aria-invalid", "true");
    input.setAttribute("aria-describedby", `${input.getAttribute("aria-describedby") || ""} ${id}`.trim());
    input.focus();
  }
}

function validerTrin(n) {
  ryd();
  if (n === 1) {
    if (!$("#foedselsdato").value) { visFejl("foedselsdato", "Skriv din fødselsdato."); return false; }
    if (!$("#kommune").value.trim()) { visFejl("kommune", "Vælg din kommune."); return false; }
    if (erPar() && !fuldPartner() && !$("#partner-foedselsdato").value) {
      visFejl("partner.foedselsdato", "Skriv din partners fødselsdato."); return false;
    }
  }
  if (n === 6) {  // 014a: ejendomsværdien skal stå; resten er valgfrit
    for (const b of tilstand.boliger) {
      if (b.type === "leje") {  // 014f
        if (!beloeb(b.husleje_maaned)) { visFejl(`boliger[${b.id}].husleje_maaned`, "Skriv huslejen pr. måned."); return false; }
        if (!beloeb(b.areal_m2)) { visFejl(`boliger[${b.id}].areal_m2`, "Skriv boligens areal."); return false; }
        continue;
      }
      if (beloeb(b.ejendomsvaerdi) === null) {
        visFejl(`boliger[${b.id}].ejendomsvaerdi`, b.type === "andel" ? "Skriv andelens værdi." : "Skriv ejendomsværdien."); return false;
      }
      if (b.type === "andel" && beloeb(b.boligafgift_maaned) === null) {  // 014h
        visFejl(`boliger[${b.id}].boligafgift_maaned`, "Skriv boligafgiften pr. måned."); return false;
      }
      for (const l of b.laan ?? []) {  // 014b; 014d: tillægs- og nedsparingslån har deres egne felter
        const krav = l.type === "nedsparing"
          ? [["optaget_aar", "optaget_aar", "Skriv året for den første udbetaling."], ["udbetaling_aar", "udbetaling_aar", "Skriv beløbet om året."],
            ["udbetaling_antal_aar", "udbetaling_antal_aar", "Skriv antal år."], ["rente_pct", "rente", "Skriv renten."]]
          : [["restgaeld", "restgaeld", l.type === "tillaeg" ? "Skriv beløbet, du vil låne." : "Skriv restgælden."],
            ...(l.type === "tillaeg" ? [["optaget_aar", "optaget_aar", "Skriv året, du låner."]] : []),
            ["rente_pct", "rente", "Skriv renten."], ["restloebetid_aar", "restloebetid_aar", l.type === "tillaeg" ? "Skriv løbetiden." : "Skriv restløbetiden."]];
        for (const [navn, kerne, tekst] of krav) {
          if (beloeb(l[navn]) === null) { visFejl(`boliger[${b.id}].laan[${l.id}].${kerne}`, tekst); return false; }
        }
      }
    }
  }
  if (n === 3 && fuldPartner() && !$("#p-foedselsdato").value) {
    visFejl("p.foedselsdato", "Skriv din partners fødselsdato – eller indlæs rapporten ovenfor."); return false;
  }
  if (n === 2 || (n === 3 && fuldPartner())) {
    for (const o of n === 2 ? tilstand.ordninger : tilstand.partnerOrdninger) {
      if (beloeb(o.saldo) === null) { visFejl(`ordninger[${o.id}].saldo`, "Skriv opsparingen (0, hvis den er tom)."); return false; }
      if (!o.udbetaling_start_alder) { visFejl(`ordninger[${o.id}].udbetaling_start_alder`, "Skriv hvornår udbetalingen starter."); return false; }
    }
  }
  return true;
}

/* ── Partner (feature 012) ─────────────────────────────────────────────── */
const erPar = () => $("input[name=civilstand]:checked").value !== "enlig";
const fuldPartner = () => erPar() && $("input[name=partnerdata]:checked")?.value === "fuld";
// Trinnenes rækkefølge (014a): boligen (data-trin 6) står mellem opsparing og forventninger, så forventninger
// stadig er trin 5. Partnerens ordninger (3) springes over uden fuld partner.
const TRIN_ORDEN = [1, 2, 3, 4, 6, 5];
const trinFoelge = () => TRIN_ORDEN.filter((t) => t !== 3 || fuldPartner());
const naesteTrin = (n) => trinFoelge()[trinFoelge().indexOf(n) + 1] ?? n;
const forrigeTrin = (n) => trinFoelge()[trinFoelge().indexOf(n) - 1] ?? n;

function opdaterPartnerFelter() {
  const fuld = fuldPartner();
  $("#partner-felter").hidden = !erPar();
  $("#partner-overslag").hidden = fuld;
  $('.fremdrift li[data-trin="3"]').hidden = !fuld;
  $('.fremdrift li[data-trin="4"] span').textContent = fuld ? "4" : "3";
  $('.fremdrift li[data-trin="6"] span').textContent = fuld ? "5" : "4";
  $('.fremdrift li[data-trin="5"] span').textContent = fuld ? "6" : "5";
  tegnBoliger();  // 014a: partnerens ejerandel vises kun med fuld partner
  $("#p-opsparing-felter").hidden = !fuld;
  $("#partner-formue-felt").hidden = !erPar() || fuld;
  $("#p-opsaettelse-felt").hidden = !fuld;
  $("#p-plan-slut-felter").hidden = !fuld;  // 040
  if (tilstand.panel) $('.trin[data-trin="3"]').hidden = !fuld;
}

function tilfoejOrdning(type, hvem = "dig") {
  const partner = hvem === "partner";
  const id = partner ? `p${tilstand.naestePid++}` : `o${tilstand.naesteId++}`;
  (partner ? tilstand.partnerOrdninger : tilstand.ordninger).push({ id, type, saldo: "", aarlig_indbetaling: "",
    udbetaling_start_alder: type === "livsvarig" ? 67 : 65, udbetaling_aar: 10, oprettet: "ved_ikke" });
  tegnOrdninger();
  $(`#${id}-saldo`).focus();
}

function ordningsFelt(o, navn, label, hjaelp, input) {
  const id = `${o.id}-${navn}`;
  input.id = id;
  if (hjaelp) input.setAttribute("aria-describedby", `${id}-hjaelp`);
  input.addEventListener("input", () => { o[navn] = input.value; });
  return el("div", { class: "felt", "data-felt": `ordninger[${o.id}].${navn}` },
    el("label", { for: id, tekst: label }),
    input,
    hjaelp ? el("p", { class: "felt__hjaelp", id: `${id}-hjaelp`, tekst: hjaelp }) : null);
}

function tegnOrdninger() {
  tegnOrdningsliste($("#ordninger"), tilstand.ordninger, (ny) => { tilstand.ordninger = ny; }, "#ny-type");
  tegnOrdningsliste($("#p-ordninger"), tilstand.partnerOrdninger, (ny) => { tilstand.partnerOrdninger = ny; }, "#p-ny-type");
}

function tegnOrdningsliste(rod, liste, saetListe, nyType) {
  rod.replaceChildren(...liste.map((o, i) => {
    const t = TYPER[o.type];
    const tal = (navn, ph = "0") => el("input", { inputmode: "numeric", class: "beloeb", value: o[navn] ?? "", placeholder: ph });
    const oprettet = el("select", {}, ...Object.entries(OPRETTET).map(([k, v]) => el("option", { value: k, selected: o.oprettet === k, tekst: v.tekst })));
    const felter = [
      ordningsFelt(o, "saldo", "Opsparing i dag (kr.)", null, tal("saldo")),
      ordningsFelt(o, "aarlig_indbetaling", "Indbetaling pr. år (kr.)", "Efter arbejdsmarkedsbidrag. 0 hvis du ikke indbetaler mere. Har du skrevet pensionsprocenter ved lønnen, bruger vi beløbet til at fordele pengene.", tal("aarlig_indbetaling")),
      o.opdeling?.length ? null : ordningsFelt(o, "udbetaling_start_alder", o.type === "aldersopsparing" || o.type === "kapitalpension" ? "Udbetales (alder)" : "Udbetalingen starter (alder)",
        o.tidligste_udbetalingsalder ? `Tidligst udbetaling: ${decimal(o.tidligste_udbetalingsalder)} år (oplyst af selskabet).` : null,
        el("input", { inputmode: "numeric", value: o.udbetaling_start_alder })),
      o.type === "ratepension" && !o.opdeling?.length ? ordningsFelt(o, "udbetaling_aar", "Udbetales over (antal år)", RATE_HJAELP, el("input", { inputmode: "numeric", value: o.udbetaling_aar })) : null,
      o.tidligste_udbetalingsalder
        ? null
        : ordningsFelt(o, "oprettet", "Hvornår blev ordningen oprettet?", "Bestemmer, hvornår du tidligst må få pengene.", oprettet),
    ];
    const fjern = el("button", { type: "button", class: "knap knap--tekst", "aria-label": `Fjern ${t.titel.toLowerCase()} ${i + 1}`, tekst: "Fjern" });
    fjern.addEventListener("click", () => { saetListe(liste.filter((x) => x !== o)); tegnOrdninger(); $(nyType).focus(); });
    const infoId = `${o.id}-info`;
    const info = el("button", { type: "button", class: "info-knap", "aria-expanded": "false", "aria-controls": infoId, "aria-label": `Hvad er ${t.titel.toLowerCase()}?`, tekst: "i" });
    const infoTekst = el("p", { id: infoId, class: "felt__hjaelp", hidden: true, tekst: t.forklaring });
    info.addEventListener("click", () => { const aaben = info.getAttribute("aria-expanded") === "true"; info.setAttribute("aria-expanded", String(!aaben)); infoTekst.hidden = aaben; });
    return el("div", { class: "ordning", style: `--farve: var(${t.farve})` },
      el("div", { class: "ordning__top" }, el("h3", {}, `${t.titel} `, info), fjern),
      infoTekst,
      o.kilde ? el("p", { class: "aflaest", tekst: `Aflæst fra rapporten: ${o.kilde}` }) : null,
      o.usikkerheder?.length ? el("ul", { class: "usikkerheder", "aria-label": "Tjek disse oplysninger" }, o.usikkerheder.map((u) => el("li", { tekst: u }))) : null,
      el("div", { class: "ordning__felter" }, felter),
      o.type === "ratepension" ? opdelingFelt(o) : null,
      o.type === "kapitalpension" ? el("div", { class: "ordning__felter" }, kapitalFelter(o)) : null,
      LOENTYPER.has(o.type) ? loenFelt(o) : null,
      ENGANGSTYPER.has(o.type) ? bufferFelt(o) : null,
      o.type === "livsvarig" ? efterlevendeFelt(o) : null);
  }));
}

/* ── Boliger (feature 014a) ───────────────────────────────────────────── */
/* Husstandens boliger med samme kort, "Tilføj" og "Fjern" som ordningerne. Beløbene er for hele boligen;
   ejerandelene fordeler skatten på dig og din partner. Fejl fra kernen vises ved feltet. */
function tilfoejBolig(type, land = "DK") {
  const id = `b${tilstand.naesteBid++}`;
  if (type === "leje" || type === "andel") land = "DK";  // 014f, 014h: en dansk helårsbolig
  const helaar = type === "andel" || (type !== "sommerhus" && land === "DK" && !tilstand.boliger.some((b) => b.anvendelse === "helaar"));
  tilstand.boliger.push({ id, type, anvendelse: helaar ? "helaar" : "fritid", navn: "", ejendomsvaerdi: "", grundvaerdi: "",
    kommune: "", erhvervet_senest_1998: false, ejerandel_pct: fuldPartner() ? 50 : 100, ejerandel_partner_pct: fuldPartner() ? 50 : 0,
    vaerdi: "", skatterabat: "", indefrysning_aar: "", indefrosset_gaeld: "", laan: [],
    indefrosset_gaeld_gammel: "", pensionistlaan_gaeld: "", pensionistlaan: false, indefrysning_stop_aar: "",  // 014k
    prioritet_rente_pct: "", prioritet_loebetid_aar: "", prioritet_afdragsfri_aar: "", prioritet_gebyr: "",  // 014i
    land, valuta: { DK: "DKK", SE: "SEK" }[land] ?? "EUR", taxeringsvaerdi: "", lokal_skat_aar: "", dbo_fritaget: false,  // 014g
    husleje_maaned: "", areal_m2: "", boligafgift_maaned: "" });  // 014f, 014h
  tegnBoliger();
  $(`#${id}-${type === "leje" ? "husleje_maaned" : "ejendomsvaerdi"}`).focus();
}

// Titel: borgerens navn, ellers typen, og for udlandet "Land · Type" (spec'ens præsentation, 014g).
const boligtitel = (b) => b?.navn?.trim()
  || (udland(b) ? `${b.land === "SE" ? "Sverige" : "Udlandet"} · ${BOLIGTYPER[b?.type] ?? "Bolig"}` : BOLIGTYPER[b?.type] || "Bolig");
const udland = (b) => !!b?.land && b.land !== "DK";
const valutaKort = (b) => (udland(b) ? b.valuta : "kr.");

function boligFelt(b, navn, label, hjaelp, input) {
  const id = `${b.id}-${navn}`;
  input.id = id;
  if (hjaelp) input.setAttribute("aria-describedby", `${id}-hjaelp`);
  const felt = navn === "ejerandel_partner_pct" ? "ejerandel_pct" : navn;  // summen af andelene valideres ved din andel
  input.addEventListener(input.type === "checkbox" ? "change" : "input", () => {
    b[navn] = input.type === "checkbox" ? input.checked : input.value;
    if (navn === "navn") $(`#${b.id}-titel`).textContent = boligtitel(b);
  });
  return el("div", { class: input.type === "checkbox" ? "felt felt--afkrydsning" : "felt", "data-felt": `boliger[${b.id}].${navn}${felt !== navn ? ` boliger[${b.id}].${felt}` : ""}` },
    input.type === "checkbox" ? el("label", { class: "valg" }, input, ` ${label}`) : el("label", { for: id, tekst: label }),
    input.type === "checkbox" ? null : input,
    hjaelp ? el("p", { class: "felt__hjaelp", id: `${id}-hjaelp`, tekst: hjaelp }) : null);
}

function tegnBoliger() {
  const rod = $("#boliger");
  if (!rod) return;
  rod.replaceChildren(...tilstand.boliger.map((b, i) => {
    const tal = (navn, ph = "") => el("input", { inputmode: "numeric", class: "beloeb", value: b[navn] ?? "", placeholder: ph });
    const pct = (navn) => el("input", { inputmode: "numeric", class: "alder", value: b[navn] ?? "" });
    const anvendelse = el("select", {}, el("option", { value: "helaar", selected: b.anvendelse === "helaar", tekst: "Helårsbolig, du bor der" }),
      el("option", { value: "fritid", selected: b.anvendelse === "fritid", tekst: "Fritidsbolig" }));
    const afkryds = el("input", { type: "checkbox", checked: !!b.erhvervet_senest_1998 });
    const koeb = b.koebsaar ? [  // 014c: en bolig, du køber
      boligFelt(b, "koebsaar", "Købsår", "Det år, du køber boligen. Lånene herunder optages ved købet.", tal("koebsaar")),
      boligFelt(b, "koebspris", "Købspris (kr., i dagens kroner)", "Prisen betales af din opsparing sammen med tinglysningsafgiften, minus nye lån.", tal("koebspris")),
    ] : [];
    const felter = b.type === "leje" ? lejeFelter(b, tal, pct) : b.type === "andel" ? andelFelter(b, tal, pct, koeb) : udland(b) ? udlandFelter(b, anvendelse, afkryds, tal, pct) : [...koeb, 
      boligFelt(b, "anvendelse", "Hvordan bruger du boligen?", "Du kan kun have én helårsbolig. Et sommerhus er en fritidsbolig.", anvendelse),
      boligFelt(b, "navn", "Navn (valgfrit)", null, el("input", { value: b.navn ?? "", placeholder: BOLIGTYPER[b.type] })),
      boligFelt(b, "ejendomsvaerdi", "Offentlig ejendomsværdi (kr.)",
        "Den ejendomsværdi, din boligskat for i år regnes af. Den står på din forskudsopgørelse og på vurderingsportalen.dk. For hele boligen.", tal("ejendomsvaerdi")),
      boligFelt(b, "grundvaerdi", "Grundværdi (kr.)", "Står samme sted. Bruges til grundskylden. For hele boligen.", tal("grundvaerdi", "0")),
      boligFelt(b, "kommune", "Kommune", "Skriv kun, hvis boligen ligger i en anden kommune end din egen.",
        el("input", { value: b.kommune ?? "", list: "kommuneliste", placeholder: $("#kommune").value || "Din kommune" })),
      b.koebsaar ? null : boligFelt(b, "erhvervet_senest_1998", "Jeg har ejet boligen siden 1. juli 1998 eller før", "Så får du et nedslag i ejendomsværdiskatten.", afkryds),
      boligFelt(b, "ejerandel_pct", "Din ejerandel (%)", fuldPartner() ? null : "100, hvis du ejer hele boligen.", pct("ejerandel_pct")),
      fuldPartner() ? boligFelt(b, "ejerandel_partner_pct", "Din partners ejerandel (%)", "I to tilsammen højst 100 %.", pct("ejerandel_partner_pct")) : null,
      boligFelt(b, "vaerdi", "Dit skøn over værdien (kr., valgfrit)", "Hvad du tror, boligen kan sælges for. Vi bruger det kun til friværdien.", tal("vaerdi")),
      boligFelt(b, "skatterabat", "Skatterabat om året (kr., valgfrit)",
        "Ejede du boligen før 2024, har du måske en rabat på boligskatten. Den står på din forskudsopgørelse. Skriv 0, hvis du ikke har en.", tal("skatterabat")),
      boligFelt(b, "indefrysning_aar", "Indefrosset i år (kr., valgfrit)",
        "Den del af årets boligskat, staten låner dig. Den står på din forskudsopgørelse. Skriv 0, hvis du ikke har indefrysning.", tal("indefrysning_aar")),
      ...boligskatteGaeld(b, tal),
      ...(b.anvendelse === "helaar" ? prioritetFelter(b, tal) : []),
    ];
    const fjern = el("button", { type: "button", class: "knap knap--tekst", "aria-label": `Fjern ${boligtitel(b).toLowerCase()} ${i + 1}`, tekst: "Fjern" });
    fjern.addEventListener("click", () => { tilstand.boliger = tilstand.boliger.filter((x) => x !== b); tegnBoliger(); $("#ny-bolig-type").focus(); });
    return el("div", { class: "ordning", style: "--farve: var(--kilde-bolig)" },
      el("div", { class: "ordning__top" }, el("h3", { id: `${b.id}-titel`, tekst: boligtitel(b) }), fjern),
      el("div", { class: "ordning__felter" }, felter),
      b.type === "leje" ? null : laanFelter(b), b.type === "leje" ? null : salgFelter(b));
  }));
}

/* 014k: boligskattegælden i tre dele, som på boligskattelaan.skat.dk, pensionistlån og fravalg af indefrysning.
   Ældre gemt input har kun "indefrosset_gaeld"; den står nu som indefrysningslån fra 2024. */
const SKATTELAAN_HJAELP = "Står på boligskattelaan.skat.dk.";
function boligskatteGaeld(b, tal) {
  const pl = el("input", { type: "checkbox", checked: !!b.pensionistlaan });
  return [
    boligFelt(b, "indefrosset_gaeld", "Indefrysningslån fra 2024 i dag (kr., valgfrit)", SKATTELAAN_HJAELP, tal("indefrosset_gaeld")),
    boligFelt(b, "indefrosset_gaeld_gammel", "Gamle lån til grundskyld fra før 2024 (kr., valgfrit)",
      `${SKATTELAAN_HJAELP} Lånene ligger i din kommune og er uden rente i dag.`, tal("indefrosset_gaeld_gammel")),
    boligFelt(b, "pensionistlaan_gaeld", "Pensionistlån i dag (kr., valgfrit)", SKATTELAAN_HJAELP, tal("pensionistlaan_gaeld")),
    boligFelt(b, "pensionistlaan", "Lån til grundskylden med pensionistlån, når jeg eller min ægtefælle får folkepension",
      "Staten låner dig hele grundskylden, så længe der er friværdi i boligen. Lånet betales, når boligen sælges. Kun én bolig.", pl),
    boligFelt(b, "indefrysning_stop_aar", "Stop indefrysning fra år (valgfrit)",
      "Fra dette år betaler du stigningen i boligskatten i stedet for at låne den.", tal("indefrysning_stop_aar")),
  ];
}

/* 014i FR-013: et tilbud på et prioritetslån, som strategien "prioritet" sammenligner med. Uden rente intet tilbud.
   Ingen institutnavne: vilkårene er borgerens egne. */
function prioritetFelter(b, tal) {
  const felt = (navn, kerne, label, hjaelp) => {
    const f = boligFelt(b, navn, label, hjaelp, tal(navn));
    f.dataset.felt += ` boliger[${b.id}].prioritetstilbud.${kerne}`;
    return f;
  };
  return [
    felt("prioritet_rente_pct", "rente", "Tilbud på prioritetslån: rente (%, valgfrit)",
      "Har du et tilbud fra din bank på et lån med pant i boligen i stedet for realkredit, kan vi sammenligne det. Renten er typisk variabel."),
    felt("prioritet_loebetid_aar", "loebetid_aar", "Tilbuddets løbetid (år)", null),
    felt("prioritet_afdragsfri_aar", "afdragsfri_aar", "Heraf afdragsfri (år, valgfrit)", null),
    felt("prioritet_gebyr", "gebyr", "Gebyrer i alt (kr., valgfrit)", "Etablering, tinglysning og indfrielse af de gamle lån. De lægges til lånet."),
  ];
}

/* 014f: en lejebolig. Huslejen uden forbrug og arealet bruges til boligydelsen fra folkepensionen. */
const HUSLEJE_HJAELP = "Den husleje, du betaler hver måned, uden varme, vand og el. Den står på din lejekontrakt eller din huslejeopkrævning.";
const AREAL_HJAELP = "Boligens areal i m². Det står på lejekontrakten. Er boligen stor, regner Udbetaling Danmark kun med en del af huslejen.";
function lejeFelter(b, tal, pct) {
  return [
    boligFelt(b, "navn", "Navn (valgfrit)", null, el("input", { value: b.navn ?? "", placeholder: BOLIGTYPER.leje })),
    boligFelt(b, "husleje_maaned", "Husleje pr. måned (kr.)", HUSLEJE_HJAELP, tal("husleje_maaned")),
    boligFelt(b, "areal_m2", "Areal (m²)", AREAL_HJAELP, tal("areal_m2")),
    fuldPartner() || erPar() ? boligFelt(b, "ejerandel_pct", "Din andel af huslejen (%)", "Typisk 50, hvis I deler huslejen.", pct("ejerandel_pct")) : null,
    fuldPartner() ? boligFelt(b, "ejerandel_partner_pct", "Din partners andel af huslejen (%)", "I to tilsammen højst 100 %.", pct("ejerandel_partner_pct")) : null,
  ];
}

/* 014h: en andelsbolig. Ingen boligskat (foreningen betaler grundskylden); andelens værdi og boligafgiften følger
   priserne. Lån i andelen er banklån. */
function andelFelter(b, tal, pct, koeb) {
  return [...koeb,
    boligFelt(b, "navn", "Navn (valgfrit)", null, el("input", { value: b.navn ?? "", placeholder: BOLIGTYPER.andel })),
    boligFelt(b, "ejendomsvaerdi", "Andelens værdi (kr.)",
      "Det, du kan sælge andelen for i dag: andelsværdien fra foreningens seneste generalforsamling plus dine forbedringer.", tal("ejendomsvaerdi")),
    boligFelt(b, "boligafgift_maaned", "Boligafgift pr. måned (kr.)",
      "Den boligafgift, du betaler til foreningen hver måned. Den står på din opkrævning. Foreningens grundskyld er med i den.", tal("boligafgift_maaned")),
    boligFelt(b, "ejerandel_pct", "Din andel (%)", fuldPartner() ? null : "100, hvis andelen er din alene.", pct("ejerandel_pct")),
    fuldPartner() ? boligFelt(b, "ejerandel_partner_pct", "Din partners andel (%)", "I to tilsammen højst 100 %.", pct("ejerandel_partner_pct")) : null,
  ];
}

/* 014g T314: länet for en bolig i Sverige. Riket sendes som intet län. */
function laenValg(b) {
  const liste = tilstand.laen ?? [{ kode: "00", navn: "Riket" }];
  return el("select", {}, ...liste.map((l) => {
    const v = l.kode === "00" ? "" : l.kode;
    return el("option", { value: v, selected: (b.laen ?? "") === v, tekst: l.kode === "00" ? "Hele Sverige (ved ikke)" : l.navn });
  }));
}

/* 014g: en bolig i Sverige eller et andet land. Grundlaget for den danske skat står i kroner på forskudsopgørelsen;
   værdi, lokal skat og lån er i boligens valuta. Der er ingen grundskyld eller kommune. Stigninger i den danske
   ejendomsværdiskat kan indefryses mod sikkerhed (ESL §§ 47 og 56, stk. 2; research-014v R1004); gælden er i kroner. */
function udlandFelter(b, anvendelse, afkryds, tal, pct) {
  const v = b.valuta;
  let valuta = null;
  if (b.land === "andet") {
    const vaelg = el("select", {}, ...Object.entries(UDLANDSVALUTAER).map(([k, t]) => el("option", { value: k, selected: v === k, tekst: t })));
    vaelg.addEventListener("change", () => { b.valuta = vaelg.value; tegnBoliger(); $(`#${b.id}-valuta`)?.focus(); });
    valuta = boligFelt(b, "valuta", "Valuta", "Den valuta, boligens værdi, skat og lån er i. Vi regner om til kroner med Nationalbankens kurs.", vaelg);
  }
  const dbo = el("input", { type: "checkbox", checked: !!b.dbo_fritaget });
  return [
    boligFelt(b, "anvendelse", "Hvordan bruger du boligen?", "Du kan kun have én helårsbolig. Et sommerhus er en fritidsbolig.", anvendelse),
    boligFelt(b, "navn", "Navn (valgfrit)", null, el("input", { value: b.navn ?? "", placeholder: boligtitel({ ...b, navn: "" }) })),
    valuta,
    boligFelt(b, "ejendomsvaerdi", "Grundlag for dansk ejendomsværdiskat (kr.)",
      "Det beløb, din danske skat af boligen regnes af. Det står på din forskudsopgørelse ved boligen. For hele boligen.", tal("ejendomsvaerdi")),
    b.land === "SE" ? boligFelt(b, "taxeringsvaerdi", "Taxeringsvärde (SEK)",
      "Står på den svenske fastighetstaxering. Vi regner den svenske fastighetsavgift ud af det.", tal("taxeringsvaerdi")) : null,
    b.land === "SE" ? boligFelt(b, "laen", "Län (valgfrit)",  // 014g T314: prisudviklingen fra SCB
      "Bruges, hvis du vælger historisk prisudvikling. Ved du det ikke, bruger vi hele Sverige.", laenValg(b)) : null,
    b.land === "andet" ? boligFelt(b, "lokal_skat_aar", `Ejendomsskat i landet om året (${v}, valgfrit)`,
      "Den skat af boligen, du betaler i landet. Den trækkes fra den danske skat. Ikke afgifter ved køb og lån.", tal("lokal_skat_aar")) : null,
    boligFelt(b, "erhvervet_senest_1998", "Jeg har ejet boligen siden 1. juli 1998 eller før", "Så får du et nedslag i ejendomsværdiskatten.", afkryds),
    boligFelt(b, "ejerandel_pct", "Din ejerandel (%)", fuldPartner() ? null : "100, hvis du ejer hele boligen.", pct("ejerandel_pct")),
    fuldPartner() ? boligFelt(b, "ejerandel_partner_pct", "Din partners ejerandel (%)", "I to tilsammen højst 100 %.", pct("ejerandel_partner_pct")) : null,
    boligFelt(b, "vaerdi", `Dit skøn over værdien (${v}, valgfrit)`, "Hvad du tror, boligen kan sælges for. Vi bruger det kun til friværdien.", tal("vaerdi")),
    boligFelt(b, "skatterabat", "Skatterabat om året (kr., valgfrit)",
      "Ejede du boligen før 2024, har du måske en rabat på den danske skat. Den står på din forskudsopgørelse.", tal("skatterabat")),
    boligFelt(b, "dbo_fritaget", "Boligen er fritaget for dansk ejendomsværdiskat efter en dobbeltbeskatningsoverenskomst",
      "Gælder kun i nogle lande, fx Frankrig for boliger købt før 29. november 2007. Står der ingen dansk skat ved boligen på din forskudsopgørelse, er du måske fritaget.", dbo),
    boligFelt(b, "indefrysning_aar", "Indefrosset i år (kr., valgfrit)",
      "Den del af årets danske ejendomsværdiskat, staten låner dig. Den står på din forskudsopgørelse. Skriv 0, hvis du ikke har indefrysning.", tal("indefrysning_aar")),
    boligFelt(b, "indefrosset_gaeld", "Indefrysningslån i dag (kr., valgfrit)", SKATTELAAN_HJAELP, tal("indefrosset_gaeld")),
    boligFelt(b, "indefrysning_stop_aar", "Stop indefrysning fra år (valgfrit)",
      "Fra dette år betaler du stigningen i ejendomsværdiskatten i stedet for at låne den.", tal("indefrysning_stop_aar")),
  ];
}

/* 014c: salg i et valgt år og hvad der sker bagefter. Foldet ind, til der er et salgsår. "Bagefter: køb" opretter
   den nye bolig i listen med købsår året efter og flytter fokus til dens købspris. */
const EFTER_SALG = { intet: "Ingen af delene", leje: "Jeg lejer en bolig", koeb: "Jeg køber en ny bolig" };
function salgFelter(b) {
  const tal = (navn, cls = "beloeb") => el("input", { inputmode: "numeric", class: cls, value: b[navn] ?? "" });
  const efter = el("select", {}, ...Object.entries(EFTER_SALG).map(([k, t]) => el("option", { value: k, selected: (b.efter ?? "intet") === k, tekst: t })));
  efter.addEventListener("change", () => {
    b.efter = efter.value;
    if (b.efter === "koeb" && !tilstand.boliger.some((x) => x.id === b.koeb_id)) {
      const aar = (beloeb(b.salgsaar) ?? new Date().getFullYear()) + 1;
      tilfoejBolig(b.type === "sommerhus" ? "sommerhus" : "ejerlejlighed", "DK");
      const ny = tilstand.boliger.at(-1);
      Object.assign(ny, { koebsaar: String(aar), koebspris: "", anvendelse: b.anvendelse, navn: "Ny bolig" });
      b.koeb_id = ny.id;
      tegnBoliger();
      $(`#${ny.id}-koebspris`).focus();
      return;
    }
    tegnBoliger();
    $(`#${b.id}-efter`)?.focus();
  });
  const iPlan = el("input", { type: "checkbox", checked: b.provenu_i_plan !== false });
  const felter = [
    boligFelt(b, "salgsaar", "Salgsår", "Vi regner med, at boligen sælges ved udgangen af året.", tal("salgsaar", "alder")),
    boligFelt(b, "salgspris", `Salgspris (${valutaKort(b)}, valgfri)`, "I dagens kroner. Tomt: boligens værdi det år.", tal("salgspris")),
    boligFelt(b, "salgsomkostninger", `Salgsomkostninger (${valutaKort(b)}, valgfri)`, b.type === "andel"
      ? "Gebyrer til foreningen og administratoren. Tomt: 0 kr." : "Mægler, annoncer og andet. Tomt: et typisk beløb, ca. 4 % af prisen.", tal("salgsomkostninger")),
    boligFelt(b, "provenu_i_plan", "Brug pengene fra salget i mit faste beløb", "Ellers står de urørt på din opsparing. De tæller med i din formue i begge tilfælde.", iPlan),
    boligFelt(b, "efter", "Bagefter", null, efter),
    b.efter === "leje" ? boligFelt(b, "husleje_maaned", "Husleje pr. måned (kr.)", `I dagens kroner, uden varme, vand og el. Den står under det faste beløb som en boligudgift.`, tal("husleje_maaned")) : null,
    b.efter === "leje" && b.anvendelse === "helaar" ? boligFelt(b, "areal_m2", "Areal (m², valgfrit)", `${AREAL_HJAELP} Vi bruger det til boligydelsen.`, tal("areal_m2", "alder")) : null,  // 014f
  ];
  return el("details", { class: "opdeling", open: !!b.salgsaar || undefined },
    el("summary", { tekst: "Salg (valgfrit)" }), el("div", { class: "ordning__felter" }, felter));
}

/* 014b: lånene som underkort i boligkortet, som forløbene i en opdelt ratepension (042). */
function laanFelter(b) {
  b.laan ??= [];
  const tegnIgen = (fokus) => { tegnBoliger(); $(fokus)?.focus(); };
  const kort = b.laan.map((l, i) => {
    const felt = (navn, label, hjaelp, input, kerne = navn) => {
      const id = `${b.id}-${l.id}-${navn}`;
      input.id = id;
      if (hjaelp) input.setAttribute("aria-describedby", `${id}-hjaelp`);
      input.addEventListener(input.tagName === "SELECT" ? "change" : "input", () => { l[navn] = input.value; });
      return el("div", { class: "felt", "data-felt": `boliger[${b.id}].laan[${l.id}].${kerne}` },
        el("label", { for: id, tekst: label }), input,
        hjaelp ? el("p", { class: "felt__hjaelp", id: `${id}-hjaelp`, tekst: hjaelp }) : null);
    };
    const tal = (navn, cls = "beloeb") => el("input", { inputmode: "numeric", class: cls, value: l[navn] ?? "" });
    const typer = Object.entries(LAANETYPER).filter(([k]) => b.type !== "andel" || k === "bank" || k === "tillaeg");  // 014h: banklån
    const type = el("select", {}, ...typer.map(([k, t]) => el("option", { value: k, selected: l.type === k, tekst: t })));
    type.addEventListener("change", () => { l.type = type.value; tegnIgen(`#${b.id}-${l.id}-type`); });  // 014d: felterne afhænger af typen
    const iPlan = el("input", { type: "checkbox", checked: l.provenu_i_plan !== false });
    iPlan.addEventListener("change", () => { l.provenu_i_plan = iPlan.checked; });
    const planFelt = () => {
      const id = `${b.id}-${l.id}-provenu_i_plan`;
      iPlan.id = id;
      iPlan.setAttribute("aria-describedby", `${id}-hjaelp`);
      return el("div", { class: "felt felt--afkrydsning", "data-felt": `boliger[${b.id}].laan[${l.id}].provenu_i_plan` },
        el("label", { class: "valg" }, iPlan, " Brug pengene i mit faste beløb"),
        el("p", { class: "felt__hjaelp", id: `${id}-hjaelp`, tekst: "Ellers står de urørt på din opsparing. Tinglysningsafgiften er trukket fra." }));
    };
    const fjern = el("button", { type: "button", class: "knap knap--tekst", tekst: "Fjern lån", "aria-label": `Fjern lån ${i + 1} i ${boligtitel(b).toLowerCase()}` });
    fjern.addEventListener("click", () => { b.laan.splice(i, 1); tegnIgen(`#${b.id}-tilfoej-laan`); });
    // Rækker med felter, der hører sammen: type; restgæld og løbetid; rente og bidrag; afdragsfrihed.
    const raekke = (...f) => el("div", { class: "laan-kort__raekke" }, ...f);
    const renteRaekke = raekke(felt("rente_pct", "Rente (%)", "Den pålydende rente. Ved variabel rente regner vi med den nuværende hele vejen.", tal("rente_pct", "alder"), "rente"),
      felt("bidrag_pct", "Bidrag (%)", "Bidragssatsen om året. 0 for banklån.", tal("bidrag_pct", "alder"), "bidragssats"));
    const legend = el("legend", { tekst: `Lån ${i + 1}` });
    if (l.type === "nedsparing") {  // 014d: udbetalinger om året; renterne lægges til gælden
      return el("fieldset", { class: "laan-kort" }, legend,
        raekke(felt("type", "Type", "Banken udbetaler et beløb om året. Du betaler intet undervejs. Renterne lægges til gælden, som betales ved salg.", type)),
        raekke(felt("udbetaling_aar", "Udbetaling om året (kr.)", "I dagens kroner. Gælden med renter må højst blive 60 % af boligens værdi.", tal("udbetaling_aar")),
          felt("udbetaling_antal_aar", "Antal år", "Så mange år får du udbetalinger.", tal("udbetaling_antal_aar", "alder"))),
        raekke(felt("optaget_aar", "Første udbetaling i år", "Fx 2030.", tal("optaget_aar", "alder"))),
        renteRaekke, planFelt(), el("div", { class: "laan-kort__fod" }, fjern));
    }
    if (l.type === "tillaeg") {  // 014d: et nyt lån i friværdien fra et år
      return el("fieldset", { class: "laan-kort" }, legend,
        raekke(felt("type", "Type", b.type === "andel" ? "Et nyt banklån med pant i andelen. Banken afgør, hvor meget du kan låne."
          : "Et nyt lån med pant i boligen. Al gæld må højst være 80 % af værdien (75 % for et sommerhus).", type)),
        raekke(felt("restgaeld", "Beløb, du låner (kr.)", "I dagens kroner.", tal("restgaeld"), "restgaeld"),
          felt("optaget_aar", "Lånes i år", "Fx 2030.", tal("optaget_aar", "alder"))),
        raekke(felt("restloebetid_aar", "Løbetid (år)", "Antal år, til lånet er betalt ud.", tal("restloebetid_aar", "alder")),
          felt("afdragsfri_til_aar", "Afdragsfri til og med år (valgfrit)", "Tomt, hvis du betaler afdrag fra start.", tal("afdragsfri_til_aar", "alder"))),
        renteRaekke, planFelt(), el("div", { class: "laan-kort__fod" }, fjern));
    }
    return el("fieldset", { class: "laan-kort" }, legend,
      raekke(felt("type", "Type", null, type)),
      raekke(felt("restgaeld", `Restgæld i dag (${valutaKort(b)})`, "Står i netbanken eller på årsopgørelsen fra långiveren. For hele lånet.", tal("restgaeld"), "restgaeld"),
        felt("restloebetid_aar", "Restløbetid (år)", "Antal år, til lånet er betalt ud.", tal("restloebetid_aar", "alder"))),
      renteRaekke,
      raekke(felt("afdragsfri_til_aar", "Afdragsfri til og med år (valgfrit)", "Fx 2030. Tomt, hvis du betaler afdrag nu.", tal("afdragsfri_til_aar", "alder"))),
      ...(["fast", "variabel"].includes(l.type) ? [raekke(  // 014i: omlægning til et nyt lån
        felt("omlaegning_aar", "Lægges om i år (valgfrit)", "Et nyt lån med samme restgæld, rente og bidrag. Tomt: ingen omlægning.", tal("omlaegning_aar", "alder")),
        felt("omlaegning_loebetid_aar", "Ny løbetid (år)", "Højst 30 år.", tal("omlaegning_loebetid_aar", "alder")),
        felt("omlaegning_afdragsfri_aar", "Heraf afdragsfri (år)", "Højst 10 år.", tal("omlaegning_afdragsfri_aar", "alder")))] : []),
      el("div", { class: "laan-kort__fod" }, fjern));
  });
  const tilfoej = el("button", { type: "button", class: "knap knap--sekundaer", id: `${b.id}-tilfoej-laan`, tekst: "+ Tilføj lån" });
  tilfoej.addEventListener("click", () => {
    const id = `l${b.laan.reduce((m, l) => Math.max(m, +String(l.id).slice(1) || 0), 0) + 1}`;
    b.laan.push({ id, type: b.type === "andel" ? "bank" : "fast", restgaeld: "", rente_pct: "", bidrag_pct: "", restloebetid_aar: "", afdragsfri_til_aar: "" });
    tegnIgen(`#${b.id}-${id}-restgaeld`);
  });
  return el("div", { class: "opdeling" }, el("h4", { tekst: "Lån i boligen" }), ...kort, el("div", { class: "opdeling__knapper" }, tilfoej));
}

function laanSvar(l, b) {
  const ned = l.type === "nedsparing";  // 014d: et tillægslån er et fastforrentet lån med et optagelsesår
  const ny = ned || l.type === "tillaeg";
  // 014h: et tillægslån i en andel er et banklån
  return { id: l.id, type: l.type === "tillaeg" ? (b?.type === "andel" ? "bank" : "fast") : l.type, restgaeld: ned ? 0 : beloeb(l.restgaeld),
    rente_pct: beloeb(l.rente_pct), bidrag_pct: beloeb(l.bidrag_pct) ?? 0,
    restloebetid_aar: ned ? null : beloeb(l.restloebetid_aar), afdragsfri_til_aar: ned ? null : beloeb(l.afdragsfri_til_aar),
    ...(ny ? { optaget_aar: beloeb(l.optaget_aar), provenu_i_plan: l.provenu_i_plan !== false } : {}),
    ...(ned ? { udbetaling_aar: beloeb(l.udbetaling_aar), udbetaling_antal_aar: beloeb(l.udbetaling_antal_aar) } : {}),
    // 014i: omlægning af et realkreditlån
    ...(["fast", "variabel"].includes(l.type) && beloeb(l.omlaegning_aar) != null ? { omlaegning_aar: beloeb(l.omlaegning_aar),
      omlaegning_loebetid_aar: beloeb(l.omlaegning_loebetid_aar), omlaegning_afdragsfri_aar: beloeb(l.omlaegning_afdragsfri_aar) ?? 0 } : {}) };
}

function boligSvar(b) {
  const valgfri = (navn) => beloeb(b[navn]);
  return { id: b.id, type: b.type, anvendelse: b.anvendelse, navn: boligtitel(b),  // advarslerne nævner boligen ved navn
    ejendomsvaerdi: beloeb(b.ejendomsvaerdi), grundvaerdi: beloeb(b.grundvaerdi) ?? 0, kommune: b.kommune?.trim() || "",
    erhvervet_senest_1998: !!b.erhvervet_senest_1998,
    ejerandel_pct: beloeb(b.ejerandel_pct) ?? 100, ejerandel_partner_pct: fuldPartner() ? beloeb(b.ejerandel_partner_pct) ?? 0 : 0,
    vaerdi: valgfri("vaerdi"), skatterabat: valgfri("skatterabat"), indefrysning_aar: valgfri("indefrysning_aar"),
    indefrosset_gaeld: valgfri("indefrosset_gaeld"), laan: (b.laan ?? []).map((l) => laanSvar(l, b)),
    indefrosset_gaeld_gammel: valgfri("indefrosset_gaeld_gammel"), pensionistlaan_gaeld: valgfri("pensionistlaan_gaeld"),  // 014k
    pensionistlaan: !!b.pensionistlaan, indefrysning_stop_aar: valgfri("indefrysning_stop_aar"),
    prioritetstilbud: valgfri("prioritet_rente_pct") == null ? null : { rente_pct: valgfri("prioritet_rente_pct"),  // 014i
      loebetid_aar: valgfri("prioritet_loebetid_aar"), afdragsfri_aar: valgfri("prioritet_afdragsfri_aar") ?? 0,
      gebyr: valgfri("prioritet_gebyr") ?? 0 },
    // 014g: land og valuta; Danmark sender kun landet
    // 014c: salg og køb
    salgsaar: valgfri("salgsaar"), salgspris: valgfri("salgspris"), salgsomkostninger: valgfri("salgsomkostninger"),
    provenu_i_plan: b.provenu_i_plan !== false,
    husleje_maaned: b.type === "leje" || b.efter === "leje" ? valgfri("husleje_maaned") : null,
    areal_m2: b.type === "leje" || b.efter === "leje" ? valgfri("areal_m2") : null,  // 014f
    boligafgift_maaned: b.type === "andel" ? valgfri("boligafgift_maaned") : null,  // 014h
    koebsaar: valgfri("koebsaar"), koebspris: valgfri("koebspris"),
    land: b.land ?? "DK", ...(udland(b) ? { valuta: b.valuta, taxeringsvaerdi: valgfri("taxeringsvaerdi"),
      lokal_skat_aar: valgfri("lokal_skat_aar"), dbo_fritaget: !!b.dbo_fritaget,
      laen: b.land === "SE" ? (b.laen || null) : null } : {}) };
}

/* Feature 042: en ratepension delt op i 2–3 forløb, hvert med andel (%), start og antal år. Kernen udfolder dem
   til ordninger "<id>#n" og validerer § 11 A for hvert; fejl vises ved forløbets felt. */
const MAKS_FORLOEB = 3;
function opdelingFelt(o) {
  const tegnIgen = (fokus) => { tegnOrdninger(); $(fokus)?.focus(); };
  const hjaelpId = `${o.id}-opdeling-hjaelp`;
  // Rationalet (042a): udjævningen flytter forbruget, men skat og tillæg følger udbetalingsåret.
  const hvorfor = el("details", { class: "laes" }, el("summary", { tekst: "Hvorfor dele op?" }),
    el("p", { tekst: "Skat og pensionstillæg regnes af det, der udbetales i året, ikke af det, du bruger. Det faste "
      + "beløb fordeler dit forbrug, men flytter ikke skatten. Med flere forløb styrer du, hvornår pengene udbetales:" }),
    el("ul", {},
      el("li", { tekst: "Mange penge før folkepensionen, hvor der ikke er noget pensionstillæg at miste, og mindre bagefter." }),
      el("li", { tekst: "En pause, hvor du lever af aldersopsparing, kapitalpension eller anden opsparing, mens "
        + "ratepensionen ikke nedsætter dit pensionstillæg og din ældrecheck." }),
      el("li", { tekst: "Uden om år med løn eller andre store indtægter, så mindre kommer over mellemskattegrænsen." }),
      el("li", { tekst: "Et ekstra løft i nogle år, hvor forløbene overlapper, oven i et langt forløb." })),
    el("p", { tekst: "Om det giver mere, ser du på det faste beløb, når du flytter forløbene, også på tidslinjen. "
      + "For mange giver det kun lidt, fordi det faste beløb allerede er jævnt." }));
  const hjaelp = el("p", { class: "felt__hjaelp", id: hjaelpId,
    tekst: "En stor ratepension kan deles i op til tre forløb med hver sin start og varighed: efter hinanden, med pause "
      + "eller oven i hinanden. Hvert forløb skal vare mindst 10 år. Spørg dit pensionsselskab, om de kan dele den." });
  if (!o.opdeling?.length) {
    const knap = el("button", { type: "button", class: "knap knap--sekundaer", id: `${o.id}-del-op`, "aria-describedby": hjaelpId,
      tekst: "Del op i flere forløb" });
    knap.addEventListener("click", () => {
      const start = beloeb(o.udbetaling_start_alder) || 65, aar = beloeb(o.udbetaling_aar) || 10;
      o.opdeling = [{ andel_pct: 50, udbetaling_start_alder: start, udbetaling_aar: aar },
                    { andel_pct: 50, udbetaling_start_alder: start + aar, udbetaling_aar: 10 }];
      tegnIgen(`#${o.id}-1-andel_pct`);
    });
    return el("div", { class: "felt opdeling", "data-felt": `ordninger[${o.id}].opdeling` }, knap, hjaelp, hvorfor);
  }
  const sum = el("p", { class: "opdeling__sum", "aria-live": "polite" });
  const visSum = () => {
    const i_alt = o.opdeling.reduce((t, d) => t + (beloeb(d.andel_pct) || 0), 0);
    sum.textContent = `I alt ${decimal(i_alt)} % af saldoen${Math.abs(i_alt - 100) > 0.01 ? " – skal være 100 %" : ""}.`;
  };
  const forloeb = o.opdeling.map((d, i) => {
    const nr = i + 1, del = `${o.id}#${nr}`;
    const felt = (navn, label, enhed) => {
      const id = `${o.id}-${nr}-${navn}`;
      const input = el("input", { id, inputmode: "numeric", value: d[navn] ?? "" });
      input.addEventListener("input", () => { d[navn] = input.value; if (navn === "andel_pct") visSum(); });
      const dataFelt = navn === "andel_pct" ? `ordninger[${o.id}].opdeling` : `ordninger[${del}].${navn}`;
      return el("div", { class: "felt", "data-felt": dataFelt }, el("label", { for: id, tekst: `${label} (${enhed})` }), input);
    };
    const fjern = o.opdeling.length > 2 ? el("button", { type: "button", class: "knap knap--tekst", tekst: "Fjern forløb",
      "aria-label": `Fjern forløb ${nr}` }) : null;
    fjern?.addEventListener("click", () => { o.opdeling.splice(i, 1); tegnIgen(`#${o.id}-1-andel_pct`); });
    return el("fieldset", { class: "opdeling__forloeb", "data-forloeb": String(nr) },
      el("legend", { tekst: `Forløb ${nr}` }),
      felt("andel_pct", "Andel", "%"), felt("udbetaling_start_alder", "Starter", "alder"),
      felt("udbetaling_aar", "Udbetales over", "antal år"), fjern);
  });
  const knapper = [];
  if (o.opdeling.length < MAKS_FORLOEB) {
    const tilfoej = el("button", { type: "button", class: "knap knap--sekundaer", tekst: "Tilføj forløb" });
    tilfoej.addEventListener("click", () => {
      const sidste = o.opdeling.at(-1);
      o.opdeling.push({ andel_pct: 0, udbetaling_start_alder: (beloeb(sidste.udbetaling_start_alder) || 65) + (beloeb(sidste.udbetaling_aar) || 10),
        udbetaling_aar: 10 });
      tegnIgen(`#${o.id}-${o.opdeling.length}-andel_pct`);
    });
    knapper.push(tilfoej);
  }
  const saml = el("button", { type: "button", class: "knap knap--tekst", id: `${o.id}-saml`, tekst: "Saml igen" });
  saml.addEventListener("click", () => {
    const foerste = o.opdeling[0];
    o.udbetaling_start_alder = foerste.udbetaling_start_alder;
    o.udbetaling_aar = foerste.udbetaling_aar;
    o.opdeling = [];
    tegnIgen(`#${o.id}-del-op`);
  });
  knapper.push(saml);
  visSum();
  return el("div", { class: "opdeling", "data-felt": `ordninger[${o.id}].opdeling` },
    el("h4", { tekst: "Delt op i forløb" }), hjaelp, hvorfor, ...forloeb, sum, el("div", { class: "opdeling__knapper" }, knapper));
}

// PBL § 8 og § 11 A: fristen regnes fra ordningens pensionsudbetalingsalder, ikke fra den valgte start.
const RATE_HJAELP = "Mindst 10 år. Sidste rate skal udbetales senest 30 år efter, at du tidligst kan få pengene fra "
  + "ordningen (fx som 90-årig, hvis det er fra 60 år). Starter du senere, bliver der færre år.";
const OMLAEGNING = new Set(["ratepension", "livsvarig"]);
const LOENTYPER = new Set(["ratepension", "livsvarig", "aldersopsparing"]);  // kan få pension fra lønnen (017c)

function loenFelt(o) {
  const id = `${o.id}-fra-loen`;
  const boks = el("input", { type: "checkbox", id, checked: o.fra_loen !== false, "aria-describedby": `${id}-hjaelp` });
  boks.addEventListener("change", () => { o.fra_loen = boks.checked; });
  return el("div", { class: "felt", "data-felt": `ordninger[${o.id}].fra_loen` },
    el("label", { class: "valg", for: id }, boks, " Indbetales via din løn"),
    el("p", { class: "felt__hjaelp", id: `${id}-hjaelp`, tekst: "Bruges, hvis du har skrevet pensionsprocenter ved lønnen. Så fordeler vi pengene efter indbetalingerne ovenfor." }));
}  // kapitalpension omlagt: ingen buffer
const UDBETALINGSFORMER = {
  engangs: "Som ét beløb",
  portioner: "I portioner over flere år",
  ratepension: "Omlæg til ratepension",
  livsvarig: "Omlæg til livrente",
};

function kapitalFelter(o) {
  // Kapitalpensionens muligheder (feature 009): udbetalingsform, antal år og betalt afgift.
  o.udbetalingsform = o.udbetalingsform || "engangs";
  const formId = `${o.id}-udbetalingsform`;
  const aarId = `${o.id}-udbetaling_aar`;
  const afgiftId = `${o.id}-afgift_betalt`;
  const vaelger = el("select", { id: formId, "aria-describedby": `${formId}-hjaelp` },
    ...Object.entries(UDBETALINGSFORMER).map(([v, tekst]) => el("option", { value: v, selected: o.udbetalingsform === v, tekst })));
  const aar = el("input", { id: aarId, inputmode: "numeric", value: o.udbetaling_aar ?? "", "aria-describedby": `${aarId}-hjaelp` });
  const aarHjaelp = el("p", { class: "felt__hjaelp", id: `${aarId}-hjaelp` });
  const aarFelt = el("div", { class: "felt", "data-felt": `ordninger[${o.id}].udbetaling_aar` },
    el("label", { for: aarId, tekst: "Over hvor mange år?" }), aar, aarHjaelp);
  const formHjaelp = el("p", { class: "felt__hjaelp", id: `${formId}-hjaelp` });
  const afgift = el("input", { type: "checkbox", id: afgiftId, checked: !!o.afgift_betalt, "aria-describedby": `${afgiftId}-hjaelp` });
  const opdaterFelter = () => {
    const form = o.udbetalingsform;
    aarFelt.hidden = !["portioner", "ratepension"].includes(form);
    aarHjaelp.textContent = form === "ratepension"
      ? `${RATE_HJAELP} Udbetalingen beskattes som personlig indkomst og nedsætter pensionstillægget.`
      : "Mindst 2. Den sidste portion skal udbetales senest 20 år efter, at du tidligst kan få pengene.";
    formHjaelp.textContent = {
      engangs: "Der betales 40 % afgift, og beløbet påvirker ikke dit pensionstillæg.",
      portioner: "Hver portion beskattes med 40 % afgift. Resten bliver i pensionen, hvor afkastet beskattes lavt (15,3 %).",
      ratepension: "Kræver en overførsel, som du aftaler med dit pensionsselskab, før udbetalingen begynder.",
      livsvarig: "Kræver en overførsel, som du aftaler med dit pensionsselskab, før udbetalingen begynder.",
    }[form];
    for (const opt of vaelger.options) opt.disabled = o.afgift_betalt && ["ratepension", "livsvarig"].includes(opt.value);
    $$(`#${o.id}-i_buffer`).forEach((b) => (b.closest(".felt").hidden = OMLAEGNING.has(form)));
  };
  vaelger.addEventListener("change", () => {
    o.udbetalingsform = vaelger.value;
    if (o.udbetalingsform === "portioner" && !(o.udbetaling_aar >= 2)) o.udbetaling_aar = 5;
    if (o.udbetalingsform === "ratepension" && !(o.udbetaling_aar >= 10)) o.udbetaling_aar = 10;
    aar.value = o.udbetaling_aar ?? "";
    opdaterFelter();
  });
  aar.addEventListener("input", () => { o.udbetaling_aar = aar.value; });
  afgift.addEventListener("change", () => {
    o.afgift_betalt = afgift.checked;
    if (o.afgift_betalt && ["ratepension", "livsvarig"].includes(o.udbetalingsform)) { o.udbetalingsform = "engangs"; vaelger.value = "engangs"; }
    opdaterFelter();
  });
  opdaterFelter();  // synkront: kortet vises færdigt, uden at layoutet flytter sig bagefter
  return [
    el("div", { class: "felt", "data-felt": `ordninger[${o.id}].udbetalingsform` },
      el("label", { for: formId, tekst: "Hvordan vil du have den udbetalt?" }), vaelger, formHjaelp),
    aarFelt,
    el("div", { class: "felt", "data-felt": `ordninger[${o.id}].afgift_betalt` },
      el("label", { class: "valg", for: afgiftId }, afgift, " Afgiften er allerede betalt"),
      el("p", { class: "felt__hjaelp", id: `${afgiftId}-hjaelp`, tekst: "Fx hvis kapitalpensionen blev omlagt i 2013 eller 2014 mod 37,3 % afgift. Så er udbetalingen skattefri." })),
  ];
}


function bufferFelt(o) {
  // Engangsbeløb som buffer (feature 007, US2): fordeles i det faste beløb eller udbetales direkte.
  const id = `${o.id}-i_buffer`;
  const boks = el("input", { type: "checkbox", id, checked: o.i_buffer !== false, "aria-describedby": `${id}-hjaelp` });
  boks.addEventListener("change", () => { o.i_buffer = boks.checked; });
  return el("div", { class: "felt", "data-felt": `ordninger[${o.id}].i_buffer`, hidden: OMLAEGNING.has(o.udbetalingsform) },
    el("label", { class: "valg", for: id }, boks, " Brug som buffer"),
    el("p", { class: "felt__hjaelp", id: `${id}-hjaelp`, tekst: "Beløbet fordeles over årene i dit faste månedsbeløb. Slår du det fra, får du hele beløbet udbetalt det år." }));
}

function efterlevendeFelt(o) {
  // 022: livrentens dækning til efterladte står i aftalen, ikke i loven (research R9). Tomt = stopper ved død.
  const felt = (navn, kerne, label, hjaelp) => {
    const id = `${o.id}-${navn}`;
    const input = el("input", { id, inputmode: "numeric", value: o[navn] ?? "", placeholder: navn === "efterlevende_pct" ? "0" : "livet ud",
      "aria-describedby": `${id}-hjaelp` });
    input.addEventListener("input", () => { o[navn] = input.value; });
    return el("div", { class: "felt", "data-felt": `ordninger[${o.id}].efterlevende.${kerne}` },
      el("label", { for: id, tekst: label }), input, el("p", { class: "felt__hjaelp", id: `${id}-hjaelp`, tekst: hjaelp }));
  };
  return el("div", { class: "ordning__felter" },
    felt("efterlevende_pct", "procent", "Til din efterladte ved død (%)", "Står i din aftale. Tomt, hvis livrenten stopper, når du dør."),
    felt("efterlevende_aar", "aar", "I antal år", "Tomt, hvis den fortsætter livet ud."));
}

function ordningSvar(o) {
  return {
    id: o.id, type: o.type, saldo: beloeb(o.saldo), aarlig_indbetaling: beloeb(o.aarlig_indbetaling) ?? 0,
    udbetaling_start_alder: beloeb(o.udbetaling_start_alder),
    udbetaling_aar: o.type === "ratepension" || (o.type === "kapitalpension" && ["portioner", "ratepension"].includes(o.udbetalingsform))
      ? beloeb(o.udbetaling_aar) : null,
    udbetalingsform: o.type === "kapitalpension" ? (o.udbetalingsform || "engangs") : "engangs",
    afgift_betalt: o.type === "kapitalpension" && !!o.afgift_betalt,
    oprettet: OPRETTET[o.oprettet].dato,
    tidligste_udbetalingsalder: o.tidligste_udbetalingsalder ?? null,
    i_buffer: o.i_buffer !== false,
    fra_loen: LOENTYPER.has(o.type) && o.fra_loen !== false,
    efterlevende: o.type === "livsvarig" && beloeb(o.efterlevende_pct) > 0  // 022
      ? { procent: beloeb(o.efterlevende_pct), aar: beloeb(o.efterlevende_aar) ?? null } : null,
    opdeling: o.type === "ratepension" && o.opdeling?.length  // 042
      ? o.opdeling.map((d) => ({ andel_pct: beloeb(d.andel_pct), udbetaling_start_alder: beloeb(d.udbetaling_start_alder),
        udbetaling_aar: beloeb(d.udbetaling_aar) }))
      : [],
  };
}

// 037: partnerens egen fordeling, eget afkast og eget grundlag. Første gang en kopi af dine (fladt), derefter
// hver for sig. Inflationen er husstandens (dine antagelser).
function partnerAntagelser(forrige) {
  return structuredClone(forrige?.person?.partner?.antagelser
    ?? { afkast_efter_pal: +$("#afkast").value / 100, beregningsgrundlag: tilstand.grundlag, forbrugsprofil: [] });
}

// 040: planens slutning og penge tilbage. Standardalderen sendes som null (som før 040: livrentens horisont).
const STANDARD_SLUT = 90;
// Talfeltet (2026-12-01): tomt betyder standarden. Andre værdier valideres af kernen ved feltet.
const slutAlder = (v) => {
  const tekst = String(v ?? "").trim();
  if (tekst === "" || +tekst === STANDARD_SLUT) return null;
  return Number.isInteger(+tekst) ? +tekst : tekst;
};
function slutSvar(pre = "") {
  return { plan_slut_alder: slutAlder($(`#${pre}plan-slut`).value), rest_ved_plan_slut: beloeb($(`#${pre}rest-slut`).value) ?? 0 };
}
function saetSlutFelter(pre, a) {
  const alder = a?.plan_slut_alder ?? STANDARD_SLUT;
  $(`#${pre}plan-slut`).value = alder;
  $(`#${pre}rest-slut`).value = a?.rest_ved_plan_slut ? kr(a.rest_ved_plan_slut) : "";
}

// Valg, der ikke står i guiden (fordelingen, partnerens antagelser): fra en åbnet fil, ellers fra resultatet,
// når guiden står i datapanelet ("Opdater"). En ny beregning fra guiden starter forfra.
const forrigeValg = () => tilstand.gemteValg ?? (tilstand.panel ? tilstand.aktuelleSvar : null);

function partnerSvar(forrige = null) {
  if (!erPar()) return null;
  const foedselsdato = $(fuldPartner() ? "#p-foedselsdato" : "#partner-foedselsdato").value;
  if (!fuldPartner()) return { foedselsdato, oevrig_indkomst_aar: beloeb($("#partner-indkomst").value) ?? 0 };
  return { foedselsdato, antagelser: { ...partnerAntagelser(forrige), ...slutSvar("p-") }, profil: {
    ordninger: tilstand.partnerOrdninger.map(ordningSvar),
    atp_aarlig: beloeb($("#p-atp").value) || null,
    folkekirkemedlem: $("#p-folkekirke").checked,
    folkepension_opsaettelse_aar: +$("#p-opsaettelse").value,
    opsparing: opsparingSvar("p-"),
    loen: loenSvar("p-"),
  } };
}

/* Procent som andel: "4,5" og "4.5 %" → 0,045 (feature 017c). */
function andel(tekst) {
  const renset = String(tekst ?? "").replace(/\s|%/g, "").replace(",", ".");
  return renset === "" ? 0 : Number(renset) / 100;
}

/* Løn (feature 017 og 017c): bruttoløn pr. måned og pensionsprocenter som på lønsedlen. Uden løn og
   deltidsløn sendes ingen løn. */
function loenSvar(pre = "") {
  const maaned = beloeb($(`#${pre}loen-maaned`).value) ?? 0;
  const deltid = pre ? 0 : beloeb($("#deltid-loen").value) ?? 0;
  if (!maaned && !deltid) return null;
  return {
    aarlig: maaned * 12, stop_alder: beloeb($(`#${pre}stop-alder`).value) || null,
    deltid_aarlig: deltid, deltid_til_alder: pre ? null : beloeb($("#deltid-til").value) || null,
    pension_eget: andel($(`#${pre}pension-eget`).value), pension_firma: andel($(`#${pre}pension-firma`).value),
  };
}

/* Rapportens indbetaling ved lønsedlens procenter (017c): et tjek, ikke et svar. */
function tegnPensionsRapport(pre = "") {
  const m = tilstand.rapportIndbetaling?.[pre];
  const tekst = $(`#${pre}pension-rapport`);
  tekst.hidden = !m;
  if (!m) return;
  const loen = beloeb($(`#${pre}loen-maaned`).value);
  tekst.textContent = ` Din PensionsInfo-rapport viser ca. ${kr(m)} kr. om måneden i alt`
    + (loen ? ` (ca. ${decimal(+(m / loen * 100).toFixed(1))} % af lønnen).` : ".");
}

/* Opsparing uden for pension (feature 013 og 013b): bank, frit depot og aktiesparekonto pr. person. */
/* Opsparingstrinnet (review 2026-11-24): felter med data-naar vises først, når de er relevante: gevinst og
   afkrydsning, når der er et beløb, og indskud på aktiesparekontoen, når der er løn. */
function opdaterOpsparing() {
  const har = (id) => (beloeb($("#" + id)?.value) ?? 0) > 0;
  const loen = har("loen-maaned");
  const relevant = {
    bank: har("bank"), depot: har("depot"), ask: har("ask") || (loen && har("ask-indskud")), loen,
    "p-bank": har("p-bank"), "p-depot": har("p-depot"), "p-ask": har("p-ask"),
  };
  $$("[data-naar]").forEach((f) => { f.hidden = !relevant[f.dataset.naar]; });
}

function opsparingSvar(pre = "") {
  const svar = [];
  const iPlan = (type) => $(`#${pre}${type}-i-plan`).checked;
  const bank = beloeb($(`#${pre}bank`).value);
  if (bank) svar.push({ id: `${pre}bank`, type: "bank", saldo: bank, i_plan: iPlan("bank") });
  const depot = beloeb($(`#${pre}depot`).value);
  if (depot) svar.push({ id: `${pre}depot`, type: "depot", saldo: depot, i_plan: iPlan("depot"),
    urealiseret_gevinst: beloeb($(`#${pre}depot-gevinst`).value) });
  const ask = beloeb($(`#${pre}ask`).value);
  // Uden løn er feltet skjult, og en gemt værdi i det sendes ikke (review 2026-11-24).
  const indskud = pre || $("#ask-indskud").closest(".felt").hidden ? null : beloeb($("#ask-indskud").value);
  if (ask || indskud) svar.push({ id: `${pre}ask`, type: "ask", saldo: ask || 0, i_plan: iPlan("ask"), aarligt_indskud: indskud || 0 });
  return svar;
}

function guideSvar() {
  const forrige = forrigeValg();
  return {
    person: {
      foedselsdato: $("#foedselsdato").value,
      civilstand: $("input[name=civilstand]:checked").value,
      kommune: $("#kommune").value.trim(),
      folkekirkemedlem: $("#folkekirke").checked,
      likvid_formue: erPar() && !fuldPartner() ? beloeb($("#partner-formue").value) ?? 0 : 0,  // partnerens, ved overslag
      opsparing: opsparingSvar(),
      loen: loenSvar(),
      atp_aarlig: beloeb($("#atp").value) || null,  // tomt eller 0: ATP's gennemsnit (kernens fallback)
      partner: partnerSvar(forrige),
    },
    ordninger: tilstand.ordninger.map(ordningSvar),
    boliger: tilstand.boliger.map(boligSvar),  // 014a
    antagelser: {
      afkast_efter_pal: +$("#afkast").value / 100,
      inflation: +$("#inflation").value / 100,
      folkepension_opsaettelse_aar: +$("#opsaettelse").value,
      beregningsgrundlag: tilstand.grundlag,  // 035
      ...slutSvar(),  // 040
      ...(forrige?.antagelser?.forbrugsprofil ? { forbrugsprofil: structuredClone(forrige.antagelser.forbrugsprofil) } : {}),
      ...boligprisSvar(forrige),  // 014e
      afkast_angivet: $("#afkast-angivet").checked,  // 035c
    },
  };
}

/* ── Indlæsning af PensionsInfo-rapport (feature 003) ──────────────────── */
async function aflaesPdf(hvem = "dig") {
  ryd();
  const pre = hvem === "partner" ? "p-" : "";
  const felt = `${pre}pdf`;
  const status = $(`#${pre}pdf-status`);
  const fil = $(`#${pre}pdf-fil`).files[0];
  if (!fil) { visFejl(felt, "Vælg rapporten først."); return; }
  if (fil.size > MAKS_PDF_BYTES) { visFejl(felt, `Filen er for stor. Den må højst fylde ${MAKS_PDF_BYTES / 1024 / 1024} MB.`); return; }
  const input = $(`#${pre}pdf-fil`);
  input.disabled = true;  // aflæsningen starter, når filen er valgt; ingen ny fil imens
  status.textContent = "Aflæser rapporten …";
  try {
    const svar = await kald("pdf", await fil.arrayBuffer());
    if (!svar.ok) {
      status.textContent = "";
      visFejl(svar.fejl.felt && svar.fejl.felt !== "pdf" ? svar.fejl.felt : felt, svar.fejl.besked);
      return;
    }
    udfyldFraRapport(svar.data, hvem);
  } catch {
    status.textContent = "";
    visFejl(felt, "Rapporten kunne ikke aflæses. Prøv igen, eller indtast oplysningerne selv.");
  } finally {
    input.disabled = false;
  }
}

function udfyldFraRapport(d, hvem = "dig") {
  const partner = hvem === "partner";
  if (d.person.foedselsdato) $(partner ? "#p-foedselsdato" : "#foedselsdato").value = d.person.foedselsdato;
  if (d.atp_aarlig) $(partner ? "#p-atp" : "#atp").value = kr(d.atp_aarlig);
  const liste = d.ordninger.map((o) => ({
    id: partner ? `p${tilstand.naestePid++}` : `o${tilstand.naesteId++}`, type: o.type,
    saldo: o.saldo === null ? "" : kr(o.saldo), aarlig_indbetaling: o.aarlig_indbetaling === null ? "" : kr(o.aarlig_indbetaling),
    udbetaling_start_alder: o.udbetaling_start_alder ?? "", udbetaling_aar: o.udbetaling_aar ?? 10,
    oprettet: o.oprettet, kilde: o.kilde, usikkerheder: o.usikkerheder,
    tidligste_udbetalingsalder: o.tidligste_udbetalingsalder,
    afgift_betalt: !!o.afgift_betalt, fra_loen: o.fra_loen,
  }));
  if (partner) tilstand.partnerOrdninger = liste; else tilstand.ordninger = liste;
  tilstand[partner ? "partnerForsikringer" : "forsikringer"] = d.forsikringer || [];
  tegnOrdninger();
  tilstand.rapportIndbetaling = { ...tilstand.rapportIndbetaling, [partner ? "p-" : ""]: d.indbetaling_maaned };
  tegnPensionsRapport(partner ? "p-" : "");
  const n = d.ordninger.length;
  const usikre = d.ordninger.filter((o) => o.usikkerheder.length).length;
  const hvor = partner ? "nedenfor" : "i trin 2";
  $(partner ? "#p-pdf-status" : "#pdf-status").replaceChildren(...[
    el("p", { tekst: `Vi har aflæst ${n === 1 ? "én ordning" : `${n} ordninger`}${d.atp_aarlig ? (partner ? " og din partners ATP" : " og din ATP") : ""}. `
      + (usikre ? `Tjek tallene ${hvor} – især ved ≈.` : `Tjek tallene ${hvor}.`) }),
    d.bemaerkninger.length ? el("ul", {}, d.bemaerkninger.map((b) => el("li", { tekst: b }))) : null,
  ].filter(Boolean));
}

/* ── Beregning ─────────────────────────────────────────────────────────── */
async function hentBeregning(svar) {
  const r = await kald("beregn", JSON.stringify(svar), idag());
  return r.ok ? { visning: r.data } : { fejl: r.fejl };
}

async function beregnFraGuide() {
  const knap = $("#naeste");
  knap.disabled = true; knap.textContent = "Regner …";
  try {
    const svar = guideSvar();
    const { fejl, visning } = await hentBeregning(svar);
    if (fejl) { visFejl(fejl.felt, fejl.besked); return; }
    tilstand.mineSvar = structuredClone(svar);
    tilstand.aktuelleSvar = structuredClone(svar);
    tilstand.gemteValg = null;
    tilstand.forbrugStart = null;
    tilstand.sidsteGyldige = structuredClone(svar);
    tilstand.forrigeHovedtal = null;
    visResultat(visning);
  } catch {
    const boks = $("#fejlboks");
    boks.textContent = "Beregningen kunne ikke gennemføres lige nu. Prøv igen om lidt.";
    boks.hidden = false;
  } finally {
    knap.disabled = false; knap.textContent = tilstand.trin === 5 ? "Se min pension" : "Næste →";
  }
}

let ventetimer = null;
function genberegn(raekkeId = null) {
  clearTimeout(ventetimer);
  ventetimer = setTimeout(async () => {
    $$(".tl-fejl").forEach((p) => p.remove());
    try {
      const { fejl, visning } = await hentBeregning(tilstand.aktuelleSvar);
      if (fejl) {
        tilstand.soegIgen = false;
        tilstand.aktuelleSvar = structuredClone(tilstand.sidsteGyldige);
        synkroniserFormular();
        tegnSkydere();
        tegnTidslinje(tilstand.v);
        if (tilstand.v?.boliger) tegnBoligPanel(tilstand.v);  // 014c: salgsåret tilbage
        const raekke = raekkeId && ($(`.tl-raekke[data-id="${raekkeId}"]`) || $(`.bolig-salg[data-bolig="${raekkeId}"]`));
        const besked = `${fejl.besked}. Vi har sat skyderen tilbage.`;
        if (raekke) raekke.append(el("p", { class: "tl-fejl", role: "alert", tekst: besked }));
        else $("#hovedtal-aendring").textContent = besked;
        return;
      }
      tilstand.sidsteGyldige = structuredClone(tilstand.aktuelleSvar);
      tilstand.forrigeHovedtal = +$("#hovedtal").dataset.vaerdi;
      visResultat(visning, false);
      if (tilstand.soegIgen) { tilstand.soegIgen = false; findBedstePlanAutomatisk(); }  // 033
    } catch {
      $("#hovedtal-aendring").textContent = "Kunne ikke regne forfra lige nu.";
    }
  }, 300);
}

/* ── Resultat ──────────────────────────────────────────────────────────── */
function advarselEl(a, klasse = "advarsel") {
  return el("li", { class: klasse },
    el("span", { class: "ikon", "aria-hidden": "true", tekst: a.ikon }),
    el("div", {}, el("strong", { tekst: a.titel }), el("span", { class: "sr-only", tekst: a.ikon === "!" ? " (advarsel) " : " (forudsætning) " }), el("span", { tekst: ` ${a.besked}` })));
}

/* Feature 020b: dagens eller årets kroner. Kernen leverer realfaktoren; her divideres kun med den. */
function gemtKroner() {
  try { return localStorage.getItem("beloebsvisning") === "aarets" ? "aarets" : "dagens"; } catch { return "dagens"; }
}
const kronerTekst = (stort = false) => (tilstand.kroner === "aarets" ? (stort ? "I årets kroner" : "i årets kroner") : (stort ? "I dagens kroner" : "i dagens kroner"));

function iValgteKroner(v) {
  if (tilstand.kroner !== "aarets") return v;
  const f = v.graf.realfaktor;
  const del = (arr) => arr && arr.map((x, i) => (x === null ? null : x / f[i]));
  const graf = { ...v.graf, serier: v.graf.serier.map((s) => ({ ...s, vaerdier: del(s.vaerdier) })), jaevn: del(v.graf.jaevn),
    buffer: del(v.graf.buffer), skat_buffer: del(v.graf.skat_buffer), fra_buffer: del(v.graf.fra_buffer), buffer_ind: del(v.graf.buffer_ind),
    til_side: v.graf.til_side && v.graf.til_side.map((t, i) => t && { buffer: t.buffer / f[i], skat: t.skat / f[i], indskud: t.indskud / f[i] }), engangs: v.graf.engangs.map((e) => ({ ...e, netto_real: e.netto })) };
  const formue = v.formue && { ...v.formue, i_plan: v.formue.i_plan.map((x, i) => x / v.formue.realfaktor[i]),
    uden_for_plan: v.formue.uden_for_plan.map((x, i) => x / v.formue.realfaktor[i]) };
  if (formue) formue.rest = formue.i_plan.at(-1) + formue.uden_for_plan.at(-1);
  return { ...v, graf, formue };
}

function tegnGraf(v) {
  v = iValgteKroner(v);
  $("#kroner-tekst").textContent = kronerTekst();
  $$(".kroner-stort").forEach((s) => (s.textContent = kronerTekst(true)));
  const serier = v.graf.serier;
  // Første linje forklarer den øverste graf, anden linje buffergrafen (hvis den vises).
  const farve = (stil, tekst) => el("li", {}, el("i", { ...stil, "aria-hidden": "true" }), tekst);
  const farveFraBuffer = farve({ style: "background: var(--kilde-buffer)" }, BUFFER_NAVN);
  const farveTilSide = farve({ class: "skraveret" }, TIL_SIDE_NAVN);
  $("#farveforklaring").replaceChildren(el("li", { class: "forklaring-farver__titel", tekst: "Udbetaling:" }),
    ...serier.map((s) => farve({ style: `background: var(${s.farve})` }, s.titel)),
    ...(v.graf.jaevn ? [farveFraBuffer, farveTilSide, farve({ class: "linje" }, JAEVN_NAVN)] : []),
    ...spoegelseForklaring());  // 043: gemte scenarier
  tegnSpoegelseNote();
  const bufferFarver = $("#farveforklaring-buffer");
  bufferFarver.hidden = !v.graf.buffer;
  bufferFarver.replaceChildren(...(v.graf.buffer ? [el("li", { class: "forklaring-farver__titel", tekst: "Bufferen:" }),
    farve({ style: "background: var(--kilde-engangs)" }, `${BUFFER_IND_NAVN} (engangsbeløb og opsparing)`),
    farveFraBuffer.cloneNode(true), farveTilSide.cloneNode(true),
    farve({ class: "linje linje--saldo" }, BUFFER_SALDO_NAVN)] : []));
  const forklaring = $("#jaevn-forklaring");
  forklaring.hidden = !v.graf.jaevn;
  // Feature 027: søjlen viser, hvor pengene kommer fra – også fra bufferen. Saldoen står i grafen nedenunder.
  forklaring.textContent = "Den stiplede linje er det faste beløb, du kan bruge hver måned, hvis du selv udjævner – uden "
    + "nogensinde at låne. Når dine indtægter ikke når op til linjen, tager du resten fra din buffer (opsparing uden for "
    + "pension, fx dine engangsbeløb). Det skraverede over linjen sætter du til side i bufferen"
    + (v.graf.skat_buffer ? " eller betaler i skat af opsparingen" : "") + ". Den nederste graf viser bufferen år for år: "
    + "Op er det, der kommer ind (engangsbeløb og opsparing) eller sættes til side. Ned er det, du tager fra den. "
    + "Linjen er saldoen ved årets udgang. Den går aldrig i minus: Når bufferen er brugt op, kan beløbet først stige, "
    + "når der kommer flere penge. Derfor kan den stiplede linje gå op i trin.";
  const engangs = engangsMarkoerer(v);
  $("#graf-markeringer").replaceChildren(
    ...engangs.map((e) => el("li", {}, el("span", { class: "ikon ikon--engangs", "aria-hidden": "true", tekst: "◆" }), e.lang)),
    ...v.graf.markeringer.map((m) =>
      el("li", {}, el("span", { class: "ikon", "aria-hidden": "true", tekst: "!" }), `${m.titel}: som ${m.fra}–${m.til}-årig`)));

  // Tabelalternativ (FR-023)
  const jaevn = v.graf.jaevn;
  const hoved = el("tr", {}, el("th", { scope: "col", tekst: "Alder" }), ...serier.map((s) => el("th", { scope: "col", tekst: s.titel })),
    el("th", { scope: "col", tekst: "I alt" }), jaevn ? el("th", { scope: "col", tekst: BUFFER_NAVN }) : null,
    jaevn ? el("th", { scope: "col", tekst: `${BUFFER_IND_NAVN} (pr. år)` }) : null,
    jaevn ? el("th", { scope: "col", tekst: TIL_SIDE_NAVN }) : null, jaevn ? el("th", { scope: "col", tekst: JAEVN_NAVN }) : null,
    el("th", { scope: "col", tekst: "Engangsbeløb" }), v.graf.buffer ? el("th", { scope: "col", tekst: "Buffer" }) : null,
    v.graf.skat_buffer ? el("th", { scope: "col", tekst: "Skat af opsparing pr. md." }) : null);
  const engangsPrAlder = new Map();
  for (const e of v.graf.engangs) engangsPrAlder.set(e.alder, (engangsPrAlder.get(e.alder) || 0) + e.netto_real);
  const raekker = v.graf.aldre.map((alder, i) => el("tr", {}, el("th", { scope: "row", tekst: `${alder} år` }),
    ...serier.map((s) => el("td", { tekst: s.vaerdier[i] ? `${kr(s.vaerdier[i])} kr.` : "–" })),
    el("td", { tekst: `${kr(serier.reduce((sum, s) => sum + s.vaerdier[i], 0))} kr.` }),
    jaevn ? el("td", { tekst: v.graf.fra_buffer[i] >= 1 ? `${kr(v.graf.fra_buffer[i])} kr.` : "–" }) : null,
    jaevn ? el("td", { tekst: v.graf.buffer_ind[i] >= 1 ? `${kr(v.graf.buffer_ind[i])} kr.` : "–" }) : null,
    jaevn ? el("td", { tekst: tilSide(v.graf.til_side[i]) >= 1 ? `${kr(tilSide(v.graf.til_side[i]))} kr.` : "–" }) : null,
    jaevn ? el("td", { tekst: jaevn[i] === null ? "–" : `${kr(jaevn[i])} kr.` }) : null,
    el("td", { tekst: engangsPrAlder.has(alder) ? `${kr(engangsPrAlder.get(alder))} kr.` : "–" }),
    v.graf.buffer ? el("td", { tekst: v.graf.buffer[i] === null ? "–" : `${kr(v.graf.buffer[i])} kr.` }) : null,
    v.graf.skat_buffer ? el("td", { tekst: v.graf.skat_buffer[i] ? `${kr(v.graf.skat_buffer[i])} kr.` : "–" }) : null));
  $("#graf-tabel").replaceChildren(el("table", {}, el("caption", { class: "sr-only", tekst: `Udbetaling pr. måned efter skat ${kronerTekst()}, pr. alder og kilde` }), el("thead", {}, hoved), el("tbody", {}, raekker)));

  if (typeof Chart === "undefined") {
    $(".graf-ramme").hidden = true;
    $(".tabel-alternativ").open = true;
    return;
  }
  const data = {
    labels: v.graf.aldre.map((a) => `${a}`),
    datasets: [
      ...(jaevn ? [{ type: "line", label: JAEVN_NAVN, data: jaevn.map((x) => (x === null ? null : Math.round(x))), borderColor: css("--jaevn-linje"),
        borderDash: [6, 4], borderWidth: 3, pointRadius: 0, tension: 0, order: 0 }] : []),
      ...serier.map((s) => ({ label: s.titel, data: s.vaerdier.map((x) => Math.round(x)), backgroundColor: css(s.farve),
        borderWidth: 0, borderRadius: 2, stack: "netto", order: 1 })),
      ...(jaevn ? [{ label: BUFFER_NAVN, data: v.graf.fra_buffer.map((x) => (x === null ? null : Math.round(x))),
        backgroundColor: css("--kilde-buffer"), borderWidth: 0, borderRadius: 2, stack: "netto", order: 1 }] : []),
      ...spoegelseDatasaet(v),  // 043: gemte scenarier som linjer med stregtype og bogstav
    ],
  };
  const valg = {
    responsive: true, maintainAspectRatio: false, animation: { duration: 250 },
    plugins: {
      legend: { display: false },
      tooltip: { callbacks: { title: (t) => `${t[0].label} år`, label: (c) => ` ${c.dataset.label}: ${kr(c.raw)} kr.`,
        footer: (t) => {
          const linjer = [`I alt: ${kr(t.filter((x) => x.dataset.type !== "line").reduce((s, x) => s + (x.raw || 0), 0))} kr. om måneden`];
          const side = tilstand.graf?.$tilSideData?.[t[0].dataIndex];  // valg er fra første tegning
          if (tilSide(side) >= 1) linjer.push(`${TIL_SIDE_NAVN}: ${kr(tilSide(side))} kr.`);
          if (side?.skat >= 1) linjer.push(`Skat af opsparing: ${kr(side.skat)} kr.`);
          return linjer;
        } } },
    },
    onResize: () => requestAnimationFrame(placerBjaelker),
    // Feature 020: klik på et år åbner "Dit år".
    onClick: (_e, elementer, chart) => {
      if (!elementer.length) return;
      const alder = +chart.data.labels[elementer[0].index];
      if (tilstand.v.aar.some((a) => a.alder === alder)) visAar(alder);
    },
    scales: {
      x: { stacked: true, grid: { display: false }, title: { display: true, text: "Alder" }, ticks: { maxRotation: 0, autoSkipPadding: 8 } },
      y: { stacked: true, ticks: { callback: (x) => `${kr(x)} kr.` }, grid: { color: css("--graa-200") }, afterFit: fastYAkse },
    },
  };
  if (tilstand.graf) { tilstand.graf.$engangs = engangs; tilstand.graf.$tilSideData = v.graf.til_side; tilstand.graf.data = data; tilstand.graf.update(); }
  else {
    tilstand.graf = new Chart($("#graf"), { type: "bar", data, options: valg, plugins: [TIL_SIDE_PLUGIN, ENGANGS_PLUGIN, SPOEGELSE_PLUGIN] });
    tilstand.graf.$engangs = engangs;
    tilstand.graf.$tilSideData = v.graf.til_side;
    tilstand.graf.update();
  }
  tegnBuffergraf(v);
  tegnFormue(v);
}

/* ── Feature 008: engangsbeløb og buffer i grafen ────────────────────── */
const JAEVN_NAVN = "Fast beløb, hvis du udjævner";
const BUFFER_NAVN = "Fra din buffer";  // feature 027
const TIL_SIDE_NAVN = "Sættes til side";
const BUFFER_IND_NAVN = "Ind i bufferen";  // feature 029: engangsbeløb og opsparing
const BUFFER_SALDO_NAVN = "Saldo i bufferen";
const tilSide = (t) => (t ? t.buffer + t.indskud : 0);  // til bufferen og indskud på opsparingen (013b)
const Y_AKSE_PX = 84;  // samme y-aksebredde i begge grafer, så aldrene flugter
const fastYAkse = (skala) => { skala.width = Y_AKSE_PX; };

function engangsMarkoerer(v) {
  // Ét punkt pr. ordning; portioner (009) samles til én markør ved første portion.
  const pr = new Map();
  for (const e of v.graf.engangs) pr.set(e.ordning_id, [...(pr.get(e.ordning_id) || []), e]);
  const ca = (x) => kr(Math.round(x / 1000) * 1000);
  return [...pr.values()].map((liste) => {
    const e = liste[0];
    const o = aktivSvar()?.ordninger.find((x) => x.id === e.ordning_id);
    const navn = TYPER[e.type]?.titel ?? "Engangsbeløb";
    const titel = o ? ordningstitel(o) : navn;
    const hvor = e.i_buffer ? "→ buffer" : "→ udbetales";
    const sum = liste.reduce((s, x) => s + x.netto_real, 0);
    const farve = css(TYPER[e.type]?.farve ?? "--kilde-engangs");
    if (liste.length === 1) {
      return { alder: e.alder, farve,
        kort: `${navn} ca. ${ca(sum)} kr. ${hvor}`,  // kort tekst i grafen; præcist beløb i listen
        lang: `${titel}: ${kr(sum)} kr. som ${e.alder}-årig ${hvor}` };
    }
    const sidste = liste.at(-1).alder;
    return { alder: e.alder, farve,
      kort: `${navn} ${liste.length} portioner ca. ${ca(sum)} kr. ${hvor}`,
      lang: `${titel}: ${liste.length} portioner som ${e.alder}–${sidste}-årig, i alt ${kr(sum)} kr. ${hvor}` };
  });
}

const ENGANGS_PLUGIN = {
  // Tegner engangsbeløb som en rombe med tekst øverst i plotområdet ved udbetalingsåret. Teksterne
  // lægges i den første række, hvor de ikke overlapper en anden markør, og får en hvid kant, så de
  // kan læses oven på søjlerne. De placerede felter gemmes i chart.$engangsBokse (tests).
  id: "engangs",
  afterDatasetsDraw(chart) {
    const liste = chart.$engangs || [];
    const aldre = tilstand.v?.graf.aldre || [];
    chart.$engangsBokse = [];
    if (!liste.length) return;
    const { ctx, chartArea, scales } = chart;
    const RAEKKE_PX = 18;
    const midt = (chartArea.left + chartArea.right) / 2;
    ctx.save();
    ctx.font = "600 12px system-ui, sans-serif";
    ctx.textBaseline = "middle";
    const optaget = [];  // [{x0, x1, raekke}]
    for (const e of liste) {
      const i = aldre.indexOf(e.alder);
      if (i < 0) continue;
      const x = scales.x.getPixelForValue(i);
      const hoejre = x > midt;
      const bredde = ctx.measureText(e.kort).width + 16;  // rombe, mellemrum og tekst
      const x0 = hoejre ? x - bredde : x - 7;
      const x1 = hoejre ? x + 7 : x + bredde;
      let raekke = 0;
      while (optaget.some((o) => o.raekke === raekke && x0 < o.x1 + 6 && o.x0 < x1 + 6)) raekke += 1;
      optaget.push({ x0, x1, raekke });
      const y = chartArea.top + 10 + raekke * RAEKKE_PX;
      chart.$engangsBokse.push({ x0, x1, y0: y - RAEKKE_PX / 2, y1: y + RAEKKE_PX / 2 });
      ctx.fillStyle = e.farve;
      ctx.beginPath();
      ctx.moveTo(x, y - 6); ctx.lineTo(x + 6, y); ctx.lineTo(x, y + 6); ctx.lineTo(x - 6, y);
      ctx.closePath();
      ctx.fill();
      ctx.textAlign = hoejre ? "right" : "left";
      const tx = hoejre ? x - 10 : x + 10;
      ctx.lineWidth = 4;
      ctx.lineJoin = "round";
      ctx.strokeStyle = css("--hvid") || "#fff";
      ctx.strokeText(e.kort, tx, y);
      ctx.fillStyle = css("--petrol-900");
      ctx.fillText(e.kort, tx, y);
    }
    ctx.restore();
  },
};

const TIL_SIDE_PLUGIN = {
  // Feature 027: skraverer søjlen over den stiplede linje – det, der sættes til side (og skat af
  // opsparingen, som udjævningen ikke fordeler). Kun tegning: toppen er søjlens sum, bunden linjen.
  // Felterne gemmes i chart.$tilSide (tests).
  id: "tilSide",
  afterDatasetsDraw(chart) {
    chart.$tilSide = [];
    const linje = chart.data.datasets.find((d) => d.type === "line" && !d.$spoegelse);
    const stak = chart.data.datasets.map((d, n) => [d, n]).filter(([d]) => d.stack === "netto");
    if (!linje || !stak.length) return;
    const meta = chart.getDatasetMeta(stak.at(-1)[1]);
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.strokeStyle = "rgba(255, 255, 255, .8)";
    ctx.lineWidth = 2;
    linje.data.forEach((niveau, i) => {
      if (niveau === null || !meta.data[i]) return;
      const top = stak.reduce((sum, [d]) => sum + (d.data[i] || 0), 0);
      const y0 = Math.max(chartArea.top, scales.y.getPixelForValue(top));
      const y1 = scales.y.getPixelForValue(niveau);
      if (top - niveau < 1 || y1 - y0 < 1) return;
      const { x, width } = meta.data[i];
      const x0 = x - width / 2;
      const x1 = x + width / 2;
      chart.$tilSide.push({ i, x0, x1, y0, y1 });
      ctx.save();
      ctx.beginPath();
      ctx.rect(x0, y0, x1 - x0, y1 - y0);
      ctx.clip();
      ctx.beginPath();
      for (let d = -(y1 - y0); d < x1 - x0; d += 6) {
        ctx.moveTo(x0 + d, y1);
        ctx.lineTo(x0 + d + (y1 - y0), y0);
      }
      ctx.stroke();
      ctx.restore();
    });
    ctx.restore();
  },
};

const STRIBER = (farve) => {
  // Skravering som i forklaringen ("Sættes til side", 027) til søjler i buffergrafen.
  const c = document.createElement("canvas");
  c.width = c.height = 6;
  const g = c.getContext("2d");
  g.strokeStyle = farve;
  g.lineWidth = 1.5;
  g.beginPath(); g.moveTo(0, 6); g.lineTo(6, 0); g.moveTo(-1, 1); g.lineTo(1, -1); g.moveTo(5, 7); g.lineTo(7, 5); g.stroke();
  return g.createPattern(c, "repeat");
};

function tegnBuffergraf(v) {
  // Feature 029: bufferen pr. år i samme kolonner som søjlegrafen. Op: det, der kommer ind (engangsbeløb
  // og opsparing) og sættes til side. Ned: det, du tager fra bufferen. Linjen er saldoen ved årets udgang.
  const ramme = $("#buffergraf-ramme");
  const g = v.graf;
  if (!g.buffer || typeof Chart === "undefined") {
    ramme.hidden = true;
    return;
  }
  ramme.hidden = false;
  const aar = (x) => (x === null || x === undefined ? null : Math.round(x * 12));  // pr. måned → pr. år
  const titel = `Din buffer (opsparing uden for pension): ind, ud og saldo pr. år, ${kronerTekst()}`;
  const data = {
    labels: g.aldre.map((a) => `${a}`),
    datasets: [
      { type: "line", label: BUFFER_SALDO_NAVN, data: g.buffer.map((x) => (x === null ? null : Math.round(x))), borderColor: css("--petrol-900"),
        borderWidth: 2, pointRadius: 0, tension: 0, order: 0 },
      { label: BUFFER_IND_NAVN, data: g.buffer_ind.map((x) => (x === null ? null : Math.round(x))), backgroundColor: css("--kilde-engangs"),
        stack: "flow", order: 1 },
      { label: TIL_SIDE_NAVN, data: g.til_side.map((t) => (t ? aar(t.buffer) : null)), backgroundColor: STRIBER(css("--graa-600")),
        stack: "flow", order: 1 },
      { label: BUFFER_NAVN, data: g.fra_buffer.map((x) => (x === null ? null : -aar(x))), backgroundColor: css("--kilde-buffer"),
        stack: "flow", order: 1 },
    ],
  };
  if (tilstand.buffergraf) {
    tilstand.buffergraf.data = data;
    tilstand.buffergraf.options.plugins.title.text = titel;
    tilstand.buffergraf.update();
    return;
  }
  const valg = {
    responsive: true, maintainAspectRatio: false, animation: { duration: 250 },
    plugins: {
      legend: { display: false },
      title: { display: true, text: titel, align: "start", color: css("--petrol-900") },
      tooltip: { filter: (c) => c.raw, callbacks: { title: (t) => `${t[0].label} år`,
        label: (c) => ` ${c.dataset.label}: ${kr(Math.abs(c.raw))} kr.` } },
    },
    scales: {
      x: { stacked: true, offset: true, grid: { display: false }, ticks: { display: false } },  // samme kolonner som søjlegrafen
      y: { stacked: true, ticks: { callback: (x) => `${kr(x)} kr.`, maxTicksLimit: 5 }, grid: { color: css("--graa-200") }, afterFit: fastYAkse },
    },
  };
  tilstand.buffergraf = new Chart($("#buffergraf"), { type: "bar", data, options: valg });
}

function tegnFormue(v) {
  // Feature 013 (US4): opsparingen uden for pension år for år og restformuen.
  const f = v.formue;
  $("#formue-fold").hidden = !f;
  if (!f) return;
  $("#formue-titel").textContent = `Din opsparing uden for pension over tid: ${kr(f.rest)} kr. tilbage som ${f.rest_alder}-årig`;
  $("#formue-tabel").replaceChildren(el("table", {},
    el("caption", { class: "sr-only", tekst: "Opsparing uden for pension ved årets udgang i dagens kroner, pr. alder" }),
    el("thead", {}, el("tr", {}, ...["Alder", "Bruges i udbetalingen", "Urørt", "I alt"].map((x) => el("th", { scope: "col", tekst: x })))),
    el("tbody", {}, f.aldre.map((alder, i) => el("tr", {}, el("th", { scope: "row", tekst: `${alder} år` }),
      ...[f.i_plan[i], f.uden_for_plan[i], f.i_plan[i] + f.uden_for_plan[i]].map((x) => el("td", { tekst: `${kr(x)} kr.` })))))));
}

/* Feature 014a: panelet "Dine boliger" under grafen. Kun kernens tal, omformateret. */
function tegnBoligPanel(v) {
  const b = v.boliger;
  $("#boliger-panel").hidden = !b;
  if (!b) return;
  const slutAlder = Math.min(aktiveAntagelser()?.plan_slut_alder ?? STANDARD_SLUT, b.aldre.at(-1));
  const iSlut = Math.max(0, b.aldre.indexOf(slutAlder));
  // Fuld opdeling (produktejer 2026-12-02) i det første år med det faste beløb, ellers i dag.
  const iNu = Math.max(0, b.aldre.indexOf(v.hovedtal.fra_alder));
  const md = (x) => `${kr(x)} kr.`;
  // 014g (Princip V): fremtidige værdier og friværdier afrundes til hele tusinder; dagens (første år) står præcist.
  const mdV = (x, i) => (i > 0 ? `${kr(Math.round(x / 1000) * 1000)} kr.` : md(x));
  const fokus = document.activeElement?.dataset?.salg;
  visBoligprisValg();
  (tilstand.prisgrafer ?? []).forEach((g) => g.destroy());
  tilstand.prisgrafer = [];
  $("#boliger-liste").replaceChildren(...b.liste.map((x) => {
    const spaend = x.vaerdi_lav.some((y, i) => Math.abs(y - x.vaerdi[i]) >= 0.5);  // 014e: kun med historisk prisudvikling
    const g = tilstand.boliger.find((y) => y.id === x.id);
    const poster = x.poster.filter((p) => p.maaned.some((y) => Math.abs(y) >= 0.5));
    const i_alt = (i) => x.poster.reduce((s, p) => s + p.maaned[i], 0);
    const opdeling = [...poster.map((p) => [p.titel, md(p.maaned[iNu])]), ["Boligudgift i alt", md(i_alt(iNu))]];
    const leje = g?.type === "leje";  // 014f: en lejebolig har husleje og boligydelse, ingen friværdi
    const ydelse = b.boligydelse_maaned ?? [];
    const iYd = ydelse[iNu] > 0 ? iNu : ydelse.findIndex((y) => y > 0);
    const lejer = x.husleje_maaned.some((y) => y > 0);
    const boligydelse = lejer && iYd >= 0
      ? [[`Boligydelse som ${b.aldre[iYd]}-årig (med i dit faste beløb)`, md(ydelse[iYd])]] : [];
    const status = leje ? boligydelse : [
      [`Friværdi som ${b.aldre[iNu]}-årig, i dagens kroner`, mdV(x.frivaerdi[iNu], iNu)],
      [`Friværdi som ${slutAlder}-årig, i dagens kroner`, mdV(x.frivaerdi[iSlut], iSlut)],
      ...(spaend ? [[`Friværdi som ${slutAlder}-årig, lavt og højt bud, i dagens kroner`, `${mdV(x.frivaerdi_lav[iSlut], iSlut)} – ${mdV(x.frivaerdi_hoej[iSlut], iSlut)}`]] : []),
      ...(x.restgaeld[iNu] > 0 ? [[`Restgæld som ${b.aldre[iNu]}-årig`, md(x.restgaeld[iNu])], [`Restgæld som ${slutAlder}-årig`, md(x.restgaeld[iSlut])]] : []),
      ...(x.indefrosset_gaeld[iSlut] > 0 ? [[`Indefrosset skat som ${slutAlder}-årig`, md(x.indefrosset_gaeld[iSlut])]] : []),
      ...boligydelse,
      ...laanepengeLinje(x.laanepenge ?? [], b.aldre),
    ];
    const dl = (linjer) => el("dl", {}, linjer.flatMap(([dt, dd]) => [el("dt", { tekst: dt }), el("dd", { tekst: dd })]));
    const tabel = el("details", { class: "tabel-alternativ" }, el("summary", { tekst: "Se år for år" }),
      el("div", { class: "tabel-rul" }, el("table", {},
        el("caption", { class: "sr-only", tekst: `${boligtitel(g)}: boligudgift pr. måned og friværdi pr. alder, i dagens kroner` }),
        el("thead", {}, el("tr", {}, ...["Alder", ...poster.map((p) => p.titel), "I alt pr. md.", "Restgæld", "Friværdi",
          ...(spaend ? ["Friværdi, lavt bud", "Friværdi, højt bud"] : [])].map((t) => el("th", { scope: "col", tekst: t })))),
        el("tbody", {}, b.aldre.map((alder, i) => el("tr", {}, el("th", { scope: "row", tekst: `${alder} år` }),
          ...[...poster.map((p) => p.maaned[i]), i_alt(i), x.restgaeld[i]].map((y) => el("td", { tekst: kr(y) })),
          ...[x.frivaerdi[i], ...(spaend ? [x.frivaerdi_lav[i], x.frivaerdi_hoej[i]] : [])]
            .map((y) => el("td", { tekst: mdV(y, i).replace(" kr.", "") }))))))));
    return el("article", { class: "bolig-kort" },
      el("h4", { tekst: `${boligtitel(g)}${x.ejerandel < 1 ? ` · ejerandel ${Math.round(x.ejerandel * 100)} %` : ""}` }),
      leje ? null : prisforloebEl(x),
      el("p", { class: "felt__hjaelp", tekst: `Pr. måned som ${b.aldre[iNu]}-årig, i dagens kroner:` }), dl(opdeling), status.length ? dl(status) : null, leje ? null : salgsaarEl(x.id, g, b, slutAlder),
      ...(b.valuta?.pr_bolig?.[x.id] ? [kursEl(b.valuta, b.valuta.pr_bolig[x.id])] : []), tabel,
      ...(x.prisudvikling ? [prisudviklingEl(x.prisudvikling, boligtitel(g))] : []));
  }));
  $("#bolig-advarsler").replaceChildren(...(b.advarsler.length  // li i en ul, som de generelle (axe: listitem)
    ? [el("ul", { class: "advarsler", style: "padding:0;list-style:none;margin:0" }, b.advarsler.map((a) => advarselEl(a)))] : []));
  tegnBoliggrafer(b);
  tegnRentestress();
  tegnLaanestrategier();  // 014i
  if (fokus) $(`[data-salg="${fokus}"]`)?.focus();  // bevar fokus, når panelet tegnes igen efter et nyt salgsår
}

/* 014g: hvilket prisforløb boligen bruger, med årsagen, når historisk ikke kan bruges (ingen stille fallback),
   og en info-knap med forklaringen fra kataloget (emnet "boligpris"). */
const PRISFORLOEB_AARSAG = {
  land_uden_data: () => "Vi har kun historiske boligpriser for Danmark og Sverige, så boligen følger inflationen.",
  andelsbolig: () => "Der er ingen historiske priser for andelsboliger, så boligen følger inflationen.",
};
function prisforloebEl(x) {
  const p = x.prisforloeb;
  if (!p) return null;
  const id = `prisforloeb-info-${x.id}`;
  const tekst = p.type === "historisk" ? `Historisk for ${p.omraade_navn}` : "Følger inflationen";
  const e = emne("boligpris");
  const info = el("button", { type: "button", class: "info-knap", "aria-expanded": "false", "aria-controls": id,
    "aria-label": "Hvad betyder prisforløbet?", tekst: "i" });
  const boks = el("div", { class: "kort__forklaring", id, hidden: true, "data-kort-forklaring": "boligpris" },
    el("p", { tekst: e ? e[tilstand.niveau ?? gemtNiveau()] : "" }));
  info.addEventListener("click", () => { const aaben = info.getAttribute("aria-expanded") === "true"; info.setAttribute("aria-expanded", String(!aaben)); boks.hidden = aaben; });
  return el("div", { class: "bolig-prisforloeb", "data-prisforloeb": p.type },
    el("p", {}, el("strong", { tekst: "Prisforløb: " }), tekst, " ", info),
    PRISFORLOEB_AARSAG[p.aarsag] ? el("p", { class: "felt__hjaelp", "data-prisforloeb-aarsag": p.aarsag, tekst: PRISFORLOEB_AARSAG[p.aarsag](p) }) : null,
    boks);
}

/* 014d: penge fra lån i friværdien, i dagens kroner. Et år, eller et beløb om året i en periode. */
function laanepengeLinje(penge, aldre) {
  const aar = penge.map((y, i) => (y >= 0.5 ? i : -1)).filter((i) => i >= 0);
  if (!aar.length) return [];
  const [i0, i1] = [aar[0], aar.at(-1)];
  return [i0 === i1 ? [`Penge fra lån som ${aldre[i0]}-årig`, `${kr(penge[i0])} kr.`]
    : [`Penge fra lån fra ${aldre[i0]} til ${aldre[i1]} år`, `${kr(penge[i0])} kr. om året`]];
}

/* 014c (FR-015): boligens periode som en bjælke fra i dag (eller købsåret) til salget. Enden kan trækkes med mus og
   finger, flyttes med piletasterne og knapperne. Helt til højre beholdes boligen hele planen. Der regnes forfra. */
function salgsaarEl(id, g, b, slutAlder) {
  const s = tilstand.aktuelleSvar.boliger.find((y) => y.id === id);
  if (!s || !g) return null;
  const aar0 = +idag().slice(0, 4);
  const maks = aar0 + slutAlder - b.aldre[0];
  const min = Math.min(maks, Math.max(aar0, s.koebsaar ?? aar0));
  const alder = (n) => b.aldre[0] + n - aar0;
  const titel = boligtitel(g);
  const k = { navn: "Salgsår", label: `${titel}, salgsår`, min, maks,
    hent: () => Math.min(maks, s.salgsaar ?? maks),
    saet: (n) => {
      s.salgsaar = n >= maks ? null : n;
      g.salgsaar = s.salgsaar ? String(n) : "";
      const ny = g.koeb_id && tilstand.aktuelleSvar.boliger.find((y) => y.id === g.koeb_id);  // "Bagefter: køb" flytter med
      if (ny) {
        ny.koebsaar = (s.salgsaar ?? maks) + 1;
        const ng = tilstand.boliger.find((y) => y.id === g.koeb_id);
        if (ng) ng.koebsaar = String(ny.koebsaar);
      }
    },
    tekst: (n) => (n >= maks ? `beholdes til og med ${slutAlder} år` : `sælges ved udgangen af ${n} (som ${alder(n)}-årig)`) };
  const n0 = k.hent();
  const andel = (n) => `${((n - aar0) / (maks - aar0 + 1)) * 100}%`;
  const bjaelke = el("div", { class: "tl-bjaelke tl-bjaelke--visning", style: `--farve: var(--kilde-bolig)`, "aria-hidden": "true" });
  const greb = el("div", { class: "tl-greb", style: "--farve: var(--kilde-bolig)", role: "slider", tabindex: "0", "data-salg": id,
    "aria-label": k.label, "aria-valuemin": k.min, "aria-valuemax": k.maks });
  const spor = el("div", { class: "tl-spor" }, bjaelke, greb);
  const vaerdi = el("output", { class: "tl-trin__vaerdi" });
  const knap = (retning) => el("button", { type: "button", class: "tl-trinknap", "data-salg": `${id}:${retning}`,
    "aria-label": retning < 0 ? "Sælg 1 år tidligere" : "Sælg 1 år senere", tekst: retning < 0 ? "‹" : "›" });
  const [ned, op] = [knap(-1), knap(1)];
  const vis = () => {
    const n = k.hent();
    bjaelke.style.left = andel(min);
    bjaelke.style.width = `calc(${andel(n + 1)} - ${andel(min)})`;
    greb.style.left = `clamp(0px, calc(${andel(n + 1)} - ${PUNKT_PX / 2}px), calc(100% - ${PUNKT_PX}px))`;
    greb.setAttribute("aria-valuenow", n);
    greb.setAttribute("aria-valuetext", k.tekst(n));
    vaerdi.textContent = k.tekst(n);
    ned.disabled = n <= k.min;
    op.disabled = n >= k.maks;
  };
  const saet = (ny, regn) => {
    const n = Math.min(k.maks, Math.max(k.min, Math.round(ny)));
    if (n === k.hent()) return;
    k.saet(n);
    vis();
    if (regn) genberegn(id);
  };
  forbindKontrol(greb, null, k, { saet, prAar: () => spor.getBoundingClientRect().width / (maks - aar0 + 1), klik: () => {}, regn: () => genberegn(id) });
  ned.addEventListener("click", () => saet(k.hent() - 1, true));
  op.addEventListener("click", () => saet(k.hent() + 1, true));
  vis();
  return el("div", { class: "bolig-salg", "data-bolig": id, "data-salgsaar": n0 },
    el("div", { class: "tl-hoved" }, el("strong", { tekst: "Salg" }),
      el("span", { class: "tl-periode", tekst: "Træk enden af bjælken, eller brug knapperne." })),
    spor,
    el("div", { class: "tl-trin" }, el("div", { class: "tl-trin__gruppe" }, el("span", { class: "tl-trin__navn", tekst: k.navn }), ned, vaerdi, op)));
}

/* 014g: kursen for en bolig i udlandet. Alle beløb står i kroner. */
function kursEl(v, valuta) {
  const dato = v.dato.split("-").reverse().map((x) => String(+x)).join(".");
  return el("p", { class: "felt__hjaelp", "data-kurs": valuta,
    tekst: `Beløbene er regnet om til kroner: 1 ${valuta} = ${String(+v.kurser[valuta].toFixed(4)).replace(".", ",")} kr. (Danmarks Nationalbank, ${dato}).` });
}

/* 014e: boligens værdi følger inflationen (standard) eller områdets historiske prisudvikling. Valget står i
   "Dine boliger" og gemmes med svarene; vinduet er null for hele serien. */
function boligprisSvar(forrige) {
  const a = forrige?.antagelser;
  return a?.boligpris === "historisk" ? { boligpris: "historisk", boligpris_vindue: a.boligpris_vindue ?? null } : {};
}

function visBoligprisValg() {
  const a = tilstand.aktuelleSvar?.antagelser ?? {};
  $("#boligpris").value = a.boligpris === "historisk" ? "historisk" : "inflation";
  $("#boligpris-vindue").value = a.boligpris_vindue ? String(a.boligpris_vindue) : "";
  $("#boligpris-vindue-felt").hidden = $("#boligpris").value !== "historisk";
}

function skiftBoligpris() {
  const a = tilstand.aktuelleSvar.antagelser;
  if ($("#boligpris").value === "historisk") {
    a.boligpris = "historisk";
    a.boligpris_vindue = $("#boligpris-vindue").value ? +$("#boligpris-vindue").value : null;
  } else {
    delete a.boligpris;
    delete a.boligpris_vindue;
  }
  visBoligprisValg();
  genberegn();
}

/* Den lille graf over områdets reale prisindeks (første år = 100) med tekstalternativ og kilde. */
function prisudviklingEl(p, titel) {
  const pct = (x) => `${String(+(x * 100).toFixed(1)).replace(".", ",")} %`;
  const [foerst, sidst] = [p.serie[0], p.serie.at(-1)];
  const real = sidst[1] / foerst[1] - 1;
  const canvas = el("canvas", { role: "img", "aria-label": `Graf over boligpriserne i ${p.omraade_navn} fra ${foerst[0]} til ${sidst[0]}, efter inflation. Tallene står i teksten og tabellen under grafen.` });
  const tekst = `Boligpriserne i ${p.omraade_navn} er fra ${foerst[0]} til ${sidst[0]} steget ${pct(real)} mere end priserne i øvrigt. `
    + `I perioden ${p.fra}–${p.til} steg de i gennemsnit, og vi regner med halvdelen: ${pct(p.forventet)} om året ud over inflationen. `
    + "Det lave og det høje bud bygger på, hvor meget priserne har svinget fra år til år.";
  const tabel = el("details", { class: "tabel-alternativ" }, el("summary", { tekst: "Se prisindekset år for år" }),
    el("div", { class: "tabel-rul" }, el("table", {},
      el("caption", { class: "sr-only", tekst: `${titel}: boligpriserne i ${p.omraade_navn} efter inflation, ${foerst[0]} = 100` }),
      el("thead", {}, el("tr", {}, el("th", { scope: "col", tekst: "År" }), el("th", { scope: "col", tekst: `Indeks (${foerst[0]} = 100)` }))),
      el("tbody", {}, p.serie.map(([aar, v]) => el("tr", {}, el("th", { scope: "row", tekst: `${aar}` }), el("td", { tekst: decimal(v) })))))));
  const fig = el("figure", { class: "bolig-prisgraf", "data-prisgraf": "" },
    el("div", { class: "graf-ramme graf-ramme--prisgraf" }, canvas),
    el("figcaption", {}, el("p", { tekst }), el("p", { class: "felt__hjaelp", tekst: `Kilde: ${p.kilde}, hentet ${p.hentet}.` })), tabel);
  if (typeof Chart !== "undefined") {
    tilstand.prisgrafer.push(new Chart(canvas, { type: "line",
      data: { labels: p.serie.map(([a]) => `${a}`), datasets: [{ label: `${p.omraade_navn}, efter inflation`, data: p.serie.map(([, v]) => v),
        borderColor: css("--kilde-bolig"), borderWidth: 2, pointRadius: 0, tension: 0 }] },
      options: { responsive: true, maintainAspectRatio: false, animation: false,
        plugins: { title: { display: true, text: `Boligpriser efter inflation (${foerst[0]} = 100)`, align: "start", color: css("--petrol-900") },
          legend: { display: false }, tooltip: { callbacks: { label: (c) => ` Indeks ${decimal(c.raw)}` } } },
        scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 6 } }, y: { ticks: { maxTicksLimit: 4 }, grid: { color: css("--graa-200") } } } } }));
  }
  return fig;
}

/* 014b T112: hvis renten på variabelt forrentede lån stiger 2 procentpoint fra næste år. Regnes i
   baggrunden efter resultatet, som usikkerheden; en ny beregning afbryder den. */
let rentestressNr = 0;

async function regnRentestress() {
  const nr = ++rentestressNr;
  tilstand.rentestress = null;
  tegnRentestress();
  if (!tilstand.aktuelleSvar?.boliger?.some((b) => b.laan?.some((l) => l.type === "variabel"))) return;
  try {
    const r = await kald("rentestress", JSON.stringify(tilstand.aktuelleSvar), idag());
    if (nr !== rentestressNr || !r.ok) return;
    tilstand.rentestress = r.data;
    tegnRentestress();
  } catch { /* en ekstra oplysning; boligpanelet står stadig */ }
}

function tegnRentestress() {
  const p = $("#bolig-rentestress");
  const d = tilstand.rentestress;
  const x = d && tilstand.hvem !== "samlet" ? d[tilstand.hvem] : null;
  p.hidden = !x?.foer || !x?.efter;
  if (p.hidden) return;
  p.textContent = `Hvis renten på dit variabelt forrentede lån stiger ${String(+(d.stigning * 100).toFixed(2)).replace(".", ",")} procentpoint fra næste år: `
    + `Som ${x.efter.alder}-årig går ca. ${kr(x.efter.maaned)} kr. om måneden til boligen i stedet for ${kr(x.foer.maaned)} kr., `
    + `og der er ca. ${kr(x.efter.tilbage)} kr. tilbage efter boligudgifter i stedet for ${kr(x.foer.tilbage)} kr. `
    + "Rentefradraget er regnet med. I dagens kroner.";
}

/* 014i: lånestrategier for helårsboligen med den nuværende plan (research-014i). Regnes, når borgeren beder om
   det. Resultatet gælder kun de svar, det er regnet med; ændres planen, forsvinder det. */
let strategiNr = 0;

function harStrategiBolig(svar) {
  return (svar?.boliger ?? []).some((b) => b.anvendelse === "helaar" && (b.land ?? "DK") === "DK"
    && !["leje", "andel"].includes(b.type) && (b.laan ?? []).some((l) => ["fast", "variabel"].includes(l.type)
      && l.optaget_aar == null && (l.restgaeld ?? 0) > 0));
}

async function regnLaanestrategier() {
  const nr = ++strategiNr;
  const svar = JSON.stringify(tilstand.aktuelleSvar);
  const knap = $("#laanestrategier-knap");
  knap.disabled = true;
  const ud = $("#laanestrategier-resultat");
  delete ud.dataset.noegle;
  ud.replaceChildren(el("p", { tekst: "Sammenligner lånestrategier …" }));
  try {
    const r = await kald("boligstrategier", svar, idag());
    if (nr !== strategiNr) return;
    tilstand.boligstrategier = r.ok ? { svar, data: r.data } : { svar, fejl: r.fejl.besked };
  } catch {
    if (nr === strategiNr) tilstand.boligstrategier = { svar, fejl: "Kunne ikke sammenligne lige nu" };
  } finally {
    if (nr === strategiNr) knap.disabled = false;
  }
  tegnLaanestrategier();
}

function strategiTekst(s) {
  const a = s.aendring;
  if (a.bolig?.pensionistlaan) return "Lån til grundskylden med pensionistlån fra folkepensionsalderen. Lånet og renten betales, når boligen sælges.";
  const boligskat = "indefrysning_stop_aar" in (a.bolig ?? {}) || ["indefrosset_gaeld", "indefrosset_gaeld_gammel", "pensionistlaan_gaeld"].some((k) => k in (a.bolig ?? {}));
  if (boligskat) {
    const brugt = tilstand.aktuelleSvar.person.opsparing.reduce((sum, x) => sum + (x.id in a.opsparing ? x.saldo - a.opsparing[x.id] : 0), 0);
    return [a.bolig.indefrysning_stop_aar ? `Stop indefrysningen fra ${a.bolig.indefrysning_stop_aar} og betal hele boligskatten.` : "",
      brugt > 0 ? `Betal ${kr(brugt)} kr. af på boligskattegælden nu med din bankopsparing.` : ""].filter(Boolean).join(" ");
  }
  const [prioritet] = a.nye_laan.filter((n) => n.type === "bank" && n.optaget_aar == null);
  if (prioritet) return `Læg lånene om til et prioritetslån på ${kr(prioritet.restgaeld)} kr. med ${String(prioritet.rente_pct).replace(".", ",")} % i rente `
    + `og ${prioritet.restloebetid_aar} års løbetid${prioritet.afdragsfri_til_aar ? `, afdragsfri til og med ${prioritet.afdragsfri_til_aar}` : ""}.`;
  const [omlagt] = Object.values(a.laan).filter((x) => x.omlaegning_aar);
  if (omlagt) return `Læg lånet om i ${omlagt.omlaegning_aar} til et nyt lån på ${omlagt.omlaegning_loebetid_aar} år, `
    + `heraf ${omlagt.omlaegning_afdragsfri_aar} år uden afdrag.`;
  const [ny] = a.nye_laan;
  if (ny) return `Nedsparingslån fra ${ny.optaget_aar}: ${kr(ny.udbetaling_aar)} kr. om året i ${ny.udbetaling_antal_aar} år, `
    + "i dagens kroner. Renterne lægges til gælden.";
  const brugt = Object.values(a.opsparing).length ? tilstand.aktuelleSvar.person.opsparing
    .reduce((sum, x) => sum + (x.id in a.opsparing ? x.saldo - a.opsparing[x.id] : 0), 0) : 0;
  if (brugt > 0) return `Betal ${kr(brugt)} kr. af på lånet nu med din bankopsparing.`;
  return "Ingen ændring af lånene.";
}

function tegnLaanestrategier() {
  const boks = $("#laanestrategier");
  boks.hidden = !harStrategiBolig(tilstand.aktuelleSvar) || tilstand.hvem !== "dig";  // regnet for dig
  const d = tilstand.boligstrategier;
  const ud = $("#laanestrategier-resultat");
  if (boks.hidden || !d || d.svar !== JSON.stringify(tilstand.aktuelleSvar)) {
    if (!$("#laanestrategier-knap").disabled) { ud.replaceChildren(); delete ud.dataset.noegle; }
    return;
  }
  const n = tilstand.niveau ?? gemtNiveau();
  if (ud.dataset.noegle === d.svar + n) return;  // samme resultat: fold-ud bevarer sin tilstand
  ud.dataset.noegle = d.svar + n;
  if (d.fejl) { ud.replaceChildren(el("p", { class: "tl-fejl", role: "alert", tekst: d.fejl })); return; }
  const md = (x) => `${kr(x)} kr.`;
  const fortegn = (x) => (x > 0 ? `+${kr(x)} kr.` : x < 0 ? `−${kr(-x)} kr.` : "0 kr.");
  const kort = d.data.strategier.map((s) => {
    const bedst = s.id === d.data.bedste;
    const titel = el("h4", { tekst: bedst ? `★ ${s.navn} (bedst)` : s.navn });
    if (!s.mulig) {
      return el("li", { class: "strategi-kort" }, titel, el("p", { tekst: `Ikke mulig: ${s.aarsag}.` }));
    }
    const linjer = [
      ["Om måneden efter skat og bolig", md(s.maaned)],
      ...(s.id === "behold" ? [] : [["Forskel til at beholde lånene", `${fortegn(s.forskel)} om måneden`]]),
      ["Største ydelse pr. måned som pensionist", md(s.stoerste_ydelse_maaned)],
      ...(s.frivaerdi_85 != null ? [["Friværdi som 85-årig", md(s.frivaerdi_85)], ["Restgæld som 85-årig", md(s.restgaeld_85)]] : []),
      ...(s.laanbarhed ? [["Kan du få lånet?", laanbarhedTekst(s.laanbarhed)]] : []),
      ["Robust", s.robust ? "✓ Ja" : s.ikke_robust_aar ? `⚠ Nej, gælden kan komme over grænsen i ${s.ikke_robust_aar}, hvis boligpriserne udvikler sig dårligt`
        : "⚠ Nej, lånet kan være svært at få"],
    ];
    const knap = s.id === "behold" ? null : el("button", { type: "button", class: `knap ${bedst ? "knap--primaer" : "knap--sekundaer"}`,
      tekst: "Anvend", "aria-label": `Anvend ${s.navn.toLowerCase()}` });
    knap?.addEventListener("click", () => anvendStrategi(s, d.data.bolig_id));
    return el("li", { class: `strategi-kort${bedst ? " strategi-kort--bedst" : ""}` }, titel,
      el("p", { tekst: strategiTekst(s) }),
      el("dl", {}, linjer.flatMap(([dt, dd]) => [el("dt", { tekst: dt }), el("dd", { tekst: dd })])), knap);
  });
  const e = emne("boligstrategier");
  ud.replaceChildren(
    el("p", { tekst: d.data.bedste === "behold" ? "Det giver mest at beholde dine lån, som de er."
      : `Mest giver ${d.data.strategier.find((s) => s.id === d.data.bedste)?.navn.toLowerCase() ?? "ingen"}. Alle tal er i dagens kroner.` }),
    el("ul", { class: "strategi-liste" }, kort),
    ...(e ? [el("details", { class: "laes" }, el("summary", { tekst: "Sådan har vi sammenlignet" }),
      el("div", { class: "laes__tekst" }, ...afsnit(e[n],
        n === "niveau3" ? `Afprøvet: ${kr(d.data.evalueret)} kombinationer. Samme input giver samme svar.` : null)))] : []));
}

/* 014i FR-012: lånbarhedsindikatoren i ord. Vejledende: instituttet vurderer hver sag for sig. */
const LAANBARHED = { laanbar: "✓ Sandsynligvis", usikker: "? Usikkert", svaer: "⚠ Kan være svært",
  sikkerhed: "✓ Sandsynligvis: et nedsparingslån vurderes på friværdien", uden_kreditvurdering: "✓ Ja, uden kreditvurdering, så længe der er friværdi" };
function laanbarhedTekst(l) {
  if (l.gaeldsfaktor === undefined) return LAANBARHED[l.status];
  const gf = l.gaeldsfaktor == null ? "uden indkomst" : `gæld ${String(l.gaeldsfaktor).replace(".", ",")} gange din indkomst før skat`;
  const typisk = `typisk højst ${String(l.graense).replace(".", ",")}${l.pensionist ? " for pensionister" : ""}`;
  const raad = l.raadighed_maaned < 0 ? `ved en rente på ${String(l.stressrente_pct).replace(".", ",")} % mangler du ${kr(-l.raadighed_maaned)} kr. om måneden til boligen`
    : `ved en rente på ${String(l.stressrente_pct).replace(".", ",")} % har du ${kr(l.raadighed_maaned)} kr. om måneden tilbage efter boligen`;
  const alt = l.status === "svaer" ? " Pensionistlån og indefrysning kræver ingen kreditvurdering." : "";
  return `${LAANBARHED[l.status]} i ${l.aar}: ${gf} (${typisk}), og ${raad}.${alt}`;
}

/* "Anvend": strategiens ændring i guidens felter og i svarene. Bagefter finder vi den bedste plan igen (trin 2). */
function anvendStrategi(s, boligId) {
  const g = tilstand.boliger.find((b) => b.id === boligId);
  if (!g) return;
  const a = s.aendring;
  const tekst = (v) => (v == null ? "" : String(Math.round(v * 100) / 100).replace(".", ","));  // guidens talformat
  g.laan = (g.laan ?? []).filter((l) => !a.fjern_laan.includes(l.id));
  for (const l of g.laan) for (const [k, v] of Object.entries(a.laan[l.id] ?? {})) l[k] = tekst(v);
  for (const n of a.nye_laan) {
    const prioritet = n.optaget_aar == null;  // 014i: prioritetslånet er et banklån fra i dag
    g.laan.push({ id: n.id, type: n.type, restgaeld: prioritet ? String(Math.round(n.restgaeld)) : "", rente_pct: tekst(n.rente_pct),
      bidrag_pct: tekst(n.bidrag_pct), restloebetid_aar: prioritet ? tekst(n.restloebetid_aar) : "",
      afdragsfri_til_aar: prioritet ? tekst(n.afdragsfri_til_aar) : "", optaget_aar: tekst(n.optaget_aar), udbetaling_aar: tekst(n.udbetaling_aar),
      udbetaling_antal_aar: tekst(n.udbetaling_antal_aar), provenu_i_plan: n.provenu_i_plan });
  }
  for (const [k, v] of Object.entries(a.bolig ?? {})) g[k] = typeof v === "boolean" ? v : v == null ? "" : String(Math.round(v));  // 014i
  for (const [id, saldo] of Object.entries(a.opsparing)) {
    const f = $(`#${id}`);
    if (f) f.value = String(Math.round(saldo));
  }
  tegnBoliger();
  tilstand.aktuelleSvar.boliger = tilstand.boliger.map(boligSvar);
  tilstand.aktuelleSvar.person.opsparing = opsparingSvar();
  tilstand.boligstrategier = null;
  tilstand.planer = null;
  const ud = $("#laanestrategier-resultat");
  delete ud.dataset.noegle;
  ud.replaceChildren(el("p", { tekst: `${s.navn} er lagt ind i dine lån. Planen for din pension er fundet igen med den.` }));
  tilstand.soegIgen = true;
  genberegn();
}

/* Boligernes egne diagrammer (produktejer 2026-12-02): boligudgiften pr. måned stablet og friværdien over tid,
   summeret over boligerne. Kun kernens tal. */
function tegnBoliggrafer(b) {
  if (typeof Chart === "undefined") return;
  const sum = (felt) => b.aldre.map((_, i) => Math.round(b.liste.reduce((s, x) => s + x[felt][i], 0)));
  const udgift = {
    labels: b.aldre.map((a) => `${a}`),
    datasets: [
      { label: "Boligskat", data: sum("skat_maaned"), backgroundColor: css("--kilde-bolig"), stack: "u" },
      { label: "Rente og bidrag", data: b.aldre.map((_, i) => Math.round(b.liste.reduce((s, x) =>
        s + x.poster.find((p) => p.noegle === "rente_bidrag").maaned[i], 0))), backgroundColor: css("--kilde-rate"), stack: "u" },
      { label: "Afdrag", data: b.aldre.map((_, i) => Math.round(b.liste.reduce((s, x) =>
        s + x.poster.find((p) => p.noegle === "afdrag").maaned[i], 0))), backgroundColor: css("--kilde-engangs"), stack: "u" },
    ].filter((d) => d.data.some((y) => y)),
  };
  const formue = {
    labels: b.aldre.map((a) => `${a}`),
    datasets: [
      { label: "Friværdi", data: sum("frivaerdi"), borderColor: css("--kilde-bolig"), backgroundColor: css("--kilde-bolig") + "33", fill: true },
      { label: "Restgæld", data: sum("restgaeld"), borderColor: css("--kilde-rate") },
      { label: "Indefrosset skat", data: sum("indefrosset_gaeld"), borderColor: css("--kilde-checks") },
    ].filter((d) => d.data.some((y) => y)).map((d) => ({ ...d, type: "line", borderWidth: 2, pointRadius: 0, tension: 0 })),
  };
  // 014e: lavt og højt bud for friværdien som et bånd; kun når de afviger fra det forventede.
  const [lav, hoej, fri] = [sum("frivaerdi_lav"), sum("frivaerdi_hoej"), sum("frivaerdi")];
  if (lav.some((y, i) => y !== fri[i]) || hoej.some((y, i) => y !== fri[i])) {
    const baand = { type: "line", borderWidth: 1, borderDash: [4, 3], pointRadius: 0, tension: 0, borderColor: css("--kilde-bolig") };
    formue.datasets.find((d) => d.label === "Friværdi").fill = false;  // kun båndet skraveres
    formue.datasets.push({ ...baand, label: "Friværdi, højt bud", data: hoej, fill: false },
      { ...baand, label: "Friværdi, lavt bud", data: lav, fill: "-1", backgroundColor: css("--kilde-bolig") + "1f" });
  }
  const valg = (titel, stablet) => ({
    responsive: true, maintainAspectRatio: false, animation: { duration: 250 },
    plugins: { title: { display: true, text: titel, align: "start", color: css("--petrol-900") },
      legend: { position: "bottom", labels: { boxWidth: 14 } },
      tooltip: { callbacks: { title: (t) => `${t[0].label} år`, label: (c) => ` ${c.dataset.label}: ${kr(c.raw)} kr.` } } },
    scales: { x: { stacked: stablet, grid: { display: false }, title: { display: true, text: "Alder" } },
      y: { stacked: stablet, beginAtZero: true, ticks: { callback: (x) => `${kr(x)} kr.`, maxTicksLimit: 5 }, grid: { color: css("--graa-200") } } },
  });
  for (const [navn, data, titel, type, stablet] of [
    ["boligudgiftGraf", udgift, "Boligudgift pr. måned, i dagens kroner", "bar", true],
    ["boligformueGraf", formue, "Friværdi og gæld, i dagens kroner", "line", false]]) {
    if (tilstand[navn]) {
      tilstand[navn].data = data;
      tilstand[navn].options.plugins.title.text = titel;
      tilstand[navn].update();
    } else {
      tilstand[navn] = new Chart($(navn === "boligudgiftGraf" ? "#boligudgift-graf" : "#boligformue-graf"), { type, data, options: valg(titel, stablet) });
    }
  }
}

function tegnKort(v) {
  const sidsteAlder = v.graf.aldre.at(-1);
  $("#kort").replaceChildren(...v.kort.map((k) => {
    const detaljeId = `detaljer-${k.noegle}`;
    const infoId = `info-${k.noegle}`;
    const periode = k.til_alder === sidsteAlder ? `Fra du er ${k.fra_alder} år og resten af livet` : `Fra du er ${k.fra_alder} til ${k.til_alder} år`;
    const info = el("button", { type: "button", class: "info-knap", "aria-expanded": "false", "aria-controls": infoId, "aria-label": `Hvad er ${k.titel.toLowerCase()}?`, tekst: "i" });
    const infoTekst = el("div", { class: "kort__forklaring", id: infoId, hidden: true, "data-kort-forklaring": k.noegle },
      el("p", { tekst: k.forklaring }));
    info.addEventListener("click", () => { const aaben = info.getAttribute("aria-expanded") === "true"; info.setAttribute("aria-expanded", String(!aaben)); infoTekst.hidden = aaben; });

    const knap = el("button", { type: "button", class: "kort__knap pil-link", "aria-expanded": "false", "aria-controls": detaljeId },
      "Se år for år ", el("span", { "aria-hidden": "true", tekst: "→" }));
    const tabel = el("div", { class: "tabel-rul", id: detaljeId, hidden: true },
      el("table", {},
        el("thead", {}, el("tr", {}, ...["Alder", "Før skat pr. år", "Skat pr. år", "Efter skat pr. md."].map((t) => el("th", { scope: "col", tekst: t })))),
        el("tbody", {}, k.detaljer.map((d) => el("tr", {}, el("th", { scope: "row", tekst: `${d.alder} år` }),
          el("td", { tekst: `${kr(d.brutto)} kr.` }), el("td", { tekst: `${kr(d.skat)} kr.` }), el("td", { tekst: `${kr(d.netto / 12)} kr.` }))))));
    knap.addEventListener("click", () => { const aaben = knap.getAttribute("aria-expanded") === "true"; knap.setAttribute("aria-expanded", String(!aaben)); tabel.hidden = aaben; });

    if (k.engangs) {
      // Summen pr. ordning; de enkelte udbetalinger (fx portioner) under "Se år for år".
      const navn = (id, type) => {
        const o = aktivSvar()?.ordninger.find((x) => x.id === id);
        return o ? ordningstitel(o) : TYPER[type]?.titel;
      };
      const hvor = (iBuffer) => (iBuffer ? "til buffer" : "udbetales direkte");
      const engangsTabel = el("div", { class: "tabel-rul", id: detaljeId, hidden: true },
        el("table", {},
          el("caption", { class: "sr-only", tekst: "Engangsbeløb år for år" }),
          el("thead", {}, el("tr", {}, ...["Alder", "Ordning", "Efter afgift", "I dagens kroner", "Bruges"].map((t) => el("th", { scope: "col", tekst: t })))),
          el("tbody", {}, k.engangs.map((e) => el("tr", {}, el("th", { scope: "row", tekst: `${e.alder} år` }),
            el("td", { tekst: navn(e.ordning_id, e.type) }), el("td", { tekst: `${kr(e.netto)} kr.` }),
            el("td", { tekst: `${kr(e.netto_real)} kr.` }), el("td", { tekst: hvor(e.i_buffer) }))))));
      knap.addEventListener("click", () => { engangsTabel.hidden = knap.getAttribute("aria-expanded") !== "true"; });
      return el("article", { class: "kort", style: `--farve: var(${k.farve})` },
        el("div", { class: "kort__ikon", "aria-hidden": "true" }),
        el("h3", { class: "kort__titel" }, k.titel, info), infoTekst,
        el("ul", { class: "engangsliste" }, k.pr_ordning.map((o) => el("li", {}, `${navn(o.ordning_id, o.type)}: ${kr(o.netto)} kr. `,
          el("small", { tekst: `${o.antal > 1 ? `${o.antal} udbetalinger som ${o.fra_alder}–${o.til_alder}-årig` : `som ${o.fra_alder}-årig`}`
            + ` – ${kr(o.netto_real)} kr. i dagens kroner – ${hvor(o.i_buffer)}` })))),
        el("p", { class: "kort__periode", tekst: "Efter eventuel afgift." }),
        knap, engangsTabel);
    }
    return el("article", { class: "kort", style: `--farve: var(${k.farve})` },
      el("div", { class: "kort__ikon", "aria-hidden": "true" }),
      el("h3", { class: "kort__titel" }, k.titel, info),
      infoTekst,
      el("p", { class: "kort__beloeb" }, `${kr(tilstand.kroner === "aarets"
        ? k.netto_maaned / (v.aar.find((a) => a.alder === k.repraesentativ_alder)?.realfaktor ?? 1) : k.netto_maaned)} kr.`,
      el("small", { tekst: ` /md., ${kronerTekst()}` })),
      el("p", { class: "kort__periode", tekst: periode }),
      k.advarsler.length ? el("ul", { class: "advarsler", style: "margin:8px 0 0;padding:0;list-style:none" }, k.advarsler.map((a) => advarselEl(a))) : null,
      knap, tabel);
  }));
  $("#generelle-advarsler").replaceChildren(...(v.generelle_advarsler.length
    ? [el("h3", { tekst: "Værd at vide" }), el("ul", { class: "advarsler", style: "padding:0;list-style:none;margin:0" }, v.generelle_advarsler.map((a) => advarselEl(a)))]
    : []));
}

function tegnSaadan(v) {
  const kol = ["Alder", "Indkomst før skat", "Skat", "Efter skat pr. md.", "I dagens kr. pr. md.", "Indkomst, der nedsætter tillæg", "Tillægsprocent"];
  $("#aar-tabel").replaceChildren(el("table", {},
    el("thead", {}, el("tr", {}, kol.map((t) => el("th", { scope: "col", tekst: t })))),
    el("tbody", {}, v.aar.map((a) => el("tr", {}, el("th", { scope: "row", tekst: `${a.alder} år (${a.kalenderaar})` }),
      el("td", { tekst: `${kr(a.personlig_indkomst)} kr.` }), el("td", { tekst: `${kr(a.skat)} kr.` }),
      el("td", { tekst: `${kr(a.netto / 12)} kr.` }), el("td", { tekst: `${kr(a.netto_real / 12)} kr.` }),
      el("td", { tekst: `${kr(a.indtaegtsgrundlag)} kr.` }), el("td", { tekst: `${a.tillaegsprocent} %` }))))));
  // Feature 020: årets række åbner forklaringen af året.
  $$("#aar-tabel tbody th").forEach((th, i) => {
    const alder = v.aar[i].alder;
    const knap = el("button", { type: "button", class: "aar-tabel-knap", tekst: th.textContent, "aria-label": `Forklar året, hvor du er ${alder} år` });
    knap.addEventListener("click", () => { aabnPanel("graf", true); visAar(alder); });
    th.replaceChildren(knap);
  });

  const STATUS = { verificeret: ["✓", "status--ok", "Bekræftet i lov eller hos myndighed"], sekundaer: ["≈", "status--ca", "Fra en sekundær kilde"], uverificeret: ["!", "status--ca", "Ikke bekræftet"] };
  const vis = (s) => {
    if (s.vaerdi === null) return "tabel";
    if (s.enhed === "brok") return procent(s.vaerdi);
    if (s.enhed === "kr_aar") return `${kr(s.vaerdi)} kr.`;
    return decimal(s.vaerdi);
  };
  const navn = (id) => SATS_NAVNE[id] || (id.startsWith("kommune.") ? "Kommuneskat" : id.startsWith("kirkeskat.") ? "Kirkeskat" : id);
  $("#satser").replaceChildren(...v.satser.map((s) => {
    const [ikon, klasse, tekst] = STATUS[s.status];
    return el("li", {}, el("span", { class: `status ${klasse}`, title: tekst, tekst: ikon }),
      el("span", {}, el("strong", { tekst: `${navn(s.id)}: ` }), vis(s), el("span", { class: "sr-only", tekst: ` (${tekst})` })),
      el("small", { tekst: s.kilde }));
  }));
  $("#antagelser").replaceChildren(...Object.entries(ANTAGELSE_NAVNE).map(([k, [tekst, fmt]]) =>
    el("li", {}, el("span", { class: "status status--ca", tekst: "≈" }), el("span", {}, el("strong", { tekst: `${tekst}: ` }), fmt(v.antagelser[k])))));

  // Forenklingsregistret (feature 020): dem, der påvirker borgerens beregning, står først og siger det i tekst.
  const anvendte = v.forenklinger.filter((f) => f.anvendt).length;
  $("#forenklinger-titel").firstChild.textContent = anvendte
    ? `Se vores forenklinger (${anvendte === 1 ? "én" : anvendte} påvirker din beregning) ` : "Se vores forenklinger ";
  $("#forenklinger").replaceChildren(...v.forenklinger.map((f) => el("li", {},
    el("span", { class: `status ${f.anvendt ? "status--ca" : "status--info"}`, "aria-hidden": "true", tekst: f.anvendt ? "!" : "~" }),
    el("span", {}, el("strong", { tekst: f.anvendt ? `Påvirker din beregning: ${f.titel}. ` : `${f.titel}. ` }), `${f.beskrivelse} ${f.betydning}`),
    el("small", { tekst: `Hvorfor: ${f.begrundelse}` }))));
}

function tegnSkydere() {
  const s = tilstand.aktuelleSvar;
  const saet = (id, vaerdi, tekst) => { $(`#${id}`).value = vaerdi; $(`#${id}-v`).textContent = tekst; };
  const afkast = aktiveAntagelser().afkast_efter_pal ?? s.antagelser.afkast_efter_pal;  // 037
  saet("r-afkast", afkast * 100, procent(afkast));
  saet("r-inflation", s.antagelser.inflation * 100, procent(s.antagelser.inflation));
  const a = aktiveAntagelser();  // 040: den viste persons slutning og rest
  const slut = a.plan_slut_alder ?? STANDARD_SLUT;
  saet("r-plan-slut", slut, `${slut} år`);
  $("#r-rest").value = a.rest_ved_plan_slut ? kr(a.rest_ved_plan_slut) : "";
}

/* ── Feature 004: nøgletal, paneler og tidslinje ─────────────────────── */
const ENGANGSTYPER = new Set(["aldersopsparing", "kapitalpension"]);

function tegnNoegletal(v) {
  const s = aktivSvar();
  const opsparing = s.ordninger.reduce((sum, o) => sum + (o.saldo || 0), 0);
  const starter = s.ordninger.map((o) => o.udbetaling_start_alder).filter(Boolean);
  const engangs = v.kort.find((k) => k.noegle === "engangsbeloeb");
  const ops = s.antagelser.folkepension_opsaettelse_aar;
  const tal = [
    ["Folkepension fra", `${v.folkepensionsalder + ops} år`],
    ["Pensionsopsparing i dag", `${kr(opsparing)} kr.`],
    ["Første private udbetaling", starter.length ? `${Math.min(...starter)} år` : "–"],
    ["Engangsbeløb i alt", engangs ? `${kr(engangs.engangs.reduce((x, e) => x + e.netto_real, 0))} kr.` : "–"],
  ];
  $("#noegletal").replaceChildren(...tal.map(([dt, dd]) => el("div", {}, el("dt", { tekst: dt }), el("dd", { tekst: dd }))));
}

function aabnPanel(navn, aaben) {
  const knap = $(`#${navn}-panel-knap`);
  knap.setAttribute("aria-expanded", String(aaben));
  $(`#${navn}-panel-indhold`).hidden = !aaben;
  if (navn === "graf" && aaben) requestAnimationFrame(() => { tilstand.graf?.resize(); placerBjaelker(); });
  // 014: boligernes diagrammer tegnes i et foldet panel; de får deres størrelse, når panelet åbnes.
  if (navn === "bolig" && aaben) requestAnimationFrame(() => { tilstand.boligudgiftGraf?.resize(); tilstand.boligformueGraf?.resize(); });
}

function flytFormularTilPanel() {
  if (tilstand.panel) return;
  const form = $("#guide-form");
  form.classList.remove("guide__kort");
  form.classList.add("form--panel");
  $("#data-panel-form").append(form);
  $$(".trin", form).forEach((f) => (f.hidden = false));
  tilstand.panel = true;
  opdaterPartnerFelter();
}

function flytFormularTilGuide() {
  if (!tilstand.panel) return;
  const form = $("#guide-form");
  form.classList.add("guide__kort");
  form.classList.remove("form--panel");
  $("#guide > .ramme").append(form);
  tilstand.panel = false;
}

/* ── Beregningsgrundlag (feature 035) ───────────────────────────────────── */
const aktivtGrundlag = () => (tilstand.hvem === "partner" && tilstand.aktuelleSvar?.person?.partner?.profil
  ? aktiveAntagelser().beregningsgrundlag ?? tilstand.grundlag : tilstand.grundlag);  // 037
const branche = () => aktivtGrundlag() === "branchestandard";

function visGrundlag() {
  // Skyderne for afkast og inflation gælder kun dine egne estimater.
  $("#r-egne").hidden = branche();
  $("#r-branche").hidden = !branche();
}

function skiftGrundlag() {
  // 036: et skift søger ikke den bedste plan igen; statuslinjen siger, at planen er fundet med de andre.
  const ny = branche() ? "egne" : "branchestandard";
  if (tilstand.hvem === "partner") {  // 037: kun partnerens
    aktiveAntagelser().beregningsgrundlag = ny;
    visGrundlag();
    genberegn();
    return;
  }
  tilstand.grundlag = ny;
  tilstand.aktuelleSvar.antagelser.beregningsgrundlag = ny;
  saetEgneValg(ny === "egne");
  visGrundlag();
  genberegn();
}

/* Feature 036: "Jeg vil bruge mine egne forventninger" i guiden. Uden afkrydsning regnes som pensionsselskaberne. */
function saetEgneValg(egne) {
  $("#egne-valg").checked = egne;
  $("#egne-forventninger").hidden = !egne;
}

function grundlagFraGuide() {
  tilstand.grundlag = $("#egne-valg").checked ? "egne" : "branchestandard";
  saetEgneValg(tilstand.grundlag === "egne");
  visGrundlag();
}

function tegnGrundlag(v) {
  const g = v.grundlag;
  const knap = el("button", { type: "button", class: "knap knap--tekst", id: "skift-grundlag",
    tekst: g.type === "branchestandard" ? "Brug mine egne estimater" : "Regn som pensionsselskaberne" });
  knap.addEventListener("click", skiftGrundlag);
  $("#hovedtal-grundlag").replaceChildren(g.type === "branchestandard"
    ? `Udbetaling ved forventet afkast, regnet som pensionsselskaberne (Rådet for Afkastforventninger, ${g.saet}). `
    : `Regnet med dine egne estimater: afkast ${procent(v.antagelser.afkast_efter_pal)} og inflation ${procent(v.antagelser.inflation)}. `, knap,
    ...(forskelligeGrundlag() ? [el("span", { class: "hovedtal__note", tekst: " Du og din partner regner med forskellige "
      + "forventninger. Pensionsselskabernes har deres egen inflation, så inflationen er ikke helt den samme for jer." })] : []));
}

function forskelligeGrundlag() {
  const s = tilstand.aktuelleSvar;
  const pa = s?.person?.partner?.antagelser;
  return !!(s?.person?.partner?.profil && pa?.beregningsgrundlag && pa.beregningsgrundlag !== s.antagelser.beregningsgrundlag);
}

function synkroniserFormular() {
  // Tidslinjen ændrer start, periode og opsættelse — formularen viser altid det samme.
  const s = tilstand.aktuelleSvar;
  let nyOpdeling = false;
  const pp = s.person?.partner?.profil;
  for (const o of [...tilstand.ordninger, ...tilstand.partnerOrdninger]) {
    const a = [...s.ordninger, ...(pp?.ordninger || [])].find((x) => x.id === o.id);
    if (a) {
      o.udbetaling_start_alder = a.udbetaling_start_alder;
      if (a.udbetaling_aar) o.udbetaling_aar = a.udbetaling_aar;
      if (a.udbetalingsform) o.udbetalingsform = a.udbetalingsform;
      // 042: også når den bedste plan foreslår en opdeling, eller man skifter tilbage til sin egen plan uden.
      if (a.opdeling && JSON.stringify(a.opdeling) !== JSON.stringify(o.opdeling ?? [])) {
        o.opdeling = a.opdeling.map((d) => ({ ...d }));
        nyOpdeling = true;
      }
    }
  }
  if (pp) {
    $("#p-opsaettelse").value = pp.folkepension_opsaettelse_aar || 0;
    $("#p-opsaettelse-v").textContent = pp.folkepension_opsaettelse_aar ? `${pp.folkepension_opsaettelse_aar} år` : "Nej";
    saetSlutFelter("p-", s.person.partner.antagelser);  // 040
  }
  saetSlutFelter("", s.antagelser);  // 040
  if (nyOpdeling) tegnOrdninger();  // 042: kortet viser forløbene (eller den samlede ordning)
  $("#opsaettelse").value = s.antagelser.folkepension_opsaettelse_aar;
  $("#opsaettelse-v").textContent = s.antagelser.folkepension_opsaettelse_aar ? `${s.antagelser.folkepension_opsaettelse_aar} år` : "Nej";
  $("#afkast").value = s.antagelser.afkast_efter_pal * 100;
  $("#afkast-v").textContent = procent(s.antagelser.afkast_efter_pal);
  $("#afkast-angivet").checked = !!s.antagelser.afkast_angivet;
  $("#inflation").value = s.antagelser.inflation * 100;
  $("#inflation-v").textContent = procent(s.antagelser.inflation);
  tilstand.grundlag = s.antagelser.beregningsgrundlag || "branchestandard";
  saetEgneValg(tilstand.grundlag === "egne");
  visGrundlag();
  $("#stop-alder").value = s.person.loen?.stop_alder ?? "";
  if (pp) $("#p-stop-alder").value = pp.loen?.stop_alder ?? "";
  tegnOrdninger();
  // 014c: salgsåret (og købsåret for en bolig, der købes bagefter) kan ændres i "Dine boliger".
  let nyeAar = false;
  for (const g of tilstand.boliger) {
    const a = s.boliger?.find((x) => x.id === g.id);
    if (!a) continue;
    for (const navn of ["salgsaar", "koebsaar"]) {
      const v = a[navn] == null ? "" : String(a[navn]);
      if ((g[navn] ?? "") !== v && !(navn === "koebsaar" && !g.koebsaar)) { g[navn] = v; nyeAar = true; }
    }
  }
  if (nyeAar) tegnBoliger();
}

/* ── Forklaringer i tre niveauer (feature 020) ────────────────────────── */
// Kataloget (ord og pladsholdere) hentes én gang. Tallene kommer fra den aktuelle beregning, så en
// forklaring åbner uden et nyt kald til motoren. Niveauet huskes kun i denne browser.
const NIVEAUER = [["niveau1", "Kort fortalt"], ["niveau2", "Sådan regner vi"], ["niveau3", "For eksperter"]];

function gemtNiveau() {
  try { return localStorage.getItem("forklaringsniveau") || "niveau1"; } catch { return "niveau1"; }
}

function saetNiveau(n) {
  tilstand.niveau = n;
  try { localStorage.setItem("forklaringsniveau", n); } catch { /* kun en bekvemmelighed */ }
  tegnForklaringer();
  if (!$("#metode").hidden) tegnMetode();
}

async function hentForklaringer() {
  try { tilstand.forklaringer = await kald("forklaringer"); } catch { tilstand.forklaringer = null; }
  if (tilstand.v) tegnForklaringer();
}

const emne = (id) => tilstand.forklaringer?.emner.find((e) => e.id === id);
const udfyld = (tekst, vaerdier) => tekst.replace(/\{(\w+)\}/g, (_, k) => vaerdier[k] ?? "");

function niveauVaelger(rod) {
  const navn = `niveau-${rod.dataset.niveauvaelger}`;
  const n = tilstand.niveau ?? gemtNiveau();
  rod.replaceChildren(el("fieldset", {}, el("legend", { tekst: "Hvor meget vil du vide?" }),
    ...NIVEAUER.map(([id, tekst]) => {
      const input = el("input", { type: "radio", name: navn, value: id });
      input.checked = id === n;
      input.addEventListener("change", () => saetNiveau(id));
      return el("label", { class: "valg" }, input, ` ${tekst}`);
    })));
}

function tegnForklaringer() {
  if (!tilstand.forklaringer || !tilstand.v) return;
  tilstand.niveau ??= gemtNiveau();
  $$("[data-niveauvaelger]").forEach(niveauVaelger);
  tegnHovedtalForklaring();
  tegnLaesevejledninger();
  tegnKortforklaringer();
  tegnOrdliste();
  if (tilstand.forslagVist) $$("[data-optimering]").forEach((b) => tegnOptimeringForklaring(b, tilstand.forslagVist));
  if (tilstand.aarAlder !== undefined && !$("#aar-forklaring").hidden) tegnAar(tilstand.aarAlder);
}

/* ── Gem og genindlæs lokalt (feature 024) ─────────────────────────────── */
// Svarene krypteres i browseren med AES-GCM og en nøgle, der udledes af adgangskoden (PBKDF2-SHA-256).
// Filen indeholder kun format, version, salt, nonce og ciffertekst. Intet sendes ud (Princip VII).
const GEM = { format: "pensionsoverblik-gem", version: 1, iterationer: 600000, skema: 1 };

function tilB64(bytes) {
  let s = "";
  for (const b of new Uint8Array(bytes)) s += String.fromCharCode(b);
  return btoa(s);
}
const fraB64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));

async function gemNoegle(kode, salt, iterationer) {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(kode), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt, iterations: iterationer }, base,
    { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}

async function krypter(data, kode) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const noegle = await gemNoegle(kode, salt, GEM.iterationer);
  const ciffer = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, noegle, new TextEncoder().encode(JSON.stringify(data)));
  return { format: GEM.format, version: GEM.version, kdf: { navn: "PBKDF2-SHA-256", iterationer: GEM.iterationer, salt: tilB64(salt) },
    cipher: { navn: "AES-GCM", iv: tilB64(iv) }, data: tilB64(ciffer) };
}

async function dekrypter(fil, kode) {
  if (fil.format !== GEM.format || fil.version !== GEM.version) throw new Error("format");
  const noegle = await gemNoegle(kode, fraB64(fil.kdf.salt), fil.kdf.iterationer);
  const klar = await crypto.subtle.decrypt({ name: "AES-GCM", iv: fraB64(fil.cipher.iv) }, noegle, fraB64(fil.data));
  return JSON.parse(new TextDecoder().decode(klar));
}

// Guidens felter gemmes generelt (id → værdi), så nye felter kommer med uden ændring af formatet.
function guideFelter() {
  const felter = {};
  for (const i of $$("#guide-form input[id], #guide-form select[id]")) {
    if (i.type === "file" || i.type === "password") continue;
    felter[i.id] = i.type === "checkbox" ? i.checked : i.value;
  }
  for (const r of $$("#guide-form input[type=radio]:checked")) felter[`radio:${r.name}`] = r.value;
  return felter;
}

function saetGuideFelter(felter) {
  for (const [id, v] of Object.entries(felter)) {
    if (id.startsWith("radio:")) {
      const r = $(`#guide-form input[name="${id.slice(6)}"][value="${v}"]`);
      if (r) r.checked = true;
      continue;
    }
    const i = document.getElementById(id);
    if (!i) continue;
    if (i.type === "checkbox") i.checked = v; else i.value = v;
  }
}

function gemData() {
  const s = tilstand.aktuelleSvar;
  return {
    skema: GEM.skema, gemt: idag(), felter: guideFelter(),
    ordninger: tilstand.ordninger, partnerOrdninger: tilstand.partnerOrdninger,
    forsikringer: tilstand.forsikringer, partnerForsikringer: tilstand.partnerForsikringer,
    boliger: tilstand.boliger, naesteBid: tilstand.naesteBid,  // 014a
    naesteId: tilstand.naesteId, naestePid: tilstand.naestePid, rapportIndbetaling: tilstand.rapportIndbetaling ?? null,
    valg: { niveau: tilstand.niveau ?? null, kroner: tilstand.kroner ?? null },
    // 037: fordelingen og partnerens antagelser (står ikke i guiden). Før 037 blev fordelingen ikke gemt.
    antagelser: { forbrugsprofil: s?.antagelser?.forbrugsprofil ?? null, partner: s?.person?.partner?.antagelser ?? null },
    // 043: de gemte scenariers svar (ikke tallene: de regnes om med reglerne, når filen åbnes) og dit behov
    scenarier: tilstand.scenarier.map(({ bogstav, navn, svar, udfald, oprettet }) => ({ bogstav, navn, svar, udfald, oprettet })),
    behov: tilstand.behov,
  };
}

async function gemTilSenere() {
  const status = $("#gem-status");
  ryd();
  const kode = $("#gem-kode").value;
  if (kode.length < 8) { visFejl("gem-kode", "Adgangskoden skal være mindst 8 tegn."); return; }
  if (kode !== $("#gem-kode2").value) { visFejl("gem-kode2", "De to adgangskoder er ikke ens."); return; }
  status.textContent = "Krypterer …";
  const fil = await krypter(gemData(), kode);
  const url = URL.createObjectURL(new Blob([JSON.stringify(fil)], { type: "application/json" }));
  const a = el("a", { href: url, download: `pensionsoverblik-gemt-${idag()}.json` });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  $("#gem-kode").value = $("#gem-kode2").value = "";
  status.textContent = "Filen er gemt i din browsers overførsler. Husk adgangskoden.";
}

async function aabnGemt() {
  const status = $("#gemt-status");
  ryd();
  const fil = $("#gemt-fil").files[0];
  if (!fil) { visFejl("gemt", "Vælg din gemte fil."); return; }
  status.textContent = "Åbner …";
  let data;
  try {
    data = await dekrypter(JSON.parse(await fil.text()), $("#gemt-kode").value);
  } catch {
    status.textContent = "";
    visFejl("gemt", "Filen kunne ikke åbnes. Tjek adgangskoden, og at det er en fil gemt her.");
    return;
  }
  if (data.skema !== GEM.skema) { status.textContent = ""; visFejl("gemt", "Filen er fra en version, vi ikke kan læse."); return; }
  for (const pre of ["", "p-"]) {  // gemt før 017c: årsløn → månedsløn
    const aarlig = beloeb(data.felter[`${pre}loen`]);
    if (aarlig && !data.felter[`${pre}loen-maaned`]) data.felter[`${pre}loen-maaned`] = kr(aarlig / 12);
  }
  saetGuideFelter(data.felter);
  // 036: med egne forventninger, hvis de var valgt; gemt før 036 som pensionsselskaberne (035b).
  grundlagFraGuide();
  tilstand.ordninger = data.ordninger || [];
  tilstand.partnerOrdninger = data.partnerOrdninger || [];
  tilstand.forsikringer = data.forsikringer || [];
  tilstand.partnerForsikringer = data.partnerForsikringer || [];
  // 037: fordelingen og partnerens antagelser bruges ved næste beregning fra guiden.
  tilstand.gemteValg = data.antagelser ? { antagelser: { forbrugsprofil: data.antagelser.forbrugsprofil },
    person: { partner: data.antagelser.partner ? { antagelser: data.antagelser.partner } : null } } : null;
  tilstand.naesteId = data.naesteId || tilstand.naesteId;
  tilstand.naestePid = data.naestePid || tilstand.naestePid;
  tilstand.boliger = data.boliger || [];  // gemt før 014a: ingen boliger
  tilstand.naesteBid = data.naesteBid || tilstand.naesteBid;
  tegnBoliger();
  tilstand.rapportIndbetaling = data.rapportIndbetaling || {};
  tegnPensionsRapport(); tegnPensionsRapport("p-");
  if (data.valg?.niveau) saetNiveau(data.valg.niveau);
  if (data.valg?.kroner) { tilstand.kroner = data.valg.kroner; $$("input[name=kroner]").forEach((r) => (r.checked = r.value === tilstand.kroner)); }
  opdaterPartnerFelter();
  tegnOrdninger();
  $("#gemt-kode").value = "";
  status.textContent = "";
  // 043: scenarierne regnes om med reglerne for i år; kortet siger det.
  tilstand.scenarier = (data.scenarier || []).slice(0, MAKS_SCENARIER).map((s, i) => ({ ...s, bogstav: BOGSTAVER[i],
    tal: null, fejl: null, note: "Regnet om med reglerne for i år." }));
  tilstand.behov = data.behov ?? null;
  $("#behov").value = tilstand.behov ? kr(tilstand.behov) : "";
  await Promise.all(tilstand.scenarier.map(regnScenarie));
  await beregnFraGuide();
  if (!$("#resultat").hidden) {
    $("#hovedtal-aendring").textContent = `Din gemte beregning fra ${data.gemt}. Regnet med reglerne for i år, så tallene kan have ændret sig.`;
  }
}

/* ── Metodesiden, eksport og udskrift (feature 020d) ──────────────────── */
async function visMetode() {
  try { tilstand.metode ??= await kald("metode"); } catch { return; }
  $("#metode").hidden = false;
  tegnMetode();
  $("#metode-titel").focus();
  $("#metode").scrollIntoView?.({ block: "start" });
}

function tegnMetode() {
  const m = tilstand.metode;
  if (!m) return;
  tilstand.niveau ??= gemtNiveau();
  const n = tilstand.niveau;
  niveauVaelger($('[data-niveauvaelger="metode"]'));
  $("#metode-satsaar").textContent = m.satsaar;
  // Pladsholdere ({maaned} o.l.) udfyldes først ved borgerens egne tal; her står de som "…".
  $("#metode-emner").replaceChildren(...m.forklaringer.emner.map((e) => el("section", { class: "metode-emne" },
    el("h3", { tekst: e.titel }), ...afsnit(e[n].replace(/\{\w+\}/g, "…")))));
  $("#metode-forenklinger").replaceChildren(...m.forenklinger.map((f) => el("li", {},
    el("span", { class: "status status--info", "aria-hidden": "true", tekst: "~" }),
    el("span", {}, el("strong", { tekst: `${f.titel}. ` }), `${f.beskrivelse} ${f.betydning}`),
    el("small", { tekst: `Hvorfor: ${f.begrundelse} Kilde: ${f.kilde}.` }))));
  const STATUS = { verificeret: "Bekræftet i lov eller hos myndighed", sekundaer: "Fra en sekundær kilde", uverificeret: "Ikke bekræftet" };
  const vaerdi = (s) => (s.vaerdi === null ? "tabel" : s.enhed === "brok" ? procent(s.vaerdi) : s.enhed === "kr_aar" ? `${kr(s.vaerdi)} kr.` : decimal(s.vaerdi));
  $("#metode-satser").replaceChildren(tabel(`Satser og kilder for ${m.satsaar}`, ["Sats", "Værdi", "Status", "Kilde"],
    m.satser.map((s) => [SATS_NAVNE[s.id] || s.id, s.aar === m.satsaar ? vaerdi(s) : `${vaerdi(s)} (${s.aar}, reguleres)`,
      STATUS[s.status], s.kilde])));
}

async function hentEksport(slags) {
  const r = await kald("eksport", JSON.stringify(tilstand.aktuelleSvar), idag());
  if (!r.ok) { visFejl(r.fejl.felt, r.fejl.besked); return; }
  // CSV med BOM, så regneark læser æ, ø og å rigtigt. Intet sendes ud; filen laves i browseren.
  const [indhold, type, endelse] = slags === "json"
    ? [r.data.json, "application/json", "json"] : [`\ufeff${r.data.csv}`, "text/csv", "csv"];
  const url = URL.createObjectURL(new Blob([indhold], { type: `${type};charset=utf-8` }));
  const a = el("a", { href: url, download: `${r.data.filnavn}.${endelse}` });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Udskrift: alle fold-ud'er åbnes, mens der udskrives, og lukkes igen bagefter.
let lukketFoerUdskrift = [];
window.addEventListener("beforeprint", () => {
  lukketFoerUdskrift = $$("#resultat details:not([open]), #metode details:not([open])");
  lukketFoerUdskrift.forEach((d) => (d.open = true));
});
window.addEventListener("afterprint", () => { lukketFoerUdskrift.forEach((d) => (d.open = false)); lukketFoerUdskrift = []; });

// "Sådan læser du …" (020b): emnets tekst på det valgte niveau. Grafen nævner kun det, der faktisk vises.
function tegnLaesevejledninger() {
  const n = tilstand.niveau;
  const v = tilstand.v;
  for (const d of $$("[data-laes]")) {
    const e = tilstand.forklaringer.emner.find((x) => (x.visninger || []).includes(d.dataset.laes));
    if (!e) continue;
    $("summary", d).textContent = e.titel;
    const tekster = [e[n]];
    if (d.dataset.laes === "graf") {
      const vist = [...v.graf.serier.map((s) => s.titel), ...(v.graf.jaevn ? [BUFFER_NAVN, `skravering for "${TIL_SIDE_NAVN.toLowerCase()}"`, JAEVN_NAVN] : []),
        ...(v.graf.engangs.length ? ["mærker for engangsbeløb"] : []), ...(v.graf.markeringer.length ? ["felter for år med en advarsel"] : [])];
      tekster.push(`I din graf: ${vist.join(", ")}.`);
    }
    if (d.dataset.laes === "beloeb") {
      const a = v.aar.at(-1);
      tekster.push(`Eksempel fra din beregning: ${kr(a.netto / 12)} kr. om måneden i ${a.kalenderaar} svarer til ${kr(a.netto_real / 12)} kr. i dagens kroner.`);
    }
    $(".laes__tekst", d).replaceChildren(...afsnit(...tekster));
  }
}

function tegnKortforklaringer() {
  const n = tilstand.niveau;
  for (const boks of $$("[data-kort-forklaring]")) {
    const emner = tilstand.forklaringer.emner.filter((e) => (e.kort || []).includes(boks.dataset.kortForklaring));
    if (emner.length) boks.replaceChildren(...afsnit(...emner.map((e) => (emner.length > 1 ? `${e.titel}: ${e[n]}` : e[n]))));
  }
}

function tegnOrdliste() {
  const n = tilstand.niveau;
  $("#ordliste").replaceChildren(...tilstand.forklaringer.ordliste.flatMap((o) => [el("dt", { tekst: o.ord }), el("dd", { tekst: o[n] })]));
}

function afsnit(...tekster) { return tekster.filter(Boolean).map((t) => el("p", { tekst: t })); }

function tabel(caption, hoved, raekker) {
  return el("div", { class: "tabel-rul" }, el("table", {}, el("caption", { class: "sr-only", tekst: caption }),
    el("thead", {}, el("tr", {}, ...hoved.map((h) => el("th", { scope: "col", tekst: h })))),
    el("tbody", {}, raekker.map(([th, ...td]) => el("tr", {}, el("th", { scope: "row", tekst: th }), ...td.map((x) => el("td", { tekst: x })))))));
}

function tegnHovedtalForklaring() {
  const boks = $("#hovedtal-forklaring-tekst");
  const n = tilstand.niveau;
  if (tilstand.hvem === "samlet") {
    boks.replaceChildren(...afsnit(emne("husstand")[n]));
    return;
  }
  const v = tilstand.v;
  const h = v.hovedtal;
  const e = emne("fast_beloeb");
  const dele = h.forklaring.drivere.map((d) => `${d.titel} ca. ${kr(d.maaned)} kr.`).join(", ");
  const tekst = [udfyld(e.niveau1, { maaned: kr(h.maaned), fra_alder: h.fra_alder })];
  if (n === "niveau1") tekst.push(dele ? `Det største bidrag i gennemsnit om måneden: ${dele}.` : "");
  if (n !== "niveau1") tekst.push(e.niveau2);
  if (h.senere) tekst.push(`Fra ${h.senere.fra_alder} år stiger beløbet til ca. ${kr(h.senere.maaned)} kr.`);
  if (n === "niveau3") {
    tekst.push(e.niveau3, (v.grundlag.type === "branchestandard"
      ? `Branchestandard: Rådet for Afkastforventningers forudsætninger (${v.grundlag.saet}) og inflation ${procent(v.antagelser.inflation)}. `
      : `Afkast ${procent(v.antagelser.afkast_efter_pal)} efter PAL-skat og inflation ${procent(v.antagelser.inflation)}. `)
      + `Opsparingens renter, skat og formue blev regnet igennem ${h.forklaring.iterationer} ${h.forklaring.iterationer === 1 ? "gang" : "gange"}.`);
  }
  boks.replaceChildren(...afsnit(...tekst));
}

function visAar(alder) {
  tilstand.aarAlder = alder;
  $("#aar-forklaring").hidden = false;
  tegnForklaringer();
  tegnAar(alder);
  $("#aar-forklaring-titel").focus();
}

function tegnAar(alder) {
  const v = tilstand.v;
  const a = v.aar.find((x) => x.alder === alder);
  if (!a || !tilstand.forklaringer) return;
  const n = tilstand.niveau;
  const e = emne("aar");
  const md = (x) => `${kr(x * a.realfaktor / 12)} kr.`;      // om måneden i dagens kroner
  const aar = (x) => `${kr(x)} kr.`;                         // om året i årets kroner
  $("#aar-forklaring-titel").textContent = `Dit år ${a.kalenderaar} (du er ${a.alder})`;
  const navne = [...new Set(a.kilder.map((k) => k.titel.toLowerCase()))];
  const indhold = [];
  const intro = [udfyld(e.niveau1, { kalenderaar: a.kalenderaar, alder: a.alder, netto: kr(a.netto_real / 12),
    kilder: navne.length ? navne.join(", ") : "ingen indkomst" })];
  if (a.aendring) {
    intro.push(`Det er ${a.aendring.maaned > 0 ? "mere" : "mindre"} end året før. Den største ændring er ${a.aendring.titel.toLowerCase()}, `
      + `der ${a.aendring.maaned > 0 ? "stiger" : "falder"} med ca. ${kr(Math.abs(a.aendring.maaned))} kr. om måneden.`);
  }
  if (a.fra_opsparing > 1) intro.push(`Du bruger ca. ${md(a.fra_opsparing)} om måneden af din opsparing for at holde det faste beløb.`);
  if (a.til_opsparing > 1) intro.push(`Du sparer ca. ${md(a.til_opsparing)} om måneden op til senere år.`);
  indhold.push(...afsnit(...intro));

  const d = a.detaljer;
  if (n !== "niveau1" && d) {
    indhold.push(...afsnit(e.niveau2, "Beløbene herunder er for hele året, i årets kroner."));
    const sumBrutto = a.kilder.reduce((s, k) => s + k.brutto, 0);
    indhold.push(tabel("Årets indkomster før og efter skat", ["Indkomst", "Før skat", "Skat", "Efter skat"], [
      ...a.kilder.map((k) => [k.titel, aar(k.brutto), aar(k.skat), aar(k.netto)]),
      ["I alt", aar(sumBrutto), aar(a.skat), aar(a.netto)],
    ]));
    const linjer = [];
    if (d.pensionsindbetaling > 0) linjer.push(`Pensionsindbetaling trukket fra lønnen før skat: ${aar(d.pensionsindbetaling)}.`);
    if (d.am_bidrag > 0) linjer.push(`Heraf AM-bidrag: ${aar(d.am_bidrag)}.`);
    if (d.pensionstillaeg_foer_modregning > 0) {
      const udbetalt = a.kilder.find((k) => k.type === "pensionstillaeg")?.brutto ?? 0;
      linjer.push(`Pensionstillæg før modregning ${aar(d.pensionstillaeg_foer_modregning)}. Din anden indkomst (indtægtsgrundlaget) er ${aar(a.indtaegtsgrundlag)}, `
        + `så tillægget nedsættes med ${aar(d.pensionstillaeg_foer_modregning - udbetalt)} til ${aar(udbetalt)}.`);
    }
    if (d.formue_primo !== null) {
      const check = a.kilder.some((k) => k.type === "aeldrecheck");
      linjer.push(`Ældrecheck: din formue pr. 1. januar er ${aar(d.formue_primo)}, og grænsen er ${aar(d.formuegraense)}. `
        + (d.formue_primo > d.formuegraense ? "Formuen er over grænsen, så du får ingen ældrecheck."
          : check ? `Din tillægsprocent er ${a.tillaegsprocent} %, og du får ældrecheck.` : `Din tillægsprocent er ${a.tillaegsprocent} %, så du får ingen ældrecheck.`));
    }
    if (a.skat_kapitalindkomst > 0) linjer.push(`Afkastet af din opsparing er ${aar(a.kapitalindkomst)}. Skatten af det, ${aar(a.skat_kapitalindkomst)}, betales af opsparingen.`);
    if (a.aktieindkomst > 0) linjer.push(`Du sælger aktier med en gevinst på ${aar(a.aktieindkomst)}. Skatten af gevinsten er ${aar(a.skat_aktieindkomst)}.`);
    if (a.skat_aktiesparekonto > 0) linjer.push(`Skat af afkastet på aktiesparekontoen: ${aar(a.skat_aktiesparekonto)}.`);
    if (a.indskud_opsparing > 0) linjer.push(`Du indskyder ${aar(a.indskud_opsparing)} på aktiesparekontoen.`);
    indhold.push(...afsnit(...linjer));
  }
  if (n === "niveau3" && d) {
    const s = d.skat;
    indhold.push(...afsnit(e.niveau3));
    const typer = [["Bundskat", s.bundskat], ["Kommuneskat", s.kommuneskat], ["Kirkeskat", s.kirkeskat], ["Mellemskat", s.mellemskat],
      ["Topskat", s.topskat], ["Toptopskat", s.toptopskat], ["Nedslag for skatteloftet", -s.skatteloft_nedslag],
      ["Nedsættelse fra ægtefælle", -s.aegtefaelle_nedsaettelse], ["AM-bidrag", d.am_bidrag]].filter(([, x]) => Math.abs(x) >= 0.5);
    indhold.push(tabel("Årets skat pr. type", ["Skattetype", "Beløb"], [
      ...typer.map(([t, x]) => [t, aar(x)]),
      ...[["Skat af aktieindkomst", a.skat_aktieindkomst], ["Skat af aktiesparekonto", a.skat_aktiesparekonto]]
        .filter(([, x]) => x >= 0.5).map(([t, x]) => [t, aar(x)]),
      ["I alt (inkl. skat af opsparing)", aar(a.skat + a.skat_kapitalindkomst + a.skat_aktieindkomst + a.skat_aktiesparekonto)],
    ]));
    indhold.push(...afsnit(
      d.ligningsmaessige_fradrag > 0 ? `Ligningsmæssige fradrag (kun kommune- og kirkeskat): ${aar(d.ligningsmaessige_fradrag)}.` : "",
      `Realfaktor ${String(a.realfaktor.toFixed(4)).replace(".", ",")}: årets kroner gange realfaktoren giver dagens kroner.`,
      `Registerposter brugt i året: ${a.sporing.filter((id) => !id.startsWith("antagelse.")).map((id) => SATS_NAVNE[id] || id).join(", ")}.`));
  }
  $("#aar-forklaring-tekst").replaceChildren(...indhold);
}

/* ── "Hvornår kan jeg stoppe?" (feature 017, US3) ─────────────────────── */
async function findStopalder() {
  const svar = $("#stop-svar");
  const oenske = beloeb($("#oenske").value);
  if (!tilstand.aktuelleSvar.person.loen?.aarlig) {
    svar.replaceChildren(el("p", { tekst: "Skriv din løn under \"Dine oplysninger\", så kan vi finde ud af, hvornår du kan stoppe." }));
    return;
  }
  if (!oenske) { svar.replaceChildren(el("p", { tekst: "Skriv, hvor meget du vil have om måneden." })); return; }
  const knap = $("#stop-knap");
  knap.disabled = true;
  svar.replaceChildren(el("p", { tekst: "Vi afprøver hver alder …" }));
  try {
    const r = await kald("stopalder", JSON.stringify(tilstand.aktuelleSvar), idag(), oenske);
    if (!r.ok) { svar.replaceChildren(el("p", { tekst: r.fejl.besked })); return; }
    const d = r.data;
    const omfang = el("p", { class: "felt__hjaelp", tekst: `Vi har afprøvet alle ${d.afproevet} aldre fra ${d.fra} til ${d.til} år med din nuværende plan. Efter skat og i dagens kroner.` });
    const alder = d.kunne ? d.alder : d.bedste.alder;
    const brug = el("button", { type: "button", class: "knap knap--sekundaer", tekst: `Brug ${alder} år` });
    brug.addEventListener("click", () => {
      tilstand.aktuelleSvar.person.loen = { ...tilstand.aktuelleSvar.person.loen, stop_alder: alder };
      synkroniserFormular();
      genberegn();
    });
    svar.replaceChildren(
      el("p", { class: "forslag__resultat", tekst: d.kunne
        ? `Du kan stoppe som ${d.alder}-årig og få ca. ${kr(d.maaned)} kr. om måneden.`
        : `Det når du ikke før folkepensionen. Mest får du ved at stoppe som ${d.bedste.alder}-årig: ca. ${kr(d.bedste.maaned)} kr. om måneden.` }),
      omfang, brug);
  } catch {
    svar.replaceChildren(el("p", { tekst: "Det kunne ikke regnes lige nu. Prøv igen." }));
  } finally {
    knap.disabled = false;
  }
}

/* ── "Hvor skal næste krone hen?" (feature 021) ─────────────────────────── */
async function sammenlignNaesteKrone() {
  const svar = $("#naeste-svar");
  const beloebAar = beloeb($("#naeste-beloeb").value);
  if (!tilstand.aktuelleSvar.person.loen?.aarlig) {
    svar.replaceChildren(el("p", { tekst: "Skriv din løn under \"Dine oplysninger\", så kan vi sammenligne, hvor næste krone gør mest gavn." }));
    return;
  }
  if (!beloebAar) { svar.replaceChildren(el("p", { tekst: "Skriv et beløb om året." })); return; }
  const knap = $("#naeste-knap");
  knap.disabled = true;
  svar.replaceChildren(el("p", { tekst: "Vi regner hvert alternativ igennem …" }));
  try {
    const r = await kald("naeste_krone", JSON.stringify(tilstand.aktuelleSvar), idag(), beloebAar);
    if (!r.ok) { svar.replaceChildren(el("p", { tekst: r.fejl.besked })); return; }
    const d = r.data;
    const raekker = d.alternativer.map((a) => [
      a.titel + (a.loft_naaet ? " (loftet er nået)" : ""),
      `${kr(a.maaned)} kr.`, `${kr(a.forskel)} kr.`,
      a.fradrag_nu_aar ? `${kr(a.fradrag_nu_aar)} kr.` : "–",
      a.skat_senere_maaned || a.modregning_senere_maaned ? `${kr(a.skat_senere_maaned + a.modregning_senere_maaned)} kr.` : "–",
    ]);
    const bedst = d.alternativer[0];
    const indhold = [
      el("p", { class: "forslag__resultat", tekst: `Mest giver ${bedst.titel.toLowerCase()}: ca. ${kr(bedst.forskel)} kr. mere om måneden${d.par ? " for jer begge" : ""}.` }),
      tabel("Hvor skal næste krone hen", ["Hvor", "Fast beløb pr. md.", "Mere end i dag", "Skattefordel nu pr. år", "Skat og mindre tillæg senere pr. md."], raekker),
    ];
    if (d.faelde) {
      indhold.push(el("p", { tekst: `Ratepensionsfælden: Ratepensionen giver dig ${kr(d.faelde.fradrag_aar)} kr. i skattefordel om året nu. `
        + `Senere giver den ${kr(d.faelde.modregning_maaned)} kr. mindre om måneden i pensionstillæg og ældrecheck, og udbetalingen beskattes. `
        + `Derfor giver aldersopsparing ${kr(d.faelde.forskel_maaned)} kr. mere om måneden.` }));
    }
    indhold.push(el("p", { class: "felt__hjaelp", tekst: `Vi har afprøvet ${d.afproevet} måder at bruge ${kr(d.beloeb)} kr. om året før skat fra i dag til ${d.stop_alder} år. `
      + `Ratepensionen får hele beløbet og giver fradrag. De andre får det, ratepensionen koster efter skat: ${kr(d.pris)} kr. om året. `
      + `Så er din løn efter skat den samme i alle tilfælde. Det faste beløb er et gennemsnit fra ${d.stop_alder} år i dagens kroner. `
      + `Alle typer har samme afkast, selv om aktier i virkeligheden svinger mere. Det er et regnestykke, ikke et råd. ${d.kommer}` }));
    svar.replaceChildren(...indhold);
  } catch {
    svar.replaceChildren(el("p", { tekst: "Det kunne ikke regnes lige nu. Prøv igen." }));
  } finally {
    knap.disabled = false;
  }
}

async function opdaterFraPanel() {
  ryd();
  if (!validerTrin(1) || !validerTrin(2) || !validerTrin(3) || !validerTrin(6)) return;
  const status = $("#opdater-status");
  status.textContent = "Regner …";
  try {
    const svar = guideSvar();
    const { fejl, visning } = await hentBeregning(svar);
    if (fejl) { status.textContent = ""; visFejl(fejl.felt, fejl.besked); return; }
    tilstand.forrigeHovedtal = +$("#hovedtal").dataset.vaerdi;
    tilstand.mineSvar = structuredClone(svar);
    tilstand.aktuelleSvar = structuredClone(svar);
    tilstand.forbrugStart = null;
    tilstand.sidsteGyldige = structuredClone(svar);
    visResultat(visning, false);
    status.textContent = "Beregningen er opdateret.";
  } catch {
    status.textContent = "Beregningen kunne ikke gennemføres lige nu.";
  }
}

// 037: antagelserne for den person, hvis fane vises (fordeling, afkast, grundlag). Inflationen er husstandens.
function aktiveAntagelser() {
  const s = tilstand.aktuelleSvar;
  const p = s?.person?.partner;
  if (tilstand.hvem !== "partner" || !p?.profil) return s.antagelser;
  p.antagelser ??= { afkast_efter_pal: s.antagelser.afkast_efter_pal, beregningsgrundlag: s.antagelser.beregningsgrundlag,
    forbrugsprofil: [] };
  return p.antagelser;
}

function aktivSvar() {
  // Svarene for den person, resultatsiden viser: dine eller — under fanen "Partner" — partnerens
  // ordninger, opsættelse og afkast (037; inflationen er fælles). Ændringer skrives ind i husstandens svar.
  const s = tilstand.aktuelleSvar;
  const pp = s?.person?.partner?.profil;
  if (tilstand.hvem !== "partner" || !pp) return s;
  return { ordninger: pp.ordninger, person: { loen: pp.loen }, antagelser: {
    get afkast_efter_pal() { return s.person.partner.antagelser?.afkast_efter_pal ?? s.antagelser.afkast_efter_pal; },
    get inflation() { return s.antagelser.inflation; },
    get folkepension_opsaettelse_aar() { return pp.folkepension_opsaettelse_aar || 0; },
    set folkepension_opsaettelse_aar(n) { pp.folkepension_opsaettelse_aar = n; },
  } };
}

function ordningstitel(o) {
  const [kilde, nr] = String(o.id).split("#");  // 042: forløb n af en opdelt ratepension hedder "<id>#n"
  const g = [...tilstand.ordninger, ...tilstand.partnerOrdninger].find((x) => x.id === kilde);
  const selskab = g?.kilde ? g.kilde.split(" · ")[0] : null;
  const titel = selskab ? `${selskab} · ${TYPER[o.type].titel}` : TYPER[o.type].titel;
  return nr ? `${titel}, forløb ${nr}` : titel;
}

/* ── Feature 006: bjælker, der trækkes ───────────────────────────────── */
/* Bjælken (eller punktet) er selv kontrollen: træk med mus/finger, klik for ‹ ›, eller brug
   tastaturet. Alle tre veje går gennem saetVaerdi, og kernen regner, når ændringen er færdig. */

function tidslinjeRaekker(v) {
  // Én beskrivelse pr. række og kontrol: hvad den ændrer, grænser (fra kernen og registret) og tekst.
  const s = aktivSvar();
  const g = v.graenser;
  const aldre = v.graf.aldre;
  // 042: et forløb i en opdelt ratepension er sin egen række; kontrollerne ændrer forløbet.
  const forloeb = (o, d, i) => ({ id: `${o.id}#${i + 1}`, type: o.type,
    get udbetaling_start_alder() { return d.udbetaling_start_alder; }, set udbetaling_start_alder(n) { d.udbetaling_start_alder = n; },
    get udbetaling_aar() { return d.udbetaling_aar; }, set udbetaling_aar(n) { d.udbetaling_aar = n; } });
  const raekker = s.ordninger.flatMap((o) => (o.opdeling?.length ? o.opdeling.map((d, i) => forloeb(o, d, i)) : [o])).map((o) => {
    const titel = ordningstitel(o);
    const kildeId = String(o.id).split("#")[0];
    // Kapitalpension (009): portioner og omlægning vises som bjælke; kun ét beløb er et punkt.
    const form = o.type === "kapitalpension" ? (o.udbetalingsform || "engangs") : null;
    const engang = ENGANGSTYPER.has(o.type) && (form === null || form === "engangs");
    const tidligste = Math.ceil(g.ordninger[kildeId]?.tidligste ?? aldre[0]);
    const seneste = g.ordninger[kildeId]?.seneste;
    const sidsteRate = g.ordninger[kildeId]?.sidste_rate;
    const kontroller = {
      start: { navn: engang ? "Udbetales som" : "Start", label: `${titel}, ${engang ? "udbetales som" : "start"}`,
        ned: "Start 1 år tidligere", op: "Start 1 år senere", min: tidligste,
        get maks() {
          if (form === "engangs") return seneste;
          if (form === "portioner") return Math.max(tidligste, seneste - (o.udbetaling_aar || 2) + 1);
          // Ratepension: mindst 10 år inden fristen for sidste rate (ordningens egen, PBL § 11 A / § 8).
          if (sidsteRate && (o.type === "ratepension" || form === "ratepension"))
            return Math.max(tidligste, sidsteRate - g.ratepension_aar.min + 1);
          return Math.max(tidligste, aldre.at(-1));
        },
        hent: () => o.udbetaling_start_alder, saet: (n) => { o.udbetaling_start_alder = n; }, tekst: (n) => `${n} år` },
    };
    if (o.type === "ratepension" || form === "ratepension") {
      kontroller.varighed = { navn: "Varighed", label: `${titel}, varighed`, ned: "Varighed 1 år kortere", op: "Varighed 1 år længere",
        min: g.ratepension_aar.min,
        // Sidste rate senest som `sidsteRate`-årig: jo senere start, jo færre år.
        get maks() { return sidsteRate ? Math.max(g.ratepension_aar.min, sidsteRate - o.udbetaling_start_alder + 1) : g.ratepension_aar.maks; },
        hent: () => o.udbetaling_aar || g.ratepension_aar.min, saet: (n) => { o.udbetaling_aar = n; }, tekst: (n) => `${n} år` };
    }
    if (form === "portioner") {
      kontroller.varighed = { navn: "Portioner", label: `${titel}, antal portioner`, ned: "Portioner 1 færre", op: "Portioner 1 flere",
        min: 2, get maks() { return Math.max(2, seneste - o.udbetaling_start_alder + 1); },
        hent: () => o.udbetaling_aar || 2, saet: (n) => { o.udbetaling_aar = n; }, tekst: (n) => `${n} portioner` };
    }
    const iBuffer = ENGANGSTYPER.has(o.type) && !["ratepension", "livsvarig"].includes(form);
    return { id: o.id, type: o.type, titel, farve: TYPER[o.type].farve, engang, form,
      direkte: iBuffer && o.i_buffer === false, kontroller };
  });
  raekker.push({ id: "folkepension", type: "folkepension", titel: "Folkepension", farve: "--kilde-folkepension", engang: false,
    kontroller: { start: { navn: "Udskyd", label: "Folkepension, udskydelse", ned: "Udskyd 1 år mindre", op: "Udskyd 1 år mere",
      min: 0, maks: g.opsaettelse_maks,
      hent: () => s.antagelser.folkepension_opsaettelse_aar, saet: (n) => { s.antagelser.folkepension_opsaettelse_aar = n; },
      tekst: (n) => (n ? `${n} år (fra ${g.folkepensionsalder + n} år)` : `nej (fra ${g.folkepensionsalder} år)`) } } });
  // Feature 025 + 040 (2026-12-01): planen som én periode øverst, som en ratepension. Starten er stopalderen
  // (kan trækkes med en løn, ellers fast ved den første udbetaling); grebet er planens slutning. Slutningen
  // står fast, når starten flyttes, fordi varigheden regnes ud fra den.
  const loen = s.person?.loen;
  const ps = g.plan_slut;
  if (ps) {
    const start = () => (loen ? loen.stop_alder ?? g.stopalder.aktuel : g.stopalder.aktuel);
    const slut = () => aktiveAntagelser().plan_slut_alder ?? STANDARD_SLUT;
    raekker.unshift({ id: "plan", type: "plan", titel: "Din plan", farve: "--kilde-loen", engang: false, loen: !!loen,
      kontroller: {
        start: loen
          ? { navn: "Stopper", label: "Du stopper med at arbejde", ned: "Stop 1 år tidligere", op: "Stop 1 år senere",
            min: g.stopalder.min, maks: g.stopalder.maks, hent: start, saet: (n) => { loen.stop_alder = n; }, tekst: (n) => `${n} år` }
          : { navn: "Første udbetaling", label: "Din plan, første udbetaling", ned: "", op: "",
            min: g.stopalder.aktuel, maks: g.stopalder.aktuel, hent: start, saet: () => {}, tekst: (n) => `${n} år` },
        varighed: { navn: "Slutter", label: "Pengene skal række til og med", ned: "Slut 1 år tidligere", op: "Slut 1 år senere",
          get min() { return Math.max(1, ps.min - start() + 1); }, get maks() { return ps.maks - start() + 1; },
          hent: () => slut() - start() + 1,
          saet: (n) => { aktiveAntagelser().plan_slut_alder = slutAlder(start() + n - 1); },
          tekst: (n) => `til og med ${start() + n - 1} år` },
      } });
  }
  return raekker;
}

function spaend(r, v) {
  // Første og sidste udbetalingsalder for rækkens bjælke, ud fra borgerens aktuelle valg.
  const sidste = v.graf.aldre.at(-1);
  if (r.visning) return [v.graf.aldre[0], Math.min(sidste, aktiveAntagelser()?.plan_slut_alder ?? STANDARD_SLUT)];
  const start = r.kontroller.start.hent();
  if (r.id === "folkepension") return [v.graenser.folkepensionsalder + start, sidste];
  if (r.kontroller.varighed) return [start, start + r.kontroller.varighed.hent() - 1];
  return r.engang ? [start, start] : [start, sidste];
}

function periodeTekst(r, v) {
  const [fra, til] = spaend(r, v);
  if (r.visning) return `boligskat ca. ${kr(r.skat)} kr. om måneden nu · til og med ${til} år`;
  if (r.id === "plan") return r.loen ? `stop som ${fra} år · pengene rækker til og med ${til} år` : `${fra}–${til} år · pengene rækker til og med ${til} år`;
  const hvor = r.direkte ? "udbetales direkte" : "til buffer";
  if (r.form === "portioner") return `${fra}–${til} år · ${r.kontroller.varighed.hent()} portioner · ${hvor}`;
  if (r.form === "ratepension") return `${fra}–${til} år · omlagt til ratepension`;
  if (r.form === "livsvarig") return `fra ${fra} år, livsvarig · omlagt til livrente`;
  if (r.kontroller.varighed) return `${fra}–${til} år`;
  if (r.engang) return `${fra} år · ${hvor}`;
  return `fra ${fra} år, livsvarig`;
}

function tegnTidslinje(v) {
  if (!v) return;
  const fokus = document.activeElement?.dataset?.kontrol;  // bevar fokus, når rækkerne tegnes igen
  tilstand.tlRaekker = tidslinjeRaekker(v);
  const raekker = tilstand.tlRaekker.map((r) => {
    const bjaelke = r.visning  // 014a: en bolig er kun visning, ingen kontrol
      ? el("div", { class: "tl-bjaelke tl-bjaelke--visning", style: `--farve: var(${r.farve})`, "aria-hidden": "true" })
      : el("div", { class: `tl-bjaelke${r.engang ? " tl-bjaelke--engang" : ""}${r.direkte ? " tl-bjaelke--direkte" : ""}`, style: `--farve: var(${r.farve})`,
        role: "slider", tabindex: "0", "data-kontrol": `${r.id}:start` });
    const greb = r.kontroller.varighed
      ? el("div", { class: "tl-greb", style: `--farve: var(${r.farve})`, role: "slider", tabindex: "0", "data-kontrol": `${r.id}:varighed` })
      : null;
    if (!r.visning) forbindKontrol(bjaelke, r, r.kontroller.start);
    if (greb) forbindKontrol(greb, r, r.kontroller.varighed);
    // En fast start (planen uden løn) har ingen knapper.
    const trin = Object.entries(r.kontroller).filter(([, k]) => k.min !== k.maks).map(([noegle, k]) => {
      const knap = (retning) => {
        const b = el("button", { type: "button", class: "tl-trinknap", "aria-label": retning < 0 ? k.ned : k.op,
          "data-kontrol": `${r.id}:${noegle}:${retning}`, tekst: retning < 0 ? "‹" : "›" });
        b.addEventListener("click", () => saetVaerdi(r, k, k.hent() + retning, true));
        return b;
      };
      return el("div", { class: "tl-trin__gruppe", "data-noegle": noegle },
        el("span", { class: "tl-trin__navn", tekst: k.navn }), knap(-1), el("output", { class: "tl-trin__vaerdi" }), knap(1));
    });
    return el("div", { class: "tl-raekke", "data-id": r.id, "data-type": r.type },
      el("div", { class: "tl-hoved" }, el("strong", { tekst: r.titel }), el("span", { class: "tl-periode" })),
      el("div", { class: "tl-spor" }, bjaelke, greb),
      el("div", { class: "tl-trin", hidden: tilstand.valgtRaekke !== r.id }, trin));
  });
  $("#tidslinje").replaceChildren(...raekker);
  tilstand.tlRaekker.forEach((r) => opdaterRaekke(r));
  placerBjaelker();
  if (fokus) $(`[data-kontrol="${fokus}"]`)?.focus();
}

function opdaterRaekke(r) {
  // Tekst, ARIA og knapper følger borgerens valg med det samme — tallene kommer fra kernen bagefter.
  const raekke = $(`.tl-raekke[data-id="${r.id}"]`);
  if (!raekke) return;
  $(".tl-periode", raekke).textContent = periodeTekst(r, tilstand.v);
  for (const [noegle, k] of Object.entries(r.kontroller)) {
    const n = k.hent();
    const kontrol = $(`[data-kontrol="${r.id}:${noegle}"]`, raekke);
    kontrol.setAttribute("aria-label", k.label);
    kontrol.setAttribute("aria-valuemin", k.min);
    kontrol.setAttribute("aria-valuemax", k.maks);
    kontrol.setAttribute("aria-valuenow", n);
    kontrol.setAttribute("aria-valuetext", k.tekst(n));
    const gruppe = $(`.tl-trin__gruppe[data-noegle="${noegle}"]`, raekke);
    if (!gruppe) continue;  // fast start uden knapper
    $(".tl-trin__vaerdi", gruppe).textContent = k.tekst(n);
    $(`[data-kontrol="${r.id}:${noegle}:-1"]`, gruppe).disabled = n <= k.min;
    $(`[data-kontrol="${r.id}:${noegle}:1"]`, gruppe).disabled = n >= k.maks;
  }
}

function saetVaerdi(r, k, ny, regn) {
  const n = Math.min(k.maks, Math.max(k.min, Math.round(ny)));
  if (n === k.hent()) return false;
  k.saet(n);
  synkroniserFormular();
  opdaterRaekke(r);
  placerBjaelker();
  if (regn) genberegn(r.id);
  return true;
}

function vaelgRaekke(id) {
  tilstand.valgtRaekke = tilstand.valgtRaekke === id ? null : id;
  $$(".tl-raekke").forEach((raekke) => { $(".tl-trin", raekke).hidden = raekke.dataset.id !== tilstand.valgtRaekke; });
}

const TASTER = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -5, PageUp: 5 };

// Tastatur og træk for en kontrol (006). Boligens salgsår (014c) bruger samme mønster med sin egen akse.
function forbindKontrol(kontrol, r, k, {
  saet = (ny, regn) => saetVaerdi(r, k, ny, regn), prAar = () => tilstand.prAar,
  klik = () => vaelgRaekke(r.id), regn = () => genberegn(r.id) } = {}) {
  kontrol.addEventListener("keydown", (e) => {
    let ny;
    if (e.key in TASTER) ny = k.hent() + TASTER[e.key];
    else if (e.key === "Home") ny = k.min;
    else if (e.key === "End") ny = k.maks;
    else return;
    e.preventDefault();
    saet(ny, true);
  });
  kontrol.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    e.stopPropagation();
    kontrol.setPointerCapture(e.pointerId);
    const x0 = e.clientX;
    const v0 = k.hent();
    let traekker = false;
    const flyt = (m) => {
      const dx = m.clientX - x0;
      if (!traekker && Math.abs(dx) < 4) return;  // under 4 px er et klik
      traekker = true;
      kontrol.classList.add("tl-aktiv");
      saet(v0 + Math.round(dx / prAar()), false);
    };
    const slip = () => {
      kontrol.removeEventListener("pointermove", flyt);
      kontrol.removeEventListener("pointerup", slip);
      kontrol.removeEventListener("pointercancel", slip);
      kontrol.classList.remove("tl-aktiv");
      if (!traekker) klik();
      else if (k.hent() !== v0) regn();
    };
    kontrol.addEventListener("pointermove", flyt);
    kontrol.addEventListener("pointerup", slip);
    kontrol.addEventListener("pointercancel", slip);
  });
}

/* ── Feature 007: find bedste plan ─────────────────────────────────────── */
/* Kernen afprøver kombinationer i workeren og finder det højeste faste beløb hele perioden. Siden 036
   bruges den bedste plan med det samme, både ved start og fra knappen (007b), og kan fortrydes. */
const svarNoegle = () => JSON.stringify(tilstand.aktuelleSvar);
const stortTal = (n) => (n >= 1e6 ? `${String(+(n / 1e6).toFixed(1)).replace(".", ",")} mio.` : kr(n));

const FORM_TEKST = {
  engangs: () => "ét beløb",
  portioner: (aar) => `i portioner over ${aar} år`,
  ratepension: (aar) => `ratepension over ${aar} år`,
  livsvarig: () => "livrente",
};

function aendringTekst(a, engang) {
  if (a.felt === "form") return `${FORM_TEKST[a.fra.form](a.fra.aar)} → ${FORM_TEKST[a.til.form](a.til.aar)}`;
  if (a.felt === "varighed") return `varighed ${a.fra} → ${a.til} år`;
  if (a.felt === "opsaettelse") return `udskyd ${a.fra} → ${a.til} år`;
  if (a.felt === "opdeling")  // 042 US3
    return `del op i ${a.til.length} forløb: ` + a.til.map((d) => `${decimal(d.andel_pct)} % fra ${d.udbetaling_start_alder} år i ${d.udbetaling_aar} år`).join(" og ")
      + " (spørg dit pensionsselskab, om de kan dele den)";
  return `${engang ? "udbetales som" : "start"} ${a.fra} → ${a.til} år`;
}

// Feature 020c: sådan har vi fundet forslaget, på det valgte niveau, med søgningens omfang (Princip V).
function optimeringForklaring(d) {
  const boks = el("details", { class: "laes", "data-optimering": "" },
    el("summary", { tekst: "Sådan har vi fundet forslaget" }), el("div", { class: "laes__tekst" }));
  tegnOptimeringForklaring(boks, d);
  return boks;
}

function tegnOptimeringForklaring(boks, d) {
  const e = emne("optimering");
  if (!e) return;
  const n = tilstand.niveau ?? gemtNiveau();
  const tekster = [e[n]];
  if (d.forbedret) tekster.push(`Det bedste, vi fandt, giver ${kr(d.efter)} kr. om måneden i stedet for ${kr(d.foer)} kr.`);
  if (n !== "niveau1") tekster.push("Målet er det højeste faste beløb hele perioden. Et forslag må ikke give nye år uden indkomst.");
  if (n === "niveau3") {
    tekster.push(`Søgerum: startalder, varighed, udbetalingsform og opsættelse af folkepensionen inden for lovens grænser. `
      + `Afprøvet: ${kr(d.evalueret)} af ${kr(d.mulige)} mulige kombinationer (${d.udtoemmende ? "alle" : "ikke alle"}). `
      + "Søgningen er deterministisk: samme input giver samme forslag.");
  }
  tekster.push(emne("forbehold")[n]);
  $(".laes__tekst", boks).replaceChildren(...afsnit(...tekster));
}

const PUNKT_PX = 24;  // engangsbeløb og greb: mindst 24×24 px (WCAG 2.5.8)

function placerBjaelker() {
  // Bjælkerne følger grafens aldersakse: samme første/sidste år og samme pixel pr. år.
  const v = tilstand.v;
  if (!v || !tilstand.tlRaekker) return;
  const aldre = v.graf.aldre;
  const graf = tilstand.graf;
  // Personens egen tidslinje: efter fanen "Samlet" findes også husstandens (skjult) først i siden.
  const spor = $("#tidslinje .tl-spor");
  if (!spor) return;
  const bredde = spor.getBoundingClientRect().width;
  if (!bredde) return;  // skjult; placeres, når tidslinjen vises (grafens onResize eller panelet)
  let x0, prAar;
  if (graf?.scales?.x && aldre.length > 1) {
    const ramme = graf.canvas.getBoundingClientRect();
    const forskydning = ramme.left - spor.getBoundingClientRect().left;
    prAar = (graf.scales.x.getPixelForValue(aldre.length - 1) - graf.scales.x.getPixelForValue(0)) / (aldre.length - 1);
    x0 = forskydning + graf.scales.x.getPixelForValue(0) - prAar / 2;
  }
  // Passer grafens akse ikke i sporet (fx en forældet skala eller en graf, der er bredere end sporet), bruges
  // sporets egen skala. Bjælkerne må aldrig gå ud over sporet (fundet i produktion 2026-11-23).
  if (!(prAar > 0) || x0 < -1 || x0 + aldre.length * prAar > bredde + 1) {
    prAar = bredde / aldre.length;
    x0 = 0;
  }
  tilstand.prAar = prAar;
  const placer = (e, start, slut, engang) => {
    const fra = Math.max(start, aldre[0]) - aldre[0];
    const til = Math.min(slut, aldre.at(-1)) - aldre[0] + 1;
    if (engang) {
      e.style.left = `${x0 + (fra + 0.5) * prAar - PUNKT_PX / 2}px`;
      e.style.width = "";
    } else {
      e.style.left = `${x0 + fra * prAar}px`;
      e.style.width = `${Math.max(PUNKT_PX, (til - fra) * prAar)}px`;
    }
    return til;
  };
  tilstand.tlRaekker.forEach((r) => {
    const raekke = $(`.tl-raekke[data-id="${r.id}"]`);
    if (!raekke) return;
    const b = $(".tl-bjaelke", raekke);
    const [start, slut] = spaend(r, v);
    b.dataset.start = start;
    b.dataset.slut = slut;
    const til = placer(b, start, slut, r.engang);
    const greb = $(".tl-greb", raekke);
    // Grebet holdes i sporet, også når perioden når aksens sidste år (planens slutning, 2026-12-01).
    if (greb) greb.style.left = `${Math.min(bredde - PUNKT_PX, Math.max(0, x0 + til * prAar - PUNKT_PX / 2))}px`;
  });
}

function visResultat(v, foersteGang = true) {
  $("#guide").hidden = true;
  $("#resultat").hidden = false;
  $("#menu").hidden = false;
  $("#ny-beregning").hidden = false;
  tilstand.vDig = v;
  tilstand.husstand = v.husstand ?? null;
  if (!tilstand.husstand) tilstand.hvem = "dig";
  $("#person-faner").hidden = !tilstand.husstand;
  visHvem(foersteGang);
  regnUsikkerhed();
  regnRentestress();
  regnEfterladt();
  if (foersteGang) findBedstePlanAutomatisk(); else tegnPlanLinje();
}

/* ── Feature 007b: den bedste plan med det samme ──────────────────────── */
// Efter den første beregning finder kernen den bedste plan for dine udbetalinger (og din partners)
// og viser den som hovedtallet. Uden stopalder starter ingen ordning før folkepensionsalderen.
// Din egen plan står under hovedtallet, og du kan skifte tilbage.
let autoNr = 0;

function anvendPlan(svar, hvem, plan) {
  const pp = svar.person?.partner?.profil;
  const ordninger = hvem === "partner" ? pp.ordninger : svar.ordninger;
  for (const [id, felter] of Object.entries(plan.ordninger)) Object.assign(ordninger.find((o) => o.id === id), felter);
  if (hvem === "partner") pp.folkepension_opsaettelse_aar = plan.folkepension_opsaettelse_aar;
  else svar.antagelser.folkepension_opsaettelse_aar = plan.folkepension_opsaettelse_aar;
}

/* ── Feature 032: "Finder bedste plan …" ──────────────────────────────── */
// Mens den bedste plan søges, står der en tekst i stedet for den egne plans beløb (fx 0 kr.).
// Kun visning: tallet kommer fra kernen som før (dataset.vaerdi).
function skrivHovedtal(maaned) {
  $("#hovedtal").dataset.vaerdi = maaned;
  if (!tilstand.soeger) $("#hovedtal").textContent = `${kr(maaned)} kr.`;
}

function planKlar() {
  if (tilstand.soeger) {
    tilstand.soeger = false;
    $("#hovedtal").textContent = `${kr(+$("#hovedtal").dataset.vaerdi)} kr.`;
  }
  document.body.dataset.plan = "klar";
  tegnScenarier();  // 043: "Gem som scenarie" kan bruges igen
}

async function findBedstePlanAutomatisk() {
  const nr = ++autoNr;
  document.body.dataset.plan = "";  // "klar", når den bedste plan er fundet og vist
  tilstand.soeger = true;
  $("#hovedtal").textContent = "Finder bedste plan …";
  const linje = $("#hovedtal-plan");
  const fremdrift = el("progress", { max: 1, value: 0, "aria-label": "Finder den bedste plan" });
  linje.replaceChildren(fremdrift);  // teksten står i hovedtallet (032)
  linje.hidden = false;
  // 036: statuslinjen med fremdrift og Afbryd. Kernen kan ikke stoppes midtvejs, så workeren genstartes.
  const fremdrift2 = el("progress", { max: 1, value: 0, "aria-label": "Afprøver kombinationer" });
  const afbryd = el("button", { type: "button", class: "knap knap--tekst", id: "optimer-afbryd", tekst: "Afbryd" });
  afbryd.addEventListener("click", afbrydSoegning);
  tegnPlanStatus();
  $("#plan-status-mere").replaceChildren(fremdrift2, afbryd);
  const egen = structuredClone(tilstand.aktuelleSvar);
  tilstand.soegNoegle = JSON.stringify(egen);
  const egenMaaned = +$("#hovedtal").dataset.vaerdi;
  const bedste = structuredClone(egen);
  const aendringer = [];
  try {
    const hvem = tilstand.husstand ? ["dig", "partner"] : ["dig"];
    for (const [i, h] of hvem.entries()) {
      const r = await kaldMedFremdrift("optimer", [JSON.stringify(bedste), idag(), h],
        (andel) => { fremdrift.value = fremdrift2.value = (i + andel) / hvem.length; });
      if (nr !== autoNr) return;
      if (r.ok && i === 0) tilstand.forslagVist = r.data;  // forklaringen (020c)
      if (r.ok && r.data.forbedret) {
        anvendPlan(bedste, h, r.data.plan);
        aendringer.push(...r.data.aendringer.map((a) => ({ ...a, hvem: h })));
      }
    }
  } catch {
    if (nr === autoNr) { linje.hidden = true; planKlar(); tegnPlanLinje(); }
    return;
  }
  if (nr !== autoNr || svarNoegle() !== JSON.stringify(egen)) return;  // planen er ændret imens
  if (!aendringer.length) {
    tilstand.planer = { egen, bedste: egen, egenMaaned, aendringer: [], vist: "bedste", ingenForbedring: true };
    planKlar();
    tegnPlanLinje();
    return;
  }
  tilstand.planer = { egen, bedste, egenMaaned, aendringer, vist: "bedste" };
  skiftPlan("bedste");
}

function skiftPlan(hvilken) {
  const p = tilstand.planer;
  p.vist = hvilken;
  tilstand.aktuelleSvar = structuredClone(p[hvilken]);
  synkroniserFormular();
  tegnTidslinje(tilstand.v);
  genberegn();
}

function afbrydSoegning() {
  autoNr++;
  startMotor();
  hentKommuner();
  $("#hovedtal-plan").hidden = true;
  planKlar();
  tegnPlanLinje();
  regnUsikkerhed();  // scenarierne blev afbrudt med workeren
  regnRentestress();
  regnEfterladt();
  $("#optimer-knap").focus();
}

/* ── Feature 036: status for planen ────────────────────────────────────── */
// Tilstanden udledes af den viste plan sammenlignet med planerne fra seneste søgning, så den er rigtig efter
// enhver ændring: bjælker, fordeling, data, afkast eller grundlag. Tal og grafer regnes stadig med det samme.
const GRUNDLAG_NAVN = { branchestandard: "pensionsselskabernes forventninger", egne: "dine egne forventninger" };

function udenGrundlag(svar) {
  const s = structuredClone(svar);
  delete s.antagelser.beregningsgrundlag;
  if (s.person?.partner?.antagelser) delete s.person.partner.antagelser.beregningsgrundlag;  // 037
  return JSON.stringify(s);
}

function planTilstand() {
  if (tilstand.soeger) return "soeger";
  const p = tilstand.planer;
  if (!p) return "ingen";
  const n = svarNoegle();
  if (n === JSON.stringify(p.bedste)) return p.ingenForbedring ? "allerede" : "bedste";
  if (n === JSON.stringify(p.egen)) return "egen";
  const u = udenGrundlag(tilstand.aktuelleSvar);
  return u === udenGrundlag(p.bedste) || u === udenGrundlag(p.egen) ? "grundlag" : "aendret";
}

function tegnPlanStatus() {
  const t = planTilstand();
  const p = tilstand.planer;
  const igen = t === "aendret" || t === "grundlag";
  const knap = $("#optimer-knap");
  knap.textContent = igen ? "Find bedste plan igen" : "Find bedste plan";
  knap.classList.toggle("knap--primaer", igen);
  knap.classList.toggle("knap--sekundaer", !igen);
  knap.disabled = t === "soeger";
  const mere = p && p.bedsteMaaned > p.egenMaaned ? `${kr(p.bedsteMaaned - p.egenMaaned)} kr.` : "mere";
  const tekst = {
    soeger: "Finder bedste plan …",
    ingen: "",
    bedste: "✓ Du ser den bedste plan, vi har fundet.",
    allerede: "✓ Din plan er allerede den bedste, vi kan finde.",
    egen: `Du ser din egen plan. Den bedste plan, vi har fundet, giver ${mere === "mere" ? "mere" : `${mere} mere`} om måneden.`,
    grundlag: `Planen er fundet med ${GRUNDLAG_NAVN[p?.bedste.antagelser.beregningsgrundlag] ?? "andre forventninger"}. `
      + `Nu regner du med ${GRUNDLAG_NAVN[tilstand.grundlag]}, så den er måske ikke længere den bedste. `
      + 'Tryk "Find bedste plan igen" for at finde den bedste plan med dem.',
    aendret: tilstand.forbrugStart
      ? "Du har ændret fordelingen. Tallene er regnet med den, men planen er ikke længere den bedste, vi har fundet. "
        + 'Når du er færdig, så tryk "Find bedste plan igen". Så finder vi den plan, der passer bedst til din fordeling.'
      : "Du har ændret planen. Tallene er regnet med dine ændringer, men planen er ikke længere den bedste, vi har fundet. "
        + 'Tryk "Find bedste plan igen", når du er færdig.',
  }[t];
  const status = $("#plan-status");
  status.dataset.tilstand = t;
  if (status.textContent !== tekst) status.textContent = tekst;
  if (t === "soeger") return;  // fremdrift og Afbryd står i #plan-status-mere
  const mereBoks = $("#plan-status-mere");
  const d = ["bedste", "egen", "allerede"].includes(t) ? tilstand.forslagVist : null;
  if (mereBoks.dataset.d === (d ? JSON.stringify(d) : "") && !$("#optimer-afbryd")) return;  // fold-ud bevarer sin tilstand
  mereBoks.dataset.d = d ? JSON.stringify(d) : "";
  mereBoks.replaceChildren(...(d ? [optimeringForklaring(d)] : []));
}

function tegnPlanLinje() {
  // Beløbet (032) vises, så snart der er et nyt resultat for en anden plan end den, vi søger fra:
  // den bedste plan, eller fordi borgeren har ændret planen imens (så kasseres søgningen).
  if (tilstand.soeger && svarNoegle() !== tilstand.soegNoegle) planKlar();
  tegnPlanStatus();
  if (tilstand.soeger) return;  // fremdriften står i linjen (032)
  const p = tilstand.planer;
  const linje = $("#hovedtal-plan");
  const t = planTilstand();
  if (!p || tilstand.hvem !== "dig") { linje.hidden = true; return; }  // beløbene er dine
  if (t === "aendret" || t === "grundlag" || t === "allerede") {
    linje.replaceChildren(el("p", { tekst: {
      aendret: 'Du har ændret planen, så den er ikke længere den bedste, vi har fundet. Se "Find bedste plan" under grafen.',
      grundlag: 'Planen er fundet med andre forventninger, så den er måske ikke længere den bedste. Se "Find bedste plan" under grafen.',
      allerede: "Din plan er allerede den bedste, vi kan finde.",
    }[t] }));
    linje.hidden = false;
    return;
  }
  const maaned = +$("#hovedtal").dataset.vaerdi;
  if (p.vist === "bedste") p.bedsteMaaned = maaned;
  const liste = el("ul", { class: "forslag__liste" }, p.aendringer.map((a) => {
    const [kid, nr] = String(a.id).split("#");  // 042a: et forløb i en opdelt ratepension hedder "<id>#n"
    const kilde = (a.hvem === "partner" ? tilstand.aktuelleSvar.person.partner.profil.ordninger : tilstand.aktuelleSvar.ordninger)
      .find((x) => x.id === kid);
    const o = kilde && nr ? { ...kilde, id: a.id } : kilde;
    const titel = (o ? ordningstitel(o) : "Folkepension") + (a.hvem === "partner" ? " (din partner)" : "");
    return el("li", {}, el("strong", { tekst: `${titel}: ` }), aendringTekst(a, o && ENGANGSTYPER.has(o.type)));
  }));
  const knap = el("button", { type: "button", class: "knap knap--tekst",
    tekst: p.vist === "bedste" ? "Brug min egen plan" : "Brug den bedste plan" });
  knap.addEventListener("click", () => skiftPlan(p.vist === "bedste" ? "egen" : "bedste"));
  linje.replaceChildren(
    el("p", { tekst: p.vist === "bedste"
      ? `Det er den bedste plan, vi har fundet. Med din egen plan får du ${kr(p.egenMaaned)} kr. om måneden.`
      : `Det er din egen plan. Den bedste plan, vi har fundet, giver ${kr(p.bedsteMaaned)} kr. om måneden.` }),
    el("details", {}, el("summary", { tekst: "Det har vi ændret" }), liste),
    knap);
  linje.hidden = false;
  tegnPlanStatus();  // bedsteMaaned er sat
}

/* ── Usikkerhed om afkast og inflation (feature 018) ──────────────────── */
// Scenarierne regnes i baggrunden, ét ad gangen, efter resultatet. En ny beregning afbryder
// løkken, så den højst venter på ét scenarie i motorens kø.
let usikkerhedNr = 0;

async function regnUsikkerhed() {
  const nr = ++usikkerhedNr;
  const svar = JSON.stringify(tilstand.aktuelleSvar);
  tilstand.usikkerhed = null;
  tegnUsikkerhed();
  try {
    const liste = await kald("scenarier", svar);
    const raekker = [];
    for (const s of liste) {
      if (nr !== usikkerhedNr) return;
      const r = await kald("scenarie", svar, idag(), s.afkast, s.inflation, s.plan_slut_alder, s.stress ?? 0);
      raekker.push({ ...s, beloeb: r.ok ? r.data : null });
    }
    if (nr !== usikkerhedNr) return;
    tilstand.usikkerhed = raekker;
    tegnUsikkerhed();
  } catch { /* spændet er en ekstra oplysning; resultatet står stadig */ }
}

/* Afkastet i tabellen; med gode eller dårlige år først (023a): årenes afkast og så det normale. */
function afkastTekst(r) {
  const f = r.beloeb?.forloeb;
  if (!f) return procent(r.afkast);
  const aar = Object.keys(f);
  return `${procent(f[aar[0]])} i ${aar[0]}–${aar.at(-1)}, derefter ${procent(r.afkast)}`;
}

function tegnUsikkerhed() {
  const linje = $("#hovedtal-spaend");
  const u = tilstand.usikkerhed;
  if (!u) {
    linje.textContent = "Regner, hvor meget beløbet kan svinge …";
    $("#usikkerhed").hidden = true;
    return;
  }
  const hvem = tilstand.hvem;
  const eget = +$("#hovedtal").dataset.vaerdi;
  const a = tilstand.aktuelleSvar.antagelser;
  // 040: levetidsrækkerne er relative til den viste persons egen slutalder (`forskel`).
  const egne = hvem === "samlet" ? a : aktiveAntagelser();
  const egenSlut = egne.plan_slut_alder ?? STANDARD_SLUT;
  const slutFor = (r) => (r.forskel === undefined ? egenSlut
    : Math.min(+$("#r-plan-slut").max, Math.max(+$("#r-plan-slut").min, egenSlut + r.forskel)));
  const raekker = [{ titel: "Dit valg", afkast: a.afkast_efter_pal, inflation: a.inflation, plan_slut_alder: null, vaerdi: eget },
    ...u.map((r) => ({ ...r, vaerdi: r.beloeb ? r.beloeb[hvem] : null }))];
  // Spændet gælder afkast og inflation (018). Levetid (019) og rækkefølgen af gode og dårlige år
  // (023a) er andre spørgsmål og står kun i tabellen.
  const tal = raekker.filter((r) => r.plan_slut_alder === null && !r.stress).map((r) => r.vaerdi).filter((x) => x !== null && x !== undefined);
  const min = Math.min(...tal);
  const max = Math.max(...tal);
  const prognose = hvem === "samlet" ? null : tilstand.v?.hovedtal?.prognose;
  if (tilstand.v?.grundlag?.type === "branchestandard") {
    // 035: branchens benævnelser (henstillingen pkt. 6.1), efter skat.
    linje.replaceChildren(prognose
      ? `Udbetaling ved højt afkast: ca. ${kr(prognose.hoej)} kr. Ved lavt afkast: ca. ${kr(prognose.lav)} kr. Om måneden efter skat. `
      : "Udbetalingen ved højt og lavt afkast står ved hver af jer. ", el("a", { href: "#usikkerhed", tekst: "Se hvordan" }));
  } else {
    linje.replaceChildren(`Hvis afkast og inflation bliver anderledes: mellem ${kr(min)} og ${kr(max)} kr. `,
      el("a", { href: "#usikkerhed", tekst: "Se hvordan" }));
  }
  $("#usikkerhed").hidden = false;
  $("#usikkerhed-tabel").replaceChildren(el("table", {},
    el("caption", { class: "sr-only", tekst: "Det faste beløb om måneden efter skat i dagens kroner ved andet afkast og anden inflation" }),
    el("thead", {}, el("tr", {}, ...["Scenarie", "Afkast", "Inflation", "Planen rækker til", "Fast beløb om måneden"].map((x) => el("th", { scope: "col", tekst: x })))),
    el("tbody", {}, raekker.map((r) => el("tr", {}, el("th", { scope: "row", tekst: r.titel }),
      el("td", { tekst: tilstand.v?.grundlag?.type === "branchestandard" ? "Som selskaberne" : afkastTekst(r) }),
      el("td", { tekst: tilstand.v?.grundlag?.type === "branchestandard" ? "Som selskaberne" : procent(r.inflation) }),
      el("td", { tekst: `${slutFor(r)} år` }),
      el("td", { tekst: r.vaerdi === null || r.vaerdi === undefined ? "–" : `${kr(r.vaerdi)} kr.` }))))));
  // Lever du længere end planen (019): kun for én person, ikke under "Samlet".
  const efter = u.find((r) => r.beloeb?.efter_plan)?.beloeb.efter_plan[hvem];
  const linje2 = $("#usikkerhed-efter");
  linje2.hidden = hvem === "samlet" || efter === null || efter === undefined;
  if (!linje2.hidden) {
    const rest = egne.rest_ved_plan_slut ? `, så der er ${kr(egne.rest_ved_plan_slut)} kr. tilbage` : "";
    linje2.textContent = `Planen bruger ${hvem === "partner" ? "din partners" : "din"} opsparing til og med ${egenSlut} år${rest}. `
      + `Lever ${hvem === "partner" ? "din partner" : "du"} længere, er der derefter ca. ${kr(efter)} kr. om måneden fra folkepension, ATP og livrente, i dagens kroner.`;
  }
}

/* ── Feature 022: hvis en af jer dør ──────────────────────────────────────
   Kernen regner (efterladte.py); her vises kun dens tal. Rolig tone: "efter" er ikke rød (Princip X). */
let efterladtNr = 0;
const efterladtAlder = { partner: null, dig: null };  // null = forventet levealder

async function regnEfterladt() {
  const nr = ++efterladtNr;
  const sek = $("#efterladt");
  sek.hidden = !tilstand.husstand;
  if (sek.hidden) return;
  tilstand.efterladt = {};
  tegnEfterladt();
  const svar = JSON.stringify(tilstand.aktuelleSvar);
  try {
    for (const hvem of ["partner", "dig"]) {
      const r = await kald("efterladt", svar, idag(), hvem, efterladtAlder[hvem]);
      if (nr !== efterladtNr) return;
      tilstand.efterladt[hvem] = r;
      tegnEfterladt();
    }
  } catch { /* en ekstra oplysning; resultatet står stadig */ }
}

const EFTERLADT_TEKST = {
  enlig: (s) => `${s.Hvem} får folkepension som enlig fra det år.`,
  efterlevelsespension: (s, b) => `${s.Hvem} får begges folkepension i tre måneder: ca. ${kr(b)} kr. ekstra i alt.`,
  rater: (s, b) => `${s.Afdoedes} ratepension fortsætter til ${s.til}, som den var planlagt: ca. ${kr(b)} kr. i alt.`,
  livrente: (s, b) => `${s.Afdoedes} livrente fortsætter til ${s.til}: ca. ${kr(b)} kr. i alt.`,
  livrente_ophoerer: (s) => `${s.Afdoedes} livrente stopper, fordi vi ikke kender en dækning til efterladte.`,
  arv: (s, b) => `Ca. ${kr(b)} kr. kommer i ${s.hvis} opsparing fra pensioner og opsparing efter skat og afgift.`,
  boafgift: (s, b) => `Heraf er der trukket ca. ${kr(b)} kr. i boafgift.`,
  EFTERLADT_SAMLEVER_TESTAMENTE: (s) => `I er ikke gift. Uden et testamente arver ${s.hvem_til} kun de pensioner, `
    + `${s.hvem_til} er indsat som begunstiget til, og ikke ${s.afdoedes} opsparing.`,
  EFTERLADT_SAMLEVER_BOLIG: (s) => `I er ikke gift. Uden et testamente arver ${s.hvem_til} ikke ${s.afdoedes} del af boligen.`,
};

function tegnEfterladt() {
  const d = tilstand.efterladt || {};
  const linjer = [];
  for (const hvem of ["partner", "dig"]) {
    const tr = $(`#efterladt tr[data-hvem="${hvem}"]`);
    const input = $(`#efterladt-alder-${hvem}`);
    const fejl = $(`#efterladt-fejl-${hvem}`);
    const r = d[hvem];
    const ok = r?.ok;
    fejl.hidden = !r || ok;
    input.removeAttribute("aria-invalid");
    if (r && !ok) {
      fejl.textContent = r.fejl.besked;
      input.setAttribute("aria-invalid", "true");
    }
    if (ok && document.activeElement !== input) input.value = r.data.alder;
    $('[data-felt="foer"]', tr).textContent = ok ? `${kr(r.data.foer)} kr.` : "–";
    $('[data-felt="efter"]', tr).textContent = ok ? `${kr(r.data.efter)} kr.` : "–";
    if (!ok) continue;
    const s = hvem === "partner"
      ? { Hvem: "Du", hvem_til: "du", til: "dig", hvis: "din", Afdoedes: "Din partners", afdoedes: "din partners" }
      : { Hvem: "Din partner", hvem_til: "din partner", til: "din partner", hvis: "din partners", Afdoedes: "Din", afdoedes: "din" };
    const titel = hvem === "partner" ? `Hvis din partner dør som ${r.data.alder}-årig` : `Hvis du dør som ${r.data.alder}-årig`;
    const punkter = r.data.aendringer.map((a) => EFTERLADT_TEKST[a.kode]?.(s, a.beloeb)).filter(Boolean);
    if (r.data.boligudgift > 0) punkter.push(`${s.Hvem === "Du" ? "Din" : "Din partners"} boligudgift er ca. ${kr(r.data.boligudgift)} kr. om måneden i det år.`);
    for (const a of r.data.advarsler) if (a.kode.startsWith("EFTERLADT_SAMLEVER")) punkter.push(EFTERLADT_TEKST[a.kode](s));
    linjer.push(el("p", { class: "efterladt__titel", tekst: titel }), el("ul", {}, ...punkter.map((p) => el("li", { tekst: p }))));
  }
  $("#efterladt-aendringer").replaceChildren(...linjer);
}

for (const hvem of ["partner", "dig"]) {
  $(`#efterladt-alder-${hvem}`)?.addEventListener("change", (ev) => {
    const v = ev.target.value.trim();
    efterladtAlder[hvem] = v === "" ? null : Number(v);
    regnEfterladt();
  });
}

function visHvem(foersteGang = false) {
  for (const f of $$('#person-faner [role="tab"]')) {
    const valgt = f.dataset.hvem === tilstand.hvem;
    f.setAttribute("aria-selected", String(valgt));
    f.tabIndex = valgt ? 0 : -1;
  }
  const samlet = tilstand.hvem === "samlet";
  $("#samlet-panel").hidden = !samlet;
  $("#graf-panel").hidden = samlet;
  $("#sammensaetning").hidden = samlet;
  $("#link-sammensaetning").hidden = samlet;
  // Kun det, der giver mening summeret: afkast, stopalder, næste krone og år for år er pr. person.
  $("#forudsaetninger").hidden = samlet;
  $("#saadan").hidden = samlet;
  $("#menu a[href='#saadan']").closest("li").hidden = samlet;
  tegnForsikringer(samlet ? [] : tilstand.hvem === "partner" ? tilstand.partnerForsikringer : tilstand.forsikringer);
  $("#link-graf").setAttribute("href", samlet ? "#samlet-panel" : "#graf-panel");
  $("#overblik-titel").textContent = { dig: "Dit overblik", partner: "Din partners overblik", samlet: "Jeres overblik" }[tilstand.hvem];
  if (samlet) { tegnSamlet(); tegnScenarier(); return; }
  visGrundlag();  // 037: grundlaget er personens eget
  tegnPerson(tilstand.hvem === "partner" ? tilstand.husstand.partner : tilstand.vDig, foersteGang);
  tegnScenarier();  // 043
}

/* ── Forsikringer fra rapporten (031, 034) ────────────────────────────────
   Beløbene er "i dag". Skatten regnes af kernen; her omformateres kun (Princip X). */
const FORSIKRING_FORM = { engang: "på én gang", aarraekke: "om året", livsvarig: "om året, livet ud" };

// Feature 034: et kort pr. situation med det samlede beløb efter skat stort og før skat småt, en bjælke
// pr. selskab, ophør som mærke og detaljerne foldet ud. Beløbene efter skat kommer fra kernen.
const FORSIKRING_IKON = { doed: "♡", erhvervsevne: "✚", kritisk_sygdom: "✱", sundhed: "+" };
const BESKATNING = { afgift: "efter afgift", skattefri: "skattefri", indkomst: "efter skat",
  modtager: "beskattes som indkomst hos modtageren", ukendt: "skatten kendes ikke" };
let forsikringNr = 0;

function forsikringDetalje(p) {
  const efter = p.netto !== null && p.beskatning !== "skattefri"
    ? `${kr(p.netto)} kr. ${BESKATNING[p.beskatning]}` : BESKATNING[p.beskatning];
  const modtager = p.boern ? p.modtager || "Børn" : p.modtager;
  const dele = [
    `${modtager ? `${modtager}: ` : ""}${kr(p.beloeb ?? 0)} kr. ${FORSIKRING_FORM[p.form] ?? ""} fra ${p.selskab}`.replace(/\s+fra/, " fra"),
    efter,
    p.til_alder ? `${p.type === "erhvervsevne" ? "udbetales" : "dækker"}, til du er ${p.til_alder} år` : null,
    p.praemiefritagelse ? "med præmiefritagelse" : null,
    ...p.noter,
  ].filter(Boolean);
  return el("li", { tekst: dele.join(" · ") });
}

function forsikringBjaelker(k, pr) {
  // Pr. måned (tab af arbejdsevne) er et skøn efter skat og rundes som hovedtallet til hele hundrede.
  const rund = (x) => (pr === 12 ? Math.round(x / 100) * 100 : x);
  const maks = Math.max(...k.selskaber.map((s) => s.beloeb), 1);
  return el("ul", { class: "fkort__bjaelker" }, k.selskaber.map((s) => el("li", {},
    el("span", { class: "fkort__selskab", tekst: s.selskab }),
    el("span", { class: "fkort__beloeb", tekst: `${kr(rund(s.beloeb / pr))} kr.${s.efter_skat ? "" : " før skat"}` }),
    el("span", { class: "fkort__bjaelke", "aria-hidden": "true" },
      el("span", { style: `width: ${Math.max(2, (100 * s.beloeb) / maks)}%` })))));
}

function forsikringKort(k) {
  const id = `fkort-${k.id}`;
  const dele = [];
  const sum = k.hoved ? k[k.hoved] : null;
  if (k.hoved === "loebende" && sum) {
    // Tab af arbejdsevne: pr. måned, som resten af siden.
    dele.push(el("p", { class: "fkort__tal", tekst: `${kr(Math.round(sum.efter_skat / 1200) * 100)} kr.` }),
      el("p", { class: "fkort__under", tekst: `om måneden efter skat · ${kr(sum.foer_skat / 12)} kr. før skat` }));
  } else if (sum) {
    const kunFoer = sum.efter_skat === 0;
    dele.push(el("p", { class: "fkort__tal", tekst: `${kr(kunFoer ? sum.foer_skat : sum.efter_skat)} kr.` }),
      el("p", { class: "fkort__under", tekst: kunFoer ? "på én gang, før skat"
        : sum.efter_skat === sum.foer_skat ? "på én gang, skattefri"
        : `på én gang efter skat · ${kr(sum.foer_skat)} kr. før skat` }));
    if (sum.hos_modtager && !kunFoer) {
      dele.push(el("p", { class: "fkort__note", tekst: `Heraf er ${kr(sum.hos_modtager)} kr. regnet før skat. De beskattes som indkomst hos modtageren.` }));
    }
  }
  if (k.id === "doed" && k.loebende) {
    dele.push(el("p", { class: "fkort__note", tekst: `Desuden ${kr(k.loebende.foer_skat)} kr. om året før skat`
      + (k.loebende.efter_skat ? ` (${kr(k.loebende.efter_skat)} kr. efter afgift).` : ".") }));
  }
  if (k.boern) {
    dele.push(el("p", { class: "fkort__note", tekst: `Børn: ${kr(k.boern.efter_skat || k.boern.foer_skat)} kr.${k.boern.efter_skat ? "" : " før skat"}` }));
  }
  if (k.selskaber.length) dele.push(forsikringBjaelker(k, k.hoved === "loebende" ? 12 : 1));
  if (k.id === "sundhed") {
    // Én linje pr. selskab: rapporten har ofte flere delaftaler under samme forsikring.
    const linjer = new Map();
    for (const p of k.daekninger) {
      const n = `${p.boern}|${p.selskab}`;
      const l = linjer.get(n) ?? { ...p, beloeb: 0, til_alder: null };
      l.beloeb += p.beloeb ?? 0;
      l.til_alder = Math.min(l.til_alder ?? Infinity, p.til_alder ?? Infinity);
      linjer.set(n, l);
    }
    dele.push(el("ul", { class: "fkort__liste" }, [...linjer.values()].map((l) => el("li", { tekst: [
      `${l.boern ? "Dine børn er dækket" : "Du er dækket"} hos ${l.selskab}` + (l.beloeb ? ` (op til ${kr(l.beloeb)} kr.)` : ""),
      Number.isFinite(l.til_alder) ? `dækker, til du er ${l.til_alder} år` : null,
    ].filter(Boolean).join(" · ") }))));
  }
  if (k.ophoer && k.id !== "sundhed") {
    dele.push(el("p", { class: "fkort__maerke", tekst: k.ophoer.alle_ens ? `Dækker til ${k.ophoer.tidligst} år`
      : `Nogle dækninger ophører fra ${k.ophoer.tidligst} år` }));
  }
  if (k.id !== "sundhed") {
    const n = k.daekninger.length;
    dele.push(el("details", { class: "fkort__detaljer" },
      el("summary", { tekst: n === 1 ? "Se dækningen" : `Se de ${n} dækninger` }),
      el("ul", {}, k.daekninger.map(forsikringDetalje))));
  }
  return el("article", { class: "fkort", "aria-labelledby": id },
    el("div", { class: "fkort__top" }, el("span", { class: "fkort__ikon", "aria-hidden": "true", tekst: FORSIKRING_IKON[k.id] }),
      el("h3", { id, tekst: k.titel })), ...dele);
}

async function tegnForsikringer(liste) {
  const nr = ++forsikringNr;
  if (!liste.length) { $("#forsikringer").hidden = true; return; }
  const r = await kald("forsikringer", JSON.stringify(tilstand.aktuelleSvar), JSON.stringify(liste), idag(), tilstand.hvem);
  if (nr !== forsikringNr) return;  // en nyere tegning er i gang
  $("#forsikringer").hidden = !r.ok || !r.data.kort.length;
  if (r.ok) $("#forsikringer-indhold").replaceChildren(...r.data.kort.map(forsikringKort));
}

/* ── Feature 033: faldende udbetalinger ───────────────────────────────────
   Én skyder pr. bånd fra kernen. Procenten er i forhold til det faste beløb, i trin på 5 fra 0 til 150,
   og hver skyder justeres for sig, også den første (033b). Profilen er fælles for husstanden. Kun
   visning: båndene og beløbene kommer fra kernen. */
const FORBRUG_MIN = 0;
const FORBRUG_MAKS = 150;

function baandNavn(b, sidste) {
  if (sidste && b.fra >= 85) return `${b.fra} år og derover`;
  return b.fra === b.til ? `${b.fra} år` : `${b.fra}–${b.til} år`;
}

function forbrugTekst(b) {
  return `${b.procent} %` + (b.maaned ? `, ca. ${kr(b.maaned)} kr. om måneden` : "");
}

function utenProfil(svar) {
  const s = structuredClone(svar);
  delete s.antagelser.forbrugsprofil;
  if (s.person?.partner?.antagelser) delete s.person.partner.antagelser.forbrugsprofil;  // 037
  return JSON.stringify(s);
}

function saetForbrug(procenter) {
  // Beløbene regnes med det samme for den viste plan. Den bedste plan søges først, når borgeren er færdig
  // og trykker "Find bedste plan" (033, 033b). Vi husker borgerens egen plan fra før.
  if (!tilstand.forbrugStart) {
    tilstand.forbrugStart = { egen: tilstand.planer ? structuredClone(tilstand.planer.egen) : null,
      noegle: utenProfil(tilstand.aktuelleSvar) };
  }
  // 037: den viste persons fordeling. Partnerens flade fordeling er en tom liste (uden feltet arves din).
  const a = aktiveAntagelser();
  const flad = procenter.every((x) => x === 100);
  if (a === tilstand.aktuelleSvar.antagelser && flad) delete a.forbrugsprofil;
  else a.forbrugsprofil = flad ? [] : procenter.map((x) => x / 100);
  $("#forbrug-flad").hidden = flad;
  visFordelingAendret();
  genberegn();
}

function visFordelingAendret() {
  // 033b: én knap. Er fordelingen ændret, står det ved "Find bedste plan", og knappen bliver primær.
  tegnPlanStatus();  // 036: statuslinjen siger, at fordelingen er ændret
}

function findBedstePlanKnap() {
  if (tilstand.forbrugStart) soegMedForbrug(); else findBedstePlanAutomatisk();  // 036: som ved start
}

function soegMedForbrug() {
  // Søgningen starter fra borgerens egen plan med den nye fordeling, så "Brug min egen plan" stadig er
  // den. Har borgeren ændret andet imens (fx flyttet en bjælke), starter den fra det, der vises nu.
  const start = tilstand.forbrugStart;
  const nu = tilstand.aktuelleSvar;
  const svar = structuredClone(start?.egen && utenProfil(nu) === start.noegle ? start.egen : nu);
  // Begges fordeling, som den står nu (037).
  if (nu.antagelser.forbrugsprofil) svar.antagelser.forbrugsprofil = structuredClone(nu.antagelser.forbrugsprofil);
  else delete svar.antagelser.forbrugsprofil;
  const pa = nu.person?.partner?.antagelser;
  if (pa && svar.person?.partner) {
    svar.person.partner.antagelser ??= {};
    if ("forbrugsprofil" in pa) svar.person.partner.antagelser.forbrugsprofil = structuredClone(pa.forbrugsprofil);
  }
  tilstand.forbrugStart = null;
  tilstand.planer = null;
  tilstand.aktuelleSvar = svar;
  visFordelingAendret();
  synkroniserFormular();
  tegnTidslinje(tilstand.v);
  tilstand.soegIgen = true;
  genberegn();
}

function tegnForbrug(v) {
  const f = v.forbrug;
  $("#forbrug").hidden = !f;
  visFordelingAendret();
  if (!f) return;
  $("#forbrug-flad").hidden = f.flad;
  // Kommer der flere penge ind senere, end fordelingen bruger, stiger beløbet igen (ingen lån, 010).
  // Målt ved 100 %, så et bånd, borgeren selv har sat op, ikke tæller (033b).
  const ved100 = (b) => (b.maaned && b.procent ? (b.maaned * 100) / b.procent : null);
  const stiger = f.flad ? null : f.baand.find((b, i) => i > 0 && ved100(b) && ved100(f.baand[i - 1])
    && ved100(b) > ved100(f.baand[i - 1]) + 100);
  $("#forbrug-note").hidden = !stiger;
  $("#forbrug-note").textContent = stiger
    ? `Fra ${stiger.fra} år kommer der flere penge ind, end din fordeling bruger. Vi låner aldrig af senere år, så beløbet stiger igen dér. "Find bedste plan" kan måske rykke dine udbetalinger frem.`
    : "";
  const ramme = $("#forbrug-baand");
  const noegle = f.baand.map((b) => `${b.fra}-${b.til}`).join("|");
  if (ramme.dataset.noegle === noegle) {
    // Samme bånd: opdatér værdierne uden at genopbygge, så fokus bliver på skyderen.
    f.baand.forEach((b, i) => {
      const k = ramme.children[i];
      const s = k.querySelector("input");
      s.value = b.procent;
      s.setAttribute("aria-valuetext", forbrugTekst(b));
      k.querySelector("output").textContent = `${b.procent} %`;
      k.querySelector(".forbrug__kr").textContent = b.maaned == null ? "–" : `${kr(b.maaned)} kr.`;
    });
    return;
  }
  ramme.dataset.noegle = noegle;
  ramme.replaceChildren(...f.baand.map((b, i) => {
    const id = `forbrug-${i}`;
    const navn = baandNavn(b, i === f.baand.length - 1);
    const skyder = el("input", { type: "range", id, min: FORBRUG_MIN, max: FORBRUG_MAKS, step: 5, value: b.procent,
      "aria-label": navn, "aria-valuetext": forbrugTekst(b) });
    skyder.addEventListener("input", () => {
      // Hver skyder for sig (033b). Kernen kræver mindst ét bånd over 0 %.
      const skydere = $$("#forbrug-baand input");
      if (skydere.every((x) => +x.value === 0)) skyder.value = 5;
      skyder.closest(".forbrug__kolonne").querySelector("output").textContent = `${skyder.value} %`;
      saetForbrug(skydere.map((x) => +x.value));
    });
    return el("div", { class: "forbrug__kolonne" },
      el("label", { for: id }, navn),
      skyder,
      el("output", { for: id, tekst: `${b.procent} %` }),
      el("span", { class: "forbrug__kr", tekst: b.maaned == null ? "–" : `${kr(b.maaned)} kr.` }));
  }));
}

function profilTekst(v) {
  // Beløbet pr. bånd, når det skifter: "Med din fordeling er beløbet 20.000 kr. fra 64, 18.000 kr. fra 74 …"
  // (033, US3). Neutralt, for et senere bånd kan stige, når pengene først kommer dér.
  const f = v.forbrug;
  if (!f || f.flad) return "";
  const dele = [];
  let forrige = null;
  for (const b of f.baand) {
    if (!b.maaned || (forrige !== null && Math.abs(b.maaned - forrige) < 100)) continue;
    dele.push(`${kr(b.maaned)} kr. fra ${b.fra}`);
    forrige = b.maaned;
  }
  if (dele.length < 2) return "";
  return ` Med din fordeling over tid er beløbet ${dele.slice(0, -1).join(", ")} og ${dele.at(-1)}.`;
}

function tegnPerson(v, foersteGang) {
  const partner = tilstand.hvem === "partner";
  $("#resultat-titel").textContent = partner ? "Din partner kan forvente ca." : "Du kan forvente ca.";
  const h = v.hovedtal;
  skrivHovedtal(h.maaned);
  tegnGrundlag(v);
  $("#hovedtal-forklaring").textContent = h.type === "jaevn"
    ? (partner
      ? `Det faste beløb, din partner kan bruge hver måned fra ${h.fra_alder} år ved selv at udjævne (den stiplede linje i grafen). I dagens kroner.`
        + (profilTekst(v) || (h.senere ? ` Fra ${h.senere.fra_alder} år stiger det til ca. ${kr(h.senere.maaned)} kr.` : ""))
        + ` Din partners folkepensionsalder er ${v.folkepensionsalder} år.`
      : `Det faste beløb, du kan bruge hver måned fra du er ${h.fra_alder} år, hvis du selv udjævner (den stiplede linje i grafen). I dagens kroner, så beløbet er lige meget værd hele livet.`
        + (profilTekst(v) || (h.senere ? ` Fra du er ${h.senere.fra_alder}, stiger det til ca. ${kr(h.senere.maaned)} kr., når flere af dine udbetalinger er begyndt.` : ""))
        + ` Din folkepensionsalder er ${v.folkepensionsalder} år.`)
    : `Efter skat og i dagens kroner, i dit første hele år med folkepension (${h.fra_alder} år).`;
  // Nettolønnen til sammenligning (017b).
  const nl = v.loen;
  $("#hovedtal-loen").hidden = !nl;
  if (nl) {
    $("#hovedtal-loen").textContent = `Til sammenligning: ${partner ? "din partners" : "din"} løn giver ca. ${kr(nl.maaned)} kr. om måneden `
      + `efter skat og pensionsindbetaling frem til ${nl.til_alder} år (i dagens kroner).`
      + (nl.andel_pct !== null ? ` Det faste beløb er ${nl.andel_pct} % af det.` : "");
  }
  // 040: prisen for at have penge tilbage, når planen slutter.
  const rest = h.rest;
  $("#hovedtal-rest").hidden = !rest;
  if (rest) {
    $("#hovedtal-rest").textContent = `At have ${kr(rest.beloeb)} kr. tilbage som ${rest.alder}-årig `
      + (rest.pris_maaned > 0
        ? `koster ca. ${kr(rest.pris_maaned)} kr. om måneden${rest.fra_alder ? ` fra ${rest.fra_alder} år` : ""} (i dagens kroner).`
        : "ændrer ikke det faste beløb.");
  }
  // 014a: boligskatten er ikke trukket fra hovedtallet (FR-007); den står som supplement.
  $("#hovedtal-bolig").hidden = !h.bolig;
  if (h.bolig) {
    const laan = v.boliger?.liste.some((x) => x.ydelse_maaned.some((y) => y > 0));
    $("#hovedtal-bolig").textContent = `Heraf går ca. ${kr(h.bolig.maaned)} kr. om måneden til ${partner ? "din partners andel af " : ""}`
      + `${laan ? "boligen (boligskat og ydelse på lån)" : "boligskat"} som ${h.bolig.alder}-årig. Tilbage efter boligudgifter: `
      + `ca. ${kr(h.bolig.tilbage)} kr. om måneden (i dagens kroner).`;
  }
  tegnBoligPanel(v);
  const foer = tilstand.forrigeHovedtal;
  $("#hovedtal-aendring").textContent = foer !== null && foer !== h.maaned
    ? `${h.maaned > foer ? "↑" : "↓"} ${kr(Math.abs(h.maaned - foer))} kr. i forhold til før` : "";
  $("#hovedtal-advarsler").replaceChildren(...v.hovedtal_advarsler.map((a) => advarselEl(a, "chip")));
  const antal = v.hovedtal_advarsler.length;
  $("#hovedtal-forudsaetninger").hidden = !antal;
  $("#forudsaetninger-titel").textContent = `≈ ${antal === 1 ? "Én forudsætning" : `${antal} forudsætninger`} bag tallet →`;

  tilstand.v = v;
  flytFormularTilPanel();
  tegnNoegletal(v);
  tegnGraf(v);
  tegnTidslinje(v);
  tegnForbrug(v);
  tegnKort(v);
  tegnSaadan(v);
  tegnSkydere();
  tegnUsikkerhed();
  tegnForklaringer();
  if (foersteGang) { window.scrollTo({ top: 0 }); $("#resultat-titel").setAttribute("tabindex", "-1"); $("#resultat-titel").focus(); }
}


/* ── Samlet oversigt for et par (feature 012) ─────────────────────────── */
const PERSONFARVER = { dig: "--petrol-700", partner: "--sand-500" };

function tegnSamlet() {
  const s = tilstand.husstand.samlet;
  const vDig = tilstand.vDig;
  const vP = tilstand.husstand.partner;
  $("#resultat-titel").textContent = "I kan forvente ca.";
  skrivHovedtal(s.maaned);
  $("#hovedtal-forklaring").textContent = `Dig ${kr(s.dig.maaned)} kr. og din partner ${kr(s.partner.maaned)} kr. om måneden – `
    + "jeres faste beløb, hvis I hver især udjævner. I dagens kroner. Jeres pensionstillæg og ældrecheck er regnet sammen, som loven siger.";
  $("#hovedtal-aendring").textContent = "";
  $("#hovedtal-loen").hidden = true;
  $("#hovedtal-rest").hidden = true;  // 040: står ved hver af jer
  $("#hovedtal-bolig").hidden = true;  // 014a: står ved hver af jer
  $("#boliger-panel").hidden = true;
  const advarsler = [...vDig.hovedtal_advarsler, ...vP.hovedtal_advarsler].filter((a, i, l) => l.findIndex((b) => b.kode === a.kode) === i);
  $("#hovedtal-advarsler").replaceChildren(...advarsler.map((a) => advarselEl(a, "chip")));
  $("#hovedtal-forudsaetninger").hidden = !advarsler.length;
  $("#forudsaetninger-titel").textContent = `≈ ${advarsler.length === 1 ? "Én forudsætning" : `${advarsler.length} forudsætninger`} bag tallet →`;
  const svar = tilstand.aktuelleSvar;
  const pp = svar.person.partner.profil;
  const opsparing = (liste) => liste.reduce((sum, o) => sum + (o.saldo || 0), 0);
  $("#noegletal").replaceChildren(...[
    ["Din folkepension fra", `${vDig.folkepensionsalder + svar.antagelser.folkepension_opsaettelse_aar} år`],
    ["Din partners folkepension fra", `${vP.folkepensionsalder + (pp.folkepension_opsaettelse_aar || 0)} år`],
    ["Jeres pensionsopsparing i dag", `${kr(opsparing(svar.ordninger) + opsparing(pp.ordninger))} kr.`],
    ["Fast beløb: dig / partner", `${kr(s.dig.maaned)} / ${kr(s.partner.maaned)} kr.`],
  ].map(([dt, dd]) => el("div", {}, el("dt", { tekst: dt }), el("dd", { tekst: dd }))));
  tegnSamletGraf(s);
  tegnSamletTidslinje(s);
  tegnUsikkerhed();
  tegnForklaringer();
  $("#samlet-formue").hidden = !s.formue;
  if (s.formue) $("#samlet-formue").textContent = `Jeres opsparing uden for pension: ${kr(s.formue.rest)} kr. tilbage ved udgangen af jeres planer, i dagens kroner.`;
}

function tegnSamletGraf(s) {
  $("#samlet-forklaring").replaceChildren(
    el("li", {}, el("i", { style: `background: var(${PERSONFARVER.dig})`, "aria-hidden": "true" }), "Dig"),
    el("li", {}, el("i", { style: `background: var(${PERSONFARVER.partner})`, "aria-hidden": "true" }), "Din partner"),
    el("li", {}, el("i", { class: "linje", "aria-hidden": "true" }), "Jeres faste beløb tilsammen"));
  const aldre = (i) => `du ${s.alder_dig[i]}, din partner ${s.alder_partner[i]} år`;
  $("#samlet-tabel").replaceChildren(el("table", {},
    el("caption", { class: "sr-only", tekst: "Jeres udbetaling pr. måned efter skat i dagens kroner, pr. kalenderår" }),
    el("thead", {}, el("tr", {}, ...["År", "Din alder", "Din partners alder", "Dig", "Din partner", "I alt", "Faste beløb tilsammen"]
      .map((x) => el("th", { scope: "col", tekst: x })))),
    el("tbody", {}, s.kalenderaar.map((k, i) => el("tr", {}, el("th", { scope: "row", tekst: `${k}` }),
      el("td", { tekst: `${s.alder_dig[i]} år` }), el("td", { tekst: `${s.alder_partner[i]} år` }),
      ...[s.netto_dig[i], s.netto_partner[i], s.netto_dig[i] + s.netto_partner[i], s.jaevn[i]].map((x) => el("td", { tekst: `${kr(x)} kr.` })))))));
  if (typeof Chart === "undefined") return;
  const data = {
    labels: s.kalenderaar.map((k) => `${k}`),
    datasets: [
      { type: "line", label: "Jeres faste beløb tilsammen", data: s.jaevn.map((x) => Math.round(x)), borderColor: css("--jaevn-linje"),
        borderDash: [6, 4], borderWidth: 3, pointRadius: 0, tension: 0, order: 0 },
      { label: "Dig", data: s.netto_dig.map((x) => Math.round(x)), backgroundColor: css(PERSONFARVER.dig), stack: "netto", order: 1, borderRadius: 2 },
      { label: "Din partner", data: s.netto_partner.map((x) => Math.round(x)), backgroundColor: css(PERSONFARVER.partner), stack: "netto", order: 1, borderRadius: 2 },
    ],
  };
  const valg = {
    responsive: true, maintainAspectRatio: false, animation: { duration: 250 },
    plugins: { legend: { display: false },
      tooltip: { callbacks: { title: (t) => `${t[0].label} (${aldre(t[0].dataIndex)})`, label: (c) => ` ${c.dataset.label}: ${kr(c.raw)} kr.` } } },
    scales: {
      x: { stacked: true, grid: { display: false }, title: { display: true, text: "Kalenderår" }, ticks: { maxRotation: 0, autoSkipPadding: 8 } },
      y: { stacked: true, ticks: { callback: (x) => `${kr(x)} kr.` }, grid: { color: css("--graa-200") } },
    },
  };
  if (tilstand.samletGraf) { tilstand.samletGraf.data = data; tilstand.samletGraf.update(); }
  else tilstand.samletGraf = new Chart($("#samlet-graf"), { type: "bar", data, options: valg });
}

function tegnSamletTidslinje(s) {
  // Kun til visning: begges ordninger og folkepension på en fælles kalenderakse. Der rettes under hver person.
  const svar = tilstand.aktuelleSvar;
  const foersteAar = s.kalenderaar[0];
  const sidsteAar = s.kalenderaar.at(-1);
  const pct = (aar) => (100 * (Math.min(Math.max(aar, foersteAar), sidsteAar + 1) - foersteAar)) / (sidsteAar + 1 - foersteAar);
  const personer = [
    { hvem: "dig", navn: "Dig", foedt: +svar.person.foedselsdato.slice(0, 4), ordninger: svar.ordninger,
      fp: tilstand.vDig.folkepensionsalder + svar.antagelser.folkepension_opsaettelse_aar },
    { hvem: "partner", navn: "Din partner", foedt: +svar.person.partner.foedselsdato.slice(0, 4), ordninger: svar.person.partner.profil.ordninger,
      fp: tilstand.husstand.partner.folkepensionsalder + (svar.person.partner.profil.folkepension_opsaettelse_aar || 0) },
  ];
  const raekker = [];
  for (const p of personer) {
    const linjer = p.ordninger.map((o) => {
      const engang = ENGANGSTYPER.has(o.type) && (o.type !== "kapitalpension" || (o.udbetalingsform || "engangs") === "engangs");
      const varighed = o.type === "ratepension" || ["portioner", "ratepension"].includes(o.udbetalingsform) ? (o.udbetaling_aar || 10) : null;
      const fra = p.foedt + o.udbetaling_start_alder;
      const til = engang ? fra : varighed ? fra + varighed - 1 : sidsteAar;
      return { titel: `${p.navn} · ${ordningstitel(o)}`, fra, til, engang };
    });
    linjer.push({ titel: `${p.navn} · Folkepension`, fra: p.foedt + p.fp, til: sidsteAar, engang: false });
    for (const l of linjer) {
      const tekst = l.engang ? `${l.fra}` : l.til >= sidsteAar ? `fra ${l.fra}` : `${l.fra}–${l.til}`;
      const stil = l.engang ? `left: calc(${pct(l.fra)}% + 2px); width: 24px` : `left: ${pct(l.fra)}%; width: ${Math.max(1, pct(l.til + 1) - pct(l.fra))}%`;
      raekker.push(el("div", { class: "tl-raekke tl-raekke--visning", role: "listitem" },
        el("div", { class: "tl-hoved" }, el("strong", { tekst: l.titel }), el("span", { tekst: tekst })),
        el("div", { class: "tl-spor", "aria-hidden": "true" },
          el("div", { class: `tl-bjaelke${l.engang ? " tl-bjaelke--engang" : ""}`, style: `--farve: var(${PERSONFARVER[p.hvem]}); ${stil}` }))));
    }
  }
  $("#samlet-tidslinje").replaceChildren(...raekker);
}

function vaelgFane(hvem, fokus = false) {
  if (tilstand.hvem === hvem) return;
  tilstand.hvem = hvem;
  visHvem();
  if (fokus) $(`#person-faner [data-hvem="${hvem}"]`).focus();
}

/* ── Opsætning ─────────────────────────────────────────────────────────── */
function forbind() {
  startMotor();
  $("#optimer-knap").addEventListener("click", findBedstePlanKnap);
  $("#laanestrategier-knap").addEventListener("click", regnLaanestrategier);  // 014i
  $("#egne-valg").addEventListener("change", grundlagFraGuide);  // 036
  $("#motor-igen").addEventListener("click", () => { startMotor(); hentKommuner(); });
  hentKommuner();
  visTrin(1, false);
  // Rapporten aflæses, så snart den er valgt (ingen knap).
  $("#pdf-fil").addEventListener("change", () => aflaesPdf("dig"));
  $("#p-pdf-fil").addEventListener("change", () => aflaesPdf("partner"));
  $$("input[name=civilstand], input[name=partnerdata]").forEach((r) => r.addEventListener("change", opdaterPartnerFelter));
  opdaterPartnerFelter();
  $("#p-tilfoej-ordning").addEventListener("click", () => tilfoejOrdning($("#p-ny-type").value, "partner"));
  const faner = $$('#person-faner [role="tab"]');
  faner.forEach((f, i) => {
    f.addEventListener("click", () => vaelgFane(f.dataset.hvem));
    f.addEventListener("keydown", (e) => {
      const ny = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: faner.length - 1 }[e.key];
      if (ny === undefined) return;
      e.preventDefault();
      vaelgFane(faner[(ny + faner.length) % faner.length].dataset.hvem, true);
    });
  });
  for (const [id, fmt] of [["afkast", (v) => `${decimal(v)} %`], ["inflation", (v) => `${decimal(v)} %`], ["opsaettelse", (v) => (+v ? `${v} år` : "Nej")],
    ["p-opsaettelse", (v) => (+v ? `${v} år` : "Nej")]]) {
    $(`#${id}`).addEventListener("input", (e) => { $(`#${id}-v`).textContent = fmt(e.target.value); });
  }
  $("#afkast").addEventListener("input", () => { $("#afkast-angivet").checked = true; });  // 035c
  $("#tilfoej-ordning").addEventListener("click", () => tilfoejOrdning($("#ny-type").value));
  $("#tilfoej-bolig").addEventListener("click", () => tilfoejBolig($("#ny-bolig-type").value, $("#ny-bolig-land").value));  // 014a, 014g
  ["#boligpris", "#boligpris-vindue"].forEach((s) => $(s).addEventListener("change", skiftBoligpris));  // 014e
  for (const pre of ["", "p-"]) $(`#${pre}loen-maaned`).addEventListener("input", () => tegnPensionsRapport(pre));

  $("#guide-form").addEventListener("input", opdaterOpsparing);
  $("#guide-form").addEventListener("submit", (e) => {
    e.preventDefault();
    if (!validerTrin(tilstand.trin)) return;
    if (tilstand.trin !== 5) visTrin(naesteTrin(tilstand.trin)); else beregnFraGuide();
  });
  $("#tilbage").addEventListener("click", () => { ryd(); visTrin(forrigeTrin(tilstand.trin)); });
  $("#ny-beregning").addEventListener("click", () => {
    $("#resultat").hidden = true; $("#guide").hidden = false; $("#menu").hidden = true; $("#ny-beregning").hidden = true;
    flytFormularTilGuide();
    tilstand.hvem = "dig";
    grundlagFraGuide();  // 036: afkrydsningen nulstilles ikke
    visTrin(1);
  });
  for (const navn of ["data", "graf", "bolig"]) {
    $(`#${navn}-panel-knap`).addEventListener("click", (e) => aabnPanel(navn, e.currentTarget.getAttribute("aria-expanded") !== "true"));
  }
  $("#opdater").addEventListener("click", opdaterFraPanel);
  $("#stop-knap").addEventListener("click", findStopalder);
  $("#naeste-knap").addEventListener("click", sammenlignNaesteKrone);
  $("#aar-forklaring-luk").addEventListener("click", () => { $("#aar-forklaring").hidden = true; $("#graf").focus?.(); });
  hentForklaringer();
  $("#metode-link").addEventListener("click", (e) => { e.preventDefault(); visMetode(); });
  $("#metode-luk").addEventListener("click", () => { $("#metode").hidden = true; $("#metode-link").focus(); });
  $("#metode-udskriv").addEventListener("click", () => window.print());
  $("#udskriv").addEventListener("click", () => window.print());
  $("#eksport-json").addEventListener("click", () => hentEksport("json"));
  $("#eksport-csv").addEventListener("click", () => hentEksport("csv"));
  $("#gem-knap").addEventListener("click", () => {
    const aaben = $("#gem-knap").getAttribute("aria-expanded") === "true";
    $("#gem-knap").setAttribute("aria-expanded", String(!aaben));
    $("#gem-form").hidden = aaben;
  });
  $("#gem-fil").addEventListener("click", gemTilSenere);
  $("#gemt-aabn").addEventListener("click", aabnGemt);
  // Rulbare tabeller skal kunne nås og rulles med tastaturet (WCAG 2.1.1; axe scrollable-region-focusable).
  const rulbare = () => $$(".tabel-rul:not([tabindex])").forEach((d) => {
    d.tabIndex = 0;
    d.setAttribute("role", "region");
    d.setAttribute("aria-label", d.querySelector("caption")?.textContent || "Tabel");
  });
  rulbare();
  new MutationObserver(rulbare).observe(document.body, { childList: true, subtree: true });
  tilstand.kroner = gemtKroner();
  for (const r of $$("input[name=kroner]")) {
    r.checked = r.value === tilstand.kroner;
    r.addEventListener("change", () => {
      tilstand.kroner = r.value;
      try { localStorage.setItem("beloebsvisning", r.value); } catch { /* kun en bekvemmelighed */ }
      if (tilstand.v) { tegnGraf(tilstand.v); tegnKort(tilstand.v); tegnForklaringer(); }
    });
  }

  const skyder = (id, opdater, fmt) => $(`#${id}`).addEventListener("input", (e) => {
    $(`#${id}-v`).textContent = fmt(+e.target.value);
    opdater(+e.target.value);
    genberegn();
  });
  skyder("r-afkast", (v) => {
    aktiveAntagelser().afkast_efter_pal = v / 100;
    aktiveAntagelser().afkast_angivet = true;  // 035c
    synkroniserFormular();
  }, (v) => `${decimal(v)} %`);
  skyder("r-inflation", (v) => { tilstand.aktuelleSvar.antagelser.inflation = v / 100; synkroniserFormular(); }, (v) => `${decimal(v)} %`);
  // 040: planens slutning og resten for den viste person (37: partnerens under partnerens fane).
  skyder("r-plan-slut", (v) => { aktiveAntagelser().plan_slut_alder = slutAlder(v); synkroniserFormular(); }, (v) => `${v} år`);
  $("#r-rest").addEventListener("change", (e) => {
    const n = beloeb(e.target.value);
    aktiveAntagelser().rest_ved_plan_slut = Number.isFinite(n) && n > 0 ? n : 0;
    e.target.value = n > 0 ? kr(n) : "";
    synkroniserFormular();
    genberegn();
  });
  $("#forbrug-flad").addEventListener("click", () => {
    $$("#forbrug-baand input").forEach((x) => { x.value = 100; });
    saetForbrug($$("#forbrug-baand input").map(() => 100));
  });
  $("#nulstil").addEventListener("click", () => {
    tilstand.aktuelleSvar = structuredClone(tilstand.mineSvar);
    tilstand.forbrugStart = null;
    synkroniserFormular();
    tegnSkydere();
    tegnTidslinje(tilstand.v);
    genberegn();
  });
}

document.addEventListener("DOMContentLoaded", forbind);
