import { spec, NB } from './dsp.js'; import { Piping } from './model.js'; import { scores, calls, pitch, occlude, hiveLike } from './detect.js';
let net, cfg, S, job = 0; const base = new URL('../model/', import.meta.url);
const ready = (async () => { const [n, c] = await Promise.all([Piping.load(base), fetch(new URL('config.json', base)).then(r => r.json())]); net = n; cfg = c; })();
ready.then(() => postMessage({ type: 'ready', cfg }), e => postMessage({ type: 'error', text: String(e.message || e) }));
onmessage = async ({ data: d }) => {
  try {
    await ready;
    if (d.type === 'analyse') {
      job++; S = spec(d.pcm, p => postMessage({ type: 'progress', id: d.id, p: p * .4 }));
      const P = scores(S, net, p => postMessage({ type: 'progress', id: d.id, p: .4 + p * .6 }));
      const found = calls(P, cfg.threshold); for (const c of found) c.hz = pitch(S, c.from, c.to);
      postMessage({ type: 'result', id: d.id, S: S.slice(), P, found, hive: hiveLike(S, cfg.gate) });
    } else if (d.type === 'why') {
      const me = ++job, out = []; for (const o of occlude(S, net, d.call)) { out.push(o); if (o.done === 1 || out.length % 16 === 0) { postMessage({ type: 'why', id: d.id, cells: out.slice(-16), done: o.done }); await new Promise(r => setTimeout(r)); if (me !== job) return; } }
    } else if (d.type === 'live') { const X = spec(d.pcm), P = scores(X, net); postMessage({ type: 'live', id: d.id, found: calls(P, cfg.threshold) }); }
  } catch (e) { postMessage({ type: 'error', id: d.id, text: String(e.message || e) }); }
};
