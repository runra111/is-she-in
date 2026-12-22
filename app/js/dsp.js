// Audio -> spectrogram for the piping model. Mirrors train/pipe_features.py (see tests/unit.mjs).
export const SR = 8000, NFFT = 512, HOP = 160, NB = 64, F0 = 150, F1 = 2800, T = 500;
const W = (F1 - F0) / (NB - 1);
export const bandHz = i => F0 + i * W;
const win = Float64Array.from({ length: NFFT }, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / NFFT));
const bank = Array.from({ length: NB }, (_, b) => {
  const o = []; let s = 0;
  for (let k = 0; k <= NFFT / 2; k++) { const w = 1 - Math.abs(k * SR / NFFT - bandHz(b)) / W; if (w > 0) { o.push([k, w]); s += w; } }
  return o.map(([k, w]) => [k, w / s]);
});
const rev = new Uint16Array(NFFT), cos = new Float64Array(NFFT / 2), sin = new Float64Array(NFFT / 2);
for (let i = 0; i < NFFT; i++) { let r = 0; for (let j = 0, x = i; j < 9; j++, x >>= 1) r = r << 1 | x & 1; rev[i] = r; }
for (let i = 0; i < NFFT / 2; i++) { cos[i] = Math.cos(2 * Math.PI * i / NFFT); sin[i] = -Math.sin(2 * Math.PI * i / NFFT); }
const re = new Float64Array(NFFT), im = new Float64Array(NFFT), pw = new Float64Array(NFFT / 2 + 1);
function fft() {
  for (let n = 2; n <= NFFT; n <<= 1) {
    const h = n >> 1, st = NFFT / n;
    for (let i = 0; i < NFFT; i += n) for (let j = 0; j < h; j++) {
      const a = i + j, b = a + h, c = cos[j * st], s = sin[j * st], x = re[b] * c - im[b] * s, y = re[b] * s + im[b] * c;
      re[b] = re[a] - x; im[b] = im[a] - y; re[a] += x; im[a] += y;
    }
  }
}
/** one 64 ms frame starting at sample `at` -> NB values in dB, written into out[o..] */
export function frame(x, at, out, o = 0) {
  for (let i = 0; i < NFFT; i++) { re[rev[i]] = (x[at + i] || 0) * win[i]; im[i] = 0; }
  fft();
  for (let k = 0; k <= NFFT / 2; k++) pw[k] = re[k] * re[k] + im[k] * im[k];
  for (let b = 0; b < NB; b++) { let s = 0; for (const [k, w] of bank[b]) s += pw[k] * w; out[o + b] = 10 * Math.log10(s + 1e-9); }
}
export const frames = n => Math.max(0, 1 + Math.floor((n - NFFT) / HOP));
export function spec(x, onProgress) {
  const n = frames(x.length), S = new Float32Array(n * NB);
  for (let t = 0; t < n; t++) { frame(x, t * HOP, S, t * NB); if (onProgress && t % 2000 === 0) onProgress(t / n); }
  return S;
}
/** subtract each band's 30th percentile over the window, scale and clip */
export function norm(S, t0, n = T) {
  const X = new Float32Array(n * NB), col = new Float32Array(n), total = S.length / NB;
  for (let b = 0; b < NB; b++) {
    for (let t = 0; t < n; t++) col[t] = t0 + t < total && t0 + t >= 0 ? S[(t0 + t) * NB + b] : -90;
    const q = Float32Array.from(col).sort()[Math.floor(.3 * n)];
    for (let t = 0; t < n; t++) X[t * NB + b] = Math.max(-1, Math.min(4, (col[t] - q) / 10));
  }
  return X;
}
