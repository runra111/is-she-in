import { test } from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { spec, norm, NB, SR, T } from '../app/js/dsp.js'; import { Piping } from '../app/js/model.js';
import { scores, calls, smooth, pitch, occlude, hiveLike, starts, at } from '../app/js/detect.js'; import { words, steps } from '../app/js/copy.js';
const root = new URL('../', import.meta.url), json = f => JSON.parse(fs.readFileSync(new URL(f, root))), i16 = f => new Int16Array(new Uint8Array(fs.readFileSync(new URL(f, root))).buffer);
const P = json('tests/parity.json'), cfg = json('app/model/config.json'), toot = Float32Array.from(i16('tests/toot.i16'), v => v / 32768), net = new Piping(json('app/model/piping.json'), i16('app/model/piping.bin'));
const pad = x => { const y = new Float32Array(SR * 10 + 512); y.set(x.subarray(0, y.length)); return y; };
test('spectrogram matches the Python one used in training', () => {
  const S = spec(toot.subarray(0, 8000)); assert.equal(S.length / NB, P.spec.length);
  let m = 0; P.spec.forEach((r, t) => r.forEach((v, b) => { m = Math.max(m, Math.abs(v - S[t * NB + b])); })); assert.ok(m < .01, `max difference ${m} dB`);
});
test('the JavaScript network gives the same answers as PyTorch', () => {
  const y = net.run(norm(spec(pad(toot)), 0)); let m = 0; P.probs.forEach((r, t) => r.forEach((v, k) => { m = Math.max(m, Math.abs(v - y[t * 2 + k])); })); assert.equal(P.probs.length * 2, y.length); assert.ok(m < .02, `max difference ${m}`);
});
test('finds the toot in a recording that was never in training, and its pitch', () => {
  const S = spec(toot), f = calls(scores(S, net), cfg.threshold); assert.ok(f.length >= 1); assert.ok(f.every(e => e.kind === 'toot')); const hz = pitch(S, f[0].from, f[0].to); assert.ok(hz > 350 && hz < 520, `${hz} Hz`);
});
test('silence and white noise hold no calls', () => {
  let s = 1; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647 - .5; for (const x of [new Float32Array(SR * 12), Float32Array.from({ length: SR * 12 }, rnd)]) assert.equal(calls(scores(spec(x), net), cfg.threshold).length, 0);
});
test('a click is not a call; two kinds stay apart; close runs of one kind join', () => {
  const mk = f => { const P = new Float32Array(200); for (const [a, b, k] of f) for (let i = a; i < b; i++) P[i * 2 + k] = 1; return P; };
  assert.equal(calls(mk([[20, 22, 0]]), .6).length, 0); assert.deepEqual(calls(mk([[10, 25, 0], [50, 65, 1]]), .6).map(e => e.kind), ['toot', 'quack']); assert.equal(calls(mk([[10, 20, 0], [24, 34, 0]]), .6).length, 1);
  const e = calls(mk([[10, 25, 0]]), .6)[0]; assert.ok(Math.abs(e.from - at(10)) < .4 && Math.abs(e.to - at(24)) < .4);
});
test('windows cover any length', () => { for (const n of [1, 499, 500, 501, 5000]) { const s = starts(n); assert.equal(s[0], 0); assert.ok(s.at(-1) + T > n - 8); } });
test('hiding part of the picture reports a fall for every patch', () => { const S = spec(toot), c = calls(scores(S, net), cfg.threshold)[0], o = [...occlude(S, net, c, 8, 4)]; assert.equal(o.length, 32); assert.equal(o.at(-1).done, 1); assert.ok(Math.max(...o.map(x => x.drop)) > 0); });
test('the wording never claims a missing queen', () => {
  const base = { dur: 120, hive: 1, health: { rms: -30, clip: 0 }, found: [] }, t = { kind: 'toot' }, q = { kind: 'quack' }, w = o => words({ ...base, ...o }, cfg);
  assert.equal(w({}).code, 'none'); assert.equal(w({}).h, 'Cannot tell'); assert.equal(w({ found: [t] }).code, 'toot'); assert.equal(w({ found: [q] }).code, 'quack'); assert.equal(w({ found: [t, q] }).code, 'both'); assert.equal(w({ hive: 0 }).code, 'odd'); assert.equal(w({ health: { rms: -90, clip: 0 } }).code, 'silent'); assert.equal(w({ health: { rms: -10, clip: .2 } }).code, 'clip');
  assert.equal(w({ found: [t], hive: 0 }).code, 'maybe'); for (const c of ['none', 'odd', 'silent', 'clip', 'toot', 'quack', 'both']) assert.match(steps(c), /https:/);
});
test('every file the offline cache lists exists, and the published numbers are present', () => {
  const list = [...fs.readFileSync(new URL('sw.js', root), 'utf8').match(/FILES = \[(.*?)\]/s)[1].matchAll(/'([^']+)'/g)].map(m => m[1]).filter(f => f !== './'); assert.ok(list.length > 15); for (const f of list) assert.ok(fs.existsSync(new URL(f, root)), f);
  const e = json('app/data/eval.json'); assert.equal(e.piping.clips, 44); assert.equal(e.piping.threshold, cfg.threshold); assert.ok(e.hum.raw.hive.auc < .7);
});
