// site.js: the year filter, the charts and the What-If dial.
// Same rules as the Streamlit dashboard (src/app.py):
//   - one year range drives every number, chart and the What-If;
//   - the clearance axis is locked at 0-100% (week 10's honesty rule);
//   - 2017 is flagged only when it is inside the range;
//   - What-If extra = max(0, reported * dial - cleared), summed over the range.
// The map is a 2007-2017 file and does not follow the filter.

const rows = JSON.parse(document.getElementById("series-data").textContent)
  .map(r => ({ ...r, pct: 100 * r.cleared / r.reported }));
const FIRST = rows[0].year, LAST = rows[rows.length - 1].year, FLAG = 2017;
const W = 760, H = 260, L = 44, T = 12, B = 28;

const $ = id => document.getElementById(id);
const num = n => Math.round(n).toLocaleString("en-US");
const pct1 = p => p.toFixed(1) + "%";
const signed = p => (p >= 0 ? "+" : "") + p.toFixed(1) + " pts";
const state = { lo: FIRST, hi: LAST };

// ---------- shared chart pieces ----------

function xScale(lo, hi) {
  return year => L + (W - L - 12) * (year - lo) / (hi - lo);
}

function yearTicks(view, x) {
  const span = view[view.length - 1].year - view[0].year;
  const step = span > 40 ? 10 : span > 15 ? 5 : span > 6 ? 2 : 1;
  return view.filter(r => r.year % step === 0)
    .map(r => `<text x="${x(r.year)}" y="${H - 8}" text-anchor="middle">${r.year}</text>`).join("");
}

function gridLines(ticks, y, label) {
  return ticks.map(t =>
    `<line x1="${L}" x2="${W - 12}" y1="${y(t)}" y2="${y(t)}" class="grid"/>` +
    `<text x="${L - 8}" y="${y(t) + 4}" text-anchor="end">${label(t)}</text>`).join("");
}

function niceTop(max, step) {
  return Math.max(step, Math.ceil(max / step) * step);
}

// ---------- charts ----------

function drawClearance(view) {
  const x = xScale(state.lo, state.hi);
  const y = p => T + (H - T - B) * (1 - p / 100);
  const pts = view.map(r => `${x(r.year)},${y(r.pct)}`).join(" ");
  const base = `${x(state.hi)},${y(0)} ${x(state.lo)},${y(0)}`;
  let flag = "";
  const f = view.find(r => r.year === FLAG);
  if (f) {
    const anchor = f.year - state.lo < (state.hi - state.lo) / 3 ? "start" : "end";
    const dx = anchor === "end" ? -12 : 12;
    flag = `<circle cx="${x(FLAG)}" cy="${y(f.pct)}" r="5" class="flag"/>` +
      `<text x="${x(FLAG) + dx}" y="${y(f.pct) - 10}" text-anchor="${anchor}" class="flag-label">${FLAG}: reporting change?</text>`;
  }
  const svg = $("clearance-chart");
  svg.setAttribute("aria-label",
    `Line chart: Dallas clearance rate went from ${view[0].pct.toFixed(0)}% in ${state.lo} ` +
    `to ${view[view.length - 1].pct.toFixed(0)}% in ${state.hi}`);
  svg.innerHTML = gridLines([0, 25, 50, 75, 100], y, t => t + "%") + yearTicks(view, x) +
    `<polygon points="${pts} ${base}" class="area-main"/><polyline points="${pts}" class="line-main"/>` + flag;
}

function drawReportedCleared(view) {
  const x = xScale(state.lo, state.hi);
  const max = Math.max(...view.map(r => r.reported));
  const step = max > 250 ? 100 : 50;
  const top = niceTop(max, step);
  const y = v => T + (H - T - B) * (1 - v / top);
  const base = `${x(state.hi)},${y(0)} ${x(state.lo)},${y(0)}`;
  const ticks = [];
  for (let t = 0; t <= top; t += step) ticks.push(t);
  const layer = (key) => {
    const pts = view.map(r => `${x(r.year)},${y(r[key])}`).join(" ");
    return `<polygon points="${pts} ${base}" class="fill-${key}"/><polyline points="${pts}" class="stroke-${key}"/>`;
  };
  $("reported-chart").setAttribute("aria-label",
    `Area chart of Dallas homicides reported and cleared per year, ${state.lo} to ${state.hi}`);
  $("reported-chart").innerHTML = gridLines(ticks, y, String) + yearTicks(view, x) +
    layer("reported") + layer("cleared");
}

function drawSpark(view) {
  const w = 360, h = 90, pad = 4;
  const x = i => pad + (w - 2 * pad) * i / (view.length - 1);
  const y = p => h - pad - (h - 2 * pad) * p / 100;
  const pts = view.map((r, i) => `${x(i)},${y(r.pct)}`).join(" ");
  $("spark").innerHTML = `<polygon points="${pts} ${w - pad},${h - pad} ${pad},${h - pad}" class="area-main"/>` +
    `<polyline points="${pts}" class="line-main"/>`;
}

function drawSwings(view) {
  // Week 9 sanity check 3: change from the year before, biggest moves first.
  const swings = view.slice(1).map((r, i) => ({ year: r.year, pct: r.pct, change: r.pct - view[i].pct }))
    .sort((a, b) => Math.abs(b.change) - Math.abs(a.change)).slice(0, 6);
  $("swings").innerHTML = swings.map(r =>
    `<tr><td>${r.year}</td><td class="num">${pct1(r.pct)}</td>` +
    `<td class="num ${r.change < 0 ? "down" : "up"}">${signed(r.change)}</td></tr>`).join("");
}

function drawWhatIf(view) {
  const rate = Number($("dial").value) / 100;
  const per = view.map(r => ({ year: r.year, v: Math.max(0, r.reported * rate - r.cleared) }));
  $("dial-out").textContent = $("dial").value + "%";
  $("extra").textContent = num(per.reduce((a, r) => a + r.v, 0));
  const max = Math.max(...per.map(r => r.v));
  const step = max > 100 ? 25 : max > 40 ? 10 : 5;
  const top = niceTop(max, step);
  const y = v => T + (H - T - B) * (1 - v / top);
  const bw = (W - L - 12) / per.length;
  const ticks = [];
  for (let t = 0; t <= top; t += step) ticks.push(t);
  const span = state.hi - state.lo;
  const every = span > 40 ? 10 : span > 15 ? 5 : span > 6 ? 2 : 1;
  let s = gridLines(ticks, y, String);
  per.forEach((r, i) => {
    const x = L + i * bw;
    if (r.v > 0) s += `<rect x="${x + 1}" y="${y(r.v)}" width="${Math.max(1, bw - 2)}" height="${y(0) - y(r.v)}" class="bar-fill"><title>${r.year}: ${num(r.v)}</title></rect>`;
    if (r.year % every === 0) s += `<text x="${x + bw / 2}" y="${H - 8}" text-anchor="middle">${r.year}</text>`;
  });
  $("whatif-chart").innerHTML = s;
}

// ---------- numbers ----------

function setText(selector, text) {
  document.querySelectorAll(selector).forEach(el => { el.textContent = text; });
}

function update() {
  const view = rows.filter(r => r.year >= state.lo && r.year <= state.hi);
  const reported = view.reduce((a, r) => a + r.reported, 0);
  const cleared = view.reduce((a, r) => a + r.cleared, 0);
  const change = view[view.length - 1].pct - view[0].pct;
  const range = `${state.lo}–${state.hi}`;

  setText("[data-range]", range);
  setText("[data-reported]", num(reported));
  setText("[data-cleared]", num(cleared));
  setText("[data-unsolved]", num(reported - cleared));
  setText("[data-rate]", pct1(100 * cleared / reported));
  setText("[data-years]", `${view.length} years`);
  const badge = $("change");
  badge.textContent = signed(change);
  badge.className = "badge " + (change < 0 ? "badge-down" : "badge-up");

  $("lo-out").textContent = state.lo;
  $("hi-out").textContent = state.hi;
  document.querySelectorAll("[data-preset]").forEach(b => {
    const [lo, hi] = b.dataset.preset.split("-").map(Number);
    b.setAttribute("aria-pressed", String(lo === state.lo && hi === state.hi));
  });

  drawSpark(view);
  drawClearance(view);
  drawSwings(view);
  drawReportedCleared(view);
  drawWhatIf(view);

  // Keep the range in the address bar so a filtered view can be shared.
  const params = new URLSearchParams(location.search);
  if (state.lo === FIRST && state.hi === LAST) { params.delete("from"); params.delete("to"); }
  else { params.set("from", state.lo); params.set("to", state.hi); }
  const q = params.toString();
  history.replaceState(null, "", location.pathname + (q ? "?" + q : "") + location.hash);
}

// ---------- controls ----------

function setRange(lo, hi, moved) {
  lo = Math.max(FIRST, Math.min(LAST - 1, lo));
  hi = Math.max(FIRST + 1, Math.min(LAST, hi));
  // At least two years, so there is a line to draw and a change to report.
  if (hi - lo < 1) { if (moved === "hi") lo = hi - 1; else hi = lo + 1; }
  state.lo = lo; state.hi = hi;
  $("lo").value = lo; $("hi").value = hi;
  update();
}

for (const id of ["lo", "hi"]) {
  const input = $(id);
  input.min = FIRST; input.max = LAST;
  input.addEventListener("input", () =>
    setRange(Number($("lo").value), Number($("hi").value), id));
}
document.querySelectorAll("[data-preset]").forEach(b =>
  b.addEventListener("click", () => {
    const [lo, hi] = b.dataset.preset.split("-").map(Number);
    setRange(lo, hi);
  }));
$("dial").addEventListener("input", () =>
  drawWhatIf(rows.filter(r => r.year >= state.lo && r.year <= state.hi)));

const params = new URLSearchParams(location.search);
setRange(Number(params.get("from")) || FIRST, Number(params.get("to")) || LAST);
