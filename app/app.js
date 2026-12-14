"use strict";

/* ---------- configuration ---------- */
const FINAL = "../results/final/";
const E0 = "../e0/";
const DEFAULT_RPC = "https://ethereum-sepolia-rpc.publicnode.com";
const SEPOLIA_CHAIN_ID = "0xaa36a7";
const ETHERSCAN = "https://sepolia.etherscan.io";
const CONTRACTS = [
  { key: "main", label: "ResultRegistry, main results", addr: "0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD" },
  { key: "t6", label: "ResultRegistry, end-to-end re-run (T6)", addr: "0xCb501EedA57F8f88d5036E0219995BD9535CBa77" },
  { key: "local", label: "Local registry (Anvil), address below", addr: "", local: true },
];
const LOCAL_RPC = "http://127.0.0.1:8545";
/* first four bytes of keccak256 of the function signature (checked against the Vyper ABI) */
const SEL = { verify: "0x75e36616", getRecord: "0xa58972bc", count: "0x06661abd", owner: "0x8da5cb5b", register: "0x58fd6aec" };
const EXPECTED_2024 = new Set(["slither 0.9.3", "mythril 0.23.15", "smartcheck 2.0"]);
const TOOL_NAME = { slither: "Slither", mythril: "Mythril", smartcheck: "SmartCheck", aderyn: "Aderyn" };
const TOOL_ORDER = ["slither", "mythril", "smartcheck", "aderyn"];
const METRICS = [
  { key: "recall", label: "Recall", color: "var(--m-recall)" },
  { key: "precision", label: "Precision", color: "var(--m-precision)" },
  { key: "f1", label: "F1", color: "var(--m-f1)" },
];
const METRIC_NAME = Object.fromEntries(METRICS.map((m) => [m.key, m.label]));

/* ---------- icons (Lucide, ISC licence, inlined) ---------- */
const ICONS = {
  layout: '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
  compare: '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><path d="M11 18H8a2 2 0 0 1-2-2V9"/>',
  activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
  database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
  lock: '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
  layers: '<path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
  down: '<polyline points="22 17 13.5 8.5 8.5 13.5 2 7"/><polyline points="16 17 22 17 22 11"/>',
  up: '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
  minus: '<path d="M5 12h14"/>',
  filecheck: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="m9 15 2 2 4-4"/>',
  swap: '<path d="M8 3 4 7l4 4"/><path d="M4 7h16"/><path d="m16 21 4-4-4-4"/><path d="M20 17H4"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
  clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
};
const icon = (n) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n] || ""}</svg>`;

/* ---------- helpers ---------- */
const $ = (sel, el = document) => el.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const nfCache = {};
function num(x, d = 2, sign = false) {
  if (x === "" || x == null || Number.isNaN(Number(x))) return "—";
  const key = d + (sign ? "s" : "");
  nfCache[key] ||= new Intl.NumberFormat("en-US", { minimumFractionDigits: d, maximumFractionDigits: d, signDisplay: sign ? "exceptZero" : "auto" });
  return nfCache[key].format(Number(x)).replace("-", "−");
}
const pct = (x, d = 1) => (x === "" || x == null ? "—" : `${num(Number(x) * 100, d)}%`);
const int = (x) => (x === "" || x == null ? "—" : new Intl.NumberFormat("en-US").format(Number(x)));
const short = (h, a = 10, b = 6) => (h && h.length > a + b + 1 ? h.slice(0, a) + "…" + h.slice(-b) : h || "—");
const toolLabel = (t) => TOOL_NAME[t] || t;
const toolVar = (t) => `var(--c-${t})`;
const year = (t, v) => (EXPECTED_2024.has(`${t} ${v}`) ? "2024" : "2026");
const verCmp = (a, b) => (year(a.tool, a.version) === year(b.tool, b.version) ? 0 : year(a.tool, a.version) === "2024" ? -1 : 1);
const byTool = (a, b) => TOOL_ORDER.indexOf(a.tool) - TOOL_ORDER.indexOf(b.tool) || verCmp(a, b);
const vtag = (t, v) => `<span class="vtag ${year(t, v) === "2024" ? "v24" : "v26"}">${year(t, v)}</span>`;
const tv = (t, v) => `<span class="tool"><i class="dot" style="--dot:${toolVar(t)}"></i>${esc(toolLabel(t))}</span> <span class="ver">${esc(v)}</span>${vtag(t, v)}`;
const tip = (s) => `data-tip="${esc(s)}" tabindex="0"`;

function parseCSV(text) {
  const rows = []; let row = [], f = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c;
    } else if (c === '"') q = true;
    else if (c === ",") { row.push(f); f = ""; }
    else if (c === "\n") { row.push(f); rows.push(row); row = []; f = ""; }
    else if (c !== "\r") f += c;
  }
  if (f !== "" || row.length) { row.push(f); rows.push(row); }
  const head = rows.shift() || [];
  return rows.filter((r) => r.length > 1 || r[0] !== "").map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])));
}
const cache = new Map();
function load(url, kind = "csv") {
  if (!cache.has(url)) {
    cache.set(url, fetch(url).then((r) => {
      if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
      return kind === "json" ? r.json() : r.text().then(parseCSV);
    }));
    cache.get(url).catch(() => cache.delete(url));
  }
  return cache.get(url);
}
let onShown = null; /* set by the performance section: called with the tool versions the Overview filter lets through */
const settle = (p) => p.then((v) => ({ v }), (e) => ({ e }));

/* ---------- building blocks ---------- */
function table({ caption, cols, rows, empty = "No rows." }) {
  if (!rows.length) return `<p class="state">${esc(empty)}</p>`;
  const head = cols.map((c) => `<th scope="col"${c.num ? ' class="num"' : ""}>${c.h}</th>`).join("");
  const body = rows.map((r) => `<tr${r._cls ? ` class="${r._cls}"` : ""}>${cols.map((c) => {
    const cls = [c.num ? "num" : "", c.wrap ? "wrap" : "", c.cls ? c.cls(r) : ""].filter(Boolean).join(" ");
    return `<td${cls ? ` class="${cls}"` : ""}>${c.f(r)}</td>`;
  }).join("")}</tr>`).join("");
  return `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}
const sectionError = (e) => `<p class="state error">Could not read the data. ${esc(e.message || e)}</p>`;
const panel = ({ id, title, sub, right, body, cls = "s12", flush = false, fold = false }) => fold ? `
  <details class="panel fold ${cls}">
    <summary><h2${id ? ` id="${id}"` : ""}>${title}</h2></summary>
    ${right ? `<div class="fold-tools">${right}</div>` : ""}
    <div class="${flush ? "fold-flush" : "fold-body"}">${body}</div>
  </details>` : `
  <section class="panel ${cls}${flush ? " flush" : ""}"${id ? ` aria-labelledby="${id}"` : ""}>
    <div class="panel-head"><div><h2${id ? ` id="${id}"` : ""}>${title}</h2></div>${right || ""}</div>
    ${body}
  </section>`;
const pair = (r) => `<span class="tool"><i class="dot" style="--dot:${toolVar(r.tool)}"></i>${esc(toolLabel(r.tool))}</span> <span class="ver">${esc(r.v_old)} → ${esc(r.v_new)}</span>`;

/* A change is "observed" unless the CI excludes 0 (significant === "yes"). Never colour an observed change as a finding. */
function deltaChip(d, { label = "" } = {}) {
  const d0 = Number(d.delta);
  const sig = d.significant !== "no";
  const cls = sig ? (d0 < 0 ? "sig-neg" : "sig-pos") : "obs";
  const ic = d0 === 0 ? "minus" : d0 < 0 ? "down" : "up";
  const t = `${label ? label + ": " : ""}change ${num(d.delta, 3, true)}, CI [${num(d.ci_lo, 3, true)}; ${num(d.ci_hi, 3, true)}]\n${sig ? "The interval excludes 0: significant." : "The interval touches 0: observed only, direction not established."}`;
  return `<span class="delta ${cls}" ${tip(t)}>${icon(ic)}${num(d.delta, 3, true)}<span style="font-weight:500">${sig ? "significant" : "observed"}</span></span>`;
}

/* confidence-interval plot, HTML so it stays crisp at any size */
function ciPlot({ est, lo, hi, min = 0, max = 1, zero = false, color, label, tipText }) {
  if (est === "" || est == null) return `<span class="note" style="margin:0">—</span>`;
  const p = (v) => ((Math.min(Math.max(Number(v), min), max) - min) / (max - min)) * 100;
  const wh = lo !== "" && hi !== "" ? `<span class="whisker" style="left:${p(lo)}%;width:${Math.max(0, p(hi) - p(lo))}%"></span>` : "";
  return `<span class="ci ci-cell" role="img" aria-label="${esc(label)}" ${tip(tipText || label)} style="--c:${color || "var(--primary)"}">${zero ? `<span class="zero" style="left:${p(0)}%"></span>` : ""}${wh}<span class="est" style="left:${p(est)}%"></span></span>`;
}
function ciAxis(ticks, min, max) {
  return `<span class="ci-axis" aria-hidden="true">${ticks.map((t) => `<span style="left:${((t - min) / (max - min)) * 100}%">${num(t, t % 1 ? (Math.abs(t) < 0.5 ? 1 : 1) : 0)}</span>`).join("")}</span>`;
}
const linearTicks = (steps, fmt) => steps.map((s) => ({ p: s * 100, l: fmt(s) }));

/* ---------- charts ---------- */
function groupedBars(rows) {
  if (!rows.length) return `<p class="state">No tool version matches the filter.</p>`;
  const legend = `<div class="legend" aria-hidden="true">${METRICS.map((m) => `<span><i style="--c:${m.color}"></i>${m.label}</span>`).join("")}</div>`;
  const body = rows.map((r) => {
    const bars = METRICS.map((m) => {
      const v = r[m.key];
      const ciText = r[m.key + "_lo"] !== "" ? `\n95% CI ${num(r[m.key + "_lo"])} to ${num(r[m.key + "_hi"])}` : "";
      const t = `${toolLabel(r.tool)} ${r.version} (${year(r.tool, r.version)})\n${m.label} ${num(v)}${ciText}\nTP ${r.TP}, FP ${r.FP}, FN ${r.FN}`;
      return `<div class="bar" style="--w:${v === "" ? 0 : Number(v) * 100};--c:${m.color}" ${tip(t)} aria-label="${esc(`${toolLabel(r.tool)} ${r.version}, ${m.label} ${num(v)}`)}"><span class="val">${num(v)}</span></div>`;
    }).join("");
    return `<div class="chart-row"><div class="chart-label">${tv(r.tool, r.version)}</div><div class="track"><div class="gb-bars">${bars}</div></div></div>`;
  }).join("");
  const axis = `<div class="axis"><span></span><div class="scale" aria-hidden="true">${linearTicks([0, 0.25, 0.5, 0.75, 1], (s) => num(s, s % 1 ? 2 : 0)).map((t) => `<span style="left:${t.p}%">${esc(t.l)}</span>`).join("")}</div></div>`;
  return `<div class="chart">${legend}${body}${axis}</div>`;
}

function dumbbell(metrics, delta, { keys = METRICS.map((m) => m.key), sigOnly = false } = {}) {
  const groups = [];
  const seen = new Set();
  for (const d of delta) {
    const k = `${d.tool}|${d.v_old}|${d.v_new}`;
    if (!seen.has(k)) { seen.add(k); groups.push(d); }
  }
  groups.sort((a, b) => TOOL_ORDER.indexOf(a.tool) - TOOL_ORDER.indexOf(b.tool));
  const find = (t, v) => metrics.find((m) => m.tool === t && m.version === v);
  const legend = `<div class="legend" aria-hidden="true"><span><i class="hollow"></i>2024 version</span><span><i class="solid"></i>2026 version</span></div>`;
  const rows = groups.map((g) => {
    const o = find(g.tool, g.v_old), n = find(g.tool, g.v_new);
    if (!o || !n) return "";
    const head = `<div class="chart-group"><span class="tool"><i class="dot" style="--dot:${toolVar(g.tool)}"></i>${esc(toolLabel(g.tool))}</span> ${esc(g.v_old)} → ${esc(g.v_new)}</div>`;
    const lines = METRICS.filter((m) => keys.includes(m.key)).map((m) => {
      const a = Number(o[m.key]) * 100, b = Number(n[m.key]) * 100;
      const row = delta.find((d) => d.tool === g.tool && d.v_old === g.v_old && d.metric === m.key);
      if (sigOnly && !(row && row.significant !== "no")) return "";
      const left = Math.min(a, b), width = Math.abs(a - b);
      const tOld = `${toolLabel(g.tool)} ${g.v_old} (2024)\n${m.label} ${num(o[m.key])}`;
      const tNew = `${toolLabel(g.tool)} ${g.v_new} (2026)\n${m.label} ${num(n[m.key])}` + (row ? `\nChange ${num(row.delta, 3, true)}, CI [${num(row.ci_lo, 3, true)}; ${num(row.ci_hi, 3, true)}]\n${row.significant === "no" ? "Not significant" : "Significant"}` : "");
      return `<div class="chart-row"><div class="chart-label">${m.label}</div>
        <div class="track"><div class="dumb" style="--c:${toolVar(g.tool)}">
          <span class="line" style="left:${left}%;width:${width}%"></span>
          <span class="pt old" style="left:${a}%" ${tip(tOld)} aria-label="${esc(tOld.replace("\n", ", "))}"></span>
          <span class="pt" style="left:${b}%" ${tip(tNew)} aria-label="${esc(tNew.replace(/\n/g, ", "))}"></span>
          <span class="dumb-vals">${num(o[m.key])} → ${num(n[m.key])}${row ? ` <span style="color:var(--muted);font-weight:500">(${num(row.delta, 3, true)}${row.significant === "no" ? ", obs." : ""})</span>` : ""}</span>
        </div></div></div>`;
    }).join("");
    return lines ? head + lines : "";
  }).join("");
  if (!rows) return `<p class="state">${sigOnly ? "No change has a 95% CI that excludes 0." : "Nothing to show."}</p>`;
  const axis = `<div class="axis"><span></span><div class="scale" aria-hidden="true">${linearTicks([0, 0.25, 0.5, 0.75, 1], (s) => num(s, s % 1 ? 2 : 0)).map((t) => `<span style="left:${t.p}%">${esc(t.l)}</span>`).join("")}</div></div>`;
  return `<div class="chart dumbbell">${legend}${rows}${axis}</div>`;
}

function coverageChart(rows) {
  const body = rows.map((r) => {
    const w = Number(r.coverage) * 100;
    const t = `${toolLabel(r.tool)} ${r.version}\n${r.supported} of 45 types (${pct(r.coverage)})${r.own ? "" : "\nNot measured in this project"}`;
    const color = TOOL_ORDER.includes(r.tool) ? toolVar(r.tool) : "var(--line-strong)";
    return `<div class="chart-row cov-row${r.own ? "" : " dim"}"><div class="chart-label">${r.own ? tv(r.tool, r.version) : `${esc(toolLabel(r.tool))} ${esc(r.version)}`}</div>
      <div class="track"><div class="cov-bar" style="--w:${w};--c:${color}" ${tip(t)} aria-label="${esc(t.replace(/\n/g, ", "))}"><span class="val">${int(r.supported)} · ${pct(r.coverage, 0)}</span></div></div></div>`;
  }).join("");
  const axis = `<div class="axis"><span></span><div class="scale" aria-hidden="true">${linearTicks([0, 0.25, 0.5, 0.75, 1], (s) => `${s * 100}%`).map((t) => `<span style="left:${t.p}%">${esc(t.l)}</span>`).join("")}</div></div>`;
  return `<div class="chart cov">${body}${axis}</div>`;
}

/* ---------- views ---------- */
async function viewOverview() {
  const [metrics, delta, cov, eff, manifest, x3, x3f, x4] = await Promise.all([
    settle(load(FINAL + "reentrancy_metrics.csv")), settle(load(FINAL + "reentrancy_delta.csv")),
    settle(load(FINAL + "coverage.csv")), settle(load(FINAL + "efficiency.csv")), settle(load(FINAL + "manifest.json", "json")),
    settle(load(E0 + "x3_flip_summary.csv")), settle(load(E0 + "x3_flip.csv")), settle(load(E0 + "x4_slither_summary.csv")),
  ]);
  if (metrics.e && cov.e) throw metrics.e;
  const mrows = metrics.v ? [...metrics.v].sort(byTool) : [];
  const units = mrows[0] ? Number(mrows[0].TP) + Number(mrows[0].FN) : "—";
  const x3run1 = (key) => x3.v && x3.v.find((s) => s.tool === key && s.run === "1");
  const dRecall = (key) => delta.v && delta.v.find((r) => r.tool === key && r.metric === "recall");

  /* KPI cards: three of four columns each */
  const kpis = [];
  for (const key of ["slither", "mythril"]) {
    const d = dRecall(key);
    const m = d && mrows.find((r) => r.tool === key && r.version === d.v_new);
    const old = d && mrows.find((r) => r.tool === key && r.version === d.v_old);
    const lx = x3run1(key);
    const lostFoot = lx ? `<div class="kpi-foot" style="margin-top:8px"><span class="delta ${Number(lx.lost) ? "obs" : "flat"}" ${tip(`Exact McNemar p ${num(lx.mcnemar_p, 3)}, Holm p ${num(lx.holm_p, 3)}\n${String(lx.may_conclude_direction).startsWith("no") ? "Direction not established." : "Direction established."}`)}>${int(lx.lost)} of ${int(lx.n_units)} functions lost</span><span>${int(lx.gained)} gained · p ${num(lx.mcnemar_p, 2)}</span></div>` : "";
    if (d && m) {
      kpis.push(`<article class="kpi lead ${key} s4"><div class="kpi-top"><span class="kpi-icon">${icon("target")}</span>
        <div class="kpi-label">${esc(toolLabel(key))} ${esc(d.v_new)}<small>Recall, Reentrancy</small></div></div>
        <div class="kpi-value">${num(m.recall)}</div>
        <div class="kpi-foot">${deltaChip(d)}<span>vs ${esc(d.v_old)} (${num(old && old.recall)})</span></div>
        <div class="kpi-foot" style="margin-top:8px">CI [${num(d.ci_lo, 3, true)}; ${num(d.ci_hi, 3, true)}]${d.significant === "no" ? " touches 0" : ""}</div>${lostFoot}</article>`);
    }
  }
  if (manifest.v) {
    kpis.push(`<article class="kpi files s4"><div class="kpi-top"><span class="kpi-icon">${icon("filecheck")}</span>
      <div class="kpi-label">Result files<small>SHA-256 in manifest</small></div></div>
      <div class="kpi-value">${int(manifest.v.length)}<span class="unit">files</span></div>
      <div class="kpi-foot"><a href="#/verify">Verify on Sepolia →</a></div></article>`);
  }

  const barsPanel = metrics.e ? panel({ id: "h-bars", title: "Recall, precision and F1", body: sectionError(metrics.e), cls: "s12" })
    : panel({ id: "h-bars", title: "Recall, precision and F1", sub: "Reentrancy, function level, run 1", cls: "s12", body: `<div id="re-bars">${groupedBars(mrows)}</div>` });

  const tablePanel = metrics.e ? "" : panel({
    id: "h-tab", title: "Detailed results", flush: true, fold: true,
    right: `<div class="seg" role="radiogroup" aria-label="Metric shown in the interval plot">${METRICS.map((m, i) => `<input type="radio" name="m" id="m-${m.key}" value="${m.key}"${i === 0 ? " checked" : ""}><label for="m-${m.key}">${m.label}</label>`).join("")}</div>`,
    body: `<div id="re-table"></div>`,
  });

  let covPanel = "";
  if (!cov.e) {
    const measured = new Set(eff.v ? eff.v.map((e) => `${e.tool} ${e.version}`) : []);
    const rows = cov.v.map((r) => ({ ...r, own: measured.has(`${r.tool} ${r.version}`) }))
      .sort((a, b) => Number(b.own) - Number(a.own) || Number(b.supported) - Number(a.supported));
    covPanel = panel({ id: "h-cov", title: "Vulnerability-type coverage", fold: true, sub: "Types, out of 45 in the source paper's taxonomy, with at least one detector", body: coverageChart(rows) });
  }

  const toolsPresent = TOOL_ORDER.filter((t) => mrows.some((r) => r.tool === t));
  const filterBar = metrics.e ? "" : `<div class="filterbar" role="group" aria-label="Filter tool versions">
    <div class="field"><span id="ft-l">Tools</span><div class="seg" role="group" aria-labelledby="ft-l">${toolsPresent.map((t) => `<input type="checkbox" name="ft" id="ft-${t}" value="${t}" checked><label for="ft-${t}"><i class="dot" style="--dot:${toolVar(t)}"></i>${esc(toolLabel(t))}</label>`).join("")}</div></div>
    <div class="field"><span id="fy-l">Version</span><div class="seg" role="radiogroup" aria-labelledby="fy-l">${[["all", "All"], ["2024", "2024"], ["2026", "2026"]].map(([v, l], i) => `<input type="radio" name="fy" id="fy-${v}" value="${v}"${i === 0 ? " checked" : ""}><label for="fy-${v}">${l}</label>`).join("")}</div></div>
    <div class="field"><label for="f-sort">Sort by</label><select id="f-sort"><option value="default">Tool</option>${METRICS.map((m) => `<option value="${m.key}">${m.label}, high to low</option>`).join("")}</select></div>
    <button type="button" id="f-reset" class="small">Reset</button>
    <span class="filter-count" id="f-count" aria-live="polite"></span>
  </div>`;

  return {
    title: "Overview",
    sub: "Do newer SAST tool versions find more Reentrancy than the versions in Li et al. (FSE 2024)? All figures are read from results/final and e0.",
    meta: [
      { i: "database", t: "SmartBugs-Curated @ 230e649" },
      { i: "target", t: `${units} labelled Reentrancy units` },
      { i: "layers", t: `${mrows.length || "—"} tool versions` },
      { i: "shield", t: manifest.v ? `${manifest.v.length} hashed result files` : "hashes unavailable" },
    ],
    html: `
      <div class="grid kpis">${kpis.join("")}</div>
      ${filterBar}
      <div class="grid" style="margin-top:24px">${barsPanel}</div>
      ${tablePanel}
      ${covPanel}`,
    after() {
      if (!metrics.v) return;
      const box = $("#re-table");
      const f = { tools: new Set(TOOL_ORDER), year: "all", sort: "default", metric: "recall" };
      const val = (r, k) => (r[k] === "" ? -1 : Number(r[k]));
      const shown = () => {
        const rows = mrows.filter((r) => f.tools.has(r.tool) && (f.year === "all" || year(r.tool, r.version) === f.year));
        return f.sort === "default" ? rows : [...rows].sort((a, b) => val(b, f.sort) - val(a, f.sort));
      };
      const draw = () => {
        const m = f.metric;
        const label = METRIC_NAME[m];
        const rows = shown();
        const best = {};
        for (const k of ["recall", "precision", "f1"]) best[k] = Math.max(...rows.map((r) => val(r, k)));
        $("#re-bars").innerHTML = groupedBars(rows);
        $("#f-count").textContent = `${rows.length} of ${mrows.length} tool versions shown`;
        if (onShown) onShown(rows);
        const cell = (k) => (r) => (r[k] !== "" && Number(r[k]) === best[k] && best[k] > 0 ? "best" : "");
        box.innerHTML = table({
          caption: "TP: correct detections; FP: wrong detections; FN: missed. Highlighted values are the best in their column. Precision is undefined when a tool reports nothing.",
          cols: [
            { h: "Tool", f: (r) => tv(r.tool, r.version) },
            { h: "TP", num: true, f: (r) => int(r.TP) },
            { h: "FP", num: true, f: (r) => int(r.FP) },
            { h: "FN", num: true, f: (r) => int(r.FN) },
            { h: "Recall", num: true, f: (r) => num(r.recall), cls: cell("recall") },
            { h: "Precision", num: true, f: (r) => num(r.precision), cls: cell("precision") },
            { h: "F1", num: true, f: (r) => num(r.f1), cls: cell("f1") },
            { h: `<span style="display:block">${label}, 95% CI</span>${ciAxis([0, 0.5, 1], 0, 1)}`, f: (r) => ciPlot({ est: r[m], lo: r[m + "_lo"], hi: r[m + "_hi"], color: toolVar(r.tool), label: `${toolLabel(r.tool)} ${r.version}, ${label} ${num(r[m])}, interval ${num(r[m + "_lo"])} to ${num(r[m + "_hi"])}`, tipText: `${toolLabel(r.tool)} ${r.version}\n${label} ${num(r[m])}\n95% CI ${num(r[m + "_lo"])} to ${num(r[m + "_hi"])}` }) },
          ],
          rows,
          empty: "No tool version matches the filter.",
        });
      };
      draw();
      document.querySelectorAll('input[name="m"]').forEach((el) => el.addEventListener("change", () => { f.metric = el.value; draw(); }));
      document.querySelectorAll('input[name="ft"]').forEach((el) => el.addEventListener("change", () => { if (el.checked) f.tools.add(el.value); else f.tools.delete(el.value); draw(); }));
      document.querySelectorAll('input[name="fy"]').forEach((el) => el.addEventListener("change", () => { f.year = el.value; draw(); }));
      $("#f-sort").addEventListener("change", (ev) => { f.sort = ev.target.value; draw(); });
      $("#f-reset").addEventListener("click", () => {
        f.tools = new Set(TOOL_ORDER); f.year = "all"; f.sort = "default";
        document.querySelectorAll('input[name="ft"]').forEach((el) => (el.checked = true));
        $("#fy-all").checked = true; $("#f-sort").value = "default";
        draw();
      });
    },
  };
}

async function viewChanges() {
  const [metrics, cd, rd, x3, x3f, x4] = await Promise.all([
    settle(load(FINAL + "reentrancy_metrics.csv")), settle(load(FINAL + "coverage_delta.csv")), settle(load(FINAL + "reentrancy_delta.csv")),
    settle(load(E0 + "x3_flip_summary.csv")), settle(load(E0 + "x3_flip.csv")), settle(load(E0 + "x4_slither_summary.csv")),
  ]);

  const dumbPanel = metrics.v && rd.v ? panel({
    id: "c0", title: "2024 vs 2026 versions", sub: "Reentrancy, function level, run 1. Hover a dot for the value and its confidence interval.",
    body: `<div id="ch-dumb">${dumbbell(metrics.v, rd.v)}</div>`,
  }) : panel({ id: "c0", title: "2024 vs 2026 versions", body: sectionError(metrics.e || rd.e || "missing data") });

  const deltaTable = (rows) => table({
      caption: "2026 minus 2024. Intervals from a paired bootstrap over files; the black line marks 0.",
      cols: [
        { h: "Version pair", f: pair },
        { h: "Metric", f: (r) => METRIC_NAME[r.metric] || esc(r.metric) },
        { h: "Change", num: true, f: (r) => num(r.delta, 3, true), cls: (r) => (r.significant === "no" ? "" : Number(r.delta) < 0 ? "worst" : "best") },
        { h: "95% CI", num: true, f: (r) => `[${num(r.ci_lo, 3, true)}; ${num(r.ci_hi, 3, true)}]` },
        { h: `<span style="display:block">CI plot</span>${ciAxis([-0.3, 0, 0.3], -0.3, 0.3)}`, f: (r) => ciPlot({ est: r.delta, lo: r.ci_lo, hi: r.ci_hi, min: -0.3, max: 0.3, zero: true, color: toolVar(r.tool), label: `${r.tool} ${r.metric}: ${num(r.delta, 3, true)}, interval ${num(r.ci_lo, 3, true)} to ${num(r.ci_hi, 3, true)}` }) },
        { h: "Conclusion", f: (r) => (r.significant === "no" ? `<span class="pill-text obs">Inconclusive</span>` : `<span class="pill-text sig">Significant</span>`) },
      ],
      rows,
      empty: "No change matches the filter.",
  });
  const deltaPanel = rd.e ? panel({ id: "c1", title: "Change on Reentrancy", body: sectionError(rd.e) }) : panel({
    id: "c1", title: "Change on Reentrancy", flush: true, fold: true,
    body: `<div id="ch-delta">${deltaTable(rd.v || [])}</div>`,
  });

  const chFilter = metrics.v && rd.v ? `<div class="filterbar" role="group" aria-label="Filter changes">
    <div class="field"><span id="cm-l">Metric</span><div class="seg" role="radiogroup" aria-labelledby="cm-l">${[["all", "All"], ...METRICS.map((m) => [m.key, m.label])].map(([v, l], i) => `<input type="radio" name="cm" id="cm-${v}" value="${v}"${i === 0 ? " checked" : ""}><label for="cm-${v}">${l}</label>`).join("")}</div></div>
    <div class="field"><span id="cs-l">Changes</span><div class="seg" role="group" aria-labelledby="cs-l"><input type="checkbox" id="cs-sig"><label for="cs-sig">Significant only</label></div></div>
    <button type="button" id="cf-reset" class="small">Reset</button>
    <span class="filter-count" id="cf-count" aria-live="polite"></span>
  </div>` : "";

  let flipPanel;
  if (x3.e) flipPanel = panel({ id: "c2", title: "Which functions flip (RQ-A)", body: sectionError(x3.e) });
  else {
    let body = table({
      caption: "Run 1, 31 labelled functions. Exact McNemar test, Holm correction over the two registered pairs.",
      cols: [
        { h: "Version pair", f: pair },
        { h: "Kept detected", num: true, f: (r) => int(r.kept_detected) },
        { h: "Kept missed", num: true, f: (r) => int(r.kept_missed) },
        { h: "Lost", num: true, f: (r) => int(r.lost), cls: (r) => (Number(r.lost) ? "worst" : "") },
        { h: "Gained", num: true, f: (r) => int(r.gained), cls: (r) => (Number(r.gained) ? "best" : "") },
        { h: "p", num: true, f: (r) => num(r.mcnemar_p, 3) },
        { h: "p (Holm)", num: true, f: (r) => num(r.holm_p, 3) },
        { h: "Direction", f: (r) => (String(r.may_conclude_direction).startsWith("no") ? `<span class="pill-text obs">Not established</span>` : `<span class="pill-text sig">Established</span>`) },
      ],
      rows: x3.v.filter((r) => r.run === "1"),
    });
    if (x3f.v) {
      const changed = x3f.v.filter((r) => r.run === "1" && !String(r.flip).startsWith("kept"));
      body += `<div class="panel-head" style="padding:20px 24px 0;margin-bottom:12px"><h2>Functions that changed outcome</h2></div>` + table({
        caption: "Functions whose result differs between the two versions (run 1).",
        cols: [
          { h: "Tool", f: (r) => `<span class="tool"><i class="dot" style="--dot:${toolVar(r.tool)}"></i>${esc(toolLabel(r.tool))}</span>` },
          { h: "File", f: (r) => `<span class="hash">${esc(r.file.replace(/^.*\//, "").replace(/^(0x[0-9a-f]{6})[0-9a-f]+/i, "$1…"))}</span>` },
          { h: "Function", f: (r) => `<code>${esc(r.contract)}.${esc(r.function || "fallback")}</code>` },
          { h: "Scan status", f: (r) => `${esc(r.status_old)} → ${esc(r.status_new)}` },
          { h: "Outcome", f: (r) => ({ lost: `<span class="pill-text" style="color:var(--neg)">Detection lost</span>`, gained: `<span class="pill-text sig">Detection gained</span>` }[r.flip] || esc(r.flip)) },
        ],
        rows: changed,
        empty: "No function changed outcome.",
      });
    }
    flipPanel = panel({ id: "c2", title: "Which functions flip (RQ-A)", flush: true, fold: true, body });
  }

  const x4Panel = x4.e ? panel({ id: "c3", title: "Old syntax or detection power (RQ-B)", body: sectionError(x4.e), cls: "s7" }) : panel({
    id: "c3", title: "Old syntax or detection power (RQ-B)", flush: true, fold: true, cls: "s7",
    body: table({
      caption: "Slither on the 31 units written for Solidity 0.4 (sol04) and the rewritten Solidity 0.8 twins (sol08).",
      cols: [
        { h: "Version", f: (r) => esc(r.version) },
        { h: "Item", f: (r) => esc(r.item) },
        { h: "Ran", num: true, f: (r) => (r.ran === "" ? "—" : `${esc(r.ran)}/${esc(r.units)}`) },
        { h: "Detected", num: true, f: (r) => esc(r.detected_overall || "—") },
        { h: "Detail", wrap: true, f: (r) => esc(r.value || "—") },
        { h: "p", num: true, f: (r) => num(r.p_value, 3) },
      ],
      rows: x4.v || [],
    }),
  });
  const covPanel = cd.e ? panel({ id: "c4", title: "Coverage change", body: sectionError(cd.e), cls: "s5" }) : panel({
    id: "c4", title: "Coverage change", flush: true, fold: true, cls: "s5",
    body: table({
      caption: "Change in the number of vulnerability types with a detector.",
      cols: [
        { h: "Version pair", f: pair },
        { h: "Change", num: true, f: (r) => num(r.delta, 0, true) },
        { h: "Gained", f: (r) => esc(r.gained || "—") },
        { h: "Lost", f: (r) => esc(r.lost || "—") },
      ],
      rows: cd.v || [],
    }),
  });

  return {
    title: "2024 → 2026",
    sub: "Only Slither and Mythril have both versions. SmartCheck has no newer release; Aderyn has no 2024 release.",
    meta: [
      { i: "compare", t: "Slither 0.9.3 → 0.11.6, Mythril 0.23.15 → 0.24.8" },
      { i: "target", t: "31 labelled Reentrancy units" },
      { i: "info", t: "Paired bootstrap CIs, exact McNemar, Holm" },
    ],
    html: `${chFilter}${dumbPanel}${deltaPanel}${flipPanel}<div class="grid">${x4Panel}${covPanel}</div>`,
    after() {
      if (!metrics.v || !rd.v) return;
      const f = { m: "all", sig: false };
      const draw = () => {
        const keys = f.m === "all" ? METRICS.map((m) => m.key) : [f.m];
        const rows = rd.v.filter((r) => keys.includes(r.metric) && (!f.sig || r.significant !== "no"));
        $("#ch-dumb").innerHTML = dumbbell(metrics.v, rd.v, { keys, sigOnly: f.sig });
        $("#ch-delta").innerHTML = deltaTable(rows);
        $("#cf-count").textContent = `${rows.length} of ${rd.v.length} changes shown`;
      };
      document.querySelectorAll('input[name="cm"]').forEach((el) => el.addEventListener("change", () => { f.m = el.value; draw(); }));
      $("#cs-sig").addEventListener("change", (ev) => { f.sig = ev.target.checked; draw(); });
      $("#cf-reset").addEventListener("click", () => { f.m = "all"; f.sig = false; $("#cm-all").checked = true; $("#cs-sig").checked = false; draw(); });
      draw();
    },
  };
}

async function viewPerformance() {
  const [eff, stab] = await Promise.all([settle(load(FINAL + "efficiency.csv")), settle(load(FINAL + "stability.csv"))]);
  if (eff.e && stab.e) throw eff.e;
  const rows = eff.v ? [...eff.v].sort(byTool) : [];

  /* success rate: dot and 95% Wilson interval on a zoomed 80-100% axis */
  const SMIN = 0.8;
  const sp = (v) => ((Math.min(Math.max(Number(v), SMIN), 1) - SMIN) / (1 - SMIN)) * 100;
  const noMatch = `<p class="state">No tool version matches the filter.</p>`;
  const succChart = (rows) => rows.length ? `<div class="chart dumbbell narrow">
      ${rows.map((r) => {
        const t = `${toolLabel(r.tool)} ${r.version}\nSuccess ${pct(r.success_rate)}\n95% Wilson interval ${pct(r.success_lo)} to ${pct(r.success_hi)}`;
        return `<div class="chart-row"><div class="chart-label">${tv(r.tool, r.version)}</div><div class="track"><div class="dumb" style="--c:${toolVar(r.tool)}">
          <span class="line" style="left:${sp(r.success_lo)}%;width:${sp(r.success_hi) - sp(r.success_lo)}%"></span>
          <span class="pt" style="left:${sp(r.success_rate)}%" ${tip(t)} aria-label="${esc(t.replace(/\n/g, ", "))}"></span>
          <span class="dumb-vals">${pct(r.success_rate)}</span></div></div></div>`;
      }).join("")}
      <div class="axis"><span></span><div class="scale" aria-hidden="true">${[0.8, 0.85, 0.9, 0.95, 1].map((v) => `<span style="left:${sp(v)}%">${pct(v, 0)}</span>`).join("")}</div></div></div>` : noMatch;

  /* mean time: log axis because the tools differ by two orders of magnitude */
  const lp = (t) => (Math.log10(Math.max(Number(t), 1)) / 3) * 100;
  const timeChart = (rows) => rows.length ? `<div class="chart narrow">
      ${rows.map((r) => {
        const t = `${toolLabel(r.tool)} ${r.version}\nMean time, successful tasks: ${num(r.avg_time_s, 1)} s\nAll tasks, all runs: ${num(r.avg_time_all_runs_s, 1)} s`;
        return `<div class="chart-row"><div class="chart-label">${tv(r.tool, r.version)}</div><div class="track" style="background-size:33.333% 100%"><div class="gb-bars"><div class="bar" style="--w:${lp(r.avg_time_s)};--c:${toolVar(r.tool)}" ${tip(t)} aria-label="${esc(t.replace(/\n/g, ", "))}"><span class="val">${num(r.avg_time_s, 1)} s</span></div></div></div></div>`;
      }).join("")}
      <div class="axis"><span></span><div class="scale" aria-hidden="true">${[1, 10, 100, 1000].map((v) => `<span style="left:${lp(v)}%">${v} s</span>`).join("")}</div></div></div>` : noMatch;

  const effHtml = (rows) => eff.e ? sectionError(eff.e) : table({
    caption: "Success rate with Wilson interval. Mean time is over successful tasks of run 1; the last column covers every task of all three runs, failures included.",
    cols: [
      { h: "Tool", f: (r) => tv(r.tool, r.version) },
      { h: "Success", num: true, f: (r) => pct(r.success_rate) },
      { h: "95% interval", num: true, f: (r) => `${pct(r.success_lo)} – ${pct(r.success_hi)}` },
      { h: "Timeout", num: true, f: (r) => pct(r.timeout_rate), cls: (r) => (Number(r.timeout_rate) > 0 ? "worst" : "") },
      { h: "Compile fail", num: true, f: (r) => pct(r.compile_fail_rate) },
      { h: "Other fail", num: true, f: (r) => pct(r.other_fail_rate), cls: (r) => (Number(r.other_fail_rate) > 0 ? "worst" : "") },
      { h: "Mean time (s)", num: true, f: (r) => num(r.avg_time_s, 1) },
      { h: "Mean, all tasks (s)", num: true, f: (r) => num(r.avg_time_all_runs_s, 1) },
    ],
    rows,
    empty: "No tool version matches the filter.",
  });
  const stabHtml = (rows) => stab.e ? sectionError(stab.e) : table({
    caption: "Jaccard similarity of the detection set between run 1 and the other runs; 1.000 means identical sets.",
    cols: [
      { h: "Tool", f: (r) => tv(r.tool, r.version) },
      { h: "Run 1 vs 2", num: true, f: (r) => num(r.jaccard_r1_r2, 3), cls: (r) => (Number(r.jaccard_r1_r2) < 1 ? "worst" : "") },
      { h: "Run 1 vs 3", num: true, f: (r) => num(r.jaccard_r1_r3, 3), cls: (r) => (Number(r.jaccard_r1_r3) < 1 ? "worst" : "") },
    ],
    rows,
    empty: "No tool version matches the filter.",
  });
  const stabAll = stab.v ? [...stab.v].sort(byTool) : [];
  return {
    title: "Performance",
    sub: "Each version ran on 143 files, three runs on three machines, with a 3,600 s limit per task.",
    meta: [
      { i: "layers", t: `${rows.length || "—"} tool versions` },
      { i: "clock", t: "3,600 s task limit" },
      { i: "activity", t: "3 runs on 3 machines" },
    ],
    html: `
      <div class="grid">
        ${panel({ id: "p1", title: "Success rate", sub: "Dot: observed rate. Line: 95% Wilson interval. Axis starts at 80%.", cls: "s6", body: `<div id="p-succ">${succChart(rows)}</div>` })}
        ${panel({ id: "p2", title: "Mean task time", sub: "Successful tasks of run 1, logarithmic axis.", cls: "s6", body: `<div id="p-time">${timeChart(rows)}</div>` })}
      </div>
      ${panel({ id: "p3", title: "Exact values", flush: true, fold: true, body: `<div id="p-eff">${effHtml(rows)}</div>` })}
      ${panel({ id: "p4", title: "Stability across runs", flush: true, fold: true, body: `<div id="p-stab">${stabHtml(stabAll)}</div>` })}`,
    after() {
      if (!rows.length) return;
      /* follows the tool and version filter at the top of the page */
      const update = (keys) => {
        const has = (r) => !keys || keys.has(`${r.tool} ${r.version}`);
        const shown = rows.filter(has);
        $("#p-succ").innerHTML = succChart(shown);
        $("#p-time").innerHTML = timeChart(shown);
        $("#p-eff").innerHTML = effHtml(shown);
        $("#p-stab").innerHTML = stabHtml(stabAll.filter(has));
      };
      update(null);
      onShown = (shownRows) => update(new Set(shownRows.map((r) => `${r.tool} ${r.version}`)));
    },
  };
}

/* ---------- on-chain verification ---------- */
const state = { rpc: localStorage.getItem("rpc") || DEFAULT_RPC, contract: localStorage.getItem("contract") || "main" };
const hex32 = (h) => h.replace(/^0x/, "").toLowerCase().padStart(64, "0");
const isHash = (h) => /^0x[0-9a-fA-F]{64}$/.test(h);
const currentContract = () => {
  const c = CONTRACTS.find((x) => x.key === state.contract) || CONTRACTS[0];
  return c.local ? { ...c, addr: localStorage.getItem("localAddr") || "" } : c;
};
const isLocalRpc = (u) => { try { const h = new URL(u).hostname; return h === "localhost" || h === "127.0.0.1" || h === "[::1]"; } catch { return false; } };
const utf8 = (s) => new TextEncoder().encode(s);
const toHex = (u8) => [...u8].map((b) => b.toString(16).padStart(2, "0")).join("");
const word = (n) => BigInt(n).toString(16).padStart(64, "0");
const padTo32 = (hex) => hex + "0".repeat((64 - (hex.length % 64)) % 64);
/* ABI encoding of register(bytes32,string,string); a Vyper String[N] is an ABI string */
function encodeRegister(hash, label, uri) {
  const l = utf8(label), u = utf8(uri);
  const lenP = padTo32(toHex(l)).length / 2, off2 = 0x60 + 32 + lenP;
  return SEL.register + hex32(hash) + word(0x60) + word(off2) + word(l.length) + padTo32(toHex(l)) + word(u.length) + padTo32(toHex(u));
}

async function rpc(method, params) {
  const res = await fetch(state.rpc, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
  if (!res.ok) throw new Error(`RPC returned HTTP ${res.status}`);
  const j = await res.json();
  if (j.error) throw new Error(j.error.message || "RPC error");
  return j.result;
}
const ethCall = (data) => {
  const to = currentContract().addr;
  if (!/^0x[0-9a-fA-F]{40}$/.test(to)) throw new Error("Enter the local contract address first");
  return rpc("eth_call", [{ to, data }, "latest"]);
};

async function verifyHash(hash) {
  const ok = (await ethCall(SEL.verify + hex32(hash))).endsWith("1");
  if (!ok) return { registered: false };
  const raw = (await ethCall(SEL.getRecord + hex32(hash))).slice(2);
  const w = (i) => raw.slice(i * 64, i * 64 + 64);
  const base = parseInt(w(0), 16) / 32;
  const str = (offWord) => {
    const at = base + parseInt(raw.slice((base + offWord) * 64, (base + offWord) * 64 + 64), 16) / 32;
    const len = parseInt(w(at), 16);
    const bytes = raw.slice((at + 1) * 64, (at + 1) * 64 + len * 2).match(/../g) || [];
    return new TextDecoder().decode(Uint8Array.from(bytes.map((b) => parseInt(b, 16))));
  };
  return { registered: true, submitter: "0x" + w(base).slice(24), timestamp: parseInt(w(base + 1), 16), label: str(2), uri: str(3) };
}
async function sha256Bytes(bytes) {
  const buf = await crypto.subtle.digest("SHA-256", bytes);
  return "0x" + [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
async function sha256File(file) { return sha256Bytes(await file.arrayBuffer()); }
const when = (ts) => new Date(ts * 1000).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
function statusHtml(s) {
  if (!s) return `<span class="status">Not checked</span>`;
  if (s.run) return `<span class="status run">Checking</span>`;
  if (s.err) return `<span class="status bad" title="${esc(s.err)}">Connection error</span>`;
  if (s.registered) return `<span class="status ok">Registered, ${esc(when(s.timestamp))}</span>`;
  return `<span class="status bad">Not on chain</span>`;
}

async function viewVerify() {
  const [manifest, log] = await Promise.all([load(FINAL + "manifest.json", "json"), settle(load(FINAL + "registry_log.csv"))]);
  const logBy = new Map((log.v || []).map((r) => [r.sha256, r]));
  const results = new Map();
  const files = [];

  return {
    title: "On-chain verification",
    sub: "Check that each published result file is registered in the ResultRegistry contract on Sepolia, and register a new hash. Reading needs no keys; writing is signed by your wallet.",
    meta: [
      { i: "shield", t: "Sepolia testnet" },
      { i: "lock", t: "Dashboard never holds private keys" },
      { i: "filecheck", t: `${manifest.length} files in manifest.json` },
    ],
    html: `
      <div id="net-banner"></div>
      <section class="panel" aria-labelledby="v0">
        <div class="panel-head"><h2 id="v0">Connection</h2></div>
        <div class="toolbar">
          <div class="field"><label for="contract">Contract</label>
            <select id="contract">${CONTRACTS.map((c) => `<option value="${c.key}"${c.key === state.contract ? " selected" : ""}>${esc(c.label)}</option>`).join("")}</select></div>
          <div class="field"><label for="rpc">RPC endpoint</label><input id="rpc" type="url" value="${esc(state.rpc)}" spellcheck="false" autocomplete="off"></div>
          <div class="field" id="local-field"${state.contract === "local" ? "" : " hidden"}><label for="local-addr">Local contract address</label><input id="local-addr" type="text" value="${esc(localStorage.getItem("localAddr") || "")}" placeholder="0x…" spellcheck="false" autocomplete="off"></div>
        </div>
        <p class="addr" id="addr"></p>
      </section>

      <section class="panel flush" aria-labelledby="h-man">
        <div class="panel-head"><div><h2 id="h-man">Files in manifest.json</h2><p class="panel-sub" id="man-sum" aria-live="polite">Not checked yet.</p></div>
          <button id="verify-all" class="primary" type="button">Check all</button></div>
        <div id="man-table"></div>
      </section>

      <details class="panel fold">
        <summary><h2 id="h-tam">Tamper test</h2></summary>
        <div class="fold-body">
        <div class="filterbar tamper-bar">
          <div class="field"><label for="t-file">File</label><select id="t-file">${manifest.map((r) => `<option value="${esc(r.file)}">${esc(r.file)}</option>`).join("")}</select></div>
          <div class="field"><label for="t-pos">Byte position</label><input id="t-pos" type="number" min="0" value="0" inputmode="numeric"></div>
          <button type="button" id="t-flip" class="primary">Flip one bit</button>
          <button type="button" id="t-rand">Random byte</button>
          <button type="button" id="t-reset">Reset</button>
        </div>
        <div id="t-out" aria-live="polite"></div>
        </div>
      </details>

      <section class="panel" aria-labelledby="h-reg">
        <div class="panel-head"><div><h2 id="h-reg">Register a new hash</h2><p class="panel-sub">Only the contract owner can register. Sepolia is signed with a browser wallet (MetaMask); a local Anvil node signs with its own unlocked account.</p></div></div>
        <div class="toolbar reg-grid">
          <div class="field"><label for="reg-file">File</label><input id="reg-file" type="file"></div>
          <div class="field wide"><label for="reg-hash">SHA-256 (0x + 64 hex digits)</label><input id="reg-hash" type="text" class="mono" placeholder="Choose a file or paste a hash" spellcheck="false" autocomplete="off"></div>
          <div class="field"><label for="reg-label">Label (up to 64 bytes)</label><input id="reg-label" type="text" maxlength="64" placeholder="e.g. IS355-comparison-v1.1"></div>
          <div class="field"><label for="reg-uri">URI (up to 128 bytes)</label><input id="reg-uri" type="text" maxlength="128" placeholder="e.g. https://github.com/…/releases/…"></div>
        </div>
        <div class="reg-actions"><button type="button" id="reg-review" class="primary">Review transaction</button><span class="note" style="margin:0">The transaction is not sent until you confirm.</span></div>
        <div id="reg-out" aria-live="polite"></div>
      </section>

      <details class="panel fold">
        <summary><h2 id="h-file">Check your own file</h2></summary>
        <div class="fold-body">
        <label class="drop" id="drop"><input type="file" id="file" multiple>${icon("upload")}<div><strong>Choose files or drop them here</strong><span>The SHA-256 is computed in your browser; nothing is uploaded.</span></div></label>
        <div id="file-table" style="margin-top:16px"></div>
        </div>
      </details>`,
    after() {
      const man = manifest;
      const $man = $("#man-table");
      const drawMan = () => {
        $man.innerHTML = table({
          cols: [
            { h: "File", f: (r) => `<code>${esc(r.file)}</code>` },
            { h: "SHA-256", f: (r) => `<span class="hash" ${tip(r.sha256)}>${esc(short(r.sha256, 10, 8))}</span>` },
            { h: "Size", num: true, f: (r) => `${int(r.bytes)} B` },
            { h: "Transaction", f: (r) => { const l = logBy.get(r.sha256); return l && l.tx_hash ? `<a href="${ETHERSCAN}/tx/${esc(l.tx_hash)}" target="_blank" rel="noopener">block ${esc(l.block)}</a>` : `<span style="color:var(--muted)">${l ? "registered earlier" : "—"}</span>`; } },
            { h: "Status", f: (r) => statusHtml(results.get(r.sha256)) },
            { h: "", f: (r) => `<button type="button" class="small" data-hash="${esc(r.sha256)}">Check</button>` },
          ],
          rows: man,
          empty: "The manifest is empty. Run step 8 (hash_results.py) to regenerate it.",
        });
      };
      const summary = () => {
        const done = man.filter((r) => results.get(r.sha256) && !results.get(r.sha256).run);
        const ok = man.filter((r) => results.get(r.sha256)?.registered).length;
        $("#man-sum").textContent = done.length ? `${ok} of ${man.length} files are registered on chain.` : "Not checked yet.";
      };
      const run = async (hash) => {
        results.set(hash, { run: true }); drawMan();
        try { results.set(hash, await verifyHash(hash)); } catch (e) { results.set(hash, { err: e.message }); }
        drawMan(); summary();
      };
      const checkNet = async () => {
        const b = $("#net-banner");
        try {
          const id = await rpc("eth_chainId", []);
          const local = currentContract().local;
          b.innerHTML = local || id === SEPOLIA_CHAIN_ID ? "" : `<p class="banner">This RPC is not Sepolia (chain ${esc(parseInt(id, 16))}). Results would be meaningless.</p>`;
        } catch (e) { b.innerHTML = `<p class="banner">Cannot reach the RPC: ${esc(e.message)}. Try another endpoint.</p>`; }
      };
      const setAddr = () => {
        const c = currentContract();
        $("#addr").innerHTML = !c.addr ? "No address set." : c.local ? `Address <span class="mono">${esc(c.addr)}</span> (local chain, no explorer)` : `Address <a href="${ETHERSCAN}/address/${c.addr}" target="_blank" rel="noopener" class="mono">${c.addr}</a>`;
      };

      drawMan(); setAddr(); checkNet();
      $man.addEventListener("click", (ev) => { const b = ev.target.closest("button[data-hash]"); if (b) run(b.dataset.hash); });
      $("#verify-all").addEventListener("click", async (ev) => {
        const btn = ev.currentTarget; btn.disabled = true;
        const queue = man.map((r) => r.sha256).filter(isHash);
        await Promise.all(Array.from({ length: 4 }, async () => { while (queue.length) await run(queue.shift()); }));
        btn.disabled = false;
      });
      const applyConn = () => { results.clear(); drawMan(); summary(); setAddr(); checkNet(); loadTamper(); $("#reg-out").innerHTML = ""; };
      $("#contract").addEventListener("change", (ev) => {
        state.contract = ev.target.value; localStorage.setItem("contract", state.contract);
        const local = currentContract().local;
        $("#local-field").hidden = !local;
        /* switch the RPC with the network: local node for the local registry, public Sepolia RPC otherwise */
        if (local && !isLocalRpc(state.rpc)) state.rpc = LOCAL_RPC;
        if (!local && isLocalRpc(state.rpc)) state.rpc = DEFAULT_RPC;
        localStorage.setItem("rpc", state.rpc); $("#rpc").value = state.rpc;
        applyConn();
      });
      $("#rpc").addEventListener("change", (ev) => { state.rpc = ev.target.value.trim() || DEFAULT_RPC; localStorage.setItem("rpc", state.rpc); applyConn(); });
      $("#local-addr").addEventListener("change", (ev) => { localStorage.setItem("localAddr", ev.target.value.trim()); applyConn(); });

      /* tamper test: change one bit of a published file and ask the chain about both versions */
      const T = { bytes: null, orig: null, mod: null, tok: 0 };
      const $tout = $("#t-out"), $tpos = $("#t-pos");
      const hexd = (h) => h.slice(2);
      const chr = (b) => (b >= 32 && b < 127 ? esc(String.fromCharCode(b)) : "·");
      const hx = (b) => "0x" + b.toString(16).padStart(2, "0");
      const drawTamper = () => {
        if (!T.orig) return;
        const o = T.orig, m = T.mod;
        let diffHtml = "", info = "";
        if (m) {
          let n = 0;
          const a = hexd(o.hash);
          diffHtml = [...hexd(m.hash)].map((c, i) => (c === a[i] ? c : (n++, `<mark>${c}</mark>`))).join("");
          info = `<p class="tamper-info">Byte ${int(m.pos)} of ${int(T.bytes.length)}: <code>${hx(m.before)}</code> (${chr(m.before)}) → <code>${hx(m.after)}</code> (${chr(m.after)}), one bit changed. <strong>${n} of 64</strong> hex digits of the SHA-256 differ.</p>`;
        }
        const row = (tag, cls, hashHtml, st) => `<div class="tamper-row ${cls}"><div class="tamper-tag">${tag}</div><div><div class="hash tamper-hash">${hashHtml}</div><div>${statusHtml(st)}</div></div></div>`;
        $tout.innerHTML = `<div class="tamper-grid">${row("Original", "", "0x" + esc(hexd(o.hash)), o.chain)}${m ? row("Modified", "mod", "0x" + diffHtml, m.chain) : ""}</div>${info}`;
      };
      const loadTamper = async () => {
        const tok = ++T.tok, name = $("#t-file").value;
        T.bytes = T.orig = T.mod = null;
        $tout.innerHTML = `<p class="state">Loading…</p>`;
        if (!name) { $tout.innerHTML = `<p class="state">The manifest is empty.</p>`; return; }
        try {
          const res = await fetch(FINAL + name);
          if (!res.ok) throw new Error(`${name}: HTTP ${res.status}`);
          const bytes = new Uint8Array(await res.arrayBuffer());
          if (tok !== T.tok) return;
          T.bytes = bytes;
          $tpos.max = Math.max(0, bytes.length - 1); $tpos.value = 0;
          T.orig = { hash: await sha256Bytes(bytes), chain: { run: true } };
          drawTamper();
          try { T.orig.chain = await verifyHash(T.orig.hash); } catch (e) { T.orig.chain = { err: e.message }; }
          if (tok === T.tok) drawTamper();
        } catch (e) {
          if (tok === T.tok) $tout.innerHTML = `<p class="state error">Could not read the file. ${esc(e.message)}</p>`;
        }
      };
      const flip = async (pos) => {
        if (!T.bytes || !T.bytes.length) return;
        const tok = T.tok;
        pos = Math.min(Math.max(0, Math.floor(Number(pos)) || 0), T.bytes.length - 1);
        $tpos.value = pos;
        const copy = T.bytes.slice();
        const before = copy[pos];
        copy[pos] = before ^ 1;
        const mod = { pos, before, after: copy[pos], hash: await sha256Bytes(copy), chain: { run: true } };
        if (tok !== T.tok) return;
        T.mod = mod; drawTamper();
        try { mod.chain = await verifyHash(mod.hash); } catch (e) { mod.chain = { err: e.message }; }
        if (T.mod === mod) drawTamper();
      };
      $("#t-file").addEventListener("change", loadTamper);
      $("#t-flip").addEventListener("click", () => flip($tpos.value));
      $("#t-rand").addEventListener("click", () => T.bytes && flip(Math.floor(Math.random() * T.bytes.length)));
      $("#t-reset").addEventListener("click", () => { T.mod = null; drawTamper(); });
      loadTamper();

      /* register a new hash: pre-checks, explicit confirmation, one transaction signed outside the page */
      const $rout = $("#reg-out"), $rhash = $("#reg-hash"), $rlabel = $("#reg-label"), $ruri = $("#reg-uri");
      const regErr = (m) => { $rout.innerHTML = `<p class="banner">${esc(m)}</p>`; };
      const getSigner = async () => {
        if (isLocalRpc(state.rpc)) {
          const accts = await rpc("eth_accounts", []);
          if (!accts || !accts.length) throw new Error("The local node has no unlocked account. Start Anvil, or connect a wallet to a public network.");
          return { from: accts[0], send: (tx) => rpc("eth_sendTransaction", [tx]), via: "the local node's unlocked account" };
        }
        if (!window.ethereum) throw new Error("No browser wallet found. Install MetaMask and open this page in that browser.");
        const accts = await window.ethereum.request({ method: "eth_requestAccounts" });
        const wid = await window.ethereum.request({ method: "eth_chainId" });
        const rid = await rpc("eth_chainId", []);
        if (wid !== rid) throw new Error(`The wallet is on chain ${parseInt(wid, 16)}, but the RPC above is chain ${parseInt(rid, 16)}. Switch the network in your wallet.`);
        return { from: accts[0], send: (tx) => window.ethereum.request({ method: "eth_sendTransaction", params: [tx] }), via: "your browser wallet" };
      };
      $("#reg-file").addEventListener("change", async (ev) => {
        const f = ev.target.files[0]; if (!f) return;
        $rhash.value = await sha256File(f);
        if (!$rlabel.value) $rlabel.value = f.name.slice(0, 64);
        ev.target.value = "";
      });
      $("#reg-review").addEventListener("click", async () => {
        const hash = $rhash.value.trim().toLowerCase(), label = $rlabel.value, uri = $ruri.value, c = currentContract();
        if (!isHash(hash) || /^0x0{64}$/.test(hash)) return regErr("Enter a SHA-256 as 0x followed by 64 hex digits (not all zeros).");
        if (!label) return regErr("Enter a label.");
        if (utf8(label).length > 64) return regErr(`The label is ${utf8(label).length} bytes; the contract accepts 64 at most.`);
        if (utf8(uri).length > 128) return regErr(`The URI is ${utf8(uri).length} bytes; the contract accepts 128 at most.`);
        $rout.innerHTML = `<p class="state">Checking…</p>`;
        try {
          if (!/^0x[0-9a-fA-F]{40}$/.test(c.addr)) throw new Error("Enter the local contract address first.");
          const signer = await getSigner();
          const owner = "0x" + (await ethCall(SEL.owner)).slice(-40);
          if (owner.toLowerCase() !== signer.from.toLowerCase()) throw new Error(`Only the owner can register. The contract owner is ${owner}; ${signer.via} is ${signer.from}.`);
          if ((await verifyHash(hash)).registered) throw new Error("This hash is already registered; the contract rejects duplicates.");
          const prod = !c.local;
          $rout.innerHTML = `<div class="reg-sum"><dl>
              <dt>Network</dt><dd>${c.local ? "Local chain (Anvil)" : "Sepolia testnet"}</dd>
              <dt>Contract</dt><dd class="mono">${esc(c.addr)}</dd>
              <dt>Signer</dt><dd class="mono">${esc(signer.from)}</dd>
              <dt>SHA-256</dt><dd class="mono">${esc(hash)}</dd>
              <dt>Label</dt><dd>${esc(label)}</dd>
              <dt>URI</dt><dd>${uri ? esc(uri) : '<span style="color:var(--muted)">empty</span>'}</dd>
            </dl>
            ${prod ? `<p class="banner">This writes a permanent record to the project's registry on Sepolia. A registered hash cannot be changed or removed.</p>` : ""}
            <div class="reg-actions"><button type="button" id="reg-send" class="primary">Send transaction</button><button type="button" id="reg-cancel">Cancel</button></div></div>`;
          $("#reg-cancel").addEventListener("click", () => ($rout.innerHTML = ""));
          $("#reg-send").addEventListener("click", async (ev) => {
            ev.currentTarget.disabled = true;
            $rout.querySelector(".reg-actions").insertAdjacentHTML("beforeend", `<span class="status run">${c.local ? "Sending" : "Waiting for the wallet"}</span>`);
            try {
              const txHash = await signer.send({ from: signer.from, to: c.addr, data: encodeRegister(hash, label, uri) });
              $rout.innerHTML = `<p class="state">Transaction ${esc(short(txHash, 10, 8))} sent, waiting for confirmation…</p>`;
              let rcpt = null;
              for (let i = 0; i < 90 && !rcpt; i++) { rcpt = await rpc("eth_getTransactionReceipt", [txHash]); if (!rcpt) await new Promise((r) => setTimeout(r, 2000)); }
              if (!rcpt) throw new Error(`No receipt after 3 minutes. Check transaction ${txHash} later.`);
              if (rcpt.status !== "0x1") throw new Error(`The transaction reverted (${txHash}).`);
              const rec = await verifyHash(hash);
              const link = c.local ? `<span class="mono">${esc(txHash)}</span>` : `<a href="${ETHERSCAN}/tx/${esc(txHash)}" target="_blank" rel="noopener" class="mono">${esc(short(txHash, 14, 10))}</a>`;
              $rout.innerHTML = `<p class="status ok">Registered in block ${int(parseInt(rcpt.blockNumber, 16))}, ${int(parseInt(rcpt.gasUsed, 16))} gas</p><p class="note" style="margin-top:8px">Transaction ${link}. On-chain record: ${rec.registered ? `label ${esc(rec.label)}, ${esc(when(rec.timestamp))}` : "not visible yet, check again in a moment"}.</p>`;
              results.delete(hash); drawMan(); summary();
              const fr = files.find((x) => x.hash === hash); if (fr) { fr.chain = rec; drawFiles(); }
            } catch (e) { regErr(e.code === 4001 ? "You rejected the transaction in the wallet." : (e.message || String(e))); }
          });
        } catch (e) { regErr(e.message || String(e)); }
      });

      const $ft = $("#file-table");
      const drawFiles = () => {
        $ft.innerHTML = files.length ? `<div class="panel flush" style="box-shadow:none">${table({
          cols: [
            { h: "File", f: (r) => `<code>${esc(r.name)}</code>` },
            { h: "SHA-256", f: (r) => `<span class="hash" ${tip(r.hash || "")}>${esc(short(r.hash, 10, 8))}</span>` },
            { h: "In manifest", f: (r) => { if (!r.hash) return ""; const m = man.find((x) => x.sha256 === r.hash); return m ? `<span class="status ok">Matches ${esc(m.file)}</span>` : `<span class="status bad">Matches no file</span>`; } },
            { h: "On chain", f: (r) => (r.hash ? statusHtml(r.chain) : "") },
          ],
          rows: files,
        })}</div>` : "";
      };
      const addFiles = async (list) => {
        for (const f of list) {
          const row = { name: f.name, hash: "", chain: { run: true } };
          files.unshift(row); drawFiles();
          try { row.hash = await sha256File(f); row.chain = await verifyHash(row.hash); } catch (e) { row.chain = { err: e.message }; }
          drawFiles();
        }
      };
      $("#file").addEventListener("change", (ev) => { addFiles([...ev.target.files]); ev.target.value = ""; });
      const drop = $("#drop");
      ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("over"); }));
      ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
      drop.addEventListener("drop", (e) => addFiles([...e.dataTransfer.files]));
    },
  };
}

/* ---------- tooltips ---------- */
const tipEl = document.createElement("div");
tipEl.id = "tip"; tipEl.setAttribute("role", "tooltip");
document.body.appendChild(tipEl);
function showTip(el, x, y) {
  tipEl.textContent = el.dataset.tip;
  tipEl.classList.add("on");
  const r = tipEl.getBoundingClientRect();
  const left = Math.min(Math.max(8, x + 14), window.innerWidth - r.width - 8);
  const top = y + 18 + r.height > window.innerHeight ? y - r.height - 12 : y + 18;
  tipEl.style.left = `${left}px`; tipEl.style.top = `${Math.max(8, top)}px`;
}
const hideTip = () => tipEl.classList.remove("on");
document.addEventListener("pointermove", (e) => { const t = e.target.closest && e.target.closest("[data-tip]"); t ? showTip(t, e.clientX, e.clientY) : hideTip(); });
document.addEventListener("focusin", (e) => { const t = e.target.closest && e.target.closest("[data-tip]"); if (t) { const b = t.getBoundingClientRect(); showTip(t, b.left, b.bottom - 12); } });
document.addEventListener("focusout", hideTip);
document.addEventListener("scroll", hideTip, true);

/* ---------- results: overview, 2024 -> 2026 and performance on one page ---------- */
async function viewResults() {
  const part = async (fn, label) => {
    try { return await fn(); } catch (e) { return { html: panel({ title: label, body: sectionError(e) }) }; }
  };
  const [ov, ch, pf] = await Promise.all([part(viewOverview, "Reentrancy detection"), part(viewChanges, "2024 → 2026"), part(viewPerformance, "Performance")]);
  return {
    title: "Results",
    html: `${ov.html}<h2 class="sec">2024 → 2026</h2>${ch.html}<h2 class="sec">Performance</h2>${pf.html}`,
    after() { for (const v of [ov, ch, pf]) if (v.after) v.after(); },
  };
}

/* ---------- shell and router ---------- */
const ROUTES = { results: viewResults, verify: viewVerify };
const ALIAS = { overview: "results", changes: "results", performance: "results" };
const main = $("#main");
let token = 0;

document.querySelectorAll("[data-icon]").forEach((el) => el.insertAdjacentHTML("afterbegin", icon(el.dataset.icon)));
$("#brand-mark").innerHTML = icon("shield");

function setHeader(title, sub, meta) {
  $("#page-title").textContent = title;
  document.title = `${title} · SAST Replication`;
}

async function render() {
  const raw = (location.hash.match(/^#\/([\w-]+)/) || [])[1];
  const key = ALIAS[raw] || raw;
  const route = ROUTES[key] ? key : "results";
  onShown = null;
  const mine = ++token;
  hideTip();
  document.querySelectorAll("nav a").forEach((a) => (a.dataset.route === route ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  main.setAttribute("aria-busy", "true");
  main.classList.remove("enter");
  main.innerHTML = `<div class="grid"><div class="skeleton s3" style="height:132px"></div><div class="skeleton s3" style="height:132px"></div><div class="skeleton s2" style="height:132px"></div><div class="skeleton s2" style="height:132px"></div><div class="skeleton s2" style="height:132px"></div></div><div class="skeleton" style="height:280px;margin-top:24px"></div>`;
  try {
    const view = await ROUTES[route]();
    if (mine !== token) return;
    setHeader(view.title, view.sub, view.meta);
    main.innerHTML = view.html;
    void main.offsetWidth;
    main.classList.add("enter");
    view.after && view.after();
    main.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  } catch (e) {
    if (mine !== token) return;
    const local = location.protocol === "file:";
    setHeader("Data unavailable", "", []);
    main.innerHTML = `<section class="panel"><p class="state error">${esc(e.message || e)}</p><p class="note">${local ? "The page was opened directly from disk, and the browser blocks reading CSV files that way. Run <code>python app/serve.py</code> from the repository root and open the address it prints." : "Check that <code>results/final</code> contains all files (run <code>make metrics</code> if some are missing)."}</p><p><button type="button" id="retry">Retry</button></p></section>`;
    $("#retry").addEventListener("click", render);
  } finally {
    if (mine === token) main.setAttribute("aria-busy", "false");
  }
}
window.addEventListener("hashchange", render);

load(FINAL + "manifest.json", "json").then(
  (m) => { const cfg = m.find((x) => x.file === "config_m2.json"); $("#cfg-hash").textContent = cfg ? short(cfg.sha256, 10, 8) : "—"; },
  () => ($("#cfg-hash").textContent = "—"),
);
render();
