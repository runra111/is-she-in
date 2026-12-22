"""Train the piping detector. usage: pipe_train.py FOLD|all OUT.pt [steps]
A fold holds out whole YouTube videos of calls AND whole hives of background sound."""
import sys, os, time, numpy as np, torch, torch.nn.functional as F; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pipe_features import *; from pipe_model import Net; from pipe_data import calls, hives, others
from scipy.signal import resample_poly
torch.set_num_threads(4); N = SR * 10 + NFFT - HOP
def band_rms(x):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.sqrt((np.abs(X[(f > 250) & (f < 2800)]) ** 2).sum() * 2) / len(x) + 1e-9
def crop(x, r, n=N):
    if len(x) < n: x = np.tile(x, n // len(x) + 1)
    o = r.integers(0, len(x) - n + 1); return x[o:o + n].copy()
def eq(x, r):
    """random smooth tilt and bumps: phones, microphones and hive walls differ"""
    f = np.linspace(0, 1, len(x) // 2 + 1); g = np.interp(f, np.linspace(0, 1, 7), r.normal(0, 5, 7)); return np.fft.irfft(np.fft.rfft(x) * 10 ** (g / 20), len(x))
def speed(x, r):
    u = int(r.integers(86, 116)); return resample_poly(x, 100, u)
def tone(r):
    """distractors: steady or slowly wandering tones, beeps and hums that are not queens"""
    t = np.arange(N) / SR; k = r.integers(3); f0 = r.uniform(90, 1200)
    if k == 0: ph = 2 * np.pi * f0 * t
    elif k == 1: ph = 2 * np.pi * np.cumsum(f0 * (1 + .2 * np.sin(2 * np.pi * r.uniform(.05, .5) * t))) / SR
    else: ph = 2 * np.pi * r.uniform(700, 2600) * t
    h = r.integers(1, 7); x = sum(np.sin(ph * (i + 1)) / (i + 1) ** r.uniform(.3, 2) for i in range(h))
    if k == 2: x = x * (np.sin(2 * np.pi * r.uniform(.5, 1.2) * t) > r.uniform(.6, .95))
    return x
class Synth:
    def __init__(s, C, H, O, seed): s.C, s.H, s.O, s.r = C, H, O, np.random.default_rng(seed); s.hv = sorted({h['hive'] for h in H}); s.by = {k: [h for h in H if h['hive'] == k] for k in s.hv}; s.vd = sorted({(c['y'], c['video']) for c in C}); s.bv = {k: [c for c in C if (c['y'], c['video']) == k] for k in s.vd}
    def back(s):
        r = s.r; u = r.random()
        if u < .72 or not s.O: x = crop(s.pick(s.by[s.hv[r.integers(len(s.hv))]])['x'], r)
        else: x = crop(s.pick(s.O)['x'], r)
        return eq(x, r)
    def pick(s, l): return l[s.r.integers(len(l))]
    def one(s):
        r = s.r; x = s.back(); y = np.zeros((63, 2), np.float32); b = band_rms(x)
        if r.random() < .25: x = x + tone(r) * b * 10 ** (r.uniform(-15, 5) / 20)
        if r.random() < .15: x = x + (lambda z: z / band_rms(z) * b * 10 ** (r.uniform(-15, 5) / 20))(crop(s.pick(s.O)['x'], r))
        if r.random() < .6:
            for _ in range(1 + (r.random() < .3)):
                vs = [v for v in s.vd if v[0] == int(r.random() < .45)] or s.vd; c = s.pick(s.bv[vs[r.integers(len(vs))]]); z = eq(speed(c['x'], r), r)
                if r.random() < .4 and len(z) > SR * 2: n = int(r.uniform(1.2, len(z) / SR) * SR); o = r.integers(0, len(z) - n + 1); z = z[o:o + n]
                z = z[:N]; m = min(400, len(z) // 4); z[:m] *= np.linspace(0, 1, m); z[-m:] *= np.linspace(1, 0, m); o = r.integers(0, N - len(z) + 1)
                x[o:o + len(z)] += z / band_rms(z) * b * 10 ** (r.uniform(-8, 22) / 20); i, j = int(round((o - 256) / SR / .16)), int(round((o + len(z) - 256) / SR / .16)); y[max(0, i):max(0, j), c['y']] = 1
        return norm(spec(x)[:T]).astype(np.float32), y
def train(C, H, O, steps, seed=0, log=print):
    torch.manual_seed(seed); S = Synth(C, H, O, seed); net = Net(); opt = torch.optim.AdamW(net.parameters(), lr=3e-3, weight_decay=.02); t0 = time.time(); run = []
    for k in range(steps):
        X, Y = zip(*(S.one() for _ in range(24))); X = torch.from_numpy(np.stack(X))[:, None]; Y = torch.from_numpy(np.stack(Y))
        if S.r.random() < .5: a = S.r.integers(0, 54); X[:, :, :, a:a + S.r.integers(2, 10)] = 0                   # hide a band
        for g in opt.param_groups: g['lr'] = 3e-3 * min(1, (k + 1) / 50) * (.5 + .5 * np.cos(np.pi * k / steps)) + 1e-5
        l = F.binary_cross_entropy_with_logits(net(X), Y); opt.zero_grad(); l.backward(); opt.step(); run.append(l.item())
        if (k + 1) % 100 == 0: log(k + 1, round(np.mean(run), 4), f'{time.time() - t0:.0f}s', flush=True); run = []
    return net.eval()
def clean(H): return [h for h in H if not (h['hive'][:2] == 'UB' and h['day'] and '2022-05-15' <= h['day'] <= '2022-07-20')]   # swarm season: real queens may be calling
if __name__ == '__main__':
    k, out = sys.argv[1:3]; steps = int(sys.argv[3]) if len(sys.argv) > 3 else 900; C, H, O = calls(), hives(), others()
    f = lambda L: L if k == 'all' else [r for r in L if r['fold'] != int(k)]
    print('calls', len(f(C)), 'hive recordings', len(clean(f(H))), 'other', len(f(O))); torch.save(train(f(C), clean(f(H)), f(O), steps, 0 if k == 'all' else int(k)).state_dict(), out)
