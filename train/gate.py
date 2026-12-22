"""'Does this resemble a hive at all?' Linear check on average spectrum shape and its movement (64 + 64 numbers).
Writes data/gate.json (weights) and data/eval_gate.json (held-out errors)."""
import sys, json, numpy as np; sys.path.insert(0, 'train')
from pipe_features import *; from pipe_data import hives, others
from sklearn.linear_model import LogisticRegression
def profile(x): S = spec(x); m = S.mean(0); return np.r_[m - m.mean(), S.std(0)]
r = np.random.default_rng(0); X = []; y = []; g = []; proj = []; n = 20 * SR
def add(x, lab, grp, pr, k):
    for i in np.linspace(0, max(0, len(x) - n), k).astype(int):
        X.append(profile(x[i:i + n])); y.append(lab); g.append(grp); proj.append(pr)
for h in hives(): add(h['x'], 1, h['hive'], h['hive'][:2], 4)
O = others()
for o in O: add(o['x'], 0, o['id'].split('_')[0], o['kind'], 4 if o['kind'] == 'noise' else 3)
for i in range(60):                                                       # wind on a bare microphone: low rumble with gusts (synthetic)
    e = np.cumsum(r.normal(0, 1, n)); e -= np.convolve(e, np.ones(800) / 800, 'same'); gust = np.interp(np.arange(n), np.linspace(0, n, 40), np.abs(r.normal(0, 1, 40)) + .1); X.append(profile(e * gust / np.abs(e).max() * .3 + r.normal(0, 1e-4, n))); y.append(0); g.append(f'wind{i % 5}'); proj.append('wind')
X, y, g, proj = np.array(X), np.array(y), np.array(g), np.array(proj); print(len(y), y.mean(), {p: int((proj == p).sum()) for p in set(proj)})
def fit(tr):
    m, s = X[tr].mean(0), X[tr].std(0) + 1.5; w = np.zeros(tr.sum())
    for q in set(proj[tr]): k = proj[tr] == q; w[k] = 1 / k.sum() / len({p for p in set(proj[tr]) if y[tr][proj[tr] == p][0] == y[tr][k][0]})
    c = LogisticRegression(C=.02, max_iter=3000).fit((X[tr] - m) / s, y[tr], sample_weight=w * tr.sum() / 2); return m, s, c
out = {}
for name, grp in (('unseen hive or place', g), ('unseen project or kind', proj)):
    p = np.zeros(len(y))
    for q in np.unique(grp): te = grp == q; m, s, c = fit(~te); p[te] = c.predict_proba((X[te] - m) / s)[:, 1]
    out[name] = {}
    for th in (.2, .3, .5): out[name][th] = {q: round(float((p[proj == q] < th).mean()), 3) for q in sorted(set(proj))}
    print(name, out[name])
m, s, c = fit(np.ones(len(y), bool)); json.dump(dict(threshold=.3, bias=float(c.intercept_[0]), w=[round(float(v), 5) for v in c.coef_[0]], mean=[round(float(v), 4) for v in m], sd=[round(float(v), 4) for v in s]), open('data/gate.json', 'w')); json.dump(out, open('data/eval_gate.json', 'w'), indent=1)
