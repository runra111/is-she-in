"""Train the piping detector. usage: pipe_train.py FOLD|all OUT.pt [steps]
A fold holds out whole YouTube videos of calls AND whole hives of background sound."""
from scipy.fft import next_fast_len
import sys, os, time, numpy as np, torch, torch.nn.functional as F; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pipe_features import *; from pipe_model import Net; from pipe_data import calls, hives, others
from scipy.signal import resample_poly
torch.set_num_threads(2); N = SR * 10 + NFFT - HOP
def band_rms(x):
    m = next_fast_len(len(x), True); X = np.fft.rfft(x, m); f = np.fft.rfftfreq(m, 1 / SR); return np.sqrt((np.abs(X[(f > 250) & (f < 2800)]) ** 2).sum() * 2 / m / len(x)) + 1e-9
def crop(x, r, n=N):
    if len(x) < n: x = np.tile(x, n // len(x) + 1)
    o = r.integers(0, len(x) - n + 1); return x[o:o + n].copy()
def eq(x, r):
    """random smooth tilt and bumps: phones, microphones and hive walls differ"""
    m = next_fast_len(len(x), True); f = np.linspace(0, 1, m // 2 + 1); g = np.interp(f, np.linspace(0, 1, 7), r.normal(0, 5, 7)); return np.fft.irfft(np.fft.rfft(x, m) * 10 ** (g / 20), m)[:len(x)]
def speed(x, r):
    u = int(r.integers(86, 116)); return resample_poly(x, 100, u)
def stack(f0, amp, r):
    """a harmonic tone with the given pitch track and loudness track"""
    ph = 2 * np.pi * np.cumsum(f0) / SR; h = r.integers(2, 13); dec = r.uniform(.2, 1.6); x = np.zeros(len(f0))
    for i in range(1, h + 1):
        if f0.max() * i < 3600: x += np.sin(ph * i + r.uniform(0, 6)) * i ** -dec * r.uniform(.3, 1)
    return x * amp
def tone(r):
    """sounds with a pitch that are not queens: engines passing, horns, steady hums, beeps"""
    t = np.arange(N) / SR; k = r.integers(4); x = np.zeros(N)
    if k == 0:                                                            # engine or siren: long, pitch wanders, fades in and out
        f0 = r.uniform(80, 700) * np.exp(np.interp(t, np.linspace(0, 10, 9), np.cumsum(r.normal(0, r.uniform(.01, .09), 9)))); c, w = r.uniform(0, 10), r.uniform(.8, 4); x = stack(f0, np.exp(-((t - c) / w) ** 2), r)
    elif k == 1:                                                          # car horn: two flat tones, one to three presses
        f = r.uniform(300, 520); o = r.uniform(0, 8); g = np.zeros(N)
        for _ in range(r.integers(1, 4)): d = r.uniform(.12, 1.2); g[(t >= o) & (t < o + d)] = 1; o += d + r.uniform(.1, .6)
        g = np.convolve(g, np.ones(160) / 160, 'same'); x = stack(np.full(N, f), g, r) + stack(np.full(N, f * r.uniform(1.18, 1.3)), g, r)
    elif k == 2: x = stack(np.full(N, r.uniform(80, 900)), 1, r)          # fans and pumps
    else: x = np.sin(2 * np.pi * r.uniform(700, 2600) * t) * (np.sin(2 * np.pi * r.uniform(.4, 1.2) * t) > r.uniform(.6, .95))
    return x
def glitch(x, r):
    """recorder faults: drop-outs and sudden changes of gain"""
    for _ in range(r.integers(1, 5)): a = r.integers(0, N); b = a + int(r.uniform(.05, 1.5) * SR); x[a:b] *= r.choice([0, .05, 6, 15])
    return x
def shaped(z, r, hz=400):
    """noise with the colour of z but none of its notes"""
    k = int(hz * len(z) / SR) | 1; q = np.r_[0, np.cumsum(np.abs(np.fft.rfft(z)) ** 2)]; i = np.arange(len(q) - 1); m = np.sqrt((q[np.minimum(i + k // 2 + 1, len(i))] - q[np.maximum(i - k // 2, 0)]) / k); return np.fft.irfft(m * np.exp(2j * np.pi * r.random(len(m))), len(z)).astype(np.float32)
def fade(z): z = z.copy(); m = min(400, len(z) // 4); z[:m] *= np.linspace(0, 1, m); z[-m:] *= np.linspace(1, 0, m); return z
class Synth:
    def __init__(s, C, H, O, seed): s.C, s.H, s.O, s.r = C, H, O, np.random.default_rng(seed); s.hard = []; s.hv = sorted({h['hive'] for h in H}); s.by = {k: [h for h in H if h['hive'] == k] for k in s.hv}; s.vd = sorted({(c['y'], c['video']) for c in C}); s.bv = {k: [c for c in C if (c['y'], c['video']) == k] for k in s.vd}
    def back(s):
        r = s.r; u = r.random()
        if s.hard and u < .3: x = s.pick(s.hard).copy()
        elif u < .75: x = crop(s.pick(s.by[s.hv[r.integers(len(s.hv))]])['x'], r)
        else: x = crop(s.pick(s.O)['x'], r)
        return eq(x, r)
    def pick(s, l): return l[s.r.integers(len(l))]
    def one(s):
        r = s.r; x = s.back(); y = np.zeros((63, 2), np.float32); b = band_rms(x)
        if r.random() < .35: z = tone(r); x = x + z / band_rms(z) * b * 10 ** (r.uniform(-15, 12) / 20)
        if r.random() < .15: x = x + (lambda z: z / band_rms(z) * b * 10 ** (r.uniform(-15, 5) / 20))(crop(s.pick(s.O)['x'], r))
        if r.random() < .55:                                                 # decoys: pasted like a call, but not a call. Without these the network learns to spot the paste
            for _ in range(1 + (r.random() < .4)):
                c = s.pick(s.bv[s.vd[r.integers(len(s.vd))]])['x']; n = min(N, int(r.uniform(.8, 9) * SR)); u = r.random()
                if u < .5: z = shaped(np.resize(c, 8192 * max(1, round(n / 8192))), r, r.uniform(250, 900))
                elif u < .8: z = crop(s.pick(s.by[s.hv[r.integers(len(s.hv))]])['x'], r)[:n]
                else: z = crop(s.pick(s.O)['x'], r)[:n]
                z = fade(eq(z, r))[:N]; o = r.integers(0, N - len(z) + 1); x[o:o + len(z)] += z / band_rms(z) * b * 10 ** (r.uniform(-8, 22) / 20)
        if r.random() < .6:
            for _ in range(1 + (r.random() < .3)):
                vs = [v for v in s.vd if v[0] == int(r.random() < .45)] or s.vd; c = s.pick(s.bv[vs[r.integers(len(vs))]]); z = eq(speed(c['x'], r), r)
                if r.random() < .4 and len(z) > SR * 2: n = int(r.uniform(1.8, len(z) / SR) * SR); o = r.integers(0, len(z) - n + 1); z = z[o:o + n]
                z = z[:N]; m = min(400, len(z) // 4); z[:m] *= np.linspace(0, 1, m); z[-m:] *= np.linspace(1, 0, m); o = r.integers(0, N - len(z) + 1)
                x[o:o + len(z)] += z / band_rms(z) * b * 10 ** (r.uniform(-8, 22) / 20); i, j = int(round((o - 256) / SR / .16)), int(round((o + len(z) - 256) / SR / .16)); y[max(0, i):max(0, j), c['y']] = 1
        if r.random() < .06: x = glitch(x, r)
        return norm(spec(x)[:T]).astype(np.float32), y
def train(C, H, O, steps, seed=0, log=print):
    torch.manual_seed(seed); S = Synth(C, H, O, seed); net = Net(); opt = torch.optim.AdamW(net.parameters(), lr=3e-3, weight_decay=.02); t0 = time.time(); run = []
    for k in range(steps):
        X, Y = zip(*(S.one() for _ in range(24))); X = torch.from_numpy(np.stack(X))[:, None]; Y = torch.from_numpy(np.stack(Y))
        if S.r.random() < .5: a = S.r.integers(0, 54); X[:, :, :, a:a + S.r.integers(2, 10)] = 0                   # hide a band
        for g in opt.param_groups: g['lr'] = 3e-3 * min(1, (k + 1) / 50) * (.5 + .5 * np.cos(np.pi * k / steps)) + 1e-5
        l = F.binary_cross_entropy_with_logits(net(X), Y); opt.zero_grad(); l.backward(); opt.step(); run.append(l.item())
        if k + 1 == int(steps * .45):                                                # collect what still fools the model
            net.eval(); W = []; R = []
            for h in H + O:
                for i in range(0, len(h['x']) - N, 8 * SR): R.append(h['x'][i:i + N])
            with torch.no_grad():
                for i in range(0, len(R), 64): W.append(torch.sigmoid(net(torch.from_numpy(np.stack([norm(spec(q)[:T]).astype(np.float32) for q in R[i:i + 64]]))[:, None])).amax((1, 2)).numpy())
            W = np.concatenate(W); S.hard = [R[i] for i in np.argsort(-W)[:150] if W[i] > .05]; net.train(); log('hard windows', len(S.hard), 'of', len(R), 'above 0.5:', int((W > .5).sum()), flush=True)
        if (k + 1) % 100 == 0: log(k + 1, round(np.mean(run), 4), f'{time.time() - t0:.0f}s', flush=True); run = []
    return net.eval()
def clean(H): return [h for h in H if not (h['hive'][:2] == 'UB' and h['day'] and '2022-05-15' <= h['day'] <= '2022-07-20')]   # swarm season: real queens may be calling
if __name__ == '__main__':
    k, out = sys.argv[1:3]; steps = int(sys.argv[3]) if len(sys.argv) > 3 else 900; C, H, O = calls(), hives(), others()
    f = lambda L: L if k == 'all' else [r for r in L if r['fold'] != int(k)]
    print('calls', len(f(C)), 'hive recordings', len(clean(f(H))), 'other', len(f(O))); torch.save(train(f(C), clean(f(H)), f(O), steps, 0 if k == 'all' else int(k)).state_dict(), out)
