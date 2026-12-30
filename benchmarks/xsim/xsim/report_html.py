"""Self-contained interactive HTML report: every probe as a time signal, expected curve and every
simulator in one chart plus a deviation chart, simulators can be shown or hidden. No network
access needed (no CDN); plain SVG and JavaScript."""

from __future__ import annotations

import html
import json
import math
import re

import numpy as np

from .report import FASTEST_NOTE, TIME_SCOPE, fastest, solver_cell, total_cell

# Fixed colour per simulator (identity follows the tool, never its position in a run).
COLORS = {
    "jouleon": ("#257de0", "#338ced"),
    "ngspice": ("#f47230", "#e76624"),
    "openmodelica": ("#00b894", "#00a888"),
    "julia-mtk": ("#f2a600", "#d28e05"),
    "geckocircuits": ("#6a4ce2", "#9887ef"),
}
OTHER_COLOR = ("#6b7280", "#9ca3af")
LABELS = {"jouleon": "Jouleon", "ngspice": "ngspice", "openmodelica": "OpenModelica", "julia-mtk": "Julia / MTK",
          "geckocircuits": "GeckoCIRCUITS"}
UNITS = {"v": "V", "i": "A", "t": "°C"}


def _num(x):
    return None if x is None or not math.isfinite(x) else float(f"{x:.9g}")


def _clean(x):
    """Recursively replace non-finite floats by None (JSON null), e.g. the error against a
    consensus that does not exist when only one tool runs."""
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    return x


def _md_html(text: str) -> str:
    """Escape `text` for HTML and turn Markdown `code` spans into <code> elements."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text))


def build(env: dict, rows: list, tools: list, curves: dict) -> str:
    """`curves[case_id] = {"t": [...], "probes": {probe: {"expected": [...], "kind": str,
    "tools": {tool: [...]}}}}`."""
    data = {
        "tools": [{"id": t, "label": LABELS.get(t, t), "light": COLORS.get(t, OTHER_COLOR)[0],
                   "dark": COLORS.get(t, OTHER_COLOR)[1]} for t in tools],
        "cases": [],
        "fastestNote": FASTEST_NOTE.format(mark="★"),
        # What total and solver time cover per tool (Markdown backticks as <code>).
        "timeScope": {t: [_md_html(x) for x in TIME_SCOPE[t]] for t in tools if t in TIME_SCOPE},
    }
    for r in rows:
        c = curves.get(r["id"])
        if c is None:
            continue
        probes = []
        for name, pc in c["probes"].items():
            probes.append({
                "name": name,
                "unit": UNITS.get(name[0], ""),
                "kind": pc["kind"],
                "expected": [_num(v) for v in pc["expected"]] if pc["expected"] is not None else None,
                "tools": {t: [_num(v) for v in ys] for t, ys in pc["tools"].items()},
                "errors": {t: r["tools"][t]["errors"].get(name) for t in pc["tools"]},
            })
        data["cases"].append({
            "id": r["id"],
            "description": r["description"],
            "reference": r["reference"],
            "tolerance": r["tolerance"],
            "size": r["size"],
            "t": [_num(v) for v in c["t"]],
            "probes": probes,
            "checkpoints": r.get("checkpoints", []),
            "checks": [{k: v for k, v in ch.items()} for ch in r.get("checks", [])],
            "timings": {t: r["tools"][t]["timings"] for t in r["tools"]},
            "timeCells": {t: {"total": total_cell(t, r["tools"][t]["timings"]),
                              "solver": solver_cell(t, r["tools"][t]["timings"])} for t in r["tools"]},
            "fastest": {"total": fastest(r, tools, "total_wall_s"), "solver": fastest(r, tools, "solve_s")},
            "errorsText": {t: (r["tools"][t]["error"] or "").splitlines()[0][:200] for t in r["tools"] if r["tools"][t]["error"]},
        })
    head = (
        f"CPU: {html.escape(env['cpu'])} ({env['cores']} threads) · "
        + " · ".join(f"{html.escape(LABELS.get(k, k))} {html.escape(str(v))}" for k, v in env["versions"].items())
        + f" · rel_tol {env['rel_tol']}, abs_tol {env['abs_tol']}, median of {env['repeat']} runs"
    )
    payload = json.dumps(_clean(data), ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    return TEMPLATE.replace("__HEAD__", head).replace("__DATA__", payload)


def curves_for(case, results, analytic, consensus_fn) -> dict:
    out = {"t": case.grid.tolist(), "probes": {}}
    for p in case.probes:
        n = p["name"]
        ref = np.asarray(analytic[n]) if analytic is not None else consensus_fn(results, n, exclude=None)
        out["probes"][n] = {
            "kind": "analytic" if analytic is not None else "consensus",
            "expected": None if ref is None else ref.tolist(),
            "tools": {t: list(map(float, r.samples[n])) for t, r in results.items() if r.error is None},
        }
    return out


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Jouleon cross-simulator comparison</title>
<style>
:root{--surface:#ffffff;--page:#f6f6f4;--text:#191919;--text2:#666666;--grid:#e6e6e6;--axis:#bdbdbd;--ref:#191919;--ok:#006c10;--bad:#c62828;--border:#dddddd;--fast:#dff3e3}
@media (prefers-color-scheme: dark){:root:not([data-theme=light]){--surface:#191919;--page:#111111;--text:#efefef;--text2:#9c9c9c;--grid:#2c2c2c;--axis:#555555;--ref:#efefef;--ok:#3fbf55;--bad:#ff6b6b;--border:#333333;--fast:#16381f}}
:root[data-theme=dark]{--surface:#191919;--page:#111111;--text:#efefef;--text2:#9c9c9c;--grid:#2c2c2c;--axis:#555555;--ref:#efefef;--ok:#3fbf55;--bad:#ff6b6b;--border:#333333;--fast:#16381f}
*{box-sizing:border-box}
body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--page);color:var(--text)}
header{position:sticky;top:0;z-index:5;background:var(--surface);border-bottom:1px solid var(--border);padding:10px 20px}
h1{font-size:18px;margin:0 0 2px}
.meta{color:var(--text2);font-size:12px}
.toggles{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;align-items:center}
.toggles button{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--border);background:var(--surface);color:var(--text);border-radius:14px;padding:3px 10px;font:inherit;font-size:13px;cursor:pointer}
.toggles button[aria-pressed=false]{opacity:.45;text-decoration:line-through}
.sw{width:14px;height:3px;border-radius:2px;display:inline-block}
.sw.ref{background:none;border-top:2px dashed var(--ref);height:0}
main{max-width:1200px;margin:0 auto;padding:16px 20px 60px}
section{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:14px 16px;margin:16px 0}
h2{font-size:16px;margin:0 0 4px}
h3{font-size:14px;margin:14px 0 4px}
.desc{color:var(--text2);margin:0 0 8px}
table{border-collapse:collapse;font-size:12.5px;margin:6px 0;width:100%}
th,td{border-bottom:1px solid var(--border);padding:3px 8px;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}
th{color:var(--text2);font-weight:600}
table.scope th,table.scope td{text-align:left;white-space:normal;vertical-align:top}
table.scope td:first-child{white-space:nowrap}
.ok{color:var(--ok)}.bad{color:var(--bad);font-weight:600}
td.fast{background:var(--fast);font-weight:600}
td.fast::before{content:"★ ";color:var(--ok)}
.charts{display:grid;grid-template-columns:1fr;gap:4px}
.chart{position:relative}
.chart svg{width:100%;height:auto;display:block;user-select:none}
.tip{position:absolute;pointer-events:none;background:var(--surface);border:1px solid var(--border);border-radius:6px;padding:6px 8px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;white-space:nowrap;z-index:3}
.tip .row{display:flex;gap:8px;align-items:center;justify-content:space-between}
.hint{color:var(--text2);font-size:12px}
nav a{color:var(--text2);margin-right:10px;font-size:12px}
details{margin-top:6px}
</style></head><body>
<header>
<h1>Jouleon kernel vs. ngspice, OpenModelica, Julia/MTK, GeckoCIRCUITS</h1>
<div class="meta">__HEAD__</div>
<div class="toggles" id="toggles"></div>
</header>
<main id="main"></main>
<script>
const DATA = __DATA__;
const theme = document.documentElement.dataset.theme;
const dark = theme ? theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
const visible = {expected: true}; DATA.tools.forEach(t => visible[t.id] = true);
const color = id => { const t = DATA.tools.find(x => x.id === id); return t ? (dark ? t.dark : t.light) : 'var(--ref)'; };
const label = id => id === 'expected' ? 'Expected' : (DATA.tools.find(x => x.id === id) || {label: id}).label;
const fmt = v => v === null || v === undefined || !isFinite(v) ? '–' : (Math.abs(v) >= 1e4 || (Math.abs(v) < 1e-3 && v !== 0) ? v.toExponential(4) : (+v.toPrecision(6)).toString());
const fmtTick = v => v === 0 ? '0' : (Math.abs(v) < 1e-3 || Math.abs(v) >= 1e4) ? v.toExponential(1) : (+v.toPrecision(4)).toString();
const fmtE = v => v === null || v === undefined || !isFinite(v) ? '–' : v.toExponential(1);
const fmtT = s => s === undefined || s === null ? '–' : s < 1e-3 ? (s*1e6).toFixed(0)+' µs' : s < 1 ? (s*1e3).toFixed(1)+' ms' : s.toFixed(2)+' s';
const charts = [];

function toggles() {
  const box = document.getElementById('toggles');
  box.innerHTML = '<span class="hint">Show:</span>';
  ['expected', ...DATA.tools.map(t => t.id)].forEach(id => {
    const b = document.createElement('button');
    b.setAttribute('aria-pressed', visible[id]);
    b.innerHTML = (id === 'expected' ? '<span class="sw ref"></span>' : `<span class="sw" style="background:${color(id)}"></span>`) + label(id);
    b.onclick = () => { visible[id] = !visible[id]; b.setAttribute('aria-pressed', visible[id]); charts.forEach(c => c.draw()); };
    box.appendChild(b);
  });
  const h = document.createElement('span'); h.className = 'hint'; h.textContent = '· drag in a chart to zoom the time axis, double-click to reset';
  box.appendChild(h);
}

function niceTicks(lo, hi, n) {
  if (!(hi > lo)) { hi = lo + 1; }
  const step0 = (hi - lo) / n, mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 2.5, 5, 10].map(f => f * mag).find(s => s >= step0) || 10 * mag;
  const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) out.push(+v.toPrecision(12));
  return out;
}
function tUnit(tmax) { return tmax < 1e-3 ? [1e6, 'µs'] : tmax < 1 ? [1e3, 'ms'] : [1, 's']; }

// One line chart: series = [{id, ys}], x = shared time grid.
function Chart(el, t, seriesFn, yLabel, height) {
  const W = 1000, H = height, m = {l: 78, r: 14, t: 10, b: 30};
  const svgNS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNS, 'svg'); svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', yLabel);
  const tip = document.createElement('div'); tip.className = 'tip';
  el.appendChild(svg); el.appendChild(tip);
  let x0 = t[0], x1 = t[t.length - 1], drag = null;
  const [tf, tu] = tUnit(x1);
  const self = {};
  self.draw = () => {
    const series = seriesFn().filter(s => visible[s.id]);
    const i0 = Math.max(0, t.findIndex(v => v >= x0) - 1), i1 = Math.min(t.length - 1, (t.findIndex(v => v > x1) + t.length) % t.length || t.length - 1);
    let lo = Infinity, hi = -Infinity;
    series.forEach(s => { for (let i = i0; i <= i1; i++) { const v = s.ys[i]; if (v !== null && isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); } } });
    if (!isFinite(lo)) { lo = 0; hi = 1; }
    if (hi === lo) { const d = Math.abs(hi) * 0.01 || 1; lo -= d; hi += d; }
    const pad = (hi - lo) * 0.06; lo -= pad; hi += pad;
    const X = v => m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r), Y = v => m.t + (hi - v) / (hi - lo) * (H - m.t - m.b);
    let s = `<rect x="0" y="0" width="${W}" height="${H}" fill="transparent"/>`;
    niceTicks(lo, hi, 5).forEach(v => { if (v < lo || v > hi) return; const y = Y(v); s += `<line x1="${m.l}" x2="${W - m.r}" y1="${y}" y2="${y}" stroke="var(--grid)"/><text x="${m.l - 6}" y="${y + 4}" text-anchor="end" font-size="11" fill="var(--text2)">${fmtTick(v)}</text>`; });
    niceTicks(x0 * tf, x1 * tf, 8).forEach(v => { const x = X(v / tf); if (x < m.l - 1 || x > W - m.r + 1) return; s += `<line x1="${x}" x2="${x}" y1="${H - m.b}" y2="${H - m.b + 4}" stroke="var(--axis)"/><text x="${x}" y="${H - m.b + 16}" text-anchor="middle" font-size="11" fill="var(--text2)">${+v.toPrecision(6)}</text>`; });
    s += `<line x1="${m.l}" x2="${W - m.r}" y1="${H - m.b}" y2="${H - m.b}" stroke="var(--axis)"/>`;
    s += `<text x="${W - m.r}" y="${H - 2}" text-anchor="end" font-size="11" fill="var(--text2)">t in ${tu}</text>`;
    s += `<text x="12" y="${m.t + 8}" font-size="11" fill="var(--text2)" transform="rotate(-90 12 ${m.t + 8})" text-anchor="end">${yLabel}</text>`;
    s += `<clipPath id="c${el.id}"><rect x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}"/></clipPath><g clip-path="url(#c${el.id})">`;
    series.forEach(se => {
      let d = '', pen = false;
      for (let i = i0; i <= i1; i++) { const v = se.ys[i]; if (v === null || !isFinite(v)) { pen = false; continue; } d += (pen ? 'L' : 'M') + X(t[i]).toFixed(1) + ',' + Y(v).toFixed(1); pen = true; }
      const dash = se.id === 'expected' ? ' stroke-dasharray="6 4"' : '';
      s += `<path d="${d}" fill="none" stroke="${se.id === 'expected' ? 'var(--ref)' : color(se.id)}" stroke-width="${se.id === 'expected' ? 1.5 : 2}"${dash} stroke-linejoin="round"/>`;
    });
    s += `</g><line id="xh" x1="0" x2="0" y1="${m.t}" y2="${H - m.b}" stroke="var(--axis)" visibility="hidden"/><rect id="sel" y="${m.t}" height="${H - m.t - m.b}" fill="var(--axis)" opacity=".25" visibility="hidden"/>`;
    svg.innerHTML = s;
    self.geom = {X, toT: px => x0 + (px - m.l) / (W - m.l - m.r) * (x1 - x0), W, m, series};
  };
  const evX = e => { const r = svg.getBoundingClientRect(); return (e.clientX - r.left) / r.width * W; };
  svg.addEventListener('mousemove', e => {
    const g = self.geom, px = evX(e);
    if (drag !== null) { const sel = svg.querySelector('#sel'); sel.setAttribute('x', Math.min(drag, px)); sel.setAttribute('width', Math.abs(px - drag)); sel.setAttribute('visibility', 'visible'); }
    if (px < g.m.l || px > g.W - g.m.r) { tip.style.display = 'none'; svg.querySelector('#xh').setAttribute('visibility', 'hidden'); return; }
    const tt = g.toT(px); let k = 0, best = Infinity; for (let i = 0; i < t.length; i++) { const d = Math.abs(t[i] - tt); if (d < best) { best = d; k = i; } }
    const xh = svg.querySelector('#xh'); xh.setAttribute('x1', g.X(t[k])); xh.setAttribute('x2', g.X(t[k])); xh.setAttribute('visibility', 'visible');
    tip.innerHTML = `<div><b>t = ${+(t[k] * tf).toPrecision(6)} ${tu}</b></div>` + g.series.map(se => `<div class="row"><span><span class="sw${se.id === 'expected' ? ' ref' : ''}" style="${se.id === 'expected' ? '' : 'background:' + color(se.id)}"></span> ${label(se.id)}</span><span>${fmt(se.ys[k])}</span></div>`).join('');
    tip.style.display = 'block';
    const r = svg.getBoundingClientRect(), left = e.clientX - r.left;
    tip.style.left = (left > r.width * 0.6 ? left - tip.offsetWidth - 12 : left + 12) + 'px'; tip.style.top = '8px';
  });
  svg.addEventListener('mouseleave', () => { tip.style.display = 'none'; drag = null; });
  svg.addEventListener('mousedown', e => { drag = evX(e); });
  svg.addEventListener('mouseup', e => {
    if (drag === null) return; const px = evX(e), a = Math.min(drag, px), b = Math.max(drag, px); drag = null;
    if (b - a > 6) { const g = self.geom; const na = g.toT(a), nb = g.toT(b); self.zoom(na, nb, true); } else self.draw();
  });
  svg.addEventListener('dblclick', () => self.zoom(t[0], t[t.length - 1], true));
  self.zoom = (a, b, propagate) => { x0 = a; x1 = b; self.draw(); if (propagate && self.peer) self.peer.zoom(a, b, false); };
  self.draw(); charts.push(self); return self;
}

function table(headers, rows) {
  return '<table><thead><tr>' + headers.map(h => `<th>${h}</th>`).join('') + '</tr></thead><tbody>' + rows.map(r => '<tr>' + r.map(c => c && c.fast ? `<td class="fast" title="Fastest tool of this case">${c.fast}</td>` : `<td>${c}</td>`).join('') + '</tr>').join('') + '</tbody></table>';
}
const mark = ok => ok ? ' <span class="ok">✓</span>' : ' <span class="bad">✗</span>';

function render() {
  const main = document.getElementById('main');
  const toolIds = DATA.tools.map(t => t.id);
  // Overview.
  let ov = '<section><h2>Overview</h2><p class="desc">Max deviation from the expected curve over all grid points, relative to its largest value (✓ within the case tolerance), then solver time and total time of every tool.</p><nav>' + DATA.cases.map(c => `<a href="#case-${c.id}">${c.id}</a>`).join('') + '</nav>';
  const rows = [];
  DATA.cases.forEach(c => c.probes.forEach(p => rows.push([`<a href="#case-${c.id}">${c.id}</a>`, p.name, c.reference, c.tolerance.toExponential(0), ...toolIds.map(t => p.errors[t] === undefined ? (c.errorsText[t] ? '<span class="bad">error</span>' : '–') : fmtE(p.errors[t]) + (p.errors[t] === null ? '' : mark(p.errors[t] <= c.tolerance)))])));
  ov += table(['Case', 'Probe', 'Expected from', 'Tolerance', ...toolIds.map(label)], rows);
  const timeCell = (c, t, k) => (!c.timeCells[t] || c.errorsText[t]) ? '–' : c.fastest[k].includes(t) ? {fast: c.timeCells[t][k]} : c.timeCells[t][k];
  ov += '<h3>Run time</h3><p class="desc">Two times per tool and case, both the median of the repeated runs. <b>Solver time</b> is the numerical work alone as the tool measures it itself; compare it between tools for the kernels. <b>Total time</b> is what a user waits for on the command line (process start, compilation and file output included).</p><p class="hint">' + DATA.fastestNote + '</p>';
  ov += table(['Tool', 'Total time covers', 'Solver time covers'], toolIds.filter(t => DATA.timeScope[t]).map(t => [label(t), DATA.timeScope[t][0], DATA.timeScope[t][1]])).replace('<table>', '<table class="scope">');
  ov += '<h3>Solver time</h3>' + table(['Case', 'Elements', ...toolIds.map(label)], DATA.cases.map(c => [c.id, c.size, ...toolIds.map(t => timeCell(c, t, 'solver'))]));
  ov += '<h3>Total time</h3>' + table(['Case', 'Elements', ...toolIds.map(label)], DATA.cases.map(c => [c.id, c.size, ...toolIds.map(t => timeCell(c, t, 'total'))]));
  main.insertAdjacentHTML('beforeend', ov + '</section>');
  // One section per case.
  DATA.cases.forEach((c, ci) => {
    const sec = document.createElement('section'); sec.id = 'case-' + c.id;
    let h = `<h2>${c.id}</h2><p class="desc">${c.description}</p><p class="hint">Expected curve: ${c.reference === 'analytic' ? 'closed form, independent of every simulator' : 'point-wise median of all simulators (no closed form for this case)'} · tolerance ${c.tolerance.toExponential(0)} × largest expected value · ${c.size} elements</p>`;
    Object.entries(c.errorsText).forEach(([t, e]) => h += `<p class="hint"><span class="bad">${label(t)} failed:</span> ${e.replace(/</g, '&lt;')}</p>`);
    sec.innerHTML = h; main.appendChild(sec);
    c.probes.forEach((p, pi) => {
      sec.insertAdjacentHTML('beforeend', `<h3>${p.name}${p.unit ? ' in ' + p.unit : ''}</h3>`);
      const wrap = document.createElement('div'); wrap.className = 'charts'; sec.appendChild(wrap);
      const a = document.createElement('div'); a.className = 'chart'; a.id = `v${ci}_${pi}`; wrap.appendChild(a);
      const b = document.createElement('div'); b.className = 'chart'; b.id = `d${ci}_${pi}`; wrap.appendChild(b);
      const vals = () => [...Object.entries(p.tools).map(([id, ys]) => ({id, ys})), ...(p.expected ? [{id: 'expected', ys: p.expected}] : [])];
      const devs = () => p.expected ? Object.entries(p.tools).map(([id, ys]) => ({id, ys: ys.map((v, i) => v === null || p.expected[i] === null ? null : v - p.expected[i])})) : [];
      const ca = Chart(a, c.t, vals, `${p.name}${p.unit ? ' / ' + p.unit : ''}`, 300);
      if (p.expected) { const cb = Chart(b, c.t, devs, `deviation${p.unit ? ' / ' + p.unit : ''}`, 170); ca.peer = cb; cb.peer = ca; }
    });
    if (c.checks.length) sec.insertAdjacentHTML('beforeend', '<h3>Closed-form checks</h3>' + table(['Check', 'Expected', 'Allowed ±', ...toolIds.map(label)], c.checks.map(k => [k.name, fmt(k.expected), fmt(k.tol_abs), ...toolIds.map(t => k.values[t] === undefined ? '–' : fmt(k.values[t]) + mark(Math.abs(k.values[t] - k.expected) <= k.tol_abs))])) + c.checks.map(k => `<p class="hint">${k.name}: ${k.source}</p>`).join(''));
    if (c.checkpoints.length) sec.insertAdjacentHTML('beforeend', '<details><summary>Expected vs. simulated at check points (table view)</summary>' + table(['Probe', 't', 'Expected', 'Allowed ±', ...toolIds.map(label)], c.checkpoints.map(k => [k.probe, fmtT(k.t_s), fmt(k.reference), fmt(k.allowed_abs), ...toolIds.map(t => k.values[t] === undefined || k.values[t] === null ? '–' : fmt(k.values[t]) + mark(Math.abs(k.values[t] - k.reference) <= k.allowed_abs))])) + '</details>');
  });
}
toggles(); render();
</script></body></html>
"""
