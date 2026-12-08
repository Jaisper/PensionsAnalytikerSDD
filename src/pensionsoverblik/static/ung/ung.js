/* Pensionsoverblik Ung (U08): hvad bliver det til? Frontend uden build-trin.
   Alle tal kommer fra Python-kernen i ../worker.js (app.ung). Her formateres og vises de kun.
   Intet forlader browseren (Princip XI). */
"use strict";

const $ = (sel, rod = document) => rod.querySelector(sel);
const $$ = (sel, rod = document) => [...rod.querySelectorAll(sel)];
const talformat = new Intl.NumberFormat("da-DK", { maximumFractionDigits: 0 });
const kr = (n) => `${talformat.format(Math.round(n))} kr.`;
const procent = (v) => `${String(+(v * 100).toFixed(1)).replace(".", ",")} %`;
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

function svar() {
  return {
    foedt: foedt(),
    maaned_beloeb: heltal($("#beloeb").value) || "0",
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

/* ── Beregning ────────────────────────────────────────────────────────── */
let senest = null;
let taeller = 0;
let graf = null;

async function regn() {
  $("#horisont-alder-felt").hidden = $("#horisont").value !== "alder";
  if (!foedt()) return;
  const nr = ++taeller;
  document.body.dataset.ung = "regner";
  let r;
  try { r = await kald("ung", JSON.stringify(svar()), idag()); } catch { return; }
  if (nr !== taeller) return;  // et nyere input er på vej
  rydFejl();
  if (!r.ok) {
    visFejl(r.fejl.felt, r.fejl.besked);
    document.body.dataset.ung = "fejl";
    return;
  }
  senest = r.data;
  tegn();
  document.body.dataset.ung = "klar";
}

const niveau = () => $("input[name=niveau]:checked").value;

function tegn() {
  const d = senest;
  $("#ung-henvis").hidden = !d.henvis;
  $("#ung-resultat").hidden = d.henvis;
  if (d.henvis) return;
  const h = d.horisont;
  const f = d.forloeb[niveau()];
  const slut = f.samlet.length - 1;
  const navn = { lav: "et lavt afkast", forventet: "det forventede afkast", hoej: "et højt afkast" }[niveau()];
  $("#ung-hovedtal").textContent = `Som ${alder(h.slutalder)}-årig har du ca. ${kr(f.samlet[slut])}`;
  $("#ung-undertekst").textContent = `Du har selv sparet ${kr(f.indbetalt[slut])} op. Afkastet er ${kr(f.afkast[slut])} `
    + `Med ${navn} på ${procent(d.afkast.pr_aar[niveau()])} om året efter inflation, omkostninger og skat af afkastet. `
    + "I dagens kroner, før skat ved udbetaling.";
  tegnGraf(f);
  tegnTabel(f);
  tegnHorisont(d);
  tegnSaetninger(d);
  tegnAktivklasser(d.aktivklasser);
}

function tegnGraf(f) {
  const data = {
    labels: f.alder.map((a) => `${Math.floor(a)}`),
    datasets: [
      { label: "Det du har sparet op", data: f.indbetalt, backgroundColor: css("--petrol-700") },
      { label: "Afkast (rente-på-rente)", data: f.afkast, backgroundColor: css("--sand-500") },
    ],
  };
  if (graf) { graf.data = data; graf.update(); return; }
  graf = new Chart($("#ung-graf"), {
    type: "bar", data,
    options: {
      responsive: true, maintainAspectRatio: false, animation: false,
      plugins: {
        legend: { position: "bottom", align: "start" },
        tooltip: { callbacks: { title: (t) => `${t[0].label} år`, label: (c) => ` ${c.dataset.label}: ${kr(c.raw)}` } },
      },
      scales: {
        x: { stacked: true, grid: { display: false }, ticks: { maxTicksLimit: 8 }, title: { display: true, text: "Alder" } },
        y: { stacked: true, ticks: { callback: (x) => kr(x), maxTicksLimit: 5 }, grid: { color: css("--graa-200") } },
      },
    },
  });
}

function tegnTabel(f) {
  $("#ung-tabel").replaceChildren(el("table", {},
    el("caption", { class: "sr-only", tekst: "Opsparingen pr. alder i dagens kroner" }),
    el("thead", {}, el("tr", {}, ...["Alder", "Sparet op", "Afkast", "I alt"].map((x) => el("th", { scope: "col", tekst: x })))),
    el("tbody", {}, f.alder.map((a, i) => el("tr", {}, el("th", { scope: "row", tekst: `${alder(a)} år` }),
      ...[f.indbetalt[i], f.afkast[i], f.samlet[i]].map((x) => el("td", { tekst: kr(x) })))))));
}

function tegnHorisont(d) {
  const h = d.horisont;
  const tekst = [];
  if (h.status === "forventet") {
    tekst.push(`Vi regner med, at du kan få folkepension som ${alder(h.folkepensionsalder)}-årig. Det er et skøn og ikke vedtaget.`);
  } else {
    tekst.push(`Du kan få folkepension som ${alder(h.folkepensionsalder)}-årig.`);
  }
  tekst.push(`En pension kan tidligst udbetales som ${alder(h.tidligste_udbetaling)}-årig.`);
  if (d.kommission) {
    const k = d.kommission;
    tekst.push(h.scenarie === "gaeldende"
      ? `Med Pensionskommissionens forslag slutter du som ${alder(k.slutalder)}-årig og har ${kr(Math.abs(k.forskel))} mindre.`
      : `Med reglerne, som de er nu, slutter du som ${alder(k.slutalder)}-årig og har ${kr(Math.abs(k.forskel))} mere.`);
  }
  tekst.push(`Kilde: ${h.kilde}. Afkast: ${d.afkast.kilde} (${d.afkast.dato}).`);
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
async function tegnForklaringer() {
  let k;
  try { k = await kald("forklaringer"); } catch { return; }
  const emner = ["ung_rente_paa_rente", "ung_horisont", "ung_omkostninger"].map((id) => k.emner.find((e) => e.id === id)).filter(Boolean);
  $("#ung-forklaringer").replaceChildren(...emner.map((e) => el("details", { class: "kort ung-forklaring" },
    el("summary", { tekst: e.titel }),
    el("p", { tekst: e.niveau1 }),
    el("details", {}, el("summary", { tekst: "Sådan regner vi" }), el("p", { tekst: e.niveau2 })),
    el("details", {}, el("summary", { tekst: "For eksperter" }), el("p", { tekst: e.niveau3 })))));
}

/* ── Opstart ─────────────────────────────────────────────────────────── */
let ventetid = null;
const senere = () => { clearTimeout(ventetid); ventetid = setTimeout(regn, 150); };
["#beloeb", "#horisont-alder", "#bankrente"].forEach((s) => $(s).addEventListener("input", senere));
["#foedt-maaned", "#foedt-aar", "#horisont", "#scenarie"].forEach((s) => $(s).addEventListener("change", regn));
$$("input[name=niveau]").forEach((i) => i.addEventListener("change", () => senest && !senest.henvis && tegn()));
$("#ung-form").addEventListener("submit", (e) => { e.preventDefault(); regn(); });
// Årene fra i år og 70 år tilbage, nyeste først. Ældre end 35 år får en henvisning til hovedappen.
const iAar = Number(idag().slice(0, 4));
$("#foedt-aar").append(...Array.from({ length: 71 }, (_, i) => el("option", { value: String(iAar - i), tekst: String(iAar - i) })));
visMotor({ andel: 0 });
tegnForklaringer();
regn();
