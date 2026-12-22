import { spec, norm, NB, HOP, SR, T, bandHz } from './dsp.js';
import { decode, to8k, health, Recorder, Player, context } from './audio.js';
import { Flat } from './flat.js'; import { ROWS } from './rows.js'; import { words, steps, sources, drawProof } from './copy.js';
const $ = s => document.getElementById(s), COL = .1;                         // one comb column is 100 ms
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches, fmt = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const S = { id: 0, res: null, page: -1, cols: 72, why: null, cfg: null, live: null };
let comb, worker, examples = [];

/* ---------- comb ---------- */
async function makeComb() {
  const cv = $('c3'), forced = new URLSearchParams(location.search).get('view');
  try {
    if (forced === 'flat') throw 0; const t = document.createElement('canvas').getContext('webgl2'); if (!t) throw 0; t.getExtension('WEBGL_lose_context')?.loseContext();
    const { Comb } = await import('./comb.js'); comb = new Comb(cv, { reduced }); comb.lost = flat;
  } catch { flat(); return; }
  layout();
}
function flat() { $('c3').hidden = true; $('c2').hidden = false; comb = new Flat($('c2')); layout(); S.page = -1; paint(); }
function layout() {
  if (!comb) return; const w = $('comb').clientWidth, cols = w < 520 ? 30 : w < 900 ? 48 : 72;
  if (cols !== comb.cols) { S.cols = cols; comb.build(cols); S.page = -1; } else comb.size(); if (S.res) { S.page = -1; paint(); strip(); }
}
/** comb cells for the page starting at t0 seconds */
function cells(R, t0) {
  const n = S.cols * ROWS, lv = new Float32Array(n), cap = new Float32Array(n), kind = new Uint8Array(n), nf = R.S.length / NB, f0 = Math.round(t0 * SR / HOP), k = COL * SR / HOP;
  const c = Math.max(0, Math.min(Math.max(0, nf - T), Math.round(f0 + S.cols * k / 2 - T / 2))), X = norm(R.S, c);
  for (let x = 0; x < S.cols; x++) for (let y = 0; y < ROWS; y++) {
    const b0 = Math.floor(y * NB / ROWS), b1 = Math.max(b0 + 1, Math.floor((y + 1) * NB / ROWS)); let v = 0;
    for (let b = b0; b < b1; b++) { let s = 0, m = 0; for (let j = 0; j < k; j++) { const f = f0 + Math.round(x * k) + j - c; if (f >= 0 && f < T && c + f < nf) { s += X[f * NB + b]; m++; } } if (m) v = Math.max(v, s / m); }
    const i = y * S.cols + x, t = t0 + (x + .5) * COL; lv[i] = Math.max(0, Math.min(1, v / 1.9));
    const call = R.found?.find(e => t >= e.from && t <= e.to);
    if (call && v > .95) { let w = 1; if (S.why && S.why.call === call) w = weight(t, bandHz((b0 + b1 - 1) / 2)); if (w > .12) { cap[i] = Math.min(1, .35 + w * .65); kind[i] = call.kind === 'toot' ? 1 : 2; } }
  }
  return { lv, cap, kind };
}
const weight = (t, hz) => { const w = S.why, c = w.cells.find(c => t >= c.from && t < c.to && hz >= c.lo - 21 && hz <= c.hi + 21); return c ? Math.max(0, c.drop) / w.max : 0; };
function paint() {
  if (!comb || !S.res) return; const t = player.time, len = S.cols * COL, page = S.live ? 0 : Math.min(Math.floor(t / len), Math.floor(Math.max(0, S.res.dur - .01) / len));
  if (page !== S.page) { S.page = page; const { lv, cap, kind } = cells(S.res, page * len); comb.set(lv, cap, kind); strip(); }
  comb.playhead(player.playing ? (t - page * len) / COL - .5 : -1);
}
/* ---------- timeline ---------- */
function strip() {
  const c = $('strip'), R = S.res; if (!R) return; const w = c.clientWidth, h = c.clientHeight, d = Math.min(devicePixelRatio, 2); c.width = w * d; c.height = h * d; const g = c.getContext('2d'); g.scale(d, d); const nf = R.S.length / NB, n = Math.floor(w / 3), v = [];
  for (let i = 0; i < n; i++) { const a = Math.floor(i * nf / n), b = Math.max(a + 1, Math.floor((i + 1) * nf / n)); let s = 0, m = 0; for (let t = a; t < b; t += Math.max(1, Math.floor((b - a) / 12))) { for (let k = 4; k < 40; k += 3) s += R.S[t * NB + k]; m += 12; } v.push(s / m); }
  const lo = Math.min(...v), hi = Math.max(...v, lo + 8), len = S.cols * COL; g.fillStyle = 'rgba(252,251,246,.62)'; const x0 = S.page * len / R.dur * w; g.fillRect(x0, 0, Math.min(w, len / R.dur * w), h); g.fillStyle = '#48695f';
  v.forEach((q, i) => { const k = 3 + (q - lo) / (hi - lo) * (h - 22); g.fillRect(i * 3, h - k, 2, k); });
  $('marks').innerHTML = R.found.map(e => `<b class="${e.kind}" style="left:${e.from / R.dur * 100}%;width:${(Math.min(e.to, R.dur) - e.from) / R.dur * 100}%"></b>`).join('');
}
const icon = p => $('playicon').setAttribute('d', p ? 'M6 4h4v16H6zM14 4h4v16h-4z' : 'M7 4v16l13-8z');
const player = new Player(() => { icon(false); tick(); });
function tick() { const t = player.time; $('seek').value = t; $('seek').setAttribute('aria-valuetext', `${fmt(t)} of ${fmt(S.res?.dur || 0)}`); $('clock').textContent = `${fmt(t)} / ${fmt(S.res?.dur || 0)}`; paint(); $('play').setAttribute('aria-label', player.playing ? 'Pause' : 'Play'); icon(player.playing); if (player.playing) requestAnimationFrame(tick); }
const play = (a, b) => player.play(a, b).then(tick);

/* ---------- analysis ---------- */
function busy(text, p) { $('busy').hidden = text == null; if (text != null) { $('busytext').textContent = text; $('bar').style.width = `${Math.round((p || 0) * 100)}%`; } }
function say(h, p) { $('verdict').textContent = h; $('meaning').textContent = p; }
async function analyse(buffer, meta) {
  const id = ++S.id; player.stop(); S.why = null; busy('Reading the recording', 0); const pcm = await to8k(buffer); if (id !== S.id) return; S.pending = { buffer, meta, health: health(buffer), dur: Math.min(buffer.duration, pcm.length / SR) }; worker.postMessage({ type: 'analyse', id, pcm }, [pcm.buffer]);
}
function show(R) {
  S.res = R; S.page = -1; S.why = null; S.sel = null; player.load(R.buffer); player.gain = Math.min(12, Math.max(1, 10 ** ((-24 - R.health.rms) / 20))); $('seek').max = R.dur; busy(null); $('source').innerHTML = `<span>${R.meta.credit || ''}</span>`;
  const v = words(R, S.cfg); R.verdict = v; say(v.h, v.p); document.body.dataset.verdict = v.code; $('steps').innerHTML = steps(v.code); list(R); $('why').innerHTML = R.found.length ? `<canvas id="close" role="img" aria-label="Close-up of the call: time from left to right, pitch from bottom to top"></canvas><div id="whytext" aria-live="polite"></div>` : `<p>${v.why}</p>`;
  if (R.found.length) { player.pos = Math.max(0, Math.floor(R.found[0].from / (S.cols * COL)) * S.cols * COL); }
  tick(); strip(); if (R.found.length) closeup(strongest());
}
function list(R) {
  const name = { toot: 'Toot', quack: 'Quack' };
  $('list').innerHTML = R.found.length ? R.found.slice(0, 40).map((e, i) => `<div class="call"><button type="button" data-i="${i}" aria-label="Play ${name[e.kind]} at ${fmt(e.from)}"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M7 4v16l13-8z" fill="currentColor"/></svg></button><strong>${name[e.kind]}</strong><p><span class="t">${fmt(e.from)} to ${fmt(e.to)}</span>${e.hz ? `, about ${e.hz} Hz` : ''}. ${S.cfg.rarity(e.score)}</p></div>`).join('') + (R.found.length > 40 ? `<p>${R.found.length - 40} more calls are marked on the timeline.</p>` : '') + `<button id="whybtn" class="plain" type="button" style="margin-top:22px">Show which cells decided it</button>` : `<p style="font-size:22px">${R.verdict.list}</p>`;
}
$('list').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.id === 'whybtn') return why(); const c = S.res.found[+b.dataset.i]; S.sel = c; if (S.why && S.why.call !== c) why(); closeup(c); play(Math.max(0, c.from - .3), c.to + .4); if (innerWidth < 900) $('comb').scrollIntoView({ block: 'center' }); });
/** a flat close-up of one call with real axes; outlined patches are the ones the answer rests on */
function closeup(call) {
  const c = $('close'), R = S.res; if (!c || !R) return; const w = c.clientWidth, h = c.clientHeight, d = Math.min(devicePixelRatio, 2), nf = R.S.length / NB; if (!w) return; c.width = w * d; c.height = h * d; const g = c.getContext('2d'); g.scale(d, d);
  const mid = (call.from + call.to) / 2, len = Math.min(9.6, Math.max(4, call.to - call.from + 1.6)), t0 = Math.max(0, Math.min(R.dur - len, mid - len / 2)), L = 68, B = 26, pw = w - L, ph = h - B, c0 = Math.max(0, Math.min(Math.max(0, nf - T), Math.round(mid * SR / HOP - T / 2))), X = norm(R.S, c0), n = Math.round(len * SR / HOP), im = new ImageData(n, NB);
  for (let i = 0; i < n; i++) for (let b = 0; b < NB; b++) { const f = Math.round(t0 * SR / HOP) + i - c0, v = f >= 0 && f < T && f + c0 < nf ? Math.max(0, Math.min(1, X[f * NB + b] / 2.4)) : 0, o = ((NB - 1 - b) * n + i) * 4; im.data[o] = 233 - 143 * v; im.data[o + 1] = 207 - 180 * v; im.data[o + 2] = 147 - 139 * v; im.data[o + 3] = 255; }
  const k = document.createElement('canvas'); k.width = n; k.height = NB; k.getContext('2d').putImageData(im, 0, 0); g.drawImage(k, L, 0, pw, ph);
  const lo = bandHz(0), hi = bandHz(NB - 1), y = f => ph - (f - lo) / (hi - lo) * ph, x = t => L + (t - t0) / len * pw; g.fillStyle = '#12261f'; g.font = '15px "Familjen Grotesk", sans-serif'; g.textAlign = 'right'; g.textBaseline = 'middle';
  for (const f of [500, 1000, 1500, 2000, 2500]) { g.fillText(`${f} Hz`, L - 6, y(f)); } g.textAlign = 'center'; g.textBaseline = 'alphabetic'; for (let t = Math.ceil(t0); t < t0 + len - .3; t += 2) if (x(t) > L + 14) g.fillText(fmt(t), x(t), h - 6);
  const box = S.why?.call === call ? S.why : null; if (!box) return; g.strokeStyle = '#fcfbf6'; for (const q of box.cells) { const v = q.drop / box.max; if (v < .15) continue; g.lineWidth = 1 + v * 3; g.strokeRect(x(q.from) + 1, y(q.hi + 21) + 1, x(q.to) - x(q.from) - 2, y(q.lo - 21) - y(q.hi + 21) - 2); }
}
const strongest = () => S.sel && S.res.found.includes(S.sel) ? S.sel : S.res.found.reduce((a, b) => b.score > a.score ? b : a);
function why() {
  if (S.why) { S.why = null; $('whybtn').textContent = 'Show which cells decided it'; $('whybtn').setAttribute('aria-pressed', false); $('whytext').innerHTML = ''; S.page = -1; paint(); closeup(strongest()); return; }
  const call = strongest(); S.why = { call, cells: [], max: 1 }; $('whybtn').setAttribute('aria-pressed', true); $('whybtn').textContent = 'Show the whole call again'; $('whytext').innerHTML = '<p>Hiding one patch of sound at a time and asking the model again…</p>'; player.stop(); player.pos = call.from; tick(); worker.postMessage({ type: 'why', id: S.id, call });
}
function whyDone() {
  const w = S.why, by = {}; let tot = 0; for (const c of w.cells) { const d = Math.max(0, c.drop); (by[c.band] ||= { lo: c.lo, hi: c.hi, d: 0 }).d += d; tot += d; }
  const top = Object.values(by).sort((a, b) => b.d - a.d).slice(0, 3).sort((a, b) => a.lo - b.lo), share = top.reduce((a, b) => a + b.d, 0) / (tot || 1);
  $('whytext').innerHTML = `<p>The outlined patches are the ones the answer for this ${w.call.kind} rests on. Each patch was hidden in turn, and the score fell most without these.</p><p>${Math.round(share * 100)}% of that evidence lies in three bands: ${top.map(b => `${Math.round(b.lo / 10) * 10} to ${Math.round(b.hi / 10) * 10} Hz`).join(', ')}.</p>`;
}
function onmessage({ data: d }) {
  if (d.type === 'ready') { S.cfg = d.cfg; S.cfg.rarity = rarity; S.ready?.(); return; }
  if (d.type === 'error') { busy(null); say('The analysis stopped', `${d.text}. Reload the page, or try another recording.`); return; }
  if (d.type === 'live') { if (S.live && d.found.length) say(d.found.at(-1).kind === 'toot' ? 'That was a toot' : 'That was a quack', 'Keep the phone still and keep recording. The full answer comes when you stop.'); return; }
  if (d.id !== S.id) return;
  if (d.type === 'progress') busy('Listening for calls', d.p);
  if (d.type === 'result') show({ ...S.pending, S: d.S, P: d.P, found: d.found.filter(e => e.from < S.pending.dur).map(e => ({ ...e, to: Math.min(e.to, S.pending.dur) })), hive: d.hive });
  if (d.type === 'why' && S.why) { S.why.cells.push(...d.cells); S.why.max = Math.max(.05, ...S.why.cells.map(c => c.drop)); S.page = -1; paint(); closeup(S.why.call); if (d.done === 1) whyDone(); }
}
function rarity(s) { const r = S.cfg.false_per_hour.filter(x => s >= x[0]).at(-1); if (!r) return ''; return r[1] === 0 ? `Nothing in ${S.cfg.test_hours} hours of hive sound without known calls scored this high.` : `Ordinary hive sound scores this high about ${r[1]} times an hour.`; }

/* ---------- input ---------- */
async function openFile(f) { if (!f) return; if (f.size > 400e6) return say('That file is too large', 'Open a recording under 400 MB, or a shorter part of it.'); S.id++; busy('Reading the file', 0); try { const b = await decode(await f.arrayBuffer()); $('example').value = ''; await analyse(b, { name: f.name, credit: '' }); } catch (e) { busy(null); say('That file could not be opened', e.message); } }
$('open').onclick = () => $('file').click(); $('file').onchange = e => { openFile(e.target.files[0]); e.target.value = ''; };
let depth = 0; const over = o => { $('comb').classList.toggle('over', o); $('drop').hidden = !o; };
addEventListener('dragenter', e => { e.preventDefault(); if (depth++ === 0) over(true); }); addEventListener('dragleave', () => { if (--depth <= 0) { depth = 0; over(false); } }); addEventListener('dragover', e => e.preventDefault()); addEventListener('drop', e => { e.preventDefault(); depth = 0; over(false); openFile(e.dataTransfer.files[0]); });
async function example(id) {
  const x = examples.find(e => e.id === id); if (!x) return; S.id++; busy('Loading the example', 0);
  try { const r = await fetch(new URL(`../audio/${x.file}`, import.meta.url)); if (!r.ok) throw new Error(); await analyse(await decode(await r.arrayBuffer()), { name: x.name, credit: x.credit }); } catch { busy(null); say('The example could not be loaded', 'Check the connection and choose it again. Recording and opening files still work.'); }
}
$('example').onchange = e => example(e.target.value);
const rec = new Recorder();
$('rec').onclick = async () => {
  const b = $('rec'); if (S.live) { clearInterval(S.live.timer); rec.stop(); S.live = null; b.classList.remove('on'); b.lastElementChild.textContent = 'Record a hive'; const buf = rec.buffer(); if (buf) await analyse(buf, { name: 'Your recording', credit: rec.processed ? 'This phone kept its voice processing on, which can remove hive sound.' : '' }); return; }
  try { player.stop(); await rec.start(() => { }); } catch (e) { return say('Recording did not start', e.message); }
  S.id++; busy(null); b.classList.add('on'); b.lastElementChild.textContent = 'Stop and analyse'; say('Recording 0:00', 'Hold the phone still against the hive wall or just inside the entrance. Aim for two minutes or more.'); let n = 0;
  S.live = { timer: setInterval(async () => {
    const buf = rec.buffer(S.cols * COL + .1); if (!buf || !S.live) return; const s = rec.seconds; if (!/^That/.test($('verdict').textContent) || n % 6 === 0) $('verdict').textContent = `Recording ${fmt(s)}`; $('clock').textContent = fmt(s);
    const pcm = await to8k(buf); if (!S.live) return; const R = { S: spec(pcm), found: [], dur: S.cols * COL }; if (R.S.length) { const { lv, cap, kind } = cells(R, 0); comb?.set(lv, cap, kind); }
    if (++n % 4 === 0 && s > 10) { const p = await to8k(rec.buffer(10.1)); worker.postMessage({ type: 'live', id: S.id, pcm: p }, [p.buffer]); } if (s > 1200) b.click();
  }, 500) };
};
$('play').onclick = () => { if (!S.res) return; if (player.playing) { player.stop(); tick(); } else play(); };
$('seek').oninput = e => { const p = player.playing; player.stop(); player.pos = +e.target.value; if (p) play(); else tick(); };
$('cut').onchange = e => { player.cut = e.target.checked; if (player.playing) play(player.time); };
$('comb').onclick = e => { if (!S.res || S.live || !comb) return; const h = comb.pick(e); if (!h) return; const t = Math.min(S.res.dur - .05, Math.max(0, (S.page * S.cols + h.col) * COL)); play(t); };
addEventListener('resize', layout); new ResizeObserver(() => { if (S.res) { strip(); if (S.res.found.length) closeup(strongest()); } }).observe($('strip'));
document.addEventListener('visibilitychange', () => { if (document.hidden && player.playing) { player.stop(); tick(); } });

if ('serviceWorker' in navigator && !new URLSearchParams(location.search).has('nosw')) addEventListener('load', () => navigator.serviceWorker.register(new URL('../../sw.js', import.meta.url)).catch(() => { }));

/* ---------- start ---------- */
(async () => {
  worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }); worker.onmessage = onmessage; worker.onerror = () => { busy(null); say('The model did not load', 'Check the connection and reload the page.'); };
  const got = new Promise(r => { S.ready = r; }); $('steps').innerHTML = steps('none'); $('sources').innerHTML = sources();
  const data = async f => (await fetch(new URL(f, import.meta.url))).json();
  const [ex, ev] = await Promise.all([data('../audio/examples.json').catch(() => []), data('../data/eval.json').catch(() => null), makeComb()]); examples = ex; if (ev) drawProof($('proof'), ev);
  $('example').innerHTML = '<option value="">Your own recording</option>' + ex.filter(e => !e.only_ref).map(e => `<option value="${e.id}">${e.name}</option>`).join('');
  $('refs').innerHTML = ex.filter(e => e.ref).map(e => `<li><button type="button" data-ref="${e.id}" aria-label="Play ${e.name}"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M7 4v16l13-8z" fill="currentColor"/></svg></button><div>${e.name}<small>${e.credit}</small></div></li>`).join('');
  let au; $('refs').onclick = e => { const b = e.target.closest('button'); if (!b) return; const x = ex.find(q => q.id === b.dataset.ref); if (au && !au.paused && au.dataset.id === x.id) { au.pause(); return; } au?.pause(); player.stop(); tick(); au = new Audio(new URL(`../audio/${x.file}`, import.meta.url)); au.dataset.id = x.id; au.play(); };
  await got; if (ex.length) { $('example').value = ex[0].id; await example(ex[0].id); } else say('Ready', 'Record a hive or open a recording.');
})();
