// The piping network, run in plain JavaScript: 4 strided 2-D convolutions, then 3 temporal ones.
export class Piping {
  constructor(head, bin) {
    this.L = head.layers.map(l => {
      const n = l.shape.reduce((a, b) => a * b, 1), w = new Float32Array(n);
      for (let i = 0; i < n; i++) w[i] = bin[l.off + i] * l.scale;
      return { ...l, w, b: Float32Array.from(l.bias) };
    });
  }
  static async load(base) {
    const get = async f => { const r = await fetch(new URL(f, base)); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r; };
    const [h, b] = await Promise.all([get('piping.json').then(r => r.json()), get('piping.bin').then(r => r.arrayBuffer())]);
    return new Piping(h, new Int16Array(b));
  }
  /** x: Float32Array [500 * 64] -> Float32Array [63 * 2], probability of toot and quack every 160 ms */
  run(x) {
    let C = 1, H = 500, W = 64, a = x;                                   // a is [C][H][W]
    for (const l of this.L) {
      if (l.kind === 'conv2d') { [a, C, H, W] = conv2d(a, C, H, W, l); continue; }
      if (W > 1) {                                                       // flatten channels x frequency, keep time
        const f = new Float32Array(C * W * H);
        for (let c = 0; c < C; c++) for (let h = 0; h < H; h++) for (let w = 0; w < W; w++) f[(c * W + w) * H + h] = a[(c * H + h) * W + w];
        a = f; C *= W; W = 1;
      }
      a = conv1d(a, C, H, l); C = l.shape[0];
    }
    const o = new Float32Array(H * 2);
    for (let h = 0; h < H; h++) for (let k = 0; k < 2; k++) o[h * 2 + k] = 1 / (1 + Math.exp(-a[k * H + h]));
    return o;
  }
}
function conv2d(a, C, H, W, l) {
  const [O] = l.shape, [sh, sw] = l.stride, h2 = Math.floor((H - 1) / sh) + 1, w2 = Math.floor((W - 1) / sw) + 1, out = new Float32Array(O * h2 * w2), row = new Float32Array(w2);
  for (let o = 0; o < O; o++) for (let y = 0; y < h2; y++) {
    row.fill(l.b[o]);
    for (let c = 0; c < C; c++) for (let i = 0; i < 3; i++) {
      const yy = y * sh + i - 1; if (yy < 0 || yy >= H) continue;
      const k = (o * C + c) * 9 + i * 3, w0 = l.w[k], w1 = l.w[k + 1], w2_ = l.w[k + 2], b = (c * H + yy) * W;
      for (let x = 0; x < w2; x++) { const m = x * sw; row[x] += (m > 0 ? a[b + m - 1] * w0 : 0) + a[b + m] * w1 + (m + 1 < W ? a[b + m + 1] * w2_ : 0); }
    }
    const q = (o * h2 + y) * w2; for (let x = 0; x < w2; x++) out[q + x] = row[x] > 0 ? row[x] : 0;
  }
  return [out, O, h2, w2];
}
function conv1d(a, C, H, l) {
  const [O, , K] = l.shape, p = K >> 1, out = new Float32Array(O * H);
  for (let o = 0; o < O; o++) for (let h = 0; h < H; h++) {
    let s = l.b[o];
    for (let c = 0; c < C; c++) for (let k = 0; k < K; k++) { const t = h + k - p; if (t >= 0 && t < H) s += a[c * H + t] * l.w[(o * C + c) * K + k]; }
    out[o * H + h] = l.last || s > 0 ? s : 0;
  }
  return out;
}
