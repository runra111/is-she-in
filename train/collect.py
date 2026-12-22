"""Every recording -> 16 kHz mono, labels, and log-mel frames in data/rec.npz + data/index.json"""
import os, re, json, subprocess, datetime as dt, numpy as np, sys, tarfile, zipfile, zlib, io, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import *
import imageio_ffmpeg; FF = imageio_ffmpeg.get_ffmpeg_exe()
def load(path, ss=0, t=None):
    c = [FF, '-v', 'error', '-ss', str(ss)] + (['-t', str(t)] if t else []) + ['-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-']
    b = subprocess.run(c, capture_output=True).stdout; return np.frombuffer(b[:len(b) // 2 * 2], '<i2').astype(np.float32) / 32768
rec = []; X = {}
def add(id, x, **k):
    if len(x) < SR * 10: print('short', id); return
    X[id] = logmel(x).astype(np.float32); rec.append(dict(id=id, sec=round(len(x) / SR, 1), peak=float(np.abs(x).max()), **k))
D = 'data/nuhive/'
lab = lambda p: [l.split() for l in open(p, encoding='utf8', errors='replace').read().splitlines()[1:] if len(l.split()) >= 3]
for f in sorted(os.listdir(D)):
    if f[-4:] not in ('.wav', '.mp3') or os.path.getsize(D + f) < 1e5: continue
    if f.startswith('Hive'):
        h, d = re.match(r'(Hive\d)_(\d\d_\d\d_\d{4})', f).groups(); q = 'NO_Queen' not in f; day = dt.datetime.strptime(d, '%d_%m_%Y'); proj = 'NU-Hive'; hive = 'NU-' + h[-1]
        time = re.search(r'___(\d\d)_(\d\d)', f).groups(); time = ':'.join(time)
    else:
        m = re.match(r'(C[FJ]\d+|GH\d+) - (Active|Missing Queen)', f)
        if not m: continue
        hive, s = m.groups(); q = s == 'Active'; proj = 'OSBH'; day = None; time = None
    x = load(D + f, 0, 600)
    segs = lab(D + f[:-4] + '.lab') if os.path.exists(D + f[:-4] + '.lab') else []
    add(f[:-4], x, project=proj, hive=hive, queen=int(q), day=day.strftime('%Y-%m-%d') if day else None, time=time, nobee=[(float(a[0]), float(a[1])) for a in segs if a[2].lower().startswith('nobee')])
def urban_label(h, d):
    d = d.strftime('%m-%d')
    if h in ('3693', '3690', '6'):
        if '06-02' <= d <= '06-07': return 0
        if d < '06-14': return None
        if h == '6' and '07-04' < d < '07-19': return None
    if h == '3692':
        if '07-11' <= d <= '07-19': return 0
        if '07-04' < d < '07-27': return None
    return 1 if '06-02' <= d <= '10-01' else None      # queen status checked every 1-2 weeks June to September
W = 'data/urban/wav/'
for f in sorted(os.listdir(W)):
    d, t, h = re.match(r'(\d\d-\d\d-\d{4})_(\d\dh\d\d)_HIVE-(\d+)', f).groups(); d = dt.datetime.strptime(d, '%d-%m-%Y'); q = urban_label(h, d)
    if q is None: continue
    add(f[:-4], load(W + f), project='UrBAN', hive='UB-' + h, queen=q, day=d.strftime('%Y-%m-%d'), time=t.replace('h', ':'), nobee=[])
np.savez_compressed('data/rec.npz', **X); json.dump(rec, open('data/index.json', 'w'), indent=0)
import collections  # noqa
c = collections.Counter((r['project'], r['hive'], 'queenright' if r['queen'] else 'queenless') for r in rec)
for k in sorted(c): days = {r['day'] for r in rec if r['hive'] == k[1] and r['queen'] == (k[2] == 'queenright')}; print(*k, c[k], 'days', len(days))
