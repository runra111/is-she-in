// From spectrogram to calls: sliding 10 s windows, overlap-added scores, runs above the threshold.
import { T, NB, HOP, NFFT, SR, norm, bandHz } from './dsp.js';
export const STEP = .16, HOPW = 300;                                        // one score every 160 ms; a window every 6 s
export const at = i => i * STEP + NFFT / 2 / SR;                            // score index -> seconds
const tri = Float32Array.from({ length: 63 }, (_, i) => Math.min(i + 1, 63 - i) / 32);
/** window starts; the last one is pulled back so that it ends with the recording */
export function starts(nf) { const o = [0], last = Math.floor((nf - T) / 8) * 8; while (o.at(-1) < last) o.push(Math.min(last, o.at(-1) + HOPW)); return o; }
/** A recording under 10 s is mirrored to fill the window. Padding it with silence would add an edge the network could mistake for something. */
export function fill(S) {
  const n = S.length / NB; if (n >= T || n < 2) return S; const o = new Float32Array(T * NB);
  for (let t = 0; t < T; t++) { const k = t % (2 * n - 2), i = k < n ? k : 2 * n - 2 - k; o.set(S.subarray(i * NB, i * NB + NB), t * NB); } return o;
}
export function scores(S, net, onProgress) {
  const nf = S.length / NB, L = Math.ceil(nf / 8); S = fill(S);
  const P = new Float32Array(L * 2), w = new Float32Array(L), st = starts(nf);
  st.forEach((s, k) => {
    const p = net.run(norm(S, s)), o = Math.round(s / 8);
    for (let i = 0; i < 63 && o + i < L; i++) { P[(o + i) * 2] += p[i * 2] * tri[i]; P[(o + i) * 2 + 1] += p[i * 2 + 1] * tri[i]; w[o + i] += tri[i]; }
    onProgress?.((k + 1) / st.length);
  });
  for (let i = 0; i < L; i++) { const q = w[i] || 1; P[i * 2] /= q; P[i * 2 + 1] /= q; }
  return P;
}
/** mean over 5 steps (0.8 s): a call has to hold, a click does not count */
export function smooth(P) {
  const L = P.length / 2, Q = new Float32Array(L * 2);
  for (let i = 0; i < L; i++) for (let k = 0; k < 2; k++) { let s = 0; for (let j = -2; j <= 2; j++) if (i + j >= 0 && i + j < L) s += P[(i + j) * 2 + k]; Q[i * 2 + k] = s / 5; }
  return Q;
}
export function calls(P, th, gap = 8) {
  const Q = smooth(P), L = Q.length / 2, out = []; let e = null;
  for (let i = 0; i < L; i++) {
    const k = Q[i * 2] >= Q[i * 2 + 1] ? 0 : 1, v = Q[i * 2 + k];
    if (v < th) continue;
    if (e && e.k === k && i - e.b <= gap) { e.b = i; e.score = Math.max(e.score, v); } else { e = { k, a: i, b: i, score: v }; out.push(e); }
  }
  for (const e of out) {                                                   // the edges of a call reach as far as half the threshold
    while (e.a > 0 && P[(e.a - 1) * 2 + e.k] > th / 2 && !out.some(o => o !== e && o.b === e.a - 1)) e.a--;
    while (e.b < L - 1 && P[(e.b + 1) * 2 + e.k] > th / 2 && !out.some(o => o !== e && o.a === e.b + 1)) e.b++;
  }
  return out.map(e => ({ kind: e.k ? 'quack' : 'toot', from: Math.max(0, at(e.a) - .12), to: at(e.b) + .12, score: e.score }));
}
/** pitch of the call: the fundamental whose harmonics carry most energy above the background */
export function pitch(S, from, to) {
  const nf = S.length / NB, a = Math.max(0, Math.floor(from * SR / HOP)), b = Math.min(nf, Math.ceil(to * SR / HOP)); if (b - a < 5) return null;
  const c = Math.max(0, Math.min(nf - T, Math.round((a + b) / 2 - T / 2))), X = norm(S, c), m = new Float64Array(NB);
  for (let t = a; t < b; t++) for (let k = 0; k < NB; k++) m[k] += Math.max(0, X[Math.max(0, Math.min(T - 1, t - c)) * NB + k] || 0);
  const v = f => { const x = (f - bandHz(0)) / (bandHz(1) - bandHz(0)), i = Math.floor(x); return i < 0 || i >= NB - 1 ? 0 : m[i] * (1 - x + i) + m[i + 1] * (x - i); };
  let best = 0, f0 = 0; for (let f = 250; f <= 600; f += 5) { let s = 0, n = 0; for (let h = 1; h * f < 2750 && h < 7; h++) { s += v(h * f) - v((h - .5) * f); n++; } if (s / n > best) { best = s / n; f0 = f; } }
  return f0 || null;
}
/** Hide one block of the picture at a time and see how far the score of this call falls. */
export function* occlude(S, net, call, bands = 16, parts = 12) {
  S = fill(S);
  const nf = S.length / NB, k = call.kind === 'toot' ? 0 : 1, mid = (call.from + call.to) / 2, c = Math.max(0, Math.min(Math.max(0, nf - T), Math.round(mid * SR / HOP - T / 2))), X = norm(S, c);
  const i0 = Math.max(0, Math.floor((call.from - at(0)) / STEP - c / 8)), i1 = Math.min(62, Math.ceil((call.to - at(0)) / STEP - c / 8)), f0 = Math.max(0, i0 * 8), f1 = Math.min(T, i1 * 8 + 8);
  const val = p => { let s = 0; for (let i = i0; i <= i1; i++) s += Math.log((p[i * 2 + k] + 1e-4) / (1 - p[i * 2 + k] + 1e-4)); return s / (i1 - i0 + 1); };
  const full = val(net.run(X)), h = NB / bands;
  for (let p = 0; p < parts; p++) for (let b = 0; b < bands; b++) {
    const a0 = Math.round(f0 + (f1 - f0) * p / parts), a1 = Math.round(f0 + (f1 - f0) * (p + 1) / parts), Y = X.slice();
    for (let t = a0; t < a1; t++) for (let j = 0; j < h; j++) Y[t * NB + b * h + j] = 0;
    yield { from: (c + a0) * HOP / SR, to: (c + a1) * HOP / SR, lo: bandHz(b * h), hi: bandHz(b * h + h - 1), band: b, part: p, drop: full - val(net.run(Y)), done: (p * bands + b + 1) / (parts * bands) };
  }
}
/** Average spectrum shape and its movement: used to ask whether this resembles a hive at all. */
export function profile(S) {
  const nf = S.length / NB, m = new Float64Array(NB), v = new Float64Array(NB);
  for (let t = 0; t < nf; t++) for (let b = 0; b < NB; b++) { const x = S[t * NB + b]; m[b] += x; v[b] += x * x; }
  const out = new Float64Array(NB * 2); let avg = 0; for (let b = 0; b < NB; b++) { m[b] /= nf; avg += m[b] / NB; }
  for (let b = 0; b < NB; b++) { out[b] = m[b] - avg; out[NB + b] = Math.sqrt(Math.max(0, v[b] / nf - m[b] * m[b])); }
  return out;
}
/** 0..1, the middle value over 20 s pieces, so one gust does not decide */
export function hiveLike(S, gate) {
  const n = 1000 * NB, k = Math.max(1, Math.floor(S.length / n)), out = [];
  for (let i = 0; i < k; i++) { const f = profile(k === 1 ? S : S.subarray(i * n, i * n + n)); let z = gate.bias; for (let j = 0; j < f.length; j++) z += (f[j] - gate.mean[j]) / gate.sd[j] * gate.w[j]; out.push(z); }
  out.sort((a, b) => a - b); return 1 / (1 + Math.exp(-out[k >> 1]));
}
