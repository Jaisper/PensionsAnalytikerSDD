/* Pensionsoverblik Ung (U01): din fremtid på 2 minutter. Frontend uden build-trin.
   Alle tal kommer fra Python-kernen i ../../worker.js (app.din_fremtid). Her formateres og vises de kun.
   Intet forlader browseren (Princip XI). */
"use strict";

const $ = (sel, rod = document) => rod.querySelector(sel);
const $$ = (sel, rod = document) => [...rod.querySelectorAll(sel)];
const talformat = new Intl.NumberFormat("da-DK", { maximumFractionDigits: 0 });
const kr = (n) => `${talformat.format(Math.round(n))} kr.`;
const procentTal = (v) => String(+(v * 100).toFixed(1)).replace(".", ",");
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
const motor = new Worker("../../worker.js", { type: "module" });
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

const heltal = (s) => s.replace(/[\s.]/g, "");  // 1.000 og 1 000 er tusind
const decimaltal = (s) => s.trim().replace(/\s/g, "").replace(",", ".");
const foedt = () => ($("#foedt-maaned").value && $("#foedt-aar").value ? `${$("#foedt-aar").value}-${$("#foedt-maaned").value}` : "");
const fagId = () => {
  const navn = $("#fag").value.trim().toLowerCase();
  return fagListe.find((f) => f.navn.toLowerCase() === navn)?.id || "";
};

function svar() {
  return {
    foedt: foedt(),
    fag: fagId(),
    startloen: egne.startloen ? heltal($("#startloen").value) : "",
    loen_40: egne.loen_40 ? heltal($("#loen-40").value) : "",
    har_pension: $("#har-pension").value === "ja",
    pension_pct: egne.pensionsandel ? decimaltal($("#pension-pct").value) : "",
    arbejder_allerede: $("#arbejder").checked,
    scenarie: $("#scenarie").value,
  };
}

function rydFejl() {
  $$(".felt--fejl").forEach((f) => f.classList.remove("felt--fejl"));
  $$(".felt__fejl").forEach((p) => p.remove());
  $$("[aria-invalid]").forEach((i) => i.removeAttribute("aria-invalid"));
}

function visFejl(felt, besked) {
  const maal = $(`[data-felt="${felt}"]`);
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
  $("#pension-pct").disabled = $("#har-pension").value === "nej";
  if (!foedt() || !fagId()) return;
  const nr = ++taeller;
  document.body.dataset.fremtid = "regner";
  let r;
  try { r = await kald("din_fremtid", JSON.stringify(svar()), idag()); } catch { return; }
  if (nr !== taeller) return;  // et nyere input er på vej
  rydFejl();
  if (!r.ok) {
    visFejl(r.fejl.felt, r.fejl.besked);
    document.body.dataset.fremtid = "fejl";
    return;
  }
  senest = r.data;
  tegn();
  document.body.dataset.fremtid = "klar";
}

const niveau = () => $("input[name=niveau]:checked").value;

function tegn() {
  const d = senest;
  $("#fremtid-henvis").hidden = !d.henvis;
  $("#fremtid-resultat").hidden = d.henvis;
  if (d.henvis) return;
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
  const e = d.en_ting;
  $("#fremtid-en-ting").textContent = `Hvis du sparer ${kr(e.ekstra)} ekstra op om måneden fra nu, får du ca. ${kr(e.mere)} mere `
    + "om måneden som pensionist, efter skat og modregning. Det er med det forventede afkast.";
  tegnGraf(d);
  tegnTabel(d);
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
    $("#startloen-hjaelp").textContent = l.start_job > senest.horisont.alder + 0.1
      ? `Fra statistikken for faget, når du er færdig som ca. ${Math.floor(l.start_job)}-årig.` : STATISTIK.startloen;
  }
}

function tegnGraf(d) {
  const f = d.depot;
  const data = {
    labels: f.forventet.alder.map((a) => `${a}`),
    datasets: [
      { label: "Lavt afkast", data: f.lav.depot, borderColor: css("--graa-600"), borderDash: [4, 4], pointRadius: 0 },
      { label: "Forventet afkast", data: f.forventet.depot, borderColor: css("--petrol-700"), borderWidth: 3, pointRadius: 0 },
      { label: "Højt afkast", data: f.hoej.depot, borderColor: css("--sand-500"), borderDash: [4, 4], pointRadius: 0 },
    ],
  };
  if (graf) { graf.data = data; graf.update(); return; }
  graf = new Chart($("#fremtid-graf"), {
    type: "line", data,
    options: {
      responsive: true, maintainAspectRatio: false, animation: false,
      plugins: {
        legend: { position: "bottom", align: "start" },
        tooltip: { callbacks: { title: (t) => `${t[0].label} år`, label: (c) => ` ${c.dataset.label}: ${kr(c.raw)}` } },
      },
      scales: {
        x: { grid: { display: false }, ticks: { maxTicksLimit: 8 }, title: { display: true, text: "Alder" } },
        y: { ticks: { callback: (x) => kr(x), maxTicksLimit: 5 }, grid: { color: css("--graa-200") } },
      },
    },
  });
}

function tegnTabel(d) {
  const loen = new Map(d.loen.kurve.alder.map((a, i) => [a, d.loen.kurve.maaned[i]]));
  const f = d.depot.forventet;
  $("#fremtid-tabel").replaceChildren(el("table", {},
    el("caption", { class: "sr-only", tekst: "Løn om måneden og pensionsopsparing pr. alder i dagens kroner, forventet afkast" }),
    el("thead", {}, el("tr", {}, ...["Alder", "Løn om måneden", "Opsparing"].map((x) => el("th", { scope: "col", tekst: x })))),
    el("tbody", {}, f.alder.map((a, i) => el("tr", {}, el("th", { scope: "row", tekst: `${a} år` }),
      el("td", { tekst: loen.has(a) ? kr(loen.get(a)) : "–" }), el("td", { tekst: kr(f.depot[i]) }))))));
}

/* ── Forklaringer på tre niveauer (feature 020) ──────────────────────── */
async function tegnForklaringer() {
  let k;
  try { k = await kald("forklaringer"); } catch { return; }
  const emner = ["ung_loen_og_pension", "ung_pension_efter_skat", "ung_horisont"].map((id) => k.emner.find((e) => e.id === id)).filter(Boolean);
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
["#foedt-maaned", "#foedt-aar", "#har-pension", "#scenarie", "#arbejder"].forEach((s) => $(s).addEventListener("change", regn));
$$("input[name=niveau]").forEach((i) => i.addEventListener("change", () => senest && !senest.henvis && tegn()));
$("#fremtid-form").addEventListener("submit", (e) => { e.preventDefault(); regn(); });
// Årene fra i år og 70 år tilbage, nyeste først. Ældre end 35 år får en henvisning til hovedappen.
const iAar = Number(idag().slice(0, 4));
$("#foedt-aar").append(...Array.from({ length: 71 }, (_, i) => el("option", { value: String(iAar - i), tekst: String(iAar - i) })));
visMotor({ andel: 0 });
tegnForklaringer();
hentFag();
