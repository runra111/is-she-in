// The same comb drawn flat, for browsers without WebGL.
import { ROWS } from './rows.js';
export class Flat {
  constructor(c) { this.c = c; this.cols = 0; this.head = -1; }
  build(cols) { this.cols = cols; this.lv = new Float32Array(cols * ROWS); this.cap = new Float32Array(cols * ROWS); this.kind = new Uint8Array(cols * ROWS); this.size(); }
  size() { const w = this.c.clientWidth, h = this.c.clientHeight, d = Math.min(devicePixelRatio, 2); if (!w) return; this.c.width = w * d; this.c.height = h * d; this.w = w; this.h = h; this.d = d; this.r = Math.min(w * .92 / ((this.cols + .5) * 1.732), h * .84 / (ROWS * 1.5 + .5)); this.draw(); }
  set(a, b, k) { this.lv.set(a); this.cap.set(b); this.kind.set(k); this.draw(); }
  playhead(h) { if (h !== this.head) { this.head = h; this.draw(); } }
  o() { const r = this.r; return [(this.w - (this.cols - .5) * 1.732 * r) / 2, (this.h + (ROWS - 1) * 1.5 * r) / 2]; }
  draw() {
    const g = this.c.getContext('2d'), r = this.r, [x0, y0] = this.o(); g.setTransform(this.d, 0, 0, this.d, 0, 0); g.clearRect(0, 0, this.w, this.h); const p = r * 2.2, W = this.cols * 1.732 * r, H = ROWS * 1.5 * r;
    g.fillStyle = '#b98a57'; g.fillRect(x0 - p, y0 - H + r * .4 - p * .6, W + p * 1.6, H + p * 1.6); g.fillStyle = '#e9cf93'; g.fillRect(x0 - r, y0 - H + r * .4, W + r * .4, H + r * .6);
    for (let i = 0; i < this.lv.length; i++) { const x = i % this.cols, y = i / this.cols | 0, cx = x0 + (x + (y & 1) / 2) * 1.732 * r, cy = y0 - y * 1.5 * r, l = this.lv[i], c = this.cap[i]; g.beginPath(); for (let k = 0; k < 6; k++) { const a = Math.PI / 6 + k * Math.PI / 3; g.lineTo(cx + r * .86 * Math.cos(a), cy + r * .86 * Math.sin(a)); } g.fillStyle = c > .02 ? this.kind[i] === 2 ? '#9c2718' : '#fcfbf6' : `rgb(${240 - 150 * l},${207 - 180 * l},${134 - 126 * l})`; g.fill(); if (this.head >= 0 && Math.abs(x - this.head) < .6) { g.strokeStyle = '#12261f'; g.lineWidth = 1.5; g.stroke(); } }
  }
  pick(e) { const b = this.c.getBoundingClientRect(), [x0, y0] = this.o(), row = Math.round((y0 - (e.clientY - b.top)) / (1.5 * this.r)); if (row < 0 || row >= ROWS) return null; const col = Math.round((e.clientX - b.left - x0) / (1.732 * this.r) - (row & 1) / 2); return col < 0 || col >= this.cols ? null : { col, row }; }
}
