import { test } from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { spec, norm, NB, SR, frames, HOP } from '../app/js/dsp.js'; import { Piping } from '../app/js/model.js';
const root = new URL('../', import.meta.url), P = JSON.parse(fs.readFileSync(new URL('tests/parity.json', root)));
test('spectrogram matches the Python one used in training', () => {
  const S = spec(Float32Array.from(P.pcm, v => v / 32768)); assert.equal(S.length / NB, P.spec.length);
  let m = 0; P.spec.forEach((r, t) => r.forEach((v, b) => { m = Math.max(m, Math.abs(v - S[t * NB + b])); })); assert.ok(m < .01, `max difference ${m} dB`);
});
const net = new Piping(JSON.parse(fs.readFileSync(new URL('app/model/piping.json', root))), new Int16Array(new Uint8Array(fs.readFileSync(new URL('app/model/piping.bin', root))).buffer));
