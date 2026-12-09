/* Pensionsoverblik Ung: din fremtid på 2 minutter (U01) med "Spar ekstra op" (U08, rente-på-rente) på én side
   (samlet 2026-12-09). Frontend uden build-trin. Alle tal kommer fra Python-kernen i ../worker.js (app.din_fremtid
   og app.ung). Her formateres og vises de kun. Intet forlader browseren (Princip XI). */
"use strict";

const $ = (sel, rod = document) => rod.querySelector(sel);
const $$ = (sel, rod = document) => [...rod.querySelectorAll(sel)];
const talformat = new Intl.NumberFormat("da-DK", { maximumFractionDigits: 0 });
const kr = (n) => `${talformat.format(Math.round(n))} kr.`;
const procentTal = (v) => String(+(v * 100).toFixed(1)).replace(".", ",");
const procent = (v) => `${procentTal(v)} %`;
const alder = (a) => {  // halve år som ½ (folkepensionsalder), ellers hele år
  if (Math.abs(a - Math.round(a)) < 0.01) return `${Math.round(a)}`;
  return Math.abs(a - Math.floor(a) - 0.5) < 0.01 ? `${Math.floor(a)}½` : `${Math.floor(a)}`;
};
const css = (navn) => getComputedStyle(document.documentElement).getPropertyValue(navn).trim();

function el(tag, attrs = {}, ...boern) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "tekst") e.textContent = v; else e.setAttribute(k, v === true ? "" : v);
  }
  boern.flat().forEach((b) => b !== null && b !== undefined && e.append(b));
  return e;
}

/* ── Motoren: samme worker som hovedappen ─────────────────────────────── */
const motor = new Worker("../worker.js", { type: "module" });
const ventende = new Map();
let naesteId = 0;
const motorKlar = new Promise((klar, fejl) => {
  motor.onmessage = ({ data }) => {
    if (data.status) {
      visMotor(data.status);
      if (data.status.klar) klar();
      if (data.status.fejl) fejl(new Error(data.status.fejl));
      return;
    }
    const v = ventende.get(data.id);
    ventende.delete(data.id);
    if (data.fejl) v?.reject(new Error(data.fejl)); else v?.resolve(data.svar);
  };
  motor.onerror = (e) => { visMotor({ fejl: true }); fejl(new Error(e.message || "worker")); };
});
motorKlar.catch(() => {});

async function kald(op, ...args) {
  await motorKlar;
  const id = ++naesteId;
  return new Promise((resolve, reject) => { ventende.set(id, { resolve, reject }); motor.postMessage({ id, op, args }); });
}

function visMotor({ andel, klar, fejl }) {
  const boks = $("#motor");
  if (klar) { boks.hidden = true; return; }
  boks.hidden = false;
  boks.classList.toggle("motor--fejl", !!fejl);
  $("#motor-fremdrift").hidden = !!fejl;
  if (andel !== undefined) $("#motor-fremdrift").value = andel;
  $("#motor-tekst").textContent = fejl ? "Beregningen kunne ikke starte. Prøv at genindlæse siden."
    : "Gør beregningen klar i din browser. Intet sendes nogen steder hen.";
}

const idag = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

/* ── Input ────────────────────────────────────────────────────────────── */
let fagListe = [];
const egne = { startloen: false, loen_40: false, pensionsandel: false };  // felter, borgeren selv har rettet
const FELTER = { startloen: "#startloen", loen_40: "#loen-40", pensionsandel: "#pension-pct" };
const STATISTIK = { startloen: "Fra statistikken for faget.", loen_40: "Fra statistikken for faget.", pensionsandel: "Fagets gennemsnit." };
const HJAELP = { startloen: "#startloen-hjaelp", loen_40: "#loen-40-hjaelp", pensionsandel: "#pension-pct-hjaelp" };
const HORISONTER = {
  pension: () => ({ type: "pension" }),
  tidligste: () => ({ type: "tidligste" }),
  alder: () => ({ type: "alder", vaerdi: $("#horisont-alder").value.trim() }),
  aar5: () => ({ type: "aar", vaerdi: 5 }),
  aar10: () => ({ type: "aar", vaerdi: 10 }),
};

const heltal = (s) => s.replace(/[\s.]/g, "");  // 1.000 og 1 000 er tusind
const decimaltal = (s) => s.trim().replace(/\s/g, "").replace(",", ".");
/* Fødselsmåned som to rullelister (måned og år). type="month" virker dårligt i flere browsere. */
const foedt = () => ($("#foedt-maaned").value && $("#foedt-aar").value ? `${$("#foedt-aar").value}-${$("#foedt-maaned").value}` : "");
const fagId = () => {
  const navn = $("#fag").value.trim().toLowerCase();
  return fagListe.find((f) => f.navn.toLowerCase() === navn)?.id || "";
};
const ekstra = () => heltal($("#beloeb").value) || "0";

function fremtidSvar() {
  return {
    foedt: foedt(),
    fag: fagId(),
    startloen: egne.startloen ? heltal($("#startloen").value) : "",
    loen_40: egne.loen_40 ? heltal($("#loen-40").value) : "",
    har_pension: $("#har-pension").value === "ja",
    pension_pct: egne.pensionsandel ? decimaltal($("#pension-pct").value) : "",
    arbejder_allerede: $("#arbejder").checked,
    scenarie: $("#scenarie").value,
    ekstra_maaned: ekstra(),
  };
}

function ungSvar() {
  return {
    foedt: foedt(),
    maaned_beloeb: ekstra(),
    horisont: HORISONTER[$("#horisont").value](),
    scenarie: $("#scenarie").value,
    bankrente_pct: decimaltal($("#bankrente").value),
  };
}

function rydFejl() {
  $$(".felt--fejl").forEach((f) => f.classList.remove("felt--fejl"));
  $$(".felt__fejl").forEach((p) => p.remove());
  $$("[aria-invalid]").forEach((i) => i.removeAttribute("aria-invalid"));
}

function visFejl(felt, besked) {
  const maal = felt === "horisont" && $("#horisont").value === "alder" ? $("#horisont-alder-felt") : $(`[data-felt="${felt}"]`);
  if (!maal) return;
  maal.classList.add("felt--fejl");
  const input = $("input, select", maal);
  const id = `fejl-${felt}`;
  input?.setAttribute("aria-invalid", "true");
  input?.setAttribute("aria-describedby", id);
  maal.append(el("p", { class: "felt__fejl", id, tekst: besked }));
}

/* ── Beregning: begge svar regnes sammen, så siden aldrig viser to forskellige input ──────────── */
let fremtid = null;
let ung = null;
let taeller = 0;
let fremtidGraf = null;
let ungGraf = null;

async function regn() {
  $("#pension-pct").disabled = $("#har-pension").value === "nej";
  $("#horisont-alder-felt").hidden = $("#horisont").value !== "alder";
  if (!foedt() || !fagId()) return;
  const nr = ++taeller;
  document.body.dataset.fremtid = "regner";
  let rf, ru;
  try {
    [rf, ru] = await Promise.all([kald("din_fremtid", JSON.stringify(fremtidSvar()), idag()),
                                  kald("ung", JSON.stringify(ungSvar()), idag())]);
  } catch { return; }
  if (nr !== taeller) return;  // et nyere input er på vej
  rydFejl();
  const fejl = [rf, ru].filter((r) => !r.ok);
  if (fejl.length) {
    fejl.forEach((r) => visFejl(r.fejl.felt, r.fejl.besked));
    document.body.dataset.fremtid = "fejl";
    return;
  }
  fremtid = rf.data;
  ung = ru.data;
  tegn();
  document.body.dataset.fremtid = "klar";
}

const niveau = () => $("input[name=niveau]:checked").value;
const NIVEAUNAVN = { lav: "et lavt afkast", forventet: "det forventede afkast", hoej: "et højt afkast" };

function tegn() {
  const henvis = fremtid.henvis || ung.henvis;
  $("#ung-henvis").hidden = !henvis;
  $("#fremtid-resultat").hidden = henvis;
  if (henvis) return;
  tegnFremtid(fremtid);
  tegnEkstra(fremtid, ung);
}

/* ── Din fremtid (U01) ──────────────────────────────────────────────── */
function tegnFremtid(d) {
  udfyld(d.loen);
  const p = d.pension[niveau()];
  const h = d.horisont;
  $("#fremtid-hovedtal").textContent = `Du får ca. ${kr(p.netto)} om måneden efter skat som ${h.udbetaling_alder}-årig`;
  $("#fremtid-undertekst").textContent = `I dagens kroner, med folkepension. Med et lavt afkast ${kr(d.pension.lav.netto)}, `
    + `med et højt ${kr(d.pension.hoej.netto)} Uden pension fra arbejdsgiveren ${kr(d.uden_pension)}`;
  const linjer = [
    `Folkepension: ${kr(p.folkepension)}`,
    `ATP: ${kr(p.atp)}`,
    `Pension fra arbejdsgiveren: ${kr(p.arbejdsmarkedspension)}`,
    p.modregning > 0 ? `Fordi du har din egen pension, får du ${kr(p.modregning)} mindre i tillæg til folkepensionen før skat. Det kaldes modregning.` : null,
    h.status === "forventet"
      ? `Vi regner med, at du kan få folkepension som ${alder(h.folkepensionsalder)}-årig. Det er et skøn og ikke vedtaget. Pensionen fra arbejdsgiveren kan tidligst udbetales som ${alder(h.tidligste_udbetaling)}-årig.`
      : `Du kan få folkepension som ${alder(h.folkepensionsalder)}-årig. Pensionen fra arbejdsgiveren kan tidligst udbetales som ${alder(h.tidligste_udbetaling)}-årig.`,
  ];
  $("#fremtid-opdeling").replaceChildren(...linjer.filter(Boolean).map((t) => el("li", { tekst: t })));
  tegnFremtidGraf(d);
  tegnFremtidTabel(d);
  $("#fremtid-kilder").textContent = `Løn og pension: ${d.fag.kilde}`
    + (d.fag.fra_uddannelse ? " Faget har ikke tal i statistikken, så vi bruger lønnen for uddannelsen." : "")
    + ` Folkepensionsalder: ${h.kilde}. Afkast: ${d.afkast.kilde} (${d.afkast.dato}).`;
  $("#fremtid-forenklinger").replaceChildren(...d.forenklinger.map((f) => el("li", {}, el("strong", { tekst: `${f.titel}. ` }), `${f.beskrivelse} ${f.betydning}`)));
}

/* Statistikkens tal står i felterne, til borgeren retter dem; rettede felter er mærket "din egen". */
function udfyld(l) {
  const vaerdi = { startloen: talformat.format(l.startloen), loen_40: talformat.format(l.loen_40), pensionsandel: procentTal(l.pensionsandel) };
  for (const [felt, sel] of Object.entries(FELTER)) {
    if (!egne[felt]) $(sel).value = vaerdi[felt];
    $(HJAELP[felt]).textContent = egne[felt] ? "Dit eget tal." : STATISTIK[felt];
  }
  if (!egne.startloen) {
    $("#startloen-hjaelp").textContent = l.start_job > fremtid.horisont.alder + 0.1
      ? `Fra statistikken for faget, når du er færdig som ca. ${Math.floor(l.start_job)}-årig.` : STATISTIK.startloen;
  }
}

function grafValg(type, stablet) {
  return {
    responsive: true, maintainAspectRatio: false, animation: false,
    plugins: {
      legend: { position: "bottom", align: "start" },
      tooltip: { callbacks: { title: (t) => `${t[0].label} år`, label: (c) => ` ${c.dataset.label}: ${kr(c.raw)}` } },
    },
    scales: {
      x: { stacked: stablet, grid: { display: false }, ticks: { maxTicksLimit: 8 }, title: { display: true, text: "Alder" } },
      y: { stacked: stablet, ticks: { callback: (x) => kr(x), maxTicksLimit: 5 }, grid: { color: css("--graa-200") } },
    },
  };
}

function tegnFremtidGraf(d) {
  const f = d.depot;
  const data = {
    labels: f.forventet.alder.map((a) => `${a}`),
    datasets: [
      { label: "Lavt afkast", data: f.lav.depot, borderColor: css("--graa-600"), borderDash: [4, 4], pointRadius: 0 },
      { label: "Forventet afkast", data: f.forventet.depot, borderColor: css("--petrol-700"), borderWidth: 3, pointRadius: 0 },
      { label: "Højt afkast", data: f.hoej.depot, borderColor: css("--sand-500"), borderDash: [4, 4], pointRadius: 0 },
    ],
  };
  if (fremtidGraf) { fremtidGraf.data = data; fremtidGraf.update(); return; }
  fremtidGraf = new Chart($("#fremtid-graf"), { type: "line", data, options: grafValg("line", false) });
}

function tegnFremtidTabel(d) {
  const loen = new Map(d.loen.kurve.alder.map((a, i) => [a, d.loen.kurve.maaned[i]]));
  const f = d.depot.forventet;
  $("#fremtid-tabel").replaceChildren(el("table", {},
    el("caption", { class: "sr-only", tekst: "Løn om måneden og pensionsopsparing pr. alder i dagens kroner, forventet afkast" }),
    el("thead", {}, el("tr", {}, ...["Alder", "Løn om måneden", "Opsparing"].map((x) => el("th", { scope: "col", tekst: x })))),
    el("tbody", {}, f.alder.map((a, i) => el("tr", {}, el("th", { scope: "row", tekst: `${a} år` }),
      el("td", { tekst: loen.has(a) ? kr(loen.get(a)) : "–" }), el("td", { tekst: kr(f.depot[i]) }))))));
}

/* ── Spar ekstra op (U08): rente-på-rente på den ekstra opsparing ──────────────────────────────── */
function tegnEkstra(d, u) {
  const e = d.en_ting;
  $("#fremtid-en-ting").textContent = e.ekstra > 0
    ? `Så får du ca. ${kr(e.mere)} mere om måneden som pensionist, efter skat og modregning`
    : "Skriv et beløb, så ser du, hvad det giver som pensionist";
  const h = u.horisont;
  const f = u.forloeb[niveau()];
  const slut = f.samlet.length - 1;
  $("#ung-hovedtal").textContent = `Som ${alder(h.slutalder)}-årig har du ca. ${kr(f.samlet[slut])}`;
  $("#ung-undertekst").textContent = `Du har selv sparet ${kr(f.indbetalt[slut])} op. Afkastet er ${kr(f.afkast[slut])} `
    + `Med ${NIVEAUNAVN[niveau()]} på ${procent(u.afkast.pr_aar[niveau()])} om året efter inflation, omkostninger og skat af afkastet. `
    + "I dagens kroner, før skat ved udbetaling. Beløbet om måneden som pensionist er med det forventede afkast.";
  tegnUngGraf(f);
  tegnUngTabel(f);
  tegnHorisont(u);
  tegnSaetninger(u);
  tegnAktivklasser(u.aktivklasser);
}

function tegnUngGraf(f) {
  const data = {
    labels: f.alder.map((a) => `${Math.floor(a)}`),
    datasets: [
      { label: "Det du har sparet op", data: f.indbetalt, backgroundColor: css("--petrol-700") },
      { label: "Afkast (rente-på-rente)", data: f.afkast, backgroundColor: css("--sand-500") },
    ],
  };
  if (ungGraf) { ungGraf.data = data; ungGraf.update(); return; }
  ungGraf = new Chart($("#ung-graf"), { type: "bar", data, options: grafValg("bar", true) });
}

function tegnUngTabel(f) {
  $("#ung-tabel").replaceChildren(el("table", {},
    el("caption", { class: "sr-only", tekst: "Den ekstra opsparing pr. alder i dagens kroner" }),
    el("thead", {}, el("tr", {}, ...["Alder", "Sparet op", "Afkast", "I alt"].map((x) => el("th", { scope: "col", tekst: x })))),
    el("tbody", {}, f.alder.map((a, i) => el("tr", {}, el("th", { scope: "row", tekst: `${alder(a)} år` }),
      ...[f.indbetalt[i], f.afkast[i], f.samlet[i]].map((x) => el("td", { tekst: kr(x) })))))));
}

function tegnHorisont(d) {
  const h = d.horisont;
  const tekst = [`En pension kan tidligst udbetales som ${alder(h.tidligste_udbetaling)}-årig.`];
  if (d.kommission) {
    const k = d.kommission;
    tekst.push(h.scenarie === "gaeldende"
      ? `Med Pensionskommissionens forslag slutter du som ${alder(k.slutalder)}-årig og har ${kr(Math.abs(k.forskel))} mindre.`
      : `Med reglerne, som de er nu, slutter du som ${alder(k.slutalder)}-årig og har ${kr(Math.abs(k.forskel))} mere.`);
  }
  $("#ung-horisont-note").textContent = tekst.join(" ");
}

function tegnSaetninger(d) {
  const s = d.sammenligninger;
  const slut = alder(d.horisont.slutalder);
  const linjer = [
    `Afkastet giver dig ${kr(s.afkast)} oven i det, du selv sparer op.`,
    s.udskydelse !== null ? `Venter du ${s.udskydelse_aar} år med at starte, har du ${kr(s.udskydelse)} mindre som ${slut}-årig.` : null,
    s.foerste_10 !== null ? `Sparer du kun op de første ${s.udskydelse_aar} år og stopper så, har du stadig ${kr(s.foerste_10)} som ${slut}-årig.` : null,
    `Hver krone, du sparer op i dag, er ca. ${String(s.en_krone.toFixed(2)).replace(".", ",")} kr. værd som ${slut}-årig.`,
    `Er omkostningerne ${String(s.omkostning_sats * 100).replace(".", ",")} procentpoint højere om året, har du ${kr(s.omkostning)} mindre.`,
  ];
  $("#ung-saetninger").replaceChildren(...linjer.filter(Boolean).map((t) => el("li", { tekst: t })));
}

const KLASSER = { bank: "Bankkonto", obligationer: "Obligationer", blandet: "Halvt aktier, halvt obligationer", aktier: "Aktier" };

function tegnAktivklasser(a) {
  $("#ung-aktivklasser").replaceChildren(el("table", { class: "ung-klasser" },
    el("caption", { class: "sr-only", tekst: "Opsparingen efter antal år i fire slags opsparing, i dagens kroner, med et dårligt år" }),
    el("thead", {}, el("tr", {}, el("th", { scope: "col", tekst: "Opsparing" }),
      ...a.horisonter.map((x) => el("th", { scope: "col", tekst: `Om ${x} år` })))),
    el("tbody", {}, a.klasser.map((k) => el("tr", {},
      el("th", { scope: "row" }, KLASSER[k.id], el("span", { class: "ung-klasser__note", tekst: `ca. ${procent(k.real_aar_1)} om året` })),
      ...k.saldo.map((x, i) => el("td", {}, kr(x),
        el("span", { class: "ung-klasser__note", tekst: `Et dårligt år: ${k.daarligt_aar[i] < 0 ? "−" : "+"}${kr(Math.abs(k.daarligt_aar[i]))}` }))))))));
}

/* ── Forklaringer på tre niveauer (feature 020) ──────────────────────── */
const EMNER = ["ung_loen_og_pension", "ung_pension_efter_skat", "ung_rente_paa_rente", "ung_horisont", "ung_omkostninger"];

async function tegnForklaringer() {
  let k;
  try { k = await kald("forklaringer"); } catch { return; }
  const emner = EMNER.map((id) => k.emner.find((e) => e.id === id)).filter(Boolean);
  $("#fremtid-forklaringer").replaceChildren(...emner.map((e) => el("details", { class: "kort ung-forklaring" },
    el("summary", { tekst: e.titel }),
    el("p", { tekst: e.niveau1 }),
    el("details", {}, el("summary", { tekst: "Sådan regner vi" }), el("p", { tekst: e.niveau2 })),
    el("details", {}, el("summary", { tekst: "For eksperter" }), el("p", { tekst: e.niveau3 })))));
}

async function hentFag() {
  let r;
  try { r = await kald("fagkatalog"); } catch { return; }
  fagListe = r.data.fag;
  $("#fag-liste").replaceChildren(...fagListe.map((f) => el("option", { value: f.navn })));
  regn();
}

/* ── Opstart ─────────────────────────────────────────────────────────── */
let ventetid = null;
const senere = () => { clearTimeout(ventetid); ventetid = setTimeout(regn, 250); };
for (const [felt, sel] of Object.entries(FELTER)) {
  $(sel).addEventListener("input", () => { egne[felt] = $(sel).value.trim() !== ""; senere(); });
}
$("#fag").addEventListener("change", () => {  // et nyt fag: statistikkens løn igen
  egne.startloen = egne.loen_40 = egne.pensionsandel = false;
  regn();
});
["#beloeb", "#horisont-alder", "#bankrente"].forEach((s) => $(s).addEventListener("input", senere));
["#foedt-maaned", "#foedt-aar", "#har-pension", "#scenarie", "#arbejder", "#horisont"].forEach((s) => $(s).addEventListener("change", regn));
$$("input[name=niveau]").forEach((i) => i.addEventListener("change", () => fremtid && !fremtid.henvis && tegn()));
$$("form").forEach((f) => f.addEventListener("submit", (e) => { e.preventDefault(); regn(); }));
// Årene fra i år og 70 år tilbage, nyeste først. Ældre end 35 år får en henvisning til hovedappen.
const iAar = Number(idag().slice(0, 4));
$("#foedt-aar").append(...Array.from({ length: 71 }, (_, i) => el("option", { value: String(iAar - i), tekst: String(iAar - i) })));
visMotor({ andel: 0 });
tegnForklaringer();
hentFag();
