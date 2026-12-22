"""Held-out evaluation: calls from unseen videos, false alarms on unseen hives, against a tonal-peak baseline. Writes app/data/eval.json"""
import sys, os, json, numpy as np, torch; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pipe_features import *; from pipe_model import Net; from pipe_data import calls, hives, others; from pipe_train import band_rms, crop, clean, N
from sklearn.metrics import roc_auc_score
torch.set_num_threads(4)
if __name__ == '__main__': C, H, O = calls(), hives(), others()
def nets(k): n = Net(); n.load_state_dict(torch.load(f'data/f_{k}.pt', weights_only=True)); return n.eval()
M = {k: nets(k) for k in range(5)} if __name__ == '__main__' else {}; STEP = 6 * SR                     # 10 s windows every 6 s, keep the middle
def windows(x):
    if len(x) < N: x = np.r_[x, np.zeros(N - len(x), np.float32)]
    s = list(range(0, len(x) - N + 1, STEP)); e = (len(x) - N) // 1280 * 1280; s += [e] if e > s[-1] else []; return s, np.stack([norm(spec(x[i:i + N])[:T]) for i in s]).astype(np.float32)
def run(net, x):
    s, W = windows(x)
    with torch.no_grad(): p = np.concatenate([torch.sigmoid(net(torch.from_numpy(W[i:i + 64])[:, None])).numpy() for i in range(0, len(W), 64)])
    L = max(1, int(np.ceil(len(x) / SR / .16))); acc = np.zeros((L + 70, 2)); w = np.zeros(L + 70); tri = np.minimum(np.arange(1, 64), np.arange(63, 0, -1)) / 32
    for i, q in zip(s, p): o = int(round(i / SR / .16)); acc[o:o + 63] += q * tri[:, None]; w[o:o + 63] += tri
    return (acc / np.maximum(w, 1e-6)[:, None])[:L]
def score(P, k=5):
    """a call must hold for about 0.8 s: moving average over 5 steps"""
    if len(P) < k: P = np.r_[P, np.zeros((k - len(P), 2))]
    return np.stack([np.convolve(P[:, j], np.ones(k) / k, 'valid') for j in (0, 1)], 1)
def events(P, th, gap=12):
    on = np.flatnonzero(score(P).max(1) >= th); return 0 if not len(on) else 1 + int((np.diff(on) > gap).sum())
def base(x):
    """baseline: strongest spectral peak between 300 and 550 Hz over its surroundings, held for 0.8 s"""
    S = spec(x); a = (CENT > 280) & (CENT < 560); d = S[:, a].max(1) - np.median(S, 1); k = 40; return np.convolve(d - np.percentile(d, 30), np.ones(k) / k, 'valid')
if __name__ == '__main__':
    r = np.random.default_rng(7); NEG = []; R = {'neg': [], 'clips': [], 'snr': {}}
    for h in clean(H): P = run(M[h['fold']], h['x']); NEG.append((h, P)); 
    hours = sum(len(h['x']) for h, _ in NEG) / SR / 3600
    for o in O: P = run(M[o['fold']], o['x']); R['neg'].append((o['id'], o['kind'], len(o['x']) / SR, float(score(P).max()), P))
    neg10 = [score(P[i:i + 63]).max() for _, P in NEG for i in range(0, len(P) - 62, 63)]
    byf = {k: [h for h, _ in NEG if h['fold'] == k] for k in range(5)}; nb10 = []
    for h, _ in NEG:
        for i in range(0, len(h['x']) - N, SR * 10): nb10.append(base(h['x'][i:i + N]).max())
    print('negative hours', round(hours, 2), 'windows', len(neg10))
    for snr in (-6, 0, 6, 12, 20):
        pos = []; pb = []; yt = []
        for c in C:
            for t in range(4):
                z = c['x'][:N].copy(); m = min(400, len(z) // 4); z[:m] *= np.linspace(0, 1, m); z[-m:] *= np.linspace(1, 0, m); b = crop(byf[c['fold']][r.integers(len(byf[c['fold']]))]['x'], r); o = r.integers(0, N - len(z) + 1)
                b[o:o + len(z)] += z / band_rms(z) * band_rms(b) * 10 ** (snr / 20); P = run(M[c['fold']], b); s = score(P); pos.append(s.max()); pb.append(base(b).max()); i = int(o / SR / .16); q = P[i:i + max(3, int(len(z) / SR / .16))].mean(0); yt.append((c['y'], int(q[1] > q[0]), c['id']))
        R['snr'][snr] = (np.array(pos), np.array(pb), yt)
    def th_at(neg, per_h): return float(np.quantile(neg, 1 - per_h / 360))
    out = dict(hours=round(hours, 2), hives=len({h['hive'] for h, _ in NEG}), rows=[])
    for snr, (p, b, yt) in R['snr'].items():
        a = lambda q, n: roc_auc_score(np.r_[np.ones(len(q)), np.zeros(len(n))], np.r_[q, n]); acc = np.mean([u == v for u, v, _ in yt]); row = dict(snr=snr, auc=a(p, neg10), auc_base=a(b, nb10), acc_type=acc)
        for fa in (.5, 1, 2): row[f'recall_fa{fa}'] = float((p >= th_at(neg10, fa)).mean()); row[f'base_fa{fa}'] = float((b >= th_at(nb10, fa)).mean())
        out['rows'].append(row); print({k: round(float(v), 3) for k, v in row.items()})
    print('thresholds', {fa: round(th_at(neg10, fa), 3) for fa in (.5, 1, 2, 5)})
    for th in (.5, .6, .7, .8, .9):
        e = [(h['hive'], events(P, th)) for h, P in NEG]; print(th, 'false events per hour', round(sum(v for _, v in e) / hours, 2), 'hives', sorted({k for k, v in e if v}), 'speech/noise', [(a, round(s, 2)) for a, k, d, s, P in R['neg'] if s >= th], 'recall', {s: round(float((v[0] >= th).mean()), 2) for s, v in R['snr'].items()})
    import pickle; pickle.dump(dict(R=R, NEG=[(h['id'], h['hive'], h['day'], P) for h, P in NEG], neg10=neg10, nb10=nb10), open('data/eval_raw.pkl', 'wb')); json.dump(out, open('data/eval_piping.json', 'w'), indent=1)
