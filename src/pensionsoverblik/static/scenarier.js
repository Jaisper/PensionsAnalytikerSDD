/* Feature 043a: scenarier — gem, sammenlign og "Hvad hvis …?" (spec 043, skitse godkendt 2026-12-10).
   Alle tal og forskelle kommer fra kernen (scenarie_tal, sammenlign, daekning). Her omformateres kun.
   Gemte scenarier regnes én gang og caches; en ændring af planen nu regner dem ikke om (FR-003). */

const MAKS_SCENARIER = 3;
const BOGSTAVER = ["A", "B", "C"];
// Stregtype og farve pr. bogstav (FR-004): kan skelnes uden farve. Kortenes kant følger stregen.
const SPOEGELSE = {
  A: { streg: [9, 5], kant: "dashed", farve: "--petrol-950" },
  B: { streg: [2, 4], kant: "dotted", farve: "--kilde-checks" },
  C: { streg: [12, 4, 2, 4], kant: "double", farve: "--graa-600" },
};
const GRUNDLAG_TEKST = { branchestandard: "Som pensionsselskaberne", egne: "Dine egne forventninger" };

tilstand.scenarier = [];  // [{ bogstav, navn, svar, udfald, oprettet, tal, fejl, note }]
tilstand.behov = null;    // dit behov pr. måned efter skat (US4)
tilstand.nuTal = null;    // { noegle, tal } nøgletal med lavt afkast for planen nu (egne forventninger)
let scenarieTegning = 0;

const rund100 = (x) => Math.round(x / 100) * 100;
const fortegn = (x) => (x > 0 ? "+" : x < 0 ? "−" : "±");
const mdForskel = (x) => `${fortegn(rund100(x))}${kr(Math.abs(rund100(x)))} kr./md.`;
const visningsNoegle = (s) => (tilstand.hvem === "samlet" ? "samlet" : tilstand.hvem);

function scenarieBesked(tekst) { $("#scenarie-besked").textContent = tekst; }

async function regnScenarie(s) {
  try {
    const r = await kald("scenarie_tal", JSON.stringify(s.svar), idag(), s.udfald);
    s.tal = r.ok ? r.data : null;
    s.fejl = r.ok ? null : r.fejl.besked;
  } catch {
    s.tal = null;
    s.fejl = "Kunne ikke regnes lige nu.";
  }
}

function svarNoegleFor(svar, udfald = "forventet") { return `${udfald}|${JSON.stringify(svar)}`; }

function erGemt(svar, udfald = "forventet") {
  const n = svarNoegleFor(svar, udfald);
  return tilstand.scenarier.some((s) => svarNoegleFor(s.svar, s.udfald) === n);
}

function standardNavn(svar) {
  const stop = svar?.person?.loen?.stop_alder;
  if (!tilstand.scenarier.length && JSON.stringify(svar) === JSON.stringify(tilstand.mineSvar)) return "Mine svar";
  return stop ? `Stop ved ${stop}` : "Din plan";
}

/** Gemmer et scenarie (US1). Højst tre; et fjerde afvises med en besked (accept 3). */
async function gemScenarie(svar = tilstand.aktuelleSvar, udfald = "forventet", navn = null) {
  if (tilstand.scenarier.length >= MAKS_SCENARIER) {
    scenarieBesked("Du har gemt tre scenarier. Fjern ét først.");
    return null;
  }
  if (erGemt(svar, udfald)) { scenarieBesked("Den plan er allerede gemt."); return null; }
  const bogstav = BOGSTAVER[tilstand.scenarier.length];
  const s = { bogstav, navn: navn || standardNavn(svar), svar: structuredClone(svar), udfald, oprettet: idag(),
    tal: null, fejl: null, note: null };
  tilstand.scenarier.push(s);
  scenarieBesked(`Gemt som ${bogstav}. Regner …`);
  await regnScenarie(s);
  scenarieBesked(s.fejl ? `${bogstav} kan ikke regnes: ${s.fejl}` : `Gemt som ${bogstav}.`);
  tegnScenarier(true);
  return s;
}

function fjernScenarie(bogstav) {
  tilstand.scenarier = tilstand.scenarier.filter((s) => s.bogstav !== bogstav);
  tilstand.scenarier.forEach((s, i) => (s.bogstav = BOGSTAVER[i]));  // A findes altid, når der er scenarier
  scenarieBesked(`${bogstav} er fjernet.`);
  tegnScenarier(true);
}

function visScenarie(s) {
  tilstand.aktuelleSvar = structuredClone(s.svar);
  synkroniserFormular();
  tegnSkydere();
  scenarieBesked(`${s.bogstav} er nu din plan.`);
  genberegn();
}

/** Planen før en "Hvad hvis"-ændring gemmes, hvis den ikke er gemt (US2). */
async function gemPlanenFoer() {
  if (erGemt(tilstand.aktuelleSvar) || tilstand.scenarier.length >= MAKS_SCENARIER) return;
  await gemScenarie(tilstand.aktuelleSvar);
}

async function brugHvadHvis(k) {
  if (!k.mulig) return;
  await gemPlanenFoer();
  if (k.som === "scenarie") { await gemScenarie(k.svar, k.udfald, k.navn); return; }
  tilstand.aktuelleSvar = structuredClone(k.svar);
  synkroniserFormular();
  tegnSkydere();
  scenarieBesked(`${k.tekst}: din plan er ændret. Forskellen til A står ovenfor.`);
  genberegn();
}

/* ── Tal for planen nu ─────────────────────────────────────────────── */
function nuTal() { return tilstand.vDig?.noegletal ?? null; }

/** Planen nu med lavt afkast. Branchestandarden har det i forvejen; med egne forventninger én beregning mere. */
async function nuTalMedLav() {
  const tal = nuTal();
  if (!tal) return null;
  if (tal.dig.lav_maaned !== null) return tal;
  const noegle = JSON.stringify(tilstand.aktuelleSvar);
  if (tilstand.nuTal?.noegle === noegle) return tilstand.nuTal.tal;
  const r = await kald("scenarie_tal", noegle, idag(), "forventet");
  if (!r.ok) return tal;
  tilstand.nuTal = { noegle, tal: r.data };
  return r.data;
}

/* ── Tegning ───────────────────────────────────────────────────────── */
async function tegnScenarier(medGraf = false) {
  const nr = ++scenarieTegning;
  const har = tilstand.scenarier.length > 0;
  $("#scenarier-panel").hidden = !har;
  $("#gem-scenarie").disabled = !!tilstand.soeger;
  $("#scenarie-antal").textContent = har ? `${tilstand.scenarier.length} af ${MAKS_SCENARIER} gemt` : "";
  if (medGraf && tilstand.hvem !== "samlet" && tilstand.v) tegnGraf(tilstand.v);
  tegnSpoegelseNote();
  await tegnForskel(nr);
  if (nr !== scenarieTegning) return;
  await tegnKortOgTabel(nr);
  if (nr !== scenarieTegning) return;
  await tegnBehov(nr);
  regnHvadHvis(nr);
}

async function tegnForskel(nr) {
  const p = $("#scenarie-forskel");
  const a = tilstand.scenarier[0];
  const nu = nuTal()?.[visningsNoegle()];
  const aTal = a?.tal?.[visningsNoegle()];
  if (!a || !aTal || !nu) { p.hidden = true; $("#scenarie-aendringer").hidden = true; return; }
  const [f, ae] = await Promise.all([kald("sammenlign", JSON.stringify(aTal), JSON.stringify(nu)),
    kald("aendringer", JSON.stringify(a.svar), JSON.stringify(tilstand.aktuelleSvar))]);
  if (nr !== scenarieTegning || !f.ok) return;
  const d = f.data;
  const slut = nu.til_alder ? `som ${nu.til_alder}-årig` : "til sidst";
  const formue = rund100(d.formue_slut) === 0 ? "" : ` og ${kr(Math.abs(Math.round(d.formue_slut / 1000) * 1000))} kr. ${d.formue_slut > 0 ? "mere" : "mindre"} tilbage ${slut}`;
  p.textContent = rund100(d.fast_maaned) === 0 && !formue
    ? "Samme faste beløb som A."
    : `${d.fast_maaned > 0 ? "▲" : d.fast_maaned < 0 ? "▼" : "="} ${mdForskel(d.fast_maaned)} efter skat mod A${formue}.`;
  p.hidden = false;
  const liste = ae.ok ? ae.data : [];
  $("#scenarie-aendringer").hidden = !liste.length;
  $("#scenarie-aendringer-liste").replaceChildren(...liste.map((t) => el("li", { tekst: t })));
}

function kortMeta(s) {
  const dele = [GRUNDLAG_TEKST[s.tal?.grundlag] ?? null, s.udfald === "lav" ? "lavt afkast" : null,
    `gemt ${s.oprettet.split("-").reverse().slice(0, 2).join(".")}.`];
  return dele.filter(Boolean).join(" · ");
}

async function tegnKortOgTabel(nr) {
  const n = visningsNoegle();
  const a = tilstand.scenarier[0]?.tal?.[n];
  const forskelle = await Promise.all(tilstand.scenarier.map((s, i) => (i > 0 && a && s.tal?.[n]
    ? kald("sammenlign", JSON.stringify(a), JSON.stringify(s.tal[n])) : null)));
  if (nr !== scenarieTegning) return;
  const kort = tilstand.scenarier.map((s, i) => {
    const t = s.tal?.[n];
    const f = forskelle[i]?.ok ? forskelle[i].data : null;
    const stil = SPOEGELSE[s.bogstav];
    const vis = el("button", { type: "button", class: "knap knap--sekundaer", tekst: "Vis", "aria-label": `Vis ${s.bogstav}: ${s.navn}` });
    const fjern = el("button", { type: "button", class: "knap knap--sekundaer", tekst: "Fjern", "aria-label": `Fjern ${s.bogstav}: ${s.navn}` });
    vis.addEventListener("click", () => visScenarie(s));
    fjern.addEventListener("click", () => fjernScenarie(s.bogstav));
    return el("article", { class: "scenarie", style: `border-top: 5px ${stil.kant} var(${stil.farve})`, "data-bogstav": s.bogstav },
      el("h3", { class: "scenarie__titel", tekst: `${s.bogstav} · ${s.navn}` }),
      s.fejl ? el("p", { class: "scenarie__fejl", tekst: `! Kan ikke regnes: ${s.fejl}` })
        : el("p", { class: "scenarie__beloeb" }, t ? `${kr(rund100(t.fast_maaned))} kr./md.` : "Regner …",
          f ? el("span", { class: "scenarie__forskel", tekst: ` ${mdForskel(f.fast_maaned)} mod A` }) : null),
      el("p", { class: "scenarie__meta", tekst: kortMeta(s) }),
      s.note ? el("p", { class: "scenarie__note", tekst: `≈ ${s.note}` }) : null,
      el("div", { class: "scenarie__knapper" }, s.fejl || s.udfald === "lav" ? null : vis, fjern));
  });
  if (tilstand.scenarier.length < MAKS_SCENARIER) {
    kort.push(el("article", { class: "scenarie scenarie--ledig" },
      el("h3", { class: "scenarie__titel", tekst: `${BOGSTAVER[tilstand.scenarier.length]} · Ledig plads` }),
      el("p", { tekst: `Tryk "Gem som scenarie" eller en "Hvad hvis"-knap. Du kan gemme ${MAKS_SCENARIER}.` })));
  }
  $("#scenarie-kort").replaceChildren(...kort);
  await tegnSideOmSide(nr, forskelle);
}

// Nøgletallene i rækker (US3). `bedst`: "max" eller "min" (markeres med ✓ og tekst, FR-004/US3).
const RAEKKER = [
  { titel: "Fast beløb pr. måned efter skat", vaerdi: (t) => t.fast_maaned, tekst: (x) => `${kr(rund100(x))} kr.`, bedst: "max", forskel: "fast_maaned" },
  { titel: "Første og sidste udbetalingsår", tekst: (_x, t) => `${t.foerste_aar}–${t.sidste_aar}` },
  { titel: "Skat til planens slutning", vaerdi: (t) => t.skat_i_alt, tekst: (x) => `${kr(Math.round(x / 1000) * 1000)} kr.`, bedst: "min" },
  { titel: "Folkepension og tillæg i alt, før skat", vaerdi: (t) => t.folkepension_i_alt, tekst: (x) => `${kr(Math.round(x / 1000) * 1000)} kr.`, bedst: "max" },
  { titel: "Tilbage ved planens slutning", vaerdi: (t) => t.formue_slut, tekst: (x) => `${kr(Math.round(x / 1000) * 1000)} kr.`, bedst: "max" },
  { titel: "Med lavt afkast pr. måned", vaerdi: (t) => t.lav_maaned, tekst: (x) => (x === null ? "–" : `${kr(rund100(x))} kr.`), bedst: "max" },
];
const BEDST_TEKST = { max: "Mest", min: "Mindst" };

async function tegnSideOmSide(nr, forskelle) {
  // Uden gemte scenarier er der intet at sammenligne, og planen nu regnes ikke med lavt afkast (det koster to
  // fulde beregninger med egne forventninger og ville forsinke søgningen efter den bedste plan).
  if (!tilstand.scenarier.length) { $("#side-om-side").replaceChildren(); return; }
  const n = visningsNoegle();
  const nu = (await nuTalMedLav())?.[n];
  if (nr !== scenarieTegning) return;
  const kolonner = [...tilstand.scenarier.map((s) => ({ titel: `${s.bogstav} · ${s.navn}`, t: s.tal?.[n] ?? null })),
    { titel: "Nu", t: nu ?? null }].filter((k) => k.t);
  const hoved = el("tr", {}, el("th", { scope: "col", tekst: "Nøgletal" }), ...kolonner.map((k) => el("th", { scope: "col", tekst: k.titel })));
  const raekker = RAEKKER.map((r) => {
    const vaerdier = kolonner.map((k) => (r.vaerdi ? r.vaerdi(k.t) : null));
    const tal = vaerdier.filter((x) => x !== null && x !== undefined).map((x) => Math.round(x));
    const bedste = r.bedst && new Set(tal).size > 1 ? (r.bedst === "max" ? Math.max(...tal) : Math.min(...tal)) : null;
    return el("tr", {}, el("th", { scope: "row", tekst: r.titel }), ...kolonner.map((k, i) => {
      const x = vaerdier[i];
      const marker = bedste !== null && x !== null && Math.round(x) === bedste;
      return el("td", { class: marker ? "bedst" : null }, r.tekst(x, k.t),
        marker ? el("strong", { tekst: ` ✓ ${BEDST_TEKST[r.bedst]}` }) : null);
    }));
  });
  $("#side-om-side").replaceChildren(el("table", { class: "side-om-side" },
    el("caption", { class: "sr-only", tekst: "Dine scenarier og planen nu side om side, i dagens kroner" }),
    el("thead", {}, hoved), el("tbody", {}, raekker)));
}

async function tegnBehov(nr) {
  const p = $("#behov-svar");
  const behov = tilstand.behov;
  if (!behov) { p.textContent = ""; return; }
  const tal = (await nuTalMedLav())?.[visningsNoegle()];
  if (nr !== scenarieTegning || !tal) return;
  const r = await kald("daekning", JSON.stringify(tal), behov);
  if (nr !== scenarieTegning || !r.ok) return;
  const d = r.data;
  const naar = d.fra_alder !== null ? `fra ${d.fra_alder} år` : `fra ${d.fra_aar}`;
  p.textContent = d.daekket
    ? (d.lavt ? "✓ Også med lavt afkast har du nok i alle år." : "✓ Du har nok i alle år.")
    : `! ${d.lavt ? "Med lavt afkast mangler" : "Du mangler"} du ca. ${kr(rund100(d.mangler_maaned))} kr. om måneden ${naar}.`;
}

/* ── "Hvad hvis …?" (US2) ──────────────────────────────────────────── */
async function regnHvadHvis(nr) {
  const boks = $("#hvad-hvis");
  if (tilstand.hvem !== "dig" || !tilstand.aktuelleSvar) { boks.hidden = true; return; }
  let r;
  try { r = await kald("hvad_hvis", JSON.stringify(tilstand.aktuelleSvar), idag()); } catch { return; }
  if (nr !== scenarieTegning || !r.ok) return;
  const hvorfor = [];
  const knapper = r.data.map((k) => {
    const id = `hvad-hvis-${k.id}`;
    const b = el("button", { type: "button", class: "knap knap--sekundaer", id, "data-hvad-hvis": k.id, disabled: !k.mulig,
      "aria-describedby": k.mulig ? null : `${id}-hvorfor` }, k.tekst);
    b.addEventListener("click", () => brugHvadHvis(k));
    if (!k.mulig) hvorfor.push(el("li", { id: `${id}-hvorfor`, tekst: `${k.tekst}: ${k.hvorfor}` }));
    return b;
  });
  $("#hvad-hvis-knapper").replaceChildren(...knapper);
  $("#hvad-hvis-hvorfor").replaceChildren(...hvorfor);
  boks.hidden = !knapper.length;
}

/* ── Spøgelseslinjer i grafen (US1, FR-004) ─────────────────────────── */
function spoegelseDatasaet(v) {
  if (tilstand.kroner === "aarets" || tilstand.hvem === "samlet") return [];
  return tilstand.scenarier.filter((s) => s.tal?.[tilstand.hvem]).map((s) => {
    const t = s.tal[tilstand.hvem];
    const data = v.graf.aldre.map((alder) => {
      const x = t.pr_aar[String(t.foedselsaar + alder)];
      return x === undefined ? null : Math.round(x);
    });
    const stil = SPOEGELSE[s.bogstav];
    return { type: "line", label: `${s.bogstav}: ${s.navn}`, data, borderColor: css(stil.farve), borderDash: stil.streg,
      borderWidth: 2.5, pointRadius: 0, tension: 0, order: -1, stack: `spoegelse-${s.bogstav}`, $spoegelse: s.bogstav };
  });
}

function spoegelseForklaring() {
  if (tilstand.kroner === "aarets" || tilstand.hvem === "samlet") return [];
  return tilstand.scenarier.filter((s) => s.tal?.[tilstand.hvem]).map((s) => el("li", {},
    el("i", { class: `linje linje--${SPOEGELSE[s.bogstav].kant}`, style: `border-color: var(${SPOEGELSE[s.bogstav].farve})`, "aria-hidden": "true" }),
    `${s.bogstav}: ${s.navn}`));
}

function tegnSpoegelseNote() {
  const note = $("#spoegelse-note");
  note.hidden = !(tilstand.scenarier.length && tilstand.kroner === "aarets");
  note.textContent = "Dine gemte scenarier vises i grafen, når beløbene er i dagens kroner.";
}

const SPOEGELSE_PLUGIN = {
  // Slutetiket med bogstav og beløb ved hver spøgelseslinjes sidste år. Etiketterne skubbes fra hinanden
  // lodret, så de ikke overlapper (FR-004). Felterne gemmes i chart.$spoegelseEtiketter (tests).
  id: "spoegelse",
  afterDatasetsDraw(chart) {
    chart.$spoegelseEtiketter = [];
    const linjer = chart.data.datasets.map((d, n) => [d, n]).filter(([d]) => d.$spoegelse);
    if (!linjer.length) return;
    const { ctx, chartArea } = chart;
    const HOEJDE = 18;
    ctx.save();
    ctx.font = "700 12px system-ui, sans-serif";
    ctx.textBaseline = "middle";
    ctx.textAlign = "right";
    const etiketter = linjer.map(([d, n]) => {
      const i = d.data.findLastIndex((x) => x !== null);
      const p = chart.getDatasetMeta(n).data[i];
      return p && { d, x: Math.min(p.x, chartArea.right) - 4, y: p.y - 10, tekst: `${d.$spoegelse} ${kr(rund100(d.data[i]))}` };
    }).filter(Boolean).sort((a, b) => a.y - b.y);
    for (let i = 1; i < etiketter.length; i++) {
      if (etiketter[i].y - etiketter[i - 1].y < HOEJDE) etiketter[i].y = etiketter[i - 1].y + HOEJDE;
    }
    for (const e of etiketter) {
      const bredde = ctx.measureText(e.tekst).width;
      e.y = Math.max(chartArea.top + HOEJDE / 2, e.y);
      chart.$spoegelseEtiketter.push({ x0: e.x - bredde, x1: e.x, y0: e.y - HOEJDE / 2, y1: e.y + HOEJDE / 2, tekst: e.tekst });
      ctx.lineWidth = 4;
      ctx.lineJoin = "round";
      ctx.strokeStyle = css("--hvid") || "#fff";
      ctx.strokeText(e.tekst, e.x, e.y);
      ctx.fillStyle = e.d.borderColor;
      ctx.fillText(e.tekst, e.x, e.y);
    }
    ctx.restore();
  },
};

/* ── Hændelser ─────────────────────────────────────────────────────── */
let behovTimer = null;
document.addEventListener("DOMContentLoaded", () => {
  $("#gem-scenarie").addEventListener("click", () => gemScenarie());
  $("#behov").addEventListener("input", () => {
    clearTimeout(behovTimer);
    behovTimer = setTimeout(() => {
      const x = beloeb($("#behov").value);
      tilstand.behov = x && x > 0 ? x : null;
      tegnBehov(scenarieTegning);
    }, 300);
  });
});
