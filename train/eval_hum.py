"""Can the ordinary hum tell queenright from queenless? Raw audio (NU-Hive, OSBH, UrBAN) and 93 logged colonies (MSPB 2.0). Writes data/eval_hum.json"""
import json, sys, warnings; warnings.filterwarnings('ignore'); sys.path.insert(0, 'train')
import numpy as np, explore as E
from sklearn.metrics import roc_auc_score
X = np.array(E.F['all']); y, hive, rid = E.y, E.hive, E.rid; out = {'raw': {}, 'mspb': {}}
def run(g, mk):
    p = np.full(len(y), np.nan)
    for h in np.unique(g):
        te = g == h; tr = ~te; w = np.zeros(len(y))
        for hh in np.unique(hive[tr]):
            for c in (0, 1):
                k = tr & (hive == hh) & (y == c)
                if k.any(): w[k] = 1 / k.sum()
        for c in (0, 1): w[tr & (y == c)] /= w[tr & (y == c)].sum()
        m = mk(); m.fit(X[tr], y[tr], **{m.steps[-1][0] + '__sample_weight': w[tr] * len(y)}); p[te] = m.predict_proba(X[te])[:, 1]
    u = np.unique(rid); P = np.array([p[rid == i].mean() for i in u]); Y = np.array([y[rid == i][0] for i in u]); H = np.array([hive[rid == i][0] for i in u]); r = np.random.default_rng(0); hs = np.unique(H); b = []
    for _ in range(400):
        i = np.concatenate([np.flatnonzero(H == h) for h in r.choice(hs, len(hs))])
        if len(set(Y[i])) == 2: b.append(roc_auc_score(Y[i], P[i]))
    return dict(auc=float(roc_auc_score(Y, P)), ci=[float(v) for v in np.percentile(b, [2.5, 97.5])], recordings=len(u), queenless=int(Y.sum()), hives=len(hs))
for n, mk in (('trees', E.rf), ('linear', E.lr)):
    out['raw'][n] = dict(random=run(E.rnd, mk), hive=run(hive, mk), project=run(E.proj, mk)); print(n, json.dumps(out['raw'][n]))
import pandas as pd, eval_mspb as M
T = M.T; V = M.variants(T); k0 = (T.part == 'night').values
for v in ('alone', 'neighbours', 'own past', 'both'):
    k = k0 & np.isfinite(V[v]).all(1); x = V[v][k]; yy = T.state.values[k]; g = T.colony.values[k]; col = np.unique(g); f = dict(zip(col, np.random.default_rng(1).permutation(len(col)) % 10)); fo = np.array([f[a] for a in g]); out['mspb'][v] = dict(n=len(yy), events=int(yy.sum()), colonies=len(col), event_colonies=len(set(g[yy == 1])))
    for nm, mk in (('trees', M.et), ('linear', M.lr)):
        p = np.zeros(len(yy))
        for q in range(10): m = mk(); m.fit(x[fo != q], yy[fo != q]); p[fo == q] = m.predict_proba(x[fo == q])[:, 1]
        out['mspb'][v][nm] = dict(auc=float(roc_auc_score(yy, p)), ci=[float(a) for a in M.boot(yy, p, g)])
    print(v, out['mspb'][v])
json.dump(out, open('data/eval_hum.json', 'w'), indent=1)
