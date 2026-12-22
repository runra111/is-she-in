import json, numpy as np, warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC; from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier; from sklearn.metrics import roc_auc_score
import sys, os; sys.path.insert(0, 'train'); from features import *
R = json.load(open('data/index.json')); Z = np.load('data/rec.npz'); W = int(10 * SR / HOP)
F = {k: [] for k in ('mean', 'shape', 'std', 'mod', 'all')}; y = []; hive = []; proj = []; rid = []; day = []
for i, r in enumerate(R):
    L = Z[r['id']]; mask = np.zeros(len(L), bool)
    for a, b in r['nobee']: mask[int(a * SR / HOP):int(b * SR / HOP) + 1] = True
    n = 0; order = np.linspace(0, len(L) - W, min(12, max(1, len(L) // W))).astype(int)
    for s in order:
        if mask[s:s + W].mean() > .2: continue
        w = L[s:s + W]; m = w.mean(0); sh = m - m.mean(); sd = w.std(0); d = w - w.mean(0)
        M = np.abs(np.fft.rfft(d * np.hanning(len(d))[:, None], axis=0)) ** 2; fr = np.fft.rfftfreq(len(d), HOP / SR)
        mb = np.array([M[(fr >= a) & (fr < b)].mean(0) for a, b in ((.1, .5), (.5, 1), (1, 2), (2, 4), (4, 8), (8, 15.7))]); mb = np.log(mb / mb.sum(0) + 1e-6).reshape(6, -1, 4).mean(-1).ravel()
        F['mean'].append(m); F['shape'].append(sh); F['std'].append(sd); F['mod'].append(mb); F['all'].append(np.r_[sh, sd, mb])
        y.append(r['queen']); hive.append(r['hive']); proj.append(r['project']); rid.append(i); day.append(str(r['day']) + r['hive'])
y = 1 - np.array(y); hive = np.array(hive); proj = np.array(proj); rid = np.array(rid); day = np.array(day); print(len(y), y.mean())
def cv(X, g, mk):
    p = np.full(len(y), np.nan)
    for h in np.unique(g):
        te = g == h; tr = ~te; w = np.zeros(len(y))
        for hh in np.unique(hive[tr]):
            for c in (0, 1):
                k = tr & (hive == hh) & (y == c)
                if k.any(): w[k] = 1 / k.sum()
        for c in (0, 1): w[tr & (y == c)] /= w[tr & (y == c)].sum()
        w *= len(y)
        m = mk(); m.fit(X[tr], y[tr], **{m.steps[-1][0] + '__sample_weight': w[tr]}); p[te] = m.predict_proba(X[te])[:, 1]
    P = np.array([p[rid == i].mean() for i in np.unique(rid)]); Y = np.array([y[rid == i][0] for i in np.unique(rid)]); H = np.array([hive[rid == i][0] for i in np.unique(rid)])
    wi = [roc_auc_score(Y[H == h], P[H == h]) for h in np.unique(H) if len(set(Y[H == h])) == 2]
    return roc_auc_score(Y, P), np.mean(wi), [(h, round(roc_auc_score(Y[H == h], P[H == h]), 2)) for h in np.unique(H) if len(set(Y[H == h])) == 2]
lr = lambda: make_pipeline(StandardScaler(), LogisticRegression(C=.05, max_iter=2000)); rf = lambda: make_pipeline(StandardScaler(), ExtraTreesClassifier(300, min_samples_leaf=5, n_jobs=4))
rnd = np.random.default_rng(0).integers(0, 5, len(y))
if __name__ == '__main__':
    for k, X in F.items():
        X = np.array(X)
        for n, mk in (('lr', lr), ('et', rf)):
            print(k, n, 'random %.2f' % cv(X, rnd, mk)[0], 'hive-out %.2f within %.2f' % cv(X, hive, mk)[:2], cv(X, hive, mk)[2], 'project-out %.2f' % cv(X, proj, mk)[0], flush=True)
