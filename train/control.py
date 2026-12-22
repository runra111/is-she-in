"""Is it the call, or just the paste? Paste sound without a call the same way and count how often the held-out networks still fire.
hive: a piece of another hive. shaped: noise with the call clip's spectrum smoothed over 400 Hz, so the same microphone and codec colour but no notes."""
import sys, json, numpy as np; sys.path.insert(0, 'train'); import pipe_eval as E; from pipe_eval import *
C, H = calls(), clean(hives()); M = {k: nets(k) for k in range(5)}; r = np.random.default_rng(11); by = {k: [h for h in H if h['fold'] == k] for k in range(5)}; th = json.load(open('app/data/eval.json', encoding='utf8'))['piping']['threshold']; out = {}
def shaped(z, hz=400):
    k = int(hz * len(z) / SR) | 1; return np.fft.irfft(np.sqrt(np.convolve(np.abs(np.fft.rfft(z)) ** 2, np.ones(k) / k, 'same')) * np.exp(2j * np.pi * r.random(len(z) // 2 + 1)), len(z)).astype(np.float32)
for kind in ('hive', 'shaped'):
    for snr in (6, 20):
        s = []
        for c in C:
            for _ in range(2):
                z = c['x'][:N].copy()
                if kind == 'hive': z = crop(by[c['fold']][r.integers(len(by[c['fold']]))]['x'], r)[:len(z)].copy()
                if kind == 'shaped': z = shaped(z)
                m = min(400, len(z) // 4); z[:m] *= np.linspace(0, 1, m); z[-m:] *= np.linspace(1, 0, m); b = crop(by[c['fold']][r.integers(len(by[c['fold']]))]['x'], r).copy(); o = r.integers(0, N - len(z) + 1)
                if kind != 'nothing': b[o:o + len(z)] += z / band_rms(z) * band_rms(b) * 10 ** (snr / 20)
                s.append(score(run(M[c['fold']], b)).max() >= th)
        out[f'{kind} {snr}'] = float(np.mean(s)); print(kind, snr, round(np.mean(s), 3), flush=True)
json.dump(out, open('data/eval_control.json', 'w'), indent=1)
import pickle; R = pickle.load(open('data/eval_raw.pkl', 'rb'))['R']['snr']; q = [(y[1], p >= th) for s, (p, b, yt) in R.items() for p, y in zip(p, yt) if y[2][0] == 'q']; f = [k for k, d in q if d]; print('quacks found', len(f), 'called quack', sum(f))
import collections; print(collections.Counter((c['video'], c['id'][0]) for c in C))
