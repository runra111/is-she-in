// Getting sound in and out: decoding, 8 kHz mono for the model, microphone, playback.
import { SR } from './dsp.js';
let ctx; export const context = () => (ctx ||= new (window.AudioContext || window.webkitAudioContext)());
export const MAX_S = 20 * 60;
export async function decode(buf) {
  let a; try { a = await context().decodeAudioData(buf); } catch { throw new Error('This browser cannot read that file as audio. Try WAV, MP3 or M4A.'); }
  if (!a.length) throw new Error('That file holds no sound.');
  return a;
}
export async function to8k(a) {
  const n = Math.max(1, Math.ceil(Math.min(a.duration, MAX_S) * SR)), o = new OfflineAudioContext(1, n, SR), s = o.createBufferSource(); s.buffer = a; s.connect(o.destination); s.start(); return (await o.startRendering()).getChannelData(0).slice();
}
/** share of samples pinned at full scale, and the overall level in dB */
export function health(a) {
  const x = a.getChannelData(0); let peak = 0, sum = 0, clip = 0; for (let i = 0; i < x.length; i++) { const v = Math.abs(x[i]); if (v > peak) peak = v; sum += v * v; }
  if (peak > .5) for (let i = 1; i < x.length; i++) if (Math.abs(x[i]) > peak * .995 && Math.abs(x[i - 1]) > peak * .995) clip++;
  return { rms: 10 * Math.log10(sum / x.length + 1e-12), clip: clip / x.length };
}
const WORKLET = `registerProcessor('tap',class extends AudioWorkletProcessor{process(i){const c=i[0][0];if(c)this.port.postMessage(c.slice());return true}})`;
export class Recorder {
  async start(onData) {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('Recording needs a secure (https) page and a microphone. You can open a recording instead.');
    // phone voice processing would remove exactly the sound we want
    try { this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1 } }); }
    catch (e) { throw new Error(e.name === 'NotAllowedError' ? 'The microphone is blocked for this page. Allow it in the browser settings, or open a recording instead.' : 'No microphone was found. You can open a recording instead.'); }
    const c = context(); await c.resume(); this.chunks = []; this.rate = c.sampleRate; this.src = c.createMediaStreamSource(this.stream);
    const u = URL.createObjectURL(new Blob([WORKLET], { type: 'text/javascript' })); await c.audioWorklet.addModule(u); URL.revokeObjectURL(u);
    this.node = new AudioWorkletNode(c, 'tap'); this.node.port.onmessage = e => { this.chunks.push(e.data); onData(e.data); }; this.src.connect(this.node); this.n0 = c.currentTime;
    const t = this.stream.getAudioTracks()[0].getSettings?.() || {}; this.processed = !!(t.noiseSuppression || t.autoGainControl);
  }
  get seconds() { return this.chunks ? this.chunks.reduce((a, c) => a + c.length, 0) / this.rate : 0; }
  buffer(last = Infinity) {
    let n = 0, i = this.chunks.length; while (i > 0 && n < last * this.rate) n += this.chunks[--i].length;
    if (!n) return null; const b = context().createBuffer(1, n, this.rate), d = b.getChannelData(0); let o = 0; for (; i < this.chunks.length; i++) { d.set(this.chunks[i], o); o += this.chunks[i].length; } return b;
  }
  stop() { this.src?.disconnect(); this.node?.disconnect(); this.stream?.getTracks().forEach(t => t.stop()); }
}
export class Player {
  constructor(onEnd) { this.onEnd = onEnd; this.pos = 0; this.cut = false; }
  load(b) { this.stop(); this.b = b; this.pos = 0; }
  get playing() { return !!this.s; }
  get time() { return this.s ? Math.min(this.end, this.pos + context().currentTime - this.t0) : this.pos; }
  async play(from = this.pos, to = Infinity) {
    this.stop(); const c = context(); await c.resume(); if (from >= this.b.duration - .02) from = 0; const s = c.createBufferSource(), g = c.createGain(); s.buffer = this.b; let n = s;
    if (this.cut) for (let i = 0; i < 2; i++) { const f = c.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = 330; n.connect(f); n = f; }
    g.gain.value = this.gain || 1; n.connect(g).connect(c.destination); this.end = Math.min(to, this.b.duration); s.start(0, from, this.end - from); this.pos = from; this.t0 = c.currentTime; this.s = s; s.onended = () => { if (this.s === s) { this.pos = this.end; this.s = null; this.onEnd(); } };
  }
  stop() { if (this.s) { this.pos = this.time; const s = this.s; this.s = null; s.onended = null; try { s.stop(); } catch { } } }
}
