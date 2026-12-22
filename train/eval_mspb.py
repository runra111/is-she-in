import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
from sklearn.ensemble import ExtraTreesClassifier; from sklearn.metrics import roc_auc_score, average_precision_score
T = pd.read_pickle('data/mspb_table.pkl'); HZ = [c for c in T if c.startswith('hz_')]
def variants(T):
    X = T[HZ].values.copy(); V = {}
    sh = X - X.mean(1, keepdims=True); V['alone'] = sh; V['alone+level'] = X
    nb = np.full_like(X, np.nan); own = nb.copy(); both = nb.copy()
    for i, r in enumerate(T.itertuples()):
        m = ((T.season == r.season) & (T.apiary == r.apiary) & (abs((pd.to_datetime(T.date) - pd.Timestamp(r.date)).dt.days) <= 1) & (T.part == r.part) & (T.colony != r.colony)).values
        if m.sum() >= 4: nb[i] = X[i] - np.median(X[m], 0)
    for i, r in enumerate(T.itertuples()):
        m = ((T.colony == r.colony) & (T.part == r.part) & (T.state == 0) & (T.date < r.date)).values
        if m.sum() >= 1: own[i] = X[i] - X[m].mean(0); both[i] = nb[i] - np.nanmean(nb[m], 0)
    V['neighbours'] = nb; V['own past'] = own; V['both'] = both
    return V
def boot(y, p, g, n=300):
    r = np.random.default_rng(0); u = np.unique(g); o = []
    ix = {k: np.flatnonzero(g == k) for k in u}
    for _ in range(n):
        i = np.concatenate([ix[k] for k in r.choice(u, len(u))])
        if len(set(y[i])) == 2: o.append(roc_auc_score(y[i], p[i]))
    return np.percentile(o, [2.5, 97.5]).round(2)
lr = lambda: make_pipeline(StandardScaler(), LogisticRegression(C=.03, class_weight='balanced', max_iter=3000)); et = lambda: ExtraTreesClassifier(400, min_samples_leaf=4, class_weight='balanced_subsample', n_jobs=4, random_state=0)
if __name__ == '__main__':
    V = variants(T)
    for part in ('night', 'day'):
        k0 = (T.part == part).values
        for n, X in V.items():
            k = k0 & np.isfinite(X).all(1); x = X[k]; y = T.state.values[k]; g = T.colony.values[k]; col = np.unique(g); rng = np.random.default_rng(1); f = dict(zip(col, rng.permutation(len(col)) % 10)); fg = np.array([f[a] for a in g]); fr = rng.permutation(len(y)) % 10
            res = []
            for nm, mk in (('lr', lr), ('et', et)):
                for sp, fo in (('random', fr), ('colony', fg)):
                    p = np.zeros(len(y))
                    for q in range(10): m = mk(); m.fit(x[fo != q], y[fo != q]); p[fo == q] = m.predict_proba(x[fo == q])[:, 1]
                    res.append(f'{nm}/{sp} {roc_auc_score(y, p):.2f}' + (f' {boot(y, p, g)} AP {average_precision_score(y, p):.2f}' if sp == 'colony' else ''))
            d = np.sqrt((StandardScaler().fit_transform(x) ** 2).mean(1)); print(part, n, len(y), int(y.sum()), len(set(g[y == 1])), *res, f'| distance only {roc_auc_score(y, d):.2f}', flush=True)
        t = T[k0]; print('  baseline temperature', round(roc_auc_score(t.state, -t.temperature.fillna(t.temperature.median())), 2), 'level', round(roc_auc_score(t.state, t[HZ].mean(1)), 2))
